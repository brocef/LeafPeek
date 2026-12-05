# Implement round 3: Milestone 0 part 2, investigation findings

Answers review round 2 (`review/round-2.md`). Only text changed, in commit cdf78cb.

- **A.** The findings name `m0-p2-settings-2026-12-03`, frame 000039. Its picture was measured again: 1184 wide in a 1366 × 768 frame.
- **B.** Design 5.1: the screen's size may not be one of the game's sizes.
- **C.** Design 5.1: the claim covers the status bar's readers only; other panels need a rule that is not designed yet.
- **D.** Design 6.2: milestone 0 could not check this, because no screen here is tall enough.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 130 passed, 4 skipped. `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

Nothing new.

## Records changed

None.
