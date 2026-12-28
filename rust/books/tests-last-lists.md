# The Python tests that stood on no other list

Where each test function of these files is covered. The first part goes function by function through the tests of what a player sees or of what the readers rest on. The second part has a line for each file that tests Python's own tools, books and helpers.

`f:` names a function of a book, and the words after it are in the case's name. "Planted" means that the fault was put into Rust, and the test or book named beside it noticed.

`cargo dev test` runs `rust/dev/tests/repository/lists.rs`, which fails for a file `tests/test_*.py` that no list names.

## tests/test_glyphs.py

| Test | Where |
|---|---|
| `test_text_reads_back`, `test_text_that_starts_in_the_wrong_place_gives_none`, `test_no_ink_gives_none` | `picture/src/glyphs.rs`: `a_text_reads_back_and_a_wrong_start_or_pixel_gives_none`, `the_stored_names_read_back` |
| `test_every_hidden_column_or_changed_pixel_gives_none` | `picture/tests/plain_searches.rs`: `a_text_with_hidden_columns_or_a_changed_pixel_never_reads_as_another` |
| `test_touching_letters_are_read_and_identical_ones_give_every_possible_text` | `glyphs.rs`: `letters_that_touch_or_look_the_same_give_every_text` |
| `test_a_letter_that_reaches_left_of_its_own_start_is_drawn_and_read`, and the tests of `texts` with a letter that ends early, one with a huge space, overlapping letters, letters of another height, a limit of nothing, and places that two paths reach | `plain_searches.rs`: `odd_letters_are_read_as_the_plain_search_reads_them` |
| `test_advance_is_how_far_draw_moves_the_pen` | `plain_searches.rs`, the test of that name |
| `test_texts_gives_the_same_lists_as_before_on_drawn_texts` | `plain_searches.rs`: `texts_drawn_by_chance_are_read_as_the_plain_search_reads_them` |
| `test_texts_sees_a_letter_replaced_under_the_same_character`, `test_texts_sees_a_letter_changed_in_place`, `test_texts_sees_letters_added_and_removed_after_a_first_call` | Not needed: a font in Rust cannot be changed once it is made |

## tests/test_find.py

| Test | Where |
|---|---|
| `test_the_exact_search_finds_every_place_however_many_the_first_pixel_leaves`, `test_the_exact_search_is_left_out_only_where_it_would_find_nothing`, `test_the_second_pixel_is_tested_over_the_whole_picture_only_where_the_first_leaves_many_places` | `plain_searches.rs`: `every_exact_place_is_found_however_many_the_first_pixels_leave`. How much is looked at is not asked |
| `test_two_places_with_the_same_score_give_the_one_numpy_s_listing_gives`, `test_more_than_most_candidates_give_no_place`, `test_no_candidate_at_all_gives_no_place` | `picture/src/find.rs`: `the_nearest_place_is_found_and_of_two_the_one_more_to_the_left`, `a_picture_full_of_the_colour_looked_for_has_nothing_near_but_every_exact_place` |
| `test_every_colour_looked_for_fits_as_in_range_tells_however_many_there_are` | `plain_searches.rs`: `the_nearest_place_is_that_of_the_smallest_difference` |
| `test_the_candidates_are_those_numpy_lists_in_the_same_order`, `test_a_mask_that_is_a_view_of_a_larger_picture_is_listed_as_numpy_lists_it`, `test_an_empty_mask_lists_nothing`, `test_the_near_search_makes_no_view_that_32_bit_numpy_refuses` | Not needed: Rust lists nothing with OpenCV or NumPy. A piece of a larger picture: `a_piece_of_a_picture_has_places_of_its_own` |
| The four about a picture that is looked up again, once for all colours, and held no longer | Not needed: Rust keeps no such look-up between two searches |

## tests/test_halved_pieces.py

| Test | Where |
|---|---|
| `test_a_piece_is_cut_from_the_whole_halved_picture` | `functions.jsonl` f:halved, f:halved_from; how a slice is cut: `reader/src/scale.rs`, `a_slice_is_cut_as_python_cuts_it` |
| `test_the_size_and_the_bar_are_found_as_before` | `reader/tests/status_bar.rs`: `a_nearly_doubled_bar_is_found_at_each_start` (planted: the worst start in place of the best, and the blocks measured from another start). How much is halved is not asked |
| `test_a_panel_that_looks_at_the_whole_picture_is_given_it` | Not needed: there is one status bar in Rust, and it takes the pieces |

