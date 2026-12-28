# The Python tests of the engine

Where each test function of this part is covered. "Case" means a line of `engine.jsonl.gz`; `f:` names its function, and the case has the test's name, with its parameters where it has some. "Runs" are the lines of `engine_runs.jsonl.gz`: the whole engine over made pictures, compared after each observation in its events, values, areas, unread parts, reading status, times, wishes to the sender, pace and log. `rust/engine/tests/` and the tests inside `rust/engine/src/` are Rust's own.

## Covered by cases of their own name

`tools/answers_engine.py` runs these files and writes down what each test does with the engine's parts. Python then answers the same steps alone, and Rust is compared with that after every step, also with what the test does not look at. The book has a choice of them; `answers_engine.py tests <file>` writes every one, and all were compared.

| File | Tests with cases | Not covered so |
|---|---|---|
| `tests/test_state.py` | 56 of 64, f:engine_state | "Rules that no panel of LeafPeek has", at the end |
| `tests/test_parts_state.py` | 2 of 8, f:engine_state | The other six have values of their own. The same rule: f:engine_state "random …", which names values that were not looked for or not needed |
| `tests/test_whereabouts.py` | 132 of 146, f:engine_whereabouts | Those on the owner's recordings, left out on purpose (`owner_data`); the brightness of play and the minimap's name: `before-play.jsonl` and the Runs; two about the tests' own made evenings |
| `tests/test_channels_under_box.py` | 3 of 8, f:engine_whereabouts | The reading of the ring: `before-play.jsonl` |
| `tests/test_before_play.py` | 20 of 36, f:engine_before_play | The reading of the book: `tests-before-play.md` |
| `tests/test_asking.py` | 34, f:engine_asking | none |
| `tests/test_reading_status.py` | 9 of 10, f:engine_rate | `test_a_new_engine_is_waiting`: the first step of the Runs |
| `tests/test_picture_rate.py` | 10 of 29, f:engine_state | The capture's pace: below. The visits: the Market Analyzer. The setting: the host |
| `tests/test_events_command.py`, `tests/test_gains.py` | 4 of 5 and 35 of 39, f:engine_state | The commands' and the helpers' |
| `tests/test_learning.py` | 38 of 42, f:engine_learner, f:engine_learned | `test_no_item_of_a_recording_is_learned_wrongly`: the owner's recordings; `test_a_list_that_cannot_be_read_is_left_alone`: `rust/leafpeek/tests/run.rs`: `a_held_list_of_learned_items_is_told_and_left_alone`; the two under the hand: the inventory's |
| `tests/test_items.py` | 20 of 34, f:engine_learner, f:engine_learned | The damaged list: f:engine_learner, `test_a_damaged_list_is_kept_and_a_new_one_begun`; f:engine_learned, `test_a_damaged_list_is_left_as_it_is_and_what_was_read_before_stays[half written]` and `[not text]`; `rust/engine/tests/damaged_list.rs`: `an_earlier_damaged_list_is_never_replaced`, `a_damaged_list_that_cannot_be_moved_aside_is_not_written_over`; the tables and kept pictures: `tests-inventory.md` |
| `tests/test_shared_pictures.py` | 23 of 28, f:engine_learner, f:engine_learned | The tables': `tests-inventory.md` |
| `tests/test_party_quest_reading.py` | 22 of 35, f:engine_pointing | The inventory's |
| `tests/test_samples.py` | 10 of 14, f:engine_samples | Below |
| `tests/test_inventory.py`, `test_browser_cooldown.py`, `test_curly_apostrophe.py`, `test_game_tables.py`, `test_windows_bold.py` | 9 tests that learn something | The readers' and the tables' |
| `tests/test_exp_need.py` | none | f:engine_need "random …", with percentages at each limit; `exp_need.rs`; 200,000 pairs were compared on 2026-12-27 |

## tests/test_engine.py

