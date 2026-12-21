"""The postings log: every job posting assessed in a search round, applied to or not.

A search round (a person or an agent scanning job sites) ends with a CSV block, one row per posting with the
columns in ``POSTING_COLS``. ``postings-import`` turns those rows into one record per posting in
``postings-<year>/``. The log records the market the owner sees: what was posted, at what pay, how it was rated,
and what was decided. It never counts as an application or a lead.

Imports are **idempotent**: a row that matches a posting already in the log (same company, and the same link,
requisition id, or title by meaning) only fills empty fields and updates the decision. Nothing is overwritten with
a blank and nothing is duplicated, so importing the same block twice writes nothing.
"""

import csv
import io
import json

from .leads import copy_lead, find_role
from .matching import company_key_of, title_match
from .rules import CTYPE, TRACK

POSTING_COLS = [
    "seen_date",
    "round",
    "company",
    "company_key",
    "company_type",
    "industry",
    "role",
    "link",
    "req_id",
    "site",
    "source_type",
    "posted",
    "posted_basis",
    "repost",
    "priority_group",
    "track",
    "level_hint",
    "tier",
    "duplicate_verdict",
    "salary_min",
    "salary_max",
    "salary_period",
    "salary_source",
    "scheme",
    "years_required",
    "decision",
    "decision_reason",
    "tracker_id",
]


P_ENUM = {
    "company_type": CTYPE,
    "source_type": {"employer_site", "aggregator"},
    "posted_basis": {"stated", "decoded_id", "unknown"},
    "repost": {"yes", "no", "unknown"},
    "priority_group": {"1", "2", "3", "outside"},
    "track": set(TRACK),
    "level_hint": {"trainee", "junior", "mid", "senior", "unclear"},
    "tier": {"1", "2", "3"},
    "duplicate_verdict": {"skip", "caution", "new"},
    "salary_period": {"month", "year"},
    "salary_source": {"posting", "recruiter", "benchmark"},
    "scheme": {"none", "unknown"},  # a region preset adds its hiring schemes (config.activate)
    "decision": {"apply", "skip", "hold"},
}


P_NUM = ("salary_min", "salary_max", "years_required")


P_DATE = ("seen_date", "posted", "decision_date")


P_REQ = ["schema", "seen_date", "round", "company", "company_key", "role", "source", "updated"]


P_FILL = [c for c in POSTING_COLS if c not in ("decision", "decision_reason", "tracker_id")]


# The owner's own status on a posting they have not applied to (kept apart, in posting-calls/<posting id>.json).
CALL_LABEL = {"not_fit": "Not a good fit", "not_now": "Not applying now", "gone": "No longer available"}


def owner_status(x):
    """The status the owner set, only for a posting not applied to; None otherwise."""
    c = x.get("_call")
    return c if c and not x.get("tracker_id") and c.get("s") in CALL_LABEL else None


def posting_from_row(row, today, source):
    """One CSV row as a clean posting dict: blanks become None, numbers become numbers, and "pending" means no
    decision (the owner does not owe a call on every posting)."""
    p = {}
    for c in POSTING_COLS + ["decision_date"]:
        v = row.get(c)
        v = None if v is None or str(v).strip() == "" else str(v).strip()
        if c in P_NUM and v is not None:
            try:
                v = int(float(v)) if float(v) == int(float(v)) else float(v)
            except ValueError:
                pass
        p[c] = v
    if (p.get("decision") or "").lower() in ("pending", "none", "n/a"):
        p["decision"] = None
    if p.get("decision"):
        p["decision"] = p["decision"].lower()
        p["decision_date"] = p.get("decision_date") or today
    p["company_key"] = p.get("company_key") or company_key_of(p.get("company") or "")
    p["schema"] = 1
    p["source"] = source
    p["updated"] = today
    return p


def same_posting(a, b):
    """Same company, and the same link, the same requisition id, or (when not both have links) the same title."""
    if a["company_key"] != b["company_key"]:
        return False
    if a.get("link") and b.get("link") and a["link"].rstrip("/") == b["link"].rstrip("/"):
        return True
    if a.get("req_id") and b.get("req_id") and str(a["req_id"]) == str(b["req_id"]):
        return True
    return title_match(a.get("role") or "", b.get("role") or "") == "same" and not (a.get("link") and b.get("link"))


