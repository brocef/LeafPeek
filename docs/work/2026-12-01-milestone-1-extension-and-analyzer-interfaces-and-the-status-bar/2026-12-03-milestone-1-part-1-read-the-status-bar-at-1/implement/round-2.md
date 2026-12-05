# Implement round 2: read the status bar at 1×

Answers review round 1 (`review/round-1.md`), in commit 94c52b6.

1. The bar behind a name or job must have its known colour in every row. Tests cover names from above and below, in four colours.
2. An extension whose reader or check does not say its values is refused when it is made, with a message. Values can be arrays.
3. The level area is wider, so a third tile gives no level.
4. Ctrl+C stops `leafpeek read` and `leafpeek events` on a recording with "stopped."
5. The search stops at the second possible name.
6. A test reads another extension alongside the status bar.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 181 passed, 4 skipped, which includes milestone 2 part 1's tests. `tcw validate`: 0 errors. The tests for findings 1, 3 and 5
failed before the fixes. The Ctrl+C test stopped the whole test run then, so the tests after it were first run with the fixes in place.
Rebuilding the templates changes nothing, and five recordings and the running game still read correctly.

## What the plan or spec got wrong

Round 1 said criterion 2 was met. Its test painted only full-height strips.

## Records changed

None.
