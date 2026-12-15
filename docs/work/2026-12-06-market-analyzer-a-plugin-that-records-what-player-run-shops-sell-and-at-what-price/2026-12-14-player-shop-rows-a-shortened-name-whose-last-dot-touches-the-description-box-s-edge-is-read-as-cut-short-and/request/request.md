# Player shop rows: a name's last dot right against the description box's edge is taken for a cover outline

Written from the owner's report report-item-20261214-160818 (no owner was asked: this is an autonomous run, so what the
report does not say is marked as an assumption).

## What and why

Report report-item-20261214-160818 (Mac, 2026-12-14, Free Market <4>, another player's shop, the item description of the
first row open over the rows' right ends). The third row shows "Painting of Zombie Mush..." (the game's shortening of
"Painting of Zombie Mushmom", Setup 3000060), "1 for 249,999 mesos", and `player_shop.rows[2]` was None.

Cause, checked by running `player_shop._row_line` on the frame (window at x 758, y 256, scale 2): the description box
begins at name-line column 147 (its colour (124, 74, 68) as blue, green, red), and the last dot of "..." is in column 146,
right against it. `_row_line` treats ink in the column just before a cover as the cover's own one-column outline (the
pointer's hand has one) and leaves that column out, so the text becomes "Painting of Zombie Mush.." and fails the "..." rule.
With column 146 kept, the text is "Painting of Zombie Mush..." and `items.shown_anywhere` names it uniquely. The price line,
covered at the same column, reads. So this is not the shortened-name lookup
(2026-12-06-name-shortened-item-names-in-shop-rows is about NPC shops' `items.named`; player shops already use
`shown_anywhere`).

The spec of 2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-... (Design 1, step 2, and its criteria)
accepted this as a refusal rather than a wrong reading, and noted that the description box's edge has no outline (background
at the column before it). This report shows it happening in play.

How much it loses: the row is lost only while the description box's left edge falls exactly one column after the row's last
ink; the box moves with the pointer, so moving the mouse, or closing the description, lets the row read. It is not lost for
good, but a visitor who hovers the first row of a shop may lose every row whose text ends at that column.

What is asked: leave out the column before the cover only when that column is the cover's own outline (the pointer's hand
has one in the ink's colour), not when the cover is the description box, whose first column is the cover itself. The
report suggested two ways to tell them apart, to be measured: the cover's colours (the description box's edge colour
against the hand's), or whether the dark column goes on above and below the line as an outline does.

## Product changes

The Market Analyzer, and any plugin reading player shops, gets the row in this case: a name shortened with "..." (or a
whole price) whose last column of ink touches a cover with no outline of its own, such as an item's description box, is
read instead of being left unread. Nothing that reads today reads differently.

## Out of scope

- NPC shops (`shop.py`) and the shortened-name lookup there.
- Whole (not shortened) names right against a cover: they stay unread, as their last letter may go on under the cover.
- Covers of exactly the ink's or the background's colour (a known limit of the earlier item).

## Constraints

- Never write a wrong name: any change keeps the rule that a line that may be cut short is None.
- The earlier item's sweep (its criterion 2: every covered line gives either nothing or the true text) must still hold.
- The report's frame is no longer in the data folder, so the case is built from generated pictures, or from crops of
  existing pictures of player shops with an open description (assumption: the Windows crops already in the repository,
  `tests/fixtures/windows/shop-covers/`, show the description box's edge well enough).
- Stay within `leafpeek/builtin/player_shop.py` and its tests where possible; another builder may change
  `leafpeek/builtin/descriptions.py`.

## References

- Report report-item-20261214-160818: the case, with the measurements above (its frame is gone).
- `docs/work/2026-12-13-player-shop-rows-read-rows-covered-only-beyond-their-text-and-counts-beside-icons-that-share-the-pointer-s/spec/spec.md`:
  the rule this changes (Design 1, step 2) and the sweep it must keep passing (criterion 2).
- `tests/test_shop_covers.py` and `tests/fixtures/windows/shop-covers/`: the tests and crops of that item, with the
  description box over rows 3 to 5.
- `docs/capabilities/reading/player-shops/`: the capability whose gaps describe the one-column outline.
