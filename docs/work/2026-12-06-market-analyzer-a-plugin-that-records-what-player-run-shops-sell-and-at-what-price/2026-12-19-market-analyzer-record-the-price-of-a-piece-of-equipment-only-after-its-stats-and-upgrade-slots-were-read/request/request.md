# Market Analyzer: record the price of a piece of equipment only after its stats and upgrade slots were read under the mouse

Requested by the project owner on 2026-12-19, through the session on the Windows computer, in two messages:

> All equipment items should require a hover to see if the stats are not the clean, average stats and also scroll slots

> before a price is recorded. This applies to both your own items in your shop and shops of other players.

## What and why

A shop row shows only an item's name. A scrolled piece of equipment and a clean one look the same there, so their prices are mixed today: the Market Analyzer records every row it can read. From now on the price
of a piece of equipment is recorded only after the player held the mouse on that listing and LeafPeek read its stats and its remaining upgrade slots. It holds for the player's own shop and for other players'
shops. Items that are not equipment are not affected.

## Not decided by the owner

1. Equipment prices recorded before this without a hover: kept as they are, marked as not checked, or left out of the prices.
2. Whether a row that was not hovered is still kept without a price, so that sales can be followed, and what is shown beside it.

## For the spec

3. **A description that cannot be read in full.** By the owner's words no price is recorded then. On Windows only 3 of the 19 descriptions seen had stats that read in full, and from a browser descriptions are
   untested (`docs/compatibility.md`). Until that is better, nearly no equipment price would be recorded there. Measure it first, and say in what order the two are to be released.
4. **Which row a hover belongs to** when two rows have the same name and price. `verdict.pair` ties a description to the row under the mouse today.
5. **What is kept:** the stats and slots with the price, so that clean and scrolled pieces can be told apart later. Nothing already recorded may be lost.
6. **What the player sees:** that a piece was not checked yet and that holding the mouse on it checks it; and that it was tried and could not be read.

## References

- 2026-12-19-market-analyzer-remember-the-last-price-the-player-listed-an-item-for-…: its part for equipment builds on this.
- 2026-12-14-market-analyzer-prices-a-scrolled-item-against-the-cost-of-scrolling-a-clean-one-in-the-overlay-and-as-a (at qa): reads the description over a row and ties it to the row.
- 2026-12-13-learn-the-small-bold-letters-bold12-of-equipment-stat-values-from-windows-pictures: why few descriptions read in full on Windows.
- 2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size: the rows from a browser.

## Added 2026-12-19: the owner's answers to "Not decided by the owner"

Given to the session on the Windows computer, which had proposed both:

1. **Prices recorded before this without a hover.** Proposed: keep them, mark them as unchecked, and leave them out of the usual price. The owner: "Fine to keep for now". So they are kept. That they are marked and
   left out of the usual price is taken from the proposal; the owner did not repeat it. "For now" means that it may change, so nothing is deleted.
2. **Rows that were not hovered.** Proposed: a small "hover to check" in place of the percentage. The owner: "Agreed".

Still an assumption: such a row is also kept in the records without a price, so that a sale can be noticed. The spec says whether that is needed.

## Added 2026-12-19: how descriptions read on Windows today

Counted in 533 exact captures of the day, which replaces "3 of the 19" above: of 48 different descriptions with stats, all numbers and remaining slots read in all 48, and 10 read in full. What is missing in
nearly all others is the word after "Type:". Learning those words is an item of its own: 2026-12-19-windows-learn-the-missing-words-after-type-and-attack-speed-so-that-more-equipment-descriptions-read-in-full. For the spec:

- **The rule needs only the numbers.** Say whether a piece may count as checked when its numbers and slots read but a word does not. The Type also follows from the item's ID.
- **16 of 64 descriptions show only a Type,** no stats and no slots (cosmetic pieces, it seems). They can never be checked by this rule. Say what happens to their price; this may be a question for the owner.
- **The name did not read in 15 of the 48,** mostly with 0 or 1 slots left. The shop row under the mouse still gives the name.

## Added 2026-12-21: the overlay shows which rows still need a hover

The owner, 2026-12-21, through the session on the Windows computer (exact words):

> Also the market analyzer overlay UI should show whether or not the user needs to hover an item in a shop in order to ingest its stats

This settles point 6 above ("What the player sees") for the overlay: each shop row whose stats LeafPeek has not read yet
is marked as needing a hover, and the mark changes or goes away once the hover has read them. A row tried but not read in
full is told apart from one not tried. Which rows need it follows the owner's earlier rule (2026-12-21): a hover is needed
only for equipment that can be scrolled. The new item
2026-12-21-market-analyzer-shows-two-values-for-scrolled-or-uneven-equipment-one-for-its-stats-one-for-a-clean-average
depends on these hovers.
