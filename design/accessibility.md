# Accessibility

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
