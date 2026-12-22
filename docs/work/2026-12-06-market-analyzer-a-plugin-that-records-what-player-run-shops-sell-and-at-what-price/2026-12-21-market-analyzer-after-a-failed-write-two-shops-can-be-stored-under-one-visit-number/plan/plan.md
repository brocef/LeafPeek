# Plan

1. **`tests/test_market_failed_write.py`** (new, so that it cannot conflict with the waiting branches): one test or more for each of the
   spec's criteria. The locked database is a real file with a second connection, with SQLite's wait set to nothing so that the tests
   are quick. Done when they fail for the reasons the spec gives; those that name what must stay may pass.
2. **`leafpeek/plugins/market_analyzer/store.py`**: `write` runs inside a small context manager that puts the visit's number back when an
   error leaves it. One line of `write` changes. Two new methods, `hurry` and `unhurry`, shorten the wait for a lock after a refusal and
   before the plugin's last writes, and bring the usual wait back. Done when criteria 1 to 4 pass.
3. **`leafpeek/plugins/market_analyzer/main.py`**: the list of waiting visits, the 10 seconds after a refusal, the panel's row, and the last
   try in `close`, after `Store.hurry`. Done when criteria 5 to 11 pass.
4. Try merging with `identical-pages` and `row-values` using `git merge-tree`, which changes no branch. Done when neither has a new conflict.

## Documentation Sync

- `docs/release-notes/upcoming/<item folder>.md`: a note under `## Fixed` [User-Visible].
- `docs/capabilities/plugins/market-analyzer/`: one sentence in the description.
- No other entry fires: no command, setting, message, interface or design decision changes.

## Verification

- The Market Analyzer's test files pass, `check-rules leafpeek/` exits 0 and `tcw validate` has no errors.
- A full disk and Windows are not tried.
