# Implement round 2

Branch `failed-write`, worktree `.claude/worktrees/failed-write`. Answers `review/round-1.md`, its four points and nothing more.

## What was done

1. **A visit that can never be stored loses no other at exit** (`main.py`, `_write_all`, `close`). An error that is not a refusal drops that
   visit, the rest are written, and the error is raised after them. The log's line counts the dropped visits with those still waiting.
2. **What waits is tried also on a still picture** (`main.py`, `step`), whether no new picture comes or a browser sends its last one again.
3. **A try after a refusal waits for a lock 1 second at most** (`Store.hurry`). The usual wait comes back (`Store.unhurry`) at the end of a
   try that wrote something and was not refused again. The spec and plan now say so.
4. **Tests**: 8 new cases in `tests/test_market_failed_write.py`, all with real locks where a lock matters.
   - Two each for points 1, 2 and 3.
   - One for a visit rejoined while it waits, and one for the parts of the own shop. Both compare the records with those of the same
     pictures and no lock.

With no failure nothing new runs: the list is empty, and the wait is never changed.

## Checks

- **Seen failing:** the six cases for points 1 to 3 failed before the fix. Those for point 3 failed only because the new names were missing, so
  they were also run against a `hurry` that changes nothing and with each of its two calls taken out: they fail then too.
- The other two passed at once, as the review found that behaviour right. Both fail when a visit handed over again is listed twice, and
  the one for the own shop also when the newest is written first.
- **The reviewer's 1,500 random sequences**, one process, on the final code: 0 different, 24,766 refusals.
- **The reviewer's other scripts:** the two good visits behind a bad one are kept at exit; the still picture's visit is kept. With 36 seconds
  of lock and no shop open the drawing stopped three times for 1.1 seconds, not twice for 5.5.
- The Market Analyzer's files, the price command, the scroll verdict and scrolling: 412 passed, then the one timing test alone.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings. The full suite was not run, as the brief asked.

## Merges tried, in a throwaway worktree, since removed

- `identical-pages` (e12c36f6): no conflict, 478 passed.
- `row-values` (eb7fdb92): the code has no conflict, 498 passed. **One text conflict** in the capability's description, which is a single line that
  both branches change. Keep the sentences of both. Round 1's commit already had it, although that round says there was none.

## What the spec or plan got wrong

- The spec said that each try can take 5 seconds and left that as it was. It now gives the 1 second, and names the stops as a risk.
- The spec did not say what happens while the picture stands still, or to good visits behind a bad one at exit. It does now (criteria 7 and 9 to 11).

## Records

- None changed. The capability's sentence and the release note from round 1 are still true.

## Not done

- While another program holds the database so that it cannot even be read, the panel's count of visits waits for it at each drawing, as before
  this item: 5 seconds each time, and now 1 second after a refused write.
- A whole disk that is full, and Windows, were not tried.
