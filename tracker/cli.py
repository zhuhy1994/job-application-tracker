"""Job application tracker: command line.

usage: python -m tracker COMMAND DATA [args] [--options]

DATA is the data folder (a clone of the private data repository). Every command reads ``DATA/meta/profile.json``
first, so the same code serves any owner.

Getting started:
  init DATA [--owner NAME] [--region sg|none] [--tz HOURS] [--label LABEL] [--assistant NAME]
            [--tracks key=Label,...] [--repo OWNER/NAME] [--yes]
                                      create a new owner's data folder (asks what it is not told)

Everyday run (an agent does this; see AGENTS.md):
  sync begin DATA                     check the folder is safe to change, take the lock, pull
  sweep DATA SEEN.txt [--partial] [--watch W.txt] [--apply yes]
                                      compare a Gmail label listing with meta/gmail-ledger.json
  plan DATA CANDIDATES.json [--apply yes] [--out PLAN.json]
                                      merge leads from research conversations (inbox/*.json); link
                                      leads and postings to new applications
  postings-import DATA ROWS.csv [--apply yes] [--source NAME]
                                      add the postings assessed in a search round
  staleness DATA [--evidence E.json] [--apply yes] [--force yes]
                                      tag postings that are likely or potentially outdated
  reco status DATA                    the recommendations pull: where the last one stopped, the Gmail search to run
  reco check DATA ITEMS.txt           which listings (a link, or Company | Title per line) were already seen or logged
  reco record DATA UPDATE.json [--apply yes]
                                      merge a pull's threads, newest email time and verdicts into meta/reco-ledger.json
  sync finish DATA [-m MESSAGE] [--no-push]
                                      recount meta/sync, validate, rebuild reports/, commit once, push
  sync abort DATA                     throw away this run's changes and release the lock

The tracker view (the owner's dashboard, with the Postings log statuses editable; see tracker/app):
  mcp DATA [--readonly] [--local]     run it as a local MCP server, for Antigravity (stdio)
  serve DATA [--port 8765] [--no-open] [--readonly] [--local]
                                      run it in a browser on this computer only
  site DATA OUT_DIR [--as-of YYYY-MM-DD]
                                      write OUT_DIR/index.html: the view as one static page with DATA baked in
                                      (the public demo uses demo/data); statuses set there stay in the browser

Checks and reports:
  check DATA                          validate every record (exit 1 on errors)
  meta DATA [--log TEXT]              recount meta/sync.json (totals, by stage, synced date) and validate
  build DATA --reports                write reports/: tracker.md, brief.md, applications.csv, postings.csv,
                                      dashboard.html, status.json
  build DATA [--doc F] [--brief F] [--csv F] [--postings-csv F] [--dashboard F] [--roles-json F]
                                      write individual outputs (an existing doc keeps its hand-written text)
  summary DATA                        one line with the headline numbers
  doctor DATA                         are the reports built from exactly this data? are the ledgers fresh?
  lead DATA COMPANY ROLE              duplicate check before applying (reads DATA/reports/applications.csv;
                                      an APPLICATIONS.csv path also works, without the profile's aliases)
  diff OLD.csv NEW.csv                what changed between two builds
  supersede-lead DATA KEEP DROP       the owner confirmed two leads are one role: merge DROP into KEEP

Common option: --today YYYY-MM-DD (default: today in the profile's time zone).
"""

import csv
import datetime as dt
import json
import os
import sys
from collections import Counter

from . import config, dashboard, gitops, reco
from . import staleness as S
from .leads import lead_plan, supersede_lead
from .matching import lead_check
from .postings import AGE_LABEL, import_postings, link_postings, postings_csv
from .reports import (
    BRIEF_BLOCKS,
    BRIEF_TEMPLATE,
    TEMPLATE,
    csv_diff,
    new_document,
    render,
    summary_line,
    to_csv,
)
from .rules import View
from .store import (
    content_hash,
    load,
    load_leads,
    load_ledger,
    load_postings,
    read_json,
    save_record,
    write_json,
    write_text,
)
from .sweep import apply_listing, check as sweep_check, read_listing, report as sweep_report
from .validate import doctor, validate, validate_leads, validate_postings

