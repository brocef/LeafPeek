## Changed

- **Market Analyzer:** on the web page, the rows of a player's shop stay in "Shop open now" while something covers them: the mouse, an item's details, or another window of the game. After a second such a row turns violet and says "covered now", and later how long ago it was read, such as "20 s ago". The rows go when the shop is closed, another one is open, or the page is turned.
- **Market Analyzer:** when you turn back to a page you had open before, all its rows come back as soon as LeafPeek reads one of them again, those that are still covered in violet. After more than a minute only the rows above that one come back, and the others say "Not read" until LeafPeek reads them or one below them: the shop can have changed meanwhile. What is recorded, and the labels on the game, are as before.
- **Debugger:** the rows of a player's shop stay on the game and in the panel, in violet with their age, by the same rule: also while every row is covered, and when you turn back to a page. It no longer loses a row because others in the shop are alike. While neither the shop's title nor its seller can be read, it shows no old rows, since it can be another shop. Where the page may have been turned since a row was read, it says `page perhaps left since`.

## For plugin authors

- `leafpeek.helpers.RememberedShop` gives a plugin the rows of an open player's shop with those that are covered now, as they were last read, when that was, and whether their page was left since. Give it every state, those without a shop too. It is for showing only: what a plugin stores must come from `state.values`.
