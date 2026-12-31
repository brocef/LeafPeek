---
verdict: accepted
judges: 1
---
# Review, round 1

The statements of the spec, which has no list of criteria, were checked by an agent that did not build the change, on 4d4361793 on a Mac. It ran `cargo dev test picture reader market screen overlay web dev` (723 passed, 0 failed, 11 left out). The same agent then wrote the one missing test and the corrections, which the orchestrating session read. The verdict is that session's.

| Statement | Result | Evidence, in `rust/screen/tests/dock.rs` |
|---|---|---|
| The name hides and shows the card and the marks | met | `a_press_on_the_name_hides_the_card_and_the_marks_and_another_shows_them` |
| It is the same switch as "Show on game" | met | `the_name_and_show_on_game_are_one_switch` |
| It is remembered, and apart from folding | met | `what_is_hidden_and_what_is_folded_are_kept_apart_and_outlast_a_restart` |
| The name of a plugin that is off opens the settings | met | `the_name_of_a_plugin_that_is_off_opens_the_settings_window_at_it` |
| A problem's notice stays | met | `a_plugin_that_runs_with_a_problem_is_hidden_and_its_notice_stays` |
| The power sign, its colours, one message | met | `the_power_sign_turns_a_plugin_off_and_on_and_shows_that_it_waits` |
| The wait ends after 5 seconds | met | `a_plugin_that_does_not_start_or_does_not_answer_can_be_turned_on_again` |
| A fixed place in the dock | met | `a_plugin_keeps_its_place_in_the_dock_whatever_it_draws` |
| A dock without room | met | `plugins_with_no_room_in_the_dock_are_behind_a_button_and_settings_and_hide_stay` |
| A paler name for a hidden plugin that is off | met | `the_name_of_a_hidden_plugin_stays_paler_while_it_is_off`, new, seen to fail with a planted fault |
| A press on the dot does what the name does | met, after the spec was corrected | `a_press_meant_for_one_never_does_the_other` |
| Python's books and `rust/link` are unchanged | met | The comparisons agree; no commit of the item touches either |

- **On Windows** the live test of the buttons passed on 230ad1469.
- **Records:** `apps/overlay` says what the code does. Its check at the move out of implement was passed over by force, since that stage was entered only after the change was in `main`; `git diff 75ce19b57 main -- docs/capabilities/apps/overlay` shows the change.
- **Pictures:** the four new ones in `docs/screenshots/` were looked at in full size by a second reader, as their README asks. Every player's name, each shop's title and all chat are under full black.

**Not on record, and accepted so:** the cost of the added windows on a Mac, and the planted faults of the plan's step 5. The first would show in play as a slower overlay, for which qa looks. The second concerns tests that exist and pass.

**For qa:** the dock in the real game, above all whether the power sign is hit by mistake.
