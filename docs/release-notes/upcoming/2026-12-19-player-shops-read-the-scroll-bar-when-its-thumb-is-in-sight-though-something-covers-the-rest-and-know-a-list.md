## New

- The Market Analyzer records the sales of your own shop while it is open also when it has six items or fewer.

## Changed

- LeafPeek knows which part of a player's shop you are looking at more often: a description or the mouse may cover the scroll bar, as long as the part that
  moves is in sight. In other players' shops, the percent beside a row stays more often while the mouse is on the row.

## Fixed

- Taking an item out of your own shop while something covered the rows below it could be recorded as a sale.

## For plugin authors

- `player_shop` has `first_row_visible` and `last_row_visible` both true, and `scroll_position` 0, for a list too short to scroll, where they were not known before.
