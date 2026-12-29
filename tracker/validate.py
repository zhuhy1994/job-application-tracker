"""Integrity rules: what makes a record (and the data folder as a whole) trustworthy.

Every command validates before it writes anything, and refuses on any ERROR. A WARN is something a person should
look at but that can be legitimate. The rules fall into a few groups:

* **Shape.** Required fields, allowed values, id format (``<company_key>-<YYYYMMDD|undated>-<n>``), dates as
  YYYY-MM-DD, none in the future.
* **Time order.** applied <= first reply <= outcome; steps in date order and never before the application.
* **Stage consistency.** A ``no_reply`` role has no reply dates; an ``active`` one has no outcome; a rejection
  step matches the stage; ``posting_closed`` appears only on ``no_reply`` roles.
* **One fact, one place.** No two applications with the same company, title and date; one display name and one
  company type per company key; a lead links to at most one application, and two leads never describe the same
  job (merge them with ``supersede-lead``).
* **Bookkeeping.** ``meta/sync`` totals match the records, and the waiting windows make sense
  (fresh < referral <= ghost).

:func:`doctor` checks across stores after a sync: reports vs data (by content hash), CSV vs data, open leads
present in the reports, and ledgers fresh and pointing at records that exist.
"""

import csv
import datetime as dt
import io
import json
import os
import re
from collections import Counter, defaultdict
from .leads import CLIENT, DECISION, LEAD_ID_RE, LEAD_REQ, LEAD_SOURCE, LEAD_STAGE, PAY_BASIS
from .matching import title_match, title_words
from .postings import CALL_LABEL, P_DATE, P_ENUM, P_NUM, P_REQ
from .rules import (
    BASIS,
    CHANNEL,
    CTYPE,
    ID_RE,
    PREC,
    REQ,
    RKIND,
    SRC,
    STAGE,
    STEP,
    TIME_RE,
    TRACK,
    norm,
    pdate,
)
from . import config
from .store import content_hash, load_ledger, load_postings


# ---------------------------------------------------------------- validate

def region_hint(value):
    """When a rejected value belongs to a region preset the profile has not switched on, say which one: a profile
    written before region presets existed (or without one) otherwise sees only "must be one of", with no way out."""
    from .regions import PRESETS

    for name, p in sorted(PRESETS.items()):
        if any(value in (p.get(k) or []) for k in ("channels", "schemes")):
            return f' ("{value}" comes with the {name!r} region: set "region": "{name}" in meta/profile.json)'
    return ""

