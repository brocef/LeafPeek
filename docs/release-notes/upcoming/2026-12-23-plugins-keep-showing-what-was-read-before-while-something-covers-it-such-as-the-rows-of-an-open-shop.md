## Changed

- **Market Analyzer:** on the web page, the rows of a player's shop stay in "Shop open now" while something covers them: the mouse, an item's details, or another window of the game. After a second such a row turns violet and says "covered now", and later how long ago it was read, such as "20 s ago". The rows go when the shop is closed, another one is open, or the page is turned.
- **Market Analyzer:** when you turn back to a page you had open before, its rows come back as LeafPeek reads some of them again. Where it cannot be sure that a row still stands there, it says "Not read" instead of an old price. What is recorded, and the labels on the game, are as before.

## For plugin authors

- `leafpeek.helpers.RememberedShop` gives a plugin the rows of an open player's shop with those that are covered now, as they were last read, and when that was. It is for showing only: what a plugin stores must come from `state.values`.
