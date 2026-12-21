#!/usr/bin/env python3
"""End-to-end sync: runs the real ``python -m tracker`` commands on a copy of a small data folder, the way an agent does.

Self-contained: builds its own fixture data and research-conversation candidates in a temp folder.
Checks: conversation-first and Gmail-first syncs end in the same data and byte-identical reports; re-running every step changes
nothing; doctor passes after a full sync and fails when the docs lag the database; no lead ever becomes an application.
"""

import json, os, sys, shutil, subprocess, tempfile, glob, filecmp

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(HERE), "tracker", "cli.py")
ROOT = os.path.dirname(HERE)
ENV = dict(os.environ, PYTHONPATH=ROOT)
CLI = [sys.executable, "-m", "tracker"]
TODAY = "2026-10-14"
FIX = tempfile.mkdtemp(prefix="e2e_fixture_")
DUMP = os.path.join(FIX, "dump")
CANDS = os.path.join(FIX, "candidates.json")
fails = 0


def ok(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)[:400]))
    fails += not cond


def run(*a):
    p = subprocess.run([*CLI, *a, "--today", TODAY], capture_output=True, text=True, env=ENV)
    return p.returncode, p.stdout + p.stderr


def make_fixture():
    for d in ("roles-2026", "leads-2026", "meta"):
        os.makedirs(os.path.join(DUMP, d))

    def role(i, company, title, applied, **kw):
        r = dict(
            schema=2,
            company=company,
            company_key=i.rsplit("-", 2)[0],
            role=title,
            role_known=True,
            batch=i.rsplit("-", 1)[0],
            applied=applied,
            applied_time=None,
            stage="no_reply",
            outcome_date=None,
            first_reply=None,
            precision={},
            track="sales",
            referral=False,
            referral_kind=None,
            src=["gmail"],
            steps=[],
            note="",
            updated=applied,
            channel="company_site",
            channel_basis="inferred",
            company_type="tech_mnc",
        )
        r.update(kw)
        json.dump(r, open(os.path.join(DUMP, "roles-2026", i + ".json"), "w"), indent=2)

    role("acme-20261008-1", "Acme", "Junior Business Development", "2026-10-08")
    role("acme-20261001-1", "Acme", "Operations Analyst", "2026-10-01", track="operations")
    role("beta-20260901-1", "Beta", "Account Manager", "2026-09-01")
    role("gamma-20260701-1", "Gamma", "Analyst", "2026-07-01", track="project_product")
    role(
        "delta-20260801-1",
        "Delta",
        "Product Ops Exec",
        "2026-08-01",
        stage="rejected",
        first_reply="2026-08-03",
        outcome_date="2026-08-03",
        track="operations",
        steps=[{"d": "2026-08-03", "t": "rejected", "note": "Rejected"}],
    )
    role(
        "eps-20260910-1",
        "Eps",
        "AI Engineer",
        "2026-09-10",
        stage="active",
        first_reply="2026-09-15",
        track="development",
        steps=[{"d": "2026-09-15", "t": "interview", "note": "Online interview"}],
    )
    json.dump(
        {
            "synced": "2026-10-11",
            "total": 6,
            "by_stage": {"no_reply": 4, "rejected": 1, "active": 1},
            "fresh_days": 14,
            "ghost_days": 60,
            "conv_days": 30,
            "conv_bar_days": 15,
            "collections": ["roles-2026"],
            "lead_collections": ["leads-2026"],
            "chat_ledger": "meta/chat-ledger",
            "schema_version": 2,
            "tools": "meta/tools",
        },
        open(os.path.join(DUMP, "meta", "sync.json"), "w"),
        indent=2,
    )
    json.dump({"chats": {}, "last_pull": None}, open(os.path.join(DUMP, "meta", "chat-ledger.json"), "w"), indent=2)

    def cand(cid, ts, company, title):
        return {
            "chat": {"url": f"https://claude.ai/chat/{cid}", "title": f"{company} chat", "updated_at": ts},
            "kind": "lead",
            "leads": [dict(company=company, role=title, source="posting")],
        }

    json.dump(
        [
            cand("c1", "2026-10-09T05:50:10Z", "Acme", "Junior Business Development"),
            cand("c2", "2026-10-11T10:11:35Z", "Harbor", "Account Manager"),
            cand("c3", "2026-10-11T12:00:00Z", "Payvane", "Customer Success Manager, SME"),
            cand("c4", "2026-10-12T09:00:00Z", "Rydo", "Strategy & Operations Associate, RydoFood"),
        ],
        open(CANDS, "w"),
        indent=2,
    )


