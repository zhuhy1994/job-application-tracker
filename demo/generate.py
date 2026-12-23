"""Build the fictional demo data set and its reports.

Every company, person and role here is invented. The data exercises each part of the tracker: fresh, cooling and
unlikely applications, a referral, a closed posting, interviews, rejections, research leads (one already applied)
and a round of assessed postings. It is generated through the same commands a real run uses (``plan``,
``postings-import``, ``staleness``, ``build``), so the demo also serves as an end-to-end smoke test.

usage: python demo/generate.py [OUT_DIR] [--shift-to YYYY-MM-DD]
       (default: demo/data, reports in demo/data/reports)

``--shift-to`` moves every date in the data set forward (or back) by the same number of days, so the demo reads as
if it were synced on that day. The live demo page is rebuilt this way each day: the dashboard works out statuses
from today's date, and data frozen on 1 Dec would otherwise read as one long silence. Gaps between dates are kept,
so every status, wait and interview reads exactly as it does on the committed data. The committed demo/data and the
screenshots keep the original 1 Dec 2026.
"""

import csv
import datetime as dt
import json
import re
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = "2026-12-01"
PULLED_AT = "2026-11-30T10:00:00Z"  # when the demo's research conversation was read into leads

PROFILE = {
    "owner": "Alex Demo",
    "utc_offset_hours": 0,
    "window_start": "2026-06-01",
    "gmail_label": "Job applications",
    "data_repo": "example/job-data",
    "aliases": {"brightlane-labs": "brightlane"},
    "related": {"brightlane": ["northwind-pay"]},
    "assistant": "AI assistant",
    "tracks": {
        "sales": {"label": "Sales", "description": "Account, partnerships and customer success roles"},
        "operations": {"label": "Operations", "description": "Operations and strategy roles"},
        "development": "Development",
        "traineeship": "Traineeship",
        "project_product": {"label": "Project / Product", "description": "Project, product and analyst roles"},
        "mixed": "Mixed",
    },
    "title_flags": [{"label": "Data in the title", "pattern": "\\bdata\\b|analyt"}],
    "priority_groups": [
        {"group": "1", "tracks": ["sales", "project_product"]},
        {"group": "2", "title": "analyst|operations|ops"},
    ],
    "target_groups": ["1", "2"],
    "focus_company": {"key": "brightlane", "label": "Brightlane"},
    "caveats": ["All data in this folder is fictional and exists to demonstrate the tracker."],
}

