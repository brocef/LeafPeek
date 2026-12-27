# Implement round 1 (26 December 2026)

Branch `store-two-writers`, in the worktree `.claude/worktrees/store-two-writers`. The code is f985729a, together with the item on a lock at the start, since both change `store.py`. The first round, so it answers no rejection.

## Done

1. **The fault first,** by a script that plays all orders (below). Then the code, then `tests/test_market_two_writers.py`, 100 tests: run against the code before, 36 of them fail.
2. **The table `counted`** in `store.py`, and `Store._shared` in place of `_not_counted_yet`, as the spec says.
3. **Records:** `docs/design.md` (the own shop's opening), the capability `plugins/market-analyzer`, the release note.

## Test results

Every test file that names the Market Analyzer, 79 files, in the worktree: 6,672 passed, 154 skipped (Windows only, the owner's recordings, or the web library that is not built in this worktree). `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` finds nothing. The full suite and the Windows PC are left to the merge.

**Played orders,** with scripts outside the repository. An order is wrong when the total is less than the better LeafPeek alone counts, or more than was sold.

| | Before | After |
|---|---|---|
| 3,600 orders of looks, closes, restarts and looks again | 1,186 wrong | 0 |
| Random orders, some with two stacks, a list in sight whole, or a killed LeafPeek | 178 of 1,500 wrong | 0 of 8,000 |

**One LeafPeek alone:** in 3,000 random evenings the visits, listings, sales, checks, slots and stocked shops are the same as with the code before, value for value.

**Time:** with 3,000 records since one opening, a write takes 19 ms.

## What the plan or spec got wrong

- The first design took over all that the other record knew. Where that record had gone on after a visit began, a sale was still counted twice, in 576 of the 3,600 orders. Now what sold after the visit began is taken off (`_as_of`), and the spec says so.
- The spec was written after the code had been tried, so that its design is the one that the played orders confirm. No second person has reviewed it.

## Open

- An older LeafPeek beside a new one can still show the old fault.
- Other players' shops are as before: a LeafPeek that is killed while both have a visit of one open can leave a sale in both.
