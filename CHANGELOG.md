# Changelog

Version numbers continue the tracker's own release line: it was built and used for months as a private dashboard
(v1 to v26) before this repository existed. Each entry opens with the change that matters most, in a line or two;
smaller fixes follow for anyone who wants the detail. Small steps that served one purpose are grouped into a range.

## v32 (29 Dec 2026, not released yet): a posting is linked only when it is certainly the same job

**The tracker no longer marks a job as "applied" because a similar job at the same company was.** After a sync it
links postings to new applications by itself, and it accepted titles that were only alike, such as an analyst role and
an engineer role. It now links only when no word tells the two titles apart, or both carry the same requisition id.
Anything close is a question for the owner.

- One application answers one posting. When it fits two, the tracker asks which one it is.
- An answer now sticks: the owner's own marker on a posting, or "a different job" (`distinct_from`), ends the question.
- The duplicate check finds an earlier application again when the name you type extends an employer on your related
  list ("Kestrel Labs" next to a listed "Kestrel"). It used to answer "new". Two employers you listed as related stay
  apart, whichever of the two you listed the other under.
- Two titles written in Thai, Chinese or another script are compared as written. Any two of them used to count as the
  same job.
- A page left open past midnight moves to the new day by itself, in the owner's time zone. It used to say that the
  night's applications were "in the future" and to date a new status a day early.
- Turning a phone no longer closes a status menu you have open. Nor does the reload that runs once a minute, which now
  redraws the page only when the data changed.
- 109 tests, about 480 checks. Each fix was taken out again to see its test fail.

## v31 (23 Dec 2026): a phone screen that shows the work, and countdowns that mean "soon"

