## New

- In a player's shop, the Market Analyzer now marks equipment whose stats it has not read yet with `hover to check`. Hold the mouse on the row for a moment, and
  LeafPeek keeps the piece's stats and remaining enhancements with its price. Sold pieces can be hovered too, and those in your own shop.
  - Two pieces alike in item and price each need their own hover. `could not read` asks you to try again, and the panel says so when LeafPeek is not certain
    which row the mouse is on.
  - Prices are recorded with or without a hover, but only those of pieces that were hovered count for the market values of equipment.
  - When you visit the shop again later, what you hovered before does not ask again, also when it has sold since. This lasts as long as no more than 7 days lie between two visits.
    A piece asks again when its price changed, when the shop has another title or stands on another map, or when LeafPeek cannot tell it from another one of the same item and price, for example after
    one of them was taken out.
  - To hide the marks, turn off **Checks** for the Market Analyzer in the overlay's Settings window.
- The Market Analyzer's web page shows the stats you hovered. In "Shop open now" they stand under each piece's name, with the slots left, or `not checked`. When you open an item that can be scrolled, each piece listed has its stats, and
  a new table shows which pieces were seen sold in the last 7 days, for how much and with which stats.
  - An item's details list at most 10 shops' pieces now, not 15, and fewer in the other items you have open, so that the page stays within LeafPeek's limits.
- The Debugger numbers the rows of a player's shop by their true place in it: 7 to 12 on the second page. `7?` is likely but not certain, as at the end of a list whose
  middle was not seen, and `?+1` means that LeafPeek does not know the page.
- In LeafPeek's own capture, a hover counts at any height of its row, also in a shop full of one item and at the screen's bottom or right edge, since LeafPeek now goes by the pointer's hand.
- While another program holds the Market Analyzer's database, its labels and its panel stay on the game, without the prices that it cannot read then, and the panel says why. Before, nothing was drawn.
- What a scrolled piece would cost to make now stands to the right of its description, and below it only where the right has no room.

## Fixed

- After the computer's clock was wrong for a while, the Market Analyzer no longer counts one sale again at later visits to the shop.
