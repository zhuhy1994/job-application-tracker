#!/usr/bin/env python3
"""The waiting rules: ghost_days 45, ghost_days_referral 30, precision 'estimated', and window validation.
Self-contained: builds its own fixtures. Run: python3 tests/suite_rules.py"""

import json, os, sys, tempfile, copy, csv, io, re
import datetime as dt

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tracker as T

TODAY = "2026-10-19"
TD = dt.date.fromisoformat(TODAY)
D = lambda n: (TD - dt.timedelta(days=n)).isoformat()  # date n days before TODAY
fails = 0


def ok(name, cond, extra=""):
    global fails
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else "  " + str(extra)[:600]))
    fails += not cond


def role(key, company, title, applied, stage="no_reply", n=1, **kw):
    i = f"{key}-{applied.replace('-', '')}-{n}"
    r = dict(
        schema=2,
        company=company,
        company_key=key,
        role=title,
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
    if kw.pop("ref", False):
        r.update(referral=True, referral_kind="link")
    r.update(kw)
    return r


def meta_for(rows, **over):
    from collections import Counter

    m = {
        "synced": TODAY,
        "total": len(rows),
        "by_stage": dict(Counter(r["stage"] for r in rows)),
        "fresh_days": 14,
        "ghost_days": 45,
        "ghost_days_referral": 30,
        "conv_days": 30,
        "collections": ["roles-2026"],
    }
    m.update(over)
    return {k: x for k, x in m.items() if x is not ...}


def errs(rows, meta):
    return [m for s, i, m in T.validate(rows, meta, TODAY) if s == "ERROR"]


# ---------------------------------------------------------------- windows: boundaries
W = [
    role("n13", "N13", "Ops Analyst", D(13)),
    role("n14", "N14", "Ops Analyst", D(14)),
    role("n44", "N44", "Ops Analyst", D(44)),
    role("n45", "N45", "Ops Analyst", D(45)),
    role("r13", "R13", "Ops Analyst", D(13), ref=True),
    role("r14", "R14", "Ops Analyst", D(14), ref=True),
    role("r29", "R29", "Ops Analyst", D(29), ref=True),
    role("r30", "R30", "Ops Analyst", D(30), ref=True),
    role("r44", "R44", "Ops Analyst", D(44), ref=True),
    role(
        "rpc",
        "RPC",
        "Ops Analyst",
        D(5),
        ref=True,
        posting_closed=True,
        note="posting closed to applications (owner screenshot)",
    ),
    role(
        "ract",
        "RACT",
        "Ops Analyst",
        D(100),
        stage="active",
        ref=True,
        first_reply=D(10),
        steps=[{"d": D(10), "t": "interview", "note": "x"}],
    ),
    role("rq29", "RQ29", "Ops Analyst", D(100), stage="active", ref=True, first_reply=D(29)),
    role("rq30", "RQ30", "Ops Analyst", D(100), stage="active", ref=True, first_reply=D(30)),
]
MW = meta_for(W)
ok("window fixture validates", errs(W, MW) == [], errs(W, MW))
v = T.View(copy.deepcopy(W), MW, TODAY)
ph = {r["company_key"]: v.phase(r) for r in v.rows}
R = {r["company_key"]: r for r in v.rows}
ok("non-referral day 13 = new", ph["n13"] == "alive_new", ph["n13"])
ok("non-referral day 14 = going cold", ph["n14"] == "alive_cooling", ph["n14"])
ok("non-referral day 44 = going cold", ph["n44"] == "alive_cooling", ph["n44"])
ok("non-referral day 45 = unlikely", ph["n45"] == "unlikely", ph["n45"])
ok("referral day 13 = new (fresh_days applies to referrals too)", ph["r13"] == "alive_new", ph["r13"])
ok("referral day 14 = going cold", ph["r14"] == "alive_cooling", ph["r14"])
ok("referral day 29 = going cold", ph["r29"] == "alive_cooling", ph["r29"])
ok("referral day 30 = unlikely", ph["r30"] == "unlikely", ph["r30"])
ok("referral day 44 = unlikely (not on the 45-day clock)", ph["r44"] == "unlikely", ph["r44"])
ok(
    "referral + posting_closed on day 5 = unlikely at once",
    ph["rpc"] == "unlikely" and not v.replied(R["rpc"]),
    ph["rpc"],
)
ok("referral role in active stage (applied 100d ago, step 10d ago) stays active", ph["ract"] == "active", ph["ract"])
ok("referral active: conv rule unchanged, 29 days quiet = active", ph["rq29"] == "active", ph["rq29"])
ok("referral active: conv rule unchanged, 30 days quiet = unlikely", ph["rq30"] == "unlikely", ph["rq30"])
ok("ghost(): 45 non-referral, 30 referral", v.ghost(R["n13"]) == 45 and v.ghost(R["r13"]) == 30)
ok(
    "cold(): applied + 45 for non-referral",
    v.cold(R["n14"]) == dt.date.fromisoformat(D(14)) + dt.timedelta(days=45),
    v.cold(R["n14"]),
)
ok(
    "cold(): applied + 30 for referral",
    v.cold(R["r14"]) == dt.date.fromisoformat(D(14)) + dt.timedelta(days=30),
    v.cold(R["r14"]),
)
ok("cold(): undated role -> None", v.cold(dict(R["n14"], applied=None)) is None)
ok(
    "cold() day = first unlikely day (non-referral): phase on cold date is unlikely, day before is cooling",
    T.View(copy.deepcopy(W), MW, v.cold(R["n14"]).isoformat()).phase(R["n14"]) == "unlikely"
    and T.View(copy.deepcopy(W), MW, (v.cold(R["n14"]) - dt.timedelta(days=1)).isoformat()).phase(R["n14"])
    == "alive_cooling",
)
ok(
    "cold() day = first unlikely day (referral)",
    T.View(copy.deepcopy(W), MW, v.cold(R["r14"]).isoformat()).phase(R["r14"]) == "unlikely"
    and T.View(copy.deepcopy(W), MW, (v.cold(R["r14"]) - dt.timedelta(days=1)).isoformat()).phase(R["r14"])
    == "alive_cooling",
)

# CSV status_asof uses the same rule
rd = {x["company_key"]: x for x in csv.DictReader(io.StringIO(T.to_csv(v)))}
ok(
    "CSV status_asof: referral day 30 unlikely, non-referral day 44 going cold",
    rd["r30"]["status_asof"] == "unlikely" and rd["n44"]["status_asof"] == "alive_cooling",
    (rd["r30"]["status_asof"], rd["n44"]["status_asof"]),
)

# ---------------------------------------------------------------- ordering: a referral applied later can turn Unlikely earlier
O = [
    role("plain", "Plain", "Ops Analyst", D(40)),  # cold in 5 days
    role("refd", "Refd", "Ops Analyst", D(28), ref=True),  # applied 12 days later, cold in 2 days
    role("mid", "Mid", "Ops Analyst", D(20)),
]  # cold in 25 days
MO = meta_for(O)
vo = T.View(copy.deepcopy(O), MO, TODAY)
prog = T.g_progress(vo)
cold_lines = [l for l in prog.split("\n**New**")[0].splitlines() if l.startswith("- ")]
order = [l.split(" — ")[0][2:] for l in cold_lines]
ok("full doc Going cold list ordered by per-role cold date (referral first)", order == ["Refd", "Plain", "Mid"], order)
ok(
    "full doc Going cold: referral line shows its own Unlikely date and days left",
    any(
        l.startswith("- Refd")
        and f"Unlikely from {T.fmt(dt.date.fromisoformat(D(28)) + dt.timedelta(days=30))} (2 days left)" in l
        for l in cold_lines
    ),
    cold_lines,
)
ok(
    "full doc Going cold heading names both windows",
    "counting down to day 45, or day 30 for referrals" in prog,
    prog[:300],
)
act = T.g_active(vo)
ok(
    "brief 'Next to turn Unlikely' is the referral role on its own cold date",
    f"Next to turn Unlikely: Refd — Ops Analyst on {T.fmt(dt.date.fromisoformat(D(28)) + dt.timedelta(days=30))}"
    in act,
    act,
)
newl = [
    l
    for l in T.g_progress(
        T.View(copy.deepcopy([role("nr", "NR", "Ops Analyst", D(3), ref=True)]), MO, TODAY)
    ).splitlines()
    if l.startswith("- NR")
]
ok(
    "New list: referral role shows Unlikely from applied + 30",
    newl and f"Unlikely from {T.fmt(dt.date.fromisoformat(D(3)) + dt.timedelta(days=30))}" in newl[0],
    newl,
)
tab = T.g_table(vo)
ok(
    "full table: referral row says cold <applied+30>",
    f"cold {T.fmt(dt.date.fromisoformat(D(28)) + dt.timedelta(days=30))}" in tab,
    tab,
)

# ---------------------------------------------------------------- fallback: no ghost_days_referral in meta
MF = meta_for(W, ghost_days_referral=...)
ok("meta without ghost_days_referral validates", errs(W, MF) == [], errs(W, MF))
vf = T.View(copy.deepcopy(W), MF, TODAY)
phf = {r["company_key"]: vf.phase(r) for r in vf.rows}
ok("fallback: GHOST_REF == GHOST", vf.GHOST_REF == vf.GHOST == 45, (vf.GHOST_REF, vf.GHOST))
ok(
    "fallback: referral day 30 and 44 = going cold, cold() = applied + 45",
    phf["r30"] == "alive_cooling"
    and phf["r44"] == "alive_cooling"
    and vf.cold(vf.rows[4]) == dt.date.fromisoformat(D(13)) + dt.timedelta(days=45),
    phf,
)
MF2 = meta_for(W, ghost_days=60, ghost_days_referral=...)
ok("fallback follows a custom ghost_days (60)", T.View(copy.deepcopy(W), MF2, TODAY).GHOST_REF == 60)

# ---------------------------------------------------------------- check(): window validation
cases = [
    ("ghost_days_referral 0", dict(ghost_days_referral=0)),
    ("ghost_days_referral '30' (string)", dict(ghost_days_referral="30")),
    ("ghost_days_referral True (bool)", dict(ghost_days_referral=True)),
    ("ghost_days_referral 50 > ghost_days 45", dict(ghost_days_referral=50)),
    ("ghost_days_referral 14 == fresh_days", dict(ghost_days_referral=14)),
    ("ghost_days_referral 10 < fresh_days", dict(ghost_days_referral=10)),
    ("ghost_days_referral -5", dict(ghost_days_referral=-5)),
    ("ghost_days_referral 30.5 (float)", dict(ghost_days_referral=30.5)),
    ("ghost_days 0", dict(ghost_days=0)),
    ("ghost_days '45'", dict(ghost_days="45")),
    ("ghost_days True", dict(ghost_days=True)),
    ("fresh_days 0", dict(fresh_days=0)),
    ("fresh_days False", dict(fresh_days=False)),
    ("fresh_days 45 == ghost_days", dict(fresh_days=45)),
    ("fresh_days 30 == ghost_days_referral", dict(fresh_days=30)),
    ("conv_days 0", dict(conv_days=0)),
    ("ghost_days 25 below ghost_days_referral 30", dict(ghost_days=25)),
]
for lbl, over in cases:
    e = errs(W, meta_for(W, **over))
    ok(f"check error: {lbl}", any(k in m for m in e for k in ("ghost_days", "fresh_days", "conv_days")), e)
ok("check accepts ghost_days_referral == ghost_days (45/45)", errs(W, meta_for(W, ghost_days_referral=45)) == [])
ok("check accepts 15/30/45", errs(W, meta_for(W, fresh_days=15)) == [])
for lbl, over in [
    ("fresh_days 'x' (non-numeric string)", dict(fresh_days="x")),
    ("fresh_days None", dict(fresh_days=None)),
    ("ghost_days None", dict(ghost_days=None)),
]:
    try:
        e = errs(W, meta_for(W, **over))
        crashed = None
    except Exception as ex:
        e, crashed = [], ex
    ok(f"check does not crash and reports an error: {lbl}", crashed is None and e != [], crashed or e)
# a meta that passes check must not crash the View (build runs View only after check passes)
for lbl, over in [("ghost_days None", dict(ghost_days=None)), ("fresh_days None", dict(fresh_days=None))]:
    m = meta_for(W, **over)
    try:
        passed = errs(W, m) == []
    except Exception:
        passed = False
    if passed:
        try:
            T.View(copy.deepcopy(W), m, TODAY)
            crashed = None
        except Exception as ex:
            crashed = ex
        ok(f"meta that passes check builds a View: {lbl}", crashed is None, repr(crashed))
    else:
        ok(f"meta that passes check builds a View: {lbl} (check rejects it)", True)

# ---------------------------------------------------------------- precision 'estimated'
E_ROWS = [
    # real rejection: applied 1 Sep, rejected 3 Sep (2 days), Sep cohort
    role(
        "real",
        "Real",
        "Ops Analyst",
        "2026-09-01",
        stage="rejected",
        first_reply="2026-09-03",
        outcome_date="2026-09-03",
        steps=[{"d": "2026-09-03", "t": "rejected", "note": "x"}],
    ),
    # estimated rejection: applied 3 Aug, outcome 12 Oct estimated (70 days), Aug cohort, week of 12 Oct
    role(
        "est",
        "Est",
        "Ops Analyst",
        "2026-08-03",
        stage="rejected",
        first_reply="2026-10-12",
        outcome_date="2026-10-12",
        ref=True,
        precision={"first_reply": "estimated", "outcome_date": "estimated"},
        note="portal Ended; date estimated",
    ),
    # estimated outcome only (no first_reply), closed
    role(
        "estc",
        "EstC",
        "Ops Analyst",
        "2026-08-04",
        stage="closed",
        outcome_date="2026-10-13",
        precision={"outcome_date": "estimated"},
        note="closed; date estimated",
    ),
    # active with estimated first_reply
    role(
        "esta",
        "EstA",
        "Ops Analyst",
        "2026-08-05",
        stage="active",
        first_reply="2026-10-14",
        precision={"first_reply": "estimated"},
    ),
    role("wait", "Wait", "Ops Analyst", "2026-08-06"),
]
ME = meta_for(E_ROWS)
ok(
    "check accepts precision 'estimated' on first_reply/outcome_date/applied",
    errs(E_ROWS, ME) == [] and errs([dict(E_ROWS[4], precision={"applied": "estimated"})], meta_for([E_ROWS[4]])) == [],
    errs(E_ROWS, ME),
)
ok(
    "check still rejects an unknown precision value",
    any("precision" in m for m in errs([dict(E_ROWS[0], precision={"outcome_date": "guess"})], meta_for(E_ROWS[:1]))),
)
ve = T.View(copy.deepcopy(E_ROWS), ME, TODAY)
RE = {r["company_key"]: r for r in ve.rows}
ok(
    "timed(): False for estimated rows, True for real",
    ve.timed(RE["real"]) and not ve.timed(RE["est"]) and not ve.timed(RE["estc"]) and not ve.timed(RE["esta"]),
)
snap = T.g_snapshot(ve)
ok(
    "Snapshot median rejection/closure uses only the real row (2 days, 1 dated)",
    "Median 2 days from applying to rejection/closure (1 dated)" in snap,
    snap,
)
ok(
    "Snapshot: estimated rows still count as replies (4 of 5 matured replied)",
    "Of 5 applications at least 14 days old, **4 got any reply**" in snap,
    snap,
)
ok("Snapshot: estimated rejection counted in Rejected total", "Rejected **2**" in snap, snap)
coh = T.g_cohort(ve)
crow = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[1:-1]] for l in coh.splitlines()[2:]}
ok(
    "cohort Aug: days to first reply blank (all replies estimated), replies still counted",
    crow["Aug"][4] == "—" and crow["Aug"][2].startswith("3"),
    crow.get("Aug"),
)
ok("cohort Sep: days to first reply = 2 from the real row", crow["Sep"][4] == "2", crow.get("Sep"))
ok("cohort All: days to first reply = 2 (estimated rows left out)", crow["**All**"][4] == "2", crow.get("**All**"))
pat = T.g_patterns(ve)
ok(
    "Patterns First-reply timing counts 1 dated first reply",
    "First-reply timing (1 dated first replies): 1 within 3d" in pat,
    pat[-300:],
)
ok("Patterns: estimated rows still in Any reply", "all 5 · 4 (80%)" in pat, pat)
rde = {x["company_key"]: x for x in csv.DictReader(io.StringIO(T.to_csv(ve)))}
ok(
    "CSV days_to_first_reply / days_to_outcome blank for estimated rows",
    all(rde[k]["days_to_first_reply"] == "" and rde[k]["days_to_outcome"] == "" for k in ("est", "estc", "esta")),
    {k: (rde[k]["days_to_first_reply"], rde[k]["days_to_outcome"]) for k in rde},
)
ok(
    "CSV keeps the real row timing (2 / 2)",
    rde["real"]["days_to_first_reply"] == "2" and rde["real"]["days_to_outcome"] == "2",
)
ok(
    "CSV keeps the estimated dates themselves and marks precision",
    rde["est"]["outcome_date"] == "2026-10-12" and "outcome_date=estimated" in rde["est"]["precision"],
)
ok("CSV any_reply True for estimated rows", all(rde[k]["any_reply"] == "True" for k in ("est", "estc", "esta")))
wk = T.g_weeks(ve)
wrow = {l.split("|")[2].strip(): [c.strip() for c in l.split("|")[1:-1]] for l in wk.splitlines()[2:]}
ok(
    "By week: no row for the weeks of 12 Oct (only estimated events there)",
    not any(k.startswith("12 Oct") for k in wrow),
    list(wrow),
)
ok(
    "By week: week of 1 Sep counts the real rejection, sent still counts estimated rows in their applied week",
    wrow.get("31 Aug – 6 Sep", [""] * 6)[4] == "1" and wrow.get("3 Aug – 9 Aug", [""] * 6)[2] == "4",
    wrow,
)
ok(
    "summary line: estimated rows counted in reply totals",
    "of 5 matured, 4 got any reply" in T.summary_line(ve),
    T.summary_line(ve),
)
# full table (not listed in rule 4): how an estimated row is shown
trow = [l for l in T.g_table(ve).splitlines() if l.startswith("| Est |")][0]
print("INFO full-table row for an estimated rejection: " + trow)

