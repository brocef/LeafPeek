## New

- LeafPeek's web site: when LeafPeek already reads the game in one tab of your browser, another tab says so. **Use it here** brings LeafPeek over: you choose the game's window again, the first tab saves and stops, and nothing is lost. If the first tab does not answer or cannot save, the page tells you what to do.
- For developers of web pages: LeafPeek's reader takes `keep`, a name for the player, and no two readers of a browser that have the same name run at once. `heldElsewhere`, `whenFree` and `onTaken` let a page
  say so before the player presses anything. With `waits` and `take()`, a reader takes a player's data over from the one in another tab, which saves first.

## Fixed

- LeafPeek's web site: when the download of Python breaks off, the page now says that LeafPeek could not be loaded. Before, it said "LeafPeek is loading" for ever.