def validate(rows, meta=None, today=None):
    """Issues with the role records and ``meta/sync``: a list of ``(level, id, message)``."""
    today = today or dt.date.today().isoformat()
    issues = []
    E = lambda i, m: issues.append(("ERROR", i, m))
    W = lambda i, m: issues.append(("WARN", i, m))
    for k, c in Counter(r.get("id") for r in rows).items():
        if c > 1:
            E(k, f"duplicate id x{c}")
    seen, batches = {}, defaultdict(list)
    for r in rows:
        i = r.get("id", "?")
        for f in REQ:
            if f not in r:
                E(i, f"missing field {f}")
        if not ID_RE.match(str(i)):
            E(i, "id format must be <company_key>-<YYYYMMDD|undated>-<n>")
        if r.get("schema") != 2:
            E(i, "schema must be 2")
        if not str(r.get("company") or "").strip():
            E(i, "empty company")
        if not str(r.get("role") or "").strip():
            E(i, "empty role")
        if r.get("stage") not in STAGE:
            E(i, f"bad stage {r.get('stage')!r}")
        pc = r.get(
            "posting_closed", "absent"
        )  # optional: a no_reply role whose posting no longer accepts applications is Unlikely at once
        if pc != "absent" and pc is not True:
            E(i, "posting_closed must be true, or left out (not false/null/text)")
        elif pc is True and r.get("stage") != "no_reply":
            E(
                i,
                f"posting_closed is only for a no_reply role; stage is {r.get('stage')}: delete posting_closed from this file now that the company has replied or decided",
            )
        elif pc is True and not re.search(
            r"no longer accept|no longer taking|posting closed|posting expired|closed to applications",
            str(r.get("note") or ""),
            re.I,
        ):
            W(
                i,
                "posting_closed without a note saying the posting was seen closed (the owner's word, a screenshot or a platform notice)",
            )
        if r.get("track") not in TRACK:
            E(i, f"bad track {r.get('track')!r}")
        if not isinstance(r.get("referral"), bool):
            E(i, "referral must be true/false")
        if not isinstance(r.get("role_known"), bool):
            E(i, "role_known must be true/false")
        # analysis fields
        if r.get("channel") not in CHANNEL:
            E(i, f"channel must be one of {sorted(CHANNEL)}" + region_hint(r.get("channel")))
        if r.get("channel_basis") not in BASIS:
            E(i, "channel_basis must be stated|inferred|none")
        elif (r.get("channel") == "unknown") != (r.get("channel_basis") == "none"):
            E(i, "channel_basis is none exactly when channel is unknown")
        if r.get("company_type") not in CTYPE:
            E(i, f"company_type must be one of {sorted(CTYPE)}")
        rk = r.get("referral_kind")
        if r.get("referral") and rk not in RKIND:
            E(i, f"referral_kind must be one of {sorted(RKIND)} when referral is true")
        if not r.get("referral") and rk is not None:
            E(i, "referral_kind must be null when referral is false")
        src = r.get("src")
        if not isinstance(src, list) or not src or any(s not in SRC for s in src):
            E(i, "src must be a non-empty list of gmail/user")
        prec = r.get("precision")
        if not isinstance(prec, dict) or any(
            k not in ("applied", "first_reply", "outcome_date") or v not in PREC for k, v in prec.items()
        ):
            E(i, "precision must map applied/first_reply/outcome_date to approx|week|month|estimated")
            prec = {}
        for k in prec:
            if r.get(k) is None:
                W(i, f"precision.{k} is set but {k} is empty")
        if r.get("applied_time") is not None and not TIME_RE.match(str(r["applied_time"])):
            E(i, "applied_time must be HH:MM or null")
        D = {}
        for f in ("applied", "first_reply", "outcome_date", "updated"):
            v = r.get(f)
            if v is None:
                continue
            if not pdate(v):
                E(i, f"{f} is not a YYYY-MM-DD date: {v!r}")
                continue
            if v > today:
                E(i, f"{f} {v} is in the future")
            D[f] = v
        ap, fr, oc = D.get("applied"), D.get("first_reply"), D.get("outcome_date")
        if ap and ap < config.get("window_start"):
            W(i, f"applied {ap} is before the tracking window")
        if ap and fr and fr < ap:
            E(i, "first_reply before applied")
        if ap and oc and oc < ap:
            E(i, "outcome_date before applied")
        if fr and oc and oc < fr:
            E(i, "outcome_date before first_reply")
        st = r.get("stage")
        if st == "no_reply" and not ap:
            E(
                i,
                "no_reply needs an applied date (for an application with no email use the owner's approximate date)",
            )
        if st == "no_reply" and (fr or oc):
            E(i, "no_reply cannot have first_reply/outcome_date (use active)")
        if st == "active" and oc:
            E(i, "active cannot have outcome_date")
        if st == "active" and not fr:
            W(i, "active without first_reply")
        if st in ("rejected", "closed") and not oc and not str(r.get("note") or "").strip():
            W(i, f"{st} without outcome_date and no note saying why")
        if not ap and not str(r.get("note") or "").strip():
            W(i, "application date unknown and no note saying why")
        if r.get("applied") is None and "undated" not in str(i):
            E(i, "undated record must use an -undated- id")
        if ap and ap.replace("-", "") not in str(i):
            E(i, "id date does not match applied")
        steps = r.get("steps")
        if not isinstance(steps, list):
            E(i, "steps must be a list")
            steps = []
        last = None
        for s in steps:
            if not isinstance(s, dict) or s.get("t") not in STEP:
                E(i, f"bad step {s!r}")
                continue
            sd = s.get("d")
            if sd is not None:
                if not pdate(sd):
                    E(i, f"step date {sd!r} invalid")
                    continue
                if sd > today:
                    E(i, f"step date {sd} in the future (log future interviews in note, add the step on the day)")
                if ap and sd < ap:
                    E(i, f"step {sd} before applied")
                if last and sd < last:
                    E(i, "steps out of date order")
                last = sd
            if s["t"] in ("rejected", "closed"):
                if st != s["t"]:
                    E(i, f"{s['t']} step but stage is {st}")
                if sd and oc and sd != oc:
                    E(i, f"{s['t']} step date {sd} != outcome_date {oc}")
            if s["t"] in ("reply", "interview") and sd and fr and sd < fr:
                E(i, f"{s['t']} step {sd} before first_reply {fr}")
            if s["t"] in ("reply", "interview") and st == "no_reply":
                E(i, f"{s['t']} logged but stage is no_reply")
        ck = r.get("company_key", "")
        if not str(i).startswith(ck + "-"):
            E(i, "id must start with company_key")
        if r.get("batch") != str(i).rsplit("-", 1)[0]:
            E(i, "batch must equal id without the trailing -n")
        batches[r.get("batch")].append(r)
        if r.get("role_known"):
            key = (ck, norm(r.get("role")), r.get("applied"))
            if key in seen:
                E(i, f"same company + role + date as {seen[key]} (duplicate application?)")
            seen[key] = i
    known = defaultdict(list)
    for r in rows:
        if r.get("role_known") and pdate(r.get("applied")):
            known[r.get("company_key")].append(r)
    for k, lst in known.items():
        lst = sorted(lst, key=lambda r: r["applied"])
        for a_i, a in enumerate(lst):
            for b in lst[a_i + 1 :]:
                gap = (pdate(b["applied"]) - pdate(a["applied"])).days
                if gap > 30:
                    break
                said = re.compile(r"separate|not a duplicate|two applications|re-?appl", re.I)
                two_reqs = (
                    a.get("req_id") and b.get("req_id") and str(a["req_id"]) != str(b["req_id"])
                )  # different requisitions = two real applications
                if (
                    gap > 0
                    and not two_reqs
                    and title_match(a["role"], b["role"]) == "same"
                    and not said.search(str(a.get("note") or "") + " " + str(b.get("note") or ""))
                ):
                    W(
                        b["id"],
                        f"same title as {a['id']} applied {gap} days earlier: one application logged twice (the owner's report + a receipt)? If both are real, say so in the note",
                    )
    for b, lst in batches.items():
        if len({x.get("company_key") for x in lst}) > 1 or len({x.get("applied") for x in lst}) > 1:
            E(b, "batch mixes companies or dates")
        ns = sorted(
            int(str(x.get("id")).rsplit("-", 1)[1]) for x in lst if str(x.get("id", "")).rsplit("-", 1)[-1].isdigit()
        )
        if ns and ns != list(range(1, len(ns) + 1)):
            W(b, f"batch numbering has gaps {ns}")
    names, types = defaultdict(set), defaultdict(set)
    for r in rows:
        names[r.get("company_key")].add(r.get("company"))
        types[r.get("company_key")].add(r.get("company_type"))
    for k, v in names.items():
        if len(v) > 1:
            E(k, f"company_key maps to several names {sorted(v)}")
    for k, v in types.items():
        if len(v) > 1:
            E(k, f"company_key has several company_type values {sorted(map(str, v))}")
    if meta:
        if meta.get("total") != len(rows):
            E("meta/sync", f"total {meta.get('total')} != {len(rows)} roles")
        win = {k: meta.get(k) for k in ("fresh_days", "ghost_days", "ghost_days_referral", "conv_days")}
        for k, x in win.items():
            if k in meta and (not isinstance(x, int) or isinstance(x, bool) or x <= 0):
                E("meta/sync", f"{k} must be a positive whole number of days, got {x!r}")
        if (
            all(isinstance(win[k], int) for k in ("fresh_days", "ghost_days"))
            and win["fresh_days"] >= win["ghost_days"]
        ):
            E("meta/sync", "fresh_days must be below ghost_days")
        gr = win.get("ghost_days_referral")
        fd = win["fresh_days"] if isinstance(win["fresh_days"], int) else 14
        gd = win["ghost_days"] if isinstance(win["ghost_days"], int) else 45
        if isinstance(gr, int) and not isinstance(gr, bool) and not (fd < gr <= gd):
            E("meta/sync", f"ghost_days_referral {gr} must be above fresh_days and at most ghost_days")
        bs = Counter(r.get("stage") for r in rows)
        if meta.get("by_stage") is not None and dict(meta["by_stage"]) != dict(bs):
            E("meta/sync", f"by_stage {meta['by_stage']} != {dict(bs)}")
    return issues