## tests/test_colours.py

| Test | Where |
|---|---|
| `test_a_near_pixel_takes_its_nearest_colour_and_a_far_one_is_kept`, `test_where_two_colours_are_both_within_the_limit_the_nearer_one_wins`, `test_a_pixel_equally_near_two_colours_is_kept` | `picture/src/colours.rs`: `a_pixel_takes_its_nearest_colour_unless_two_are_equally_near_or_none_is`; f:snapped |
| `test_any_size_and_the_original_is_not_changed`, `test_the_close_cases_are_decided_as_before`, `test_random_areas_on_both_sides_of_the_size_are_as_before`, `test_a_view_of_a_larger_picture_an_empty_area_and_one_pixel`, `test_what_the_fast_way_cannot_hold_is_done_as_before` | f:snapped and f:near, "around", "between two" and "small". Rust has one way for every size, and cannot change what it is lent |
| `test_testing_the_channels_first_changes_no_pixel` | `descriptions.jsonl` f:in_inks, f:in_exact_colours |
| `test_a_pixel_exactly_at_a_limit_is_told_the_same_alone_and_among_others`, `test_a_pixel_exactly_at_a_limit_is_restored_the_same_alone_and_among_others` | `colours.rs`: `a_pixel_exactly_at_a_limit_is_told_as_python_tells_it`. Rust asks each pixel by itself, so those beside it change nothing |

## tests/test_panel_search_speed.py

| Test | Where |
|---|---|
| `test_near_gives_the_same_place_on_made_pictures`, `test_a_place_exactly_at_the_limit_is_left_out`, `test_a_place_whose_sample_fits_but_whose_whole_does_not_is_left_out`, `test_a_place_whose_difference_is_all_in_the_sample_is_kept_just_under_the_limit`, `test_near_and_places_count_only_the_pixels_that_count`, `test_places_gives_the_same_places` | `plain_searches.rs`: `the_nearest_place_is_that_of_the_smallest_difference`, `every_exact_place_is_found_however_many_the_first_pixels_leave`, against a search that skips nothing |
| `test_near_gives_nothing_where_too_many_places_are_left`, `test_of_two_equal_places_near_keeps_the_same_one`, `test_a_picture_smaller_than_the_window_has_no_place` | `find.rs`, as for `test_find.py`; `plain_searches.rs`: `a_piece_of_a_picture_has_places_of_its_own` |
| `test_spread_is_the_same_number` | f:spread |
| `test_every_white_line_is_still_looked_at`, `test_white_by_whole_numbers_is_the_line_s_white` | `descriptions.jsonl` f:line_boxes |
| `test_a_dot_is_found_at_every_place_of_the_grid`, `test_the_description_s_dots_are_the_same` | `descriptions.jsonl` f:dots |
| `test_panels_that_move_close_and_open_elsewhere_are_found_as_before` | `engine_runs.jsonl.gz`: pictures one after the other, with what the engine remembers |
| `test_the_owner_s_browser_pictures_read_the_same` | Left out: it reads the owner's recordings |
| `test_the_description_search_lists_no_whole_picture_with_numpy`, `test_near_sums_few_places_in_full`, and the three about how quickly something is found | Not needed here: they limit Python's time. Rust's is measured with `leafpeek-dev time` |

## tests/test_web_panel.py, tests/test_overview_parts.py

On 2026-12-27 all drawings that the tests of these two files and of `test_groups.py` hand to the host's check, 63 of them, were given to Rust's check too, and it answered the same. One was left out: a part nested without end, whose line Rust's reader of messages refuses before.