def import_postings(rows, existing, today, source, roles=()):
    """``(writes, report)`` for a batch of CSV rows. Existing postings are matched, never duplicated; a match only
    fills empty fields and the decision. A company already in the tracker keeps the tracker's company_type, so a
    company has one type everywhere."""
    ctype = {r["company_key"]: r.get("company_type") for r in roles}
    P = {x["id"]: copy_lead(x) for x in existing}
    orig = {k: json.dumps(v, sort_keys=True) for k, v in P.items()}
    cols = {x["id"]: x.get("_col") for x in existing}
    report = []
    for row in rows:
        c = posting_from_row(row, today, source)
        if ctype.get(c["company_key"]) and c.get("company_type") != ctype[c["company_key"]]:
            report.append(
                f"TYPE   {c['company']}: company_type {c.get('company_type')} -> {ctype[c['company_key']]} (the tracker's)"
            )
            c["company_type"] = ctype[c["company_key"]]
        hit = next((x for x in P.values() if same_posting(x, c)), None)
        if hit:
            for f in P_FILL:
                if hit.get(f) in (None, "") and c.get(f) not in (None, ""):
                    hit[f] = c[f]
            for f in ("decision", "decision_reason", "decision_date", "tracker_id"):
                if c.get(f) not in (None, ""):
                    hit[f] = c[f]
            report.append(f"MATCH  {hit['id']}: {c['company']} — {c['role']}")
            continue
        day = (c.get("seen_date") or today).replace("-", "")
        base = f"{c['company_key']}-{day}-"
        n = 1 + max(
            [int(k.rsplit("-", 1)[1]) for k in P if k.startswith(base) and k.rsplit("-", 1)[1].isdigit()] or [0]
        )
        c["id"] = base + str(n)
        P[c["id"]] = c
        cols[c["id"]] = "postings-" + day[:4]
        report.append(f"NEW    {c['id']}: {c['company']} — {c['role']}")
    writes = []
    for k, x in sorted(P.items()):
        if orig.get(k) == json.dumps(x, sort_keys=True):
            continue
        x["updated"] = today
        writes.append(
            {
                "op": "set",
                "collection": cols[k],
                "doc_id": k,
                "data": {f: v for f, v in x.items() if f != "id"},
                "new": k not in orig,
            }
        )
    return writes, report


def link_postings(postings, roles, today):
    """``(writes, report)`` linking postings the owner then applied to. A Gmail sweep adds applications but never
    touches the postings log, so a posting seen in a search round and applied to later would stay "Not applied".

    Only an unlinked posting with no decision yet is considered, with the same certainty rule as a lead
    (:func:`tracker.leads.find_role`: same company, same title by meaning, applied within ``LINK_WINDOW`` days)
    plus one more condition: the application is dated on or after the day the posting was seen. A certain match
    sets ``tracker_id`` and the decision ``apply`` dated on the application day; anything less certain is a
    ``ASK`` line for the owner and writes nothing."""
    writes, report = [], []
    for x in postings:
        if x.get("tracker_id") or x.get("decision"):
            continue
        seen = x.get("seen_date") or ""
        probe = {
            "company": x.get("company") or "",
            "company_key": x.get("company_key") or "",
            "role": x.get("role") or "",
            "first_seen": seen,
            "role_known": bool(x.get("role")),
        }
        later = [r for r in roles if not seen or not r.get("applied") or r["applied"] >= seen]
        verdict, info = find_role(probe, later)
        if verdict == "link":
            role = next(r for r in later if r["id"] == info)
            y = copy_lead(x)
            y.update(tracker_id=info, decision="apply", decision_date=role.get("applied") or today, updated=today)
            writes.append({"op": "set", "collection": x["_col"], "doc_id": x["id"], "data": y, "new": False})
            report.append(f"LINK   {x['id']} -> {info}: {x.get('company')} — {x.get('role')}")
        elif verdict == "ask":
            report.extend(f"ASK    posting {x['id']}: " + q for q in info)
    return writes, report


AGE_LABEL = {"likely": "Likely outdated", "potential": "Potentially outdated"}


def postings_csv(ps):
    """The whole log as CSV, newest first, with the outdated tag and the owner's status as extra columns."""
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    cols = ["id"] + POSTING_COLS + ["decision_date", "source", "updated"]
    w.writerow(cols + ["outdated", "outdated_reasons", "outdated_checked", "owner_status", "owner_status_date"])
    for x in sorted(ps, key=lambda x: (x.get("seen_date") or "", x["id"]), reverse=True):
        a = x.get("staleness") or {}
        h = owner_status(x) or {}
        w.writerow(
            ["" if x.get(c) is None else x.get(c) for c in cols]
            + [
                AGE_LABEL.get(a.get("level"), ""),
                "; ".join(a.get("reasons") or []) if a.get("level") else "",
                a.get("checked") or "",
                CALL_LABEL.get(h.get("s"), ""),
                h.get("d") or "",
            ]
        )
    return out.getvalue()
