## Changed

- **The prices of a shop whose seller's name cannot be read now count.** Mostly the seller's own character stands over the name. Before, nothing of such a shop was recorded. Now the Market Analyzer records its prices without a name, and they count towards what items sold for and what
  they are listed for. The panel then says "Seller's name not read: prices kept without it", and an item's page shows "Not read" in place of the seller, with the shop's title. It needs the title, and "BUY ITEM" in sight. Your own shop is never recorded so.

## For plugin authors

- `state.values["player_shop"].value` has a new entry, `buy_item`: `True` while the button "BUY ITEM" is seen, which only another player's shop has. `False` says nothing about whose shop it is.
