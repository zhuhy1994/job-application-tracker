"""Leads: roles the owner researched in a conversation, applied to or not.

Research happens in many places (a chat with an AI assistant, an agent session, a recruiter call written up as
notes). Each research conversation produces *candidate* leads; :func:`lead_plan` turns them into lead records.
The code calls each source conversation a "chat": anything with a stable ``url`` (or other unique id), a
``title`` and an ``updated_at`` timestamp works.

A lead **never counts as an application**. Applications come only from email receipts or the owner's own report.
When both exist, :func:`lead_plan` links the lead to its application (``role_id``, stage ``applied``).

The design goal is that the order of events does not matter and repeats are free:

* **Idempotent.** A conversation already read at the same ``updated_at`` (``meta/chat-ledger.json``) is skipped
  unread, and a plan whose result equals the stored records writes nothing.
* **Order-independent.** Research first then receipt, or receipt first then research, end in the same records.
  An older conversation processed late never overwrites fields set by a newer one.
* **Ask, never guess.** A similar but not identical title, an unknown title, or an old application with the same
  title becomes a question for the owner, never an automatic link or merge.
* **Only stated facts.** A decision ("apply", "skip") is recorded only when the owner said it; a pay figure only
  when its source is verified. Anything else is held back as a question.
"""

import datetime as dt
import json
import re

from . import config
from .matching import company_key_of, slug, title_match
from .rules import norm, pdate
from .store import save_record

LEAD_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*-\d{8}-\d+$")


# open = looked at; talking = in contact before applying; applied = linked to an application; dropped = skipped
LEAD_STAGE = {"open": 0, "talking": 1, "applied": 2, "dropped": 3}


LEAD_SOURCE = {"posting", "recruiter", "referral", "company"}


DECISION = {"apply", "hold", "skip"}


PAY_BASIS = {"posted", "recruiter", "owner", "secondary"}  # who stated a pay figure


CLIENT = {"named", "recruiter_said", "unknown"}  # how sure the employer is (agency postings hide it)


LEAD_REQ = [
    "schema",
    "company",
    "company_key",
    "role",
    "role_known",
    "source",
    "first_seen",
    "last_seen",
    "stage",
    "chats",
    "updated",
]


LEAD_LISTS_UNION = ("pay", "cv_notes", "distinct_from")  # facts accumulate across chats


LEAD_LISTS_LATEST = ("open_questions",)  # current state: the newest chat's list wins


LEAD_SCALARS = (
    "company",
    "company_key",
    "role",
    "role_known",
    "link",
    "req_id",
    "source",
    "via",
    "client",
    "tier",
    "tier_note",
    "track",
    "priority_group",
    "requirements",
    "process",
    "note",
)


# A lead links to an application automatically only when the application came within this many days of the lead
# being first seen; an older application with the same title may be an earlier attempt, so it becomes a question.
LINK_WINDOW = 30


def chat_id(url):
    """The stable id of a source conversation: the last segment of its url."""
    return str(url).rstrip("/").rsplit("/", 1)[-1]


def ts_norm(ts):
    """Any ISO timestamp ('...Z', '...+00:00', with or without microseconds) -> 'YYYY-MM-DDTHH:MM:SS.ffffffZ' in UTC,
    so plain string comparison is time order (tools return +00:00 with microseconds; hand-written values often end in Z).
    """
    if not ts:
        return ""
    t = dt.datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def local_date(ts):
    """The owner's calendar date of a timestamp (17:00 UTC is already the next day at UTC+8)."""
    return dt.datetime.fromisoformat(ts_norm(ts).replace("Z", "+00:00")).astimezone(config.tz()).date().isoformat()


def keys_for(lead):
    """Company keys a matching role may sit under: the employer, plus the agency when the owner applied through it."""
    ks = {lead["company_key"], company_key_of(lead["company"]), slug(lead["company"])}
    if lead.get("via"):
        agency = re.split(r"\s*\(", lead["via"])[0]
        ks |= {company_key_of(agency), slug(agency)}
    return ks


def at_company(lead, role):
    """Was this application sent to the lead's (or posting's) company, or to the agency it came through?"""
    ks = keys_for(lead)
    return role["company_key"] in ks or company_key_of(role["company"]) in ks


