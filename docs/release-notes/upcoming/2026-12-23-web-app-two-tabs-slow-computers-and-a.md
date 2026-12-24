## New

- LeafPeek's web site: when LeafPeek already reads the game in one tab of your browser, another tab says so. **Use it here** brings LeafPeek over: you choose the game's window again, the first tab saves and stops, and nothing is lost. If the first tab does not answer or cannot save, the page tells you what to do.
- For developers of web pages: LeafPeek's reader takes `keep`, a name for the player, and no two readers of a browser that have the same name run at once. `heldElsewhere`, `whenFree` and `onTaken` let a page
  say so before the player presses anything. With `waits` and `take()`, a reader takes a player's data over from the one in another tab, which saves first.
- LeafPeek's web site: when a plugin hangs, the page says after 20 seconds that LeafPeek does not answer. You can then start the reader again, also without plugins, turn off the one that hung, and start the others.
- LeafPeek's web site: when your computer is too slow to read every picture, the page says what can be missed.

## Changed

- The web page: while plugins wait for your Start, the "Run" switch shows whether a plugin will start, and you can turn it off before. Its card on the Overview says "Not started".

## Fixed

- LeafPeek's web site: when the download of Python breaks off, the page now says that LeafPeek could not be loaded. Before, it said "LeafPeek is loading" for ever.
- LeafPeek's web site: a tab no longer offers "Share the game" after a sleep or a failure while another tab reads the game.
- LeafPeek's web site: after a long time in another tab, the question whether to leave without saving could stand on an empty page.
