# Market Analyzer: records again once a database that was locked at its start is free

When another program holds the database locked while the Market Analyzer starts, it waits 5.2 seconds, and then keeps the whole run in memory only. Nothing comes back when the lock ends, so all that is recorded in that run is lost at its end. The panel says so, and that a new start
is needed.

A lock that begins later is waited out since 23 December 2026: what was seen meanwhile is written once the database is free. A lock at the start should be treated the same way.

## Origin

A bug, found by the review of the branch `after-reviews-1223` on 23 December 2026 with a real lock, exclusive and write-only. It is older than that branch.

## References

- `leafpeek/plugins/market_analyzer/store.py`, where a store in memory takes the place of one that could not be opened.
- 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover, `implement/round-4.md`: how a lock is waited out later in a run.
