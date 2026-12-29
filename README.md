# Job application tracker

A job search tracker that reads your job emails, keeps one honest record per application, and shows what's waiting,
going cold or moving forward.

**My role** (Huaying): product owner. I defined the problem, set every rule and acceptance test, and ran the design and review
rounds across 30 releases; Claude wrote the code. The rules and the reason for each are in [`design/`](design/).

![licence: MIT](https://img.shields.io/badge/licence-MIT-blue) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![dependencies: none](https://img.shields.io/badge/dependencies-standard%20library%20only-green) ![tests: 109, about 480 checks](https://img.shields.io/badge/tests-109%20(about%20480%20checks)-brightgreen) [![tests](https://github.com/zhuhy1994/job-application-tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/zhuhy1994/job-application-tracker/actions/workflows/tests.yml)

**[Try the live demo](https://zhuhy1994.github.io/job-application-tracker/)**: the full dashboard with made-up data,
with its dates moved to today. Anything you change there stays in your own browser.

<p>
  <img src="docs/screenshots/dashboard-overview-desktop.png" width="74%" alt="The dashboard on a computer: six status tiles (155 applications since June, 3 in talks, 31 alive, 85 unlikely, 35 rejected, 1 hiring closed) above the In progress list, where the soonest of three conversations has 2 days left before it counts as unlikely.">
  <img src="docs/screenshots/dashboard-overview-mobile.png" width="22%" alt="The same page on a phone: the six status tiles three across, then the In progress list down to its first role in talks.">
</p>

## The problem

A job search spreads across email receipts, job boards, company portals and referrals. After dozens of applications,
simple questions get hard to answer: Did I already apply for this role? Who actually replied? Which applications are
worth chasing, and which have quietly died?

Spreadsheets drift and take too much manual work, most dashboards aren't personal or simple enough, and job portal
statuses are hard to follow. On top of that, your AI assistant needs grounded, checked data to make smarter
suggestions, instead of guessing again or repeating mistakes.

## What it does

It keeps **one record per application** and works out where each one stands from its dates, so nothing is counted
twice and nothing dies without you noticing.

- **Tracks every application** from one Gmail label: receipts, replies, interviews and rejections update the same
  record. Only new or changed threads are read, and email text is never stored.
- **Works out each status from the dates**, by rules the job seeker set: *New* for 14 days, then *Going cold*, then
  *Unlikely* after 45 days of silence (30 for referrals, which reach a person). After a reply or an interview, 30
  quiet days also count as Unlikely. A portal's "In review" never counts as a reply.
- **Catches duplicates before you apply**: it checks the same company and the same role by meaning
  ("Sr. AM" = "Senior Account Manager"), recent rejections there, and how many roles were already sent.
- **Remembers research**: roles discussed with an AI assistant become *leads* with pay facts, CV notes and open
  questions, linked automatically to the application when its receipt arrives.
- **Logs search rounds**: every posting assessed, applied to or not, so nothing is suggested twice, with a check
  for postings that are probably outdated.
- **Gives your AI checked data**: every sync is validated before it is saved, then rebuilt into a short brief, a
  full Markdown report and CSV exports, so an assistant reads facts instead of guessing.
- **Shows it as an app**: the full interactive dashboard (status tiles, weekly activity, monthly outcomes, every
  application, the postings log and the key) opens inside Google Antigravity as a side panel or a full page.
  Marking a posting as not a fit, not now or gone saves straight to the data repository.

Try it with fictional data (no setup, no dependencies):

```
python3 demo/generate.py              # builds a made-up search in demo/data, with its reports
python3 -m tracker summary demo/data  # where that search stands, in one paragraph
```

## Beyond job hunting

The same logic fits any work where you send something by email and then wait: one record per item from one email
label, a status worked out from dates by your own rules, and checked data an AI assistant can read.

- **Client admin chasing approvals.** One record per open request ("Q1 banner sign-off") from a "Client approvals"
  label. Each morning: which approvals went quiet, and for how long, worked out from the email dates instead of a
  spreadsheet cell someone forgot to update.
- **Recruiting coordinator.** The same clock pointed the other way: which candidates have heard nothing from the
  company for 10 days or more, and which hiring manager is holding them up. Applicant systems show stages, not who
  has been left waiting.
- **Freelancer sending proposals.** One record per proposal: which quiet ones to nudge this week and which to let go,
  with an honest win rate ("3 of 8", not "38%"). Your own nudges don't restart the clock, so a dead proposal can't
  look alive.
- **Small business waiting on supplier quotes.** One record per quote request with short windows (written off after
  7 quiet days): who to chase and who to drop, and company aliases catch one supplier quoting under two names.

**What would need adapting.** The day windows are already settings, but the fields, stage names and duplicate
check are written for job applications, and there is no "won" outcome yet. It is also built for one person, so a
team would need a shared inbox.

## Requirements

| | |
|---|---|
| **Python** | 3.9 or newer. Tested on every push on Python 3.9 and 3.13, the oldest and newest supported versions, and on the `python3` that comes with a Mac's command line tools. |
| **Dependencies** | None. Only Python's standard library is used, so there is nothing to `pip install`. |
| **git** | Any recent version. Records are stored and shared through a git repository. |
| **Systems** | macOS and Linux. |

Check the version before anything else:

```
python3 --version
```

It should print `Python 3.9` or higher. On a Mac without it, `xcode-select --install` installs Apple's command
line tools, which include `python3` and `git`; a newer Python from [python.org](https://www.python.org/downloads/)
works just as well. With an older Python the tool stops at once and says which version it found.

## How it works

```mermaid
flowchart LR
    G[Gmail label<br/>metadata listing] --> S[sweep<br/>what changed?]
    S -->|only flagged threads| A[AI agent reads mail,<br/>writes JSON records]
    R[research conversations] -->|candidates file| P[plan<br/>leads + links]
    Q[search rounds] -->|CSV| I[postings-import]
    A --> D[(private data repo<br/>one JSON file per record)]
    P --> D
    I --> D
    D --> F[sync finish<br/>validate · rebuild · doctor · one commit]
    F --> O[reports/<br/>tracker.md · brief.md · CSVs · dashboard.html · status.json]
    O --> X[other assistants read the reports]
```

The code (this repository) and the data (a separate private repository) never mix. An AI agent does the reading and
writing; the Python tool decides everything that can be decided by rule, and refuses anything that breaks one.

| Module | Role |
|---|---|
| `tracker/config.py` | the owner's profile: name, time zone, aliases, priority groups. No personal settings live in code |
| `tracker/store.py` | one JSON file per record, canonical writes, a content hash over all records |
| `tracker/rules.py` | the vocabulary and the waiting rules (`View`) |
| `tracker/validate.py` | over 100 integrity checks, plus `doctor`, which proves the reports match the data |
| `tracker/matching.py` | company keys and title matching by meaning: the duplicate check |
| `tracker/leads.py` | merging research conversations into leads, order-independent and repeatable |
| `tracker/postings.py`, `tracker/staleness.py` | the postings log and the outdated-posting check |
| `tracker/reco.py` | the job-alert ledger: where the last pull stopped and every listing already judged |
| `tracker/sweep.py` | Gmail ledger comparison: NEW, GREW, MISSING, UNMAPPED and more, without reading mail |
| `tracker/reports.py`, `tracker/dashboard.py` | Markdown, CSV and the HTML dashboard |
| `tracker/gitops.py` | a sync as one git transaction: lock, validate, commit, push |
| `tracker/app/` | the interactive dashboard and its two servers: MCP for Antigravity, and a local web page |

## Design decisions

- **Rules before code.** Every rule starts as the job seeker's own sentence ("a portal status is not a reply"),
  becomes a setting or a function, then a test. The rules and why they exist are in `docs/manual.md`, section 4.
- **Derive, never store, anything that depends on the date.** Records hold facts (applied on, replied on). Status,
  age and countdowns are computed for the day you ask, so nothing goes stale between syncs.
- **Honest data over complete data.** An unknown title stays unknown; an estimated date is labelled and kept out of
  every timing statistic; direct and referral applications are always analysed separately, because a mixed rate
  hides how differently they behave.
- **Git as the database.** One writer, many readers. Each sync is one commit, so the history is the audit log. A
  content hash replaces version numbers: every report carries the hash of the data it was built from.
- **Guard rails in code, not only in prompts.** The agent is told not to store email text; `sync finish` also
  refuses it. The agent is told to write records only to the data repository; the tool also refuses the code repository and
  any remote other than the one in the profile. A lock stops two conversations from syncing at once.
- **Repeatable by construction.** Importing the same email, conversation or posting twice writes nothing; running
  the lead merge before or after the Gmail sweep gives byte-identical results (tested both ways).
- **Standard library only.** It runs on any Mac or Linux machine with Python 3.9 or newer, with nothing to install
  (see [Requirements](#requirements)).

The dashboard's own design rules (phone-first layout, plain labels, honest numbers, colour roles, accessibility and
how each round was reviewed), each with the release it came from, are in [`design/`](design/README.md). Any AI agent
can follow them too.

## Tests

```
python3 -m unittest discover -s tests
```

`Ran 109 tests` is the count to expect. One of them runs the six script suites below (375 checks between them), so
with the other tests that is about 480 checks.

| Suite | Checks | Covers |
|---|---|---|
| `suite_tracker.py` | 179 | validation, reports, duplicate check, leads, CSV, documents |
| `suite_rules.py` | 80 | every boundary of the waiting rules, referral windows, the 30-day conversation clock |
| `suite_staleness.py` | 59 | outdated-posting scoring, evidence handling, sanity limits |
| `suite_postings.py` | 24 | postings import, matching, decisions |
| `suite_sweep.py` | 20 | the Gmail ledger comparison |
| `suite_e2e.py` | 13 | full runs in both orders: same data, byte-identical reports, re-runs change nothing |
| `test_app.py` | 21 | the dashboard's saves and refusals, the MCP server, the plugin launcher, the browser server |
| `test_gitops.py`, `test_core.py` | 26 | the git transaction, its refusals and a retried push; storage, profile, dashboard safety, company matching and the outdated-check warning |
| `test_guides.py` | 8 | the agent guides: each under Antigravity's 24,000-byte limit, no double include, every numbered section and linked file present |
| `test_site.py` | 11 | the live demo page: self-contained, built from the demo data only, runs offline and keeps changes in the browser; a page left open past midnight, and a status menu that is open when the page redraws |
| `test_regions.py`, `test_init.py` | 11 | neutral defaults and the Singapore preset; starting a new owner's folder and its first check and build |
| `test_reco.py`, `test_postings_link.py`, `test_bridge.py`, `test_personas.py` | 31 | the job-alert ledger; which postings link to a later application and which become a question; the view's reload and its handshake with a strict host; three strangers who see only their own words |

The original suites were also mutation-checked while the tool was built: features were deliberately broken to make
sure the tests failed.

## Use it with your own AI tool

The tracker is plain Python and files; an AI assistant runs it by following the agent guide. Any tool that can run
shell commands in a folder can drive it.

**1. Start your data folder** (once):

```
git clone https://github.com/zhuhy1994/job-application-tracker.git && cd job-application-tracker
python3 -m tracker init data
```

`init` asks your name, region preset (`sg` or none), time zone, Gmail label, the assistant's name and, optionally,
your own job families, then prints how to make `data/` a private GitHub repository. Every question has an option
for scripts (`python3 -m tracker init data --yes --tz -5 --label "Jobs"`; see `python3 -m tracker --help`).

**2. Point your tool at this folder.**

| Tool | What it reads | Notes |
|---|---|---|
| **Claude Code** | `CLAUDE.md`, which loads `AGENTS.md` | Skills are in `.agents/skills/`; `CLAUDE.md` tells Claude to open them. |
| **Gemini in Google Antigravity** | `AGENTS.md` and `GEMINI.md` together | Full Mac setup, Gmail and the dashboard panel: [`docs/antigravity-setup.md`](docs/antigravity-setup.md). |
| **Codex, Cursor, GitHub Copilot and other tools that read `AGENTS.md`** | `AGENTS.md` | Open the skill file for each kind of work (`.agents/skills/<name>/SKILL.md`) if the tool does not load skills. |
| **No AI at all** | `python3 -m tracker --help` | Every step is a command; `docs/manual.md` explains the records. |

**3. Email.** The sync reads one Gmail label with a **read-only** Gmail tool: Google's Gmail MCP server, your tool's
own Gmail connector, or Antigravity's Gmail plugin. Without one, tell the assistant your news ("I applied to X",
"Y rejected me") and it records that.

**4. The dashboard.** `reports/dashboard.html` is rebuilt by every sync; open it in a browser. Tools that draw MCP
Apps can also show the live dashboard in a panel through the tracker's MCP server, `python3 -m tracker mcp data`
(see [The tracker view](#the-tracker-view)).

**Readers**, such as another assistant that keeps an eye on the search, only need read access to the data
repository: `reports/brief.md` to advise, `reports/status.json` to check freshness, and `rounds/` for each search
round's record.

The tracker was first built and run with Claude, then adapted for Gemini in Antigravity. Every change made to fit a
tool is recorded: see [`docs/antigravity-adaptations.md`](docs/antigravity-adaptations.md).

## The tracker view

A quick tour, all with the made-up demo data as of 1 Dec 2026:

1. **Each tile opens its details.** In talks: 16 of 154 applications ever reached a conversation, and the table below
   now shows only the three that are in talks now.
   ![The In talks tile open: in talks now 3, ever in talks 16 of 154 (10%), later rejected after interviews 7, went quiet after talks 6.](docs/screenshots/dashboard-in-talks-panel-desktop.png)
2. **Activity by week, and what happened to each month's applications.**
   ![A weekly bar chart of applications sent (from 1 to 9 a week) and responses received, each bar with its number, above a table that follows each month's applications to their outcome.](docs/screenshots/dashboard-activity-desktop.png)
3. **Three breakdowns:** time to first reply, outcome by role track, and referral against direct applications,
   always counted separately.
   ![Three small cards: time to first reply, outcome by role track, referral vs direct.](docs/screenshots/dashboard-breakdowns-desktop.png)
4. **Search every application.** Four roles at one company, one with its interview timeline open.
   ![The applications table filtered to Brightlane: four roles, one showing applied, recruiter screen and hiring manager interview dates.](docs/screenshots/dashboard-search-desktop.png)
5. **The postings log:** every posting the assistant assessed, grouped by search. Under *Not applied* the owner
   marks the ones to stop suggesting.
   ![The postings log for November, with one posting marked Not a good fit.](docs/screenshots/dashboard-postings-desktop.png)

<details><summary>The same views on a phone</summary>
<p>
  <img src="docs/screenshots/dashboard-in-talks-panel-mobile.png" width="24%" alt="In talks details on a phone.">
  <img src="docs/screenshots/dashboard-activity-mobile.png" width="24%" alt="Monthly outcomes on a phone.">
  <img src="docs/screenshots/dashboard-breakdowns-mobile.png" width="24%" alt="Referral vs direct on a phone.">
  <img src="docs/screenshots/dashboard-search-mobile.png" width="24%" alt="The Brightlane search on a phone.">
  <img src="docs/screenshots/dashboard-postings-mobile.png" width="24%" alt="The postings log on a phone.">
</p>
</details>

The dashboard the tracker was designed around is a small web app, `tracker/app/dashboard.html`. It reads the
data folder and draws the status tiles, weekly activity, monthly outcomes, the full list of applications with
filters and sorting, the postings log and the key. The same page runs in two places:

| Where | How to open it |
|---|---|
| **Inside Antigravity** (side panel and full page) | Install the plugin once (`agy plugin install ./antigravity-plugin`, see [`docs/antigravity-setup.md`](docs/antigravity-setup.md), section 8), then ask the agent to "open my job tracker". |
| **As one static page** (the live demo) | `python3 -m tracker site demo/data site --as-of 2026-12-01` writes `site/index.html` with the data inside it. Changes stay in that browser. Use it for made-up data only: the page holds every record. |

**What can be changed from the view.** Exactly what the original could: in the postings log, under *Not applied*,
a posting can be marked *Not a good fit*, *Not applying now* or *Posting gone*, or cleared. Everything about
applications (stages, replies, interviews) still comes only from the Gmail sync, because those facts come from
email.

**How a change is saved.** Each change is its own small sync: take the lock, pull, write one file, check the data,
rebuild the reports, commit and push. If a sync is already running the change is refused and undone on screen, so
the view and an agent never write at the same time. Without a network the commit stays on the computer and goes up
with the next push.

**Safety.** The MCP server talks only to Antigravity over standard input and output. It serves one page and
four tools: `open_tracker`, `check_tracker_view`, `tracker_data` (used by the page) and `set_posting_status`. `--readonly` turns off
the one edit.

## Regional defaults

The code is neutral: generic application channels (company site, LinkedIn, direct to HR, email, recruiter), LinkedIn
and Indeed as the job boards it knows, and UTC. A job search's own country comes from a **region preset**, switched
on with one line in `meta/profile.json`:

```json
"region": "sg"
```

| Preset | Adds |
|---|---|
| `sg` (Singapore) | channels `jobstreet`, `mycareersfuture`, `careers_gov`; hiring schemes on postings (`CCP`, `CLT`, `attach_and_train`, `GRIT`); title words ignored when matching (`singapore`, `sg`, `ccp`, `clt`); Jobstreet and MyCareersFuture ads close after 30 days; the time zone UTC+8 unless `utc_offset_hours` says otherwise |

Your own channels, title words and time zone in the profile add to the preset or override it. A record that uses a
preset's value while the preset is off is refused with a message that names the fix. Presets live in
[`tracker/regions.py`](tracker/regions.py); adding a country is one entry there, with its sources, and a test.
Every profile key is described in [`docs/manual.md`](docs/manual.md), section 2.

## Antigravity adaptations

The tracker was first built with Claude and later adapted for Gemini in Google Antigravity. Every change made to fit
a tool is logged in [`docs/antigravity-adaptations.md`](docs/antigravity-adaptations.md), with why, the files and the tests.

## Repository layout

```
tracker/                  the package (python3 -m tracker --help); region presets in tracker/regions.py
tracker/app/              the interactive dashboard, its MCP server and its browser server
antigravity-plugin/       the Antigravity plugin that opens the dashboard
tests/                    unit and end-to-end tests
demo/generate.py          fictional data set, built through the real commands (--shift-to moves its dates)
demo/screenshots.mjs      takes the README screenshots from the demo page
docs/screenshots/         the README screenshots (made-up data)
design/                   the dashboard's design rules and why, for people and AI agents
.github/workflows/        tests, the live demo build and the screenshots
docs/manual.md            data dictionary, rules and methods
docs/antigravity-setup.md setup guide for a Mac with Google Antigravity
docs/adapting-the-code.md the agent's steps for changing code to fit its AI tool
docs/troubleshooting.md   the agent's table of error messages and what to do
docs/antigravity-adaptations.md  log of every change made to fit an AI tool
docs/build-log.md         how the tracker was built, newest first, with what each step taught
docs/going-public.md      checklist for the day the repository is made public
AGENTS.md, .agents/       the agent's guide (any AI tool) and skills
GEMINI.md, CLAUDE.md      extras for Antigravity and for Claude Code
CHANGELOG.md              release notes, in the tracker's own version line
pyproject.toml            package metadata (Python 3.9+, no dependencies)
LICENSE                   MIT licence
```

## Build log

Three highlights from building the tracker, newest first. Each entry: what changed, and what it taught.

- **Bugs found by the agent that uses it.** The second owner's agent ran its first syncs and search rounds, then
  logged what went wrong in its own data repository, each entry with a cause and a suggested fix. Five were code
  bugs: round ids with a number and a source (`2026-12-16-1-reco`) all landed under one source; links in the
  postings log did nothing inside Antigravity, whose frame opens no link by itself (the view now asks the host to
  open it, and copies it if the host refuses); the view carried the first owner's group descriptions and assistant
  name (both now come from `meta/profile.json`); the panel title; and postings applied to later stayed "Not
  applied" until linked by hand (`plan` now links them, with the same certainty rule as leads). A sixth showed in
  the history: each sync came with a second commit that changed only a timestamp, because a run that changed
  nothing still committed. Learning: an agent that writes clear bug reports is a tester you did not have to hire.
- **Portable version (this repository).** The tool moved from a hosted document database to plain files in git so
  a second person can run their own search on their own machine with a different AI agent, while a third reader
  stays informed. Personal settings moved from code to a profile; the git transaction and its refusals were added;
  porting surfaced and fixed a summary line that listed companies by stored stage while counting by computed status.
  Learning: separating "whose search" from "how searching works" is what made the tool reusable.
- **Outdated-postings check.** Researched before coding: which sources to trust and how to score a tagger without
  grading it by its own inputs. *Likely* needs direct proof; warning signs alone only reach *Potentially*. A week
  later about one in five untagged postings had closed, so no tag is not a promise. Learning: say what a signal
  cannot tell you.

The full log, newest first: [`docs/build-log.md`](docs/build-log.md).

## Credits

Designed by **Huaying**: the problem, every rule, the acceptance tests and the review of every result.
Built with **Claude** (Anthropic): the code, the tests and the documentation, written under that direction.

## Licence

Released under the [MIT licence](LICENSE). You may use, change and share the code, keeping the copyright notice.
