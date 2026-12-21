#!/usr/bin/env python3
"""The core: validation, the derived view, reports, the CSV, the duplicate check, lead merging and the CLI.
Self-contained: builds its own fixtures in a temp folder. Run: python3 tests/suite_tracker.py"""

import json, os, sys, tempfile, copy, csv, io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tracker as T

# The code ships with no personal settings. This suite runs every check under one profile like a real owner's:
# priority groups by track and title words, company aliases (brands and legal names), related employers, and
# regional words to ignore in company names and titles, and the Singapore region preset (its job boards). Commands below reuse it instead of reading meta/profile.json.
PROFILE = {
    "region": "sg",
    "priority_groups": [
        {"group": "unknown", "tracks": ["mixed"]},
        {"group": "3", "tracks": ["sales"]},
        {"group": "1", "title": "transformation|enablement|adoption"},
        {"group": "1", "tracks": ["operations"]},
        {"group": "2", "title": r"\b(robotics|robot|drones?)\b"},
    ],
    "aliases": {
        "kestrel": "orbitly",
        "orbitcloud": "orbitly",
        "wren": "orbitly",
        "wren-technologies": "orbitly",
        "parcelhub": "quickbite",
        "nimbus-web-services": "nimbus",
        "ministry-of-ports-and-harbours": "mph",
        "national-savings-fund-board": "nsf-board",
        "national-savings-fund": "nsf-board",
        "nsf": "nsf-board",
        "civic-technology-agency": "civtech",
        "rydofood": "rydo",
        "export-sg": "export-singapore",
    },
    # employers in one group: a lead at one shows the other's history as context
    "related": {"civtech": ["moda"], "moda": ["civtech"], "mph": ["export-singapore"], "export-singapore": ["mph"]},
    "company_suffixes": ["of-singapore", "singapore", "sg"],
    "target_groups": ["1", "2"],
    "title_stopwords": ["sg", "singapore", "sea", "kestrel", "orbitcloud", "wren"],
    "title_flags": [{"label": "Robotics in the title", "pattern": r"\b(robotics|robot|drones?)\b"}],
}
T.config.activate(PROFILE)
T.cli.activate_profile = lambda path: None


def role(i, company, role, applied, stage="no_reply", **kw):
    ck = i.rsplit("-", 2)[0]
    r = dict(
        schema=2,
        company=company,
        company_key=ck,
        role=role,
        role_known=True,
        batch=i.rsplit("-", 1)[0],
        applied=applied,
        applied_time=None,
        stage=stage,
        outcome_date=None,
        first_reply=None,
        precision={},
        track="operations",
        referral=False,
        src=["gmail"],
        steps=[],
        note="",
        updated=applied,
        channel="company_site",
        channel_basis="inferred",
        company_type="tech_mnc",
        referral_kind=None,
        id=i,
    )
    r.update(kw)
    return r


TODAY = "2026-10-07"
BASE = [
    role("acme-20261001-1", "Acme", "Ops Analyst", "2026-10-01"),  # 6 days: alive_new
    role("acme-20261001-2", "Acme", "Robotics Ops Specialist", "2026-10-01"),
    role("beta-20260901-1", "Beta", "Account Manager", "2026-09-01", track="sales"),  # 36 days: cooling
    role("gamma-20260701-1", "Gamma", "Analyst", "2026-07-01"),  # 98 days: unlikely
    role(
        "delta-20260801-1",
        "Delta",
        "Product Ops Exec",
        "2026-08-01",
        stage="rejected",
        first_reply="2026-08-03",
        outcome_date="2026-08-03",
        steps=[{"d": "2026-08-03", "t": "rejected", "note": "Rejected"}],
    ),
    role(
        "eps-20260910-1",
        "Eps",
        "Robotics Engineer",
        "2026-09-10",
        stage="active",
        first_reply="2026-09-15",
        track="development",
        steps=[{"d": "2026-09-15", "t": "interview", "note": "Online interview"}],
        referral=True,
        referral_kind="employee",
    ),
    role("zeta-20260823-1", "Zeta", "Ops Specialist", "2026-08-23"),  # exactly 45 days
    role("eta-20260808-1", "Eta", "Ops Specialist", "2026-08-08"),  # exactly 60 days: unlikely
    role("theta-20260923-1", "Theta", "Ops Specialist", "2026-09-23"),  # exactly 14 days: cooling
]
META = {
    "synced": TODAY,
    "total": len(BASE),
    "by_stage": {"no_reply": 6, "rejected": 1, "active": 1},
    "fresh_days": 14,
    "ghost_days": 60,
    "collections": ["roles-2026"],
}
META["by_stage"]["no_reply"] = sum(1 for r in BASE if r["stage"] == "no_reply")

fails = 0


def ok(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)))
    fails += not cond


def errs(rows, meta=META):
    return [m for s, i, m in T.validate(rows, meta, TODAY) if s == "ERROR"]


