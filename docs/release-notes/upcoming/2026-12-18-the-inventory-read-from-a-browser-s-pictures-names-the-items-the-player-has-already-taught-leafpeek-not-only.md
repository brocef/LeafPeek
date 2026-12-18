## Changed

- When LeafPeek reads the game from a browser's shared screen (`leafpeek browser-app`), the inventory now also names the items that
  `leafpeek run` learned on the same computer. An item you teach it while both run, by pointing at it, is named without a restart.
  Nothing is learned from the shared screen itself.
- For an inventory slot without a name, the Debugger now says "covered" when the mouse is over it and "unknown" when it is in plain
  view but LeafPeek could not name the item: it does not know the item or, in a browser's shared screen, the item is on cooldown or
  looks too much like another one. It still says "unknown or covered" where it cannot be sure, such as under a description.

## For plugin authors

- Each inventory slot has a new field, `covered`. For a slot that is neither empty nor named it is true (the mouse's hand is over it),
  false (it is in plain view, but LeafPeek could not name its item) or none (not certain); for every other slot it is none.
- `Engine` and `Host` take `learned`, a folder of items that `leafpeek run` learned, to name them in a browser's pictures. It is only
  read. Never give one player's folder to another player's host.
