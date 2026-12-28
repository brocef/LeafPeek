## New

- On the Mac, when you drag an item to your own shop and the game asks for its price, the Market Analyzer shows what it knows beside that window: the item's name, what it sold and is listed for, the last price you asked, and what an NPC shop pays. Hold the mouse on the item for a moment before you drag it. Where LeafPeek is not certain which item it is, it shows nothing. On Windows this was not tried yet, and from a browser it does not work. See "Market Analyzer" in docs/bundled-plugins.md.

## For plugin authors

- New value `dragged_item`, on the Mac: while the inventory is open and a player's shop is in sight, which slots the item at the closed hand can come from. Name the panel `dragged_item` in `reads` to get it. It is not read from a browser. See "What your plugin reads" in docs/plugins.md.
