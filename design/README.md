# Design notes

How the tracker's dashboard looks, reads and behaves, and why. These rules were set over 30 releases, one design
round at a time: the designer used the page, named what was wrong, asked for current guidance to be looked up
(Apple's Human Interface Guidelines, Material 3, WCAG, research on how people read numbers), and every change was
tested before it shipped. Each rule on this page says where it came from, so it can be checked or argued with.

## The one-minute version

1. **Phone first.** Every list pages at the same number of rows (5 on a phone, 8 on a wider screen), so a page fits one screen and the pager never moves. ([L3](#layout-and-the-phone))
2. **A number always shows its base.** "16 of 154", not "10%" on its own. ([N1](#numbers-and-charts))
3. **Status is worked out from dates, never typed in.** Nothing goes stale between syncs. ([N3](#numbers-and-charts))
4. **Each colour has one job.** Status colours mean status and nothing else; blue means "you can press this". ([C1](#colour-and-type))
5. **Feedback appears where the tap happened**, not 4,000 pixels further down the page. ([I3](#interaction))
6. **The place you read a label is the place you change it.** ([I8](#interaction))
7. **Define a term where it appears**, never in a run-on footnote. ([W7](#words-and-labels))
8. **Show a reason, never a blank screen.** ([I19](#interaction))
9. **Strangers read the page before the wording ships**, and every reading is checked against the data. ([R6](#how-each-round-was-reviewed-and-tested))
10. **Release notes open with the change a user would notice.** ([P1](#release-notes-the-readme-and-other-writing))

## Three design stories

How three of the rules came about: the problem, what people saw, the change, and the rule it became. Each picture is
the page as it is today, on a phone, with the demo's made-up data.

### The tap that seemed to do nothing

<img src="../docs/screenshots/dashboard-case-tile-tap-mobile.png" width="300" align="right" alt="On a phone, the Unlikely tile is pressed, and right under the tiles a line says All applications shows only Unlikely (85), with View list and Show all buttons.">

**The problem.** Each status tile at the top of the dashboard is also a filter: tap *Unlikely* and the list of all
applications shows only those. On a computer the list is in view. On a phone it sits about 4,000 px further down the
page, so after the tap nothing on the screen changed.

**What people saw.** In the v24 review round, three reviewers with no part in building the page (a dashboard
designer, a human-computer interaction researcher and an everyday phone user) each tapped a tile on a phone. All
three thought the tap had done nothing.

**The change.** A line now appears directly under the tiles, where the finger just was: "All applications shows only
Unlikely (85)", with *View list ↓* to jump to the list and *Show all* to undo. Screen readers announce the same
sentence, and the tile stays highlighted, so the filter shows in both places.

**The rule it became.** [I3](#interaction): feedback appears where the tap happened. It now holds for the whole page:
a result shows up next to the thing you touched.

<br clear="right">

### One red with three meanings

<img src="../docs/screenshots/dashboard-case-colours-mobile.png" width="300" align="right" alt="The weekly activity chart on a phone: dark blue bars for applications sent, and beside them green for replies or interviews, red for rejections and violet for hiring closed.">

**The problem.** In the early charts, one red stood for a reply, for a rejection and for every bar of the reply-speed
chart. A red bar could be good news or bad news, so the chart said nothing at a glance.

**What people saw.** With red on both good and bad news, the charts said nothing, which the v5 to v7 rounds fixed.
A colour-blindness check in v4 had already found amber and red hard to tell apart.

**The change.** Each colour got one job. Green, blue, grey, red and violet mean the five statuses and nothing else;
dark blue (ultramarine) is what you sent; amber means act soon; accent blue means you can press this; a slate ramp
shows how fast a reply came. Hiring closed moved from amber to violet. Everything else is neutral.

**The rule it became.** [C1](#colour-and-type): each colour has one job, with [C2](#colour-and-type): check every
pair for colour blindness. In v31 amber was tightened to mean 7 days or fewer left, in every list.

<br clear="right">

### The page split we undid

<img src="../docs/screenshots/dashboard-case-pages-mobile.png" width="300" align="right" alt="The Going cold list on a phone, on its last page: four roles, then empty space, and the Previous and Next buttons in the same place as on the full pages, reading 16 to 19 of 19, end.">

**The problem.** Lists page at a fixed number of rows. In v15, to make pages look even, a list of 13 was split into
pages of 7 and 6.

**What people saw.** In the v23 review round, readers saw the gap where row 8 should have been and took it for a
missing item.

**The change.** Pages are filled in order, and the last page holds what is left: 13 rows became 8 + 5. Every
page keeps the same height, so the Previous and Next buttons never move. Since v31 a phone shows 5 rows a page, so
19 roles read 5 + 5 + 5 + 4.

**The rule it became.** [L6](#layout-and-the-phone): fill each page; do not balance them. It reverses an earlier
choice, on evidence, which is how a rule here is meant to change.

<br clear="right">

## Contents

| Section | Rules | What it covers |
|---|---|---|
| [Three design stories](#three-design-stories) | I3, C1, L6 | how three rules came about, each with a phone picture |
| [Layout and the phone](#layout-and-the-phone) | L1 to L15 | screen widths, paging, grouping, where controls sit |
| [Words and labels](#words-and-labels) | W1 to W16 | status names, one vocabulary, sentences instead of codes, empty states |
| [Numbers and charts](#numbers-and-charts) | N1 to N19 | bases, rates, the weekly chart, the monthly table, honest gaps |
| [Colour and type](#colour-and-type) | C1 to C10 | colour roles, colour blindness, dark mode, shapes, the type scale |
| [Interaction](#interaction) | I1 to I19 | hover and tap, filters, search, editing, saving, failure states |
| [Accessibility](#accessibility) | A1 to A11 | contrast, touch targets, focus, screen readers, reduced motion |
| [How each round was reviewed and tested](#how-each-round-was-reviewed-and-tested) | R1 to R15 | how each round was researched, tested and reviewed |
| [Release notes, the README and other writing](#release-notes-the-readme-and-other-writing) | P1 to P9 | release notes, the build log, the README, code comments, privacy |
| [Rule index](#rule-index) | all 114 | every rule ID on one line, with a link to its section |
| [`agent-skills.md`](agent-skills.md) | | the skills, guides and tools in this repository that AI agents can use (a separate page) |

Each rule is one line in bold, then why it exists, then where it came from (`v24` is release 24 in
[`CHANGELOG.md`](../CHANGELOG.md); v1 to v26 were the private dashboard before this repository existed).

## Using these notes with your own AI

The notes are plain Markdown, written so an AI agent can follow them as well as a person. To use them on your own
dashboard or app, point your agent at this file and give it a line like:

> Read `design/README.md`, then the section for the part you are changing. Name the rule IDs your plan follows. Where a
> rule does not fit this product, say so and why, instead of dropping it quietly.

Three things to keep in mind:

- **The rules are tested, not universal.** They were measured on one dashboard that is read mostly on phones and
  inside an AI tool's side panel. Numbers like "8 rows" came from that layout; measure your own.
- **Guidance changes.** Where a rule cites outside guidance, re-read the current version before relying on it.
- **Each rule has a reason.** If the reason does not hold for you, the rule does not either.

The [`design-review`](../.agents/skills/design-review/SKILL.md) skill turns these steps into a checklist an agent can
follow. It and the skills that do the tracker's own work (Gmail sync, saving research, search rounds) are listed in
[`agent-skills.md`](agent-skills.md).

## Layout and the phone

The dashboard is read more on a phone than anywhere else, often inside an AI tool's narrow side panel. Every layout
rule starts from that screen and widens from there.

**L1 · Design for 320 px first, and check up to 1600 px.** The first version had no viewport setting, so a phone
drew it at desktop width and shrank it. Every round since is checked at widths from 320 to 1600 px, light and
dark, with no sideways scrolling of the page. *v3, 5 Oct.*

**L2 · Below 1100 px, table rows become small cards.** Company and status on top, then the role, then the dates,
then the tags. A wide table squeezed onto a phone either scrolls sideways or wraps every cell. *v3.*

**L3 · Short lists page at 5 rows on a phone and 8 on a wider screen, and every list uses the same number.** Newly
applied, Going cold, Leads and the postings log all page alike, so the lists read as one family and the pager never
moves. The 8 was measured at v22, when 8 rows fit one phone screen (about 750 px) and 10 did not. Phone rows later
grew to 132 px, so 8 rows took about 1,056 px, more than a 844 px screen; measured again at v31, a page of 5 and its
pager take 716 px, so one page fits one screen again. Above 640 px the 8 stays. *v22, 6 Nov; v31.*

**L4 · Use pages, not "Show more".** "Show more" stacks rows onto a list that keeps growing; pages swap a block of
fixed size, so the Previous and Next buttons never move (Nielsen Norman Group on alternatives to endless scrolling).
The designer's own test: "at least flipping maintains the same height". *v14, 10 Oct.*

**L5 · Every page of a list is the same height.** Rows have a fixed height and a short last page keeps its empty
slots. An early version set a minimum height on a two-column grid, and the browser stretched the last page's few
rows to fill it. *v15, 11 Oct.*

**L6 · Fill each page; do not balance them.** Splitting 13 rows into 7 and 6 left a gap where row 8 should be, and
readers took it for a missing item. Pages are now 8 + 5. This reverses an earlier choice (v15), on evidence.
*v23, 7 Nov.*

**L7 · Group long lists by month, newest open.** All applications groups by month with the newest open. The postings
log nests each month's search rounds inside the month (an accordion inside an accordion), so the log does not grow
into one endless list. *v5, 5 Oct; v26, 1 Dec.*

**L8 · Controls that act on everything sit above everything; controls for one group sit at the top of that group,
in the same right-hand spot.** Never put a button inside the header of an accordion: a tap meant for the button opens
or closes the section instead, and screen readers announce it badly. *v26.*

**L9 · The chart gets the full width.** The three small breakdown cards sit in one row under it and stack on
narrow screens, instead of squeezing the chart from the side. *v3.*

**L10 · Details open under their own row.** A tile's details panel opens under the last tile of the row it belongs
to, across the full width, so it never splits a row of tiles on a narrow screen. *v24, 7 Nov.*

**L11 · One tag per cell.** A cell holding both "Referral" and a track tag wrapped onto two lines at some widths.
Referral got its own column; checked across every tag in all three table views at 11 widths, none wraps. *v3.*

**L12 · Cut long text on purpose.** A role name takes 1 line on a computer and up to 2 on a phone, then ends in
"…". The full text is in the tooltip and one tap away in All applications. *v15.*

**L13 · Measure the page in screens.** Page length on a phone, counted in screen heights with the lists open, is
checked each round. Folding the Key into cards and opening only the newest month took the phone page from about 20
screens to under 15. *v14 to v15; v23.*

**L14 · A long open list is easy to leave.** Its controls stay pinned at the top while you scroll, and after a jump
down the page a floating "Back" chip returns you to where you were, clear of the phone's home bar. *v7, 6 Oct; the Back chip came later.*

**L15 · On a phone, the first screen shows the work, not only the totals.** Six tiles two across, each with its
sentence, filled the whole first screen, so the In progress list started on screen two. Under 640 px the tiles are
three across with their label and number only; each tile's sentence opens first in its Details panel and stays in
its spoken label. The first In talks card now starts about 725 px down a 844 px screen. *v31.*

## Words and labels

The test for every label: would a stranger read it right without opening the Key? Three readers with no prior
knowledge were asked to explain the page in their own words (v23); the labels all three misread were the ones
changed first.

**W1 · Name each status in plain words.** In talks, Alive (New, then Going cold), Unlikely, Rejected, Hiring
closed. "Active" and "Alive" read as the same word to all three readers, so Active became "In talks"; "Closed"
became "Hiring closed". *v24, 7 Nov.*

**W2 · One vocabulary everywhere.** The page, the reports, the CSV exports and the notes other AI assistants read
all use the same words. A report that still said "Active" while the page said "In talks" made assistants give the
owner two names for one thing. *v24 to v25.*

**W3 · Different things get different words.** *Posting closed*: the job ad expired and nobody replied, so it counts
as Unlikely. *Hiring closed*: the company said the role was paused or cancelled. One word for both hid which side
ended it. *v21, 6 Nov.*

**W4 · Rows read as sentences, not codes.** "9 days left · Unlikely from 14 Mar", with "Applied 2 Feb · 30 days
since applying" under it, instead of "applied 2 Feb · 30d · cold 14 Mar (9d left)". The designer knew what the
codes meant; nobody else would. *v4, 5 Oct.*

**W5 · One phrase per meaning.** The day a role turns Unlikely is "Unlikely from DATE" in every list, the Key and the
table, where it used to be "Goes cold" in some places and "Unlikely from" in others. *v15, 11 Oct.*

**W6 · Say what happened.** A rejection reads "Rejected 21 Oct", not "Replied 21 Oct". A role that went silent after
an interview reads "Went quiet · after an interview", not "No reply". *v24; v30.*

**W7 · Define a term where it appears.** Short definitions sit under the chart, each opening with its bold keyword
("**Week**: Monday to Sunday…"). The old run-on footnotes went unread. The Key became short cards that open on
demand, using the page's native disclosure element so Find in page still reaches the text. *v4; v23.*

**W8 · Lead with the finding.** A card's subtitle states what it shows ("busiest week: 9 sent"), and a key figure such
as the median days to a reply is shown as a large number. A reader who stops at the subtitle still learns something.
*v4.*

**W9 · Explain a counting rule once, and make it stand out.** "A reply that arrived in a later month still counts in
the month you applied" sits in a highlighted bar above the monthly table. Each figure is defined once, in its column
header or the Key, never twice in two places. *v6 to v7, 6 Oct.*

**W10 · Do not make the reader reconcile two near-identical rows.** "Replies received" (by the month a reply
arrived) and "Replied to" (by the month you applied) sat one above the other with different numbers. The designer
asked what an analyst would want to read and to study later; the answer was one table that follows each month's
applications forward. *v6.*

**W11 · Instructions are not definitions.** "Hover, tap or use the arrow keys" sits on its own line under the chart,
apart from the definitions of the terms. *v6.*

**W12 · Spell out words.** "days", not "d"; no shorthand that only the builder reads. *v4.*

**W13 · Name the source.** Leads say "Roles you researched with your assistant"; the postings log says which search
found each posting. The assistant's name comes from the owner's settings. *v22; v30.*

**W14 · Shared code names no product.** The view names the AI app it is running in, taken from the app's own
handshake, and the owner's own words come from their profile. A second owner's dashboard once showed the first
owner's group descriptions and assistant name. *v28 to v30, Dec.*

**W15 · Empty and filtered states say something useful.** "You haven't applied to any of them yet." A search that
finds nothing while a tile filter is on names the filter and offers "Search all statuses". *v24; v30.*

**W16 · Get the small words right.** "1 company", not "1 companies". *v24.*

## Numbers and charts

The page exists to answer questions honestly: who replied, what is going cold, what is working. These rules keep a
number from saying more than it knows.

**N1 · Every count shows its base.** "16 of 154 applications ever reached a conversation (10%)", not "10%" alone.
People reason more accurately with plain counts than with percentages on their own (Gigerenzer on risk
communication), and two of three outside readers worked out the percentage wrong when only counts were given, so
both are shown. *v23, 7 Nov.*

**N2 · Every rate uses one base, and says which.** All applications minus those whose hiring closed (the company
ended the role, so no reply was possible). Readers stumbled when two rates side by side used different bases. *v24.*

**N3 · Work out anything that depends on today; store only facts.** Records hold dates (applied on, replied on).
Status, age and countdowns are computed for the day the page is opened, by the owner's rules, so nothing goes stale
between syncs. A page left open works them out again when a new day begins where the owner lives. *Core rule; v32.*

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

**N12 · Stack order puts closures between red and green, and every segment is separated by a gap.** In the weekly
chart rejections sit at the bottom, closures (violet) in the middle and replies on top, and each segment starts
1.5 px above the one below, so red and green never touch. The gap matters: the two are almost the same lightness
(1.07:1), which a red-green colour-blind reader can hardly tell apart, so order and the gap carry the difference.
*v5 to v7.*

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

**N19 · A countdown bar shows the days left, on one scale for the whole list.** The Going cold bar used to show how
much of each role's own window had passed, so a direct role and a referral both with 9 days left had bars of
different lengths (day 36 of 45, day 21 of 30). The bar is now the days left out of the longest window (31 days), so
equal days left look equal, and it shrinks as time runs out. The In talks bar works the same way over its last 15
days. *v31.*

## Colour and type

The colour and type rules are also written at the top of the dashboard's stylesheet
([`tracker/app/dashboard.html`](../tracker/app/dashboard.html)), where the colour tokens live, so the code and these
notes say the same thing.

**C1 · Each colour has one job.**

| Colour | Means | Nothing else uses it |
|---|---|---|
| green, blue, grey, red, violet | In talks, Alive, Unlikely, Rejected, Hiring closed | status only |
| ultramarine | what you sent: your own effort | the Sent bars |
| amber | act soon | a countdown with 7 days or fewer left, in every list |
| accent blue | you can press this | buttons, links, selected filters |
| slate ramp | how fast a reply came | the time-to-reply chart |

Everything else is neutral. When the same red stood for a reply, a rejection and every reply-speed bar, the chart
said nothing. Amber started at 14 days left in Going cold, nearly half its 31-day window and almost all of a
referral's, so it no longer meant "soon"; since v31 it starts at 7 days left in every list. *v5 to v7, 5 to 6 Oct;
v31.*

**C2 · Check every pair for colour blindness.** Hiring closed moved from amber to violet, because amber and red were
hard to tell apart in a colour-blindness check. *v4.*

**C3 · A tag that is not a status does not wear a status colour.** Referral was blue, close to Alive's blue, and read
as "good news" or "still going". It became a neutral outlined tag with a person icon. *v5.*

**C4 · Speed is a light-to-strong ramp.** Slower replies get stronger slate, so a fast reply and a slow one no longer
look the same. *v5.*

**C5 · Your own effort gets a strong colour of its own.** The Sent bars were a dull grey in light mode and a creamy
white in dark mode, too close to the reply-speed greys. They became a strong ultramarine, tested against every other
colour in both modes. *v6.*

**C6 · A new family of colours gets its own band, at one lightness.** The owner's three posting markers (Not a good
fit, Not applying now, Posting gone) use mulberry, teal and olive at the same lightness and chroma (OKLCH L 0.44,
C 0.11 for the text), chosen away from the status, sepia and slate families so they sit together evenly and are
never mistaken for a status. Each also has its own icon. *v26, 1 Dec.*

**C7 · Shape carries meaning as well as colour.** Status bubbles are round. Outdated tags are square: *Likely* is a
filled sepia chip, *Potentially* a dashed outline. The owner's markers have 8 px corners. Read-only chips have no
border, so they do not look like buttons. *v25; v26.*

**C8 · Dark mode is tuned, not inverted.** Every colour has its own dark value, and contrast is checked in both
modes. The designer works in dark mode, which is where the same-red problem in C1 was first seen. *v4; v5.*

**C9 · A quiet colour always has a label.** Unlikely's grey is deliberately faint, so it is never shown without its
word. *v4.*

**C10 · One typeface on an iOS-like scale, nothing under 12 px.** Inter, falling back to the system font (SF, Segoe,
Roboto). Sizes: 30 large title, 20 card title, 15 body, 14 subtitle, 13 footnote, 12 caption. No monospace for dates;
tabular figures do that job (N15). Taken from Apple's typography guidance when the page was redesigned. *v4.*

## Interaction

How the page answers a hover, a tap, a key press or an edit. The aim: every action gives a visible result, in the
place the reader is looking.

**I1 · Hover feedback is instant.** Waiting for a tooltip made the chart look empty ("almost thought that there's
nothing to understand"). Details now appear at once, and the whole height of a week's column is the hit area, so
moving across the gaps between bars keeps the week selected. The selected week is shaded and the others fade. On a
phone, a tap pins the week and a second tap closes it; on a keyboard, the arrow keys move between weeks. *v4, 5 Oct.*

**I2 · Every chart behaves the same way.** The status bars in the monthly table, the breakdown cards and the weekly
chart all answer hover and tap alike: the rest dims, and a tooltip gives the counts, the percentages and the names
in that segment. *v7, 6 Oct.*

**I3 · Feedback appears where the tap happened.** Tapping a status tile filters the table, which on a phone is about
4,000 px further down; all three reviewers thought the tap had done nothing. A line under the tiles now says what the
table shows, with "View list ↓" and "Show all", and screen readers announce it. *v24, 7 Nov.*

**I4 · Every filter has a visible way out.** A "Showing Alive ✕" chip clears it. *v4.*

**I5 · Clickable things look clickable, and the rest do not.** A posting you applied to has a pointer, a hover
highlight, a blue "Applied · status ›" tag and keyboard access, and opens that application. A posting you only saw
says "Seen only" and does not react. *v22, 6 Nov.*

**I6 · A tile's details open in a panel, not by squeezing more text in.** Squeezing made tiles 250 px tall on a
phone. The panel keeps every tile one height. Its control is a separate "Details" strip along the tile's bottom
edge, 44 px tall on a phone, so a near miss never filters the table by accident. Chosen after three reviewers
compared both versions. *v24.*

**I7 · Escape works where you are.** It closes the details panel only when focus is in the tiles; it used to close it
from anywhere and throw focus up the page. *v24.*

**I8 · The place you read a label is the place you change it.** The owner's status on a posting is set in the same
corner where "Not applied" is shown. It can be changed only under the Not applied filter and is read-only
everywhere else; postings already applied to never show it. *v26, 1 Dec.*

**I9 · Use the platform's own control.** Three states on every row would be crowded as buttons and impossible as a
switch, so the status is a native drop-down, which opens the phone's own picker with large taps. It shows a quiet
"Set status ▾" when empty and offers "Clear status" once set. *v26.*

**I10 · Save at once, and undo honestly.** A choice shows immediately. If the save fails, the choice is undone and a
short message says so. If an agent is syncing at that moment, the save is refused rather than written over its
work. *v26; v27.*

**I11 · Nothing jumps after an edit.** Rows keep their order when a status is set, and a drop-down that had focus has
it again after the list redraws. *v26.*

**I12 · Search finds the right row first.** Every word typed must match somewhere. A word that is the whole company
name ranks highest, then the start of the name, the start of a word in it, anywhere in it, then the same steps for
the role title. Matches are highlighted; a typo of 4 letters or more gets a "did you mean" from the companies and
titles in the data. "/" jumps to the search box and Escape clears it. Tested at 2,500 rows. *v6 to v7.*

**I13 · Filters, search and open sections work together.** Changing a filter goes back to page 1 and leaves open
sections open. A search opens every section with a match without changing what each section remembers. Tested with
every section open, and the hover highlight still works after a filter change. *v23; v26.*

**I14 · Sensible defaults.** Newest first in every table; the newest month open; a group of days opens all-open,
newest first, each time. *v2; v7.*

**I15 · Disclosure controls are big and obvious.** A 40 px chevron button that flips when open, a "Show list" /
"Hide list" label, and the whole header row tappable. *v3.*

**I16 · Bulk buttons tell the truth.** "Expand all" unless everything is already open, and the same wording at the
page level and the month level. *v24; v26.*

**I17 · Paging keeps your place.** Focus stays on the pager when you turn a page, the page you are on survives a live
data refresh, and "Next" scrolls the section's heading into view. *v15; v24.*

**I18 · A link always does something.** Inside an AI tool's panel, the frame opens no link by itself, so the view
asks the host app to open it and copies it if the host refuses. *v28, 16 Dec.*

**I19 · Never a silent blank.** If the host app refuses the view or does not answer within 10 seconds, the page shows
a plain notice instead of staying white, and a four-step test page names the step that failed. A page that waits
silently hides the error. *v28 to v29.*

## Accessibility

Checked in every design round, in light and dark mode and at phone width, with an automated audit plus a look by
eye. The targets follow WCAG 2.2 level AA unless a rule says more.

**A1 · Text contrast aims at 4.5:1 or more, in both modes.** The audit has caught real failures: amber text at
4.26:1 (v5) and a countdown label at 3.77:1 (v14), both fixed before release. One gap remains: in light mode the
lightest grey, used for 12 px captions such as the chart's dates, is 4.44:1 on white cards and 3.98:1 on the page
background. Dark mode passes. *Every round; gap found in the v30 design review.*

**A2 · Touch targets are 44 px on touch and narrow screens.** Buttons, pager controls, the tile details strip, the
status drop-down and the Key cards. Elsewhere every target is at least 24 px, WCAG 2.2's minimum. The drop-down
gets 44 px without making its row taller, by padding outside the row. *v5; v14; v26.*

**A3 · Every control shows a focus ring.** Buttons styled from scratch had lost their outline; the ring is restored
on all of them. Found by the accessibility check during the first stress test. *v7, 6 Oct.*

**A4 · Colour is never the only signal.** Status colours come with their word, the owner's markers with an icon, and
the outdated tags with a shape (C7, C9). *v4; v25; v26.*

**A5 · Changes are announced.** A tile filter, the selected chart week, the search result count and a saved or
failed status are each read out by screen readers through polite live regions. *v24; v26.*

**A6 · Hide things properly.** Text meant only for screen readers uses a visually hidden class. A date hidden by
making it transparent tripped the contrast check and was still read aloud. *v15.*

**A7 · Native elements first.** The Key uses the native disclosure element, so Find in page reaches its text; the
status is a native drop-down; buttons are buttons. Native controls come with keyboard and screen-reader behaviour
built in (web.dev guidance on searchable hidden content). *v23; v26.*

**A8 · Reduced motion is respected.** With the system setting on, transitions stop and scrolling jumps instead of
gliding. The screenshots are taken this way too (R11). *In place by v30.*

**A9 · Numbers are read the way they are seen.** A count and its percentage in separate columns used to be read as
one number ("73%" for "7, 3%"); they are now read as two. *v24.*

**A10 · The page declares its language** from the owner's settings, so a screen reader uses the right voice. It was
once fixed to one region's English. *v30.*

**A11 · Everything works from the keyboard.** Arrow keys, Home and End move through the chart's weeks; "/" jumps to
search; Escape clears it; Tab reaches every control in reading order. *v4; v6.*

## How each round was reviewed and tested

The rules in this folder came out of a repeated loop: the designer used the page and wrote down what was wrong,
the builder researched current guidance before changing anything, the change was tested on data shaped like the
real thing, and outsiders tried it before the wording was settled.

**R1 · Rules before code.** Every rule starts as the designer's own sentence ("a portal status is not a reply"),
becomes a setting or a function, then a test. *From the start.*

**R2 · Write the tests first, and watch them fail.** For the postings markers, the page tests were written before
the change and shown failing on the old page, then the change made them pass (366 page checks). *v26, 1 Dec.*

**R3 · Test on data shaped like real life.** Three bugs taught this:
- the live database handed the page read-only records, and local tests used editable ones, so a release that worked
  in tests showed every count as 0 (v5);
- test lists had identical short names and a full last page, so the uneven-page bug (L5) went unseen (v15);
- tests that hard-coded one past dataset failed for the wrong reasons, and a test that waited a fixed time failed at
  random; tests now work out the expected answer from the data and wait for the page to settle (v21).

**R4 · Break it on purpose.** Each fix is deliberately undone to confirm a test fails (a mutation check). For example,
letting the owner's own follow-ups restart the 30-day clock had to fail the clock tests. *v14 onward.*

**R5 · Stress test with synthetic volume.** Thousands of made-up rows over two years: full redraw, search and chart
scrubbing are timed, aiming at one frame per pointer move, and broken records must not crash the page. *v5; v7.*

**R6 · Strangers explain the page before the wording ships.** Three readers with no knowledge of the tracker and
different backgrounds (in one round: a hospital nurse manager, a logistics analyst reading in a second language,
a recruiter reading on a phone) put the page into their own words; the labels several of them misread were rewritten.
A second round used three expert reviewers for bugs: a dashboard UI designer, a human-computer interaction
researcher and an everyday phone user, reviewing the mobile browser page, not imagined native apps. *v23; v24.*

**R7 · Reviewers suggest; the data decides.** Every reading is checked against the actual values and the designer's
intent before anything changes, and the report says what was left alone and why (for example, a "bug" that came from
how the reviewer's test tool worked). *v23 onward.*

**R8 · Look up current primary guidance each round, and name it.** Sources the rounds used include Apple's Human
Interface Guidelines on typography, Apple's WWDC22 talk *Design an effective chart*, Material 3 guidance on tooltips,
Nielsen Norman Group on paging and progressive disclosure, web.dev, 18F on testing content, Gigerenzer on natural
frequencies, Cleveland and McGill on graphical perception, and WCAG. *v4 onward.*

**R9 · Check widths, modes and the real browser, and say what was not checked.** 320 to 1600 px, light and dark, in a
real browser engine. Reports say plainly when something was not seen on a real device or in the real host app. *v3
onward.*

**R10 · Rule out the host before changing the page.** A blank panel survived every fix to the page; the cause was the
wrong build of the host app, and the same plugin loaded at once in the right one. *v29, 17 Dec.*

**R11 · Screenshots come from the demo, the same way every time.** Made-up data only, a frozen clock, light mode,
reduced motion, 1440 × 900 at 2× and 390 × 844 at 3×, taken in CI by
[`demo/screenshots.mjs`](../demo/screenshots.mjs). A designer picks which views show the product best, and each
shot is checked by eye. *v30.*

**R12 · Real data stays private, even in testing.** Changes are compared on private copies of real data kept outside
the repository; only the made-up demo enters it. *v27 onward.*

**R13 · Test the agent guides too.** Google Antigravity cuts any rule file at 24,000 bytes, and an old guide lost its
last sections that way without any error. A test keeps every guide under the limit
([`tests/test_guides.py`](../tests/test_guides.py)). *v30.*

**R14 · Measure the real cost.** For a tracker run by AI assistants, the cost that grows is what each assistant has
to read. Documents are split by who reads them, and the read size is measured before and after. *v16 onward.*

**R15 · Keep a record of every round.** Each release has a dated entry in [`CHANGELOG.md`](../CHANGELOG.md) and a
lesson in [`docs/build-log.md`](../docs/build-log.md), so a later round builds on earlier checks instead of
repeating them.

## Release notes, the README and other writing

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

## Where the rules came from

| Release | Date (2026) | What the round was about |
|---|---|---|
| v1 to v3 | 5 Oct | first page; one-click views; responsive layout after the first look on a phone |
| v4 | 5 Oct | a full redesign against platform guidance: type scale, colour roles, instant hover, plain rows |
| v5 to v7 | 5 to 6 Oct | a 14-day grace period, colour fixes, month groups, search, the monthly table, a stress test |
| v12 to v15 | 9 to 11 Oct | the 30-day clock after a reply, paging instead of "show more", fixed row heights |
| v21 to v22 | 6 Nov | the postings log, shared components, 8 rows per page measured on a phone |
| v23 to v24 | 7 Nov | three readers with no prior knowledge, then three expert reviewers; tile details panel |
| v25 | 15 Nov | outdated-posting tags: new shapes and colours that do not look like status |
| v26 | 1 Dec | months holding searches, the owner's own markers, tests written before the code |
| v27 to v29 | 15 to 17 Dec | the same page in an AI tool's panel and a browser; failure notices instead of blank panels |
| v30 | 20 Dec | public launch: live demo, screenshots taken in CI, neutral wording for any AI tool |

## Known gaps

Things the rules point at that the page does not yet fully do:

- In light mode the lightest grey, used for small captions, is just under 4.5:1 contrast ([A1](#accessibility)).
- On a narrow phone, a long company name is cut short beside the status menu in the postings log.
- In a browser the page loads its typeface from Google Fonts; inside an AI tool's panel and on the live demo that
  link is removed and the system font is used, so the two look slightly different.
- The page reads its data through a small interface still named `window.claude.use('db')`, from the host it was
  first written for. It works everywhere, but the name suggests it needs Claude.
- Some controls are under 44 px on wide screens. They meet the 24 px minimum and grow to 44 px on narrow screens,
  but a large tablet held sideways gets the smaller size.

## Rule index

Every rule on one line, for finding an ID quickly. The section has the reason and the release it came from.

| ID | Rule | Section |
|---|---|---|
| L1 | Design for 320 px first, and check up to 1600 px | [Layout and the phone](#layout-and-the-phone) |
| L2 | Below 1100 px, table rows become small cards | [Layout and the phone](#layout-and-the-phone) |
| L3 | Short lists page at 5 rows on a phone and 8 on a wider screen, and every list uses the same number | [Layout and the phone](#layout-and-the-phone) |
| L4 | Use pages, not "Show more" | [Layout and the phone](#layout-and-the-phone) |
| L5 | Every page of a list is the same height | [Layout and the phone](#layout-and-the-phone) |
| L6 | Fill each page; do not balance them | [Layout and the phone](#layout-and-the-phone) |
| L7 | Group long lists by month, newest open | [Layout and the phone](#layout-and-the-phone) |
| L8 | Controls that act on everything sit above everything; controls for one group sit at the top of that group, in the same right-hand spot | [Layout and the phone](#layout-and-the-phone) |
| L9 | The chart gets the full width | [Layout and the phone](#layout-and-the-phone) |
| L10 | Details open under their own row | [Layout and the phone](#layout-and-the-phone) |
| L11 | One tag per cell | [Layout and the phone](#layout-and-the-phone) |
| L12 | Cut long text on purpose | [Layout and the phone](#layout-and-the-phone) |
| L13 | Measure the page in screens | [Layout and the phone](#layout-and-the-phone) |
| L14 | A long open list is easy to leave | [Layout and the phone](#layout-and-the-phone) |
| L15 | On a phone, the first screen shows the work, not only the totals | [Layout and the phone](#layout-and-the-phone) |
| W1 | Name each status in plain words | [Words and labels](#words-and-labels) |
| W2 | One vocabulary everywhere | [Words and labels](#words-and-labels) |
| W3 | Different things get different words | [Words and labels](#words-and-labels) |
| W4 | Rows read as sentences, not codes | [Words and labels](#words-and-labels) |
| W5 | One phrase per meaning | [Words and labels](#words-and-labels) |
| W6 | Say what happened | [Words and labels](#words-and-labels) |
| W7 | Define a term where it appears | [Words and labels](#words-and-labels) |
| W8 | Lead with the finding | [Words and labels](#words-and-labels) |
| W9 | Explain a counting rule once, and make it stand out | [Words and labels](#words-and-labels) |
| W10 | Do not make the reader reconcile two near-identical rows | [Words and labels](#words-and-labels) |
| W11 | Instructions are not definitions | [Words and labels](#words-and-labels) |
| W12 | Spell out words | [Words and labels](#words-and-labels) |
| W13 | Name the source | [Words and labels](#words-and-labels) |
| W14 | Shared code names no product | [Words and labels](#words-and-labels) |
| W15 | Empty and filtered states say something useful | [Words and labels](#words-and-labels) |
| W16 | Get the small words right | [Words and labels](#words-and-labels) |
| N1 | Every count shows its base | [Numbers and charts](#numbers-and-charts) |
| N2 | Every rate uses one base, and says which | [Numbers and charts](#numbers-and-charts) |
| N3 | Work out anything that depends on today; store only facts | [Numbers and charts](#numbers-and-charts) |
| N4 | Show only what changes a decision | [Numbers and charts](#numbers-and-charts) |
| N5 | Direct and referral applications are always shown apart | [Numbers and charts](#numbers-and-charts) |
| N6 | Estimated dates are labelled "est." and left out of every timing figure | [Numbers and charts](#numbers-and-charts) |
| N7 | A portal status is not a reply | [Numbers and charts](#numbers-and-charts) |
| N8 | Follow each month's applications forward | [Numbers and charts](#numbers-and-charts) |
| N9 | An honest time axis | [Numbers and charts](#numbers-and-charts) |
| N10 | A bar carries its number when the bar is wide enough to hold it | [Numbers and charts](#numbers-and-charts) |
| N11 | Compare with length and position, not area or colour | [Numbers and charts](#numbers-and-charts) |
| N12 | Stack order puts closures between red and green, and every segment is separated by a gap | [Numbers and charts](#numbers-and-charts) |
| N13 | Zoom widens bars, never text | [Numbers and charts](#numbers-and-charts) |
| N14 | Crowded labels thin out from the newest end | [Numbers and charts](#numbers-and-charts) |
| N15 | Numbers line up | [Numbers and charts](#numbers-and-charts) |
| N16 | Say what a signal cannot tell you | [Numbers and charts](#numbers-and-charts) |
| N17 | Say what is missing | [Numbers and charts](#numbers-and-charts) |
| N18 | Unknown stays unknown | [Numbers and charts](#numbers-and-charts) |
| N19 | A countdown bar shows the days left, on one scale for the whole list | [Numbers and charts](#numbers-and-charts) |
| C1 | Each colour has one job | [Colour and type](#colour-and-type) |
| C2 | Check every pair for colour blindness | [Colour and type](#colour-and-type) |
| C3 | A tag that is not a status does not wear a status colour | [Colour and type](#colour-and-type) |
| C4 | Speed is a light-to-strong ramp | [Colour and type](#colour-and-type) |
| C5 | Your own effort gets a strong colour of its own | [Colour and type](#colour-and-type) |
| C6 | A new family of colours gets its own band, at one lightness | [Colour and type](#colour-and-type) |
| C7 | Shape carries meaning as well as colour | [Colour and type](#colour-and-type) |
| C8 | Dark mode is tuned, not inverted | [Colour and type](#colour-and-type) |
| C9 | A quiet colour always has a label | [Colour and type](#colour-and-type) |
| C10 | One typeface on an iOS-like scale, nothing under 12 px | [Colour and type](#colour-and-type) |
| I1 | Hover feedback is instant | [Interaction](#interaction) |
| I2 | Every chart behaves the same way | [Interaction](#interaction) |
| I3 | Feedback appears where the tap happened | [Interaction](#interaction) |
| I4 | Every filter has a visible way out | [Interaction](#interaction) |
| I5 | Clickable things look clickable, and the rest do not | [Interaction](#interaction) |
| I6 | A tile's details open in a panel, not by squeezing more text in | [Interaction](#interaction) |
| I7 | Escape works where you are | [Interaction](#interaction) |
| I8 | The place you read a label is the place you change it | [Interaction](#interaction) |
| I9 | Use the platform's own control | [Interaction](#interaction) |
| I10 | Save at once, and undo honestly | [Interaction](#interaction) |
| I11 | Nothing jumps after an edit | [Interaction](#interaction) |
| I12 | Search finds the right row first | [Interaction](#interaction) |
| I13 | Filters, search and open sections work together | [Interaction](#interaction) |
| I14 | Sensible defaults | [Interaction](#interaction) |
| I15 | Disclosure controls are big and obvious | [Interaction](#interaction) |
| I16 | Bulk buttons tell the truth | [Interaction](#interaction) |
| I17 | Paging keeps your place | [Interaction](#interaction) |
| I18 | A link always does something | [Interaction](#interaction) |
| I19 | Never a silent blank | [Interaction](#interaction) |
| A1 | Text contrast aims at 4.5:1 or more, in both modes | [Accessibility](#accessibility) |
| A2 | Touch targets are 44 px on touch and narrow screens | [Accessibility](#accessibility) |
| A3 | Every control shows a focus ring | [Accessibility](#accessibility) |
| A4 | Colour is never the only signal | [Accessibility](#accessibility) |
| A5 | Changes are announced | [Accessibility](#accessibility) |
| A6 | Hide things properly | [Accessibility](#accessibility) |
| A7 | Native elements first | [Accessibility](#accessibility) |
| A8 | Reduced motion is respected | [Accessibility](#accessibility) |
| A9 | Numbers are read the way they are seen | [Accessibility](#accessibility) |
| A10 | The page declares its language | [Accessibility](#accessibility) |
| A11 | Everything works from the keyboard | [Accessibility](#accessibility) |
| R1 | Rules before code | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R2 | Write the tests first, and watch them fail | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R3 | Test on data shaped like real life | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R4 | Break it on purpose | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R5 | Stress test with synthetic volume | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R6 | Strangers explain the page before the wording ships | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R7 | Reviewers suggest; the data decides | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R8 | Look up current primary guidance each round, and name it | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R9 | Check widths, modes and the real browser, and say what was not checked | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R10 | Rule out the host before changing the page | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R11 | Screenshots come from the demo, the same way every time | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R12 | Real data stays private, even in testing | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R13 | Test the agent guides too | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R14 | Measure the real cost | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| R15 | Keep a record of every round | [Reviews and tests](#how-each-round-was-reviewed-and-tested) |
| P1 | Release notes open with the change a user would notice | [Writing](#release-notes-the-readme-and-other-writing) |
| P2 | Group small steps that served one purpose | [Writing](#release-notes-the-readme-and-other-writing) |
| P3 | Keep the real version line | [Writing](#release-notes-the-readme-and-other-writing) |
| P4 | A build-log entry is short and teaches something | [Writing](#release-notes-the-readme-and-other-writing) |
| P5 | The README is built for a reader with one minute | [Writing](#release-notes-the-readme-and-other-writing) |
| P6 | A badge says what a stranger will see | [Writing](#release-notes-the-readme-and-other-writing) |
| P7 | Explain tricky code in plain words where it lives | [Writing](#release-notes-the-readme-and-other-writing) |
| P8 | Public by construction | [Writing](#release-notes-the-readme-and-other-writing) |
| P9 | Every change to a method is recorded and timed | [Writing](#release-notes-the-readme-and-other-writing) |

## Credits and licence

Designed by Huaying, who set every rule here and reviewed every result; written up by Claude from the design rounds
and release notes. Released under the [MIT licence](../LICENSE), like the rest of the repository.