**On a phone, the first screen now reaches the roles you are waiting on, and every list fits one screen a page.**
The status tiles sit three across with just their number (each tile's sentence opens first in its Details), so the
first In talks card starts on screen one. Short lists page at 5 rows on a phone, 8 on a wider screen.

- Amber now means 7 days or fewer left in every list. Going cold used to turn amber at 14 days left: nearly half of
  its window, and almost all of a referral's.
- Countdown bars show the days left on one scale, so two roles with 9 days left have equal bars whether or not one
  is a referral. The bars shrink as time runs out.
- The design rules are written down in `design/`: 114 rules, each with its reason and the release it came from, three
  short design stories with phone pictures, an index of every rule ID, and a `design-review` skill that lets an
  agent check a change against them.
- The live demo opens with a one-line note, a link to the code and a light/dark switch, and ends with a credit line.
  It has a description, a link preview picture and a tab icon.
- The first tile reads "155 / Since Jun"; how rates are counted moved to the Key and the tile details.
- The demo has three roles in talks instead of one, so the In progress list shows a range of days left.
- A row reached from another part of the page stays highlighted for about 2 seconds, with an outline that stays put
  when the device asks for less motion.
- The status badge in the table says which kind of Alive a role is ("Alive · going cold").
- Search boxes use 16 px text, so phones do not zoom in when you tap them.
- The README opens with the owner's role. 91 tests, about 460 checks.

## v30 (20 Dec 2026): public launch

**Anyone can run it with their own AI tool.** One agent guide, `AGENTS.md`, that Claude Code, Antigravity, Codex,
Cursor and other tools read; `python3 -m tracker init` to start a new owner's data folder; neutral defaults, with
Singapore as a one-line region preset.

- Gemini in Antigravity now reads the whole guide. The old `GEMINI.md` was 28.7 KB and Antigravity cuts rule files
  at 24,000 bytes, so the self-review section never reached it. A test keeps every guide under the limit.
- `"region": "sg"` brings back Singapore's job boards, hiring schemes, title words and time zone exactly as before
  (checked on two owners' full data: identical reports). A record that needs the preset says so when it is off.
- The view names the AI app and the assistant it actually runs in, never a product baked into the page.
- The dashboard's script explains itself: a layout note and a plain sentence above every tricky function.
- Demo data: more postings, with titles worded like real December 2026 listings (all companies invented).
- A live demo and screenshots. `python3 -m tracker site` turns the demo data into one page anyone can open, rebuilt
  every day with its dates moved to that day; changes stay in the visitor's browser. The README shows six views,
  on a computer and a phone, taken in CI from the same page.
- A clearer front page: the problem in the job seeker's own words, how the tracking works, and four other jobs the
  same logic could serve. The demo search now has a realistic rhythm (155 applications, from 1 to 9 a week, most
  never answered), and every bar in the weekly chart carries its number.
- 90 tests, about 450 checks; the README badge shows the real count.
- Tidy-up: the stale build copies are gone, the build log and the adaptations log moved from the README into
  `docs/`, and the tests no longer carry one owner's own search words.

## v28 to v29 (16 to 17 Dec 2026): fixes from the second owner's first week

**Everything personal now comes from the owner's profile.** Track names, source labels, groups, title flags and
the time zone, so a second owner's dashboard shows only their own words (three stranger personas prove it).

- A push that failed is pushed by the next sync instead of leaving the run stuck.
- Related employers (a parent and its subsidiary) are no longer treated as one company.
- The outdated-postings check stops on its own warning unless forced.
- Five bugs the second owner's agent logged, fixed with a test each; a sync that changes nothing makes no commit.
- Search rounds survive a new conversation: each round ends in a commit of its rows, record and ledger.
- The blank panel in Antigravity: the page handshake follows the MCP Apps types, the view loads nothing from
  outside, and a four-step view check names the failing step.
- Agent guide: self-review steps and timed change-log entries.

## v27 (15 Dec 2026): the portable version

**The tracker moved from a hosted database to plain files in git**, so a second person can run their own search on
their own machine with a different AI assistant, while a third reader stays informed.

- The dashboard runs inside Google Antigravity as an MCP App (side panel and full page) and in a browser.
- The git transaction: lock, pull, validate, rebuild reports, one commit, push; refusals instead of overwrites.
- Personal settings moved from code to `meta/profile.json`.
- The agent logs bugs in the code for the maintainer instead of patching them.

## v26 (1 Dec 2026)

**Postings the owner did not apply to can be marked Not a good fit, Not applying now or Posting gone**, and no
assistant suggests them again. The postings log is grouped by month, each month holding its search rounds.

- The marker is editable only under Not applied, in the same spot as the read-only label.
- 366 page checks and 24 postings-tool checks, written before the code.

## v25 (15 Nov 2026)

**An outdated-postings check.** *Likely outdated* only on direct proof (shown closed, closing date passed, past
the board's ad lifetime); *Potentially outdated* only when warning signs add up.

- Every reading is saved, so later outcomes can grade the tags without grading them by their own inputs.
- 55 unit checks; 13 of 14 deliberate code breaks caught.

## v23 to v24 (7 Nov 2026): a dashboard strangers can read

**Three readers with no prior knowledge explained the page, and the labels all three misread were fixed.** Counts
now show their base ("68 of 220"), terms are defined where they appear, and the top tiles answer the big questions.

- The postings log gets search, an applied / not applied filter and named sources.
- On a phone, a filter's result now appears where the tap happened.

## v21 to v22 (6 Nov 2026): the postings log

**A postings log view: every posting assessed in a search round, applied to or not.**

- Short lists page at 8 rows (8 fits a phone screen, 10 does not), with one paging component reused three times.
- One shared data subscriber for every record type; leads and postings share one list row.
- Estimated application dates are left out of timing statistics.

## v1 to v20 (5 Oct to 4 Nov 2026): from a list to a tracker

**One record per application, judged by rules the owner set.**

- 5 Oct: a migration from one list to one record per role.
- 7 Oct: analysis fields (channel, company type, referral kind) and a CSV export.
- 11 Oct: two-way sync (leads from research conversations), "posting closed", the 30-day clock after a reply, the
  first UI tests.
- 19 Oct: waiting rules of 45 days, or 30 for referrals; portal statuses are not replies; direct and referral
  applications analysed separately; estimated dates introduced.
- 26 Oct: a fact supplied later overwrites its placeholder instead of logging a new status.
- 4 Nov: the postings log moved into shared storage, where every assistant can reach it.