def validate_leads(leads, roles, today=None):
    """Issues with the lead records, including links to applications that do not exist."""
    today = today or dt.date.today().isoformat()
    issues = []
    E = lambda i, m: issues.append(("ERROR", i, m))
    W = lambda i, m: issues.append(("WARN", i, m))
    rid = {r["id"] for r in roles}
    ident = {}
    for x in leads:
        i = x.get("id", "?")
        for f in LEAD_REQ:
            if f not in x:
                E(i, f"lead missing field {f}")
        if not LEAD_ID_RE.match(str(i)):
            E(i, "lead id must be <company_key>-<YYYYMMDD of the first chat>-<n>")
        if x.get("schema") != 1:
            E(i, "lead schema must be 1")
        if x.get("stage") not in LEAD_STAGE:
            E(i, f"bad lead stage {x.get('stage')!r}")
        if x.get("source") not in LEAD_SOURCE:
            E(i, f"source must be one of {sorted(LEAD_SOURCE)}")
        if x.get("client") is not None and x.get("client") not in CLIENT:
            E(i, f"client must be one of {sorted(CLIENT)}")
        if x.get("track") is not None and x["track"] not in TRACK:
            E(i, f"track must be one of {sorted(TRACK)}")
        if x.get("priority_group") is not None and str(x["priority_group"]) not in ("1", "2", "3"):
            E(i, "priority_group must be 1, 2 or 3")
        if x.get("tier") is not None and str(x["tier"]) not in ("1", "2", "3"):
            E(i, "tier must be 1, 2 or 3 (details go in tier_note)")
        if x.get("decision") is not None and x["decision"] not in DECISION:
            E(i, f"decision must be one of {sorted(DECISION)} or null")
        if x.get("decision") and not pdate(x.get("decision_date")):
            E(i, "decision needs decision_date")
        for f in ("first_seen", "last_seen", "updated"):
            if x.get(f) and (not pdate(x[f]) or x[f] > today):
                E(i, f"{f} must be a past YYYY-MM-DD date")
        idd = str(i).rsplit("-", 2)[-2] if LEAD_ID_RE.match(str(i)) else ""
        if x.get("first_seen") and idd and idd < str(x["first_seen"]).replace("-", ""):
            E(i, "lead id date is before first_seen (ids keep the first chat date; first_seen can only move earlier)")
        if x.get("first_seen") and x.get("last_seen") and x["last_seen"] < x["first_seen"]:
            E(i, "last_seen before first_seen")
        if not str(i).startswith(str(x.get("company_key")) + "-"):
            W(i, "id prefix differs from company_key (client renamed after creation; fine, ids are stable)")
        if (x.get("stage") == "applied") != bool(x.get("role_id")):
            E(i, "stage is applied exactly when role_id is set")
        for d_ in x.get("distinct_from") or []:
            if d_ not in rid:
                E(i, f"distinct_from {d_} not in the tracker")
            if d_ == x.get("role_id"):
                E(i, f"distinct_from {d_} is also its linked role")
        if x.get("role_id") and x["role_id"] not in rid:
            E(i, f"role_id {x['role_id']} not in the tracker")
        if x.get("stage") == "dropped" and x.get("decision") != "skip":
            E(i, "dropped needs a skip decision")
        if x.get("archived") is not None and not (
            isinstance(x["archived"], dict) and pdate(x["archived"].get("d")) and x["archived"].get("reason")
        ):
            E(i, "archived needs {d, reason}")
        for p in x.get("pay") or []:
            if (
                not isinstance(p, dict)
                or p.get("basis") not in PAY_BASIS
                or not p.get("text")
                or p.get("verified") is not True
            ):
                E(
                    i,
                    f"pay entries need text, basis in {sorted(PAY_BASIS)} and verified true (hold unverified pay back): {p!r}",
                )
        if not isinstance(x.get("chats"), list) or not x["chats"] or any("url" not in c for c in x["chats"]):
            E(i, "chats must list the source chat urls")
        k = (x.get("company_key"), frozenset(title_words(x.get("role", "")))) if x.get("role_known", True) else None
        if k and k in ident:
            E(i, f"same company and title as lead {ident[k]} (merge them: superseded_by)")
        if k:
            ident[k] = i
    roles_linked = Counter(x.get("role_id") for x in leads if x.get("role_id"))
    for r, c in roles_linked.items():
        if c > 1:
            E(r, f"{c} leads link to the same application")
    return issues