| Test | Where |
|---|---|
| The tests that a plugin's function gives its parts or card, and that a plugin without one sends the message it sent before | `plugin-protocol.jsonl.gz` "drawing, when …"; `ground.jsonl` f:plugin |
| `test_the_function_is_asked_after_draw_so_that_it_can_show_what_draw_found`, `test_the_function_is_asked_last_so_that_it_can_show_what_draw_found` | `plugin/tests/errors_shown.rs`: `the_card_is_asked_last_so_that_it_can_show_what_the_drawing_found` |
| `test_what_is_clicked_typed_and_paged_there_reaches_the_plugin` (both) | `plugin/tests/runner.rs`; `errors_shown.rs`, after an error in the drawing |
| The tests of ids: one in both panels, one that would do something else, each once within the card, those of chips, and the button that stands in all three | `ground.jsonl` f:plugin, f:check_panel |
| The tests of an error in a function or in the drawing, which stands in its place while all else is as it was, and is written once | `errors_shown.rs`: `after_an_error_in_the_drawing_the_card_shows_it_and_is_not_asked`, `a_long_error_is_cut_in_its_place_and_the_others_stay`; `runner.rs` |
| `test_a_long_error_is_cut_so_that_the_host_takes_the_drawing`, `test_an_error_is_cut_only_beyond_the_limit_and_never_within_a_path` | `errors_shown.rs` |
| `test_an_error_with_half_a_letter_is_shown_with_a_question_mark_for_it` | Not needed: a text in Rust cannot hold half a letter |
| `test_what_is_not_a_part_is_an_error_there` (both), `test_parts_nested_past_python_s_own_limit_are_refused` | The kit: Rust's types take only parts. The host: f:check_panel |
| `test_the_limits_count_both_together`, `test_the_limits_count_the_three_together`, `test_the_items_of_both_are_gathered`, `test_its_items_are_gathered_too` | `host/tests/drawings.rs` |
| `test_a_part_of_the_card_has_no_when` | f:check_panel "when …" |
| `test_the_folders_in_its_texts_are_hidden_as_in_the_panel` (both) | `host/src/plugins/intake.rs`: `what_a_plugin_draws_shows_no_folder_of_this_computer` |
| `test_the_overlay_draws_the_panel_alone`, `test_the_overlay_draws_the_same_with_and_without_it` | `host/src/screen/drawing.rs`: the overlay's side reads the panel, the shapes and the groups, and nothing else (by reading) |

## tests/test_groups.py

| Test | Where |
|---|---|
| `test_groups_are_read_in_the_order_declared`, `test_a_wrong_group_is_left_out_and_the_others_stay`, `test_a_plugin_has_at_most_eight_groups_and_a_block_that_is_no_list_gives_none` | `host-plugins.jsonl.gz`: the manifests; the settings' book f:groups |
| `test_when_puts_its_groups_on_every_shape_and_part_in_it`, `test_a_notice_can_be_in_a_group` | `plugin-protocol.jsonl.gz` "drawing, when …" |
| `test_when_needs_groups_that_are_true_or_false` | Not needed: Rust's types take nothing else |
| `test_the_host_refuses_a_when_that_is_wrong_and_never_quotes_it`, `test_a_when_has_no_place_inside_a_part_or_among_the_parts_for_web_pages` | `ground.jsonl` f:check_panel, f:check_shape "when …" |
| `test_a_display_draws_what_its_player_chose_and_the_rest_as_declared` | f:groups; `hidden.jsonl.gz` |
| `test_the_view_names_each_plugin_s_groups_and_a_wrong_one_is_told` | `host-loop.jsonl` "groups" |

## tests/test_hidden_drawings.py

| Test | Where |
|---|---|
| `test_every_combination_of_the_market_analyzer_s_groups_leaves_what_it_left_before`, `test_each_of_the_debugger_s_groups_hides_what_its_setting_hid` | `hidden.jsonl.gz`: 25 scenes with 393 choices of groups, by `tools/answers_hidden.py` |

## tests/test_handed.py

| Test | Where |
|---|---|
| `test_a_plugin_gets_what_it_is_handed_and_draws_it_at_once`, `test_more_than_4000_bytes_do_not_get_there`, `test_what_is_no_json_or_for_no_plugin_is_refused`, `test_a_plugin_that_does_not_run_gets_nothing_also_not_later` | `host-loop.jsonl` "handed", "sent and handed", "turned off and on" |
| `test_a_plugin_that_asks_for_nothing_passes_it_over`, `test_an_error_in_the_plugin_stands_in_its_log_and_it_goes_on`, `test_leafpeek_writes_it_into_no_log_and_no_file` | `host/tests/handed.rs` |

## tests/test_needed.py

