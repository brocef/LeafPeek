---
verdict: accepted
judges: 2
---

# Review round 2

**Who reviewed:** the orchestrator, who wrote none of the code, read all of round 2's change against round 1's points. The independent reviewer of round 1 did not look again.

## Checks run

- Full run at 67423a7e, main included: 8487 passed, 154 skipped, **1 failed**; the timing tests 23 passed, 2 skipped.
- **The one failure is the folder's name, not the change.** `test_a_run_stops_before_any_test_when_leafpeek_comes_from_elsewhere` asserts that "failed" is not in its output, which holds this worktree's path, `failed-write`. The same commit in a folder named `visit-number`: all 5 tests of that file pass. In `failed-write` it fails again.
- `leafpeek/platform/` and the dependencies: no difference to main.
- By the worker on the final code, not run again here: the reviewer's 1,500 random sequences, 0 different; the Market Analyzer's tests with `identical-pages` and with `row-values` merged in.

## Round 1's points

1. **Exit: answered.** `_write_all` goes on after an error of a visit's own and raises it once the rest are written; the log counts dropped and waiting visits.
2. **Still picture: answered.** `step` tries what waits before that return.
3. **Waits: answered.** `Store.hurry` after a refusal, `unhurry` once a try has written and was not refused. With no failure neither is called before the exit.
4. **Tests: answered.** 8 new cases.

## Criteria

1 to 11 are met, each by a test in `tests/test_market_failed_write.py`, with real locked databases, or SQLite's own page limit for a full one.

**Not checked:** a whole disk that is full, and Windows.

**Capabilities:** `plugins/market-analyzer` says that a refused visit is kept and written later. That is what the code does.

**Known:** merging `row-values` later gives one text conflict in that capability's description; both sentences stay.
