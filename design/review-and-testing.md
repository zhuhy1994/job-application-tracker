# How each round was reviewed and tested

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