| Test | Where |
|---|---|
| `test_the_example_in_the_design` | `running.rs`, `a_function_and_a_subscription_get_the_events_of_a_recording` |
| `test_two_engines_at_once_give_the_same_events_as_each_alone` | Not needed: an engine shares no variable with another one, only tables that never change. Cargo runs the tests with engines side by side |
| `test_the_running_game_is_followed` | `running.rs`, `the_capture_keeps_the_pace_that_holds_and_searches_every_two_seconds` |
| `test_a_missing_permission_is_explained_at_the_start` | `running.rs`, the same name |
| `test_stop_returns_soon_while_a_capture_is_waiting` | `running.rs`, `stop_returns_soon_while_a_capture_and_a_function_are_stuck` |
| `test_an_error_gives_a_problem_event_and_the_engine_carries_on`, `test_the_engine_pauses_after_an_error` | `running.rs`, `an_error_gives_one_event_and_the_engine_carries_on` |
| `test_a_recording_gives_its_failures_too` | Runs (`capture_paused`, `capture_resumed`, `stint_ended`); the reading of a recording belongs to `recordings` |
| `test_pictures_that_keep_failing_are_explained_once` | Runs |
| `test_helpers_run_in_the_engine` | The helpers' f:helper_events; that names are looked up: `running.rs`, `a_helper_that_does_not_exist_is_refused` |
| `test_a_function_can_stop_the_engine`, `test_stopping_while_a_picture_is_taken_changes_nothing`, `test_an_engine_runs_once` | `running.rs`, the same names |
| `test_a_recording_that_does_not_exist_is_refused_at_the_start` | `running.rs`, `what_is_missing_is_said_at_the_start_which_can_be_tried_again`; the file itself belongs to `recordings` |
| `test_an_engine_told_its_pictures_come_from_a_browser_reads_them_as_such` | Runs, `browser` true and false (the areas say it) |
| `test_host_process_passes_browser_to_its_host_and_engine` | The host's |
| `test_an_item_another_program_learns_meanwhile_is_named_in_the_next_picture`, `test_learned_items_are_used_only_for_a_browser_s_pictures_and_only_when_their_folder_is_named` | Runs with `items`; f:engine_learned |
| `test_learned_items_that_cannot_be_used_do_not_stop_the_reading` | Runs with a damaged list. An error in the middle of `refresh`, as the test plants it, has no counterpart: it returns nothing that can fail |
| `test_the_kept_picture_holds_what_was_read_from_it`, `test_a_stalled_engine_never_hands_out_an_old_picture` | `running.rs`, `the_kept_picture_holds_what_was_read_and_goes_when_it_is_old` |
| `test_a_moment_without_a_picture_keeps_it_until_the_window_goes_or_two_seconds_pass` | `running.rs`, the same name |
| `test_nothing_is_kept_before_the_first_picture_or_by_default`, `test_stopping_the_engine_drops_the_kept_picture`, `test_an_analysis_that_ends_after_stop_keeps_nothing` | `running.rs`, `nothing_is_kept_by_default_or_after_stop` |
| `test_each_input_tells_the_time_on_its_own_clock` | `inputs.rs`, `a_replay_can_keep_the_recorded_pace` and `that_pictures_stopped_is_told_every_three_seconds` |
| `test_pictures_handed_over_wait_four_deep_by_default_and_the_oldest_goes`, `test_with_one_waiting_a_newer_picture_replaces_the_one_that_waits` | `inputs.rs`, `the_oldest_goes_when_too_many_wait` |
| `test_a_picture_marked_as_sent_again_confirms_nothing` | f:engine_state, `test_state` with the same rule; Runs with `again` |
| `test_a_picture_sent_again_is_new_when_the_engine_never_read_the_one_it_repeats` | `inputs.rs`, `a_repeat_is_new_when_the_engine_never_read_what_it_repeats` |
| `test_a_picture_sent_again_that_overtakes_its_first_copy_is_new`, `test_a_repeat_that_overtakes_its_first_copy_is_new_however_that_one_ends`, `test_submit_returns_the_pixels_also_when_a_newer_picture_overtook_it` | `inputs.rs`, `a_repeat_that_overtakes_its_first_copy_is_new_however_that_one_ends` |
| `test_a_picture_that_was_refused_is_not_the_one_a_repeat_means` | `inputs.rs`, `a_refused_picture_is_not_what_a_repeat_means` |
| `test_a_repeat_means_the_newest_picture_though_an_older_one_is_still_being_unpacked`, `test_after_several_that_were_refused_at_once_a_repeat_means_the_last_one_taken` | `inputs.rs`, the same names |
| `test_submit_returns_the_pixels_it_took_so_that_they_can_be_handed_over_again` | `inputs.rs`, `a_repeat_that_overtakes_…`; that the sender cannot change them afterwards is said by their type (`Arc<Pixels>`) |
| `test_a_waiting_picture_is_polled_without_waiting` | `inputs.rs`, `that_pictures_stopped_is_told_every_three_seconds` |
| `test_the_engine_takes_one_picture_and_says_a_repeated_error_once` | `running.rs`, `one_observation_can_be_taken_without_a_thread` and `an_error_gives_one_event_and_the_engine_carries_on` |
| The twelve of the status bar at another scale, from `test_a_covered_or_absent_status_bar_is_never_called_unsupported` to `test_a_problem_that_names_no_panel_is_still_a_notice` | f:engine_display; f:engine_state; Runs with the pictures `scale-*`. What a page or a command makes of the notice belongs to the host and the commands |
| `test_a_picture_sent_in_parts_that_does_not_look_for_the_bar_ends_no_count` | f:engine_display, with `not_looked_for` |
| `test_the_game_s_sizes_are_the_platform_layer_s` | The host's: the player is told of UI Size there |
| `test_a_notice_whose_picture_failed_is_given_at_the_next_picture` | By reading: the steps after the count return errors that are logged, so none of them can end the picture. The notice is still noted only when its events go out, as in Python |

