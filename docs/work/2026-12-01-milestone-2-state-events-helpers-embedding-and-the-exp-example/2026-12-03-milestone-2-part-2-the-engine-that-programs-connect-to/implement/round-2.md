# Implement round 2: the engine that programs connect to

Answers review round 1 (`review/round-1.md`), in commit dca20a8. Each finding has a test that failed first.

- **1.** Closing the subscriptions does not wait for the thread it runs on.
- **2.** Whatever arrives after `stop()` is ignored.
- **3.** `start()` raises an error when the recording does not exist.
- **4.** A second `start()`, or one after `stop()`, says that an engine runs only once.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 245 passed, 4 skipped. `check-rules` is clean. `leafpeek read` and `leafpeek events` print the same as before on `m0-smoke-2026-12-01`.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
