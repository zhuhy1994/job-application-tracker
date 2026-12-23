# Layout and the phone

The dashboard is read more on a phone than anywhere else, often inside an AI tool's narrow side panel. Every layout
rule starts from that screen and widens from there.

**L1 · Design for 320 px first, and check up to 1600 px.** The first version had no viewport setting, so a phone
drew it at desktop width and shrank it. Every round since is checked at widths from 320 to 1600 px, light and
dark, with no sideways scrolling of the page. *v3, 5 Oct.*

**L2 · Below 1100 px, table rows become small cards.** Company and status on top, then the role, then the dates,
then the tags. A wide table squeezed onto a phone either scrolls sideways or wraps every cell. *v3.*

**L3 · Short lists page at 8 rows, and every list uses the same number.** Newly applied, Going cold, Leads and the
postings log all page at 8, so the lists read as one family and the pager never moves. The 8 was measured at v22,
when 8 rows fit one phone screen (about 750 px) and 10 did not (about 1,030 px). Rows on a phone have grown taller
since (132 px), so 8 rows now take about 1,056 px, more than one screen; the number is due to be measured again
(L13). *v22, 6 Nov.*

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
