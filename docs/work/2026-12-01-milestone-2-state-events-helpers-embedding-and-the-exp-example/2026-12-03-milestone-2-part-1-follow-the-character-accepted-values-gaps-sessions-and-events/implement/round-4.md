# Implement round 4: follow the character

Answers review round 3 (`review/round-3.md`), in commit 11aa1aa. Each finding has a test that failed first.

- **1.** Only a different name read in the deciding frame stops the level and EXP from deciding.
- **2.** Before the 30 seconds are over, only the current frame's answers count. If the status bar goes away for over 10 seconds during a check, the check
  starts afresh.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 223 passed, 4 skipped. `check-rules` is clean. Behaviours were broken on purpose, one at a time; four were not noticed at first, and tests
were added until all were.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