# estimated on a no_reply row
nr = role("nre", "NRE", "Ops Analyst", D(20), outcome_date=D(5), precision={"outcome_date": "estimated"})
ok(
    "no_reply with an estimated outcome_date is still an error (no_reply cannot have outcome_date)",
    any("no_reply cannot" in m for m in errs([nr], meta_for([nr]))),
    errs([nr], meta_for([nr])),
)
nr2 = role("nre", "NRE", "Ops Analyst", D(20), precision={"outcome_date": "estimated"})
e2 = errs([nr2], meta_for([nr2]))
w2 = [m for s, i, m in T.validate([nr2], meta_for([nr2]), TODAY) if s == "WARN"]
ok(
    "no_reply with precision outcome_date 'estimated' but no date is flagged (error or warning)",
    bool(e2 or w2),
    (e2, w2),
)

# ---------------------------------------------------------------- generated text: no hard-coded 60
doc = T.render(T.TEMPLATE, T.View(copy.deepcopy(W), MW, TODAY))
hits = [l for l in doc.splitlines() if re.search(r"(?<![\d.])60\s*d|60\+|\b60 days", l)]
ok("full doc has no hard-coded 60-day text", not hits, hits[:3])
hdr = T.g_header(T.View(copy.deepcopy(W), MW, TODAY))
ok(
    "header describes both windows",
    "**Going cold** day 14–45, **Unlikely** from day 45" in hdr
    and "referral applications: Going cold day 14–30, Unlikely from day 30" in hdr,
    hdr,
)
ok(
    "full-table status label for an age-unlikely role matches the window (not 'Unlikely (60d+ silent)')",
    "Unlikely (60d+ silent)" not in T.g_table(T.View(copy.deepcopy(W), MW, TODAY)),
)

