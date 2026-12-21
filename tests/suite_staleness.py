"""The outdated-posting check (tracker.staleness) and its CLI wiring. Self-contained: no data needed."""

import sys, os, io, csv

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tracker as T
from tracker import staleness as S

# Most checks below use Singapore boards, so they run under the Singapore region preset; the neutral base is checked
# on its own further down.
T.config.activate({"region": "sg"})

F = []


def ok(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {info}"))
    F.append(cond)


def P(**k):
    base = {
        "id": "acme-20261101-1",
        "company": "Acme",
        "company_key": "acme",
        "company_type": "tech_mnc",
        "role": "Analyst",
        "link": "https://www.linkedin.com/jobs/view/1/",
        "posted": "2026-11-01",
        "posted_basis": "stated",
        "repost": "unknown",
        "seen_date": "2026-11-06",
        "source_type": "aggregator",
    }
    base.update(k)
    return base


T0 = "2026-11-15"
# An employer the owner has seen keep listings up (set per owner in meta/sync.staleness_rules).
RS = {"persistent_employers": {"quickbite": "its careers site keeps jobs marked New indefinitely (owner observation)"}}
lv = lambda p, ev=(), app=None, co=None, t=T0: S.assess(p, t, ev, app, co, RS)[0]
# hard evidence
for k in ("closed", "expired", "closing_passed", "removed"):
    ok(f'hard evidence "{k}" gives Likely', lv(P(), [{"kind": k, "d": T0, "src": "Careers@Gov"}]) == "likely")
ok("an application marked posting closed makes its posting Likely", lv(P(), app={"posting_closed": True}) == "likely")
# platform clocks (SEEK/Jobstreet and MyCareersFuture 30 days; LinkedIn 180)
ok(
    "Jobstreet ad older than 30 days is Likely (platform clock)",
    lv(P(link="https://sg.jobstreet.com/job/1", posted="2026-10-10")) == "likely",
)
ok(
    "MyCareersFuture ad at 30 days exactly is not past its clock",
    lv(P(link="https://www.mycareersfuture.gov.sg/job/x", posted="2026-10-16")) != "likely",
)
ok(
    "LinkedIn post at 40 days is not past its 180-day clock",
    "platform_clock" not in S.assess(P(posted="2026-10-06"), T0)[3],
)
ok("LinkedIn post past 180 days is Likely", lv(P(posted="2026-05-01")) == "likely")
# without a region, a Singapore board has no known ad lifetime: age alone never makes it Likely
T.config.activate()
ok(
    "no region: a Jobstreet ad past 30 days is not Likely on its age (no clock for an unknown board)",
    lv(P(link="https://sg.jobstreet.com/job/1", posted="2026-10-10")) != "likely",
)
ok("no region: LinkedIn keeps its 180-day clock", lv(P(posted="2026-05-01")) == "likely")
ok("no region: the board is shown by its host name", S._site("sg.jobstreet.com") == "sg.jobstreet.com")
T.config.activate({"region": "sg"})
ok("sg region: the board is shown by name", S._site("sg.jobstreet.com") == "Jobstreet")
ok(
    "a live check overrides the platform clock (reposted under the same id)",
    lv(P(link="https://sg.jobstreet.com/job/1", posted="2026-10-01"), [{"kind": "live_confirmed", "d": T0, "src": "x"}])
    != "likely",
)
# soft scoring
ok(
    "30-60 days old and reposted is untagged: age under 60 days is not a signal (69% of genuine postings are 30+ days old)",
    lv(P(posted="2026-10-10", repost="yes")) is None,
)
ok("60+ days old and reposted is Potentially (1+2)", lv(P(posted="2026-09-10", repost="yes")) == "potential")
ok(
    "heuristics alone never reach Likely (age 180+, reposted, persistent employer, silent)",
    lv(
        P(link="https://ledgerly.example/jobs/x", posted="2026-04-01", repost="yes", company_key="quickbite"),
        co={"silent": True},
    )
    == "potential",
)
ok(
    "employer-site ad 180+ days old is Potentially on age alone",
    lv(P(link="https://ledgerly.example/jobs/x", posted="2026-05-01")) == "potential",
)
ok(
    "employer-site ad 86 days old with no other sign is untagged",
    lv(P(link="https://ledgerly.example/jobs/x", posted="2026-08-21")) is None,
)
ok(
    "persistent employer plus silence is Potentially",
    lv(P(company_key="quickbite", posted=None, posted_basis="unknown"), co={"silent": True}) == "potential",
)
ok(
    "persistent employer reason quotes the owner observation",
    "owner observation" in " ".join(S.assess(P(company_key="quickbite"), T0, rules=RS)[2]),
)
ok(
    "not on the employer site after one check is Potentially (+3)",
    lv(P(posted=None, posted_basis="unknown"), [{"kind": "not_on_employer_site", "d": T0, "src": "Greenhouse board"}])
    == "potential",
)
ok(
    "gone from the employer site on two checks is Likely",
    lv(P(), [{"kind": "not_on_employer_site", "d": T0, "src": "Greenhouse board", "checks": 2}]) == "likely",
)
ok(
    "a recent reply from the employer pulls a borderline case below the line",
    lv(P(posted="2026-09-10", repost="yes"), co={"last_reply": "2026-11-10"}) is None
    and lv(P(posted="2026-09-10", repost="yes")) == "potential",
)
ok(
    "seen within 14 days of posting counts against staleness",
    "fresh" in S.assess(P(posted="2026-11-01", seen_date="2026-11-06"), T0)[3],
)
ok(
    "a seen date before the posted date (board re-dated it) is not counted as fresh",
    "fresh" not in S.assess(P(posted="2026-11-10", seen_date="2026-11-06"), T0)[3],
)
ok("a fresh posting with no signals has no tag", lv(P(posted="2026-11-12")) is None)
ok(
    "unknown posting date gives no age signal",
    not any(c in ("age1", "age2", "platform_clock") for c in S.assess(P(posted=None, posted_basis="unknown"), T0)[3]),
)
# closing dates roll forward in a light run
live = {"kind": "live_confirmed", "d": "2026-11-15", "src": "Careers@Gov", "closes": "2026-11-17"}
ok("open with a future closing date: no tag on 15 Nov", lv(P(link="https://jobs.careers.gov.sg/x"), [live]) is None)
ok(
    "same evidence, light run on 18 Nov: closing date passed -> Likely",
    lv(P(link="https://jobs.careers.gov.sg/x"), [live], t="2026-11-18") == "likely",
)
# run(): evidence kept, newest check wins, deterministic
rows = [{"id": "acme-20261101-1r", "company_key": "acme", "first_reply": None}]
p1 = P()
r1 = S.run([p1], rows, T0, [{"posting_id": p1["id"], "kind": "closed", "d": "2026-11-14", "src": "MyCareersFuture"}])
ok(
    "run stores evidence with the tag",
    r1[p1["id"]]["level"] == "likely" and r1[p1["id"]]["evidence"][0]["kind"] == "closed",
)
p2 = dict(p1, staleness=r1[p1["id"]])
r2 = S.run([p2], rows, T0, [])
ok("a light rerun keeps the stored evidence and gives the same result", r2[p1["id"]] == r1[p1["id"]])
r3 = S.run(
    [p2],
    rows,
    "2026-11-20",
    [{"posting_id": p1["id"], "kind": "live_confirmed", "d": "2026-11-20", "src": "MyCareersFuture"}],
)
ok(
    "a newer live check from the same source replaces an older closed one",
    r3[p1["id"]]["level"] != "likely",
    r3[p1["id"]],
)
r4 = S.run(
    [p2],
    rows,
    "2026-11-20",
    [{"posting_id": p1["id"], "kind": "live_confirmed", "d": "2026-11-20", "src": "Greenhouse board"}],
)
ok("a live check from another source does not erase a closure", r4[p1["id"]]["level"] == "likely")
ok(
    "the same evidence added twice is stored once",
    len(
        S.run(
            [p2], rows, T0, [{"posting_id": p1["id"], "kind": "closed", "d": "2026-11-14", "src": "MyCareersFuture"}]
        )[p1["id"]]["evidence"]
    )
    == 1,
)
ok(
    "reasons are capped at 3 for the dashboard line",
    all(
        len((v or {}).get("reasons", [])) <= 3
        for v in S.run(
            [P(posted="2026-08-01", repost="yes", company_key="quickbite", link="https://sg.jobstreet.com/job/1")],
            rows,
            T0,
        ).values()
    ),
)
# evaluation: labels only from later events
log = [{"d": "2026-11-15", "tags": {"a": "likely", "b": "likely", "c": "potential", "d": None}}]
ps = [
    dict(P(id="a"), staleness={"evidence": [{"kind": "expired", "d": "2026-11-20"}]}),
    dict(
        P(id="b"), staleness={"evidence": [{"kind": "closed", "d": "2026-11-15"}]}
    ),  # same day as the tag: not a later outcome
    dict(P(id="c"), staleness={"evidence": [{"kind": "live_confirmed", "d": "2026-11-22"}]}),
    dict(P(id="d", tracker_id="r1")),
]
ev = S.evaluate(log, ps, [{"id": "r1", "first_reply": "2026-11-18"}], "2026-11-30")
ok(
    "evaluation: later expiry counts stale, same-day evidence does not (no circular labels)",
    ev["likely"]["stale"] == 1 and ev["likely"]["unresolved"] == 1,
    ev,
)
ok(
    "evaluation: a later live check counts live; a later reply counts live for an untagged posting",
    ev["potential"]["live"] == 1 and ev["none"]["live"] == 1,
    ev,
)
ok(
    "evaluation: precision with a Wilson interval",
    ev["likely"]["precision"] == 1.0 and ev["likely"]["ci"][0] is not None and ev["likely"]["ci"][1] == 1.0,
    ev,
)
ok("Wilson interval for 8/10 is about 0.49-0.94", S.wilson(8, 10) == (0.49, 0.94), S.wilson(8, 10))
ok("ordering check: Likely >= Potentially >= none", ev["_ordering_ok"] is True, ev)
# tracker wiring
iss = T.validate_staleness(
    [
        {"id": "x", "staleness": {"level": "maybe", "checked": "2026-11-15"}},
        {"id": "y", "staleness": {"level": "likely", "checked": "2099-01-01", "reasons": ["r"]}},
    ],
    "2026-11-15",
)
ok(
    "validation rejects an unknown level and a future check date",
    [m for s_, i, m in iss if s_ == "ERROR"] and len([1 for s_, i, m in iss if s_ == "ERROR"]) == 2,
    iss,
)

# board observations (browser checks of LinkedIn / Jobstreet pages)
bo = [{"kind": "board_open", "d": T0, "src": "Jobstreet"}]
ok(
    "a board showing the ad open switches off the platform clock",
    lv(P(link="https://sg.jobstreet.com/job/1", posted="2026-10-10"), bo) != "likely",
)
ok(
    "a board showing the ad open adds no counter-weight (boards leave ads up)",
    S.assess(P(posted="2026-09-10", repost="yes"), T0, bo)[0] == "potential",
)
rp = [{"kind": "reposted", "d": T0, "src": "LinkedIn"}]
ok(
    "a repost seen on the board counts once, not twice",
    S.assess(P(repost="yes", posted=None, posted_basis="unknown"), T0, rp)[1]
    == S.assess(P(repost="yes", posted=None, posted_basis="unknown"), T0)[1]
    == 2,
)
ok(
    "a repost seen on the board adds the repost weight when the log did not say so",
    S.assess(P(repost="unknown", posted=None, posted_basis="unknown"), T0, rp)[1] == 2,
)
r5 = S.run(
    [dict(P(id="q"), staleness={"evidence": [{"kind": "board_open", "d": "2026-11-15", "src": "LinkedIn"}]})],
    [],
    "2026-11-20",
    [{"posting_id": "q", "kind": "closed", "d": "2026-11-20", "src": "LinkedIn"}],
)
ok("a later closed reading from the same board beats an earlier open one", r5["q"]["level"] == "likely")
r6 = S.run(
    [dict(P(id="q"), staleness={"evidence": [{"kind": "closed", "d": "2026-11-15", "src": "LinkedIn"}]})],
    [],
    "2026-11-20",
    [{"posting_id": "q", "kind": "board_open", "d": "2026-11-20", "src": "LinkedIn"}],
)
ok("a later open reading from the same board clears an earlier closed one (reopened)", r6["q"]["level"] is None)
ok(
    "sanity bound warns when over half the log is tagged",
    S.sanity({"a": {"level": "likely"}, "b": {"level": "potential"}, "c": None})
    and S.sanity({"a": {"level": "likely"}, "b": None, "c": None}) is None,
)
ok(
    "fresh applications do not make an employer silent (3 sent 2 days ago)",
    not S.company_info([{"company_key": "av", "applied": "2026-11-13"}] * 3, T0).get("av", {}).get("silent"),
)
ok(
    "3 applications 21+ days old with no reply make an employer silent",
    S.company_info([{"company_key": "av", "applied": "2026-10-13"}] * 3, T0)["av"]["silent"] is True,
)
# boundaries (added after a mutation check)
ok(
    "seen 13 days after posting counts as fresh, 14 days does not",
    "fresh" in S.assess(P(posted="2026-11-01", seen_date="2026-11-14"), T0)[3]
    and "fresh" not in S.assess(P(posted="2026-11-01", seen_date="2026-11-15"), T0)[3],
)
ok(
    "a live check with a future closing date pulls a Potentially case back below the line",
    lv(P(posted="2026-09-10", repost="yes"), [{"kind": "live_confirmed", "d": T0, "src": "x", "closes": "2026-11-30"}])
    is None,
)
ok(
    "two old unanswered applications are not yet silent",
    not S.company_info([{"company_key": "av", "applied": "2026-10-01"}] * 2, T0)["av"]["silent"],
)
ok(
    "closing date today has not passed yet",
    lv(P(), [{"kind": "live_confirmed", "d": T0, "src": "x", "closes": T0}]) is None,
)
ok(
    "reasons show up to three, not fewer",
    len(
        S.run(
            [P(posted="2026-08-01", repost="yes", company_key="quickbite", link="https://sg.jobstreet.com/job/1")],
            [{"id": "z", "company_key": "quickbite", "applied": "2026-09-01"}] * 3,
            T0,
        )["acme-20261101-1"]["reasons"]
    )
    == 3,
)
ok("exactly half tagged is not over-firing", S.sanity({"a": {"level": "likely"}, "b": None}) is None)
ok(
    "the platform-clock reason is dropped when a direct closure already explains the tag",
    S.assess(
        P(link="https://sg.jobstreet.com/job/1", posted="2026-10-01"),
        T0,
        [{"kind": "expired", "d": T0, "src": "Jobstreet"}],
    )[2]
    == ["ad expired (Jobstreet, 15 Nov)"],
)
x = csv.DictReader(
    io.StringIO(
        T.postings_csv(
            [
                dict(
                    P(),
                    round="2026-11-06-1",
                    staleness={"level": "potential", "reasons": ["reposted", "posted 36 days ago"], "checked": T0},
                )
            ]
        )
    )
)
row = next(x)
ok(
    "postings CSV carries the tag, its reasons and the check date",
    row["outdated"] == "Potentially outdated"
    and "reposted" in row["outdated_reasons"]
    and row["outdated_checked"] == T0,
    row,
)
print("ALL PASS" if all(F) else f"{F.count(False)} FAILED")
sys.exit(0 if all(F) else 1)
