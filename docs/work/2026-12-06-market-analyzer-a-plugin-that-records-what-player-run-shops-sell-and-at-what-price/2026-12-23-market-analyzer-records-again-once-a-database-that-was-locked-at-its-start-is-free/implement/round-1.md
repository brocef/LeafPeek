# Implement round 1 (26 December 2026)

Branch `store-two-writers`, in the worktree `.claude/worktrees/store-two-writers`. The code is f985729a, together with the item on two LeafPeeks, since both change `store.py`. The first round, so it answers no rejection.

## Done

1. **Tests:** `tests/test_market_locked_start.py`, 15 tests, the lock held by a second connection. With the code before, all 15 fail, most of them because the store is in memory.
2. **`store.py`:** a locked file gives a store that waits for it (`_locked`, `_open_awaited`). **`main.py`:** `_take_late` takes what the file says once it is open. **`visits.py`:** `told_late`, for a shop that was being stocked before the start.
3. **Records:** `docs/design.md` (while the database cannot be read), `docs/bundled-plugins.md`, the capability `plugins/market-analyzer`, the release note.

## Test results

Every test file that names the Market Analyzer, 79 files, in the worktree: 6,672 passed, 154 skipped (Windows only, the owner's recordings, or the web library that is not built in this worktree). `leafpeek check-rules leafpeek/` exits 0, and `tcw validate` finds nothing. The full suite and the Windows PC are left to the merge.

## What the plan or spec got wrong

- The request does not name the shops being stocked. They are read from the file at its opening, so a late opening would have compared such a shop with the last one and made up a sale. The spec has it as criterion 7.
- The tests were written after the code, not before it. They were then run against the code before, where they fail.
- The spec was written after the code had been tried, and no second person has reviewed it.

## Open

- The very first try still waits 5 seconds at the start, as before.