# (company, key, title, applied, track, channel, company_type, stage, extra)
ROLES = [
    (
        "Brightlane",
        "brightlane",
        "Partnerships Manager",
        "2026-06-08",
        "sales",
        "company_site",
        "big_tech",
        "rejected",
        dict(
            first_reply="2026-06-30",
            outcome_date="2026-06-30",
            steps=[("2026-06-30", "rejected", "Not moving forward")],
        ),
    ),
    (
        "Brightlane",
        "brightlane",
        "Merchant Operations Analyst",
        "2026-06-08",
        "operations",
        "company_site",
        "big_tech",
        "no_reply",
        {},
    ),
    (
        "Brightlane",
        "brightlane",
        "Account Manager, SMB",
        "2026-07-14",
        "sales",
        "linkedin",
        "big_tech",
        "active",
        dict(
            first_reply="2026-07-28",
            steps=[
                ("2026-07-28", "reply", "Recruiter screen booked"),
                ("2026-08-05", "interview", "Hiring manager interview"),
            ],
        ),
    ),
    (
        "Brightlane",
        "brightlane",
        "Program Manager",
        "2026-11-20",
        "project_product",
        "company_site",
        "big_tech",
        "no_reply",
        {},
    ),
    (
        "Orchard Analytics",
        "orchard-analytics",
        "Customer Success Manager",
        "2026-06-15",
        "sales",
        "linkedin",
        "startup_scaleup",
        "no_reply",
        {},
    ),
    (
        "Kitewell",
        "kitewell",
        "Business Operations Associate",
        "2026-06-22",
        "operations",
        "linkedin",
        "local_company",
        "rejected",
        dict(
            first_reply="2026-07-10", outcome_date="2026-07-10", steps=[("2026-07-10", "rejected", "Position filled")]
        ),
    ),
    (
        "Harbourline Logistics",
        "harbourline-logistics",
        "Operations Executive",
        "2026-07-02",
        "operations",
        "company_site",
        "local_company",
        "no_reply",
        {},
    ),
    (
        "Tessera Cloud",
        "tessera-cloud",
        "Sales Development Representative",
        "2026-07-09",
        "sales",
        "company_site",
        "tech_mnc",
        "active",
        dict(
            referral=True,
            referral_kind="employee",
            first_reply="2026-07-15",
            steps=[
                ("2026-07-15", "reply", "Recruiter call"),
                ("2026-07-29", "interview", "Panel interview"),
                ("2026-11-24", "followup", "Waiting on final round dates"),
            ],
        ),
    ),
    (
        "Tessera Cloud",
        "tessera-cloud",
        "Solutions Consultant",
        "2026-11-25",
        "sales",
        "company_site",
        "tech_mnc",
        "no_reply",
        {},
    ),
    (
        "Fernway",
        "fernway",
        "Product Operations Specialist",
        "2026-07-20",
        "project_product",
        "company_site",
        "startup_scaleup",
        "closed",
        dict(
            outcome_date="2026-09-01",
            note="Role closed before review",
            steps=[("2026-09-01", "closed", "Requisition cancelled")],
        ),
    ),
    (
        "Civic Digital Office",
        "civic-digital-office",
        "Digital Services Officer",
        "2026-08-03",
        "project_product",
        "company_site",
        "government",
        "active",
        dict(first_reply="2026-10-02", steps=[("2026-10-02", "interview", "First interview")]),
    ),
    (
        "Northwind Pay",
        "northwind-pay",
        "Revenue Operations Analyst",
        "2026-08-10",
        "operations",
        "linkedin",
        "tech_mnc",
        "no_reply",
        {},
    ),
    (
        "Lumen & Co",
        "lumen-co",
        "Client Partner",
        "2026-08-17",
        "sales",
        "recruiter",
        "consulting",
        "rejected",
        dict(
            first_reply="2026-08-25",
            outcome_date="2026-09-12",
            steps=[
                ("2026-08-25", "interview", "Case interview"),
                ("2026-09-12", "rejected", "Rejected after case round"),
            ],
        ),
    ),
    (
        "Pinecrest Retail",
        "pinecrest-retail",
        "E-commerce Executive",
        "2026-08-24",
        "operations",
        "linkedin",
        "local_company",
        "no_reply",
        dict(posting_closed=True, note="Posting closed: listing says no longer accepting applications"),
    ),
    (
        "Quayside Health",
        "quayside-health",
        "Operations Coordinator",
        "2026-09-07",
        "operations",
        "company_site",
        "other_mnc",
        "no_reply",
        {},
    ),
    (
        "Saltmarsh Games",
        "saltmarsh-games",
        "Partnerships Associate",
        "2026-09-14",
        "sales",
        "linkedin",
        "startup_scaleup",
        "no_reply",
        {},
    ),
    (
        "Orbitly",
        "orbitly",
        "Trust and Safety Operations Specialist",
        "2026-09-21",
        "operations",
        "company_site",
        "big_tech",
        "rejected",
        dict(
            first_reply="2026-10-06", outcome_date="2026-10-06", steps=[("2026-10-06", "rejected", "Not shortlisted")]
        ),
    ),
    (
        "Orbitly",
        "orbitly",
        "Account Executive",
        "2026-10-05",
        "sales",
        "company_site",
        "big_tech",
        "no_reply",
        dict(referral=True, referral_kind="link"),
    ),
    (
        "Meridian Bank",
        "meridian-bank",
        "Graduate Associate Programme",
        "2026-10-12",
        "traineeship",
        "company_site",
        "other_mnc",
        "no_reply",
        {},
    ),
    ("Kestrel", "kestrel", "Ads Sales Specialist", "2026-10-19", "sales", "company_site", "big_tech", "no_reply", {}),
    (
        "Wren Systems",
        "wren-systems",
        "Implementation Consultant",
        "2026-10-26",
        "project_product",
        "direct_to_hr",
        "startup_scaleup",
        "active",
        dict(first_reply="2026-11-03", steps=[("2026-11-03", "reply", "Asked for availability")]),
    ),
    (
        "Payvane",
        "payvane",
        "Operations Analyst",
        "2026-11-02",
        "operations",
        "linkedin",
        "tech_mnc",
        "active",
        dict(
            first_reply="2026-11-12",
            steps=[
                ("2026-11-12", "reply", "Asked for a work sample"),
                ("2026-11-19", "interview", "Hiring manager interview"),
            ],
        ),
    ),
    (
        "Harbor Distribution",
        "harbor-distribution",
        "Key Account Executive",
        "2026-11-09",
        "sales",
        "recruiter",
        "local_company",
        "no_reply",
        {},
    ),
    (
        "Rydo",
        "rydo",
        "Strategy and Operations Associate",
        "2026-11-16",
        "operations",
        "company_site",
        "big_tech",
        "active",
        dict(first_reply="2026-11-24", steps=[("2026-11-24", "reply", "Recruiter screen booked")]),
    ),
    (
        "Glasshouse Studio",
        "glasshouse-studio",
        "Project Coordinator",
        "2026-11-23",
        "project_product",
        "email",
        "local_company",
        "no_reply",
        {},
    ),
]