COMMANDS = (
    "init",
    "check",
    "build",
    "meta",
    "lead",
    "summary",
    "diff",
    "plan",
    "doctor",
    "supersede-lead",
    "postings-import",
    "staleness",
    "sweep",
    "sync",
    "reco",
    "mcp",
    "serve",
    "site",
)
FLAGS = {"yes", "reports", "partial", "no-push", "no-pull", "eval", "local", "no-open", "readonly"}  # options that take no value
REPORT_FILES = {
    "doc": "tracker.md",
    "brief": "brief.md",
    "csv": "applications.csv",
    "postings-csv": "postings.csv",
    "dashboard": "dashboard.html",
}


def parse(argv):
    """Split ``argv`` into positional arguments and ``--options`` (``-m`` is short for ``--message``)."""
    pos, opt = [], {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "-m":
            a = "--message"
        if a.startswith("--"):
            name = a[2:]
            if name in FLAGS:
                opt[name] = True
                i += 1
            else:
                if i + 1 >= len(argv):
                    raise SystemExit(f"--{name} needs a value")
                opt[name] = argv[i + 1]
                i += 2
        else:
            pos.append(a)
            i += 1
    return pos, opt


def activate_profile(path):
    """Load the owner's profile from the data folder (or the folder beside a roles.json file)."""
    folder = path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path))
    config.activate(config.load_profile(folder))


def issues(rows, meta, leads, postings, today, path=None):
    """Every validation finding for the whole data set, as ``[(level, key, message)]``."""
    asof = max(today, meta.get("synced") or today)
    found = validate(rows, meta, asof) + validate_leads(leads, rows, asof) + validate_postings(postings, rows, asof)
    if path and os.path.isdir(path):
        found += [(s, "meta/reco-ledger", m) for s, m in reco.validate(reco.load(path))]
    return found


def make_view(path, rows, meta, leads, postings, today):
    v = View(rows, meta, today)
    v.leads = leads
    v.postings = postings
    v.data_hash = content_hash(path) if os.path.isdir(path) else ""
    return v


def write_outputs(v, files, postings):
    """Write the outputs named in ``files`` (keys of ``REPORT_FILES`` plus ``roles-json``). A Markdown document that
    already exists keeps its hand-written text: only its generated blocks are rebuilt."""
    done = []
    for key, template, required in (("doc", TEMPLATE, None), ("brief", BRIEF_TEMPLATE, BRIEF_BLOCKS)):
        if key in files:
            fresh = not os.path.exists(files[key])
            if fresh:
                doc = new_document(template)
            else:
                with open(files[key], encoding="utf-8") as f:
                    doc = f.read()
            write_text(files[key], render(doc, v, required))
            done.append(f"{key} {'created' if fresh else 'rebuilt'}: {files[key]}")
    if "csv" in files:
        write_text(files["csv"], to_csv(v))
        done.append(f"csv written: {files['csv']}")
    if "postings-csv" in files:
        write_text(files["postings-csv"], postings_csv(postings))
        done.append(f"postings csv written: {files['postings-csv']} ({len(postings)} rows)")
    if "dashboard" in files:
        write_text(files["dashboard"], dashboard.build(v))
        done.append(f"dashboard written: {files['dashboard']}")
    if "roles-json" in files:
        write_text(
            files["roles-json"],
            json.dumps([{k: x for k, x in r.items() if not k.startswith("_")} for r in v.rows], ensure_ascii=False),
        )
        done.append(f"roles.json written: {files['roles-json']}")
    return done


def build_reports(path, v, postings, today):
    """The standard report set in ``DATA/reports/``, then ``doctor``, then ``status.json``. Returns doctor's
    findings."""
    rep = os.path.join(path, "reports")
    done = write_outputs(v, {k: os.path.join(rep, f) for k, f in REPORT_FILES.items()}, postings)
    old_status = os.path.join(rep, "status.json")
    if os.path.exists(old_status):  # rewritten below; the old one describes the previous data, so doctor skips it
        os.remove(old_status)
    found = doctor(path, v.rows, v.meta, v.leads, today, {})
    counts = dict(Counter(v.phase(r) for r in v.rows))
    counts.update(roles=len(v.rows), leads=len(v.leads), postings=len(postings))
    gitops.write_status(path, v.data_hash, dict(sorted(counts.items())), not any(s == "ERROR" for s, _ in found))
    return done + ["status written: " + os.path.join(rep, "status.json")], found


def print_issues(found, out=sys.stdout):
    for s, k, m in found:
        print(f"{s:5} {k}: {m}", file=out)


