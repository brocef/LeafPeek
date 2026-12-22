## New

- The Market Analyzer's page on the web page lists every item it has recorded, with its icon, its usual price, the lowest price now and a small line of how
  its price went over the last 7 days. You can choose a category, and the list has pages.
- Click an item in the list, or among the newest listings, and its figures, price history and current listings open under it.

## Changed

- A search on the Market Analyzer's page shows every name that has your words, not only the first 20.
- The newest listings go back to the first one recorded, 10 at a time.
- How far a listing is from the usual price is marked with ▼ or ▲ as well as by colour. For equipment it has no colour, since a shop does not show a
  piece's stats.
- An item's current listings show the 15 cheapest, where they showed 30, and your last price no longer shows its date beside its age, or its bundle.

## For plugin authors

- A plugin can send parts for web pages alone: `@plugin.web_panel` in the Python kit, `web_panel` in the `draw` message. The plugin's page on the web page draws
  them in place of the panel, and the overlay goes on drawing the panel. The limits of a drawing count both together (docs/plugins.md, "Parts for web pages alone").
- The view has `web_panel` for each plugin: a list of parts, or `null` (docs/displays.md).
