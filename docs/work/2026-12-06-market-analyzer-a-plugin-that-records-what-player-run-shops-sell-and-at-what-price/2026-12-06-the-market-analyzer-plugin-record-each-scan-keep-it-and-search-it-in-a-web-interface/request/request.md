# The Market Analyzer plugin: record each scan, keep it, and search it in a web interface

Requested by the project owner on 2026-12-06 (leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price).

## What and why

A plugin named **Market Analyzer**. It records what the player-run shop reader gives, with the context: seller,
map name, time, server and channel.
- **Locally**, it saves the scans in its data folder, so they persist between runs.
- **Remotely** (a server reading a window shared to a browser), it keeps them for the session only, through a storage
  interface whose persistent version is the separate stub part.

Its web interface shows:
- a stream of scanned items, each with its context;
- a search by item name, showing that item's past scans: its price history, and the like.

cozy.markets is the owner's inspiration for the data (https://cozy.markets/items/169). That page could not be read
automatically, so the spec should ask the owner which of its views to follow.

## To settle in the spec

- Where plugins' web interfaces live today: `leafpeek browser-app`, the overlay's other displays
  (`apps/displays`), or something new.
- What counts as one scan: the same shop seen again in a minute is not a new price point.
- How a sold item is told from one taken down, if the game shows a difference.

## Blocked by

- the server and channel part and the player-shop reader (parts of leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price);
- reading the map name (leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-read-the-map-name-from-the-minimap-checked-against-a-table-of-the-game-s-maps);
- the complete item table (leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source).

## Added (2026-12-06, the project owner)

"We should highlight, via the overlay, items which are cheaper than the average price and show in text how much cheaper
(percent)."

- While a player shop is open, the overlay marks each item whose price is below that item's average price, and shows
  beside it how much cheaper it is, as a percentage.
- *(For the spec:)* the average over which scans and which time span (for example, the last 7 days); whether the
  quantity is taken into account; how few scans are too few for an average; and that it uses the shop reader's row
  places, as the debugger's outlines do.
