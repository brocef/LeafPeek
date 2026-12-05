# Implement round 3: read the status bar at 1×

Answers review round 2 (`review/round-2.md`), in commit 2788c78. Each finding has a test that failed first.

1. A check's answer is turned into true or false where a mistake is caught, and a panel without a name is refused when its extension is made.
   Values must be of a kind that cannot change; lists and arrays are refused. This replaces round 2's "values can be arrays".
2. The search remembers places from which no name fits.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 198 passed, 4 skipped. `check-rules` and `tcw validate` are clean. The running game still reads correctly.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