ok("clean fixture validates", errs(BASE) == [], errs(BASE))
r = copy.deepcopy(BASE)
r[0]["steps"] = [{"d": "2026-10-14", "t": "interview", "note": "future"}]
r[0]["stage"] = "active"
r[0]["first_reply"] = "2026-10-05"
ok("future step date is an error", any("future" in m for m in errs(r, None)))
r = copy.deepcopy(BASE)
r[0]["first_reply"] = "2026-10-02"
ok("no_reply with a reply date is an error", any("no_reply cannot" in m for m in errs(r)))
ok("meta total mismatch is an error", any("total" in m for m in errs(BASE[:-1])))
r = copy.deepcopy(BASE)
del r[2]["channel"]
ok("missing channel is an error", any("channel must" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[1]["referral_kind"] = "link"
ok("referral_kind without referral is an error", any("referral_kind must be null" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[5]["referral_kind"] = None
ok("referral without referral_kind is an error", any("referral_kind must be one of" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[1]["role"] = "Ops Analyst"
ok("same company + role + date twice is an error", any("duplicate application" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[3]["company_type"] = "startup_scaleup"
r.append(role("gamma-20260702-1", "Gamma", "X", "2026-07-02", company_type="tech_mnc"))
ok("one company with two company_types is an error", any("several company_type" in m for m in errs(r, None)))
r = copy.deepcopy(BASE)
r[4]["steps"] = [{"d": "2026-08-03", "t": "reply", "note": "x"}]
r[4]["stage"] = "no_reply"
r[4]["first_reply"] = None
r[4]["outcome_date"] = None
ok("reply step on a no_reply role is an error", any("stage is no_reply" in m for m in errs(r, None)))

v = T.View(copy.deepcopy(BASE), META, TODAY)

# posting_closed (11 Oct 2026): a no_reply role whose posting closed is Unlikely at once, and is still not a reply
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = True
vv = T.View(copy.deepcopy(r), META, TODAY)
ok(
    "posting_closed on a day-6 no_reply role = unlikely",
    vv.st(r[0]) == "unlikely" and vv.phase(r[0]) == "unlikely",
    vv.st(r[0]),
)
ok("posting_closed role is not counted as replied", not vv.replied(r[0]))
ok("posting_closed valid on no_reply", errs(r) == [], errs(r))
r2 = copy.deepcopy(BASE)
r2[4]["posting_closed"] = True
ok("posting_closed on a rejected role is an error", any("posting_closed" in m for m in errs(r2)))
r3 = copy.deepcopy(BASE)
r3[0]["posting_closed"] = "yes"
ok("posting_closed must be true/false", any("posting_closed" in m for m in errs(r3)))
ph = {r["id"]: v.phase(r) for r in v.rows}
ok("day 6 = alive_new", ph["acme-20261001-1"] == "alive_new", ph)
ok("day 14 = alive_cooling (boundary)", ph["theta-20260923-1"] == "alive_cooling", ph)
ok("day 45 = alive_cooling", ph["zeta-20260823-1"] == "alive_cooling", ph)
ok("day 60 = unlikely (boundary)", ph["eta-20260808-1"] == "unlikely", ph)
ok("rejected stays rejected", ph["delta-20260801-1"] == "rejected", ph)
rows = {r["id"]: r for r in v.rows}
ok(
    "rejection counts as any reply but not positive",
    v.replied(rows["delta-20260801-1"]) and not v.positive(rows["delta-20260801-1"]),
)
ok("active with interview is positive", v.positive(rows["eps-20260910-1"]))
ok(
    "active without an interview step is still positive",
    v.positive(dict(rows["eps-20260910-1"], steps=[{"d": "2026-09-15", "t": "reply", "note": "x"}])),
)
ok(
    "a title flag from the profile",
    v.flags(rows["acme-20261001-2"]) == ["Robotics in the title"] and not v.flags(rows["acme-20261001-1"]),
)

out = T.to_csv(v)
rd = list(csv.DictReader(io.StringIO(out)))
ok("csv: one row per role", len(rd) == len(BASE), len(rd))
ok("csv: all columns present", list(rd[0].keys()) == T.CSV_COLS)
ok("csv: batch_size counts roles sent together", {x["id"]: x["batch_size"] for x in rd}["acme-20261001-1"] == "2")
ok("csv: newest first", rd[0]["applied"] >= rd[-1]["applied"])

doc = (
    "# T\n\nhand-written intro\n\n"
    + "\n".join(f"<!-- gen:{b} -->\nOLDBLOCK\n<!-- /gen:{b} -->" for b in T.BLOCKS)
    + "\n\nhand-written caveats\n"
)
new = T.render(doc, v)
ok("render keeps hand-written text", "hand-written intro" in new and "hand-written caveats" in new)
ok("render replaces every block", "OLDBLOCK" not in new)
ok("render is idempotent", T.render(new, v) == new)
ok(
    "header quotes the data hash and the as-of date",
    "data unhashed, 9 roles" in new and "Views computed as of:** 2026-10-07" in new,
)
try:
    T.render("# no markers", v)
    ok("render refuses a doc without markers", False)
except SystemExit:
    ok("render refuses a doc without markers", True)

with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    for r in BASE:
        x = {k: y for k, y in r.items() if k != "id"}
        json.dump(x, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w"))
    json.dump(META, open(os.path.join(d, "meta", "sync.json"), "w"))
    rows2, meta2 = T.load(d)
    ok(
        "load reads an data folder (ids from file names)",
        len(rows2) == len(BASE) and {r["id"] for r in rows2} == {r["id"] for r in BASE},
    )
    open(os.path.join(d, "doc.md"), "w").write(doc)
    rc = T.main(["build", d, "--doc", os.path.join(d, "doc.md"), "--csv", os.path.join(d, "out.csv"), "--today", TODAY])
    ok(
        "build command exits 0 and writes doc + csv",
        rc == 0
        and os.path.exists(os.path.join(d, "out.csv"))
        and "OLDBLOCK" not in open(os.path.join(d, "doc.md")).read(),
    )
    bad = json.load(open(os.path.join(d, "roles-2026", "acme-20261001-1.json")))
    bad["first_reply"] = "2026-10-02"
    json.dump(bad, open(os.path.join(d, "roles-2026", "acme-20261001-1.json"), "w"))
    before = open(os.path.join(d, "doc.md")).read()
    rc = T.main(["build", d, "--doc", os.path.join(d, "doc.md"), "--today", TODAY])
    ok("build refuses to write when validation fails", rc == 1 and open(os.path.join(d, "doc.md")).read() == before)


# ---- added after round-2 audit
r = copy.deepcopy(BASE)
r[0]["channel"] = "unknown"
ok("unknown channel needs basis none", any("basis is none" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[0]["channel"] = "unknown"
r[0]["channel_basis"] = "none"
ok("unknown channel with basis none is valid", errs(r) == [], errs(r))
snap = T.g_snapshot(v)
ok(
    "snapshot splits replies into positive and rejected-without-interview",
    "positive** (interview logged or in conversation) and" in snap
    and "rejected or closed without an interview" in snap,
    snap,
)
ok(
    "priority hint: operations = 1, sales = 3, robotics = 2",
    v.group(rows["acme-20261001-1"]) == "1"
    and v.group(rows["beta-20260901-1"]) == "3"
    and T.View.group(dict(rows["eps-20260910-1"], track="project_product")) == "2",
)
rd = list(csv.DictReader(io.StringIO(T.to_csv(v))))
ok("csv carries last_synced and data_hash", rd[0]["last_synced"] == TODAY and "data_hash" in rd[0])
ok("csv steps_detail lists dated steps", any(x["steps_detail"] == "2026-09-15:interview" for x in rd))
vd, rs, _ = T.lead_check(rd, "Acme", "Ops Analyst", TODAY)
ok("lead: same title at same company = skip", vd == "skip", (vd, rs))
rd2 = [dict(x, outcome_date="2026-09-20") if x["company_key"] == "delta" else x for x in rd]
vd, rs, _ = T.lead_check(rd2, "Delta", "Head of Something Else", TODAY)
ok(
    "lead: other role at a company that rejected the owner in the last 30 days = caution with expiry",
    vd == "caution" and any("flag clears" in x for x in rs),
    (vd, rs),
)
vd, rs, _ = T.lead_check(rd, "Acme", "Ops Analyst (Singapore)", TODAY)
ok("lead: near-identical title = skip", vd == "skip", (vd, rs))
vd, rs, _ = T.lead_check(rd, "Brand New Co", "Ops Analyst", TODAY)
ok("lead: unknown company = new", vd == "new")
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    for r in BASE:
        json.dump(
            {k: y for k, y in r.items() if k != "id"}, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w")
        )
    stale = dict(META, total=3, by_stage={"no_reply": 3}, synced="2026-10-01", log=[])
    json.dump(stale, open(os.path.join(d, "meta", "sync.json"), "w"))
    rc = T.main(["meta", d, "--log", "test change", "--today", TODAY])
    m = json.load(open(os.path.join(d, "meta", "sync.json")))
    ok(
        "meta command recomputes totals, sets synced, appends log",
        rc == 0 and m["total"] == len(BASE) and m["synced"] == TODAY and m["log"][-1]["change"] == "test change",
    )
    real = T.config.today_local
    T.config.today_local = lambda: TODAY
    rc = T.main(["build", d, "--roles-json", os.path.join(d, "roles.json")])
    T.config.today_local = real
    ok(
        "build without --today uses today (not meta/sync.synced) and succeeds",
        rc == 0 and os.path.exists(os.path.join(d, "roles.json")),
    )

v2 = T.View(
    [
        (
            dict(
                r,
                outcome_date="2026-09-20",
                first_reply="2026-09-20",
                steps=[{"d": "2026-09-20", "t": "rejected", "note": "x"}],
            )
            if r["company_key"] == "delta"
            else dict(r)
        )
        for r in copy.deepcopy(BASE)
    ],
    META,
    TODAY,
)
cb = T.g_company(v2)
ok(
    "company table flags a rejection 17 days ago",
    any(l.startswith("| Delta") and "rejected ≤30d" in l for l in cb.splitlines()),
    cb,
)
v3 = T.View(copy.deepcopy(BASE), META, TODAY)
ok(
    "company table does not flag a rejection 65 days ago",
    any(l.startswith("| Delta") and "rejected ≤30d" not in l for l in T.g_company(v3).splitlines()),
)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    for r in BASE:
        json.dump(
            dict({k: y for k, y in r.items() if k != "id"}, updated=TODAY),
            open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w"),
        )
    json.dump(dict(META, synced="2026-10-01"), open(os.path.join(d, "meta", "sync.json"), "w"))
    real = T.config.today_local
    T.config.today_local = lambda: TODAY
    rc = T.main(["build", d, "--roles-json", os.path.join(d, "roles.json")])
    T.config.today_local = real
    ok(
        "build without --today uses today even when meta/sync.synced is older than record edits",
        rc == 0 and os.path.exists(os.path.join(d, "roles.json")),
    )


# ---- added after round-3 tests (8 Oct 2026)
ab = [dict(x) for x in rd]
ab[0] = dict(ab[0], company="Quill", company_key="quill", role="Product Analyst, S&O")
ab[1] = dict(ab[1], company="Ess", company_key="ess", role="AE, SG")
vd, rs, _ = T.lead_check(ab, "Quill", "Product Analyst, Strategy & Operations", TODAY)
ok("lead: abbreviated earlier title (S&O) still = skip", vd == "skip", (vd, rs))
vd, rs, _ = T.lead_check(ab, "Ess", "Account Executive, Singapore", TODAY)
ok("lead: AE = Account Executive = skip", vd == "skip", (vd, rs))
vd, rs, _ = T.lead_check(ab, "Ess", "Data Engineer", TODAY)
ok("lead: unrelated title at the same company = caution, not skip", vd == "caution", (vd, rs))
ok(
    "title_words expands LLM and drops brand words",
    T.title_words("LLM Specialist, Kestrel") == {"large", "language", "model", "specialist"},
    T.title_words("LLM Specialist, Kestrel"),
)
ok(
    "title_words folds plurals and drops location words",
    T.title_words("Operations Specialists, Singapore") == {"operation", "specialist"},
    T.title_words("Operations Specialists, Singapore"),
)
buf = io.StringIO()
real = sys.stdout
sys.stdout = buf
rc = T.main(["lead", "--help"])
sys.stdout = real
ok("--help prints usage and exits 0 instead of crashing", rc == 0 and "usage:" in buf.getvalue())
ml = T.summary_line(v)
ok(
    "summary line carries the snapshot numbers",
    ml.startswith(
        "As synced 7 Oct 2026 (views as of 7 Oct): 9 applications at 8 companies: In talks 1 (Eps), Alive 5 (2 new, 3 going cold), Unlikely 2"
    )
    and "Rejected 1, Hiring closed 0; of 7 matured, 2 got any reply: 1 positive" in ml
    and "1 referral" in ml
    and "Tracks: Operations 7, Sales 1, Development 1." in ml,
    ml,
)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    for r in BASE:
        json.dump(
            {k: y for k, y in r.items() if k != "id"}, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w")
        )
    json.dump(META, open(os.path.join(d, "meta", "sync.json"), "w"))
    p = os.path.join(d, "fresh.md")
    buf = io.StringIO()
    sys.stdout = buf
    rc = T.main(["build", d, "--doc", p, "--today", TODAY])
    sys.stdout = real
    fresh = open(p).read() if os.path.exists(p) else ""
    ok(
        "build --doc on a missing file creates the full doc from the TEMPLATE",
        rc == 0
        and fresh.startswith("# Job applications tracker (Owner)")
        and "## Caveats" in fresh
        and T.store.content_hash(d) + ", 9 roles" in fresh
        and all(f"<!-- gen:{b} -->" in fresh for b in T.TRACKER_BLOCKS),
    )
    ok("build --doc says it created the doc", "doc created" in buf.getvalue(), buf.getvalue())
    sys.stdout = io.StringIO()
    T.main(["build", d, "--doc", p, "--today", TODAY])
    sys.stdout = real
    ok("rebuilding the generated doc changes nothing", open(p).read() == fresh)
    c2 = os.path.join(d, "x.csv")
    sys.stdout = io.StringIO()
    T.main(["build", d, "--csv", c2, "--today", TODAY])
    sys.stdout = real
    ok(
        "every CSV row carries the hash of the data it was built from",
        {r["data_hash"] for r in csv.DictReader(open(c2))} == {T.store.content_hash(d)},
    )


# ---- added after round-4 tests (8 Oct 2026)
co = [dict(x) for x in rd]
co[0] = dict(co[0], company="Orbitly", company_key="orbitly", role="Search Strategy Operations Specialist")
co[1] = dict(co[1], company="MPH", company_key="mph", role="Manager, Ecosystem Development")
co[2] = dict(co[2], company="MODA", company_key="moda", role="AI Transformation Division Mgr (SNDG)")
co[3] = dict(co[3], company="MEDORA Group", company_key="medora-group", role="AI Specialist")
for name, key in [
    ("Kestrel Pte Ltd", "orbitly"),
    ("Kestrel Shop", "orbitly"),
    ("OrbitCloud Pte. Ltd.", "orbitly"),
    ("Ministry of Ports and Harbours", "mph"),
    ("National Savings Fund Board", "nsf-board"),
    ("Nimbus Web Services Singapore", "nimbus"),
    ("Parcelhub SE", "quickbite"),
    ("Singapore Ferries", "singapore-ferries"),
    ("Ministry of Ports & Harbours", "mph"),
    ("National Savings Fund (NSF) Board", "nsf-board"),
    ("National Savings Fund", "nsf-board"),
    ("Civic Technology Agency of Singapore", "civtech"),
    ("Wren Technologies Pte Ltd", "orbitly"),
    ("RydoFood", "rydo"),
    ("Export Singapore", "export-singapore"),
    ("Export SG", "export-singapore"),
    ("Rydo Holdings", "rydo"),
]:
    ok(f"company name {name!r} -> {key}", T.company_key_of(name) == key, T.company_key_of(name))
vd, rs, _ = T.lead_check(co, "Kestrel Pte Ltd", "Trust & Safety Operations Specialist", TODAY)
ok("lead: legal company name still finds the earlier applications (caution, not new)", vd == "caution", (vd, rs))
vd, rs, _ = T.lead_check(co, "Ministry of Ports and Harbours", "Manager, Ecosystem Development", TODAY)
ok("lead: full ministry name + same role = skip", vd == "skip", (vd, rs))
vd, rs, _ = T.lead_check(co, "MEDORA Group", "AI Specialist", TODAY)
ok('lead: "Group" suffix still matches = skip', vd == "skip", (vd, rs))
vd, rs, _ = T.lead_check(co, "CivTech", "AI Transformation Lead", TODAY)
ok(
    "lead: related employer listed as context, verdict stays new",
    vd == "new" and any("related employer" in x and "MODA" in x for x in rs),
    (vd, rs),
)
co5 = co + [dict(co[4], company="CivTech", company_key="civtech", role="Product Ops Exec", id="civtech-20260901-1")]
vd, rs, _ = T.lead_check(co5, "MODA", "Policy Manager", TODAY)
ok(
    "lead: related employer also listed when the verdict is caution",
    vd == "caution" and any("related employer" in x and "CivTech" in x for x in rs),
    (vd, rs),
)
buf = io.StringIO()
sys.stdout = buf
errbuf = io.StringIO()
realerr = sys.stderr
sys.stderr = errbuf
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    for r in BASE:
        json.dump(
            {k: y for k, y in r.items() if k != "id"}, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w")
        )
    json.dump(META, open(os.path.join(d, "meta", "sync.json"), "w"))
    rc = T.main(["summary", d, "--today", TODAY])
    sys.stdout = real
    sys.stderr = realerr
    ok(
        "summary prints only the line on stdout (checks go to stderr)",
        rc == 0 and buf.getvalue().strip() == ml and "errors" in errbuf.getvalue(),
        buf.getvalue(),
    )
    c1 = os.path.join(d, "before.csv")
    c2 = os.path.join(d, "after.csv")
    sys.stdout = io.StringIO()
    T.main(["build", d, "--csv", c1, "--today", TODAY])
    sys.stdout = real
    x = json.load(open(os.path.join(d, "roles-2026", "beta-20260901-1.json")))
    x.update(stage="rejected", first_reply=TODAY, outcome_date=TODAY)
    json.dump(x, open(os.path.join(d, "roles-2026", "beta-20260901-1.json"), "w"))
    json.dump(
        dict(
            company="New Co",
            company_key="new-co",
            role="Ops Lead",
            role_known=True,
            batch="new-co-20261007",
            applied=TODAY,
            applied_time=None,
            stage="no_reply",
            outcome_date=None,
            first_reply=None,
            precision={},
            track="operations",
            referral=False,
            src=["user"],
            steps=[],
            note="",
            updated=TODAY,
            schema=2,
            channel="careers_gov",
            channel_basis="stated",
            company_type="government",
            referral_kind=None,
        ),
        open(os.path.join(d, "roles-2026", "new-co-20261007-1.json"), "w"),
    )
    sys.stdout = io.StringIO()
    T.main(["meta", d, "--log", "t", "--today", TODAY])
    T.main(["build", d, "--csv", c2, "--today", "2026-10-21"])
    sys.stdout = real
    m = json.load(open(os.path.join(d, "meta", "sync.json")))
    ok(
        'meta log entries use the key "date"',
        m["log"][-1].get("date") == TODAY and "synced" not in m["log"][-1],
        m["log"][-1],
    )
    df = T.csv_diff(c1, c2)
    ok("diff lists the new role", any(l.startswith("NEW") and "New Co" in l for l in df), df)
    ok(
        "diff lists the stage change",
        any(l.startswith("CHANGED") and "Beta" in l and "stage no_reply → rejected" in l for l in df),
        df,
    )
    ok("diff lists a window crossing", any("crossed a window: new → going cold" in l and "Acme" in l for l in df), df)
pt = T.g_patterns(v)
ok(
    "patterns has target-group and title-flag rows, and no built-in big-tech row",
    "| Target (groups 1–2) vs rest | groups 1–2 |" in pt and "| Robotics in the title | yes |" in pt and "Big tech" not in pt,
    pt[-400:],
)
ok("by company shows the company_key", any(l.startswith("| Acme | acme |") for l in T.g_company(v).splitlines()))

# v6: lead-check digest, flag clear dates, confound notes
vv = T.View(copy.deepcopy(BASE), META, TODAY)
dg = T.g_digest(vv)
ok(
    "digest lists every company key A-Z",
    [l.split("**")[1] for l in dg.splitlines() if l.startswith("- **")] == sorted({r["company_key"] for r in BASE}),
    dg,
)
ok(
    "digest lists every title with its status",
    "Ops Analyst (new)" in dg
    and "Analyst (unlikely)" in dg
    and "Product Ops Exec (rejected)" in dg
    and "Robotics Engineer (IN TALKS)" in dg,
    dg,
)
rc = copy.deepcopy(BASE)
rc.append(
    role(
        "delta-20260930-1",
        "Delta",
        "Ops Lead",
        "2026-09-30",
        stage="rejected",
        first_reply="2026-10-02",
        outcome_date="2026-10-02",
    )
)
vc = T.View(rc, None, TODAY)
ok(
    "rejected <=30d flag carries its clear date (last rejection + 31 days)",
    "rejected ≤30d (clears 2 Nov)" in T.g_company(vc),
    T.g_company(vc),
)
ok("digest shows the same flag with clear date", "rejected ≤30d (clears 2 Nov)" in T.g_digest(vc))
old = copy.deepcopy(BASE)
old[4]["outcome_date"] = "2026-08-03"
ok(
    "no clear date once the rejection is older than 30 days",
    "rejected ≤30d (clears" not in T.g_company(T.View(old, META, TODAY)),
)
ru = copy.deepcopy(BASE)
ru[3]["role_known"] = False
ok(
    "digest marks unknown titles for a portal check",
    "title unknown: check the portal" in T.g_digest(T.View(ru, META, TODAY)),
)
ra = copy.deepcopy(BASE)
ra.append(role("orbitly-20260801-1", "Orbitly", "Ops", "2026-08-01"))
ok(
    "digest shows aliases that map to the key",
    "also matches:" in T.g_digest(T.View(ra, None, TODAY)) and "kestrel" in T.g_digest(T.View(ra, None, TODAY)),
)
rb = copy.deepcopy(BASE)
for n in range(1, 5):
    rb.append(role(f"big-20260801-{n}", "Big", f"Role {n}", "2026-08-01"))
ok(
    "patterns names who makes up the 4+ batch segment",
    "the '4+ roles that day' segment is Big 4 only" in T.g_patterns(T.View(rb, None, TODAY)),
    T.g_patterns(T.View(rb, None, TODAY))[-600:],
)
ok("patterns always ends with a confounds line", "Confounds (read before quoting a segment)" in T.g_patterns(vv))
ok("template has the digest section", "<!-- gen:digest -->" in T.TEMPLATE and "## Lead-check digest" in T.TEMPLATE)

# v7: title matching by meaning (found by a persona test)
cases = [
    ("Corvo", "Associate Consultant", "Consulting Assoc / Sr Assoc", "skip"),
    ("Vexa", "AI Enablement Lead", "AI Enablement Manager", "skip"),
    ("Elmwood", "AI Engineer", "AI Engineer (GenAI, Data & Optimisation), 6-month contract", "skip"),
    ("Pm", "Product Manager", "Product Analyst", "caution"),
    ("Sw", "SDR (SEA)", "SDR (AI & LLM)", "caution"),
    ("Mt", "Assistant Director, North-East Asia", "Senior/Assistant Director, ASEAN", "caution"),
]
for co, lead, prev, want in cases:
    rows_ = [
        {
            "company": co,
            "company_key": T.slug(co),
            "role": prev,
            "role_known": "True",
            "applied": "2026-09-01",
            "stage": "no_reply",
            "status_asof": "alive_cooling",
            "outcome_date": "",
            "matured": "True",
            "any_reply": "False",
        }
    ]
    got = T.lead_check(rows_, co, lead, TODAY)[0]
    ok(f'lead "{lead}" vs earlier "{prev}" is {want}', got == want, got)
ok(
    "title_words drops level and contract words and folds stems",
    T.title_words("Senior Consulting Lead, 6-month contract") == {"consult"},
    T.title_words("Senior Consulting Lead, 6-month contract"),
)

# v8: the short brief for one-company role analysis
bf = T.BRIEF_TEMPLATE
ok(
    "brief template has exactly header, snapshot, active, leads, digest",
    sorted(__import__("re").findall(r"<!-- gen:(\w+) -->", bf)) == ["active", "digest", "header", "leads", "snapshot"],
)
bdoc = T.render(bf, vv, required=T.BRIEF_BLOCKS)
ok(
    "rendered brief carries the digest and in-progress, not the full table",
    "## Lead-check digest" in bdoc
    and "gen:table" not in bdoc
    and "## Full tracker" not in bdoc
    and "## Patterns" not in bdoc,
)
ok(
    "brief is much smaller than the full doc",
    len(bdoc) < 0.6 * len(T.render(T.TEMPLATE, vv)),
    (len(bdoc), len(T.render(T.TEMPLATE, vv))),
)
ok("full doc points role analysis at the brief", "brief.md" in T.TEMPLATE)

# v9: a superseded (merged) document is hidden by load(); nothing is deleted
_d = tempfile.mkdtemp()
os.makedirs(os.path.join(_d, "roles-2026"))
os.makedirs(os.path.join(_d, "meta"))
json.dump(dict(META), open(os.path.join(_d, "meta", "sync.json"), "w"))
_a = role("vexa-20260906-1", "Vexa", "AI Enablement Manager", "2026-09-06", precision={"applied": "month"})
_a.pop("id")
_b = role("vexa-20261006-1", "Vexa", "AI Enablement Manager", "2026-10-06", superseded_by="vexa-20260906-1")
_b.pop("id")
_c = role("solo-20261006-1", "Solo", "Analyst", "2026-10-06", superseded_by="missing-20260101-1")
_c.pop("id")
for _n, _r in (("vexa-20260906-1", _a), ("vexa-20261006-1", _b), ("solo-20261006-1", _c)):
    json.dump(_r, open(os.path.join(_d, "roles-2026", _n + ".json"), "w"))
_rows, _ = T.load(_d)
ok(
    "load hides a document superseded by an existing one",
    sorted(r["id"] for r in _rows) == ["solo-20261006-1", "vexa-20260906-1"],
    [r["id"] for r in _rows],
)
ok(
    "load keeps a document whose superseded_by target is missing (never hides silently)",
    any(r["id"] == "solo-20261006-1" for r in _rows),
)

# v11: in-conversation clock (each company step restarts 30 days; own follow-ups do not; 30 days quiet = unlikely)
_cv = [
    role(
        "c1-20260801-1",
        "C1",
        "X",
        "2026-08-01",
        stage="active",
        first_reply="2026-08-20",
        steps=[{"d": "2026-08-20", "t": "interview", "note": "i"}],
    ),
    role(
        "c2-20260801-1",
        "C2",
        "X",
        "2026-08-01",
        stage="active",
        first_reply="2026-08-10",
        steps=[{"d": "2026-08-10", "t": "reply", "note": "r"}, {"d": "2026-10-01", "t": "interview", "note": "i"}],
    ),
    role(
        "c3-20260801-1",
        "C3",
        "X",
        "2026-08-01",
        stage="active",
        first_reply="2026-09-01",
        steps=[{"d": "2026-09-01", "t": "interview", "note": "i"}, {"d": "2026-10-05", "t": "followup", "note": "f"}],
    ),
    role("c4-20260801-1", "C4", "X", "2026-08-01", stage="active", first_reply="2026-09-08", steps=[]),
    role(
        "c5-20260801-1",
        "C5",
        "X",
        "2026-08-01",
        stage="active",
        first_reply="2026-09-07",
        steps=[{"d": None, "t": "interview", "note": "undated"}],
    ),
]
_v = T.View(copy.deepcopy(_cv), dict(META, conv_days=30), TODAY)
_s = {r["company"]: _v.st(r) for r in _v.rows}
ok("48 days after the last company step -> unlikely", _s["C1"] == "unlikely", _s)
ok("a newer company step restarts the clock", _s["C2"] == "active", _s)
ok("own follow-up does not restart the clock (36 days -> unlikely)", _s["C3"] == "unlikely", _s)
ok("29 days after first reply -> still active", _s["C4"] == "active", _s)
ok("exactly 30 days (undated step ignored) -> unlikely", _s["C5"] == "unlikely", _s)


# v12: leads from project chats. A lead never becomes a second application, whatever order the chat pull and the Gmail sweep run in.
def chat(cid, ts, title="t"):
    return {"url": f"https://claude.ai/chat/{cid}", "title": title, "updated_at": ts}


def cand(cid, ts, *leads, kind="lead"):
    return {"chat": chat(cid, ts), "kind": kind, "leads": list(leads)}


def L(company, role, **kw):
    d = dict(company=company, role=role, source="posting")
    d.update(kw)
    return d


def run(cands, roles, leads=(), ledger=None, today="2026-10-11"):
    p = T.lead_plan(cands, roles, list(leads), ledger or {}, today)
    out = {x["id"]: dict(x) for x in leads}
    for w in p["writes"]:
        out[w["doc_id"]] = dict(w["data"], id=w["doc_id"])
    return p, list(out.values())


def state(leads):
    return sorted((x["id"], x["stage"], x.get("role_id"), x["role"], len(x["chats"])) for x in leads)


R_U = role("medlyn-20261008-1", "Medlyn", "Jr. Business Development", "2026-10-08", track="sales")
C_U = cand("u1", "2026-10-09T05:00:00Z", L("Medlyn", "Junior BD", first_seen="2026-10-09"))

# 1-2: the owner checked the role in a chat, then applied (or the other way round): same end state, one application, one linked lead
p1, a = run([C_U], [])  # chat first, nothing applied yet
ok(
    "lead before applying: open, no role link",
    state(a) == [("medlyn-20261009-1", "open", None, "Junior BD", 1)],
    state(a),
)
p2, a2 = run([], [R_U], a)  # Gmail sweep adds the role; reconcile links it
_, b2 = run([C_U], [R_U])  # Gmail first, then the chat
ok(
    "chat-first then Gmail == Gmail-first then chat",
    state(a2) == state(b2) == [("medlyn-20261009-1", "applied", "medlyn-20261008-1", "Junior BD", 1)],
    (state(a2), state(b2)),
)
ok(
    "a lead never adds an application (roles untouched)",
    all(w["collection"].startswith("leads-") for w in p1["writes"] + p2["writes"]),
)

# 3: re-running the same chats writes nothing and does not reread them
led = T.lead_plan([C_U], [R_U], [], {}, "2026-10-11")["ledger"]
p3, _ = run([C_U], [R_U], b2, led)
ok("same chat, same updated_at -> skipped, 0 writes", not p3["writes"] and len(p3["skipped"]) == 1, p3)

# 4: the owner went back to the chat for another role at the same company (first one already applied)
C_U2 = cand(
    "u1",
    "2026-10-12T09:00:00Z",
    L("Medlyn", "Junior BD", first_seen="2026-10-09", tier="2"),
    L("Medlyn", "Key Account Manager", first_seen="2026-10-12"),
)
p4, a4 = run([C_U2], [R_U], b2, led, today="2026-10-12")
ok(
    "revisited chat: old lead updated in place, new role -> new lead, still one application",
    state(a4)
    == [
        ("medlyn-20261009-1", "applied", "medlyn-20261008-1", "Junior BD", 1),
        ("medlyn-20261012-1", "open", None, "Key Account Manager", 1),
    ],
    state(a4),
)
ok(
    "revisited chat: tier picked up from the newer chat",
    next(x for x in a4 if x["id"] == "medlyn-20261009-1").get("tier") == "2",
)

# 5: same role discussed in two chats; an older chat processed later never overwrites the newer one
new_c = cand("n1", "2026-10-11T10:00:00Z", L("Acme", "Ops Analyst", tier="1", first_seen="2026-10-11"))
old_c = cand("o1", "2026-10-05T10:00:00Z", L("Acme", "Operations Analyst", tier="3", first_seen="2026-10-05"))
_, a5 = run([new_c], [])
_, b5 = run([old_c], [], a5)
x5 = b5[0]
ok(
    "two chats, one lead: earliest first_seen kept, newer tier kept, both chats listed",
    len(b5) == 1 and x5["first_seen"] == "2026-10-05" and x5["tier"] == "1" and len(x5["chats"]) == 2,
    x5,
)
_, c5 = run([old_c, new_c], [])
ok(
    "input order of chats does not change the result (id aside)",
    [x[1:] for x in state(c5)] == [x[1:] for x in state(b5)] and c5[0]["tier"] == "1",
    (state(c5), state(b5)),
)
ok(
    "lead id keeps the first chat date while first_seen moves earlier, and still validates",
    b5[0]["id"] == "acme-20261011-1"
    and not [m for s_, i_, m in T.validate_leads(b5, [], "2026-10-11") if s_ == "ERROR"],
    T.validate_leads(b5, [], "2026-10-11"),
)

# 6: applied through the agency: receipt is from Keystone, the lead names the client
R_A = role("keystone-search-group-20261013-1", "Keystone Search Group", "Product Manager", "2026-10-13", track="sales")
C_W = cand(
    "w1",
    "2026-10-11T10:11:00Z",
    L(
        "Harbor-Lumen",
        "Product Manager (Cobalt Networks portfolio)",
        source="recruiter",
        via="Keystone Search Group (Pat Lee)",
        first_seen="2026-10-11",
    ),
)
_, a6 = run([C_W], [R_A])
ok(
    "receipt under the agency name links to the client-named lead",
    a6[0]["role_id"] == "keystone-search-group-20261013-1",
    state(a6),
)

# 7: ambiguity is asked, never guessed
R_X = role("acme-20261001-1", "Acme", "Role title unknown", "2026-10-01", role_known=False)
p7, a7 = run([cand("x", "2026-10-05T00:00:00Z", L("Acme", "Strategy Analyst", first_seen="2026-10-05"))], [R_X])
ok(
    "unknown-title application at the same company -> question, no link",
    a7[0]["role_id"] is None and any("title unknown" in q for q in p7["asks"]),
    p7["asks"],
)
R_OLD = role("acme-20260601-1", "Acme", "Strategy Analyst", "2026-06-01")
p8, a8 = run([cand("y", "2026-10-05T00:00:00Z", L("Acme", "Strategy Analyst", first_seen="2026-10-05"))], [R_OLD])
ok(
    "same title applied 4 months earlier -> question (re-application?), no link",
    a8[0]["role_id"] is None and any("new one" in q for q in p8["asks"]),
    p8["asks"],
)
p9, a9 = run(
    [
        cand(
            "z",
            "2026-10-05T00:00:00Z",
            L("Acme", "Strategy Analyst", first_seen="2026-10-05"),
            L("Acme", "Strategy Manager", first_seen="2026-10-05"),
        )
    ],
    [],
)
ok(
    "title inside a longer title is the same job (repo rule: near-identical)",
    T.title_match("Strategy Analyst", "Strategy and Planning Analyst") == "same",
)
ok(
    "similar titles in one chat -> two leads, no question (the chat treats them as two roles)",
    len(a9) == 2 and not any("same as" in q for q in p9["asks"]),
    (state(a9), p9["asks"]),
)
p9c, a9c = run(
    [
        cand(
            "z3",
            "2026-11-21T00:00:00Z",
            L("Acme", "AI & Automation Engineer", first_seen="2026-11-21"),
            L("Acme", "AI Engineer (agent team)", first_seen="2026-11-21"),
        )
    ],
    [],
)
ok("two titles from one chat stay two leads even when one sits inside the other", len(a9c) == 2, state(a9c))
p9b, a9b = run(
    [cand("z2", "2026-10-06T00:00:00Z", L("Acme", "Strategy Manager", first_seen="2026-10-06"))],
    [],
    [x for x in a9 if x["role"] == "Strategy Analyst"],
)
ok(
    "similar title from another chat -> new lead plus a question",
    len(a9b) == 2 and any("same as" in q for q in p9b["asks"]),
    (state(a9b), p9b["asks"]),
)
pq, _ = run([], [], [dict(a9[0], decision="apply", decision_date="2026-10-01")], today="2026-10-11")
ok("the owner said apply 10 days ago, no receipt -> question", any("no receipt" in q for q in pq["asks"]), pq["asks"])
e = [m for s_, i_, m in T.validate_leads([dict(b2[0], track="ops")], [R_U], "2026-10-11") if s_ == "ERROR"]
ok("lead track must use the tracker vocabulary", any("track must be" in m for m in e), e)

# 8: only what the owner stated or what is sourced gets in
c10 = cand(
    "p",
    "2026-10-11T00:00:00Z",
    L(
        "Beta",
        "AM",
        pay=[
            {"text": "S$85-120k (Gemini)", "basis": "secondary", "verified": False},
            {"text": "S$5-6.5k a month (posting)", "basis": "posted", "verified": True},
        ],
        decision="apply",
        first_seen="2026-10-11",
    ),
)
p10, a10 = run([c10], [])
ok(
    "unverified pay held back as a question; sourced pay kept",
    [p["text"] for p in a10[0]["pay"]] == ["S$5-6.5k a month (posting)"]
    and any("unverified" in q for q in p10["asks"]),
    (a10[0]["pay"], p10["asks"]),
)
ok(
    "a decision the owner did not state is dropped",
    a10[0].get("decision") is None and any("not stated" in q for q in p10["asks"]),
)
c11 = cand("p", "2026-10-12T00:00:00Z", L("Beta", "AM", decision="skip", decision_stated=True, first_seen="2026-10-11"))
_, a11 = run([c11], [], a10)
ok("a stated skip -> dropped", a11[0]["stage"] == "dropped" and a11[0]["decision"] == "skip", a11[0])
c12 = cand(
    "p",
    "2026-10-14T00:00:00Z",
    L("Beta", "Account Manager", decision="apply", decision_stated=True, first_seen="2026-10-11"),
)
_, a12 = run([c12], [role("beta-20261014-1", "Beta", "Account Manager", "2026-10-14")], a11, today="2026-10-14")
ok(
    "changed their mind and applied -> applied and linked",
    a12[0]["stage"] == "applied" and a12[0]["role_id"] == "beta-20261014-1",
    a12[0],
)

# 9: a merged (superseded) application is followed, not left dangling
R_S1 = role("gam-20261001-1", "Gam", "Ops Lead", "2026-10-01")
_, a13 = run([cand("g", "2026-10-02T00:00:00Z", L("Gam", "Ops Lead", first_seen="2026-10-02"))], [R_S1])
R_S2 = role("gam-20261001-2", "Gam", "Ops Lead", "2026-10-01")  # R_S1 hidden as superseded by R_S2 after a data fix
p13, b13 = run([], [R_S2], a13)
ok(
    "link to a removed application is cleared and relinked to the canonical one",
    b13[0]["role_id"] == "gam-20261001-2" and any("no longer exists" in q for q in p13["asks"]),
    (b13[0]["role_id"], p13["asks"]),
)

# 10: validation
good = b2[0]
ok(
    "valid lead passes",
    not [m for s, i, m in T.validate_leads([good], [R_U], "2026-10-11") if s == "ERROR"],
    T.validate_leads([good], [R_U], "2026-10-11"),
)
dup = dict(good, id="medlyn-20261009-2", role_id=None, stage="open")
e = [m for s, i, m in T.validate_leads([good, dup], [R_U], "2026-10-11") if s == "ERROR"]
ok("duplicate lead (same company + title) is an error", any("same company and title" in m for m in e), e)
e = [m for s, i, m in T.validate_leads([dict(good, role_id=None)], [R_U], "2026-10-11") if s == "ERROR"]
ok("applied without role_id is an error", any("applied exactly when" in m for m in e), e)
e = [
    m
    for s, i, m in T.validate_leads(
        [dict(good, pay=[{"text": "x", "basis": "secondary", "verified": False}])], [R_U], "2026-10-11"
    )
    if s == "ERROR"
]
ok("unverified pay in the database is an error", any("verified true" in m for m in e), e)
e = [
    m
    for s, i, m in T.validate_leads([good, dict(good, id="medlyn-20261009-2", role="Sales Ops")], [R_U], "2026-10-11")
    if s == "ERROR"
]
ok("two leads linked to one application is an error", any("same application" in m for m in e), e)

# 11: outbound: other chats see leads in the brief's digest and Leads block
_v = T.View(copy.deepcopy(BASE), META, TODAY)
_v.leads = [dict(a6[0], role_id=None, stage="talking")]
dg = T.g_digest(_v)
lb = T.g_leads(_v)
ok(
    'digest lists a lead-only company with "no applications"',
    "**harbor-lumen** (Harbor-Lumen) · no applications" in dg and "in talks, not applied" in dg,
    dg[-300:],
)
ok(
    "brief Leads block names the lead, its source and agency",
    "Harbor-Lumen" in lb and "recruiter via Keystone Search Group" in lb,
    lb,
)


# v13: architecture audit fixes (11 Oct)
ok(
    "timestamps compare in time order whatever the format",
    T.ts_norm("2026-10-11T10:11:35Z") < T.ts_norm("2026-10-11T10:11:35.945625+00:00")
    and T.ts_norm("2026-10-11T18:11:35+08:00") == T.ts_norm("2026-10-11T10:11:35Z"),
)
ok(
    "a chat updated 17:30 UTC counts as the next day in Singapore",
    T.leads.local_date("2026-10-11T17:30:00Z") == "2026-10-12",
)
led_z = {"chats": {"u1": {"updated_at": "2026-10-09T05:00:00Z", "leads": []}}}
pz, _ = run(
    [cand("u1", "2026-10-09T05:00:00.000000+00:00", L("Medlyn", "Junior BD", first_seen="2026-10-09"))],
    [R_U],
    b2,
    led_z,
)
ok(
    "same chat time in another format -> still skipped (no reread, no rewrite)",
    not pz["writes"] and len(pz["skipped"]) == 1,
    pz,
)
pn, an = run([cand("late", "2026-10-11T17:30:00Z", L("Zed", "Ops Analyst"))], [])
ok(
    "default first_seen and lead id use the owner's time zone date",
    an[0]["first_seen"] == "2026-10-12" and an[0]["id"] == "zed-20261012-1",
    (an[0]["first_seen"], an[0]["id"]),
)
pp = T.lead_plan([], [], [], {"last_pull": "2026-10-01T00:00:00Z"}, "2026-10-11", "2026-10-11T10:00:00+00:00")
ok(
    "last_pull records when the pull ran, even with no new chats",
    pp["ledger"]["last_pull"].startswith("2026-10-11T10:00"),
    pp["ledger"],
)
ok(
    "bracketed team tags do not make different jobs look alike",
    T.title_match("Inbound Sales Rep (SME&G)", "SDR (SME&G)") != "same"
    and T.title_match("Product Manager (Cobalt Networks portfolio)", "Product Manager") == "same",
)
ok(
    "different bracketed focuses on the same base title are asked about, not linked (Pixelfort, 13 Nov)",
    T.title_match(
        "Associate, Game Operations (mini-games)",
        "Associate / Senior Associate, Game Operations (Customer Service and AI)",
    )
    == "maybe"
    and T.title_match(
        "Associate / Senior Associate, Game Operations (User Operations)",
        "Associate / Senior Associate, Game Operations (Customer Service and AI)",
    )
    == "maybe"
    and T.title_match("Business Analyst (12-month Contract)", "Business Analyst (Contract)") == "same",
)
_d = [
    role("acme-20261001-1", "Acme", "Ops Analyst", "2026-10-01", src=["user"]),
    role("acme-20261004-1", "Acme", "Operations Analyst", "2026-10-04"),
]
_w = [m for s_, i_, m in T.validate(_d, None, TODAY) if s_ == "WARN" and "same title" in m]
ok("same title at one company a few days apart -> warning (an owner report + receipt logged twice?)", len(_w) == 1, _w)
_d[1]["note"] = "Separate requisition from the 1 Oct one"
_d2 = [dict(_d[0], req_id="111", note=""), dict(_d[1], req_id="112", note="")]
ok(
    "...or they carry different requisition numbers (Nimbus BridgeToASEAN 20/21 Jul)",
    not [m for s_, i_, m in T.validate(_d2, None, TODAY) if s_ == "WARN" and "same title" in m],
)
ok(
    "...unless the note says they are separate",
    not [m for s_, i_, m in T.validate(_d, None, TODAY) if s_ == "WARN" and "same title" in m],
)
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    os.makedirs(os.path.join(d, "leads-2026"))
    for r in BASE:
        json.dump(
            {k: y for k, y in r.items() if k != "id"}, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w")
        )
    json.dump(dict(META, lead_collections=["leads-2026"]), open(os.path.join(d, "meta", "sync.json"), "w"))
    real = sys.stdout
    buf = io.StringIO()
    sys.stdout = buf
    T.main(["meta", d, "--log", "x", "--today", TODAY])
    T.main(["meta", d, "--log", "x", "--today", TODAY])
    sys.stdout = real
    ok(
        "meta --log run twice adds one log line",
        [e["change"] for e in json.load(open(os.path.join(d, "meta", "sync.json")))["log"]].count("x") == 1,
    )
    bad = os.path.join(d, "bad.json")
    json.dump([cand("b1", "2026-10-05T00:00:00Z", L("Acme", "Ops Lead", source="linkedin"))], open(bad, "w"))
    buf = io.StringIO()
    sys.stdout = buf
    rc = T.main(["plan", d, bad, "--apply", "yes", "--today", TODAY])
    sys.stdout = real
    ok(
        "plan refuses to apply candidates that would fail validation (bad source)",
        rc == 1 and not os.listdir(os.path.join(d, "leads-2026")) and "refused" in buf.getvalue(),
        buf.getvalue()[-200:],
    )
    good = os.path.join(d, "good.json")
    json.dump(
        [
            cand("g1", "2026-10-05T00:00:00Z", L("Acme", "Ops Lead")),
            cand("g2", "2026-10-06T00:00:00Z", L("Acme", "Customer Ops Lead"), L("Acme", "Data Lead")),
        ],
        open(good, "w"),
    )
    buf = io.StringIO()
    sys.stdout = buf
    T.main(["plan", d, good, "--apply", "yes", "--today", TODAY])
    ids = sorted(os.listdir(os.path.join(d, "leads-2026")))
    T.main(["build", d, "--brief", os.path.join(d, "b.md"), "--csv", os.path.join(d, "c.csv"), "--today", TODAY])
    rc_ok = T.main(
        ["doctor", d, "--brief", os.path.join(d, "b.md"), "--csv", os.path.join(d, "c.csv"), "--today", TODAY]
    )
    f_ = os.path.join(d, "leads-2026", ids[0])
    x_ = json.load(open(f_))
    x_["updated"] = "2026-10-08"
    json.dump(x_, open(f_, "w"))
    rc_old = T.main(
        ["doctor", d, "--brief", os.path.join(d, "b.md"), "--csv", os.path.join(d, "c.csv"), "--today", TODAY]
    )
    out = buf.getvalue()
    sys.stdout = real
    ok("doctor passes on freshly built docs", rc_ok == 0, out[-400:])
    ok("doctor catches reports built before a record changed", rc_old == 1 and "the data is now" in out, out[-400:])
    lids = [i[:-5] for i in ids]
    buf = io.StringIO()
    sys.stdout = buf
    T.main(["supersede-lead", d, lids[0], lids[1], "--today", TODAY])
    sys.stdout = real
    after_ = T.load_leads(d, {"lead_collections": ["leads-2026"]})
    ok(
        "supersede-lead hides the dropped lead and keeps its chats on the kept one",
        [x["id"] for x in after_] == [lids[0], lids[2]] and len(after_[0]["chats"]) == 2,
        [(x["id"], len(x["chats"])) for x in after_],
    )
    ok(
        "...and the merged result still validates",
        not [m for s_, i_, m in T.validate_leads(after_, BASE, TODAY) if s_ == "ERROR"],
    )


# agent review of posting_closed (11 Oct 2026)
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = False
ok("posting_closed false is an error (true or leave out)", any("posting_closed must be true" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = None
ok("posting_closed null is an error", any("posting_closed must be true" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[4]["posting_closed"] = True
ok("error on a rejected role says to delete the flag", any("delete posting_closed" in m for m in errs(r)))
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = True
ok(
    "posting_closed without a closing note warns",
    any(s == "WARN" and "posting_closed" in m for s, i, m in T.validate(r, META, TODAY)),
)
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = True
r[0]["note"] = "Posting no longer accepting applications"
ok(
    "posting_closed with a closing note has no warning",
    not any("posting_closed" in m for s, i, m in T.validate(r, META, TODAY)),
)
r = copy.deepcopy(BASE)
r.append(role("undatedco-undated-1", "Undated Co", "X", None, note="no email"))
ok(
    "no_reply without an applied date is an error (build would crash)",
    any("needs an applied date" in m for m in errs(r, None)),
)
r = copy.deepcopy(BASE)
r[0]["posting_closed"] = True
r[0]["note"] = "Posting no longer accepting applications"
vv = T.View(copy.deepcopy(r), META, TODAY)
rows_csv = list(csv.DictReader(io.StringIO(T.to_csv(vv))))
ok(
    "CSV has a posting_closed column: true only on the flagged role",
    [x["posting_closed"] for x in rows_csv].count("true") == 1 and "posting_closed" in rows_csv[0],
    rows_csv[0].keys(),
)
ok(
    "CSV status of a flagged day-6 role is unlikely",
    [x["status_asof"] for x in rows_csv if x["posting_closed"] == "true"] == ["unlikely"],
)
verdict, reasons, _ = T.lead_check(rows_csv, "Acme", "Ops Analyst", TODAY)
ok(
    "lead check says posting closed in the skip reason",
    verdict == "skip" and any("posting closed" in x for x in reasons),
    reasons,
)
# --- v22 (4 Nov): a lead the owner already said is a different job from an application is never asked about again
_roles = [
    {
        "id": "acme-20261016-3",
        "company": "Acme",
        "company_key": "acme",
        "role": "Kestrel Shop - Automation Specialist, Operational Risk Analysis",
        "role_known": True,
        "applied": "2026-10-16",
    }
]
_lead = {
    "id": "acme-20261015-2",
    "company": "Acme",
    "company_key": "acme",
    "role": "Automation Specialist (AI Data Service Operations)",
    "role_known": True,
    "first_seen": "2026-10-15",
}
ok("similar title without distinct_from is a question", T.find_role(_lead, _roles)[0] == "ask")
ok(
    "distinct_from silences that question for good",
    T.find_role(dict(_lead, distinct_from=["acme-20261016-3"]), _roles)[0] == "none",
)
_bad = dict(
    _lead,
    schema=1,
    source="posting",
    last_seen="2026-10-15",
    stage="open",
    chats=[{"url": "u"}],
    updated="2026-10-15",
    distinct_from=["nope-1"],
)
ok(
    "distinct_from must point at a real application",
    any("distinct_from nope-1" in m for _, _, m in T.validate_leads([_bad], _roles, "2026-11-04")),
)
# --- v24 (6 Nov): an estimated application date (the owner's call) keeps the row out of every timing figure
ok("estimated applied date is not timed", T.View.timed({"precision": {"applied": "estimated"}}) is False)
ok("an exact row is still timed", T.View.timed({"precision": {}}) is True)
print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
