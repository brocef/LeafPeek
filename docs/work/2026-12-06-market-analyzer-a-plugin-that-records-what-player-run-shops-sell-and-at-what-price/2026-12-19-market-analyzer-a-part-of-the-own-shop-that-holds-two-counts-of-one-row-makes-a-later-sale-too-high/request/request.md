# Market Analyzer: a part of the own shop that holds two counts of one row makes a later sale too high

The player's own shop is cut into parts while it stays open, and each part is compared with the one before (`leafpeek/plugins/market_analyzer/visits.py`). When a row's count changes while the scroll bar is not read, one part can hold both counts of that row, as if they were two rows. A later sale is then counted too high.

It happened in 1 of 400 made-up own shops with a long list, with the code of 2026-12-19, and in 1 of 400 with a short list while the bar's new reading was tried without a change to `visits.py`. No real case was seen.

## Asked for

1. A made-up shop that shows the fault, as a test that fails today.
2. One row with two counts in one part is one row. Two rows that really show the same item at the same price with different counts stay two.
3. Nothing is counted twice, and no sale is recorded that did not happen. Say what is missed instead, if anything.

## Origin

Found on 2026-12-19 while the spec of the scroll bar item was measured. It makes the fault rarer, since the bar is then read more often, but does not remove it.

## References

- 2026-12-19-player-shops-read-the-scroll-bar-when-its-thumb-is-in-sight-though-something-covers-the-rest-and-know-a-list: changes the same file; this one comes after it.
- 2026-12-08-market-analyzer-compare-the-player-s-own-shop-while-it-stays-open-so-its-sales-are-recorded: where the parts come from.
