## New

- The Market Analyzer's page on the web page lists every item it has recorded, with its icon, its usual price, the lowest price now and a small line of how
  its price went over the last 7 days. You can choose a category, and the list has pages.
- "Shop open now" on that page shows each row of the player shop open in the game, with items' icons, and a deal as ▼ or ▲ with its colour. In your own shop the
  percent has no colour.
- Click an item in the open shop, in the list or among the newest listings, and its figures, price history and current listings open under it.
- While the mouse is on a scrolled item in another player's shop, the page says in words what it would cost to make, or that its stats were not read.

## Changed

- A search on the Market Analyzer's page shows every name that has your words, not only the first 20.
- The newest listings go back to the first one recorded, 10 at a time.
- How far a listing is from the usual price is marked with ▼ or ▲ as well as by colour. For equipment it has no colour, since a shop does not show a
  piece's stats, and for your own listing it has none either.
- An item's current listings show the 15 cheapest, where they showed 30, and your last price no longer shows its date beside its age, or its bundle.
- On a narrow web page, what opens under a table's row no longer makes the whole table wider.

## For plugin authors

- A plugin can send parts for web pages alone: `@plugin.web_panel` in the Python kit, `web_panel` in the `draw` message. The plugin's page on the web page draws
  them in place of the panel, and the overlay goes on drawing the panel. The limits of a drawing count both together (docs/plugins.md, "Parts for web pages alone").
- The Market Analyzer sends no `data` any more, and brings no `web/index.html`. A program that read its `data` can read its `web_panel`, or its database.
- The view has `web_panel` for each plugin: a list of parts, or `null` (docs/displays.md).
