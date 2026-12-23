# Numbers and charts

The page exists to answer questions honestly: who replied, what is going cold, what is working. These rules keep a
number from saying more than it knows.

**N1 · Every count shows its base.** "14 of 154 applications ever reached a conversation (9%)", not "9%" alone.
People reason more accurately with plain counts than with percentages on their own (Gigerenzer on risk
communication), and two of three outside readers worked out the percentage wrong when only counts were given, so
both are shown. *v23, 7 Nov.*

**N2 · Every rate uses one base, and says which.** All applications minus those whose hiring closed (the company
ended the role, so no reply was possible). Readers stumbled when two rates side by side used different bases. *v24.*

**N3 · Work out anything that depends on today; store only facts.** Records hold dates (applied on, replied on).
Status, age and countdowns are computed for the day the page is opened, by the owner's rules, so nothing goes stale
between syncs. *Core rule.*

**N4 · Show only what changes a decision.** "212 days silent" in the table helped neither reading nor analysis, so a
silent role just reads "No reply". Tables show dates without times; the times stay in the data. *v5; v13.*

**N5 · Direct and referral applications are always shown apart.** A single mixed reply rate hid how differently
referrals behave. *19 Oct.*

**N6 · Estimated dates are labelled "est." and left out of every timing figure.** They still count as replies, so
the reply rate stays right while the median days to a reply is not skewed by a guess. *19 Oct; v21.*

**N7 · A portal status is not a reply.** "In review" or "Ended" on a job site is a note, never a response from the
company. *19 Oct.*

**N8 · Follow each month's applications forward.** The monthly table groups applications by the month they were
sent and shows what has happened to that group since: replies, interviews, where each stands now. Each rate is out
of that month's applications. *v6, 6 Oct.*

**N9 · An honest time axis.** Weeks run Monday to Sunday and belong to the month that holds their Thursday, so a week
across two months is counted once. Weeks are labelled by month and number ("Jul W4"). A week with nothing still gets
its slot, and a "Now" marker shows the current week. *v1 to v4.*

**N10 · A bar carries its number when the bar is wide enough to hold it.** A reader should not have to hover to read
a bar. Numbers show on bars 8 px wide or more; on a phone at the "Fit" zoom the bars are narrower, so the numbers
drop out and a tap on the week gives them. *v30.*

**N11 · Compare with length and position, not area or colour.** People judge length and position more accurately
than area or shade (Cleveland and McGill; Heer and Bostock), so comparisons stay as bars. *v23.*

**N12 · Stack order puts closures between red and green.** In the weekly chart rejections sit at the bottom,
closures (violet) in the middle and replies on top. That keeps red and green apart only in weeks that had a closure;
in most weeks there is none, so red and green touch, and the two are almost the same lightness (1.07:1), which a
red-green colour-blind reader can hardly tell apart. Order alone is not enough. *v5 to v7; gap found in the v30
design review.*

**N13 · Zoom widens bars, never text.** Labels and numbers keep their size at any zoom. "Fit" shows the whole period,
"+" makes bars wider and "−" narrower, and each button is disabled at its limit. An early version had these
backwards. *v4.*

**N14 · Crowded labels thin out from the newest end.** When a week is narrower than its date label (about 48 px),
every other date shows, counted back from this week so the newest date always shows. *v30.*

**N15 · Numbers line up.** Right-aligned, with tabular figures; a count and its percentage sit in fixed sub-columns,
so digits line up down the column. Checked on a computer and a phone. *v7.*

**N16 · Say what a signal cannot tell you.** An outdated tag on a posting is *Likely* only on direct proof (shown
closed, its closing date passed, older than the job board lets an ad run), and *Potentially* only when warning signs
add up. A later check found that postings with no tag had closed too, so the page never implies that "no tag" means
"still open". *v25, 15 Nov.*

**N17 · Say what is missing.** "155 applications · 1 without a date is not on the chart", rather than a chart total
that silently disagrees with the tile above it. *v7.*

**N18 · Unknown stays unknown.** A missing job title shows as unknown and is never guessed. A fact supplied later
replaces its placeholder, so the history holds real steps, not corrections. *26 Oct.*