# ---------------------------------------------------------------- build end to end on a folder
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "roles-2026"))
    os.makedirs(os.path.join(d, "meta"))
    rows = W + E_ROWS
    for r in rows:
        json.dump(
            {k: y for k, y in r.items() if k != "id"}, open(os.path.join(d, "roles-2026", r["id"] + ".json"), "w")
        )
    json.dump(meta_for(rows), open(os.path.join(d, "meta", "sync.json"), "w"))
    import contextlib

    with contextlib.redirect_stdout(io.StringIO()):
        rc = T.main(
            [
                "build",
                d,
                "--doc",
                os.path.join(d, "x.md"),
                "--brief",
                os.path.join(d, "b.md"),
                "--csv",
                os.path.join(d, "c.csv"),
                "--today",
                TODAY,
            ]
        )
    ok("build exits 0 with both windows and estimated rows", rc == 0)
    json.dump(meta_for(rows, ghost_days_referral=50), open(os.path.join(d, "meta", "sync.json"), "w"))
    with contextlib.redirect_stdout(io.StringIO()):
        rc = T.main(["check", d, "--today", TODAY])
    ok("check exits 1 when ghost_days_referral > ghost_days", rc == 1)

print("ALL PASS" if not fails else f"{fails} FAILED")
sys.exit(1 if fails else 0)