make_fixture()
RECEIPTS = {  # what the Gmail sweep would add: the owner applied to two of the leads
    "payvane-20261012-1": dict(
        company="Payvane",
        company_key="payvane",
        role="Customer Success Manager, SME",
        applied="2026-10-12",
        applied_time=None,
    ),
    "rydo-20261014-1": dict(
        company="Rydo",
        company_key="rydo",
        role="Strategy & Operations Associate, RydoFood",
        applied="2026-10-14",
        applied_time="09:10",
    ),
}


def gmail(d):
    for i, r in RECEIPTS.items():
        base = dict(
            schema=2,
            role_known=True,
            batch=i.rsplit("-", 1)[0],
            stage="no_reply",
            outcome_date=None,
            first_reply=None,
            precision={},
            track="sales" if "payvane" in i else "operations",
            referral="payvane" in i,
            referral_kind="link" if "payvane" in i else None,
            src=["gmail"],
            steps=[],
            note="",
            updated=TODAY,
            channel="company_site",
            channel_basis="inferred",
            company_type="startup_scaleup" if "payvane" in i else "tech_mnc",
        )
        base.update(r)
        json.dump(base, open(os.path.join(d, "roles-2026", i + ".json"), "w"), indent=2)


def sync(order, root):
    d = os.path.join(root, order)
    shutil.copytree(DUMP, d)
    out = os.path.join(root, order + "-docs")
    os.makedirs(out)
    steps = []
    if order == "gmail-first":
        gmail(d)
        steps.append(run("plan", d, CANDS, "--apply", "yes", "--pulled-at", "2026-10-14T06:00:00Z"))
    else:
        steps.append(run("plan", d, CANDS, "--apply", "yes", "--pulled-at", "2026-10-14T06:00:00Z"))
        gmail(d)
        steps.append(
            run("plan", d, "--apply", "yes", "--pulled-at", "2026-10-14T06:00:00Z")
        )  # reconcile after the sweep
    steps.append(run("meta", d, "--log", "e2e sync"))
    steps.append(run("check", d))
    steps.append(
        run(
            "build",
            d,
            "--doc",
            os.path.join(out, "t.md"),
            "--brief",
            os.path.join(out, "b.md"),
            "--csv",
            os.path.join(out, "c.csv"),
        )
    )
    return d, out, steps


def leads_of(d):
    L = {}
    for f in glob.glob(os.path.join(d, "leads-*", "*.json")):
        x = json.load(open(f))
        x.pop("updated", None)
        L[os.path.basename(f)] = x
    return L