# The hand-written roles above each tell a story (an interview that went quiet, a referral, a closed posting). A real
# search also has volume: weeks of 2 or 3 applications at the start, busy weeks of 8 or 9, a quiet holiday week, and
# most applications never hearing back. FILLER adds that volume, with invented companies and seeded randomness, so the
# demo rebuilds byte for byte. WEEKLY is the total each week should reach (Monday dates), story roles included.
WEEKLY = {
    "2026-06-01": 2, "2026-06-08": 3, "2026-06-15": 4, "2026-06-22": 3, "2026-06-29": 5,
    "2026-07-06": 6, "2026-07-13": 8, "2026-07-20": 6, "2026-07-27": 7,
    "2026-08-03": 9, "2026-08-10": 2, "2026-08-17": 5, "2026-08-24": 7, "2026-08-31": 6,
    "2026-09-07": 8, "2026-09-14": 9, "2026-09-21": 7, "2026-09-28": 4,
    "2026-10-05": 6, "2026-10-12": 8, "2026-10-19": 5, "2026-10-26": 7,
    "2026-11-02": 6, "2026-11-09": 9, "2026-11-16": 7, "2026-11-23": 5, "2026-11-30": 1,
}
FILLER_NAMES = (
    "Alderpoint", "Bramwell", "Cinderhill", "Dovecote", "Eastmere", "Fallowfield", "Greystoke", "Hartwell",
    "Inchbrook", "Juniper Row", "Kingsmead", "Lindqvist", "Marlowe", "Netherby", "Oakhurst", "Pennant",
    "Quarry Lane", "Rosemoor", "Sablewood", "Thornbury", "Underhill", "Vantage Point", "Wexcombe", "Yarrowby",
    "Ashcombe", "Blackthorn", "Copperleaf", "Driftwood", "Elmstead", "Foxglove", "Glenmoor", "Heronsgate",
)
FILLER_KINDS = (
    ("Analytics", "startup_scaleup"), ("Logistics", "local_company"), ("Health", "other_mnc"),
    ("Software", "tech_mnc"), ("Partners", "consulting"), ("Foods", "other_mnc"), ("Digital", "startup_scaleup"),
    ("Retail", "local_company"), ("Payments", "startup_scaleup"), ("Systems", "tech_mnc"),
)
FILLER_TITLES = {
    "sales": ("Account Executive", "Customer Success Manager", "Business Development Executive",
              "Partnerships Executive", "Key Account Manager", "Inside Sales Representative"),
    "operations": ("Operations Analyst", "Business Operations Associate", "Operations Executive",
                   "Strategy and Operations Analyst", "Supply Chain Coordinator", "Customer Operations Specialist",
                   "Revenue Operations Analyst"),
    "project_product": ("Project Coordinator", "Product Operations Specialist", "Business Analyst",
                        "Associate Product Manager", "PMO Analyst", "Implementation Specialist"),
    "traineeship": ("Management Associate Programme", "Graduate Trainee, Commercial"),
}


