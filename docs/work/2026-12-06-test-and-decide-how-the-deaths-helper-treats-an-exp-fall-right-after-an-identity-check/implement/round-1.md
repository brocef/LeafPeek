# Implement, round 1

Done on the Mac by the planning agent, on branch `deaths-after-identity`, following the plan's three steps.

## Step 1: tests for the cases that stay (commit c275926)

`tests/test_helpers.py` gains the helpers `misread_name`, `deaths_of` and `fall`, and these tests, which passed before any
change to `leafpeek/`:
- `test_hp_out_of_sight_before_an_identity_check_still_counts` (covered, and 12 frames without a picture);
- `test_a_death_during_an_identity_check_with_hp_still_0_after_it`;
- `test_a_character_dead_when_switched_to_is_not_announced`;
- `test_a_death_right_after_a_switch_is_announced_once_in_the_new_stint` (HP 150 of 200);
- `test_a_level_up_across_an_identity_check_is_no_death`;
- `test_a_death_while_the_name_cannot_be_read_ends_the_stint_without_a_death`;
- `test_a_death_hidden_in_a_long_identity_check_is_announced` (u_pause, u_hidden, u_long, u_long_probe);
- `test_a_level_up_and_a_death_in_one_identity_check_show_only_the_level_up`;
- `test_a_check_cut_short_by_a_lost_window_does_not_last_into_the_next_stint`.

`tests/test_helpers.py`: 37 passed.

## Step 2: the rule (commit da4237e)

`leafpeek/helpers/deaths.py`: `SHORT_CHECK = 2.0`. `_check_began` is set in `__init__` and in `_start()`, remembered at
`identity_check_started`, and used at `identity_check_ended` with outcome `same_character` to put `_hp_unseen` back when the
check lasted 2 seconds or less. New tests: `test_an_exp_fall_after_a_misread_name_with_hp_shown_throughout_is_no_death`
(0 and 480 frames) and `test_an_identity_check_of_up_to_two_seconds_hides_no_death` (6, 7 and 8 frames).

With the new tests and the old helper, 4 failed: both parameters of the first test, and 6 and 7 frames of the second. With
the new helper, `tests/test_helpers.py`, `tests/test_progression_tracker.py` and `tests/test_state.py` passed (136).

Manual checks, each undone afterwards (the file was copied before and restored after; `git diff` shows only the step's
change):
- `SHORT_CHECK = 0`: 4 failed, the same four as with the old helper (criteria 1 and 2 at 6 and 7 frames).
- `SHORT_CHECK = float("inf")`: 5 failed: the four cases of `test_a_death_hidden_in_a_long_identity_check_is_announced` and
  the 8-frame case of the boundary test.
- The reset of `_check_began` removed from `_start()`: nothing raised (it is also set in `__init__`) and all 42 passed,
  including the lost-window test, as the plan expected: every `identity_check_ended` follows its own
  `identity_check_started` in the same stint. The reset is kept.

## Step 3: the records

- `docs/design.md` 8.3: the "alive → dead" row names the exception, and a new bullet gives the rule, why 2 seconds, how it
  relates to `GAP`, and what is given up. The `across_gap` bullet is unchanged.
- `docs/capabilities/helpers/deaths/tcw-capability.yaml`: Gaps add the two limits. Status stays Partial.

## Checks

Whole suite: 2532 passed, 45 skipped (6 min 48 s). `leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors.
