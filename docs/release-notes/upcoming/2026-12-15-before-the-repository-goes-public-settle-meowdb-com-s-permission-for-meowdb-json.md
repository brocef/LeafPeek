## Changed

- `leafpeek items --find` now links each item and map to its page on OSMS Data Explorer, in place of meowdb.com. Every item has a link now, not only 106 of them.

## For plugin authors

- `leafpeek.tables.items.meowdb_url` and `leafpeek.tables.maps.meowdb_url` are removed. Use `items.osms_url(id)` and `maps.osms_url(id)`, which give the page on OSMS Data Explorer's site, or None for an ID that the tables lack.
- The file `leafpeek/tables/meowdb.json`, with 106 of meowdb.com's item numbers, is removed. LeafPeek no longer holds any of that site's data.