def validate_postings(ps, roles, today=None):
    """Issues with the postings log and the owner's statuses on postings."""
    today = today or dt.date.today().isoformat()
    issues = []
    E = lambda i, m: issues.append(("ERROR", i, m))
    W = lambda i, m: issues.append(("WARN", i, m))
    rid = {r["id"] for r in roles}
    seen = {}
    ctype = {r["company_key"]: r.get("company_type") for r in roles}
    for x in ps:
        i = x.get("id", "?")
        for f in P_REQ:
            if x.get(f) in (None, ""):
                E(i, f"posting missing field {f}")
        if not LEAD_ID_RE.match(str(i)):
            E(i, "posting id must be <company_key>-<YYYYMMDD seen>-<n>")
        elif x.get("seen_date") and str(i).rsplit("-", 2)[-2] != str(x["seen_date"]).replace("-", ""):
            E(i, "posting id date must equal seen_date")
        if x.get("schema") != 1:
            E(i, "posting schema must be 1")
        for f, ok in P_ENUM.items():
            if x.get(f) is not None and str(x[f]) not in ok:
                E(i, f"{f} {x[f]!r} must be one of {sorted(ok)}" + region_hint(str(x[f])))
        for f in P_DATE:
            if x.get(f) is not None and (not pdate(x[f]) or x[f] > today):
                E(i, f"{f} must be a past YYYY-MM-DD date")
        for f in P_NUM:
            if x.get(f) is not None and not isinstance(x[f], (int, float)):
                E(i, f"{f} must be a number")
        if x.get("decision") and not x.get("decision_date"):
            E(i, "decision needs decision_date")
        if ctype.get(x.get("company_key")) and x.get("company_type") and x["company_type"] != ctype[x["company_key"]]:
            E(
                i,
                f"company_type {x['company_type']} differs from the tracker's {ctype[x['company_key']]} for {x['company_key']} (one type per company)",
            )
        if x.get("tracker_id") and x["tracker_id"] not in rid:
            E(i, f"tracker_id {x['tracker_id']} not in the tracker")
        for d_ in x.get("distinct_from") or []:
            if d_ not in rid:
                E(i, f"distinct_from {d_} not in the tracker")
            if d_ == x.get("tracker_id"):
                E(i, f"distinct_from {d_} is also its linked application")
        if x.get("salary_min") and x.get("salary_max") and x["salary_min"] > x["salary_max"]:
            W(i, "salary_min above salary_max")
        k = (x.get("company_key"), (x.get("link") or "").rstrip("/")) if x.get("link") else None
        if k and k in seen:
            E(i, f"same company and link as posting {seen[k]}")
        if k:
            seen[k] = i
    for x in ps:  # the owner's statuses on postings, kept apart in posting-calls/
        c = x.get("_call")
        if c is None:
            continue
        i = x.get("id", "?")
        if c.get("s") not in CALL_LABEL:
            E(i, f"status {c.get('s')!r} must be one of {sorted(CALL_LABEL)}")
        if not pdate(c.get("d")) or c["d"] > today:
            E(i, "status date must be a past YYYY-MM-DD date")
        if x.get("tracker_id"):
            W(
                i,
                "status on an applied posting (ignored; delete its posting-calls file)",
            )
    for k, c in sorted((getattr(ps, "orphan_calls", None) or {}).items()):
        W(k, "status for a posting not in the log (posting-calls doc left behind)")
    return issues + validate_staleness(ps, today)


