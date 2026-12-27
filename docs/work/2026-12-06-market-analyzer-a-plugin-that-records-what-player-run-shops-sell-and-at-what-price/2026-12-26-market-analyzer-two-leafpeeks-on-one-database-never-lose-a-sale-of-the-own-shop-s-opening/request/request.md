# Market Analyzer: two LeafPeeks on one database never lose a sale of the own shop's opening

When two LeafPeeks write to one database, the first record of an opening leaves out the sales that the other's record of the same opening holds (`Store._not_counted_yet`). It subtracts what the other record stored, which can have been reduced already, so a true sale can be lost: with a list scrolled to its end and stacks of 100, 90 and 45, one LeafPeek alone sees the last sale and closes first, the other writes last, and 45 are counted instead of 55, also after the next look. The function's own text ("whichever writes first") is wrong then, and no test covers that order.

A rewrite should never lower the total that the two records hold together. The next look can also count a sale twice (100 for 55), when it is compared with the record that missed it.

One LeafPeek alone is not affected. A second one on the same database needs another `--port`.

## Origin

A fault, found in the review of the whole version 0.2.0 on 2026-12-26 (2709a548). The code came with round 5 of `2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open`.

## References

- `leafpeek/plugins/market_analyzer/store.py`, `_not_counted_yet` — the place
