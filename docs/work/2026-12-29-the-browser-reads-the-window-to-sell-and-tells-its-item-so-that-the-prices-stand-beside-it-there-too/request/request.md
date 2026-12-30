In local development LeafPeek finds the window "To sell", tells which item it is for, and puts prices beside it. In a browser's pictures it does neither. Since players run LeafPeek only in the browser, they have no such prices.

## What stands in the way

- The window is not looked for in a browser's pictures (`rust/reader/src/to_sell.rs:57`).
- The dragged item is told by exact colours (`rust/reader/src/dragged_item.rs`). A browser sends brightness for every pixel, but colour only for blocks of four.

## What has to be recorded first

The window through Chrome's share of the game's window, at double size, on Windows and on a Mac, for several items, two of them alike; and the same moments with LeafPeek's own capture beside them. `leafpeek browser-check` keeps the browser's pictures. The plan of this item adds the collection tasks.

## References

- `2026-12-28-market-analyzer-the-market-values-your-last-price-and-the-npc-price-stand-beside-the-game-s-window-to-sell`
- `2026-12-29-players-run-leafpeek-only-in-the-browser-the-overlay-is-the-one-program-on-their-computer`, spec, section 7
