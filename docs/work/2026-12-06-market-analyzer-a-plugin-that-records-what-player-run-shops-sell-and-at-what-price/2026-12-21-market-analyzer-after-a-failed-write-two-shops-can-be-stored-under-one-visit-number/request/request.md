# Market Analyzer: after a failed write, two shops can be stored under one visit number

`Store.write` (`leafpeek/plugins/market_analyzer/store.py`) sets `visit.number` for a new visit before the database has kept it. If that commit fails, the visit still has the number, and the database gives the same number to the next shop. When the first visit is written again, both shops' rows stand under one number.

**What goes wrong:** one shop's rows are deleted or mixed with another's, so listings, sales and the average of the listed prices can be wrong, and stay so.

Reproduced with a commit made to fail. A real failure needs, for example, a full disk or a locked database, so it is probably rare. But what it damages is the owner's records.

**Asked for**
- A visit takes its number only once the write is kept, or a failed write leaves the visit as it was.
- A test with a write that fails, then another shop, then the first one again: each keeps its own rows.
- Look for the same pattern in the rest of what a write changes (`changes`, `written`).

A bug. **It should be merged before** `2026-12-13-market-analyzer-count-every-page-of-a-shop-…`, whose new join would multiply such rows.

## Origin

The code review of that item, 2026-12-21.
