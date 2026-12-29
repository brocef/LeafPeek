## New

- **On Windows, a long seller's name is taken from the game's window "Character Info".** The game cuts a long name off at both ends in a player's shop, and the Market Analyzer could not record who sells there. Now it tells you to click SELLER INFO. Leave the window open beside the shop for a moment, and the shop is recorded with its seller.
  LeafPeek checks that the name is this seller's, and says so where the window shows another player, was open before the shop, or does not help. The next time you open the shop, the click is needed again. On a Mac and from a browser this does not work yet.

## For plugin authors

- There is a new panel, `character_info`, with a value of the same name: whether the name in the game's window "Character Info" is that of the seller in the shop beside it.
- `state.values["player_shop"].value` has three new entries, `seller_unread`, `seller_letters` and `seller_info`, which tell of a seller's name that does not read. `state.unread` can have the code `coin_hidden` for a shop whose coin alone is covered.
