# Player shop rows: a name's last dot right against the description box's edge is taken for a cover outline

## What happens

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

## How much it loses

The row is lost only while the description box's left edge falls exactly one column after the row's last ink; the box moves
with the pointer, so moving the mouse, or closing the description, lets the row read. It is not lost for good, but a visitor
who hovers the first row of a shop may lose every row whose text ends at that column.

## What is asked

Leave out the column before the cover only when the cover is one that has an outline in the ink's colour (the pointer's
hand), not when it is the description box, whose first column is the cover itself. Ways to tell them apart, to be measured:
the cover's colours (the description box's edge colour against the hand's), or whether the dark column goes on above and
below the line as an outline does. The existing sweep (criterion 2 of that item: every result None or the true text) must
still hold.

Never write a wrong name: any change keeps the rule that a line that may be cut short is None.
