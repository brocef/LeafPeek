# Implement round 4

Written on 23 December 2026, on branch `after-reviews-1223` (worktree `.claude/worktrees/after-reviews-1223`). It answers a late code review of the merged work, not a rejection. Round 3 is on branch `records-1223`.

## What was done

1. **A locked database stops no drawing.** The earlier repair (17020e1d) covered one read of many.
   - **One place knows it:** every read goes through `Store._ask`. After a refusal, every read fails at once for 10 seconds, without asking. Then the next read asks again.
   - **Why there:** the drawing, the prices and the web page all read through the store. A catch around each read would have waited for the lock at each.
   - **What is drawn meanwhile:** marks, recorded prices, and prices worked out less than a minute ago. The panel and the page say that the records cannot be read. No verdict is made from prices that could not be read.
   - **A refused write stops no drawing either.** The panel's row about visits not saved and a line in the log say it.
   - **When the lock is gone,** the next try brings everything back. Visits that waited are written as before, also when the plugin ends right then.
2. **A visit dated later than now** speaks against a check and gives none. It does not count for the gap of 7 days. The earlier visits now go by their numbers, the order they were written in, so a newer visit is not overruled by an older one with a wrong date.
   - **Sales go by the numbers too** (`Store.previous`, `Store.sold`). Before, one sale was counted again at every visit until the wrong date had passed. In the sold table a piece could count twice, or a sale be lost.
   - **The numbers can be relied on:** no visit is ever deleted, and one shop's visits are written in order, also after refused writes (a new test plays it with three kinds of lock).
     `test_the_visits_count_in_the_order_of_their_times` said otherwise and was removed.
4. **The call of `hurry` in `_remember`** is gone. `Store._ask` makes it for every read, and a test fails without it.

For the item `2026-12-22-market-analyzer-the-hovered-row-keeps-its-values-and-the-cost-to-make-stands-right-of-the-description`:

- **3. The first row keeps its labels** when no row is read (`main._all_covered`). It needs the same seller, as many rows, the whole scroll bar read and unchanged, and a description that begins above the third row. `leafpeek/helpers/covered.py` is as it was.
- **5. `docs/design.md`** says where the cost to make stands.
- **6. A percent gives way to the lines of the cost to make,** as the other labels do. It is still drawn over an open description.

## Tests

- The lock in the tests is a real one, held by a second connection (`tests/test_market_history_refused.py`).
- The new tests for 1, 2, 3 and 6 failed on the old code, but for those that only guard what must stay.
- 25 rules of the new code were taken out, one at a time, and a test failed each time. Four had no test at first and got one.
- The plugin's tests, `tests/test_same_drawings.py` and five related files: 1,896 passed, 46 skipped. The full tests were not run, and nothing ran on Windows.
- **With SQLite's usual wait,** an exclusive lock: the first picture took 5.2 seconds, and each of the next 4 less than 0.01.

## What the plan or spec got wrong

- The spec of `2026-12-21-market-analyzer-after-a-failed-write-two-shops-can-be-stored-under-one-visit-number` lets the error of a refused write take the place of one drawing. That is no longer so, and its tests were changed.
- `spec/review-round-8.md` says that `Store.earlier` leaves a visit dated later out. It is kept now, and speaks against checks only.

## Left open

- **The first picture still waits up to 5 seconds,** and one picture in 10 seconds waits up to 1 second while the lock lasts.
- **Two readings still take a shop's newest visit by its date,** and no sale depends on them: the listed value (`Store.listings`, `prices._newest_by_shop`) and the own last price (`Store.own_listings`). After a visit dated later than now
  both show that visit's prices until its date has passed.
- With the first row's labels: a row that is taken out of the list while nothing is read cannot be seen.

## Records

No capability or term changed. The release note of this item has a line for 1.
