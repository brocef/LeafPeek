# Market Analyzer: a plugin that records what player-run shops sell, and at what price

Requested by the project owner on 2026-12-06, to be planned once the complete tables of items and maps
(leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source) are finished.

## What and why

The owner wants a market scanner plugin named **Market Analyzer**. As the player opens player-run shops, it records
what each shop offers, so the player can see prices and look up an item's price history.

For each item in a shop it records:
- the item, its price and quantity;
- whether it is still for sale or already sold.

With each scan it records the context:
- the seller's name;
- the map the player is on (just the map's name);
- the time;
- the server and channel.

Where the data is kept depends on how LeafPeek runs:
- **Run locally**, the plugin saves its data in LeafPeek's data folder, so it persists between runs.
- **Run remotely**, as a server reading a window shared to a browser, the data is kept for the session and discarded
  afterwards. Persistence there may come later, with the public server app; for now it is stubbed out.

The plugin's web interface shows:
- a stream of the items scanned, with the context above;
- a search: the player looks an item up by name and sees its past scans (price history and the like).

Added by the owner on 2026-12-06: while a player shop is open, the overlay highlights items priced below their average,
with how much cheaper they are, as a percentage.

The owner named cozy.markets as inspiration for the data to collect (https://cozy.markets/items/169).
*(That page refuses automated readers, so it could not be read; the spec should ask the owner what they like about
it. Design section 16.1 describes what is known of cozy.markets' own reader, which reads the game's network traffic to
find the channel; LeafPeek must not.)*

## Parts

1. Detect the server and channel from the game's "change channel" window, and keep them in the core for the session
   (a prerequisite).
2. Read player-run shops.
3. The Market Analyzer plugin itself: recording, storage and its web interface.
4. A stub for keeping scans on the public server.

It also needs the map's name from the minimap (leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-read-the-map-name-from-the-minimap-checked-against-a-table-of-the-game-s-maps) and the complete item table (leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source).

## Constraints

- **The game rules hold** (design section 2): only pictures of the screen. The server and channel come from the
  window the game shows, never from network connections.
- **Other players' names.** Seller names are other players' names. They go only into the player's own data folder
  (locally), or are kept in memory for the session (remotely). They never go into the repository, and recordings
  that show them follow `docs/recordings.md` (CLAUDE.md).
