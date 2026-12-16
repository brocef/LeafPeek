---
verdict: accepted
judges: 3
---

# Review round 3

Reviewed at 80293163 (the changes since c5216e10) by the orchestrator.

The change is one block in `Layout.place`: a closed card's held height is cut back to the room's end at its column's end
(`max(height now, end - y)`), and an open "N more" card is no longer cut back there, so its held height only stops at what lies
below it. Plus corrected wording for `HOLD` and the criterion 2 test. This is exactly round 2's reviewer's checked one-line fix
for finding 1 and the decision for finding 2, so no further reviewer round was run.

- The reviewer's q2open.py gives 1 height change (round 2: 40); q2c.py gives a steady 163 from 1.0 s, then one change at 4.0 s.
- Two new tests, each shown to fail with its fix undone; test 14 updated to 163.
- Full suite in the worktree: 4066 passed, 112 skipped; check-rules exit 0; tcw validate 0 errors.

## For the owner at qa

- The core trade: a shorter card above a window, rather than the whole card below it (QA plan scenario 5).
- Decided in review round 1: the column's end follows the same rule, so a card there shortens in place (to 4 lines) instead of
  folding for 3 s; and the column hold no longer keeps a card past its column's end, so a card can go back to an earlier column
  and move on again at once.
- Separate, filed on the column-hold item: a card folded for room has no column hold, so its title bar can switch columns.
