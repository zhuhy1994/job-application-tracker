# Interaction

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