## tests/test_subscriptions.py, tests/test_samples.py

| Test | Where |
|---|---|
| All six of `test_subscriptions.py` | `subscriptions.rs`, a test for each |
| `test_an_unread_name_over_a_known_row_is_kept_once`, `test_an_improved_item_s_orange_name_is_never_kept`, `test_nothing_is_kept_outside_development_mode_or_on_the_shared_set`, `test_an_unread_name_on_the_shared_set_is_not_kept`, `test_pictures_from_a_browser_are_not_kept` | f:engine_samples |
| `test_a_line_is_kept_only_when_the_frame_before_showed_it_too` | f:engine_samples; `samples.rs`, `a_line_is_kept_when_two_pictures_in_a_row_show_it_and_once` |
| `test_a_failure_to_keep_never_stops_the_reading`, `test_a_folder_that_cannot_be_written_is_tried_once_and_said_once` | `samples.rs`, the second name |
| `test_an_unexpected_error_is_logged_as_a_defect_and_samples_go_on_being_kept` | `samples.rs`, `a_defect_is_said_once_and_samples_go_on_being_kept` |
| `test_a_slow_disk_never_holds_up_the_reading`, `test_a_broken_sample_is_skipped_and_said_and_sampling_goes_on` | `samples.rs`, the same names |
| `test_a_sample_s_description_is_written_whole_or_not_at_all` | `samples.rs`, `a_broken_sample_is_skipped_and_said` (no `.part` is left); written beside its place and renamed, by reading |
| `test_no_more_than_the_most_are_kept` | By reading: the number is a constant (500) in both |
| `test_the_host_keeps_samples_only_with_a_collector` | The host's |

## tests/test_channel_hurry.py, tests/test_picture_rate.py, tests/test_reading_status.py, tests/test_capture_loop.py

| Test | Where |
|---|---|
| The eleven of `test_channel_hurry.py` from `test_pictures_come_twice_as_often_while_the_channels_are_shown` to `test_after_an_error_a_brief_failure_does_not_begin_it_again` | `running.rs`, `pictures_come_twice_as_often_while_the_channels_are_shown`; Runs through the story `entering`, where the answer has what the input was asked for |
| `test_the_engine_asks_when_the_screen_begins_and_ends_and_not_at_each_picture` | Runs (`hurry`) |
| `test_at_2560_by_1440_it_never_asks` | f:screen of `before-play.jsonl`; the engine asks only where the book fills the picture (`fills`), by reading |
| `test_it_ends_when_leafpeek_stops`, `test_a_stop_while_the_first_picture_of_the_channels_is_read_ends_it_too` | `running.rs`, the end of the same test |
| The others of `test_channel_hurry.py` | The host's and the commands' |
| `test_the_capture_takes_four_a_second_until_told_otherwise`, `test_a_slow_engine_gets_fewer_pictures_and_none_that_waited` | `running.rs`, `the_capture_keeps_the_pace_that_holds_and_searches_every_two_seconds` |
| The settings of `test_picture_rate.py` | The host's; the values at a slow pace are cases of their own name |
| `test_reading_status.py` | f:engine_rate; the status itself in every step of the Runs |
| `test_capture_loop.py` | The recorder's |

## Pictures sent in parts: tests/test_parts_engine.py, tests/test_parts_reading.py