def days_apart(lead, role):
    """Days between first seeing the job and applying; 9999 when either date is missing."""
    a, fs = pdate(role.get("applied")), pdate(lead.get("first_seen"))
    return abs((a - fs).days) if (a and fs) else 9999


def find_role(lead, roles):
    """Match one lead against the applications: ``('link', role_id)``, ``('ask', [questions])`` or ``('none', [])``.

    A link needs the same company (or the agency in ``via``), the same title by meaning, an application within
    ``LINK_WINDOW`` days of ``first_seen``, and no equally close second candidate. Anything less certain (a
    similar title, an unknown title, an old application) is a question."""
    same, maybe = [], []
    for r in roles:
        if not at_company(lead, r):
            continue
        if r["id"] in (lead.get("distinct_from") or []):
            continue  # the owner already said this application is a different job: never ask again
        if not lead.get("role_known", True) or not r.get("role_known"):
            maybe.append((r, "title unknown on one side"))
            continue
        m = title_match(lead["role"], r["role"])
        if m == "same":
            same.append(r)
        elif m == "maybe":
            maybe.append((r, "similar title"))
    if same:

        def gap(r):
            return days_apart(lead, r)

        same.sort(key=lambda r: (gap(r), r["id"]))
        best = same[0]
        if gap(best) <= LINK_WINDOW and (len(same) == 1 or gap(same[1]) > gap(best)):
            return "link", best["id"]
        return "ask", [
            f"{lead['company']} — {lead['role']}: same title applied {r.get('applied') or 'undated'} ({r['id']}); "
            f"is the lead that application, or a new one?"
            for r in same[:3]
        ]
    if maybe:
        return "ask", [
            f"{lead['company']} — {lead['role']}: may be {r['role']} applied {r.get('applied') or 'undated'} ({r['id']}, {why})"
            for r, why in maybe[:3]
        ]
    return "none", []


def _uniq(items):
    """Keep the first of each item, comparing text by :func:`norm`."""
    seen, out = set(), []
    for x in items:
        k = norm(x.get("text") if isinstance(x, dict) else x)
        if k and k not in seen:
            seen.add(k)
            out.append(x)
    return out


def _stage(lead):
    """A lead's stage follows from its facts: linked -> applied, skip decision -> dropped."""
    if lead.get("role_id"):
        return "applied"
    if lead.get("decision") == "skip":
        return "dropped"
    return lead.get("stage") if lead.get("stage") in ("open", "talking") else "open"


def merge_lead(old, cand, chat):
    """The lead after adding one conversation's facts. Lists of facts (pay, CV notes) accumulate; single values and
    the open-questions list take the newest conversation's version; an older conversation only fills gaps. A title
    is never renamed into a different job."""
    new = copy_lead(old)
    newer = ts_norm(chat["updated_at"]) >= max([ts_norm(c.get("seen", "")) for c in old.get("chats", [])] or [""])
    for f in LEAD_SCALARS:
        v = cand.get(f)
        if v in (None, "", []):
            continue
        if f == "role" and old.get("role") and title_match(old["role"], v) == "no":
            continue  # never rename into another job
        if newer or new.get(f) in (None, ""):
            new[f] = v
    for f in LEAD_LISTS_UNION:
        new[f] = _uniq((old.get(f) or []) + (cand.get(f) or []))
    for f in LEAD_LISTS_LATEST:
        if newer and cand.get(f) is not None:
            new[f] = list(cand[f])
    if cand.get("decision") and newer:
        new["decision"] = cand["decision"]
        new["decision_date"] = cand.get("decision_date") or local_date(chat["updated_at"])
    new["first_seen"] = min(x for x in (old.get("first_seen"), cand.get("first_seen")) if x)
    new["last_seen"] = max(x for x in (old.get("last_seen"), cand.get("last_seen") or cand.get("first_seen")) if x)
    if cand.get("stage") == "talking" and LEAD_STAGE.get(new.get("stage"), 0) < 1:
        new["stage"] = "talking"
    cs = {c["url"]: c for c in old.get("chats", [])}
    cs[chat["url"]] = {
        "url": chat["url"],
        "title": chat.get("title", ""),
        "seen": max(ts_norm(chat["updated_at"]), ts_norm(cs.get(chat["url"], {}).get("seen", ""))),
    }
    new["chats"] = sorted(cs.values(), key=lambda c: c["seen"])
    new["stage"] = _stage(new)
    return new