| Test | Where |
|---|---|
| `test_only_the_readers_of_the_needed_panels_run`, `test_the_places_and_all_that_is_read_are_those_of_reading_everything`, `test_a_panel_that_is_not_open_says_so_also_when_nobody_needs_it`, `test_a_value_that_a_needed_panel_gives_too_is_kept`, `test_what_the_search_says_of_a_panel_that_nobody_needs_is_left_out` | `engine/tests/needed.rs`: `what_is_needed_is_read_as_when_everything_is_and_the_rest_is_only_found` |
| `test_the_engine_tells_the_same_of_all_that_is_needed`, `test_values_go_with_the_next_picture_and_come_as_in_an_engine_that_has_just_begun`, `test_an_unneeded_value_is_forgotten_also_when_its_panel_was_closed_long_ago`, `test_an_engine_by_itself_reads_everything` | `engine_runs.jsonl.gz`, the steps with `need`; f:engine_state "unneeded" |
| `test_what_is_not_needed_is_no_failure_that_a_debug_picture_is_saved_for`, `test_a_panel_that_nobody_needed_for_a_while_begins_a_new_time_of_failure` | `server.jsonl` f:watcher (planted) |
| `test_no_picture_is_learned_under_a_description_that_is_not_read`, `test_an_item_of_the_inventory_is_learned_only_while_no_description_is_open` | `needed.rs`: `an_item_is_learned_only_while_no_description_is_open_also_when_nobody_needs_descriptions` |
| `test_samples_of_names_are_not_taken_from_a_description_that_nobody_needs` | `needed.rs`: `no_sample_of_letters_is_taken_from_a_description_that_nobody_needs` (planted) |
| `test_samples_of_the_letters_are_not_taken_from_a_description_that_nobody_needs` | **By reading only** (`engine/src/samples.rs`): a planted fault for the letters of values was not noticed, since no picture in the repository gives such a sample. In development mode only |
| `test_the_debugger_draws_no_box_for_what_is_not_needed` | `debugger.jsonl` (planted) |
| `test_what_the_plugins_that_are_on_use_is_read_and_nothing_else`, `test_a_plugin_that_is_turned_on_and_off_has_its_panels_with_the_next_picture`, `test_a_plugin_that_does_not_say_what_it_uses_gets_everything_and_the_log_says_so`, `test_the_log_s_own_file_names_a_plugin_without_the_line_and_what_is_read`, `test_before_the_plugins_begin_only_what_is_always_read_is_read`, `test_the_very_first_picture_is_read_by_what_is_needed_too` | `host-loop.jsonl` "what is read", "what is read is not said", "no plugin needs all", "what the host itself reads" |
| `test_a_plugin_that_crashed_and_waits_to_start_again_keeps_its_panels` | `host-loop.jsonl` (planted) |
| `test_a_plugin_gets_what_it_names_and_what_its_events_are_told_from`, `test_a_program_that_names_an_unknown_panel_is_told` | `host-plugins.jsonl.gz` and `plugin-protocol.jsonl.gz`: the manifests |
| `test_the_plugins_of_leafpeek_name_what_they_use`, `test_the_tracker_shows_the_same_whatever_else_is_turned_on_and_off`, `test_a_message_from_while_the_tracker_was_off_is_never_counted` | `rust/dev/src/on_and_off.rs`, the tests of the same names |
| `test_a_program_that_makes_a_host_gets_everything_unless_it_says_what_it_uses`, `test_leafpeek_s_own_programs_say_that_they_use_nothing_themselves` | Not needed: `Options.reads` has to be given, and the two places that make a host say that they use nothing |

## tests/test_start_set.py

| Test | Where |
|---|---|
| `test_the_set_is_the_settings_or_the_computers`, `test_the_game_captured_here_is_read_with_this_computers_letters`, `test_a_replay_says_the_computer_its_recording_was_made_on`, `test_a_replay_without_a_platform_in_its_header_is_not_known`, `test_the_engine_reads_a_recording_with_its_computers_letters` | `the_letters_are_those_of_the_setting_or_of_the_computer` in `engine.rs` |
| `test_pushed_and_shared_pictures_start_with_the_shared_letters`, `test_pictures_handed_over_are_read_with_the_letters_of_the_computer_named`, `test_a_program_can_say_which_computer_its_pictures_come_from`, `test_a_computer_leafpeek_does_not_know_is_refused_and_changes_nothing` | `the_system_is_known_from_what_the_page_tells` in `inputs.rs`, `a_shared_picture_from_windows_is_read_with_windows_letters_unless_the_player_chose_others` in `shared_input.rs` |
| `test_read_follows_the_recordings_computer_unless_told`, `test_read_of_a_mac_recording`, `test_events_follow_the_recordings_computer`, `test_doctor_says_the_font_set` | `commands.jsonl.gz`: `read` and `events` of a recording with each set of letters, and `doctor` |
| `test_the_setting_is_checked`, `test_the_host_reads_with_the_setting`, `test_the_setting_is_declared_with_auto` | `host-loop.jsonl` "settings", "sizes and letters given" |
| `test_the_commands_take_a_font_set` | `words.jsonl` |
| `test_a_class_that_names_its_computer_is_read_with_its_letters_and_can_be_told_another`, `test_a_computer_named_by_a_class_beside_or_above_is_kept_and_a_wrong_one_is_refused` | Not needed: they are about classes that a program in Python makes |