def filler_roles():
    """Invented applications that bring each week up to WEEKLY, with outcomes spread like a real search: most never
    hear back, about one in five is rejected, a few reach interviews and then a rejection or silence."""
    import random

    rng = random.Random(20261201)
    today = dt.date.fromisoformat(TODAY)
    story = {}
    for r in ROLES:
        d = dt.date.fromisoformat(r[3])
        monday = (d - dt.timedelta(days=d.weekday())).isoformat()
        story[monday] = story.get(monday, 0) + 1
    names = [f"{n} {k}" for n in FILLER_NAMES for k, _ in FILLER_KINDS]
    rng.shuffle(names)
    # A few employers come back again and again, as they do in a real search (one firm with many openings).
    regulars = []
    while len(regulars) < 5:
        n = names.pop()
        if all(n.split()[0] != r.split()[0] for r in regulars):
            regulars.append(n)
    names = [n for n in names if all(n.split()[0] != r.split()[0] for r in regulars)]
    sent = {}  # company -> titles already sent there, so a repeat employer never gets the same title twice
    kind = {f"{n} {k}": t for n in FILLER_NAMES for k, t in FILLER_KINDS}
    tracks = ["sales"] * 7 + ["operations"] * 6 + ["project_product"] * 6 + ["traineeship"]
    channels = ["company_site"] * 9 + ["linkedin"] * 7 + ["email"] * 2 + ["recruiter"]
    out = []
    for monday, target in WEEKLY.items():
        start = dt.date.fromisoformat(monday)
        for _ in range(max(0, target - story.get(monday, 0))):
            applied = start + dt.timedelta(days=rng.choice((0, 0, 1, 1, 2, 2, 3, 3, 4, 5)))
            if applied > today:
                applied = today
            track = rng.choice(tracks)
            title = rng.choice(FILLER_TITLES[track])
            company = rng.choice(regulars) if rng.random() < 0.16 else names.pop()
            if title in sent.get(company, ()):
                company = names.pop()
            sent.setdefault(company, set()).add(title)
            key = company.lower().replace(" ", "-")
            extra = {}
            if rng.random() < 0.08:
                extra.update(referral=True, referral_kind=rng.choice(("employee", "link")))
            roll, stage = rng.random(), "no_reply"
            day = lambda n: (applied + dt.timedelta(days=n)).isoformat()  # noqa: E731
            if roll < 0.19:  # rejected without a conversation
                n = rng.randint(4, 32)
                if applied + dt.timedelta(days=n) <= today:
                    stage = "rejected"
                    extra.update(first_reply=day(n), outcome_date=day(n))
            elif roll < 0.25:  # interviews, then a rejection
                a, b, c = rng.randint(5, 12), rng.randint(14, 21), rng.randint(25, 40)
                if applied + dt.timedelta(days=c) <= today:
                    stage = "rejected"
                    extra.update(first_reply=day(a), outcome_date=day(c), steps=[
                        (day(a), "reply", "Recruiter call"), (day(b), "interview", "First interview"),
                        (day(c), "rejected", "Not moving forward")])
            elif roll < 0.29:  # interviews, then silence (counts as Unlikely after 30 days)
                a, b = rng.randint(5, 12), rng.randint(14, 21)
                if applied + dt.timedelta(days=b + 31) <= today:
                    stage = "active"
                    extra.update(first_reply=day(a), steps=[
                        (day(a), "reply", "Asked for availability"), (day(b), "interview", "First interview")])
            elif roll < 0.31:  # the company cancelled the role
                n = rng.randint(10, 30)
                if applied + dt.timedelta(days=n) <= today:
                    stage = "closed"
                    extra.update(first_reply=day(n), outcome_date=day(n))
            out.append((company, key, title, applied.isoformat(), track, rng.choice(channels), kind[company],
                        stage, extra))
    return out


ROLES += filler_roles()


def role_records():
    out, counter = {}, {}
    for company, key, title, applied, track, channel, ctype, stage, extra in ROLES:
        batch = f"{key}-{applied.replace('-', '')}"
        counter[batch] = counter.get(batch, 0) + 1
        rid = f"{batch}-{counter[batch]}"
        steps = [{"d": d, "t": t, "note": n} for d, t, n in extra.pop("steps", [])]
        last = max([applied] + [s["d"] for s in steps])
        r = dict(
            schema=2,
            company=company,
            company_key=key,
            role=title,
            role_known=True,
            batch=batch,
            applied=applied,
            applied_time=None,
            stage=stage,
            outcome_date=None,
            first_reply=None,
            precision={},
            track=track,
            referral=False,
            referral_kind=None,
            src=["gmail"],
            steps=steps,
            note="",
            updated=last,
            channel=channel,
            channel_basis="inferred" if channel in ("company_site",) else "stated",
            company_type=ctype,
        )
        r.update(extra)
        out[rid] = r
    return out


