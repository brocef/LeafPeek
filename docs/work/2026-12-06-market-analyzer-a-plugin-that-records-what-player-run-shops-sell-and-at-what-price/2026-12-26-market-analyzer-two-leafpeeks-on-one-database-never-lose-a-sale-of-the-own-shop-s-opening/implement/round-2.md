# Implement round 2 (27 December 2026)

Answers the review of round 1, on the same branch and worktree.

## Done

1. **An opening that one LeafPeek sees later than 5 seconds after the other** was taken for a second one: 30 recorded for 20 sold. Now it is the other's opening if that was recorded since this LeafPeek last knew the shop to be stocked, and the shop was not seen being stocked again (`Store._opened_before`, `Visit.shut`). The record begins at the opening, and takes over what had sold until its own first look.
2. **A LeafPeek that stops looking** wrote once more that the shop was being stocked, also when the other had seen it open. Found by the new tests; it no longer does (`Store.stocks`).
3. **A sale lost when both start again** (seed 10337): as suspected. A start marks the other's record as finished while that has no rows, and the next visit was compared with it. Now it is compared with the last record with rows that saw the shop at the same time (`Store._compared_with`). It had nothing to do with the opening: it happens in any own shop.
4. **Tests** in `tests/test_market_two_writers.py`: late sights, second openings, records just begun, 15 cases of two LeafPeeks and a lock, and two real processes that write at once. 16 of them fail with the code of round 1. The one with two processes passes there, and fails with the version before.

## Test results

The 82 test files that name the Market Analyzer, in four parts side by side: 6,770 passed, 154 skipped, none failed.

| Random orders | Version before | Round 1 | Now |
|---|---|---|---|
| 2,400 with late sights, restarts and second openings: more than was sold | 495 | 486 | 0 |
| The same: less than one LeafPeek alone | 46 | 9 | 22 |
| 1,200 of these with a lock: more than was sold | not run | not run | 2 |
| The same: less than one LeafPeek alone | not run | not run | 10 |
| 2,880 of the reviewer's: either fault | not run | not run | 0 |

**One LeafPeek alone:** in 3,200 random evenings the visits, listings, sales, checks, slots and stocked shops are the same as with the version before.

## Open

- The 22 and the 2 above, in `2026-12-27-market-analyzer-two-leafpeeks-on-one-database-the-rare-orders-that-still-count-too-few-or-twice`. The 22 are more than the 9 of round 1: in the two new ones that were taken apart, the fault of point 2 had made a later look pass for an opening, which counts what sells in sight.
- When only one LeafPeek sees the shop being stocked again, the other goes on with the old shop, as it would alone, and both count what sells.
- Nothing ran on Windows, and the full suite did not run. Both are left to the merge.
