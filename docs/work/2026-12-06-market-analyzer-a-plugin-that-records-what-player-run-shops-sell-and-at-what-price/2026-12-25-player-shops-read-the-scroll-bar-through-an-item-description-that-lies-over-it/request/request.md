# Player shops: read the scroll bar through an item description that lies over it

The owner, 2026-12-25: "If we try to make the scrollbar detection very robust and resistant to being covered, our job gets a lot easier. The item overlay is semi transparent so it should be possible to see where the scrollbar is in all cases unless an actual window (inventory, equipment, etc) is on top of the shop window."

And the same day: "also I just found a 4 page player shop (24 slots)".

## What should change

- The place of the scroll bar's thumb is read while an item's description lies over it.
- Only what really hides it, such as another window of the game, leaves it unknown.
- This holds for LeafPeek's own capture and for a browser's pictures, and for a shop with any number of pages.

## Why

The scroll bar says which page of the shop is shown. A description lies over it during most hovers. Without the page, the stats read from a description (a "check") cannot be tied to the slot of their piece, so the Market Analyzer asks the player to move the mouse, or to hover again.

## What must stay true

- A wrong place is worse than none. No wrong place is known today.
- Nothing that reads today is lost.
- The rules by which a check is tied to a row are not loosened.

## Origin

Asked by the owner in chat, while the first item below was being planned.

## References

- `2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks` — its cases with a hidden scroll bar get easier
- `2026-12-25-market-analyzer-a-check-is-not-lost-to-one-misread-picture-to-a-reopened-shop-whose-bar-was-hidden-or-to-a` — its cases B and C concern the bar (filed on the branch `checked-before`)
- `2026-12-19-player-shops-read-the-scroll-bar-when-its-thumb-is-in-sight-though-something-covers-the-rest-and-know-a-list` — today's rule for the bar, and its measurements
