## Changed

- The page `leafpeek run` shows (http://127.0.0.1:8770) is new. A sidebar lists each plugin and says whether it is on, off
  or has a problem. The Overview has a card for each plugin and shows what LeafPeek is reading from the game. Each plugin
  has a page of its own, with Run to turn it on or off and Show on game to show or hide it on the overlay.
- A line at the top of the sidebar says how things are going: reading, waiting for pictures, reconnecting, or that
  LeafPeek is not running. The page recovers by itself when LeafPeek starts again.

## New

- Settings on the page: every setting of LeafPeek and of each plugin, text included, can be changed there. A change is
  saved to the same settings files as before, and the page says "Saved" once LeafPeek has taken it.

## For plugin authors

- A plugin's UI parts are drawn on its own page: stats as tiles, sections and tables as cards, and its `row` parts in one
  card in a font whose letters are all one width.
- A plugin's own `web/index.html` is shown in a card on its page. LeafPeek's page no longer serves the shared panel page
  for plugins without one.
