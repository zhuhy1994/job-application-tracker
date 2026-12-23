# Design notes

How the tracker's dashboard looks, reads and behaves, and why. These rules were set over 30 releases, one design
round at a time: the designer used the page, named what was wrong, asked for current guidance to be looked up
(Apple's Human Interface Guidelines, Material 3, WCAG, research on how people read numbers), and every change was
tested before it shipped. Each rule below says where it came from, so it can be checked or argued with.

## The one-minute version

1. **Phone first.** Every list pages at the same 8 rows, so the pager never moves. ([L3](layout-and-phone.md))
2. **A number always shows its base.** "14 of 154", not "9%" on its own. ([N1](numbers-and-charts.md))
3. **Status is worked out from dates, never typed in.** Nothing goes stale between syncs. ([N3](numbers-and-charts.md))
4. **Each colour has one job.** Status colours mean status and nothing else; blue means "you can press this". ([C1](colour-and-type.md))
5. **Feedback appears where the tap happened**, not 4,000 pixels further down the page. ([I3](interaction.md))
6. **The place you read a label is the place you change it.** ([I8](interaction.md))
7. **Define a term where it appears**, never in a run-on footnote. ([W7](words-and-labels.md))
8. **Show a reason, never a blank screen.** ([I19](interaction.md))
9. **Strangers read the page before the wording ships**, and every reading is checked against the data. ([R6](review-and-testing.md))
10. **Release notes open with the change a user would notice.** ([P1](releases-and-readme.md))

## The files

| File | Rules | What it covers |
|---|---|---|
| [`layout-and-phone.md`](layout-and-phone.md) | L1 to L14 | screen widths, paging, grouping, where controls sit |
| [`words-and-labels.md`](words-and-labels.md) | W1 to W16 | status names, one vocabulary, sentences instead of codes, empty states |
| [`numbers-and-charts.md`](numbers-and-charts.md) | N1 to N18 | bases, rates, the weekly chart, the monthly table, honest gaps |
| [`colour-and-type.md`](colour-and-type.md) | C1 to C10 | colour roles, colour blindness, dark mode, shapes, the type scale |
| [`interaction.md`](interaction.md) | I1 to I19 | hover and tap, filters, search, editing, saving, failure states |
| [`accessibility.md`](accessibility.md) | A1 to A11 | contrast, touch targets, focus, screen readers, reduced motion |
| [`review-and-testing.md`](review-and-testing.md) | R1 to R15 | how each round was researched, tested and reviewed |
| [`releases-and-readme.md`](releases-and-readme.md) | P1 to P9 | release notes, the build log, the README, code comments, privacy |
| [`agent-skills.md`](agent-skills.md) | | the skills, guides and tools in this repository that AI agents can use |

Each rule is one line in bold, then why it exists, then where it came from (`v24` is release 24 in
[`CHANGELOG.md`](../CHANGELOG.md); v1 to v26 were the private dashboard before this repository existed).

## Using these notes with your own AI

The notes are plain Markdown, written so an AI agent can follow them as well as a person. To use them on your own
dashboard or app, point your agent at this file and give it a line like:

> Read `design/README.md`, then the file for the part you are changing. Name the rule IDs your plan follows. Where a
> rule does not fit this product, say so and why, instead of dropping it quietly.

Three things to keep in mind:

- **The rules are tested, not universal.** They were measured on one dashboard that is read mostly on phones and
  inside an AI tool's side panel. Numbers like "8 rows" came from that layout; measure your own.
- **Guidance changes.** Where a rule cites outside guidance, re-read the current version before relying on it.
- **Each rule has a reason.** If the reason does not hold for you, the rule does not either.

The agent skills that do the tracker's own work (Gmail sync, saving research, search rounds) are listed in
[`agent-skills.md`](agent-skills.md). This folder is not a skill itself: there is no design-review skill yet.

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

- In light mode the lightest grey, used for small captions, is just under 4.5:1 contrast ([A1](accessibility.md)).
- In weeks with no closures, the red and green parts of a chart bar touch ([N12](numbers-and-charts.md)).
- Phone rows have grown since 8 rows per page was measured, so a page of 8 is now taller than a phone screen
  ([L3](layout-and-phone.md)).

- On a narrow phone, a long company name is cut short beside the status menu in the postings log.
- In a browser the page loads its typeface from Google Fonts; inside an AI tool's panel that link is removed and
  the system font is used, so the two look slightly different.
- The page reads its data through a small interface still named `window.claude.use('db')`, from the host it was
  first written for. It works everywhere, but the name suggests it needs Claude.
- Some controls are under 44 px on wide screens. They meet the 24 px minimum and grow to 44 px on narrow screens,
  but a large tablet held sideways gets the smaller size.

## Credits and licence

Designed by Huaying, who set every rule here and reviewed every result; written up by Claude from the design rounds
and release notes. Released under the [MIT licence](../LICENSE), like the rest of the repository.
