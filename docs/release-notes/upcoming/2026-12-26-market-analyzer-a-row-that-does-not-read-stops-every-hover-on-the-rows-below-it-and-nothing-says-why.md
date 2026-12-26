## Fixed

- In a player's shop, a row that LeafPeek cannot read no longer stops you from checking the equipment further down. Hold the mouse on the right end of the row. From a browser, such a row still stops them.
- When holding the mouse on equipment does not count, the Market Analyzer now nearly always says why, on the game and on its web page.
- The number of a "Moon and Sun Cape" for sale is read, so its price is recorded. From a browser it is still not read.

## For plugin authors

- `state.values["player_shop"].value` has `text_in_view`, one entry for each row: whether nothing but the mouse pointer lies over the row's name and price.
