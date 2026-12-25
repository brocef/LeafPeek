# Market Analyzer: a check made on the middle page of a five-page shop is not given to another slot

A check is the stats of a piece, read under the mouse and kept for its slot. In a shop of five pages it can be kept for the wrong slot, and a later visit can then give a piece another piece's stats and price.

## What happens

- `ShopSlots._count` takes the fewest pages that fit the places seen (`leafpeek/helpers/shop_slots.py:129`). The place 93 is page 2 of 3, and also page 3 of 5. Until another place is seen, page 3 is called page 2, and certain.
- Played by a reviewer at 0b334fc1: visit 1 sees page 1, then page 3, hovers its second row and closes. The check is stored as slot 8, certain. The true slot is 14.
- Where slots 8 and 14 hold the same item at the same price, a later visit that has seen pages 1 and 2 gives that check to slot 8, though all other rows differ.
- It is put right only if another place is seen before the visit ends.
- The same holds for other numbers of pages with a place in common, such as 62 in four pages and in seven.

## An idea, not tried

Store the number of pages with the visit, and carry no check by its number from a middle page where the numbers of pages differ. Three-page shops lose nothing.

## What must stay true

A check on a wrong piece is worse than a hover too many (docs/design.md, "Checks of equipment").

## Origin

A fault of today, confirmed on 2026-12-25 in the review of the item below. That item makes it likelier, since more hovers get a slot. So this one should be done before the owner plays with it.

## References

- `2026-12-25-player-shops-read-the-scroll-bar-through-an-item-description-that-lies-over-it` — reads the bar in nearly all pictures
- `2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-…` — changes how checks are carried, in the same files
