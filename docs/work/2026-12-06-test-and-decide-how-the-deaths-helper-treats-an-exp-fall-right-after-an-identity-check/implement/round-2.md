# Implement, round 2

After the code reviews: the coordinator's adversarial code reviewer and the Windows session's reviewer both said the change
can be merged. These small changes came from them:

1. `docs/capabilities/helpers/deaths/tcw-capability.yaml`: the gaps sentence now says "inside an identity check of 2 seconds
   or less that finds the same character".
2. `test_a_check_cut_short_by_a_lost_window_does_not_last_into_the_next_stint` is renamed to what it pins,
   `test_a_death_after_a_window_lost_during_a_check_is_announced_in_the_new_stint`. Its docstring says it is a regression
   pin that cannot fail if the reset in `Deaths._start()` is removed (round 1's manual check showed this).
3. New test `test_an_exp_fall_held_before_a_check_and_confirmed_as_it_ends`: an EXP fall held before the check is confirmed
   in the same observation that ends it (the test asserts that frame has both `identity_check_ended` and
   `exp_progress`). With HP 100 in that frame, no death; with HP 0, `died` (exp_lost 100) then `revived`.
4. Filed separately, low priority: `2026-12-13-the-deaths-helper-measures-hp-out-of-sight-between-frames-that-arrive-far-apart` (HP out of sight between frames that arrive far apart; a check's
   length is measured from its start frame, not from the last frame where HP was seen).

Checks: `tests/test_helpers.py`, `tests/test_progression_tracker.py` and `tests/test_state.py`: 138 passed.
`leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
