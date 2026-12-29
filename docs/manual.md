# Tracker manual: data, rules and methods

The reference behind `AGENTS.md`, the agent guide. Read the section you need. Every rule here is enforced or computed by the code
named beside it, and covered by the tests in `tests/`.

Contents: 1 Storage · 2 Profile · 3 Application records · 4 Status rules · 5 Derived values and the CSV ·
6 Gmail sweep · 7 Leads · 8 Postings log · 9 Outdated postings · 10 Duplicate check · 11 Reports ·
12 Analysis guidance · 13 Sync transaction

## 1. Storage (`tracker/store.py`)

The data is a folder of small JSON files, one per record, kept in its own private git repository:

| Path | Holds |
|---|---|
| `roles-<year>/<id>.json` | one application |
| `leads-<year>/<id>.json` | one researched role (never an application) |
| `postings-<year>/<id>.json` | one job posting assessed in a search round |
| `posting-calls/<id>.json` | the owner's own marker on a posting (not a good fit, not now, gone) |
| `meta/profile.json` | the owner's settings (section 2) |
| `meta/sync.json` | waiting windows, totals by stage, the sync log |
| `meta/gmail-ledger.json`, `meta/chat-ledger.json` | what has already been read (sections 6 and 7) |
| `meta/staleness-log.json` | every outdated-postings run, for later scoring (section 9) |
| `reports/` | generated; never edited by hand (section 11) |
| `issues/tracker-issues.md` | bugs an agent found in the tracker's code, for the maintainer (not records; not hashed) |

Why files in git rather than a database: one person writes (their own agent), others only read. Git gives a full
history, a free backup, and a reader can see exactly what changed in each sync. Files are written canonically
(sorted keys, fixed indentation, final newline), so rewriting an unchanged record produces no diff, and re-running
any step changes nothing.

**Content hash.** `content_hash()` is the first 12 hex digits of a SHA-256 over every record file's path and bytes
(reports excluded). Every report carries the hash of the data it was built from, and `doctor` refuses reports whose
hash differs from the data now. This replaces the version numbers a database would give.

**Superseded records.** A duplicate is never deleted: it gets `superseded_by: <id>` and every loader hides it while
the target exists, so history is kept and nothing is counted twice.

## 2. Profile (`tracker/config.py`)

Everything that differs between job seekers lives in `meta/profile.json`; the code has no personal settings. An
unknown key is an error (a typo would otherwise be ignored silently).

| Key | Meaning |
|---|---|
| `owner` | name shown in report titles |
| `region` | optional region preset, or `null`: `"sg"` adds Singapore's job boards (`jobstreet`, `mycareersfuture`, `careers_gov` channels; their 30-day ad lifetimes), its hiring schemes (`CCP`, `CLT`, `attach_and_train`, `GRIT`), the title words `singapore`, `sg`, `ccp`, `clt`, and UTC+8 when `utc_offset_hours` is not set. Without a region the tracker is neutral. Presets live in `tracker/regions.py` |
| `utc_offset_hours` | the owner's time zone; "today", email dates and conversation dates are converted to it. Left out: the region's zone, or UTC |
| `window_start` | first date of the tracking window; older Gmail threads are skipped by the sweep |
| `gmail_label` | the Gmail label that collects job emails |
| `data_repo` | `owner/name` of the private data repository; `sync` refuses any other remote |
| `aliases` | `{"brand-key": "parent-key"}`: brands that count as one employer for duplicate checks |
| `related` | `{"key": ["other-key"]}`: related employers shown as context, never merged |
| `company_suffixes`, `title_stopwords` | extra words ignored when matching names and titles (for example a country) |
| `assistant` | the name of the AI that runs the syncs and searches (default `Assistant`); shown in the postings source names |
| `tracks` | your own job families, in the order the dashboard shows them: `{"key": "Label"}` or `{"key": {"label": "Label", "description": "What goes in it"}}`. Left out, a generic set of six is used. A track with no description is described by its most common titles. A record whose track is not on the list shows as **Not in your tracks** and is named in the data check |
| `title_flags` | words worth comparing on in the Patterns table: `[{"label": "Remote in the title", "pattern": "remote"}]`; each gets its own rows, and the CSV column `title_flags` lists the ones that match |
| `source_labels` | your names for the three postings sources, `reco`, `search` and `wide`: `{"reco": {"label": "Job alerts", "description": "jobs from my saved alerts"}}`; `{assistant}` in a value is replaced by the assistant's name |
| `channels` | extra application channels beyond the built-in list (`company_site`, `linkedin`, `direct_to_hr`, `email`, `recruiter`, `unknown`) and the region's |
| `priority_groups` | ordered rules `{"group": "1", "tracks": [...], "title": "regex", "label": "name shown"}`; first match wins, else `outside`. Left out, the dashboard shows no groups |
| `target_groups` | which groups the Patterns table treats as the owner's targets |
| `focus_company` | `{"key", "label"}`: one employer large enough to distort the averages gets its own Patterns rows |
| `caveats` | extra lines for the Caveats section of `tracker.md` |
| `search` | search-round settings (section 8b): `reco_label`, `location`, `max_years`, `first_pull_days`; keys left out keep their defaults |

