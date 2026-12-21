"""Outdated-posting check for the postings log.

Tags each posting `likely` ("Likely outdated"), `potential` ("Potentially outdated") or nothing, with plain reasons.
It can never see hiring intent; it measures staleness: is the ad we logged still a live route to a hire?

Evidence it uses (the reasoning behind each weight is in docs/manual.md, "Outdated postings"):
  Hard, any one is enough for Likely:
    - closed / expired / closing date passed / removed, from the platform or the employer (live check or an email)
    - the owner's application at that posting is marked posting closed
    - the logged ad is older than its platform's own lifetime (LinkedIn job posts expire after 180 days by default; a region
      preset adds its own boards, for example Singapore's Jobstreet and MyCareersFuture at 30 days, see tracker/regions.py);
      past that, the ad we logged has closed or was reposted as a new one
  Soft, scored (weights in RULES); heuristics alone can reach Potentially, never Likely:
    - age since the posted date: 60+ days (+1), 90+ (+2), 180+ (+3, enough alone)
    - reposted (+2)
    - employer whose own site keeps listings up (+2, the owner's observation; rules.persistent_employers)
    - no reply from this employer to any of 3+ applications sent 21+ days ago (+1)
    - employer missing the job from its own careers site while a board still shows it (+3; hard after two checks on different days)
    - announced hiring freeze or layoffs (+2)
  Counter:
    - first seen under 14 days after posting (-2; the MOM FCF minimum advertising period is 14 days)
    - confirmed open on the employer or official site with a future closing date or a recent date (-3)
    - a job board shows the ad still taking applications (0: boards leave ads up, so it proves only that the ad itself is not
      closed; it does switch off the platform-clock rule, which exists for ads we cannot see)
  Board observations: 'reposted' seen on the page adds the reposted weight once (if the log did not already say so).
    - the employer replied to the owner in the last 30 days (-1)
  Levels: Likely only with hard evidence; Potentially if score >= 3; otherwise no tag.
Rules can be overridden by meta/sync.staleness_rules; a review changes numbers, not code.
It never deletes or hides a posting, and never changes application counts."""

import datetime as dt, re

from . import regions

SITE_NAMES = dict(regions.BASE["site_names"])  # board host -> display name; the region adds its own (config.activate)

STATE = {
    "closed",
    "expired",
    "closing_passed",
    "removed",
    "live_confirmed",
    "board_open",
}  # open/closed readings: newest per source wins

VERSION = "v1"
HARD = {
    "closed": "shown closed",
    "expired": "ad expired",
    "closing_passed": "closing date passed",
    "removed": "page removed",
}
RULES = {
    # job boards and their ad lifetimes: set from tracker/regions.py (the neutral base plus the profile's region)
    "board_hosts": list(regions.BASE["board_hosts"]),
    "platform_life": dict(regions.BASE["platform_life"]),
    # age (employer first-published date where known): weak below 180 days, because 69% of genuine employer-site
    # postings are older than 30 days and 17% of Singapore vacancies stay unfilled 6+ months (MOM JVS 2025)
    "age_steps": [[60, 1], [90, 2], [180, 3]],
    "fresh_days": 14,
    "recent_reply_days": 30,
    "w_repost": 2,
    "w_persistent": 2,
    "w_silent": 1,
    "w_not_on_site": 3,
    "w_freeze": 2,
    "w_fresh": -2,
    "w_live": -3,
    "w_reply": -1,
    "w_board_open": 0,
    "potential_score": 3,  # heuristics alone never reach Likely; Likely needs direct proof (HARD or platform clock)
    "sanity_max_share": 0.5,  # if over half the log is tagged, the check is over-firing (base rate about 1 in 5)
    # company_key -> why its listings stay up (the owner's own observation); set in meta/sync.staleness_rules
    "persistent_employers": {},
}


