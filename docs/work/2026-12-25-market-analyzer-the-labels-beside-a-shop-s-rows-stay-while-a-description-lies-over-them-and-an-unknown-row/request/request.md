# Market Analyzer: the labels beside a shop's rows stay while a description lies over them, and an unknown row gets a "?"

The owner on 25 December 2026: "Can we change the market overlay to not hide the stats/hover and price information when an item is covered by an item detail pane? Basically all items, up to all six, in the shop rows should have price information next to them. If we haven't figured out what the item is due to something covering them, just put a "?" as a temp placeholder."

This is a new feature, and it replaces a decision of ours: until now the labels gave way to an open description.

## What it is taken to mean

1. **An open description removes and shortens no label:** percent, prices, own price, marks and names of price groups stand in their usual places, over the description.
2. **A row that is there but not known gets a "?"** until it reads. A row remembered from before keeps its labels. No "?" past the end of a list, beside an empty row, or where nothing says for certain that a row is there.
3. **As before:** nothing over the game's "To sell" dialog in the player's own shop, and labels keep off the lines that say what a scrolled piece costs to make.

## Origin

Asked by the owner while playing with the overlay.

## References

- `2026-12-24-on-the-game-s-overlay-the-market-analyzer-keeps-the-labels-of-rows-that-something-covers-if-a-count-speaks`: overlaps in part. It asks which covered rows are remembered, and whether a label may lie over the box. The second question is answered by the owner's words here; the first stays with it.
- `2026-12-22-market-analyzer-the-hovered-row-keeps-its-values-and-the-cost-to-make-stands-right-of-the-description`: worked out where a description's box begins, for the labels to keep off it.
- `2026-12-25-player-shops-a-row-that-is-partly-covered-is-read-from-the-letters-still-in-sight` (branch `covered-rows`): this change is built on it, since it touches the same code.
- `docs/design.md`, "Each row's recorded value and market value" and "Checks of equipment"
