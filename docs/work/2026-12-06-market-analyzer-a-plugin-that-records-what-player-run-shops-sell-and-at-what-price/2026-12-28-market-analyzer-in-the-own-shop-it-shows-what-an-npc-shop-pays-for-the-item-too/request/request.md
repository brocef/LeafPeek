# Market Analyzer: in the own shop it shows what an NPC shop pays for the item too

While a player sets up their own shop, LeafPeek shows an item's market value. It should also show what the player gets for the item in an NPC shop, so that they see at once whether it is worth a place in the shop, and never ask less than an NPC pays.

## Origin

The owner, on 2026-12-28, in the Windows session, which passed it on: "Tell the mac agent that I want to follow-up the rust work with a small addition to the market analyzer: when the player is opening their own shop, in addition to showing hovered items' market value we should also show the NPC sell value (how much player gets selling to an NPC shop). Use the game db website to find prices."

The website is taken to be OSMS Data Explorer, the one source that the project uses (the owner's decision of 2026-12-26).

## What was found (2026-12-28)

- **OSMS has the price.** Its `items.json` (updated 2026-12-09, 2,451 items), which `tables update` downloads already, has a field `price`. LeafPeek leaves it out today (docs/game-data.md).
- **It is what an NPC pays the player, not what a shop asks.** In the owner's two recordings with an NPC shop, 51 of the 55 items on the player's side have exactly this price. None of the 16 items that the shop sells has it.
- **The other four:** Arrows for Bows and Arrows for Crossbows have no price at OSMS, and the game shows 0. Throwing stars get their price for the stack and more for each star: Kumbi 1,500 at OSMS, 1,527 with 44 stars and 1,920 with 700; Mokbi 1,000 at OSMS, 1,000 with 0 stars and 1,350 with 700. That fits 0.6 and 0.5 mesos a star; the other stars were not seen.
- **88 items have no price** at OSMS, such as quest items and a beginner's clothes. One has it as text ("Pink Jester", "1800").
- **5 names have items of different prices:** Blue Moon, Hero's Gladius, Lie Detector Test, Jr. Sentinel Shellpiece, Old Gold Watch.

## To be settled in the spec

- "Hovered items" can be a row of the own shop's list or an item in the inventory beside it, before it is put up. The wish makes the most sense for both.
- Where it stands on the game, where room beside a row is short, and on the page.
- What is said for a bundle, for throwing stars, and where the price is not known.

## References

- docs/game-data.md, docs/bundled-plugins.md ("Market Analyzer")
- `2026-12-22-market-analyzer-in-the-player-s-own-shop-show-each-row-s-recorded-value-and-market-value-on-the-game-too`: the labels beside the own shop's rows

Blocked by the switch: no new features go into the Python version, 0.4.0 is ready for its trial as it is, and the books compare the Rust plugin with Python until Python leaves.
