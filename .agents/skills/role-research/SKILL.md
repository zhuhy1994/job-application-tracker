---
name: role-research
description: Save what the owner learned about a specific job, recruiter or company as a lead in the tracker. Use at the end of any conversation about a particular role (a posting the owner pasted, a recruiter approach, a referral, a company contacting them), or when the owner says save this, remember this role, or add it to the tracker.
---

# Role research: saving leads

A **lead** is a role the owner brought into the conversation or acted on. Roles you suggested as alternatives are
not leads unless the owner asked to pursue one. A lead never counts as an application.

## Before advising on a role

```
python3 -m tracker lead data "Company" "Role title"
```

`SKIP` means the same role (same company, same title by meaning) was already applied to. `CAUTION` lists what
else happened there: a rejection in the last 30 days (with the date the flag clears), 4+ roles already sent, a
company that never answered. `NEW` means no earlier application there. Also read the company's line
in the "Lead-check digest" of `data/reports/brief.md`. Say what you found before recommending anything.

## Saving the leads

1. Write `inbox/leads-<YYYY-MM-DD>-<short-topic>.json`. One object for this conversation:

```json
[{"chat": {"url": "conversation/<YYYY-MM-DD>-<short-topic>", "title": "<conversation title>",
           "updated_at": "<now, ISO 8601 with time zone>"},
  "kind": "lead",
  "leads": [{"company": "Acme Labs", "role": "Operations Analyst", "source": "posting",
             "link": "<posting URL the owner gave>", "tier": "2", "track": "operations",
             "requirements": "3+ years in operations; SQL", "process": "two interviews",
             "pay": [{"d": "2026-12-04", "text": "Posted range 4,500 to 5,500 a month", "basis": "posted", "verified": true}],
             "cv_notes": ["Lead with the vendor onboarding project"],
             "open_questions": ["Is the role hybrid?"],
             "note": "Owner liked the team; wants to apply after updating the CV."}]}]
```

   Keep the same `url` every time you save from this conversation, and a newer `updated_at` each time: the tool
   then updates the same leads instead of adding new ones.

2. Check, then apply:

```
python3 -m tracker sync begin data
python3 -m tracker plan data inbox/leads-<...>.json            # dry run: read every line
python3 -m tracker plan data inbox/leads-<...>.json --apply yes
python3 -m tracker sync finish data -m "Leads: <company> <role>"
```

   Show the owner every `ASK` line and wait for their answer; never resolve one by guessing.

## Field rules

- **Leave out what you do not know.** Never send an empty or null field to clear a value.
- `source`: `posting`, `recruiter`, `referral` (including a referral link) or `company` (the company approached them).
- `company` / `client`: the employer. When an agency hides the employer, `company` is the agency and `client` is
  `unknown`; when the recruiter names it only verbally, the employer with `client: "recruiter_said"`; once it is in
  writing, `named`. Put the agency and recruiter in `via`.
- `role`: the posting title. Leave it out when unknown.
- `stage`: `talking` only when the owner is in contact before applying; otherwise leave it out.
- `tier` and `priority_group`: `"1"`, `"2"` or `"3"`, your latest verdict in this conversation (explain in
  `tier_note`). `track`: as in AGENTS.md section 4.
- `pay`: one entry per figure, with `d`, `text`, `basis` (`posted`, `recruiter`, `owner`, `secondary`) and
  `verified`. `verified` is true only for a posted range, a figure the recruiter or the owner stated, or a named
  source; the tool holds back unverified figures and asks.
- `decision`: only the owner's own words ("I'll apply" = `apply`, "skip it" = `skip`, "hold" = `hold`), with
  `"decision_stated": true` and `decision_date`. Your recommendation is never a decision.
- `cv_notes` and `pay` accumulate across conversations; `open_questions` is replaced by the newest list.
- Never record ID numbers, account details or personal facts outside the job search.

A conversation about the job search with no specific role (CV formatting, strategy) can be recorded as
`"kind": "none", "leads": []` so it is not considered again.

When the owner says two leads are the same role:
`python3 -m tracker supersede-lead data KEEP_ID DROP_ID` (inside `sync begin` / `sync finish`).
