# Implement round 1

Branch `failed-write`, worktree `.claude/worktrees/failed-write`.

## What was done

1. **`tests/test_market_failed_write.py`** (new): 14 cases for the spec's nine criteria, on a real database file that a second connection locks,
   or that SQLite's own page limit makes full.
2. **`store.py`**: `write` puts the visit's number back when an error leaves it. `hurry` shortens the wait for a lock before the last writes.
3. **`main.py`**: visits the database refused wait and are written in order. The panel says how many wait, and the log how many were lost at the end.
4. **Both waiting branches** merge without a text conflict, tried with `git merge-tree`. No branch was changed.

## Checks

- Against the old code: 11 of the 14 cases fail. The other three name what must stay, and each fails against a wrong fix:
  - the two for a visit that already had a number, when a failed write always clears the number;
  - the one for a visit that can never be stored, when every error makes a visit wait.
- With the fix: the Market Analyzer's files, the price command, the scroll verdict and scrolling: 398 passed, then the one timing test alone.
- On each trial merge, the Market Analyzer's files and the price command: 394 passed with `identical-pages`, 414 with `row-values`.
- `check-rules leafpeek/` exits 0. `tcw validate`: 0 errors, 0 warnings.
- The full suite was not run, as the brief asked.

## What the spec or plan got wrong

- The plan did not know that the host gives a plugin only 2 seconds to end, while a lock is waited for 5. The plugin would have been ended before
  it could say what was lost. `Store.hurry` was added, and the spec and plan now say so.
- The request supposes that any locked database causes the fault. Only a connection that reads does; one that writes stops the write earlier.

## Records

- `plugins/market-analyzer`: one sentence on visits that wait. No taxonomy term changed.

## Not done

- The QA plan is at the end of the spec and not posted, since the brief leaves comments to the orchestrator.
- A whole disk that is full was not tried, nor was Windows.

## Found, not repaired here

- While another program holds the database, each try stops the plugin's drawing for about 5 seconds, as before.