## tests/test_ports.py

All four: `rust/leafpeek/src/ports.rs`.

## tests/test_settings_window_tools.py

| Test | Where |
|---|---|
| `test_shut_down_from_the_window_stops_the_host_once_and_changes_no_plugin_s_settings` | `rust/leafpeek/tests/overlay.rs`: `leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window`; `host-loop.jsonl`, the screen's "shut down here" |
| `test_report_issue_on_a_remote_overlay_writes_nothing_to_its_message_stream`, `test_the_remote_overlay_s_window_has_no_capture_and_closes_the_overlay` | `overlay.rs`: `the_player_closes_the_overlay_and_its_output_holds_its_messages_alone`; `system/tests/desktop.rs` |
| `test_a_remote_overlay_whose_views_end_has_nobody_to_tell_that_it_goes` | `overlay.rs`: `it_draws_what_comes_on_standard_input_and_says_what_is_clicked` |

## tests/test_check_strip.py

On 2026-12-27 its 69 tests also ran with Rust's host in place of Python's (`python -m pytest -n 0 -p answers_host_process tests/test_check_strip.py`), and all passed.

| Test | Where |
|---|---|
| The first twelve, of what a strip shows of a picture | `engine_runs.jsonl.gz` "strips" |
| `test_a_right_strip_is_taken_with_its_whole`, `test_a_strip_that_decides_nothing_is_taken_too` | `rust/dev/src/strips.rs`: `a_right_strip_and_one_that_decides_nothing_are_taken_with_their_whole` |
| `test_a_wrong_strip_ends_the_halving_for_good`, `test_a_picture_whose_strip_was_refused_is_new_when_it_is_sent_again`, `test_an_interface_that_goes_to_normal_size_and_back_goes_on_being_sent_less`, `test_strips_and_full_size_pictures_that_never_go_together_end_the_halving`, `test_other_pixels_end_the_halving_also_when_the_interface_is_at_normal_size`, `test_a_picture_that_waited_since_before_the_change_does_not_bring_the_old_size_back` | `strips.rs`, the tests of the same names |
| `test_a_strip_that_cannot_be_read_is_refused_before_the_picture_and_says_nothing_of_the_halving` | `strips.rs`: `a_strip_that_cannot_be_read_says_nothing_of_the_halving` |
| `test_a_right_strip_in_between_lets_the_interface_change_again`, `test_a_strip_that_decides_nothing_in_between_does_not` | `strips.rs`: `strips_and_full_size_pictures_that_never_go_together_end_the_halving` |

## The Progression Tracker

`tests/test_progression_away.py`, `tests/test_progression_counts.py`, `tests/test_progression_evening.py`: what they do was recorded and compared like that of the others in `tests-tracker.md`, whose first lines say how.

## The overlay and the pictures on Windows

| File | Where |
|---|---|
| `tests/test_win_capture.py`, `tests/test_win_wgc_logic.py` | `rust/windows/tests/grab.rs` |
| `tests/test_win_windows.py` | `rust/windows/tests/choose.rs` |
| `tests/test_win_wgc.py`, `tests/platform_contract/test_win_own_window.py` | `rust/windows/tests/own_window.rs`, on the PC only |
| `tests/test_win_dpi.py`, `tests/test_win_permissions.py` | `rust/windows/tests/here.rs`, on the PC only: Windows itself is asked |
| `tests/test_win_drawing.py`, `tests/test_win_controls.py`, `tests/test_win_stacking.py`, `tests/test_win_overlay_logic.py`, `tests/test_win_text.py`, `tests/test_win_act_only.py`, `tests/platform_contract/test_win_overlay.py` | **Not here yet.** The overlay on Windows is on the branch `rust-windows-canvas`, with `tools/answers_windows.py`, `rust/windows/tests/own_overlay.rs` and `own_only.rs`. Whoever merges it puts the functions of these files here |

## Rules for the repository's files