with tempfile.TemporaryDirectory() as root:
    A, Ao, sa = sync("chat-first", root)
    B, Bo, sb = sync("gmail-first", root)
    ok("every step succeeds in both orders", all(rc == 0 for rc, _ in sa + sb), [o[-300:] for rc, o in sa + sb if rc])
    ok("both orders end with the same leads", leads_of(A) == leads_of(B), set(leads_of(A)) ^ set(leads_of(B)))
    la = leads_of(A)
    link = {k[:-5]: x.get("role_id") for k, x in la.items() if x.get("role_id")}
    ok(
        "the two applied leads are linked to their new applications",
        link.get("payvane-20261011-1") == "payvane-20261012-1" and link.get("rydo-20261012-1") == "rydo-20261014-1",
        link,
    )
    ok(
        "Acme lead linked to its existing application, Harbor still a lead (not applied)",
        link.get("acme-20261009-1") == "acme-20261008-1" and not any(k.startswith("harbor") for k in link),
        link,
    )
    n_roles = lambda d: len(glob.glob(os.path.join(d, "roles-2026", "*.json")))
    ok(
        "applications grow only by the 2 receipts (8), never by leads",
        n_roles(A) == n_roles(B) == n_roles(DUMP) + 2,
        (n_roles(A), n_roles(B), n_roles(DUMP)),
    )
    ok(
        "docs are byte-identical whichever order ran (brief, tracker, CSV)",
        all(filecmp.cmp(os.path.join(Ao, f), os.path.join(Bo, f), shallow=False) for f in ("b.md", "t.md", "c.csv")),
    )
    # idempotency: every step again
    snap = {f: open(f, "rb").read() for f in glob.glob(os.path.join(A, "**", "*.json"), recursive=True)}
    rc, o = run("plan", A, CANDS, "--apply", "yes", "--pulled-at", "2026-10-14T06:00:00Z")
    ok("re-running the chat pull writes nothing", rc == 0 and "0 lead writes" in o, o[-300:])
    run("meta", A, "--log", "e2e sync")
    changed = [f for f, b in snap.items() if open(f, "rb").read() != b]
    ok("re-running pull + meta leaves the database files unchanged", not changed, changed[:3])
    R2 = os.path.join(root, "rebuild")
    os.makedirs(R2)
    run(
        "build",
        A,
        "--doc",
        os.path.join(R2, "t.md"),
        "--brief",
        os.path.join(R2, "b.md"),
        "--csv",
        os.path.join(R2, "c.csv"),
    )
    ok(
        "rebuilding the docs gives byte-identical files",
        all(filecmp.cmp(os.path.join(Ao, f), os.path.join(R2, f), shallow=False) for f in ("b.md", "t.md", "c.csv")),
    )
    # doctor
    rc, o = run(
        "doctor",
        A,
        "--brief",
        os.path.join(Ao, "b.md"),
        "--doc",
        os.path.join(Ao, "t.md"),
        "--csv",
        os.path.join(Ao, "c.csv"),
    )
    ok("doctor passes after a full sync", rc == 0, o[-500:])
    moved = os.path.join(root, "moved")
    shutil.copytree(A, moved)
    f = sorted(glob.glob(os.path.join(moved, "roles-2026", "*.json")))[0]
    d = json.load(open(f))
    d["note"] = (d.get("note") or "") + " edited later"
    json.dump(d, open(f, "w"))
    rc, o = run("doctor", moved, "--brief", os.path.join(Ao, "b.md"), "--csv", os.path.join(Ao, "c.csv"))
    ok("doctor fails when a record changed after the reports were built", rc == 1 and "the data is now" in o, o[-300:])
    gmail_only = os.path.join(root, "stale")
    shutil.copytree(A, gmail_only)
    os.remove(os.path.join(gmail_only, "roles-2026", "rydo-20261014-1.json"))
    rc, o = run("doctor", gmail_only, "--csv", os.path.join(Ao, "c.csv"))
    ok(
        "doctor catches a lead linked to an application that is gone, and a CSV that no longer matches",
        rc == 1 and "not in the tracker" in o and "CSV has" in o,
        o[-400:],
    )
    b = open(os.path.join(Ao, "b.md")).read()
    ok(
        "brief shows Harbor as a lead and Rydo/Payvane as applications",
        "Harbor" in b and "Customer Success Manager, SME (new)" in b,
        [x for x in ("Harbor-Lumen", "HireCrest", "Customer Success Manager, SME (new)") if x not in b],
    )
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
