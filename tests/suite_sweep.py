#!/usr/bin/env python3
"""The Gmail sweep checker (``python -m tracker.sweep``). Self-contained synthetic fixtures. Run: python3 tests/suite_sweep.py"""

import json, os, subprocess, sys, tempfile, copy

HERE = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, PYTHONPATH=os.path.dirname(HERE))
LEDGER = {
    "window_start": "2026-06-01",
    "acknowledged": {"refco-20260618": "evidence is a sent email"},
    "threads": {
        "T_OLD": {"n": 1, "in_label": True, "map": [], "d": "2025-03-01", "ignore": "before window"},
        "T_A": {"n": 2, "in_label": True, "map": ["acme-20260901"]},
        "T_B": {"n": 1, "in_label": True, "map": ["beta-20260910", "beta-20260920"]},  # bulk thread, two batches
        "T_OUT": {"n": 2, "in_label": False, "map": ["eps-20260917"]},
    },
}  # the owner's own mails, outside the label
ROLES = [
    {"batch": "acme-20260901", "src": ["gmail"]},
    {"batch": "beta-20260910", "src": ["gmail"]},
    {"batch": "beta-20260920", "src": ["gmail"]},
    {"batch": "eps-20260917", "src": ["gmail", "user"]},
    {"batch": "refco-20260618", "src": ["gmail"]},
    {"batch": "phone-20260710", "src": ["user"]},
]
SEEN = ["T_OLD 1 2025-03-01", "T_A 2 2026-09-01", "T_B 1 2026-09-10"]
WATCH = ["T_OUT 2"]
fails = 0


def run(ledger=LEDGER, roles=ROLES, seen=SEEN, watch=WATCH, apply=False, partial=False):
    with tempfile.TemporaryDirectory() as d:
        p = lambda n: os.path.join(d, n)
        json.dump(ledger, open(p("l.json"), "w"))
        json.dump(roles, open(p("r.json"), "w"))
        open(p("s.txt"), "w").write("\n".join(seen))
        a = [sys.executable, "-m", "tracker.sweep", p("l.json"), p("r.json"), p("s.txt")]
        if watch is not None:
            open(p("w.txt"), "w").write("\n".join(watch))
            a.append(p("w.txt"))
        if apply:
            a += ["--apply", p("o.json")]
        if partial:
            a.append("--partial")
        pr = subprocess.run(a, capture_output=True, text=True, env=ENV)
        out = json.load(open(p("o.json"))) if apply and os.path.exists(p("o.json")) else None
        return pr.returncode, pr.stdout, out


def check(name, res, rc, must):
    global fails
    good = res[0] == rc and all(m in res[1] for m in must)
    print(("PASS " if good else "FAIL ") + name)
    fails += not good
    if not good:
        print(res[1])


L = lambda: copy.deepcopy(LEDGER)
check("clean fixture", run(), 0, ["OK clean"])
check("new labelled thread (a role not yet in the tracker)", run(seen=SEEN + ["T_NEW 1 2026-10-07"]), 1, ["T_NEW"])
check(
    "reply arrives in a known thread",
    run(seen=["T_OLD 1 2025-03-01", "T_A 3 2026-09-01", "T_B 1 2026-09-10"]),
    1,
    ["T_A 2->3"],
)
check(
    "known in-window thread loses its label",
    run(seen=["T_OLD 1 2025-03-01", "T_A 2 2026-09-01"]),
    1,
    ["MISSING from label (in-window ledger thread no longer labelled): 1"],
)
check("pre-window thread may drop out silently", run(seen=["T_A 2 2026-09-01", "T_B 1 2026-09-10"]), 0, ["OK clean"])
check("outside-label thread gets a reply", run(watch=["T_OUT 3"]), 1, ["T_OUT 2->3"])
l = L()
l["threads"]["T_A"]["in_label"] = False
check("outside-label thread is now labelled", run(ledger=l, watch=[]), 1, ["LABELLED NOW"])
check(
    "tracker batch from Gmail with no ledger thread",
    run(roles=ROLES + [{"batch": "zeta-20261001", "src": ["gmail"]}]),
    1,
    ["zeta-20261001"],
)
check("user-only rows need no thread", run(), 0, ["UNMAPPED (tracker row sourced from Gmail with no ledger thread): 0"])
check(
    "ledger points at a batch the tracker lacks",
    run(roles=[r for r in ROLES if r["batch"] != "beta-20260920"]),
    1,
    ["DANGLING"],
)
check("old unlisted thread is auto-skipped, not NEW", run(seen=SEEN + ["T_ANCIENT 1 2024-05-01"]), 0, ["auto-skipped"])
check("no watch file: lists what to fetch, non-blocking", run(watch=None), 0, ["WATCHLIST to fetch by id"])
l = L()
l["threads"]["T_A"]["in_label"] = False
rc, out, new = run(ledger=l, watch=[], apply=True)
good = new is not None and new["threads"]["T_A"]["in_label"] and new.get("last_sweep")
print(("PASS " if good else "FAIL ") + "--apply flips the label flag and stamps last_sweep")
fails += not good
rc, out, new = run(seen=SEEN + ["T_NEW 1 2026-10-07"], apply=True)
good = new is None and "--apply refused" in out
print(("PASS " if good else "FAIL ") + "--apply refuses while a NEW thread is unresolved")
fails += not good
# v2: quick sweep (recent-only listing)
recent = ["T_A 2 2026-09-01"]
check("full listing flags a labelled thread missing from seen", run(seen=recent), 1, ["MISSING from label"])
check("--partial skips the MISSING check and says so", run(seen=recent, partial=True), 0, ["PARTIAL sweep", "OK clean"])
check("--partial still flags a reply (GREW)", run(seen=["T_A 3 2026-09-01"], partial=True), 1, ["GREW"])
check("--partial still flags a NEW thread", run(seen=recent + ["T_NEW 1 2026-10-07"], partial=True), 1, ["T_NEW"])
rc, out, new = run(seen=recent, partial=True, apply=True)
good = new is not None and new.get("last_sweep") and "last_full_sweep" not in new
print(("PASS " if good else "FAIL ") + "--partial --apply stamps last_sweep but not last_full_sweep")
fails += not good
rc, out, new = run(apply=True)
good = new is not None and new.get("last_full_sweep") == new.get("last_sweep")
print(("PASS " if good else "FAIL ") + "a full --apply stamps last_full_sweep")
fails += not good
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