| File | Where |
|---|---|
| `tests/test_no_fixed_sleeps.py` | `rust/dev/tests/repository/waits.rs` |
| The test that the site's own app is no part of the library. That app may not be named here, so its file is not either | `repository/apart.rs` |
| `tests/test_built_app.py` | `repository/built.rs` |
| `tests/test_version.py` | `repository/version.rs` |
| `tests/test_untracked_pictures.py` | `repository/pictures.rs`; the helper that skips a test is Python's own |
| `tests/test_reading_privacy.py` | `repository/private.rs` |
| `tests/test_web_library.py` | `repository/web.rs` |
| `tests/test_os_boundary.py` | In part. `repository/rules.rs`: only `mac`, `windows` and the two files that a web page calls may have `unsafe` code, which nearly every call of a system needs. That other packages ask nowhere which system it is, is no rule in Rust: a few do, with `cfg(windows)` |
| `tests/test_python_version.py`, `tests/test_tree_under_test.py` | Not needed: they are about which Python runs, and whose package it finds |

## What a Python program could do with LeafPeek

| File | Where |
|---|---|
| `tests/test_extension.py` | Not needed: extensions in Python end with 0.3. That a fault in one reader or panel stays its own is in `ground.jsonl` and `engine_runs.jsonl.gz` for LeafPeek's own readers |
| `tests/test_same_python.py` | Not needed: no plugin runs within a Python of LeafPeek's any more. In a browser LeafPeek's plugins are part of the program (`tests-browser.md`) |

## Tools

| File | Where |
|---|---|
| `tests/test_tools_test.py` | `rust/dev/src/testing.rs`, the command that takes the place of `tools/test.py` |
| `tests/test_conftest.py` | `rust/dev/src/keeping_out.rs`, `rust/system/src/keep_out.rs` |
| `tests/test_learn_pictures.py` | `rust/dev/src/making/learn_pictures.rs` and the book of `tools/answers_cutting.py` |
| `tests/test_rust_faults.py` | `rust/dev/src/faults/tests.rs` |
| `tests/test_build_program.py` | `tests/node/build-program.test.mjs` |
| `tests/test_page_answers.py` | `tests/browser/driver.test.mjs` |
| `tests/test_waiting.py`, `tests/test_system_help.py`, `tests/test_owner_pictures.py` | Not needed: helpers of Python's tests |
| `tests/test_reader_page.py` | Not compared: it is about `tools/reader_page.py`, which gives out the page that `tests-browser.md` has. **Whoever deletes that tool says what gives out the page then** |
| `tests/test_readme_pictures.py` | **Missing:** nothing in Rust or Node makes the README's pictures (`tools/readme_pictures.py`), covers the names and the chat in those of the game, or checks that each picture that the README names is there |
| `tests/test_count_hovers.py`, `tests/test_count_remembered.py`, `tests/test_investigate.py`, `tests/test_measure_browser_picture.py`, `tests/test_measure_reasons.py` | Nothing in Rust: tools that measured something once for a work item. Their results are in those items |

## The answer books' own tests

These ask whether Python still gives what a book says, which nobody can ask once Python is gone. Rust is compared with the same books by `leafpeek-dev test --books`.

`tests/test_answers.py`, `tests/test_answers_before_play.py`, `tests/test_answers_commands.py`, `tests/test_answers_cutting.py`, `tests/test_answers_descriptions.py`, `tests/test_answers_development.py`, `tests/test_answers_engine.py`, `tests/test_answers_guides.py`, `tests/test_answers_helpers.py`, `tests/test_answers_hidden.py`, `tests/test_answers_host.py`, `tests/test_answers_host_loop.py`, `tests/test_answers_host_plugins.py`, `tests/test_answers_inventory.py`, `tests/test_answers_mac.py`, `tests/test_answers_making.py`, `tests/test_answers_market_store.py`, `tests/test_answers_market_together.py`, `tests/test_answers_messages.py`, `tests/test_answers_overlay.py`, `tests/test_answers_packed.py`, `tests/test_answers_panels.py`, `tests/test_answers_player_shop.py`, `tests/test_answers_recordings.py`, `tests/test_answers_rules.py`, `tests/test_answers_server.py`, `tests/test_answers_showable.py`, `tests/test_answers_small_plugins.py`, `tests/test_answers_strength.py`, `tests/test_answers_tracker.py`, `tests/test_answers_words.py`.

`tests/test_answers_way_back.py` asks whether version 0.3 opens a folder that Rust used. It needs Python 0.3 and is worth a last run before Python goes.