The waiting windows are in `meta/sync.json`: `fresh_days` (14), `ghost_days` (45), `ghost_days_referral` (30),
`conv_days` (30). `check` requires whole positive days and fresh < referral ≤ ghost.

## 3. Application records (`tracker/validate.py`)

Id `<company_key>-<YYYYMMDD|undated>-<n>`; `batch` is the id without `-n` (all roles sent to one company on one day).
Derived values are never stored.

| Field | Meaning |
|---|---|
| `schema` | 2 |
| `company`, `company_key` | display name; lowercase slug, one per company |
| `unit` | optional team or brand inside the company |
| `role`, `role_known` | title as in the receipt; `false` when the receipt did not show it |
| `req_id` | optional requisition id |
| `applied`, `applied_time` | local date; `HH:MM` or null |
| `stage` | `active` (shown **In talks**), `no_reply`, `rejected`, `closed` (shown **Hiring closed**) |
| `first_reply`, `outcome_date` | first response of any kind; rejection or closure date |
| `posting_closed` | optional, only `true`: a `no_reply` role whose posting was seen closed (section 4) |
| `precision` | `{field: approx / week / month / estimated}` for inexact dates |
| `superseded_by` | optional id of the record this one duplicates |
| `track` | `sales`, `operations`, `development`, `traineeship`, `project_product`, `mixed` |
| `referral`, `referral_kind` | true/false; when true: `link`, `employee`, `hiring_contact`, `unspecified` |
| `channel`, `channel_basis` | how the owner applied; `stated`, `inferred` or `none` (exactly when channel is `unknown`) |
| `company_type` | `big_tech`, `tech_mnc`, `other_mnc`, `startup_scaleup`, `local_company`, `consulting`, `government`, `unknown`; one per company |
| `src` | `gmail` and/or `user` |
| `steps` | `[{d, t, note}]`, `t` in `reply`, `interview`, `followup`, `note`, `rejected`, `closed`; date order, none in the future |
| `note`, `updated` | free text in the agent's own words; date the record last changed |

**Integrity rules** (`check` refuses on any ERROR):
- `no_reply` has no reply dates; `active` has no outcome date.
- applied ≤ first_reply ≤ outcome_date; steps never before the application; no future dates.
- A `rejected` or `closed` step matches the stage and its date equals `outcome_date`.
- `posting_closed` only `true`, only on `no_reply`, with a note saying where it was seen (warning otherwise).
- No two applications with the same company, title and date; one display name and one `company_type` per key.
- `meta/sync` totals match the records.
- A warning when one company has the same title applied twice within 30 days (a report and a later receipt logged
  twice). Different requisition ids, or a note saying the roles differ, silence it.

## 4. Status rules (`tracker/rules.py`, `View`)

`status_asof` is computed for a given day:
- `active`, `rejected`, `closed` as stored, except:
- `active` becomes **unlikely** when `conv_days` pass with no new step **from the company** (a dated `reply` or
  `interview`, or `first_reply`). The owner's follow-ups and notes do not restart the clock.
