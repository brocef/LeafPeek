# Read player-run shops: items for sale and sold, prices, quantities and the seller's name

Requested by the project owner on 2026-12-06, for the Market Analyzer (leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price).

## What and why

LeafPeek reads NPC shops (`reading/shops`, whose gaps say players' shops are not read). The Market Analyzer needs a
built-in reader for the shops players run, giving for each item:
- the item, named from the complete item table (leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source);
- its price and quantity;
- whether it is for sale or already sold.

It also gives the shop's seller name.

## Constraints

- Readings stay strict: a row that cannot be read for certain is None, never guessed (design 6.4).
- Recordings of player shops show other players' names. Only cropped, blurred panel areas may be committed (CLAUDE.md).
  The spec must say how tests check seller names without committing real ones, for example with generated pictures.
- Recordings of several kinds of player shop are needed. The owner makes them with the game open.
