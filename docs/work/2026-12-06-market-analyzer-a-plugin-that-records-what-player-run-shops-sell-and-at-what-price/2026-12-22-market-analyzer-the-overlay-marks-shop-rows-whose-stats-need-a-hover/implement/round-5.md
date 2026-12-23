# Implement round 5

Written on 23 December 2026, on branch `after-reviews-1223` (worktree `.claude/worktrees/after-reviews-1223`). It answers the code review of 7e904e82, which is not a rejection.

## What was done

1. **A wrong date no longer makes one sale two** (`store.Dates`, used by `same_shop`).
   - **The rule:** a date that steps back, or more than 7 days forward, is a gap or a change of the clock. It was the clock where two visits, one on each side, are dated within 7 days of each other, less the days that passed in small steps between them.
   - **The time now** counts as the last visit. So a last date that is too late is known as soon as the clock is right.
   - **A sale first seen on a wrong date** has the date by the clock of the visits around it. Otherwise it was lost from the days looked back on, or stood in the future.
   - `Store.previous` is as it was: it takes the last visit by its number and asks no date.
2. **While the records cannot be read, no label says that there are none.**
   - **A row** whose prices could not be read has its recorded price without `-` and `market -`. So has equipment while its shop's earlier visits cannot be asked for.
   - **The panel** gives no count of deals then, since "0 good deals" would be as untrue.
   - **The web page** already said "the records cannot be read now" at the value. Its line about "–" in the column "Deal" now gives that reason too.
   - **"clean, average"** says nothing untrue. As a name it comes from the hover, and its line with a price is left out while that price cannot be read.
   - **The red line** stands in the drawing in which the lock begins.
3. **A deal counts though its percent gave way to the cost to make.** Every other reason for a hidden percent counts as at 90592003: the same function is asked without those lines.

## What the rule of 1 gets wrong

- **Wrong dates before all others,** or up to now, look like a true gap. A sold row that still stands then counts again.
- **A true gap within a time of wrong dates** can be taken for two.
- **A wrong date within 7 days of one across a true gap** hides that gap, and a sale after it can be missed.
- **A sale on a wrong date just before a true gap** keeps the wrong date.
- **A clock that was wrong and set right again** can hide up to 7 days each time. Together they can pass 7, and a sale counts twice: days 101, 77, 83, 84, 90, 123. So "none was split" below holds for smaller steps only.
- **A sale whose corrected date is inside the days looked back on** is missed where every right visit is older than that: `Store.sold` picks the sellers by the dates as written. `main` missed it too.
- **Time** grows quickly with the true gaps of one seller: 356 ms for 200 visits, each 8 days after the last. That is four years of records.

## Tests

- The tests for each of the three failed on the old code, but for those that only guard what must stay.
- 21 rules of the new code were taken out, one at a time. Five had no test that failed. Four got one, and the fifth was needless and is gone.
- 4,000 made-up histories of each kind: with one time of wrong dates between right ones and no true gap, none was split.
- The plugin's tests, `tests/test_scroll_verdict.py`, `tests/test_same_drawings.py` and `tests/test_price_command.py`: 1,790 passed. The full tests were not run, and nothing ran on Windows.

## What the plan or spec got wrong

- Round 4 said that a far date is no gap. That held for a date that is too late, and not for one that is too early.

## Left open

- **A lock at the plugin's start** leaves the whole run in memory only, as before. The player is told.
- **A lock over a whole later visit** can cost a sale its stats. Its price and count stay.
- **Noticed sales and listings** (`Store.sales`, `Store.listings`), from which items that need no hover have their prices, still go by the dates as written.

## Records

No capability or term changed. `docs/design.md` has the rules, and the release note's line on the clock is worded anew.