- `no_reply` becomes `alive_new` (age < `fresh_days`), `alive_cooling` (until the window) or `unlikely` (age ≥
  window, or `posting_closed`). The window is `ghost_days`, or `ghost_days_referral` for referrals, because a
  referral reaches a person who usually answers quickly.

Rules the owner set, and why:
- **A portal status is not a reply.** Job sites show "In review" or "Ended" whatever happened. Logging those as
  replies or rejections would invent data. They stay `no_reply` and turn Unlikely by the window.
- **Posting closed is not Hiring closed.** `posting_closed` means the ad stopped taking applications and nobody
  replied; `closed` means the company itself said the role was paused or cancelled. A closed posting still counts in
  the reply-rate base: the owner applied and heard nothing.
- **Estimated dates** (`precision: estimated`, no source date at all, imputed by a rule the owner set) count as
  replies but stay out of every timing statistic, the CSV day columns and weekly tables.
- **Direct and referral are analysed separately**, always.

## 5. Derived values and the CSV (`tracker/reports.py`)

| Name | Rule |
|---|---|
| `matured` | age ≥ `fresh_days`, or undated: the base for every rate |
| `any_reply` | has a first reply, or stage is not `no_reply` (includes automated rejections) |
| `positive` | an interview step, or stage `active`: real interest |
| `days_to_first_reply`, `days_to_outcome` | from `applied` (blank for estimated dates) |
| `batch_size` | roles sent to that company that day |
| `priority_group_hint` | first matching rule in the profile's `priority_groups`, else `outside` |
| `title_flags` | the owner's title flags (profile `title_flags`) that the title or unit matches, separated by "; " |
| `level_hint` | title heuristic: `trainee`, `senior`, `mid`, `junior`, `unclear`, `unknown` |

`reports/applications.csv`: one row per application, newest first, ISO dates. Columns:
`last_synced, data_hash, id, company, company_key, company_type, unit, role, role_known, req_id, batch, batch_size,
applied, applied_month, applied_week (Monday), applied_time, track, priority_group_hint, level_hint, title_flags,
channel, channel_basis, referral, referral_kind, stage, status_asof, as_of, age_days, matured, first_reply,
days_to_first_reply, outcome_date, days_to_outcome, any_reply, positive, interviews, steps, steps_detail,
last_step_date, precision, src, note, posting_closed`.

Booleans are the text `True` / `False`, except `posting_closed`, which is `true` or empty. An empty cell means "not applicable" or "not recorded"; `note` and
`precision` say which. `steps_detail` is `date:type;...`.

## 6. Gmail sweep (`tracker/sweep.py`)

The agent lists the label's threads (id, message count, first date) into a text file, using metadata only. The
checker compares that listing with `meta/gmail-ledger.json` and flags only what changed, so the agent reads only
those threads. The step list is in `.agents/skills/gmail-sync/SKILL.md`.

