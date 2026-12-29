---
name: gmail-sync
description: Update the job tracker from the owner's Gmail job-applications label, or from news the owner reports ("I applied to X", "Y rejected me"). Use when the owner says sync, check my email, update the tracker, or reports an application, reply, interview or rejection.
---

# Gmail sync

Read `AGENTS.md` sections 1 to 4 first if you have not in this conversation. Gmail is **read-only**:
- **Gmail plugin CLI (Antigravity default):** use only `gmail readonly` subcommands (`labels`, `get-label`,
  `threads`, `stream thread`, `get-thread`). Never run any `gmail mutate` command.
- **Gmail MCP server (alternative):** use only `search_threads`, `get_thread` and `list_labels`.

## 1. Start the run

```
python3 -m tracker sync begin data
```

It refuses if the folder is not the data repository, has leftover changes, or another run holds the lock. Fix
what it names (AGENTS.md section 10) before anything else. Read `data/meta/profile.json` (`gmail_label`,
`utc_offset_hours`) and `data/meta/gmail-ledger.json` (`last_sweep`, `last_full_sweep`).

## 2. List the label

Decide the kind of listing:
- **Quick** (the usual): only threads with recent activity. N = days since `last_sweep` + 1.
- **Full**: every thread in the label. Do one when `last_full_sweep` is more than 30 days old, when the owner asks,
  or when something looks wrong.

Build `inbox/seen.txt` (create `inbox/` if needed) with one line per thread:

```
<thread id> <messageCount> <YYYY-MM-DD>
```

The date is the earliest message date in the thread, converted to the owner's time zone (`utc_offset_hours`; Gmail
timestamps come in UTC).

**Using the Gmail plugin CLI (`gmail readonly`):**
1. Find the label's ID and exact `threadsTotal` (needed to size `--max` and verify a full listing):
   - `gmail readonly labels --json` (find the entry matching `gmail_label`)
   - `gmail readonly get-label <label_id> --json` (read `threadsTotal`)
2. List thread IDs with `gmail readonly threads "<query>" --max <N> --json`, where `<query>` is `label:<label>`
   (`gmail_label` in lowercase with spaces and `/` replaced by `-`, e.g. `label:job-applications`; quick listings
   add ` newer_than:Nd`). For a full listing, pass `--max` larger than `threadsTotal` (there is no `--page-token`
   flag on `threads`) and check that the returned count matches `threadsTotal`.
3. Because `gmail readonly threads` returns only thread IDs (no message counts or dates), fetch minimal metadata
   for those IDs in one concurrent batch:
   - Write `{"id":"<thread_id>"}` lines to a scratch JSONL file in `inbox/`, then run:
     `gmail readonly stream thread -i inbox/threads.jsonl -o inbox/meta.jsonl -c 25 --format minimal --json`
   - Convert each line into `<id> <len(messages)> <earliest YYYY-MM-DD in owner's time zone from internalDate>` in
     `inbox/seen.txt`, then delete the scratch `.jsonl` files afterwards.

**Using the Gmail MCP server (if configured instead):**
Call `search_threads` with `query` (`label:<label>`, adding ` newer_than:Nd` for quick listings),
`view`: `THREAD_VIEW_METADATA_ONLY`, and `pageSize`: 50 (repeating with `pageToken` until `nextPageToken` is
absent). For a full listing, check the line count against the label's thread total from `list_labels`.

## 3. Compare with the ledger

```
python3 -m tracker sweep data inbox/seen.txt            # full listing
python3 -m tracker sweep data inbox/seen.txt --partial  # quick listing
```

It never reads mail. It prints one section per kind of change. Act only on what it flags:

- **NEW**: a thread you have not read. Read it with `gmail readonly get-thread <thread_id>` (or MCP `get_thread`
  with `messageFormat: PLAIN_TEXT`), and:
  - an application receipt -> create the role record (AGENTS.md section 4) with `src: ["gmail"]`, the date and
    time from the message's own `date` in the owner's time zone;
  - a reply, interview invitation or rejection for a known application -> update that record;
  - not about an application (a newsletter, a job alert, "similar jobs") -> nothing to record.
  Then add the thread to `threads` in `data/meta/gmail-ledger.json`:
  `"<thread id>": {"d": "<date>", "in_label": true, "map": ["<batch of the record(s)>"], "n": <messageCount>}`.
  Use `"map": []` for a thread that is not an application.
- **GREW**: new messages in a known thread. Read the thread (`gmail readonly get-thread <thread_id>` or MCP
  `get_thread`), inspect the new messages only, and update the record(s) in its `map`. Something the owner already
  told you is not logged twice.
- **SHRANK / MISSING / LABELLED NOW**: report to the owner; MISSING usually means the label was removed by mistake.
- **UNMAPPED / DANGLING**: a record with no thread, or a thread pointing at a record that no longer exists. Fix the
  `map` (or `src`, if the record really came from the owner).

Reading rules:
- Record facts in your own words. Never copy text, links, phone numbers or the owner's answers to screening forms.
- One application can send several emails (job board receipt, then the company's own system): one record, several
  ledger threads. One thread can hold two different jobs: two records, both batches in `map`.
- "Application viewed", "under review" and similar platform notices are not replies: at most a few words in `note`.
- Job board rejection emails often append a generic "feedback" block (screening answers, salary). That is not a
  reason: record only that the employer declined.
- Many flagged threads: work through them in date order and keep going; say how many are left if you stop.

Run `sweep` again until it prints `OK clean`, then record the counts and the date:

```
python3 -m tracker sweep data inbox/seen.txt --apply yes      # add --partial for a quick listing
```

## 4. Leads and outdated postings

```
python3 -m tracker plan data --apply yes         # links leads and postings to the applications just added
python3 -m tracker staleness data --apply yes    # light outdated-postings check, no web calls
```

Show the owner every `ASK` line `plan` prints; never resolve one by guessing. For an `ASK posting` line, write their
answer on that posting: yes = `tracker_id` (the application's id), `"decision": "apply"` and `decision_date` (the day
they applied); no = add the application's id to the posting's `distinct_from` list, so it is not asked again. If `staleness` prints WARNING, it applies
nothing (it prints `NOT APPLIED`): tell the owner, and use `--force yes` only when they say so.

## 5. Finish

```
python3 -m tracker sync finish data -m "Gmail sweep: 3 new applications, 1 interview, 2 rejections"
```

It recounts, validates, rebuilds `data/reports/`, checks the reports match the data, commits once and pushes. If it
refuses, fix what it names and run it again. If you cannot finish, `python3 -m tracker sync abort data` discards
this run's changes (it never touches earlier commits). Delete `inbox/seen.txt` (and any scratch `inbox/*.jsonl`
files) afterwards.

## 6. Tell the owner

Briefly, in plain words:
- what changed: new applications, replies, interviews, rejections (`python3 -m tracker summary data` for totals);
- the In talks roles and their next step;
- the next three Going cold deadlines (`data/reports/brief.md`, "In progress");
- any question from `plan`, and anything you could not do.

## News from the owner instead of email

"I applied to X", "Y called me", "Z rejected me": steps 1, 4 and 5 only. Add `user` to `src`. If they give no date,
ask for it (an approximate date gets `"precision": {"applied": "approx"}`).
