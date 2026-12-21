"""Reports: the markdown tracker and brief, the CSV export, and a one-line summary.

Every report is *generated*: a template holds the hand-written wording and ``<!-- gen:NAME -->`` ...
``<!-- /gen:NAME -->`` markers, and :func:`render` replaces only the text between markers with the output of the
block function ``g_NAME``. Re-rendering an existing document therefore keeps any wording a person added outside the
markers, and rendering twice from the same data gives byte-identical output.

The reports are written for two readers: the owner, and an AI assistant answering questions about the search.
So every number says what it counts and as of when, the header states the waiting rules in force, and the
Patterns block ends with the confounds to mention before quoting a segment.

Blocks:

* ``header``: last sync, as-of date, the data hash the report was built from, the waiting rules.
* ``snapshot``: totals by status, reply and positive rates over matured applications.
* ``progress`` / ``active``: roles in talks, going cold (with the date each turns Unlikely), and new.
* ``company``: one row per company with flags (4+ roles, recent rejection, silent, live).
* ``digest``: every title ever applied to, by company, with leads and unapplied postings: the input for a
  duplicate check by hand.
* ``cohort``: what happened to each month's applications.
* ``patterns``: reply and positive rates by segment, **direct and referral always in separate columns**.
* ``timelines``, ``table``, ``weeks``: per-role steps, the full table, and responses by week of arrival.
* ``leads`` / ``leadsfull``: the leads, short or with pay, CV notes and open questions.
* ``caveats``: standard caveats plus the owner's own (profile ``caveats``).
"""

import csv
import datetime as dt
import io
import re
import statistics
from collections import Counter, defaultdict

from . import __version__, config
from .leads import chat_id
from .matching import ALIASES, RELATED
from .postings import AGE_LABEL, CALL_LABEL, owner_status
from .rules import LAB, ORD, PHASE_TXT, TRACK, dmy, fmt, pdate, rmed, short


# ---------------------------------------------------------------- generated blocks
def g_header(v):
    """Last sync, the data hash and the waiting rules. ``v.data_hash`` is set by the caller (``build``)."""
    m = v.meta
    n = len(v.rows)
    tz = config.get("utc_offset_hours")
    return "\n".join(
        [
            f"**Last synced:** {m.get('synced', '?')} (UTC{tz:+g}, status data) · **Views computed as of:** {v.T.isoformat()} · "
            f"**Built from:** data {getattr(v, 'data_hash', None) or 'unhashed'}, {n} roles · tracker {__version__}",
            f'Day counts are as of {v.T.isoformat()}; add the days since then for today. Waiting rules (settings in `meta/sync`, may change): no reply = **New** for {v.FRESH} days, **Going cold** day {v.FRESH}–{v.GHOST}, **Unlikely** from day {v.GHOST} (referral applications: Going cold day {v.FRESH}–{v.GHOST_REF}, Unlikely from day {v.GHOST_REF}); any no-reply role is Unlikely at once when its posting has closed to applications (**posting closed without a reply**, e.g. a Jobstreet "expired" email); **Hiring closed** is different: the company said the role was paused or cancelled; after a reply, {v.CONV} days with no new step from the company also = Unlikely. "Unlikely from DATE" = the date that happens.',
            "Terms: **In talks** = in conversation (a reply or interview, clock running); **Alive** = no reply yet (New + Going cold). Counts are applications only: **leads** (roles researched but not applied to) are never counted. "
            'Duplicate rule (full version: `docs/manual.md`, "Duplicate check"): same company + same title by meaning (abbreviations expanded, level words like Jr./Senior ignored) = duplicate, don\'t apply; a flag "rejected ≤30d (clears DATE)" = wait until DATE before another role there.',
        ]
    )


def g_snapshot(v):
    """Headline numbers. Rates use matured applications only (see ``View.matured``)."""
    R = v.rows
    C = Counter(v.st(r) for r in R)
    tot = len(R)
    dated = sum(1 for r in R if r["applied"])
    new = sum(1 for r in R if v.phase(r) == "alive_new")
    cool = sum(1 for r in R if v.phase(r) == "alive_cooling")
    durs = sorted(
        (v.P(r["outcome_date"]) - v.P(r["applied"])).days
        for r in R
        if r["stage"] in ("rejected", "closed") and r["outcome_date"] and r["applied"] and v.timed(r)
    )
    b = Counter("0-3d" if d <= 3 else "4-10d" if d <= 10 else "11-30d" if d <= 30 else "31d+" for d in durs)
    undated_rej = sum(1 for r in R if r["stage"] == "rejected" and not r["outcome_date"])
    trk = Counter(r["track"] for r in R)
    ref = [r for r in R if r["referral"]]
    ivr = sorted([r for r in R if v.iv(r)], key=lambda r: r["applied"] or "")
    mat = [r for r in R if v.matured(r)]
    rep = [r for r in mat if v.replied(r)]
    pos = [r for r in mat if v.positive(r)]
    L = [
        f"- **{tot} applications** ({dated} dated, {tot - dated} with unknown application date) at {len(set(r['company_key'] for r in R))} companies",
        f"- In talks **{C['active']}** · Alive **{C['alive']}** ({new} new, {cool} going cold) · Unlikely **{C['unlikely']}** · Rejected **{C['rejected']}**"
        + (f" ({undated_rej} without a date)" if undated_rej else "")
        + f" · Hiring closed **{C['closed']}** (the company said the role was paused or cancelled)",
        f"- Of {len(mat)} applications at least {v.FRESH} days old, **{len(rep)} got any reply**: **{len(pos)} positive** (interview logged or in conversation) and {len(rep) - len(pos)} rejected or closed without an interview.",
        (
            f"- Median {statistics.median(durs):g} days from applying to rejection/closure ({len(durs)} dated): {b['0-3d']} within 0-3d, {b['4-10d']} in 4-10d, {b['11-30d']} in 11-30d, {b['31d+']} at 31d+."
            if durs
            else "- No dated rejections yet."
        ),
        "- Tracks: " + ", ".join(f"{TRACK[k]} {trk[k]}" for k in TRACK) + ".",
        f"- Referral applications: **{len(ref)}** (" + ", ".join(sorted({r["company"] for r in ref})) + ").",
        f"- Reached interview: **{len(ivr)} roles** — "
        + "; ".join(f"{r['company']} ({v.iv(r)}, {short(v.st(r)).lower()})" for r in ivr)
        + ".",
        g_postings_line(v),
    ]
    return "\n".join(L)