Ledger entry per thread: `{"d": date, "in_label": true|false, "map": [batch, ...], "n": message_count}`. `map` is the
batches the thread is evidence for (empty for a thread that is not an application). Threads kept outside the label
on purpose (for example the owner's own sent mail) have `in_label: false` and are checked by id from a second
listing (`--watch`).

Flags: **NEW** (read it), **GREW** (read the new messages), **SHRANK**, **MISSING** (label removed? full listings
only), **LABELLED NOW**, **WATCHLIST**, **UNMAPPED** (an application with no thread as evidence), **DANGLING** (a
thread pointing at an application that no longer exists). `--apply` records counts and the date and refuses while
anything is NEW, so a thread can never be marked read before its application exists.

A quick listing uses `newer_than:Nd` with N = days since the last sweep + 1 (Gmail matches a thread by its newest
message, so replies in old threads show up). A full listing, about monthly, is the only way to see threads labelled
by hand long after they arrived.

## 7. Leads (`tracker/leads.py`)

A lead is a role the owner researched in a conversation. Each research conversation writes a candidates file;
`plan` turns it into lead records:

1. Skip conversations already in `meta/chat-ledger.json` with the same `updated_at`.
2. Hold back unverified pay figures and decisions the owner did not state, as questions.
3. Merge into the existing lead with the same company and the same title by meaning; an older conversation never
   overwrites a newer one. A similar title from another conversation becomes a new lead plus a question. Two similar
   titles in one conversation are two roles.
4. Link each lead to its application when certain: same company (or the agency in `via`), same title, applied
   within 30 days of `first_seen`, and no equally close second candidate. Anything less certain is a question,
   never a link. An `apply` decision with no application after 7 days becomes a question.
5. Link each posting in the postings log to the application the owner then made. This writes "the owner applied to
   this job" with nobody looking, so it is stricter than step 4: same company, applied on or after the day the
   posting was seen, and either the same requisition id, or two titles that no word tells apart, sent within 30
   days. Spelling, word order and contract terms may differ; the last word ("Analyst", "Engineer"), the level and a
   bracket that only one title has count as a difference. One application answers one posting. Only postings with no
   link and no decision are considered. A link sets `tracker_id` and the decision `apply`; a close title, or an
   application that fits two postings, is an `ASK` line.
6. Write only records that changed, and only with `--apply yes`.

With no candidates file, `plan` does steps 4 and 5 alone; run it with `--apply yes` after every Gmail sweep. The order of sweep and plan does
not matter: both orders give the same records (tested end to end). Lists of facts (`pay`, `cv_notes`,
`distinct_from`) accumulate across conversations; `open_questions` is replaced by the newest list.

`supersede-lead DATA KEEP DROP` merges two leads the owner confirmed are one role. A lead can be `archived:
{d, reason}` on the owner's word; `plan` then never asks about it again.

## 8. Postings log (`tracker/postings.py`)

Every posting assessed in a search round, applied to or not, so nothing is suggested twice. `postings-import`
reads a CSV (header in `.agents/skills/search-round/SKILL.md`), validates every value, and matches rows to existing
postings by link, requisition id or company + title + round, so importing the same rows twice writes nothing.

Enumerated columns: `source_type`, `posted_basis` (`stated`, `decoded_id` from a link, `unknown`), `repost`,
`priority_group`, `track`, `level_hint`, `tier`, `duplicate_verdict`, `salary_period`, `salary_source`, `scheme`
(none, unknown, or a government-supported hiring programme code: `CCP`, `CLT`, `attach_and_train`, `GRIT`),
`decision`. A decision is recorded only when the owner made it.

`posting-calls/` holds the owner's own markers on postings they did not apply to (`not_fit`, `not_now`, `gone`),
one file per posting: `{"s": status, "d": day, "at": time}`. The owner sets them in the tracker view (section 14);
an agent that is asked to set one uses the view's `set_posting_status` tool, never a hand edit. Agents read them and
never re-suggest those postings.

When `plan` asks whether a posting is a certain application, record the owner's answer on the posting. **Yes:** set
`tracker_id` to the application's id, `decision` to `apply` and `decision_date` to the day they applied. **No:** add
the application's id to the posting's `distinct_from` list, and that question never comes back. `plan` asks nothing
about a posting that already has one of the owner's own markers.

### 8b. Search rounds and the recommendations ledger (`tracker/reco.py`)

A search round (`.agents/skills/search-round/SKILL.md`) reads the job alerts in the label named by the profile's
`search.reco_label`, searches the boards, and logs every posting it keeps. What is specific to the owner (priority
groups, keywords, exclusions, source order) lives in their data repository, `search/SEARCH.md`; what works on each
job site in their browser lives in `search/site-notes.md`, written by the agent after it tries a site.

`meta/reco-ledger.json` makes the pull incremental: `last_pull`, `last_email_at` (UTC time of the newest email
read), `threads` (`{id: {d, n}}`) and `seen` (`{key: {d, verdict}}`, key = the link without its query string, else
`company|title`). Verdicts: `kept`, `too_senior`, `wrong_location`, `out_of_scope`, `ghost_or_scam`, `duplicate`,
`unreadable`.

- `reco status DATA` prints the Gmail search for the next pull: threads from one day before `last_email_at` (in the
  owner's time zone), or the last `search.first_pull_days` days on the first pull; plus the location and experience
  limits (`search.location`, `search.max_years`).
- `reco check DATA ITEMS.txt` marks each listing (a link, or `Company | Title`) `SEEN`, `LOGGED` (already in the
  postings log) or `NEW`, before anything is opened.
- `reco record DATA UPDATE.json [--apply yes]` merges a pull (`pulled_at`, `last_email_at`, `threads`, `seen`). It
  refuses unknown verdicts and malformed times, and never moves `last_email_at` backwards.

Each round is saved in one sync: `rounds/<id>.csv` (the rows given to `postings-import`), `rounds/<id>.md` (the
record: summary table, the email recommendations and the agent's own finds as separate lists, what was dropped and
why, signals, issues) and the ledger. Problems on job sites go to `issues/search-issues.md`. `rounds/`, `search/` and
`issues/` are the only non-record folders a sync may change besides `reports/`.

## 9. Outdated postings (`tracker/staleness.py`)

Each posting is tagged **Likely outdated**, **Potentially outdated** or nothing, with plain reasons. It measures
whether the ad is still a live route to a hire; it cannot see hiring intent. It never hides or deletes a posting.

- **Likely** needs direct proof: shown closed, expired or removed (by the platform, the employer or an email); the
  closing date has passed; the owner's application there is marked posting closed; or the ad is older than its
  platform's own lifetime (job boards that run ads for 30 days; LinkedIn's 180-day default).
- **Potentially** comes from warning signs that add up to a score of 3: age since posting (60+ days +1, 90+ +2,
  180+ +3), a repost (+2), an employer known to leave listings up (+2, the owner's observation), no reply to 3+
  applications there (+1), missing from the employer's own site while a board still shows it (+3; proof after two
  checks on different days), an announced hiring freeze (+2).
- Counter-signs: first seen within 14 days of posting (-2), confirmed open on the employer's site (-3), a reply from
  the employer in the last 30 days (-1). A board still showing the ad proves only that the ad is up (0).

When more than half the log would be tagged, the check prints a WARNING that it is probably over-firing, and
`--apply yes` then changes nothing until someone reviews the rules (`--force yes` applies anyway).

Weights live in `RULES` and can be overridden in `meta/sync.json` (`staleness_rules`), so a review changes numbers,
not code. Every reading is stored on the posting, so each run re-scores for free, and every run is logged in
`meta/staleness-log.json`, so the tags can later be graded against what actually happened (graded by outcomes,
never by their own inputs). If more than half the log would be tagged, the run prints WARNING and should not be
applied: the base rate is about one in five.

## 10. Duplicate check (`tracker/matching.py`)

`lead DATA COMPANY ROLE` compares a role with every application:
- Company keys are slugs with legal suffixes removed (Pte Ltd, Inc, GmbH and so on, plus the profile's suffixes),
  then mapped through the profile's `aliases`.
- Names that start alike count as one company ("Acme" and "Acme Labs"), so an application sent under a longer or
  shorter name is still found. Two employers that the profile names itself (alias targets, or either side of
  `related`) stay apart.
- Titles are compared by meaning: abbreviations expanded (AM, AE, CSM, BD, SDR, Ops and others), level words (Junior,
  Senior, I, II) and the profile's stop words ignored, word order ignored. A bracketed focus is optional, unless
  both titles carry different ones ("Operations (Payments)" vs "Operations (Risk)" are different jobs).
- Verdict **SKIP**: the same role (same or near-identical title) was already applied to there. **CAUTION**: other
  applications there; the reasons list them, flag 4+ roles already sent (fewer per company is a rule), a rejection in
  the last 30 days (with the date the flag clears), a company where every matured application went unanswered, and
  earlier applications whose title is unknown. **NEW**: no earlier application at that company (related employers
  are still listed as context).

## 11. Reports (`tracker/reports.py`, `tracker/dashboard.py`)

`sync finish` (or `build DATA --reports`) writes:

| File | For |
|---|---|
| `tracker.md` | the full document: snapshot, in progress, by company, patterns, timelines, caveats |
| `brief.md` | the short version an assistant reads before advising, with a one-line digest per company |
| `applications.csv`, `postings.csv` | analysis |
| `dashboard.html` | a self-contained page (no network): tiles, phases, applications per month, leads, a searchable table; follows the system's light or dark mode |
| `status.json` | for other readers: `content_hash`, `generated_at`, `last_gmail_sweep_at`, `doctor_ok`, `counts` |

Generated blocks sit between `<!-- gen:name -->` markers; the surrounding text comes from templates in the code.
`doctor` then checks that every report was built from exactly this data, that the CSV matches the records, that
every open lead appears, and that the ledgers are fresh and point at records that exist.

A reader that only needs to know whether the data is current compares `status.json`'s `content_hash` with the hash
in `tracker.md`'s header, and looks at `last_gmail_sweep_at`.

## 12. Analysis guidance

- Start from `applications.csv`; quote its `last_synced`. Compare with the Patterns block of `tracker.md` and find
  the reason for any difference before reporting (Patterns counts matured rows only).
- Rates use matured rows; give n with every rate; report `positive` beside `any_reply`, since most replies are
  automated rejections.
- Split direct and referral, always.
- State the confounds listed at the end of Patterns: what makes up a segment, which fields are heuristics (track,
  level, priority group), and that `channel` is mostly inferred.
- Most first replies arrive within 14 days. A batch can be read after two to four weeks; the 45-day window only marks
  silence.
- Not in the data: CV version, contact route beyond the channel, whether a rejection was automated. Say so instead of
  guessing.

## 13. Sync transaction (`tracker/gitops.py`)

One run is one git commit:

- `sync begin DATA`: refuses unless the folder is a git work tree, is **not** the code repository, is on `main` with
  no uncommitted changes, and its `origin` is the profile's `data_repo`. Then it creates `.tracker/run.lock` (a second
  run is refused) and fast-forwards from `origin`.
- `sync finish DATA -m MESSAGE`: requires the lock; refuses changes outside the data folders and any record holding
  email content (fields such as `body` or `snippet`, or text over 2,000 characters); recounts `meta/sync`; validates
  (refuses on any error); rebuilds the reports; checks them with `doctor`; commits once; pushes to `main` without
  force; releases the lock. A rejected push leaves the commit locally and asks for a person.
- `sync abort DATA`: restores the data folders to the last commit and releases the lock. Committed history is never
  touched.

`--local` skips the remote checks and the push (for a folder with no remote, such as the demo).

A sync may change the record folders, `reports/` and `issues/`. `reports/status.json` is removed before `doctor`
runs and written after it, so `doctor` never judges the status file it is about to replace.

## 14. Tracker view (`tracker/app/`)

`dashboard.html` is the interactive dashboard; `bridge.js` gives it the data interface it expects
(`window.claude.use('db')`: collections with snapshots, and `set`/`delete` on `posting-calls`) over one of two
transports:

| Command | Transport | Used by |
|---|---|---|
| `mcp DATA [--readonly] [--local]` | MCP over stdio (JSON-RPC, one message per line); the page is the resource `ui://job-tracker/dashboard.html` (`text/html;profile=mcp-app`) | Antigravity, through the plugin in `antigravity-plugin/` |
| `serve DATA [--port 8765] [--no-open] [--readonly] [--local]` | HTTP on `127.0.0.1`, one page and `POST /api/call` | any browser |

Tools: `open_tracker` (shows the view; side panel and full page), `tracker_data` (the page's data; hidden from
the model), `set_posting_status` (`posting_id`, `status` = `not_fit`, `not_now`, `gone` or `clear`).

A status change is a sync of its own: `sync begin` (lock and pull), write or remove one `posting-calls` file,
refuse if it adds a validation error, then the steps of `sync finish` without the recount (`meta/sync` is left
alone, so the date the Gmail label was last read does not move). A refusal is undone with `sync abort`. If only the
push fails, the commit stays local and the view says so. The page reloads its data when it opens, when it comes
back into view and every minute while visible.

Security: the MCP server writes only protocol messages to stdout (everything else goes to stderr). The HTTP server
answers only on `127.0.0.1`, checks the `Host` header, requires a random key in the page address and in every call,
rejects other origins, and limits request bodies to 64 KB. `--readonly` refuses every change.
