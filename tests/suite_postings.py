"""The postings log: ``postings-import`` and ``build --postings-csv``. Self-contained: builds its own fixture."""

import json, os, subprocess, sys, tempfile, csv

H = os.path.dirname(os.path.abspath(__file__))
ENV = dict(os.environ, PYTHONPATH=os.path.dirname(H))
ok = True


def chk(c, m):
    global ok
    print(("PASS " if c else "FAIL ") + m)
    ok &= bool(c)


def run(*a):
    return subprocess.run([sys.executable, "-m", "tracker", *a], capture_output=True, text=True, env=ENV)


d = tempfile.mkdtemp()
D = os.path.join(d, "dump")
os.makedirs(D + "/roles-2026")
os.makedirs(D + "/meta")
role = {
    "schema": 2,
    "company": "Rydo",
    "company_key": "rydo",
    "role": "Associate, Merchant Enablement",
    "role_known": True,
    "batch": "rydo-20261022",
    "applied": "2026-10-22",
    "applied_time": None,
    "stage": "no_reply",
    "outcome_date": None,
    "first_reply": None,
    "precision": {},
    "track": "operations",
    "referral": False,
    "referral_kind": None,
    "src": ["gmail"],
    "steps": [],
    "note": "",
    "updated": "2026-10-26",
    "channel": "company_site",
    "channel_basis": "inferred",
    "company_type": "tech_mnc",
}
json.dump(role, open(D + "/roles-2026/rydo-20261022-1.json", "w"))
json.dump(
    {
        "total": 1,
        "by_stage": {"no_reply": 1},
        "synced": "2026-10-26",
        "collections": ["roles-2026"],
        "posting_collections": ["postings-2026"],
        "fresh_days": 14,
        "ghost_days": 45,
        "ghost_days_referral": 30,
        "conv_days": 30,
    },
    open(D + "/meta/sync.json", "w"),
)
COLS = [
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


def write(rows, name):
    p = os.path.join(d, name)
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        [w.writerow(r) for r in rows]
    return p


r1 = dict.fromkeys(COLS, "")
r1.update(
    seen_date="2026-10-11",
    round="2026-10-11-1",
    company="Rydo",
    company_key="rydo",
    company_type="tech_mnc",
    role="Strategy Associate",
    link="https://rydo.example/jobs/1",
    track="operations",
    tier="1",
    priority_group="1",
    duplicate_verdict="new",
    salary_min="5000",
    salary_max="6500",
    salary_period="month",
    salary_source="posting",
    decision="pending",
)
r2 = dict(
    r1,
    company="Vexa AI",
    company_key="",
    role="AI Enablement Lead",
    link="https://vexa.ai/careers/2",
    tier="2",
    salary_min="",
    salary_max="",
    salary_period="",
    salary_source="",
)
p1 = write([r1, r2], "a.csv")
o = run("postings-import", D, p1, "--source", "test", "--apply", "yes", "--today", "2026-11-04")
chk(o.returncode == 0 and "2 posting writes (2 new)" in o.stdout, "import creates two postings")
f = json.load(open(D + "/postings-2026/rydo-20261011-1.json"))
chk(
    f["decision"] is None and f["salary_min"] == 5000 and f["source"] == "test",
    "'pending' becomes no decision; salary is a number; source kept",
)
chk(
    os.path.exists(D + "/postings-2026/vexa-ai-20261011-1.json"), "company_key derived from the company name when blank"
)
o = run("postings-import", D, p1, "--apply", "yes", "--today", "2026-11-04")
chk("0 posting writes" in o.stdout, "re-importing the same rows writes nothing")
p2 = write([dict(r1, decision="skip", decision_reason="too senior", salary_min="")], "b.csv")
o = run("postings-import", D, p2, "--apply", "yes", "--today", "2026-11-05")
f = json.load(open(D + "/postings-2026/rydo-20261011-1.json"))
chk(
    f["decision"] == "skip" and f["decision_date"] == "2026-11-05" and f["salary_min"] == 5000,
    "a later row fills the decision and never blanks a field",
)
o = run(
    "postings-import",
    D,
    write([dict(r1, link="https://rydo.example/jobs/9", tier="5", role="Other job")], "c.csv"),
    "--apply",
    "yes",
    "--today",
    "2026-11-05",
)
chk(
    o.returncode == 1 and "refused" in o.stdout and not os.path.exists(D + "/postings-2026/rydo-20261011-2.json"),
    "a bad value is refused and nothing is written",
)
os.chdir(d)
o = run(
    "build",
    D,
    "--doc",
    "doc.md",
    "--brief",
    "brief.md",
    "--csv",
    "a.out.csv",
    "--postings-csv",
    "p.csv",
    "--today",
    "2026-11-05",
)
chk(o.returncode == 0, "build with postings passes validation")
b = open("brief.md").read()
chk(
    "Strategy Associate (posting seen 11 Oct, Tier 1, decision: skip)" in b,
    "digest lists a posting not applied to, with its decision",
)
chk("**vexa-ai** (Vexa AI) · no applications" in b, "a company known only from postings gets its own digest line")
chk("Postings log: **2 postings**" in b, "snapshot carries the postings line")
chk(len(list(csv.DictReader(open("p.csv")))) == 2, "postings CSV has one row per posting")
o = run("doctor", D, "--postings-csv", "p.csv", "--today", "2026-11-05")
chk("postings CSV has" not in o.stdout, "doctor agrees on the postings row count")
os.remove(D + "/postings-2026/vexa-ai-20261011-1.json")
o = run("doctor", D, "--postings-csv", "p.csv", "--today", "2026-11-05")
chk("postings CSV has 2 rows, data folder 1" in o.stdout, "doctor catches a stale postings CSV")
x = json.load(open(D + "/postings-2026/rydo-20261011-1.json"))
x["tracker_id"] = "rydo-20261022-1"
json.dump(x, open(D + "/postings-2026/rydo-20261011-1.json", "w"))
o = run("build", D, "--brief", "brief2.md", "--today", "2026-11-05")
chk(
    "Strategy Associate (posting" not in open("brief2.md").read(),
    "an applied posting (tracker_id) is not listed twice in the digest",
)
o = run(
    "postings-import",
    D,
    write(
        [dict(r1, link="https://rydo.example/jobs/7", role="Fraud Analyst", company_type="other_mnc", tier="2")],
        "d.csv",
    ),
    "--apply",
    "yes",
    "--today",
    "2026-11-05",
)
chk(
    "TYPE   Rydo: company_type other_mnc -> tech_mnc" in o.stdout
    and json.load(open(D + "/postings-2026/rydo-20261011-2.json"))["company_type"] == "tech_mnc",
    "a posting at a tracked company takes the tracker's company type",
)
x = json.load(open(D + "/postings-2026/rydo-20261011-2.json"))
x["company_type"] = "startup_scaleup"
json.dump(x, open(D + "/postings-2026/rydo-20261011-2.json", "w"))
chk(
    "differs from the tracker" in run("check", D, "--today", "2026-11-05").stdout,
    "check catches a company type that differs from the tracker",
)
# v26 (1 Dec): the owner's own status on a posting (posting-calls/<posting id> = {s, d}, written by the dashboard)
x = json.load(open(D + "/postings-2026/rydo-20261011-2.json"))
x["company_type"] = "tech_mnc"
json.dump(x, open(D + "/postings-2026/rydo-20261011-2.json", "w"))
os.makedirs(D + "/posting-calls", exist_ok=True)
json.dump(
    {"s": "not_now", "d": "2026-11-05", "at": "2026-11-05T09:00:00Z"},
    open(D + "/posting-calls/rydo-20261011-2.json", "w"),
)
o = run("build", D, "--brief", "brief3.md", "--postings-csv", "p3.csv", "--today", "2026-11-05")
b3 = open("brief3.md").read()
chk(
    o.returncode == 0 and "Fraud Analyst (posting seen 11 Oct, Tier 2, status: not applying now (5 Nov))" in b3,
    "digest shows the status the owner set on a posting",
)
rows3 = {r["id"]: r for r in csv.DictReader(open("p3.csv"))}
chk(
    rows3["rydo-20261011-2"].get("owner_status") == "Not applying now"
    and rows3["rydo-20261011-2"].get("owner_status_date") == "2026-11-05"
    and rows3["rydo-20261011-1"].get("owner_status") == "",
    "postings CSV carries owner_status and its date",
)
chk("statuses set: 1 (not applying now 1)" in b3, "the postings line counts the statuses the owner set")
json.dump(
    {"s": "not_fit", "d": "2026-11-05"}, open(D + "/posting-calls/rydo-20261011-1.json", "w")
)  # rydo-20261011-1 is applied (tracker_id)
o = run("build", D, "--brief", "brief4.md", "--today", "2026-11-05")
b4 = open("brief4.md").read()
chk("status: not a good fit" not in b4, "a status on an applied posting is ignored")
o = run("check", D, "--today", "2026-11-05")
chk(
    "status on an applied posting" in o.stdout and o.returncode == 0,
    "check warns about a status on an applied posting, without failing",
)
json.dump({"s": "maybe", "d": "2026-11-05"}, open(D + "/posting-calls/rydo-20261011-2.json", "w"))
o = run("check", D, "--today", "2026-11-05")
chk(o.returncode != 0 and "status 'maybe' must be one of" in o.stdout, "check refuses an unknown status")
json.dump({"s": "gone", "d": "2026-11-05"}, open(D + "/posting-calls/nobody-20261011-9.json", "w"))
json.dump({"s": "gone", "d": "2026-11-05"}, open(D + "/posting-calls/rydo-20261011-2.json", "w"))
o = run("check", D, "--today", "2026-11-05")
chk(
    "status for a posting not in the log" in o.stdout and o.returncode == 0,
    "check warns about a status whose posting is gone",
)
json.dump({"s": "gone", "d": "2027-01-01"}, open(D + "/posting-calls/rydo-20261011-2.json", "w"))
chk(run("check", D, "--today", "2026-11-05").returncode != 0, "check refuses a status date in the future")
print("ALL PASS" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