CANDIDATES = [
    {
        "chat": {
            "url": "inbox/2026-11-28-research.json",
            "title": "Role research, late November",
            "updated_at": "2026-11-28T09:30:00Z",
        },
        "kind": "lead",
        "leads": [
            {
                "company": "Brightlane",
                "role": "Program Manager",
                "source": "posting",
                "tier": "1",
                "track": "project_product",
                "decision": "apply",
                "decision_stated": True,
                "note": "Fits the partnerships background; applied the same week.",
            },
            {
                "company": "Fernway",
                "role": "Partnerships Lead",
                "source": "recruiter",
                "via": "Northstar Talent (agency)",
                "client": "named",
                "tier": "2",
                "track": "sales",
                "stage": "talking",
                "pay": [{"text": "Recruiter quoted 6,500 to 7,500 a month", "basis": "recruiter", "verified": True}],
                "open_questions": ["Is the team regional or local?"],
            },
            {
                "company": "Saltmarsh Games",
                "role": "Community Partnerships Manager",
                "source": "posting",
                "tier": "3",
                "track": "sales",
                "decision": "hold",
                "decision_stated": True,
                "note": "Waiting to hear on the earlier Saltmarsh application first.",
            },
        ],
    }
]

POSTINGS = [
    dict(
        seen_date="2026-11-30",
        round="2026-11-30-1-search",
        company="Tessera Cloud",
        company_key="tessera-cloud",
        company_type="tech_mnc",
        industry="Cloud software",
        role="Customer Success Manager",
        link="https://careers.example.com/tessera/1042",
        site="employer site",
        source_type="employer_site",
        posted="2026-11-18",
        posted_basis="stated",
        repost="no",
        priority_group="1",
        track="sales",
        level_hint="mid",
        tier="1",
        duplicate_verdict="caution",
        salary_min="",
        salary_max="",
        salary_period="",
        salary_source="",
        scheme="none",
        years_required="3",
        decision="apply",
        decision_reason="Strong fit",
    ),
    dict(
        seen_date="2026-11-30",
        round="2026-11-30-1-search",
        company="Harbourline Logistics",
        company_key="harbourline-logistics",
        company_type="local_company",
        industry="Logistics",
        role="Operations Executive",
        link="https://jobs.example.com/harbourline/77",
        site="job board",
        source_type="aggregator",
        posted="2026-08-01",
        posted_basis="stated",
        repost="yes",
        priority_group="2",
        track="operations",
        level_hint="junior",
        tier="3",
        duplicate_verdict="skip",
        salary_min="3200",
        salary_max="3800",
        salary_period="month",
        salary_source="posting",
        scheme="none",
        years_required="1",
        decision="skip",
        decision_reason="Already applied in July",
    ),
    dict(
        seen_date="2026-11-30",
        round="2026-11-30-1-search",
        company="Quayside Health",
        company_key="quayside-health",
        company_type="other_mnc",
        industry="Healthcare",
        role="Business Operations Analyst",
        link="https://careers.example.com/quayside/310",
        site="employer site",
        source_type="employer_site",
        posted="",
        posted_basis="unknown",
        repost="unknown",
        priority_group="2",
        track="operations",
        level_hint="mid",
        tier="2",
        duplicate_verdict="new",
        salary_min="",
        salary_max="",
        salary_period="",
        salary_source="",
        scheme="unknown",
        years_required="",
        decision="hold",
        decision_reason="Check team first",
    ),
]



def posting(seen, rnd, company, key, ctype, industry, role, link, posted, track, tier, group, decision, reason, **kw):
    """One postings-log row with the usual defaults, so each demo posting below reads as one line of facts."""
    row = dict(
        seen_date=seen,
        round=rnd,
        company=company,
        company_key=key,
        company_type=ctype,
        industry=industry,
        role=role,
        link=link,
        site="employer site" if "careers." in link else "job board",
        source_type="employer_site" if "careers." in link else "aggregator",
        posted=posted,
        posted_basis="stated" if posted else "unknown",
        repost="no",
        priority_group=group,
        track=track,
        level_hint="mid",
        tier=tier,
        duplicate_verdict="new",
        salary_min="",
        salary_max="",
        salary_period="",
        salary_source="",
        scheme="none",
        years_required="",
        decision=decision,
        decision_reason=reason,
    )
    row.update(kw)
    return row


