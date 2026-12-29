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

from .leads import LINK_WINDOW, at_company, copy_lead, days_apart, find_role
from .matching import company_key_of, same_opening, title_match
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

    A link says "the owner applied to this job" and nobody looks at it first, so it is made only when nothing speaks
    against it. A wrong link hides a job the owner never applied to; a question costs one answer. The rule:

    1. Look only at postings with no link and no decision, and at applications to the same company dated on or after
       the day the posting was seen, leaving out any the owner said is a different job (``distinct_from``).
    2. An application **fits** when both carry the same requisition id, or when no word tells the two titles apart
       (:func:`tracker.matching.same_opening`) and it was sent within ``LINK_WINDOW`` days. The nearest date wins.
       Different requisition ids prove nothing: a job board and the employer number the same job differently.
    3. One application answers one posting. When it fits several postings, or another posting already has it, that
       is a question.
    4. Titles that are only alike ("Platform Analyst" and "Platform Engineer") are a question, never a link. When
       another posting already has that application there is nothing to ask: it is accounted for.

    A link sets ``tracker_id`` and the decision ``apply`` dated on the application day; a question is an ``ASK`` line
    and writes nothing. Two answers stop a question from coming back: the owner's own status on the posting (they
    did not apply), and the application's id in the posting's ``distinct_from``."""
    taken = {x["tracker_id"]: x["id"] for x in postings if x.get("tracker_id")}
    todo, fits = [], {}
    for x in postings:
        if x.get("tracker_id") or x.get("decision"):
            continue
        seen, distinct = x.get("seen_date") or "", x.get("distinct_from") or []
        probe = {
            "company": x.get("company") or "",
            "company_key": x.get("company_key") or "",
            "role": x.get("role") or "",
            "first_seen": seen,
            "role_known": bool(x.get("role")),
            "distinct_from": distinct,
        }
        later = [
            r for r in roles if (not seen or not r.get("applied") or r["applied"] >= seen) and r["id"] not in distinct
        ]
        best = _fitting(probe, x.get("req_id"), later)
        only = best[0] if len(best) == 1 else None
        if only:
            fits.setdefault(only["id"], []).append(x["id"])
        todo.append((x, probe, later, only))
    sure = {rid: ids[0] for rid, ids in fits.items() if len(ids) == 1 and rid not in taken}
    writes, report = [], []
    for x, probe, later, only in todo:
        name = f"{x.get('company')} — {x.get('role')}"
        if only and sure.get(only["id"]) == x["id"]:
            y = copy_lead(x)
            y.update(tracker_id=only["id"], decision="apply", decision_date=only.get("applied") or today, updated=today)
            writes.append({"op": "set", "collection": x["_col"], "doc_id": x["id"], "data": y, "new": False})
            report.append(f"LINK   {x['id']} -> {only['id']}: {name}")
        elif owner_status(x):
            continue  # the owner already said what they did about this posting
        elif only:
            others = [taken[only["id"]]] if only["id"] in taken else [i for i in fits[only["id"]] if i != x["id"]]
            report.append(
                f"ASK    posting {x['id']}: {name}: the application of {only.get('applied') or 'unknown date'} "
                f"({only['id']}) also fits posting {', '.join(others)}; which one is it, or are they the same ad?"
            )
        else:
            free = [r for r in later if r["id"] not in taken and r["id"] not in sure]
            verdict, info = find_role(probe, free)
            if verdict == "link":  # the same job by meaning, but a word differs: the owner decides
                r = next(r for r in free if r["id"] == info)
                info = [f"{name}: may be {r['role']} applied {r.get('applied') or 'undated'} ({r['id']}, close title)"]
            report.extend(f"ASK    posting {x['id']}: " + q for q in info)
    return writes, report


def _fitting(probe, req_id, roles):
    """The applications that certainly answer a posting (rule 2 of :func:`link_postings`), nearest date only: one, or
    several when they tie."""
    here = [r for r in roles if at_company(probe, r)]
    same_id = [r for r in here if req_id and r.get("req_id") and str(r["req_id"]) == str(req_id)]
    fit = same_id or [
        r
        for r in here
        if probe["role_known"]
        and r.get("role_known")
        and days_apart(probe, r) <= LINK_WINDOW
        and same_opening(probe["role"], r["role"])
    ]
    near = min([days_apart(probe, r) for r in fit] or [0])
    return [r for r in fit if days_apart(probe, r) == near]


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
