## Changed

- **Market Analyzer:** a player's shop whose seller's name LeafPeek cannot read shows its rows with their market values, on the game and on the web page. It says "Seller's name not read, so nothing is recorded": as before, nothing of such a shop is kept. It can be your own shop, so no deal is marked in green or red. The market value can hold the shop's own earlier prices, and a row says "Not read" while something covers it. Stats that you set in an item opened there stay with that shop, also once its seller's name reads.
- **Market Analyzer:** on the web page, a covered row turns violet at once while the seller's name is covered too. Rows of a page you turned back to are no longer lost because another row of that page was read in between.

- **Market Analyzer:** where its database cannot be opened, the overlay's panel, "Recorded so far" and "Under the mouse" say that what they count is kept only until the Market Analyzer stops.

## For plugin authors

- `RememberedRow.left` of `leafpeek.helpers.RememberedShop` is also true for a row that was read without the seller's name, and for each covered row from the first picture in which the name is covered: another shop can have the same title and a row in common.