# More rows, so the postings log looks like a real month: two rounds, the three sources (job-site recommendations,
# the assistant's own search, its wider search), each decision, and postings old enough to be tagged outdated. The
# titles follow the wording of real listings seen in December 2026; every company, link and figure is invented.
# Links point to example.com, which hosts no jobs. The one LinkedIn link (Stratacore) shows LinkedIn's 180-day
# limit on job ads; its path has no job number, so it cannot open a real listing.
POSTINGS += [
    posting("2026-11-23", "2026-11-23-1-reco", "Larkfield Foods", "larkfield-foods", "other_mnc", "Food manufacturing",
            "Customer Operations Excellence Analyst", "https://jobs.example.com/larkfield/4410", "2026-11-17",
            "operations", "1", "2", "apply", "Data and process work, close to the operations track", years_required="2"),
    posting("2026-11-23", "2026-11-23-1-reco", "Brookvale Media", "brookvale-media", "local_company", "Out-of-home advertising",
            "Operations Coordinator", "https://jobs.example.com/brookvale/162", "2026-11-20",
            "operations", "2", "2", "hold", "Mostly scheduling; ask about scope", level_hint="junior"),
    posting("2026-11-23", "2026-11-23-1-reco", "Meridian Pharma Supply", "meridian-pharma-supply", "other_mnc", "Healthcare supply",
            "Sales Operations and Projects Coordinator", "https://jobs.example.com/meridian/5521", "2026-08-12",
            "project_product", "3", "1", "skip", "Reposted for three months", repost="yes", years_required="3"),
    posting("2026-11-23", "2026-11-23-1-search", "Ashgrove Energy Advisory", "ashgrove-energy-advisory", "consulting", "Energy consulting",
            "Project Coordinator / Analyst", "https://careers.example.com/ashgrove/208", "2026-11-14",
            "project_product", "1", "1", "apply", "Jira and reporting, matches the project track",
            salary_min="5000", salary_max="6000", salary_period="month", salary_source="posting", years_required="3"),
    posting("2026-11-23", "2026-11-23-1-search", "Corvane Motion", "corvane-motion", "startup_scaleup", "Electric vehicles",
            "PMO Analyst", "https://careers.example.com/corvane/77", "2026-11-10",
            "project_product", "2", "1", "hold", "Hybrid, two days on site"),
    posting("2026-11-30", "2026-11-30-1-search", "Lumenhall Data", "lumenhall-data", "startup_scaleup", "Financial data",
            "Client Success Manager, Partnerships", "https://careers.example.com/lumenhall/12", "2026-11-26",
            "sales", "1", "1", "apply", "Partner-facing, small team", years_required="1", level_hint="junior"),
    posting("2026-11-30", "2026-11-30-1-search", "Stratacore Software", "stratacore-software", "tech_mnc", "Finance software",
            "Partner Success Manager", "https://www.linkedin.com/jobs/view/demo-partner-success-manager/", "2026-05-02",
            "sales", "2", "1", "skip", "Listed since May"),
    posting("2026-11-30", "2026-11-30-1-wide", "Hollin Learning", "hollin-learning", "local_company", "Online education",
            "Operations Analytics Manager", "https://jobs.example.com/hollin/901", "2026-11-25",
            "operations", "2", "outside", "hold", "Wider search: education operations; check the team size", level_hint="senior",
            years_required="4"),
    # Two postings the owner went on to apply to: no decision in the round, and the next sync's `plan` links each
    # to its application (same company, same title, applied on or after the day it was seen).
    posting("2026-11-23", "2026-11-23-1-reco", "Glasshouse Studio", "glasshouse-studio", "local_company", "Design studio",
            "Project Coordinator", "https://jobs.example.com/glasshouse/58", "2026-11-19",
            "project_product", "1", "1", "", "", years_required="2"),
    posting("2026-11-23", "2026-11-23-1-search", "Tessera Cloud", "tessera-cloud", "tech_mnc", "Cloud software",
            "Solutions Consultant", "https://careers.example.com/tessera/1037", "2026-11-12",
            "sales", "2", "1", "", "", years_required="3"),
    posting("2026-11-30", "2026-11-30-1-wide", "Quillon Health Partners", "quillon-health-partners", "other_mnc", "Healthcare services",
            "Patient Services Operations Lead", "https://careers.example.com/quillon/45", "",
            "operations", "3", "outside", "skip", "Wider search: needs clinical background"),
]

def run(*args):
    env = dict(os.environ, PYTHONPATH=ROOT)
    res = subprocess.run(
        [sys.executable, "-m", "tracker", *args, "--today", TODAY], env=env, cwd=ROOT, capture_output=True, text=True
    )
    if res.returncode:
        sys.exit(f"tracker {' '.join(args)} failed:\n{res.stdout}{res.stderr}")
    return res.stdout