def g_progress(v):
    """Roles in talks (latest company step first), then going cold (soonest deadline first), then new."""
    R = v.rows
    L = []
    act = sorted(
        [r for r in R if v.st(r) == "active"],
        key=lambda r: max([s.get("d") or "" for s in r["steps"]] + [r.get("first_reply") or ""]),
        reverse=True,
    )
    for r in act:
        L.append(
            f"- **IN TALKS: {r['company']}** — {r['_roles']}. Applied {fmt(v.P(r['applied']))}. " + (r["note"] or "")
        )
    cool = sorted([r for r in R if v.phase(r) == "alive_cooling"], key=lambda r: (v.cold(r), r["applied"]))
    new = sorted(
        [r for r in R if v.phase(r) == "alive_new"],
        key=lambda r: (r["applied"], r.get("applied_time") or ""),
        reverse=True,
    )
    L.append(
        f"\n**Going cold** ({len(cool)} roles; no reply after {v.FRESH} days, counting down to day {v.GHOST}, or day {v.GHOST_REF} for referrals):"
    )
    for r in cool:
        c = v.cold(r)
        L.append(
            f"- {r['company']} — {r['_roles']} · applied {fmt(v.P(r['applied']))} · Unlikely from {fmt(c)} ({(c - v.T).days} days left)"
            + (f" · {r['note']}" if r["note"] else "")
        )
    L.append(f"\n**New** ({len(new)} roles; applied under {v.FRESH} days ago):")
    for r in new:
        a = v.P(r["applied"])
        L.append(
            f"- {r['company']} — {r['_roles']} · applied {fmt(a)} ({(v.T - a).days} days ago) · countdown starts {fmt(a + dt.timedelta(days=v.FRESH))} · Unlikely from {fmt(v.cold(r))}"
            + (f" · {r['note']}" if r["note"] else "")
        )
    return "\n".join(L)


def g_active(v):
    """Brief only: the In-conversation roles in full; waiting roles as counts (their per-role status is in the digest)."""
    R = v.rows
    L = []
    act = sorted(
        [r for r in R if v.st(r) == "active"],
        key=lambda r: max([s.get("d") or "" for s in r["steps"]] + [r.get("first_reply") or ""]),
        reverse=True,
    )
    for r in act:
        L.append(
            f"- **IN TALKS: {r['company']}** — {r['_roles']}. Applied {fmt(v.P(r['applied']))}. " + (r["note"] or "")
        )
    cool = sorted([r for r in R if v.phase(r) == "alive_cooling"], key=lambda r: (v.cold(r), r["applied"]))
    new = [r for r in R if v.phase(r) == "alive_new"]
    nxt = (
        f" Next to turn Unlikely: {cool[0]['company']} — {cool[0]['_roles']} on {fmt(v.cold(cool[0]))}." if cool else ""
    )
    L.append(
        f"\nWaiting with no reply: **{len(new)} new** and **{len(cool)} going cold**; each one's status is in the digest below "
        f"(the full tracker's In progress lists them with dates).{nxt}"
    )
    return "\n".join(L)


def rej_clear(v, rs):
    """If a role there was rejected in the last 30 days: the date the 'rejected <=30d' flag clears (last rejection + 31 days), else None."""
    ds = [v.P(r["outcome_date"]) for r in rs if r["stage"] == "rejected" and r["outcome_date"]]
    last = max(ds) if ds else None
    return last + dt.timedelta(days=31) if last and (v.T - last).days <= 30 else None


def company_flags(v, rs):
    """Flags for one company's applications: many roles, a recent rejection, all silent, something live."""
    C = Counter(v.st(r) for r in rs)
    mat = [r for r in rs if v.matured(r)]
    fl = []
    if len(rs) >= 4:
        fl.append("4+ roles")
    c = rej_clear(v, rs)
    if c:
        fl.append(f"rejected ≤30d (clears {fmt(c)})")
    if mat and not any(v.replied(r) for r in mat):
        fl.append("silent")
    if C["active"] or C["alive"]:
        fl.append("live")
    return fl


def g_company(v):
    """One row per company, most recent application first."""
    by = defaultdict(list)
    for r in v.rows:
        by[r["company_key"]].append(r)
    L = [
        "One row per company, latest application first. Use it before recommending or applying: it shows what was already sent there and how it went.",
        "Flags: **4+ roles** = many roles at one company (rule: fewer per company); **rejected ≤30d** = a rejection in the last 30 days (with the date the flag clears); **silent** = every matured application there has had no reply; **live** = something still Active or Alive.\n",
        "| Company | Key | Type | Roles | Last applied | Now | Any reply / positive | Referral | Flags |",
        "|---|---|---|---|---|---|---|---|---|",
    ]

    def last(rs):
        return max((r["applied"] or "") for r in rs)

    for k, rs in sorted(by.items(), key=lambda kv: (last(kv[1]), kv[0]), reverse=True):
        C = Counter(v.st(r) for r in rs)
        fl = company_flags(v, rs)
        la = last(rs)
        L.append(
            f"| {rs[0]['company']} | {k} | {rs[0].get('company_type', '')} | {len(rs)} | {fmt(v.P(la)) if la else 'n/a'} | "
            + ", ".join(f"{short(s)} {C[s]}" for s in ORD if C[s])
            + f" | {sum(v.replied(r) for r in rs)} / {sum(v.positive(r) for r in rs)} | {'Yes' if any(r['referral'] for r in rs) else ''} | {', '.join(fl)} |"
        )
    return "\n".join(L)


