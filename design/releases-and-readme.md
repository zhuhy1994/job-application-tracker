# Release notes, the README and other writing

The same reader test applies to everything written about the tracker: a recruiter, a hiring manager or another
developer should follow it in plain English, quickly.

**P1 · Release notes open with the change a user would notice.** One or two lines on the biggest change, in bold,
then the smaller fixes underneath for anyone who wants the detail. Dated and versioned. A first line that says
"refactor" tells a reader nothing. *v30, 20 Dec.*

**P2 · Group small steps that served one purpose.** "v21 to v22: the postings log" instead of one entry per tiny
release. Big changes get an entry of their own. *v30.*

**P3 · Keep the real version line.** The public releases continue the private dashboard's numbering (v1 to v26),
instead of starting again at 1.0, so the history stays honest. *v27 onward.*

**P4 · A build-log entry is short and teaches something.** The date, what changed, why, and what it taught, in at
most three lines. Figures come from the tracker, never from memory. *From the first build log, Nov.*

**P5 · The README is built for a reader with one minute.** The problem in the job seeker's own words, what it does,
a live demo and pictures near the top, how it works, the design decisions, the tests. Long internal logs live in
`docs/` with a link. Pictures and a live demo speak faster than paragraphs. *v30.*

**P6 · A badge says what a stranger will see.** "90 tests (about 450 checks)", because a visitor who runs the test
command sees "Ran 90 tests" and would doubt a badge that said 450. *v30.*

**P7 · Explain tricky code in plain words where it lives.** A layout note at the top of the dashboard's script and a
plain sentence above every tricky function: the week numbering, the monthly table, paging, the tile panel. *v30.*

**P8 · Public by construction.** No real names, employers, email text, application counts or private links in the
repository. The demo is invented but believable (job titles worded like real listings, a realistic weekly rhythm),
its dates move to the day it is built, and anything a visitor changes stays in their own browser. *v30.*

**P9 · Every change to a method is recorded and timed.** The agent that runs the search records each change to its
own method with the date, time and time zone, why, what was checked and what to check next
([`AGENTS.md`](../AGENTS.md), section 12). These design notes follow the same idea: each rule names where it came
from.
