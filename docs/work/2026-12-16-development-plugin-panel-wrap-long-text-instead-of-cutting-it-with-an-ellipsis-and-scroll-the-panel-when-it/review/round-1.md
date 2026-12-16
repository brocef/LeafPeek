---
verdict: rejected
judges: 1
---

# Review round 1

Reviewed at a76383c3 by a read-only reviewer agent (tcw:reviewer), checked by the orchestrator. Criteria 1 to 17, 20 to 22
and 24 to 26 are met; 18, 19 and 23 need the game and are qa checks. Full suite in the worktree: 4158 passed, 112 skipped;
check-rules exit 0 (none of the forbidden input calls in the added lines); tcw validate 0 errors.

Rejected for one finding that belongs to this change:

1. `tests/test_overlay_layout.py`, `test_at_the_bottom_a_card_that_loses_lines_still_shows_a_full_window_to_its_last_line`:
   its second assertion, `len(shown) == len(_shown_rows(screen.now(...)))`, compares one drawing with itself and can never
   fail. It should compare with the number of rows the window showed before the card lost lines (14), so the test fails if
   the window stops being full. The behaviour itself is right (shown by
   `test_a_position_past_the_end_draws_the_last_full_window` and `last == "row 34"`).

Noted, not a defect: red and green Development rows now show their tone's mark (a cross or a check), since `mark` defaults
to `auto`. The spec did not ask for it; the owner judges it at qa.

Not confirmed here: the speed figures, and the Windows behaviour on a real PC; both are left to qa by the implement round.
