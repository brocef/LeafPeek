# Implement round 2: gain messages

Answers review round 1. Commits 6bc0980 and the one after it.

1. **Finding 1:** an old line that is gone although it would normally still be readable now counts against a move of the stack. Tested with late pictures, and by leaving out each picture of `gains-bright-2` in turn: the total stays 1,012. The old code fails both tests.
2. **Finding 2:** lines that were not read again are ignored. Tested.

Since round 1, and before the review: a line whose fading is hidden by a bright background is not told again, and a new item's name is believed at once (commit 10ccb59). The EXP from messages equals the status bar's on `gains-bright` (641) and `gains-bright-2` (1,012), and all 8 meso gains that the inventory's total allows to check are right.

## Known limits

- Findings 3 and 4. On `gameplay-2026-12-03`, where many messages come at once, leaving out one picture still loses one or two messages in 29 of 846 cases, and repeats one in 3.
- About one item message in ten is missed on busy backgrounds.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 329 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