def _d(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except Exception:
        return None


def host(link):
    return re.sub(r"^https?://(www\.)?", "", str(link or "")).split("/")[0].lower()


def assess(p, today, evidence=(), app=None, company=None, rules=None):
    """One posting -> (level, score, reasons, signals). app: linked application; company: {'silent': bool, 'last_reply': iso}."""
    R = dict(RULES, **(rules or {}))
    t = _d(today)
    sc = 0
    reasons = []
    sig = []
    hard = []

    def add(code, w, why=None):
        nonlocal sc
        sc += w
        sig.append(code)
        if why:
            reasons.append(why)

    for e in evidence:
        k = e.get("kind")
        src = f" ({e['src']}, {_fmt(e.get('d'))})" if e.get("src") else ""
        if k in HARD:
            hard.append(k)
            sig.append(k)
            reasons.append(HARD[k] + src)
        elif k == "not_on_employer_site":
            # strong only when seen missing twice on different days (JS pages and bot blocks give false 404s)
            if (e.get("checks") or 1) >= 2:
                hard.append(k)
                sig.append(k)
                reasons.append("gone from the employer’s own site" + src)
            else:
                add(k, R["w_not_on_site"], "not found on the employer’s own site (one check)" + src)
        elif k == "board_open":
            add(k, R["w_board_open"])
        elif k == "reposted":
            if p.get("repost") != "yes" and "repost" not in sig:
                add("repost", R["w_repost"], "reposted" + src)
        elif k == "freeze":
            add(k, R["w_freeze"], "hiring freeze or layoffs reported" + src)
        elif k == "live_confirmed":
            c = _d(e.get("closes"))
            if c and t and t > c:
                hard.append("closing_passed")
                sig.append("closing_passed")
                reasons.append(f"closing date {_fmt(c)} passed" + (f" ({e['src']})" if e.get("src") else ""))
            else:
                add(k, R["w_live"])
    if app and app.get("posting_closed") is True and "closed" not in hard:
        hard.append("closed")
        sig.append("closed")
        reasons.append("the linked application shows the posting closed")
    h = host(p.get("link"))
    posted = _d(p.get("posted")) if p.get("posted_basis") == "stated" else None
    age = (t - posted).days if posted and t else None
    life = next((v for k_, v in R["platform_life"].items() if h == k_ or h.endswith("." + k_)), None)
    if age is not None:
        if life and age > life and "live_confirmed" not in sig and "board_open" not in sig:
            if not hard:
                reasons.append(
                    f"{age} days old; ads on {_site(h)} close after {life} days"
                )  # else the direct proof already says it
            hard.append("platform_clock")
            sig.append("platform_clock")
        w = 0
        for d_, w_ in R["age_steps"]:
            if age >= d_:
                w = w_
        if w:
            add(f"age{w}", w, None if "platform_clock" in sig else f"posted {age} days ago")
        elif p.get("seen_date") and _d(p["seen_date"]) and 0 <= (_d(p["seen_date"]) - posted).days < R["fresh_days"]:
            add("fresh", R["w_fresh"])
    if p.get("repost") == "yes" and "repost" not in sig:
        add("repost", R["w_repost"], "reposted")
    pe = R["persistent_employers"].get(p.get("company_key"))
    if pe:
        add("persistent", R["w_persistent"], pe)
    if company and company.get("silent"):
        add("silent", R["w_silent"], "no reply to any of 3+ applications here (21+ days)")
    if company and company.get("last_reply") and t and (t - _d(company["last_reply"])).days <= R["recent_reply_days"]:
        add("recent_reply", R["w_reply"])
    level = "likely" if hard else "potential" if sc >= R["potential_score"] else None
    return level, sc, reasons, sig


def _fmt(d):
    d = _d(d)
    return f'{d.day} {d.strftime("%b")}' if d else ""


def _site(h):
    return SITE_NAMES.get(h, h)


def company_info(rows, today=None, wait_days=21):
    """Per employer: silent = 3+ applications, each sent at least wait_days ago, and no reply to any of them."""
    comp = {}
    t = _d(today)
    for r in rows:
        if t and _d(r.get("applied")) and (t - _d(r["applied"])).days < wait_days and not r.get("first_reply"):
            continue
        c = comp.setdefault(r["company_key"], {"n": 0, "replied": 0, "last_reply": None})
        c["n"] += 1
        if r.get("first_reply"):
            c["replied"] += 1
            c["last_reply"] = max(c["last_reply"] or "", r["first_reply"])
    return {k: {"silent": v["n"] >= 3 and v["replied"] == 0, "last_reply": v["last_reply"]} for k, v in comp.items()}


def run(postings, rows, today, new_evidence=(), rules=None):
    """All postings -> {posting_id: staleness dict or None}. Keeps each posting's stored evidence and adds new_evidence
    ({posting_id, kind, d, src, note}); the same inputs always give the same output (no web calls in here)."""
    by_id = {r["id"]: r for r in rows}
    comp = company_info(rows, today)
    add = {}
    for e in new_evidence:
        add.setdefault(e["posting_id"], []).append({k: v for k, v in e.items() if k != "posting_id"})
    out = {}
    for p in postings:
        old = list(((p.get("staleness") or {}).get("evidence")) or [])
        ev = old + [e for e in add.get(p["id"], []) if e not in old]
        ev = sorted(ev, key=lambda e: (e.get("d") or "", e.get("kind") or ""))
        # newest live check per source wins: a later 'live_confirmed' does not erase an earlier 'closed', and vice versa only if newer
        last = {}
        for e in ev:
            last[(e.get("src"), e.get("kind") in STATE)] = e
        use = [e for e in ev if e.get("kind") not in STATE or last.get((e.get("src"), True)) is e]
        level, sc, reasons, sig = assess(
            p, today, use, by_id.get(p.get("tracker_id")), comp.get(p.get("company_key")), rules
        )
        rec = {
            "level": level,
            "score": sc,
            "reasons": reasons[:3],
            "signals": sig,
            "checked": today,
            "method": VERSION,
            "evidence": ev,
        }
        out[p["id"]] = rec if (level or ev) else None
    return out


def sanity(res, rules=None):
    """Warning text if the check is over-firing (more than sanity_max_share of the log tagged), else None."""
    R = dict(RULES, **(rules or {}))
    n = len(res)
    k = sum(1 for v in res.values() if v and v.get("level"))
    return (
        f'{k} of {n} postings tagged, over {int(R["sanity_max_share"] * 100)}%: the check is probably over-firing; review the rules before applying'
        if n and k / n > R["sanity_max_share"]
        else None
    )


def wilson(k, n, z=1.96):
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return (round((c - m) / d, 2), round((c + m) / d, 2))


def evaluate(log, postings, rows, today, horizon_days=14):
    """Precision per tier from what happened after each tag (never from the signals the tag used).
    Outcome 'stale' = a hard closure found later (live check, platform email, posting_closed on the application);
    'live' = a later live check found it open, or the employer replied to the application there; else unresolved.
    Returns {tier: {'n_resolved', 'stale', 'live', 'unresolved', 'precision', 'ci'}} plus the ordering check."""
    P = {p["id"]: p for p in postings}
    R = {r["id"]: r for r in rows}
    res = {}
    for run_ in log:
        d0 = run_["d"]
        for pid, lvl in run_["tags"].items():
            if pid in res:
                continue
            p = P.get(pid)
            if not p:
                continue
            later = [e for e in ((p.get("staleness") or {}).get("evidence") or []) if (e.get("d") or "") > d0]
            app = R.get(p.get("tracker_id"))
            if any(e["kind"] in HARD for e in later) or (
                app and app.get("posting_closed") and (app.get("updated") or "") > d0
            ):
                out = "stale"
            elif any(e["kind"] in ("live_confirmed", "board_open") for e in later) or (
                app and (app.get("first_reply") or "") > d0
            ):
                out = "live"
            else:
                out = "unresolved"
            res[pid] = (lvl or "none", out)
    tab = {}
    for lvl, out in res.values():
        t = tab.setdefault(lvl, {"stale": 0, "live": 0, "unresolved": 0})
        t[out] += 1
    for lvl, t in tab.items():
        n = t["stale"] + t["live"]
        t["n_resolved"] = n
        t["precision"] = round(t["stale"] / n, 2) if n else None
        t["ci"] = wilson(t["stale"], n)
    pr = [tab.get(k, {}).get("precision") for k in ("likely", "potential", "none")]
    tab["_ordering_ok"] = None if None in pr else pr[0] >= pr[1] >= pr[2]
    return tab