def copy_lead(d):
    """Deep copy without the ``_`` helper keys."""
    return json.loads(json.dumps({k: v for k, v in d.items() if not k.startswith("_")}))


def lead_plan(cands, roles, leads, ledger, today, pulled_at=None):
    """Turn candidate leads extracted from conversations into record writes.

    ``cands``: ``[{"chat": {"url", "title", "updated_at"}, "kind": "lead" | "none", "leads": [{company, role, ...}]}]``

    Returns ``{"writes": [...], "asks": [...], "skipped": [...], "ledger": <new chat ledger>}``. Steps:

    1. Skip conversations the ledger has already seen at the same ``updated_at``.
    2. For each candidate: hold back unverified pay and unstated decisions (as asks); find the existing lead with
       the same company and the same title by meaning and merge into it, or create a new lead (asking when a
       similar title exists from another conversation).
    3. Reconcile every lead with the applications: link when :func:`find_role` is sure, ask when it is not, and
       ask about an "apply" decision with no application after 7 days.
    4. Emit a write only for records that actually changed.

    With no candidates it does step 3 alone: run it after every Gmail sweep."""
    L = {x["id"]: copy_lead(x) for x in leads}
    orig = {k: json.dumps(v, sort_keys=True) for k, v in L.items()}
    led = json.loads(json.dumps(ledger or {}))
    led.setdefault("chats", {})
    asks, skipped = [], []
    for c in sorted(cands, key=lambda c: ts_norm(c["chat"]["updated_at"])):
        chat = dict(c["chat"], updated_at=ts_norm(c["chat"]["updated_at"]))
        cid = chat_id(chat["url"])
        prev = led["chats"].get(cid)
        if prev and ts_norm(prev.get("updated_at", "")) >= chat["updated_at"]:
            skipped.append(f"{chat.get('title', cid)}: unchanged since {prev['updated_at'][:16]}")
            continue
        got = []
        for raw in c.get("leads") or []:
            cand = dict(raw)
            cand["company_key"] = cand.get("company_key") or company_key_of(cand["company"])
            cand.setdefault("first_seen", local_date(chat["updated_at"]))
            cand.setdefault("last_seen", local_date(chat["updated_at"]))
            cand.setdefault("role_known", bool(str(cand.get("role") or "").strip()))
            if not cand["role_known"]:
                cand["role"] = cand.get("role") or "title unknown"
            held = [p for p in cand.get("pay") or [] if not p.get("verified", False)]
            cand["pay"] = [p for p in cand.get("pay") or [] if p.get("verified", False)]
            for p in held:
                asks.append(f"{cand['company']}: unverified pay held back, confirm to record: {p.get('text')}")
            if cand.get("decision") and not cand.get("decision_stated"):
                asks.append(f"{cand['company']}: decision '{cand['decision']}' not stated by the owner; not recorded")
                cand.pop("decision")
            hits = [
                x
                for x in L.values()
                if x["company_key"] == cand["company_key"]
                and x["id"] not in got  # leads from one conversation are separate roles
                and title_match(x["role"], cand["role"]) == "same"
                and x.get("role_known", True)
                and cand["role_known"]
            ]
            near = [
                x
                for x in L.values()
                if x["company_key"] == cand["company_key"]
                and x not in hits
                and chat["url"] not in [c_["url"] for c_ in x.get("chats", [])]
                and (
                    title_match(x["role"], cand["role"]) == "maybe"
                    or not (x.get("role_known", True) and cand["role_known"])
                )
            ]
            if len(hits) > 1:
                asks.append(
                    f"{cand['company']} — {cand['role']}: matches several leads {[x['id'] for x in hits]}; not written"
                )
                continue
            if hits:
                x = merge_lead(hits[0], cand, chat)
                L[x["id"]] = x
                got.append(x["id"])
            else:
                if near:
                    asks.append(
                        f"{cand['company']} — {cand['role']}: created as a new lead; same as {[x['id'] + ' (' + x['role'] + ')' for x in near]}? "
                        "If yes, say so and the newer one is marked superseded"
                    )
                day = cand["first_seen"].replace("-", "")
                base = f"{cand['company_key']}-{day}-"
                n = 1 + max(
                    [int(k.rsplit("-", 1)[1]) for k in L if k.startswith(base) and k.rsplit("-", 1)[1].isdigit()] or [0]
                )
                x = merge_lead(
                    {
                        "schema": 1,
                        "id": base + str(n),
                        "stage": "open",
                        "chats": [],
                        "first_seen": cand["first_seen"],
                        "last_seen": cand["last_seen"],
                        "role_id": None,
                        "decision": None,
                    },
                    cand,
                    chat,
                )
                L[x["id"]] = x
                got.append(x["id"])
        led["chats"][cid] = {
            "title": chat.get("title", ""),
            "updated_at": chat["updated_at"],
            "kind": c.get("kind", "lead" if got else "none"),
            "leads": sorted(set(got) | set((prev or {}).get("leads", []))),
        }
    # link to applications (also the whole reconcile step after a Gmail sweep)
    rid = {r["id"] for r in roles}
    for x in L.values():
        if x.get("role_id") and x["role_id"] in rid:
            x["stage"] = _stage(x)
            continue
        if x.get("role_id") and x["role_id"] not in rid:
            asks.append(f"{x['id']}: linked role {x['role_id']} no longer exists; link cleared")
            x["role_id"] = None
        verdict, info = find_role(x, roles)
        if verdict == "link":
            x["role_id"] = info
        elif verdict == "ask" and x.get("stage") != "dropped" and not x.get("archived"):
            asks.extend(info)  # archived: the owner said to stop tracing it
        x["stage"] = _stage(x)
        dd = pdate(x.get("decision_date"))
        if (
            x["stage"] != "applied"
            and x.get("decision") == "apply"
            and dd
            and (dt.date.fromisoformat(today) - dd).days >= 7
        ):
            asks.append(
                f"{x['company']} — {x['role']}: decided to apply on {x['decision_date']} but no receipt has arrived; applied (and where)?"
            )
    writes = []
    for k, x in sorted(L.items()):
        if orig.get(k) == json.dumps(x, sort_keys=True):
            continue
        x["updated"] = today
        col = next((y.get("_col") for y in leads if y["id"] == k), None) or "leads-" + x["first_seen"][:4]
        writes.append(
            {
                "op": "set",
                "collection": col,
                "doc_id": k,
                "data": {f: v for f, v in x.items() if f != "id"},
                "new": k not in orig,
            }
        )
    led["last_pull"] = max(
        [ts_norm(c["chat"]["updated_at"]) for c in cands]
        + [ts_norm(led.get("last_pull", "")), ts_norm(pulled_at) if pulled_at else ""]
    )
    for v_ in led["chats"].values():
        v_["updated_at"] = ts_norm(v_.get("updated_at"))
    return {"writes": writes, "asks": list(dict.fromkeys(asks)), "skipped": skipped, "ledger": led}


