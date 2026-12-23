# Colour and type

The colour and type rules are also written at the top of the dashboard's stylesheet
([`tracker/app/dashboard.html`](../tracker/app/dashboard.html)), where the colour tokens live, so the code and these
notes say the same thing.

**C1 · Each colour has one job.**

| Colour | Means | Nothing else uses it |
|---|---|---|
| green, blue, grey, red, violet | In talks, Alive, Unlikely, Rejected, Hiring closed | status only |
| ultramarine | what you sent: your own effort | the Sent bars |
| amber | act soon | a countdown with 14 days or fewer left (Going cold), or 7 or fewer (In talks) |
| accent blue | you can press this | buttons, links, selected filters |
| slate ramp | how fast a reply came | the time-to-reply chart |

Everything else is neutral. When the same red stood for a reply, a rejection and every reply-speed bar, the chart
said nothing. *v5 to v7, 5 to 6 Oct.*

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