def cmd_lead(pos, today):
    with open(pos[0], encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    verdict, reasons, matches = lead_check(rows, pos[1], pos[2], today)
    print(f"LEAD {pos[1]} — {pos[2]}  (tracker last synced {rows[0]['last_synced'] if rows else '?'}, checked {today})")
    print(f"VERDICT: {verdict.upper()}")
    for x in reasons:
        print(f"  - {x}")
    for sim, r in matches[:8]:
        print(f"    {sim:4} {r['applied'] or 'undated':10} {r['status_asof']:13} {r['role']}")
    return 0


def cmd_postings_import(path, pos, opt, rows, meta, postings, today):
    with open(pos[0], encoding="utf-8-sig") as f:
        rows_in = list(csv.DictReader(f))
    writes, report = import_postings(rows_in, postings, today, opt.get("source") or os.path.basename(pos[0]), rows)
    after = {x["id"]: x for x in postings}
    after.update({w["doc_id"]: dict(w["data"], id=w["doc_id"]) for w in writes})
    found = validate_postings(list(after.values()), rows, max(today, meta.get("synced") or today))
    for line in report:
        print(line)
    print_issues(found)
    print(f"{len(rows_in)} rows read · {len(writes)} posting writes ({sum(w['new'] for w in writes)} new)")
    if any(s == "ERROR" for s, _, _ in found):
        print("import refused: fix the rows; nothing applied")
        return 1
    if opt.get("apply") == "yes":
        for w in writes:
            save_record(path, w["collection"], w["doc_id"], w["data"])
        print("applied to the data folder")
    return 0


def cmd_staleness(path, opt, rows, meta, postings, today):
    """Tag postings as likely or potentially outdated (see :mod:`tracker.staleness`), and keep a dated log of each
    run so the check can later be scored against what actually happened."""
    ev = read_json(opt["evidence"]) if opt.get("evidence") else []
    res = S.run(postings, rows, today, ev, meta.get("staleness_rules"))
    logp = os.path.join(path, "meta", "staleness-log.json")
    log = read_json(logp) if os.path.exists(logp) else {"runs": []}

    def same(old, new):  # a re-check that only moved the "checked" date is not a change
        strip = lambda x: {k: v for k, v in (x or {}).items() if k != "checked"}  # noqa: E731
        return strip(old) == strip(new) and bool(old) == bool(new)

    changed = [p for p in postings if not same(p.get("staleness"), res[p["id"]])]
    c = Counter((v or {}).get("level") for v in res.values())
    mode = f"full: {len(ev)} new evidence items" if ev else "light: no new evidence"
    print(
        f"outdated check {S.VERSION} ({mode}): {c.get('likely', 0)} Likely, {c.get('potential', 0)} Potentially, "
        f"{c.get(None, 0)} no tag · {len(changed)} postings change"
    )
    warning = S.sanity(res, meta.get("staleness_rules"))
    if warning:
        print("WARNING", warning)
    for p in changed:
        v = res[p["id"]]
        reasons = f" — {'; '.join(v['reasons'])}" if v and v.get("reasons") else ""
        print(f"  {p['id']}: {AGE_LABEL.get((v or {}).get('level'), 'no tag')}{reasons}")
    if opt.get("eval") or opt.get("apply") != "yes":
        print("evaluation so far:", json.dumps(S.evaluate(log["runs"], postings, rows, today)))
    if opt.get("apply") != "yes":
        return 0
    if warning and opt.get("force") != "yes":
        # The warning says the rules look wrong; applying anyway would write those tags into every record.
        print("NOT APPLIED: review the rules first, or run again with --force yes to apply despite the warning")
        return 1
    for p in changed:
        f = os.path.join(path, p["_col"], p["id"] + ".json")
        d = read_json(f)
        if res[p["id"]] is None:
            d.pop("staleness", None)
        else:
            d["staleness"] = res[p["id"]]
        d["updated"] = today
        write_json(f, d)
    prev = next((r for r in log["runs"] if r["d"] == today), {})  # a second run on the same day merges into the first
    log["runs"] = [r for r in log["runs"] if r["d"] != today] + [
        {
            "d": today,
            "method": S.VERSION,
            "mode": "full" if ev or prev.get("mode") == "full" else "light",
            "evidence": len(ev) + prev.get("evidence", 0),
            "counts": {"likely": c.get("likely", 0), "potential": c.get("potential", 0), "none": c.get(None, 0)},
            "tags": {k: (v or {}).get("level") for k, v in res.items()},
        }
    ]
    log["purpose"] = (
        "Outdated-check runs: the tag each posting had on each run date, so later outcomes can score the check."
    )
    write_json(logp, log)
    print(f"applied: {len(changed)} posting files and meta/staleness-log updated")
    return 0


def cmd_plan(path, pos, opt, rows, meta, leads, today):
    """Merge lead candidates from research conversations (see :func:`tracker.leads.lead_plan`), then link postings
    to the applications added since (see :func:`tracker.postings.link_postings`)."""
    lp = os.path.join(path, "meta", "chat-ledger.json")
    ledger = load_ledger(path, "chat-ledger", "chats")
    cands = read_json(pos[0]) if pos else []
    p = lead_plan(
        cands, rows, leads, ledger, today, opt.get("pulled-at") or dt.datetime.now(dt.timezone.utc).isoformat()
    )
    after = {x["id"]: x for x in leads}
    after.update({w["doc_id"]: dict(w["data"], id=w["doc_id"]) for w in p["writes"]})
    asof = max(today, meta.get("synced") or today)
    pre = [x for x in validate_leads(list(after.values()), rows, asof) if x[0] == "ERROR"]
    for s in p["skipped"]:
        print("SKIP  " + s)
    for w in p["writes"]:
        tag = "NEW   " if w["new"] else "UPDATE"
        print(
            f"{tag} {w['collection']}/{w['doc_id']}: {w['data']['company']} — {w['data']['role']} ({w['data']['stage']})"
        )
    for a in p["asks"]:
        print("ASK   " + a)
    print(
        f"{len(p['writes'])} lead writes · {len(p['asks'])} questions for the owner · {len(p['skipped'])} chats unchanged"
    )
    if "out" in opt:
        write_json(opt["out"], p)
    if pre:
        print_issues(pre)
        print("plan refused: the result would fail validation (fix the candidates file); nothing applied")
        return 1
    pw, prep = link_postings(load_postings(path, meta), rows, today)
    for line in prep:
        print(line)
    if pw or prep:
        print(f"{len(pw)} postings linked to applications · {sum(1 for x in prep if x.startswith('ASK'))} posting questions")
    if opt.get("apply") == "yes":
        for w in p["writes"] + pw:
            save_record(path, w["collection"], w["doc_id"], w["data"])
        write_json(lp, p["ledger"])
        print("applied to the data folder")
    found = validate_leads(load_leads(path, meta), rows, asof)
    print_issues(found)
    return 1 if any(s == "ERROR" for s, _, _ in found) else 0


def cmd_meta(path, opt, rows, today):
    mp = os.path.join(path, "meta", "sync.json")
    m = read_json(mp)
    m["total"] = len(rows)
    m["by_stage"] = dict(sorted(Counter(r["stage"] for r in rows).items()))
    m["synced"] = today
    entry = {"change": opt.get("log", "update"), "date": today, "total": len(rows)}
    if not m.get("log") or {k: m["log"][-1].get(k) for k in entry} != entry:
        m.setdefault("log", []).append(entry)  # a rerun adds no duplicate line
    write_json(mp, m)
    print(f"meta/sync updated: total {len(rows)}, by_stage {m['by_stage']}, synced {today}")
    return m


def cmd_sweep(path, pos, opt, rows, today):
    ledger_path = os.path.join(path, "meta", "gmail-ledger.json")
    ledger = load_ledger(path, "gmail-ledger", "threads")
    if not ledger:
        raise SystemExit("meta/gmail-ledger.json is missing (see docs/manual.md, Gmail sweep)")
    seen = read_listing(pos[0])
    watch = read_listing(opt["watch"]) if opt.get("watch") else None
    partial = bool(opt.get("partial"))
    sections, problems, skipped = sweep_check(ledger, rows, seen, watch, partial)
    sweep_report(sections, problems, skipped, partial, ledger["window_start"])
    if opt.get("apply") == "yes":
        try:
            write_json(ledger_path, apply_listing(ledger, seen, skipped, partial, today))
            print("meta/gmail-ledger.json updated (labels, counts, last_sweep)")
        except ValueError as e:
            print(e)
    print("OK clean" if not problems else f"ACTION NEEDED ({problems} groups)")
    return 1 if problems else 0


def cmd_sync(sub, path, opt, today):
    """The transaction wrapper around a run (see :mod:`tracker.gitops`)."""
    remote = not opt.get("local")
    if sub == "begin":
        head = gitops.begin(path, pull=remote and not opt.get("no-pull"), need_remote=remote)
        print(f"SYNC BEGIN at {head}, data {content_hash(path)}. Lock taken; finish with: sync finish {path}")
        return 0
    if sub == "abort":
        cleaned = gitops.abort(path)
        print(f"SYNC ABORTED: changes in {', '.join(cleaned) or 'no data folders'} discarded, lock released")
        return 0
    if sub != "finish":
        raise SystemExit("sync needs begin, finish or abort")
    if not os.path.exists(gitops.lock_path(path)):
        raise SystemExit("sync finish: no run in progress (start with: sync begin)")
    finish_run(path, opt.get("message") or f"sync {today}", remote and not opt.get("no-push"), today)
    return 0


def cmd_reco(sub, path, pos, opt, today):
    """The recommendations ledger (see :mod:`tracker.reco`)."""
    if not os.path.isdir(path):
        raise SystemExit("reco needs the data folder")
    if sub == "status":
        for line in reco.status(path, today):
            print(line)
        return 0
    if sub in ("check", "record") and not pos:
        raise SystemExit(f"reco {sub} needs a file: see --help")
    if sub == "check":
        rows, meta = load(path)
        with open(pos[0], encoding="utf-8") as f:
            res = reco.check(path, load_postings(path, meta), f.readlines())
        for line, verdict in res:
            print(f"{verdict:14.14} {line}" if verdict == "NEW" else f"{verdict}  <-  {line}")
        print(f"{sum(v == 'NEW' for _, v in res)} new of {len(res)}")
        return 0
    if sub == "record":
        return reco.record(path, pos[0], today, opt.get("apply") == "yes")
    raise SystemExit("reco needs status, check or record")


def _reports_current(path):
    """True when ``reports/status.json`` exists and was built from the records as they are now."""
    st = os.path.join(path, "reports", "status.json")
    try:
        return read_json(st).get("content_hash") == content_hash(path)
    except (OSError, ValueError):
        return False


def finish_run(path, msg, push, today, recount=True):
    """The checks and writes of ``sync finish``: allow-list, content scan, validation, reports, one commit, push,
    lock released. ``recount=False`` leaves ``meta/sync`` alone (the tracker view uses it: an owner's marker on a
    posting changes no role, and must not move the date the Gmail label was last read). Returns the commit id or
    ``None``; refusals raise ``SystemExit`` with the reason and leave the lock for ``sync abort``."""
    paths = gitops.changed_paths(path)
    if not paths and _reports_current(path):
        # Nothing to record: without this, the recount below moves last_sync_at and a run that changed nothing
        # still made a commit of reports/status.json alone (seen when an agent ran begin and finish a second time).
        # Reports built from older records are not "nothing": a commit that changed a record without rebuilding
        # them (an edit to meta/profile.json made by hand) is repaired by the next finish.
        if push and gitops.unpushed(path):
            # An earlier finish committed but could not push (a network or permission error): nothing new to
            # record, but that commit still has to reach the data repository before the run can end.
            sha = gitops.push(path)
            gitops.release_lock(path)
            print(f"SYNC FINISHED: pushed the earlier commit {sha}, nothing else changed")
            return sha
        gitops.release_lock(path)
        print("SYNC FINISHED: nothing changed since the last commit, no commit")
        return None
    bad = gitops.disallowed(paths)
    if bad:
        raise SystemExit("sync finish refused: files outside the data folders changed:\n  - " + "\n  - ".join(bad))
    found = gitops.scan_changes(path, paths)
    if found:
        raise SystemExit(
            "sync finish refused: records hold content that must not be stored:\n  - " + "\n  - ".join(found)
        )
    rows, meta = load(path)
    if recount:
        meta = cmd_meta(path, {"log": msg}, rows, today)  # totals and the synced date always match the records
    leads, postings = load_leads(path, meta), load_postings(path, meta)
    errors = [x for x in issues(rows, meta, leads, postings, today, path) if x[0] == "ERROR"]
    if errors:
        print_issues(errors)
        raise SystemExit(f"sync finish refused: {len(errors)} validation errors (fix them, then run finish again)")
    v = make_view(path, rows, meta, leads, postings, today)
    done, doc_found = build_reports(path, v, postings, today)
    for line in done:
        print(line)
    for s, m in doc_found:
        print(f"{s:5} {m}")
    sha = gitops.commit_and_push(path, msg, push=push)
    gitops.release_lock(path)
    print(f"SYNC FINISHED: {'commit ' + sha if sha else 'nothing changed, no commit'}, data {v.data_hash}")
    return sha


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    if not argv or argv[0] not in COMMANDS:
        print(__doc__)
        return 2
    cmd = argv[0]
    sub = None
    rest = argv[1:]
    if cmd in ("sync", "reco"):
        if not rest:
            print(__doc__)
            return 2
        sub, rest = rest[0], rest[1:]
    pos, opt = parse(rest)
    if not pos:
        print(__doc__)
        return 2
    path, pos = pos[0], pos[1:]
    if cmd == "init":  # before any profile is read: the folder may not exist yet
        from .init import init, next_steps

        prof = init(path, opt)
        print(next_steps(path, prof))
        return 0
    if cmd == "lead" and os.path.isdir(path):  # lead DATA ...: the data folder's CSV, with its owner's aliases
        activate_profile(path)
        path = os.path.join(path, "reports", "applications.csv")
    elif cmd not in ("lead", "diff"):
        activate_profile(path)
    today = opt.get("today") or config.today_local()
    if cmd == "lead":
        return cmd_lead([path] + pos, today)
    if cmd == "diff":
        for line in csv_diff(path, pos[0]):
            print(line)
        return 0
    if cmd == "sync":
        return cmd_sync(sub, path, opt, today)
    if cmd == "reco":
        return cmd_reco(sub, path, pos, opt, today)
    if cmd == "site":
        if not pos:
            raise SystemExit("site needs an output folder: site DATA OUT_DIR")
        from .app import static_html

        as_of = opt.get("as-of")
        if as_of:
            dt.date.fromisoformat(as_of)  # refuses a malformed date before anything is written
        os.makedirs(pos[0], exist_ok=True)
        out = os.path.join(pos[0], "index.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(static_html(os.path.abspath(path), as_of))
        print(f"site written: {out}")
        return 0
    if cmd in ("mcp", "serve"):  # imported here: the view is not needed by any other command
        if not os.path.isdir(path):
            raise SystemExit(f"{cmd} needs the data folder, and {path} is not a folder")
        from .app import mcp, serve

        return (mcp if cmd == "mcp" else serve).main(os.path.abspath(path), opt)
    rows, meta = load(path)
    leads = load_leads(path, meta) if os.path.isdir(path) else []
    postings = load_postings(path, meta) if os.path.isdir(path) else []
    if cmd == "postings-import":
        return cmd_postings_import(path, pos, opt, rows, meta, postings, today)
    if cmd == "staleness":
        return cmd_staleness(path, opt, rows, meta, postings, today)
    if cmd == "sweep":
        return cmd_sweep(path, pos, opt, rows, today)
    if cmd == "plan":
        return cmd_plan(path, pos, opt, rows, meta, leads, today)
    if cmd == "supersede-lead":
        supersede_lead(path, leads, pos[0], pos[1], today)
        print(f"merged {pos[1]} into {pos[0]} in the data folder")
        return 0
    if cmd == "doctor":
        found = doctor(path, rows, meta, leads, today, opt) + [
            (s, f"{k}: {m}") for s, k, m in issues(rows, meta, leads, postings, today, path) if s == "ERROR"
        ]
        for s, m in found:
            print(f"{s:5} {m}")
        n = sum(1 for s, _ in found if s == "ERROR")
        print("DOCTOR OK: data, reports and ledgers agree" if not n else f"DOCTOR: {n} errors")
        return 1 if n else 0
    if cmd == "meta":
        meta = cmd_meta(path, opt, rows, today)
    found = issues(rows, meta, leads, postings, today, path)
    c = Counter(s for s, _, _ in found)
    log = sys.stderr if cmd == "summary" else sys.stdout
    print_issues(found, log)
    print(
        f"{len(rows)} roles · {len(leads)} leads · {len(postings)} postings · {c['ERROR']} errors · {c['WARN']} warnings",
        file=log,
    )
    if cmd in ("check", "meta") or c["ERROR"]:
        return 1 if c["ERROR"] else 0
    v = make_view(path, rows, meta, leads, postings, today)
    if cmd == "summary":
        print(summary_line(v))
        return 0
    if opt.get("reports"):
        if not os.path.isdir(path):
            raise SystemExit("--reports needs the data folder")
        done, found_doc = build_reports(path, v, postings, today)
        for line in done:
            print(line)
        for s, m in found_doc:
            print(f"{s:5} {m}")
        return 1 if any(s == "ERROR" for s, _ in found_doc) else 0
    for line in write_outputs(v, {k: opt[k] for k in list(REPORT_FILES) + ["roles-json"] if k in opt}, postings):
        print(line)
    return 0
