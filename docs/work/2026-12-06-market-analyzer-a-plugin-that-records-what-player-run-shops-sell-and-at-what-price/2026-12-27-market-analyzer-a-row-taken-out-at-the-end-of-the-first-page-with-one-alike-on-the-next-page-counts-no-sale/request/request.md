# Market Analyzer: a row taken out at the end of the first page, with one alike on the next page, counts no sale

In the player's own shop, slots 6 and 7 hold the same item at the same price, and slot 7 has fewer left. When slot 6 is taken out, slot 7 moves up into its place. That looks like a sale from slot 6 and is counted as one.

**To reproduce:** 14 rows, slots 6 and 7 alike with 20 and 5 left. Look at pages 1, 2 and 3, stay away for 65 seconds, look at page 1, take out slot 6, look at page 2, then at page 1. 15 are counted, and nothing sold. In the first part since the opening it happens also when every page was seen while the shop was stocked.

**Known so far (2026-12-27):** 360 built cases, all with such a pair. Made up in 150 before sales by place, 154 with it, 138 with the mend of the own shop's parts. A trial that took any change at slot 6 for a possible move, and that remembered every item of which the shop once had two rows, left 68 of 360 and found about 1 in 100 fewer true sales in the own shop. It was not kept.

**Wanted:** the change at slot 6 is a sale only when nothing known says that slot 7 can have moved up. The pages of the visit before can say what slot 7 was.

For the Rust version of the Market Analyzer, not for the Python one.

## Origin

Finding 1 of the review of `2026-12-27-market-analyzer-pages-of-the-own-shop-from-before-and-after-a-row-was-taken-out-never-stand-as-one-list`. The fault is older than that item and than sales by place.

## References

- `leafpeek/plugins/market_analyzer/visits.py`: `rows_moved_up` (the last places in view), `Visits._at_top`, `Watched.take`.
