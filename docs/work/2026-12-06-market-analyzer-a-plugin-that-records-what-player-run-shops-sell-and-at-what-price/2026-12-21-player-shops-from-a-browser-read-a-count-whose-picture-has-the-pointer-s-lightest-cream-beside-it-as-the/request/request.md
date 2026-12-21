# Player shops from a browser: read a count whose picture has the pointer's lightest cream beside it

On 2026-12-21, `hand_hides` in `leafpeek/builtin/slots.py` changed for the game's own pictures: a pixel of the hand's colours now counts as the hand only when black, white or the hand's own colours surround it on all four sides. Auto HP and Auto MP Potion Skill icons have the hand's lightest cream next to their count's "1", and that had made every in-stock row of them unread.

Pictures from a browser keep the old rule. A browser's blur mixes the hand's outline into its creams, so the neighbour test cannot be used there as it is. These rows probably still go unread from a browser share.

What it asks:
- measure on Chrome's pictures of these rows;
- if they fail, find a rule that reads them without losing the hand.

A bug.

## Origin

A declared non-goal of the completed item `2026-12-21-player-shops-on-windows-in-stock-rows-of-auto-hp-and-auto-mp-potion-skill-are-not-read-at-2560-1440-though` (merged 2026-12-21). Its spec said this deserves its own item.

## References

- That item's spec and `tests/test_shop_in_stock_rows.py`, which holds the rule and its tests.
- `tests/fixtures/windows/in-stock-rows/`: the crops, from the game's own pictures, not a browser's.
