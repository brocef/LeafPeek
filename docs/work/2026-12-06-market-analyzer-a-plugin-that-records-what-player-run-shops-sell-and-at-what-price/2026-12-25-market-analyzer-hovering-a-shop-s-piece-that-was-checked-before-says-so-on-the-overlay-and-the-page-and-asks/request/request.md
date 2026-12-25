# Market Analyzer: hovering a shop's piece that was checked before says so, on the overlay and the page, and asks for nothing

The owner, 2026-12-25: "When you are browsing player shops that have already been scanned, the market analyzer plugin should say so for hovered items. We shouldn't need to re-check the hovered item details for an item we already saw."

## What should change

- With the mouse on a row whose piece is checked already, in this visit or an earlier one, the overlay and the web page say so, at once.
- It does not wait for the description's stats to read again, and nothing asks the player to hold the mouse there, move it, or hover again.
- A shop visited before asks for no hover on a piece whose stats were read then, wherever it is certain that it is the same piece.

## What happens now (read in the code at 20c7b147, not yet tried)

- `later.py` takes over the checks of earlier visits, so such a row has no `hover to check` mark.
- The overlay says nothing over a checked row: `KEPT` has no overlay line (`under_mouse.py`, `UnderMouse._words`).
- The page says "Kept for this row." only when the hover was tied to its row and its numbers read and agree (`main.py`, `_tell` and `_keeps`). Where the row is covered by the description, or a stat does not read, it says nothing, though the check is stored.
- In that case the host's own line can still say that a part of the item details does not read, since `UnderMouse.tells` gives no codes then. To be confirmed.

## What must stay true

- A check on a wrong piece is worse than a hover too many (docs/design.md, "Checks of equipment"). Where the hover shows other numbers than the check, or the row can be one of two pieces, it is not called checked.
- What is told decides nothing: it changes no check and nothing stored.

## Origin

Asked by the owner in chat. A follow-up to the two items at qa named below.

## References

- `2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover` — made the checks, and their carrying over to later visits
- `2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and` — its spec, section 2, has the rules for what is said of a hover; this item changes rules 1 and 4