DATE_RE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def shift_dates(obj, days):
    """Every YYYY-MM-DD in ``obj`` (strings in nested lists, tuples and dicts, keys included) moved by ``days``.
    Dates inside ids and timestamps move too ("2026-11-30-1-search", "2026-11-30T10:00:00Z"), so ids stay
    consistent with the dates they are built from."""

    def one(m):
        d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) + dt.timedelta(days=days)
        return d.isoformat()

    if isinstance(obj, str):
        return DATE_RE.sub(one, obj)
    if isinstance(obj, list):
        return [shift_dates(x, days) for x in obj]
    if isinstance(obj, tuple):
        return tuple(shift_dates(x, days) for x in obj)
    if isinstance(obj, dict):
        return {shift_dates(k, days): shift_dates(v, days) for k, v in obj.items()}
    return obj


def main(argv):
    global TODAY, PROFILE, ROLES, CANDIDATES, POSTINGS, PULLED_AT
    if "--shift-to" in argv:
        i = argv.index("--shift-to")
        target = dt.date.fromisoformat(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
        days = (target - dt.date.fromisoformat(TODAY)).days
        TODAY, PROFILE, ROLES, CANDIDATES, POSTINGS, PULLED_AT = shift_dates(
            (TODAY, PROFILE, ROLES, CANDIDATES, POSTINGS, PULLED_AT), days
        )
    out = os.path.abspath(argv[0] if argv else os.path.join(ROOT, "demo", "data"))
    if os.path.exists(out):
        shutil.rmtree(out)
    for d in ("roles-2026", "meta", "inbox"):
        os.makedirs(os.path.join(out, d))

    def dump(rel, data):
        with open(os.path.join(out, rel), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)

    roles = role_records()
    for rid, r in roles.items():
        dump(f"roles-2026/{rid}.json", r)
    dump("meta/profile.json", PROFILE)
    dump(
        "meta/sync.json",
        {
            "synced": TODAY,
            "total": 0,
            "by_stage": {},
            "fresh_days": 14,
            "ghost_days": 45,
            "ghost_days_referral": 30,
            "conv_days": 30,
            "log": [],
        },
    )
    threads = {
        f"demo{n:04d}": {"d": r["applied"], "in_label": True, "map": [r["batch"]], "n": 1 + len(r["steps"])}
        for n, r in enumerate(roles.values(), 1)
    }
    dump(
        "meta/gmail-ledger.json",
        {"window_start": PROFILE["window_start"], "threads": threads, "last_sweep": TODAY, "last_full_sweep": TODAY},
    )
    with open(os.path.join(out, "inbox", "seen.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"{k} {v['n']} {v['d']}\n" for k, v in threads.items())
    dump("inbox/candidates.json", CANDIDATES)
    with open(os.path.join(out, "inbox", "postings.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(POSTINGS[0]))
        w.writeheader()
        w.writerows(POSTINGS)

    run("meta", out)
    print(run("sweep", out, os.path.join(out, "inbox", "seen.txt")), end="")
    print(
        run(
            "plan",
            out,
            os.path.join(out, "inbox", "candidates.json"),
            "--apply",
            "yes",
            "--pulled-at",
            PULLED_AT,
        ),
        end="",
    )
    print(
        run(
            "postings-import",
            out,
            os.path.join(out, "inbox", "postings.csv"),
            "--apply",
            "yes",
            "--source",
            "demo round",
        ),
        end="",
    )
    # links postings to the applications made after them
    print(run("plan", out, "--apply", "yes", "--pulled-at", PULLED_AT), end="")
    run("staleness", out, "--apply", "yes")
    shutil.rmtree(os.path.join(out, "inbox"))
    run("meta", out, "--log", "demo data generated")
    run("build", out, "--reports")
    # The build stamps the status file with the real clock. Pin both times to TODAY so that rebuilding the demo
    # leaves the committed files unchanged.
    status_path = os.path.join(out, "reports", "status.json")
    with open(status_path, encoding="utf-8") as f:
        status = json.load(f)
    status["generated_at"] = status["last_sync_at"] = TODAY + "T00:00:00+00:00"
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump(status, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(run("summary", out), end="")
    print(run("doctor", out), end="")


if __name__ == "__main__":
    main(sys.argv[1:])