def g_digest(v):
    """Lead-check digest: every title applied to, per company, A-Z by key, with flags, aliases and related employers."""
    by = defaultdict(list)
    for r in v.rows:
        by[r["company_key"]].append(r)
    rev = defaultdict(list)
    for a, k in ALIASES.items():
        if k in by and a != k:
            rev[k].append(a)
    L = [
        "Applications, leads (roles researched but not applied to) and postings from search rounds not applied to. For a duplicate check by hand (up to about 10 leads): find the company by key or alias, compare the new title with every title below by meaning, then apply the duplicate rule in `docs/manual.md`. "
        "A–Z by key. Status: new / going cold / unlikely / IN TALKS / rejected / hiring closed, as of the date in the header.\n"
    ]
    LB = defaultdict(list)
    for x in getattr(v, "leads", []):
        if x["stage"] != "applied":
            LB[x["company_key"]].append(x)  # applied leads already show as their role
    LST = {
        "open": "lead, not applied",
        "talking": "lead, in talks, not applied",
        "dropped": "lead, skipped",
        "archived": "lead, archived (no longer traced)",
    }
    PB = defaultdict(list)
    for x in getattr(v, "postings", []):
        if not x.get("tracker_id"):
            PB[x["company_key"]].append(x)  # applied postings already show as their role

    def pst(x):
        bits = (
            [f"posting seen {fmt(v.P(x['seen_date']))}"]
            + ([f"Tier {x['tier']}"] if x.get("tier") else [])
            + ([f"decision: {x['decision']}"] if x.get("decision") else [])
            + (
                [f"status: {CALL_LABEL[owner_status(x)['s']].lower()} ({fmt(v.P(owner_status(x)['d']))})"]
                if owner_status(x)
                else []
            )
            + (
                [AGE_LABEL[(x.get("staleness") or {}).get("level")]]
                if (x.get("staleness") or {}).get("level") in AGE_LABEL
                else []
            )
            + (["archived"] if x.get("archived") else [])
        )
        return f"; {x['role']} ({', '.join(bits)})"

    for k in sorted(set(by) | set(LB) | set(PB)):
        if not by.get(k):
            xs = LB.get(k, [])
            ys = PB.get(k, [])
            nm = (xs or ys)[0]["company"]
            L.append(f"- **{k}** ({nm}) · no applications")
            L.append(
                "  "
                + (
                    "; ".join(
                        f"{x['role']} ({LST['archived' if x.get('archived') else x['stage']]}, seen {fmt(v.P(x['first_seen']))})"
                        for x in xs
                    )
                    + "".join(pst(y) for y in ys)
                ).lstrip("; ")
            )
            continue
        rs = sorted(by[k], key=lambda r: (r["applied"] or "", r["id"]), reverse=True)
        meta = [rs[0].get("company_type", "")]
        if rev[k]:
            meta.append("also matches: " + ", ".join(sorted(rev[k])))
        if RELATED.get(k):
            meta.append("related: " + ", ".join(RELATED[k]))
        fl = company_flags(v, rs)
        if fl:
            meta.append("flags: " + ", ".join(fl))
        if any(r["referral"] for r in rs):
            meta.append("referral")
        L.append(f"- **{k}** ({rs[0]['company']}) · " + " · ".join(meta))
        ad = lambda r: (
            (
                v.P(r["applied"]).strftime("%b") + " (month only)"
                if (r.get("precision") or {}).get("applied") == "month"
                else fmt(v.P(r["applied"]))
                + (" (est.)" if (r.get("precision") or {}).get("applied") == "estimated" else "")
            )
            if r["applied"]
            else "undated"
        )
        L.append(
            "  "
            + "; ".join(
                f"{ad(r)} {r['_roles'] if r['role_known'] else r['role'] + ' [title unknown: check the portal]'} ({PHASE_TXT[v.phase(r)]}{', posting closed' if r.get('posting_closed') is True else ''})"
                for r in rs
            )
            + "".join(
                f"; {x['role']} ({LST['archived' if x.get('archived') else x['stage']]}, seen {fmt(v.P(x['first_seen']))})"
                for x in LB.get(k, [])
            )
            + "".join(pst(y) for y in PB.get(k, []))
        )
    return "\n".join(L)


def g_cohort(v):
    """Each month's applications followed to today: sent, replied, interviewed, median days to first reply."""
    L = [
        "| Applied in | Sent | Got a reply | Reached interview | Days to first reply | Where they stand now |",
        "|---|---|---|---|---|---|",
    ]

    def row(lbl, rs):
        sent = len(rs)
        rp = sum(v.replied(r) for r in rs)
        iv = sum(1 for r in rs if v.iv(r))
        ds = [(v.P(v.fr(r)) - v.P(r["applied"])).days for r in rs if r["applied"] and v.fr(r) and v.timed(r)]
        md = rmed(ds)
        cc = Counter(v.st(r) for r in rs)
        pc = lambda a: f" ({round(100 * a / sent)}%)" if sent else ""
        L.append(
            f"| {lbl} | {sent} | {rp}{pc(rp)} | {iv}{pc(iv)} | {md if md is not None else '—'} | "
            + ", ".join(f"{short(k)} {cc[k]}" for k in ORD if cc[k])
            + " |"
        )

    months = sorted({r["applied"][:7] for r in v.rows if r["applied"]}, reverse=True)
    for m in months:
        row(
            dt.date.fromisoformat(m + "-01").strftime("%b %Y" if m[:4] != v.T.strftime("%Y") else "%b"),
            [r for r in v.rows if r["applied"] and r["applied"][:7] == m],
        )
    und = [r for r in v.rows if not r["applied"]]
    if und:
        row("Date unknown", und)
    row("**All**", v.rows)
    return "\n".join(L)


