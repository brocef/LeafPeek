# Market Analyzer: pages of the own shop from before and after a row was taken out never stand as one list

In the player's own shop a sale can be counted where nothing sold. It must not be.

**To reproduce:** an own shop of 14 rows, of which rows 7 and 8 are alike in item and price, with 5 and 20 left. Look at all three pages. Take out a row of the first page. Look at page 1 for one picture, then at pages 2 and 3, then at page 1 for longer. 15 are counted as sold.

**Why:** a changed first page is held until a second picture agrees. By then the later pages are taken in as they are after the change, and the finished part of the visit gets its old first page back beside them. It then stands for a list that never was, and the next part is compared with that.

**Wanted:** what is known of a finished part is the shop as it was at one time. The next part knows of the other pages only what was read since the change.

The same rule is broken in one more place, older than the counting by place: when the list becomes shorter in a picture in which the row that moved up does not read, `Listed` (`stocking.py`) keeps the count that stood in its place.

## Origin

A bug, found on 2026-12-27 while on the item about a last page like the first one. The first fault came with `2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not`; the version before it counts nothing here (tried by the Mac session).

## References

- `leafpeek/plugins/market_analyzer/visits.py`, `Visits._at_top`: where a part ends and the next begins.
- `leafpeek/plugins/market_analyzer/checks.py`, `Checks.hold`, `top_gone` and `_unknown_before`: the other places where older pages are kept or dropped.