The Runs send half of their pictures in parts, with the places that the engine itself asked for: wholes, single panels, a panel that closed, one that became needed. Rust gets the same black pictures.

| Test | Where |
|---|---|
| The thirteen of `test_parts_engine.py` but the last | Runs |
| `test_a_sale_is_in_one_picture_whatever_waits_or_is_dropped` | `inputs.rs`, `the_oldest_goes_when_too_many_wait`; the sale belongs to the Market Analyzer |
| The first five of `test_parts_reading.py`, about halved pictures | `made.jsonl` (`double`, `sent-double`); Runs of the story `doubled` |
| Those about a panel in its place, closed, not named, or partly off the picture | Runs |
| Those about gain messages in a part | `Panel::in_a_part` of the gain messages: their own list; Runs of the story `panels` |
| `test_a_value_that_two_panels_give_is_looked_for_when_one_of_them_is_named`, `test_a_reader_whose_area_is_missing_fails_alone`, `test_a_name_that_no_panel_has_is_passed_over` | No panel of LeafPeek does so; by reading |
| `tests/test_parts.py` | Beside `asking`, it is about `Held`, which belongs to the host |

## Remembered steps: tests/test_kept.py, tests/test_kept_readers.py

| Test | Where |
|---|---|
| Those of single answers, their keys, their number and their size | `kept.rs`, `an_answer_is_remembered_until_newer_ones_need_its_place` and `the_memory_stays_below_its_limit_and_does_not_keep_a_fault` |
| `test_an_answer_that_holds_while_its_pixels_are_nearly_the_same`, `test_a_search_can_push_out_the_answer_that_it_replaces`, `test_a_loose_answer_makes_room_as_the_others_do` | `kept.rs`, `a_loose_answer_holds_while_no_pixel_is_far_from_the_ones_last_searched` |
| `test_the_memory_s_own_count_is_not_less_than_what_it_takes`, `test_an_array_over_the_bytes_of_something_else_counts_with_them`, `test_an_array_given_out_again_cannot_be_changed`, `test_pixels_changed_in_place_later_are_other_pixels` | Not needed: they are about NumPy's arrays. Rust counts simpler, as `kept.rs` says, and what is given out is a copy |
| `test_a_stopped_engine_holds_no_answers_once_its_last_picture_is_read` | `engine.rs`, `a_stopped_engine_remembers_no_steps` |
| `test_an_engine_works_a_step_out_once_for_the_same_picture`, `test_every_reader_runs_on_every_picture_and_only_marked_steps_are_kept`, `test_kept_readers.py` | The Runs show each picture several times and read it with a memory; the answers are Python's. How much time it saves: `leafpeek-dev time` |
| `tests/test_kept_in_browser.py` | Not this memory, but the files of a browser: the page's |

## Rules that no panel of LeafPeek has

Tests of `test_state.py` with an extension of their own: `rust/engine/tests/own_rules.rs`, but for `test_a_rule_that_fails_accepts_nothing_new`, `test_programs_and_rules_cannot_change_the_accepted_values` and `test_a_rule_with_an_answer_that_is_not_true_or_false_does_not_stop_the_others`: a rule in Rust cannot fail, cannot change what it is given, and answers with true or false.

## What the books notice

On 2026-12-27, 847 small faults were planted in `rust/engine/src/`, one at a time. The compiler refused 37. Of the other 810, `engine.jsonl.gz` noticed 496, `engine_runs.jsonl.gz` 33 more, and the tests of `rust/engine/tests/` 84 more: 613 in all. 197 were noticed by nothing.

- 17 of the 197 had been noticed by an earlier, larger choice of cases. Most of those cases are recorded evenings and pictures of windows that were left out to keep the book below 1 MB. `answers_engine.py write` makes a larger book when its limits (`LARGEST`, `MOST_OF_A_TEST`) are raised.
- The others were looked through by reading, not proven one by one. Most seem to change no answer: a second check decides the same, a value is set again before it is used, a limit lies where no picture can come (`MOST_PLACES`, with fewer panels than that), or only the length of a wait changes.

The cases that were chosen because they notice a fault that no other case does stand in `NEEDED_SEEDS` and `NEEDED_TESTS` of `tools/answers_engine.py`. To count again: `tools/rust_faults.py --package engine --book engine --book engine:engine_runs.jsonl.gz`, which plays the books alone, without Rust's tests.
