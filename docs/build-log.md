# Build log

Highlights from building the original tracker, newest first. Each entry: what changed, and what it taught.

- **One matching rule was doing two jobs.** The rule that decides whether two titles are the same job was made generous
  on purpose: it warns about duplicates, where a false alarm costs one look. Automatic linking reused it, and there a
  false match records an application the owner never sent. Linking now has its own strict rule, checked by removing
  the known links from real records and seeing which ones it found again: no wrong link, and the rest left for the
  owner. Learning: how sure a match has to be depends on what happens when it is wrong.
- **Bugs found by the agent that uses it.** The second owner's agent ran its first syncs and search rounds, then
  logged what went wrong in its own data repository, each entry with a cause and a suggested fix. Five were code
  bugs: round ids with a number and a source (`2026-12-16-1-reco`) all landed under one source; links in the
  postings log did nothing inside Antigravity, whose frame opens no link by itself (the view now asks the host to
  open it, and copies it if the host refuses); the view carried the first owner's group descriptions and assistant
  name (both now come from `meta/profile.json`); the panel title; and postings applied to later stayed "Not
  applied" until linked by hand (`plan` now links them, with the same certainty rule as leads). A sixth showed in
  the history: each sync came with a second commit that changed only a timestamp, because a run that changed
  nothing still committed. Learning: an agent that writes clear bug reports is a tester you did not have to hire.
- **The blank view was the wrong Antigravity.** The dashboard still showed a white panel after every fix to the
  page. The cause was the host: the Antigravity opened from inside the Gemini Mac app does not load an MCP App view,
  and the standalone Antigravity app loads the same plugin at once. The setup guide now says to use the standalone
  app, and the panel check comes after that. Learning: rule out the host before changing the page.
- **A blank view inside Antigravity.** The dashboard opened in a browser but showed an empty white panel in
  Antigravity. The page's handshake named itself with the wrong field (`clientInfo` instead of `appInfo`), so a
  strict host refused it and the page waited forever for data. The bridge now follows the MCP Apps types, sends
  `ui/notifications/initialized`, and shows a plain notice instead of a blank page if the host refuses or stays
  silent. A test replays the handshake against a strict host. A minimal test page also stayed white, so the guide now
  installs the view as a plugin rather than a bare server entry. Learning: a page that waits silently hides the
  error; always show one.

- **Search rounds that survive a new conversation.** The search method that grew up in one long chat (alert emails
  read in increments, years read sharply, ghost postings dropped, the boards' suggestions kept apart from the
  agent's own finds) became a skill plus a small ledger. Each round now ends in a commit: its rows, a readable
  record and the ledger, so a second assistant can follow the search from the repository. The agent tries each job
  site before relying on it and writes down what worked. Learning: rules that live only in a conversation are lost
  when it is compacted; put them in files.

- **The dashboard, everywhere.** The original dashboard ran inside its chat host and talked to a hosted
  database. A bridge now gives the same page the same interface from local files, over MCP inside Antigravity or
  over a local web server, and each edit is a full validated sync of its own. Testing it surfaced a report check
  that compared the data with the status file it was about to replace. Learning: keep the page and move the
  plumbing, and the second user gets the first user's app.
- **Portable version (this repository).** The tool moved from a hosted document database to plain files in git so
  a second person can run their own search on their own machine with a different AI agent, while a third reader
  stays informed. Personal settings moved from code to a profile; the git transaction and its refusals were added;
  porting surfaced and fixed a summary line that listed companies by stored stage while counting by computed status.
  Learning: separating "whose search" from "how searching works" is what made the tool reusable.
- **Postings markers.** The owner can mark postings they did not apply to as not a fit, not now or gone, and no
  assistant suggests them again. Learning: put the edit control where the read-only label was, so the place you look
  is the place you change it.
- **Outdated-postings check.** Researched before coding: which sources to trust and how to score a tagger without
  grading it by its own inputs. *Likely* needs direct proof; warning signs alone only reach *Potentially*. A week
  later about one in five untagged postings had closed, so no tag is not a promise. Learning: say what a signal
  cannot tell you.
- **One vocabulary.** Reports adopted the dashboard's words (In talks, Hiring closed), and the lead matcher learned
  that a bracketed focus can make two jobs with the same title different. Storage limits arrived quietly; the fix
  was to split files by who uses them.
- **Shared postings log.** The log moved from one laptop into shared storage. Learning: shared state must live where
  every assistant can reach it.
- **Waiting rules revised.** 45 days of silence, or 30 for referrals; portal statuses are not replies; estimated
  dates introduced and kept out of timing. Learning: a single mixed rate hid how differently referrals behave.
- **Two-way sync.** Leads are pulled from research conversations; "posting closed" and the 30-day clock after a
  reply arrive; the end-to-end test runs both orders.
- **One record per application.** The starting point: a migration from a single list to one record per role, with
  analysis fields (channel, company type, referral kind) and a CSV export.