def supersede_lead(path, leads, keep, drop, today):
    """The owner confirmed two leads are one role: fold ``drop`` into ``keep`` and hide ``drop`` (``superseded_by``).
    Nothing is deleted, so the merge can be undone by removing ``superseded_by``."""
    L_ = {x["id"]: x for x in leads}
    if keep not in L_ or drop not in L_ or keep == drop:
        raise SystemExit("supersede-lead needs two different existing lead ids")
    k, d = copy_lead(L_[keep]), copy_lead(L_[drop])
    for f in LEAD_LISTS_UNION:
        k[f] = _uniq((k.get(f) or []) + (d.get(f) or []))
    cs = {c["url"]: c for c in d.get("chats", []) + k.get("chats", [])}
    k["chats"] = sorted(cs.values(), key=lambda c: c.get("seen", ""))
    k["first_seen"] = min(k["first_seen"], d["first_seen"])
    k["last_seen"] = max(k["last_seen"], d["last_seen"])
    if not k.get("role_id") and d.get("role_id"):
        k["role_id"] = d["role_id"]
    d["role_id"] = None
    d["superseded_by"] = keep
    d["stage"] = "open" if d.get("decision") != "skip" else "dropped"
    k["stage"] = _stage(k)
    k["updated"] = d["updated"] = today
    for x in (k, d):
        save_record(path, L_[x["id"]]["_col"], x["id"], x)
    return [keep, drop]
