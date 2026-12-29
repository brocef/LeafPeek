# Market Analyzer: a shop whose seller cannot be read still gives its prices to the market values

Where a shop's seller does not read, its rows are shown, but nothing of them is recorded. The owner wants the prices kept all the same, in their words: "We can still read the shop contents though, as the item prices are valuable data, we just can't save it with respect to a player's name".

So the rows that read are recorded as prices seen, without a seller, and count towards the market values.

## For the spec to settle

- **The same shop seen twice.** Today the seller tells whether a shop was seen before. Without one, a second look at the same shop must not count its rows again as new ones.
- **The name comes later,** for example from the window Character Info: what was recorded without a name then belongs to that seller, once and not twice.
- **Sales.** They come from comparing two looks at one seller's shop, so without a name none are recorded, unless the spec finds a safe way.
- **The player's own shop** can also have its name unread. Its prices must not count as another player's.
- **What the page and the overlay say,** in place of "nothing is recorded".
- It changes a decision of the item `2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows` (at qa), whose third goal is that nothing more is stored.

## Origin

The owner, in the Windows session on 28 December 2026, while trying 0.4.0 in the game: a shop whose seller's name the game cuts at both ends.

## References

- `2026-12-28-player-shops-a-seller-s-name-that-the-game-cuts-at-both-ends-is-taken-from-the-window-character-info`: gives such a shop its name with one click, and tells the player so. Neither item waits for the other.
- `2026-12-24-market-analyzer-a-player-s-shop-whose-seller-cannot-be-read-still-shows-its-rows`: shows the rows today.
- Recording `shop-seller-name-20261228`, in the data folder of the Windows computer only, since it shows players' names.

No blockers.
