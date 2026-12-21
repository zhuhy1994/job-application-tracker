"""The recommendations ledger: where the last pull of the job-alert label stopped, and every listing already judged.

Job boards mail their alerts and "recommended for you" lists to one Gmail label (profile ``search.reco_label``).
Most listings in those emails are irrelevant, so a search round reads them cheaply and in increments, and this
ledger, ``meta/reco-ledger.json``, remembers what it has already done:

``last_pull``
    UTC time the last pull finished.
``last_email_at``
    UTC time of the newest email read in that pull. The next pull lists only threads from one day before it, so an
    email that arrived late in Gmail is not missed, and skips threads it already holds with the same message count.
``threads``
    ``{thread_id: {"d": date read, "n": message count}}``.
``seen``
    ``{key: {"d": date, "verdict": ...}}`` for every listing judged, kept or not. The key is the posting's link
    without its query string or fragment (tracking parameters change between emails), or ``company|title`` in lower
    case when the email gives no usable link.

The agent never edits the file by hand: ``reco record`` merges a small update file into it, refuses bad values and
never moves ``last_email_at`` backwards. ``reco status`` prints the Gmail search to run next, and ``reco check``
says which listings were already seen or logged, before anything is opened.
"""

import datetime as dt
import json
import os
import re
from urllib.parse import urlsplit, urlunsplit

from . import config
from .store import read_json, write_json

LEDGER = os.path.join("meta", "reco-ledger.json")
# Why a listing was not kept (or that it was). Owner-specific reasons go in the note, not in new verdicts, so every
# owner's ledger reads the same way.
VERDICTS = {
    "kept",  # assessed in full and written to the round's postings log
    "too_senior",  # the stated minimum experience is above the owner's limit
    "wrong_location",  # not based where the owner searches
    "out_of_scope",  # outside the owner's groups (title, duties or an exclusion in their search file)
    "ghost_or_scam",  # closed, expired, reposted for months, hidden agency client, asks for fees or ID numbers
    "duplicate",  # already applied to, or already in the postings log
    "unreadable",  # the page needed a sign-in or would not open; logged as a search issue
}
_TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2})?(\.\d+)?Z$")


def empty():
    return {"last_pull": None, "last_email_at": None, "threads": {}, "seen": {}}


def load(path):
    """The ledger in the data folder ``path``, or an empty one when the owner has not pulled yet."""
    full = os.path.join(path, LEDGER)
    return read_json(full) if os.path.exists(full) else empty()


def key(link=None, company=None, title=None):
    """The ledger key for one listing (see the module docstring). Returns ``""`` when nothing identifies it."""
    if link and re.match(r"^https?://", link.strip(), re.I):
        u = urlsplit(link.strip())
        return urlunsplit((u.scheme.lower(), u.netloc.lower(), u.path.rstrip("/"), "", ""))
    if company and title:
        norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())  # noqa: E731
        return f"{norm(company)}|{norm(title)}"
    return ""


def _parse_ts(s):
    return dt.datetime.strptime(s[:19], "%Y-%m-%dT%H:%M" + (":%S" if len(s) > 17 else "")).replace(
        tzinfo=dt.timezone.utc
    )


def validate(ledger):
    """Plain findings for a hand-damaged or out-of-shape ledger, as ``[(level, message)]``."""
    out = []
    if not isinstance(ledger, dict) or set(ledger) - set(empty()):
        return [("ERROR", f"reco-ledger: expected the keys {sorted(empty())}")]
    for k in ("last_pull", "last_email_at"):
        v = ledger.get(k)
        if v is not None and not (isinstance(v, str) and _TS.match(v)):
            out.append(("ERROR", f"reco-ledger: {k} must be a UTC time such as 2026-12-15T09:30:00Z"))
    for tid, t in (ledger.get("threads") or {}).items():
        if not (isinstance(t, dict) and isinstance(t.get("n"), int) and t.get("d")):
            out.append(("ERROR", f"reco-ledger: thread {tid} must be {{d, n}}"))
    for k, s in (ledger.get("seen") or {}).items():
        if not (isinstance(s, dict) and s.get("verdict") in VERDICTS and s.get("d")):
            out.append(("ERROR", f"reco-ledger: seen {k!r} needs d and a verdict from {sorted(VERDICTS)}"))
    return out


def pull_window(ledger, today, first_days):
    """The first calendar date (owner's zone) the next pull lists: one day before the newest email already read,
    or ``first_days`` back on the first pull."""
    if ledger.get("last_email_at"):
        local = _parse_ts(ledger["last_email_at"]).astimezone(config.tz()).date()
        return local - dt.timedelta(days=1)
    return dt.date.fromisoformat(today) - dt.timedelta(days=first_days)


