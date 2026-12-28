# Market Analyzer: the market values, your last price and the NPC price stand beside the game's window To sell

When a player puts an item into their own shop, the game opens a small window that asks for the quantity, the price for each and the size of a bundle, with a checkbox for selling in bundles. That is the moment at which they decide on a price. LeafPeek should show beside that window what helps with it: the market values, what they asked for the item the last time, and what an NPC shop pays.

## Origin

The owner, on 2026-12-28: "Do we have a screenshot of the little popup window that the player sees when they're adding an item to the shop? It's the one with three fields, quantity, price per unit, and bundle size (checkbox below if they want to sell in a bundle). If so, I'd like to show the price helper data (market price, previous sell price, NPC value) next to that popup".

## What is known

- Today it is the other way round: while something like this window covers three or more rows, the Market Analyzer draws nothing in the own shop (`under_dialog`, rust/market/src/analyzer/shop.rs), so that its labels do not cover the window.
- LeafPeek only shows the prices. It never fills in the game's window.

## To be settled

- Pictures of the window: the Windows session looks through its cuts of the stocking recording. If they do not show enough, a collection task asks for some.
- How LeafPeek knows which item it is about: whether the window names it, or whether it was the last one dragged or hovered.
- Whether the numbers typed into the window are read, for example to compare the price with the values while it is typed. Not asked for.

## References

- `2026-12-22-player-shop-reader-tell-when-a-window-of-the-game-lies-over-the-shop-such-as-to-sell`: the reader that says that the window is open
- `2026-12-28-market-analyzer-in-the-own-shop-it-shows-what-an-npc-shop-pays-for-the-item-too`: the NPC price, and the words for an item under the mouse

Blocked by the first: without it nothing says that the window is open or where it stands.
Blocked by the second: it brings the NPC price into the tables.