def validate_staleness(ps, today):
    """The outdated tag on postings: level likely/potential/null, a checked date not in the future, reasons as a list."""
    out = []
    for x in ps:
        a = x.get("staleness")
        if a is None:
            continue
        i = x.get("id", "?")
        if not isinstance(a, dict):
            out.append(("ERROR", i, "staleness must be an object"))
            continue
        if a.get("level") not in (None, "likely", "potential"):
            out.append(("ERROR", i, f"staleness level {a.get('level')!r} must be likely, potential or null"))
        if not pdate(a.get("checked")) or a["checked"] > today:
            out.append(("ERROR", i, "staleness checked must be a past YYYY-MM-DD date"))
        if not isinstance(a.get("reasons", []), list) or not isinstance(a.get("evidence", []), list):
            out.append(("ERROR", i, "staleness reasons and evidence must be lists"))
        if a.get("level") and not a.get("reasons"):
            out.append(("WARN", i, "an outdated tag should say why"))
    return out


def doctor(path, rows, meta, leads, today, opt):
    """Cross-store consistency after a sync: are the reports built from exactly this data, and are the ledgers fresh?

    ``opt`` may name ``doc``, ``brief``, ``csv`` and ``postings-csv`` files; by default the files in
    ``<path>/reports/`` are checked when they exist. Returns ``[(level, message)]``."""
    out = []
    E = lambda m: out.append(("ERROR", m))  # noqa: E731
    W = lambda m: out.append(("WARN", m))  # noqa: E731
    rep = os.path.join(path, "reports")
    std = {"doc": "tracker.md", "brief": "brief.md", "csv": "applications.csv", "postings-csv": "postings.csv"}
    files = {
        k: opt.get(k) or (os.path.join(rep, f) if os.path.exists(os.path.join(rep, f)) else None)
        for k, f in std.items()
    }
    data_hash = content_hash(path)
    if files["postings-csv"]:
        with open(files["postings-csv"], encoding="utf-8") as f:
            n_csv = len(list(csv.DictReader(f)))
        n_db = len(load_postings(path, meta))
        if n_csv != n_db:
            E(f"postings CSV has {n_csv} rows, data folder {n_db}")
    if files["csv"]:
        with open(files["csv"], encoding="utf-8") as f:
            rs = list(csv.DictReader(io.StringIO(f.read())))
        if len(rs) != len(rows):
            E(f"CSV has {len(rs)} rows, data folder {len(rows)}")
        if rs and {r["last_synced"] for r in rs} != {meta.get("synced")}:
            E(f"CSV last_synced {sorted({r['last_synced'] for r in rs})} != meta/sync.synced {meta.get('synced')}")
        if rs and {r["data_hash"] for r in rs} != {data_hash}:
            E(f"CSV was built from data {sorted({r['data_hash'] for r in rs})}, the data is now {data_hash} (rebuild)")
        if {r["id"] for r in rs} != {r["id"] for r in rows}:
            E("CSV ids differ from the record ids")
    for lbl in ("brief", "doc"):
        if not files[lbl]:
            continue
        with open(files[lbl], encoding="utf-8") as f:
            d = f.read()
        m = re.search(r"data ([0-9a-f]{12}), (\d+) roles", d)
        if not m:
            E(f"{lbl}: header has no 'data <hash>, N roles'")
            continue
        if m.group(1) != data_hash:
            E(f"{lbl}: built from data {m.group(1)}, the data is now {data_hash} (rebuild after editing records)")
        if int(m.group(2)) != len(rows):
            E(f"{lbl}: {m.group(2)} roles in the header, the data has {len(rows)}")
        if f"**Last synced:** {meta.get('synced')}" not in d:
            E(f"{lbl}: Last synced differs from meta/sync.synced {meta.get('synced')}")
        for x in leads:
            if x["stage"] in ("open", "talking") and x["company"] not in d:
                E(f"{lbl}: lead {x['id']} ({x['company']}) missing from the report")
    sp = os.path.join(rep, "status.json")
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f:
            st = json.load(f)
        if st.get("content_hash") != data_hash:
            E(f"reports/status.json describes data {st.get('content_hash')}, the data is now {data_hash}")
    T_ = dt.date.fromisoformat(today)
    for name, field in (("gmail-ledger", "last_sweep"), ("chat-ledger", "last_pull")):
        if not os.path.exists(os.path.join(path, "meta", name + ".json")):
            W(f"meta/{name} not in the data folder")
            continue
        L_ = load_ledger(path, name, "threads" if name == "gmail-ledger" else "chats")
        v_ = str(L_.get(field) or "")[:10]
        if not pdate(v_):
            W(f"meta/{name}.{field} missing (no sweep or pull recorded yet)")
            continue
        age = (T_ - pdate(v_)).days
        if age > 16:
            W(f"meta/{name}.{field} is {age} days old (sync about fortnightly)")
        if name == "chat-ledger":
            ids = {x["id"] for x in leads}
            for cid, c in (L_.get("chats") or {}).items():
                for lid in c.get("leads", []):
                    if lid not in ids:
                        E(f"chat-ledger {cid} points at lead {lid}, which is not in the data")
    return out