def status(path, today):
    """Lines for ``reco status``: where the last pull stopped and the Gmail search to run next."""
    s = config.get("search")
    led = load(path)
    since = pull_window(led, today, s["first_pull_days"])
    verdicts = {}
    for v in led["seen"].values():
        verdicts[v["verdict"]] = verdicts.get(v["verdict"], 0) + 1
    return [
        f"label: {s['reco_label']}",
        f"last pull: {led['last_pull'] or 'never'} · newest email read: {led['last_email_at'] or 'none'}",
        f"threads already read: {len(led['threads'])} · listings seen: {len(led['seen'])}"
        + (" (" + ", ".join(f"{k} {n}" for k, n in sorted(verdicts.items())) + ")" if verdicts else ""),
        f"next pull lists threads from {since.isoformat()} on"
        + ("" if led["last_email_at"] else f" (first pull: the last {s['first_pull_days']} days)"),
        f'gmail search: label:"{s["reco_label"]}" after:{since.strftime("%Y/%m/%d")}',
        f"filters: location {s['location'] or 'NOT SET (ask the owner, then set search.location in meta/profile.json)'} · drop a stated minimum above {s['max_years']} years",
    ]


def check(path, postings, lines):
    """For each listing line (a link, or ``Company | Title``), say whether it was seen in a pull or is already in
    the postings log, so nothing is opened twice. Returns ``[(line, verdict text)]``."""
    led = load(path)
    by_link = {key(p.get("link")): p for p in postings if p.get("link")}
    by_name = {key(None, p.get("company"), p.get("role")): p for p in postings}
    out = []
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "|" in line and not line.lower().startswith("http"):
            company, title = (x.strip() for x in line.split("|", 1))
            k = key(None, company, title)
        else:
            k = key(line)
        if not k:
            out.append((line, "cannot tell: give a link or Company | Title"))
        elif k in led["seen"]:
            s = led["seen"][k]
            out.append((line, f"SEEN {s['d']}: {s['verdict']}"))
        elif k in by_link or k in by_name:
            p = by_link.get(k) or by_name[k]
            out.append((line, f"LOGGED {p.get('seen_date', '')} round {p.get('round', '')}: already assessed"))
        else:
            out.append((line, "NEW"))
    return out


def merge(ledger, update, today):
    """Fold an update file into the ledger. Returns ``(new ledger, report lines, errors)``; nothing is written."""
    errors, report = [], []
    new = json.loads(json.dumps(ledger))
    if set(update) - {"pulled_at", "last_email_at", "threads", "seen"}:
        errors.append("update: allowed keys are pulled_at, last_email_at, threads, seen")
    for k in ("pulled_at", "last_email_at"):
        if update.get(k) and not _TS.match(str(update[k])):
            errors.append(f"update: {k} must be a UTC time such as 2026-12-15T09:30:00Z")
    if errors:
        return ledger, report, errors
    if update.get("last_email_at"):
        old = new.get("last_email_at")
        if old and _parse_ts(update["last_email_at"]) < _parse_ts(old):
            report.append(f"last_email_at kept at {old} (the update's {update['last_email_at']} is older)")
        else:
            new["last_email_at"] = update["last_email_at"]
    new["last_pull"] = update.get("pulled_at") or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for tid, n in (update.get("threads") or {}).items():
        if not isinstance(n, int):
            errors.append(f"update: thread {tid} needs its message count as a number")
            continue
        if new["threads"].get(tid, {}).get("n") != n:
            new["threads"][tid] = {"d": today, "n": n}
    added = changed = 0
    for i, s in enumerate(update.get("seen") or []):
        k = s.get("key") or key(s.get("link"), s.get("company"), s.get("title"))
        if not k:
            errors.append(f"update: seen item {i + 1} needs a link, or company and title")
            continue
        if s.get("verdict") not in VERDICTS:
            errors.append(f"update: seen item {i + 1} ({k}) has verdict {s.get('verdict')!r}; use {sorted(VERDICTS)}")
            continue
        if k not in new["seen"]:
            new["seen"][k] = {"d": today, "verdict": s["verdict"]}
            added += 1
        elif new["seen"][k]["verdict"] != s["verdict"]:
            new["seen"][k] = dict(new["seen"][k], verdict=s["verdict"])
            changed += 1
    report.append(
        f"threads now {len(new['threads'])} · seen +{added} new, {changed} changed · "
        f"newest email read {new['last_email_at'] or 'none'}"
    )
    errors.extend(m for _, m in validate(new))
    return new, report, errors


def record(path, update_file, today, apply):
    """``reco record``: merge ``update_file`` into the ledger; write it only with ``apply``. Returns an exit code."""
    with open(update_file, encoding="utf-8") as f:
        update = json.load(f)
    new, report, errors = merge(load(path), update, today)
    for line in report:
        print(line)
    if errors:
        for e in errors:
            print(f"ERROR {e}")
        print("ledger not changed: fix the update file")
        return 1
    if apply:
        write_json(os.path.join(path, LEDGER), new)
        print("applied: meta/reco-ledger.json updated")
    else:
        print("dry run: add --apply yes to write it")
    return 0