def g_patterns(v):
    """Reply and positive rates by segment over matured applications, direct and referral in separate columns,
    followed by the confounds a reader must mention before quoting a segment."""
    mat = [r for r in v.rows if v.matured(r)]
    L = [
        f"Computed by the script from the rows, never hand-edited. Denominator = **matured** applications (applied at least {v.FRESH} days before {v.T.isoformat()}, plus undated ones): {len(mat)} of {len(v.rows)}. "
        "**Any reply** includes automated rejections; **positive** = an interview logged or the role is In talks. Small n: read as signals, not proof. "
        "**Direct and referral applications are always read separately**: a referral reaches a person, a direct application usually an ATS screen, so mixing them misstates how a company or segment responds.\n"
    ]

    def rate(rs):
        a = sum(v.replied(r) for r in rs)
        p = sum(v.positive(r) for r in rs)
        return f"{len(rs)} · {a} ({round(100 * a / len(rs))}%) · {p} ({round(100 * p / len(rs))}%)" if rs else "—"

    dm = [r for r in mat if not r["referral"]]
    rm = [r for r in mat if r["referral"]]
    L.append(
        f"Overall (matured · any reply · positive): **direct** {rate(dm)}; **referral** {rate(rm)}; all {rate(mat)}.\n"
    )
    L += [
        "| Dimension | Segment | Direct: matured | Direct: any reply | Direct: positive | Referral: matured | Referral: any reply | Referral: positive |",
        "|---|---|---|---|---|---|---|---|",
    ]

    def seg(dim, keyf, order=None):
        nonlocal mat
        g = defaultdict(list)
        for r in mat:
            g[keyf(r)].append(r)
        keys = order or sorted(g, key=lambda k: (-len(g[k]), str(k)))
        for k in keys:
            rs = g.get(k, [])
            if not rs:
                continue
            cells = []
            for part in ([r for r in rs if not r["referral"]], [r for r in rs if r["referral"]]):
                if not part:
                    cells += ["", "", ""]
                    continue
                a = sum(v.replied(r) for r in part)
                p = sum(v.positive(r) for r in part)
                cells += [
                    str(len(part)),
                    f"{a} ({round(100 * a / len(part))}%)",
                    f"{p} ({round(100 * p / len(part))}%)",
                ]
            L.append(f"| {dim} | {k} | " + " | ".join(cells) + " |")

    seg("Track", lambda r: TRACK[r["track"]])
    seg("Company type", lambda r: r.get("company_type", "unknown"))
    seg(
        "Channel",
        lambda r: r.get("channel", "unknown")
        + (" (inferred)" if r.get("channel_basis") == "inferred" and r.get("channel") != "unknown" else ""),
    )
    seg("Referral kind", lambda r: ("referral: " + str(r.get("referral_kind"))) if r["referral"] else "direct")
    seg(
        "Roles sent to that company that day",
        lambda r: "1" if r["_bs"] == 1 else "2-3" if r["_bs"] <= 3 else "4+",
        ["1", "2-3", "4+"],
    )
    for fl in config.get("title_flags"):  # the owner's own title words worth a row (profile title_flags)
        seg(fl["label"], lambda r, fl=fl: "yes" if fl["label"] in v.flags(r) else "no", ["yes", "no"])
    seg("Level (title heuristic)", v.level)
    if config.get("priority_groups"):  # the owner's targeting rules, when set
        groups = sorted({str(g["group"]) for g in config.get("priority_groups")}) + ["outside"]
        seg("Priority group (hint)", v.group, groups)
        tg = [str(g) for g in config.get("target_groups")]
        if tg:
            lbl = "groups " + "–".join(tg) if len(tg) > 1 else "group " + tg[0]
            seg(f"Target ({lbl}) vs rest", lambda r: lbl if v.group(r) in tg else "rest", [lbl, "rest"])
    fc = config.get("focus_company")
    if fc:  # one employer that dominates the data gets its own rows, and the main splits are repeated without it
        key, label = fc["key"], fc["label"]
        seg(label, lambda r: label if r["company_key"] == key else "all others", [label, "all others"])
        allmat = mat
        mat = [r for r in allmat if r["company_key"] != key]
        seg(f"Track, excl. {label}", lambda r: TRACK[r["track"]])
        seg(f"Company type, excl. {label}", lambda r: r.get("company_type", "unknown"))
        mat = allmat
    big = Counter(r["company"] for r in mat if r["_bs"] >= 4)
    unk = Counter(r["company"] for r in mat if r.get("channel") == "unknown")
    notes = []
    if big:
        notes.append(
            "the '4+ roles that day' segment is "
            + ", ".join(f"{c} {n}" for c, n in big.most_common())
            + " only, so it mostly measures those companies"
        )
    if unk:
        notes.append(
            "channel 'unknown' rows are "
            + ", ".join(f"{c} {n}" for c, n in unk.most_common())
            + " (contacts the owner reported, so biased toward replies)"
        )
    est = [r for r in mat if not v.timed(r)]
    if est:
        rep = sum(1 for r in mat if v.replied(r))
        ce = Counter(r["company"] for r in est)
        notes.append(
            f"{len(est)} rejection(s) carry an estimated date ("
            + ", ".join(f"{c} {n}" for n, c in sorted(((n, c) for c, n in ce.items()), reverse=True))
            + f"): they count as replies; overall {rep}/{len(mat)} with them, {rep - len(est)}/{len(mat) - len(est)} without them, {rep - len(est)}/{len(mat)} if counted as no reply"
        )
    notes.append(
        "most channels are inferred from company-ATS receipts; title flags, priority group and level are title heuristics"
    )
    L.append("\nConfounds (read before quoting a segment): " + "; ".join(notes) + ".")
    ds = sorted((v.P(v.fr(r)) - v.P(r["applied"])).days for r in v.rows if r["applied"] and v.fr(r) and v.timed(r))
    if ds:
        L.append(
            f"\nFirst-reply timing ({len(ds)} dated first replies): "
            + ", ".join(f"{sum(d <= x for d in ds)} within {x}d" for x in (3, 7, 14, 30))
            + f", {sum(d > 30 for d in ds)} after 30d."
        )
    return "\n".join(L)


