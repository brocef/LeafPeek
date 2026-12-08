---
verdict: accepted
judges: 1
---

# Review, round 1

Separate read-only reviewer (tcw:reviewer). Market Analyzer tests 26 passed; check-rules and tcw validate clean; criteria
2 to 5 fail against the old code, criterion 5 fails with joining turned off. The plain case is kept; the store handles a
reopened visit correctly (no duplicated listings, `Store.previous` still the visit before).

Belongs to this change, done after the report:
- A. No test showed what the sold-row count adds (forcing it to 0 passed every test). Added
  `test_a_sold_row_counts_where_the_stock_shows_no_drop`.
- B. Reopening chained without limit: a look every 50 seconds for 10 minutes made one visit and no sales. A visit is now
  reopened only while it began less than `LONGEST` = 300 seconds ago; `test_a_shop_looked_into_every_minute_is_still_
  compared_now_and_then` gives the 3 Opal sold and fails without the limit. The Gaps now say so, and that a visit which
  sees a stock change keeps both counts.

Needs a separate change: the seller taking stock back can count as a sale (named in the Gaps; the whole-list reading may
close it); the own-shop mark (the item for it, 2026-12-08-read-the-player-s-own-shop-too-..., should work the mark out
when a visit is written, and add the column to existing databases).

Market Analyzer tests after the additions: 28 passed.