def g_timelines(v):
    """Every role with logged steps, as one line of dated steps."""
    TT = sorted([r for r in v.rows if r.get("steps")], key=lambda r: r["applied"] or "", reverse=True)
    return "\n".join(
        f"- **{r['company']}** — {r['_roles']}{' (referral)' if r['referral'] else ''}. Applied {fmt(v.P(r['applied']))}. "
        + " → ".join(f"{fmt(v.P(x['d'])) if x.get('d') else 'date n/a'}: {x['note']}" for x in r["steps"])
        + "."
        for r in TT
    )


def g_table(v):
    """The full table, newest first, with the status wording and day counts used everywhere else."""
    PR = lambda r, f: (r.get("precision") or {}).get(f)
    order = sorted(
        [r for r in v.rows if r["applied"]],
        key=lambda r: (r["applied"], r.get("applied_time") or "", r["company"]),
        reverse=True,
    ) + sorted([r for r in v.rows if not r["applied"]], key=lambda r: r["company"])
    L = [
        "| Company | Role | Applied | First reply | Int. | Outcome | Days | Status | Track | Ref | Note |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in order:
        s = v.st(r)
        ap = v.P(r["applied"])
        oc = v.P(r["outcome_date"])
        if s in ("rejected", "closed"):
            resp = (("week of " if PR(r, "outcome_date") == "week" else "") + fmt(oc)) if oc else "date not recorded"
            days = (
                "est."
                if not v.timed(r)
                else (("~" if PR(r, "outcome_date") else "") + f"{(oc - ap).days}d") if oc and ap else "-"
            )
        elif v.phase(r) == "alive_new":
            resp = f"new · countdown from {fmt(ap + dt.timedelta(days=v.FRESH))}"
            days = f"{(v.T - ap).days}d waiting"
        elif s == "alive":
            resp = f"cold {fmt(v.cold(r))}"
            days = f"{(v.T - ap).days}d waiting"
        elif s == "unlikely" and v.quiet(r):
            lt = v.last_touch(r)
            resp = f"went quiet after {fmt(lt)}"
            days = f"{(v.T - lt).days}d quiet"
        elif s == "unlikely":
            resp = "no reply" + (" · posting closed without a reply" if r.get("posting_closed") is True else "")
            days = f"{(v.T - ap).days}d silent"
        else:
            lt = v.last_touch(r)
            resp = f"in conversation · unlikely from {fmt(lt + dt.timedelta(days=v.CONV))}"
            days = f"day {(v.T - lt).days} of {v.CONV}"
        f1 = v.fr(r)
        f1s = (
            (fmt(v.P(f1)) + (" (approx.)" if PR(r, "first_reply") == "approx" else " (est.)" if not v.timed(r) else ""))
            if f1
            else ""
        )
        note = (r["note"] or "").replace("|", "/")
        L.append(
            f"| {r['company']} | {r['_roles']} | {fmt(ap)} | {f1s} | {v.iv(r) or ''} | {resp} | {days} | {('Unlikely (posting closed, no reply)' if (s == 'unlikely' and r.get('posting_closed') is True and not v.quiet(r)) else 'Unlikely (quiet after a reply)' if (s == 'unlikely' and v.quiet(r)) else f'Unlikely ({v.ghost(r)}d+ silent)' if s == 'unlikely' else LAB[s])} | {TRACK[r['track']]} | {'Yes' if r['referral'] else ''} | {note} |"
        )
    return "\n".join(L)


def g_weeks(v):
    """Applications sent and responses received per Monday-start week. A response counts in the week it arrived;
    estimated dates are left out because they have no real week."""

    def wk(d):
        mon = d - dt.timedelta(days=d.weekday())
        thu = mon + dt.timedelta(days=3)
        return mon, thu.strftime("%b"), (thu.day + 6) // 7

    W = defaultdict(lambda: {"sent": Counter(), "rep": 0, "rej": 0, "clo": 0})
    for r in v.rows:
        if r["applied"]:
            W[wk(v.P(r["applied"]))[0]]["sent"][r["company"]] += 1
        if not v.timed(r):
            continue  # imputed dates have no real week
        if r.get("first_reply") and not (
            r["stage"] in ("rejected", "closed") and r["first_reply"] == r["outcome_date"]
        ):
            W[wk(v.P(r["first_reply"]))[0]]["rep"] += 1
        if r["outcome_date"] and r["stage"] == "rejected":
            W[wk(v.P(r["outcome_date"]))[0]]["rej"] += 1
        if r["outcome_date"] and r["stage"] == "closed":
            W[wk(v.P(r["outcome_date"]))[0]]["clo"] += 1
    L = [
        "| Week | Dates | Sent | Reply or interview invite | Rejected | Hiring closed | Sent to |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in sorted(W, reverse=True):
        _, mo, w = wk(m)
        x = W[m]
        L.append(
            f"| {mo} W{w} | {fmt(m)} – {fmt(m + dt.timedelta(days=6))} | {sum(x['sent'].values())} | {x['rep'] or ''} | {x['rej'] or ''} | {x['clo'] or ''} | "
            + ", ".join(f"{c} {k}" for c, k in x["sent"].most_common())
            + " |"
        )
    return "\n".join(L)


TEMPLATE = """# Job applications tracker (OWNER_NAME)

<!-- gen:header -->
<!-- /gen:header -->

**How to use this document.** Status views for the owner and for any assistant helping with the search; quote the **Last synced** date above.
- **Role analysis:** read the smaller `brief.md` (header, Snapshot, In progress, Leads, Lead-check digest), then the company's line in *Lead-check digest* before recommending anything; this full document is for rates, Patterns and timelines.
- **Search rounds:** check every lead against *Lead-check digest*, or with `python3 -m tracker lead` for a long list. Every posting already assessed is in `postings.csv`.
- **Analysis:** use `applications.csv` with the data dictionary in `docs/manual.md`; *Patterns* ends with the confounds to state.

This whole document is generated: the blocks between `gen` markers come from the data, the rest from the built-in template in `tracker/reports.py`. Never hand-edit it.

## Snapshot

<!-- gen:snapshot -->
<!-- /gen:snapshot -->

## In progress

<!-- gen:progress -->
<!-- /gen:progress -->

## By company

<!-- gen:company -->
<!-- /gen:company -->

## Leads (roles researched, applied or not)

Roles looked into in a research conversation, applied or not. Never counted as applications. Pay, CV notes and open questions per lead are here.

<!-- gen:leadsfull -->
<!-- /gen:leadsfull -->

## Lead-check digest (every title applied to, by company)

<!-- gen:digest -->
<!-- /gen:digest -->

## What happened to each month's applications (cohort view)

Each row follows the applications **sent in that month** to the as-of date. **Got a reply** = any response at all, including automated rejections. **Reached interview** = at least one interview logged. **Days to first reply** = median days from applying to the first response of any kind. The *By week* table counts responses in the week they *arrived*, so its monthly totals differ.

<!-- gen:cohort -->
<!-- /gen:cohort -->

## Patterns (computed)

<!-- gen:patterns -->
<!-- /gen:patterns -->

## Timelines (roles with logged steps, newest first)

<!-- gen:timelines -->
<!-- /gen:timelines -->

## Full tracker (newest first)

One row per role. Days = apply→response for rejected/closed, otherwise days waiting as of the as-of date. Ref = referral. Int. = interviews logged. Field-level detail (channel, company type, exact times) is in `applications.csv`.

<!-- gen:table -->
<!-- /gen:table -->

## By week

Monday-start weeks, labelled by the month holding the week's Thursday. Responses count in the week they **arrived**; rejections logged with an estimated date (no source date) are left out of this table.

<!-- gen:weeks -->
<!-- /gen:weeks -->

## Caveats (read before drawing conclusions)

<!-- gen:caveats -->
<!-- /gen:caveats -->
"""


def g_caveats(v):
    """Standard caveats, then the owner's own lines from the profile."""
    est = sum(1 for r in v.rows if not v.timed(r))
    undated = sum(1 for r in v.rows if not r["applied"])
    L = [
        f"- **Coverage.** Applications are read from the Gmail label \"{config.get('gmail_label')}\" from "
        f"{config.get('window_start')} on, plus what the owner reports. Mail that never reached the label is missing "
        "unless the owner reported it.",
        '- **Replies are mostly rejections.** "Any reply" counts automated rejections; use "positive" for real interest.',
        '- **Portal statuses are not replies.** "Under review" or "screening" on an employer portal does not move a role '
        "out of *no reply*; only a message from a person or a decision does.",
        "- **Classifications are the assistant's.** Track, company type, level hint and inferred channel are an AI "
        "assistant's reading of the title and company; the owner can correct any of them.",
    ]
    if est or undated:
        L.append(
            f"- **Dates.** {est} role(s) carry an estimated date and stay out of every timing figure; "
            f"{undated} role(s) have no known application date (each note says why)."
        )
    L += [f"- {c}" for c in config.get("caveats")]
    return "\n".join(L)


BRIEF_BLOCKS = ("header", "snapshot", "active", "leads", "digest")


BRIEF_TEMPLATE = """# Tracker brief (OWNER_NAME)

<!-- gen:header -->
<!-- /gen:header -->

**What this is.** The short, generated version of `tracker.md` for a one-company role analysis or a search-round lead check: header, Snapshot, In progress (roles in talks in full, waiting roles as counts), Leads and the Lead-check digest. For rates, Patterns, timelines, the cohort view or any analysis, read `tracker.md` or `applications.csv`. Generated; never hand-edit.

## Snapshot

<!-- gen:snapshot -->
<!-- /gen:snapshot -->

## In progress

<!-- gen:active -->
<!-- /gen:active -->

## Leads (roles researched, applied or not)

<!-- gen:leads -->
<!-- /gen:leads -->

## Lead-check digest (every title applied to, by company)

<!-- gen:digest -->
<!-- /gen:digest -->
"""


BLOCKS = {
    "header": g_header,
    "snapshot": g_snapshot,
    "progress": g_progress,
    "company": g_company,
    "digest": g_digest,
    "cohort": g_cohort,
    "patterns": g_patterns,
    "timelines": g_timelines,
    "table": g_table,
    "weeks": g_weeks,
    "leads": lambda v: g_leads(v),
    "active": lambda v: g_active(v),
    "leadsfull": lambda v: g_leads(v, True),
    "caveats": g_caveats,
}


TRACKER_BLOCKS = tuple(b for b in BLOCKS if b not in ("leads", "active"))


def new_document(template):
    """A fresh document from a built-in template, with the owner's name filled in."""
    return template.replace("OWNER_NAME", config.get("owner"))


CSV_COLS = [
    "last_synced",
    "data_hash",
    "id",
    "company",
    "company_key",
    "company_type",
    "unit",
    "role",
    "role_known",
    "req_id",
    "batch",
    "batch_size",
    "applied",
    "applied_month",
    "applied_week",
    "applied_time",
    "track",
    "priority_group_hint",
    "level_hint",
    "title_flags",
    "channel",
    "channel_basis",
    "referral",
    "referral_kind",
    "stage",
    "status_asof",
    "as_of",
    "age_days",
    "matured",
    "first_reply",
    "days_to_first_reply",
    "outcome_date",
    "days_to_outcome",
    "any_reply",
    "positive",
    "interviews",
    "steps",
    "steps_detail",
    "last_step_date",
    "precision",
    "src",
    "note",
    "posting_closed",
]


def to_csv(v):
    """``applications.csv``: one row per role, newest first. Every row carries ``last_synced``, ``data_hash`` and
    ``as_of``, so a copy of the file always says what it was built from. Columns are listed in ``CSV_COLS`` and
    explained in ``docs/manual.md``."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    w.writerow(CSV_COLS)
    for r in sorted(v.rows, key=lambda r: (r["applied"] or "0000", r.get("applied_time") or "", r["id"]), reverse=True):
        a = v.P(r["applied"])
        f1 = v.fr(r)
        oc = v.P(r["outcome_date"])
        steps = r.get("steps") or []
        w.writerow(
            [
                v.meta.get("synced", ""),
                getattr(v, "data_hash", "") or "",
                r["id"],
                r["company"],
                r["company_key"],
                r.get("company_type", ""),
                r.get("unit") or "",
                r["role"],
                r["role_known"],
                r.get("req_id") or "",
                r["batch"],
                r["_bs"],
                r["applied"] or "",
                (r["applied"] or "")[:7],
                (a - dt.timedelta(days=a.weekday())).isoformat() if a else "",
                r.get("applied_time") or "",
                r["track"],
                v.group(r),
                v.level(r),
                "; ".join(v.flags(r)),
                r.get("channel", ""),
                r.get("channel_basis", ""),
                r["referral"],
                r.get("referral_kind") or "",
                r["stage"],
                v.phase(r),
                v.T.isoformat(),
                v.age(r) if a else "",
                v.matured(r),
                f1 or "",
                (v.P(f1) - a).days if (f1 and a and v.timed(r)) else "",
                r["outcome_date"] or "",
                (oc - a).days if (oc and a and v.timed(r)) else "",
                v.replied(r),
                v.positive(r),
                v.iv(r),
                len(steps),
                ";".join(f"{s.get('d') or 'n/a'}:{s['t']}" for s in steps),
                max([s.get("d") or "" for s in steps] or [""]),
                ";".join(f"{k}={x}" for k, x in sorted((r.get("precision") or {}).items())),
                ";".join(r["src"]),
                r["note"] or "",
                "true" if r.get("posting_closed") is True else "",
            ]
        )
    return out.getvalue()


def summary_line(v):
    """One line with the Snapshot numbers, for an assistant's notes or a chat reply."""
    R = v.rows
    C = Counter(v.st(r) for r in R)
    new = sum(1 for r in R if v.phase(r) == "alive_new")
    cool = sum(1 for r in R if v.phase(r) == "alive_cooling")
    mat = [r for r in R if v.matured(r)]
    rep = [r for r in mat if v.replied(r)]
    pos = [r for r in mat if v.positive(r)]
    act = sorted({r["company"] for r in R if v.st(r) == "active"})  # the same test as the count beside it
    trk = Counter(r["track"] for r in R)
    order = list(TRACK)
    tracks = ", ".join(f"{TRACK[k]} {trk[k]}" for k in sorted(trk, key=lambda k: (-trk[k], order.index(k))))
    synced = v.P(v.meta.get("synced")) if v.meta.get("synced") else None
    return (
        f"As synced {dmy(synced) if synced else '?'} (views as of {dmy(v.T, False)}): {len(R)} applications at "
        f"{len(set(r['company_key'] for r in R))} companies: In talks {C['active']}"
        + (f" ({', '.join(act)})" if act else "")
        + f", Alive {C['alive']} ({new} new, {cool} going cold), Unlikely {C['unlikely']}, Rejected {C['rejected']}, Hiring closed {C['closed']}; "
        f"of {len(mat)} matured, {len(rep)} got any reply: {len(pos)} positive (interview or in conversation) and {len(rep) - len(pos)} "
        f"rejected or closed without an interview; {sum(1 for r in R if r['referral'])} referral. Tracks: {tracks}. "
        "Day counts shift daily, so take per-role detail from the tracker"
    )


def render(doc, v, required=None):
    """Rewrite every generated block in ``doc``. Refuses when a required block's markers are missing, so a
    truncated or hand-edited document is never silently rebuilt without its sections."""

    def rep(m):
        name = m.group(1)
        body = BLOCKS[name](v)
        return f"<!-- gen:{name} -->\n{body}\n<!-- /gen:{name} -->"

    found = re.findall(r"<!-- gen:(\w+) -->", doc)
    missing = [b for b in (required or TRACKER_BLOCKS) if b not in found]
    if missing:
        raise SystemExit(f"doc lacks generated blocks {missing}; refusing to rewrite (add the markers first)")
    return re.sub(r"<!-- gen:(\w+) -->.*?<!-- /gen:\1 -->", rep, doc, flags=re.S)


def lead_line(x, roles_by_id, full=False):
    """One lead as a markdown list item; ``full`` adds requirements, process, pay, CV notes and sources."""
    st = {"open": "looked at", "talking": "in talks", "applied": "applied", "dropped": "skipped"}[x["stage"]]
    if x.get("archived") and x["stage"] != "applied":
        st = f"archived ({fmt(pdate(x['archived'].get('d')))}: {x['archived'].get('reason', '')})"
    if x.get("role_id") and x["role_id"] in roles_by_id:
        st += f" ({roles_by_id[x['role_id']]['applied'] or 'undated'})"
    bits = [f"**{x['company']}** — {x['role']}", st, x["source"] + (f" via {x['via']}" if x.get("via") else "")]
    if x.get("client") in ("recruiter_said", "unknown"):
        bits.append("employer " + ("per recruiter" if x["client"] == "recruiter_said" else "not named"))
    if x.get("tier"):
        bits.append(f"Tier {x['tier']}" + (f" ({x['tier_note']})" if x.get("tier_note") and full else ""))
    if x.get("decision"):
        bits.append(f"decision: {x['decision']} ({fmt(pdate(x['decision_date']))})")
    sd = lambda d: fmt(pdate(d)) if pdate(d) else str(d)
    bits.append(f"seen {sd(x['first_seen'])}" + (f"–{sd(x['last_seen'])}" if x["last_seen"] != x["first_seen"] else ""))
    out = "- " + " · ".join(bits)
    if full:
        for lbl, f in (("Requirements", "requirements"), ("Process", "process"), ("Note", "note")):
            if x.get(f):
                out += f"\n  - {lbl}: {x[f]}"
        if x.get("pay"):
            out += "\n  - Pay: " + "; ".join(f"{p['text']} ({p['basis']}, {p.get('d', '')})" for p in x["pay"])
        if x.get("cv_notes"):
            out += "\n  - CV / pitch: " + "; ".join(x["cv_notes"])
        if x.get("open_questions"):
            out += "\n  - Open questions: " + "; ".join(x["open_questions"])
        out += "\n  - Sources: " + ", ".join(f"[{c.get('title') or chat_id(c['url'])}]({c['url']})" for c in x["chats"])
    return out


def g_leads(v, full=False):
    """Open leads first, then applied, skipped or archived ones (listed in full, or counted)."""
    LS = getattr(v, "leads", [])
    if not LS:
        return "_No leads recorded yet._"
    by = {r["id"]: r for r in v.rows}
    live = sorted(
        [x for x in LS if x["stage"] in ("open", "talking") and not x.get("archived")],
        key=lambda x: (x["last_seen"], x["id"]),
        reverse=True,
    )
    done = sorted([x for x in LS if x not in live], key=lambda x: (x["last_seen"], x["id"]), reverse=True)
    head = (
        f"{len(LS)} leads ({len(live)} not applied yet). A lead is a role researched in a conversation; it never counts as an "
        "application. Applied ones link to their tracker row."
        + ("" if full else " Detail (pay, CV notes, open questions): full tracker, Leads.")
    )
    L = [head, ""]
    L += [lead_line(x, by, full) for x in live] or ["- (none open)"]
    if done:
        L += [
            "",
            (
                "**Applied, skipped or archived**"
                if full
                else f"Applied, skipped or archived: {len(done)} ("
                + "; ".join(
                    f"{x['company']} {'archived' if x.get('archived') and x['stage'] != 'applied' else x['stage']}"
                    for x in done[:12]
                )
                + (")" if len(done) <= 12 else "; …)")
            ),
        ]
        if full:
            L += [lead_line(x, by, True) for x in done]
    return "\n".join(L)


def g_postings_line(v):
    ps = getattr(v, "postings", [])
    if not ps:
        return '- Postings log: empty so far (search rounds record every posting they assess: `docs/manual.md`, "Search rounds").'
    ds = sorted(x["seen_date"] for x in ps if x.get("seen_date"))
    rounds = {x.get("round") for x in ps}
    dec = Counter(x.get("decision") or "no call" for x in ps)
    t1 = sum(1 for x in ps if str(x.get("tier")) == "1")
    return (
        f"- Postings log: **{len(ps)} postings** assessed in {len(rounds)} search round(s), seen {fmt(v.P(ds[0]))}–{fmt(v.P(ds[-1]))}; "
        f"{t1} Tier 1; decisions: "
        + ", ".join(f"{k} {n}" for k, n in sorted(dec.items()))
        + "; "
        + _call_counts(ps)
        + "; outdated check: "
        + _age_counts(ps)
        + ". Rows: `postings.csv`. Never counted as applications."
    )


def _call_counts(ps):
    c = Counter(owner_status(x)["s"] for x in ps if owner_status(x))
    if not c:
        return "statuses set: none"
    return (
        f"statuses set: {sum(c.values())} ("
        + ", ".join(
            f"{CALL_LABEL[k].lower()} {n}" for k, n in sorted(c.items(), key=lambda kv: list(CALL_LABEL).index(kv[0]))
        )
        + ")"
    )


def _age_counts(ps):
    c = Counter((x.get("staleness") or {}).get("level") for x in ps)
    chk = max(((x.get("staleness") or {}).get("checked") or "" for x in ps), default="")
    return f"{c.get('likely', 0)} Likely outdated, {c.get('potential', 0)} Potentially outdated" + (
        f" (checked {fmt(pdate(chk))})" if chk else " (not run yet)"
    )


def csv_diff(old_path, new_path):
    """What changed between two CSV exports (the previous build and the new one): new roles, stage changes, window
    crossings and new steps, for a short "what's new" message."""
    rd = lambda p: {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}
    a, b = rd(old_path), rd(new_path)
    out = []
    for i in sorted(set(b) - set(a)):
        r = b[i]
        out.append(
            f"NEW      {r['company']} — {r['role']} (applied {r['applied'] or 'undated'}, {PHASE_TXT.get(r['status_asof'], r['status_asof'])})"
        )
    for i in sorted(set(a) - set(b)):
        out.append(f"REMOVED  {a[i]['company']} — {a[i]['role']}")
    for i in sorted(set(a) & set(b)):
        x, y = a[i], b[i]
        what = []
        if x["stage"] != y["stage"]:
            what.append(f"stage {x['stage']} → {y['stage']}")
        elif x["status_asof"] != y["status_asof"]:
            what.append(f"crossed a window: {PHASE_TXT.get(x['status_asof'])} → {PHASE_TXT.get(y['status_asof'])}")
        if x["first_reply"] != y["first_reply"] and y["first_reply"]:
            what.append(f"first reply {y['first_reply']}")
        if x["steps_detail"] != y["steps_detail"]:
            what.append(f"steps now {y['steps_detail']}")
        if what:
            out.append(f"CHANGED  {y['company']} — {y['role']}: " + "; ".join(what))
    return out or ["no changes"]
