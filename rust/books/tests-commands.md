# The Python tests of the program `leafpeek`, its Development plugin, and the commands that make tables and letters

Where each test function of this part is covered. "commands book" is `commands.jsonl.gz` (`tools/answers_commands.py`), "words book" `words.jsonl`, "rules book" `rules.jsonl`, "development book" `development.jsonl.gz` and "making book" `making.jsonl.gz` (`tools/answers_making.py`), followed by the names of cases. Files such as `tests/run.rs` and `share.rs` are in `rust/leafpeek/`.

In other lists: `tests/test_host_process.py`, `test_host_process_less.py` and `test_host_process_server.py` (tests-host-plugins.md; Python's own tests also ran against the Rust program), `tests/test_item_icons.py` and `tests/test_shared_pictures.py` (tests-inventory.md). Of the first, the command `tables icons` is in the making book, and `rust/dev/src/making/shared_icons.rs` holds that it copies no picture.

## tests/test_cli.py

| Test | Where |
|---|---|
| `test_version_flag_prints_the_package_version` | commands book: "version" |
| `test_the_command_runs_as_a_module` | Not needed: Rust has no modules that run, and prints UTF-8 on every system |
| `test_output_that_is_not_ascii_is_written_as_utf_8_whatever_the_system_s_encoding` | Not needed: Rust has no modules that run, and prints UTF-8 on every system |
| `test_each_stream_keeps_its_error_handler_when_it_is_set_to_utf_8` | Not needed: Rust has no modules that run, and prints UTF-8 on every system |

## tests/test_run.py

| Test | Where |
|---|---|
| `test_the_core_does_not_read_overlay_json` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_with_another_data_folder_collected_data_goes_there_and_the_rest_stays` | `tests/run.rs`: `collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved` |
| `test_settings_problems_are_printed_at_once_and_follow_the_first_lines_of_the_core_s_log` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_the_home_folder_is_written_as_a_tilde` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_held_lines_are_dropped_without_a_log_and_nothing_is_held_afterwards` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_a_clips_from_build_reads_screenshots_kept_from_the_core_s_settings` | `tests/run.rs`: `the_players_limits_hold_at_the_start_and_for_each_new_capture` |
| `test_what_is_recorded_by_itself_asks_the_engine_what_is_play` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_tidy_applies_both_limits_from_the_core_s_settings` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_at_start_at_most_10_of_each_go` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_play_applies_the_limits_before_the_overlay_s_loop` | `tests/run.rs`: `the_players_limits_hold_at_the_start_and_for_each_new_capture` |
| `test_what_tidy_deletes_is_one_line_in_core_log` | The host: books of the host and its loop (tests-host-loop.md, tests-host-plugins.md) |
| `test_build_s_window_is_local_shuts_down_and_opens_with_the_real_opener` | `tests/overlay.rs`: `the_settings_window_opens_the_core_s_settings_and_the_captures` |
| `test_the_development_plugin_is_there_only_with_leafpeek_development_1` | `tests/run.rs`: `in_development_mode_a_report_is_saved` |
| `test_another_value_of_leafpeek_development_is_warned_about` | `tests/run.rs`: `collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved` |
| `test_development_mode_needs_the_repository_s_tasks_folder` | `tests/run.rs`: `development_mode_needs_the_tasks_folder_of_the_repository` |
| `test_development_results_go_to_the_tasks_folder_of_the_data_folder` | `tests/run.rs`: `in_development_mode_a_report_is_saved` |
| `test_a_shell_s_development_mode_does_not_reach_the_tests` | Not needed: the tests of Rust set no environment for others |
| `test_play_stops_when_the_system_asks_and_ignores_requests_once_stopping` | `tests/run.rs`: `it_ends_when_the_player_asks_in_the_console` |
| `test_play_without_the_overlay_makes_none_and_starts_every_plugin` | `tests/run.rs`: `it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks` |
| `test_play_without_the_overlay_steps_the_watcher_until_asked_to_stop` | `tests/run.rs`: `it_ends_when_the_player_asks_in_the_console` |
| `test_play_with_record_and_no_overlay_records` | `tests/run.rs`: `it_records_everything_and_captures_what_the_page_asks_for` |
| `test_play_without_the_overlay_saves_a_moment` | `tests/run.rs`: `it_records_everything_and_captures_what_the_page_asks_for` |
| `test_without_the_overlay_a_failed_save_is_printed_once` | `run.rs`: `a_failed_save_is_printed_once_until_another_notice_came` |
| `test_run_shows_the_page_and_its_buttons_work_without_the_overlay` | `tests/run.rs`: `it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks` |
| `test_run_with_overlay_draws_it_first_serves_the_page_and_shuts_down_from_the_window` | `tests/overlay.rs`: `leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window` |
| `test_run_with_overlay_where_none_can_be_drawn_says_so_and_starts_nothing` | `tests/overlay.rs`: `where_nothing_can_be_drawn_it_says_so_and_nothing_starts` |
| `test_page_is_still_accepted_and_changes_nothing` | `arguments` in the commands book: "help of run", "an unknown option of run"; words book |
| `test_run_s_help_lists_overlay_port_and_record_but_not_page` | `arguments` in the commands book: "help of run", "an unknown option of run"; words book |
| `test_run_s_port_is_the_page_s` | `tests/run.rs`: `it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks` |
| `test_a_port_in_use_is_one_line_and_starts_nothing` | `tests/run.rs`: `a_port_in_use_stops_it_before_anything_is_written`; `ports.rs` |
| `test_a_port_in_use_at_65535_suggests_a_port_that_exists` | `tests/run.rs`: `a_port_in_use_stops_it_before_anything_is_written`; `ports.rs` |
| `test_a_port_out_of_range_is_one_line_and_starts_nothing` | commands book: "run at port …" |
| `test_the_overlay_s_open_web_ui_opens_the_page_this_run_serves` | `tests/overlay.rs`: `open_web_ui_opens_the_very_page_that_is_served` |
| `test_shut_down_on_the_page_ends_play` | `tests/run.rs`: `it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks` |
| `test_a_stop_request_sets_stopping_before_the_host_stops` | `tests/run.rs`: `a_setting_is_saved_though_its_file_is_held_while_leafpeek_stops_and_the_page_is_told_before` |
| `test_with_the_overlay_either_shut_down_ends_play` | `tests/overlay.rs`: `leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window` |
| `test_a_capture_asked_on_the_page_is_taken_by_the_loop` | `tests/run.rs`: `it_records_everything_and_captures_what_the_page_asks_for` |
| `test_the_command_s_page_shuts_it_down_and_answers_until_the_host_has_stopped` | `tests/run.rs`: `it_runs_its_plugins_shows_them_on_the_page_and_shuts_down_when_the_page_asks` |
| `test_a_setting_sent_just_before_shut_down_on_the_page_is_saved` | `tests/run.rs`: `collected_data_goes_to_the_data_folder_of_the_settings_and_a_setting_sent_before_shut_down_is_saved` |

## tests/test_record_and_doctor.py

| Test | Where |
|---|---|
| `test_record_captures_for_the_duration_and_writes_typed_notes` | commands book: "record …" |
| `test_record_waits_without_a_window_and_says_so` | commands book: "record …" |
| `test_record_refuses_an_existing_recording` | commands book: "record …" |
| `test_record_stops_cleanly_on_ctrl_c` | commands book: "record …" |
| `test_doctor_passes_when_a_frame_has_the_drawing_size` | commands book: "doctor …" |
| `test_doctor_fails_and_explains_without_permission` | commands book: "doctor …" |
| `test_doctor_fails_without_a_window` | commands book: "doctor …" |
| `test_doctor_saves_only_when_asked` | commands book: "doctor …" |
| `test_doctor_fails_on_a_size_mismatch` | commands book: "doctor …" |
| `test_doctor_saves_its_frame_in_time_order` | commands book: "doctor …" |
| `test_doctor_refuses_an_existing_save_name` | commands book: "doctor …" |
| `test_doctor_saves_nothing_when_there_is_no_picture` | commands book: "doctor …" |
| `test_recorded_frames_say_how_long_their_capture_took` | commands book: "record …" |

## tests/test_events_command.py

| Test | Where |
|---|---|
| `test_events_of_a_recording` | commands book: "events of …" |
| `test_the_world_that_was_chosen_and_that_it_is_not_known_any_more` | The market's and the engine's books, which hold the events; the command prints them as "events of a recording" does |
| `test_events_of_the_running_game` | commands book: "events of …" |
| `test_events_waits_for_the_game` | commands book: "events of …" |
| `test_a_real_recording_gives_only_changes_that_are_in_its_frames` | Needs the owner's recordings: left out, as in every book |

## tests/test_price_command.py

| Test | Where |
|---|---|
| `test_the_blue_avenger_from_the_scans` | commands book: the 60 cases "price …" |
| `test_a_missing_scroll_price_is_listed_and_no_cost_given` | commands book: the 60 cases "price …" |
| `test_the_days_hold_for_the_scrolls_as_for_the_clean_piece` | commands book: the 60 cases "price …" |
| `test_what_buyers_paid_for_a_scroll_changes_nothing` | commands book: the 60 cases "price …" |
| `test_a_scroll_seen_sold_and_never_for_sale_has_no_price` | commands book: the 60 cases "price …" |
| `test_a_target_only_an_unpriced_chaos_scroll_reaches_asks_for_its_price` | commands book: the 60 cases "price …" |
| `test_an_unknown_stat_lists_the_stat_names` | commands book: the 60 cases "price …" |
| `test_stat_names_in_any_case_without_spaces_or_dots_and_short_forms` | commands book: the 60 cases "price …" |
| `test_a_name_several_differing_items_share_needs_an_id` | commands book: the 60 cases "price …" |
| `test_the_folder_is_unchanged_while_leafpeek_holds_the_database_with_a_visit_open` | The market's store, which opens the file (tests-market-store.md) |
| `test_no_database_and_a_missing_data_folder` | commands book: the 60 cases "price …" |
| `test_an_older_database_without_the_own_column_is_read` | The market's store, which opens the file (tests-market-store.md) |
| `test_a_database_left_with_a_journal_gives_a_plain_message` | The market's store, which opens the file (tests-market-store.md) |
| `test_a_database_in_wal_mode_is_not_opened` | The market's store, which opens the file (tests-market-store.md) |
| `test_arguments_it_cannot_use` | commands book: the 60 cases "price …" |
| `test_a_database_it_may_not_open_gives_a_plain_message` | commands book: the 60 cases "price …" |

## tests/test_overlay_command.py

The overlay that read views from standard input is gone since 2026-12-30, and its own two tests with it. Where a picture has its place is still in the overlay's book.

| Test | Where |
|---|---|
| `test_a_share_that_fits_is_drawn_on_the_window_s_frame_with_everything` | The overlay's book (tests-overlay.md) and `following.rs` |
| `test_any_other_share_leaves_the_dock_and_says_what_to_share` | The overlay's book (tests-overlay.md) and `following.rs` |
| `test_a_window_of_another_size_loses_its_drawings_at_once_and_is_told_after_two_seconds` | The overlay's book (tests-overlay.md) and `following.rs` |
| `test_a_wrong_view_is_told_on_the_game_and_does_not_end_the_overlay` | `tests/overlay.rs`: `a_view_that_cannot_be_read_ends_it` |
| `test_the_log_says_what_the_system_did_not` | The overlay's book (tests-overlay.md) and `following.rs` |
| `test_pictures_from_no_browser_lie_on_the_drawing_area_as_before` | `tests/overlay.rs`: `it_draws_what_comes_on_standard_input_and_says_what_is_clicked` |
| `test_a_line_null_after_a_view_clears_the_drawings` | `tests/overlay.rs`: `it_draws_what_comes_on_standard_input_and_says_what_is_clicked` |
| `test_a_view_that_comes_between_the_placing_and_the_shapes_waits_for_the_next_drawing` | The overlay's book (tests-overlay.md) and `following.rs` |

## tests/test_overlay_page.py

Since 2026-12-30 the overlay for a page is the program `leafpeek-overlay`. Its tests are in `rust/overlay-program/`: what is named `tests/overlay.rs`, `tests/run.rs`, `following.rs` or `controls.rs` below is in its `tests/overlay.rs`, or in `src/page.rs`, `src/drawing.rs`,
`src/join.rs` and `src/words.rs`. The commands book's cases on `leafpeek overlay` are counted apart: the command is gone.

| Test | Where |
|---|---|
| `test_views_are_drawn_where_the_shared_window_is` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_share_that_is_not_the_game_s_window_is_told_as_ever` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_drawings_go_at_the_next_drawing_after_the_connection_ends` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_drawings_go_when_a_page_says_nothing_for_five_seconds_and_come_back_with_its_next_word` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_page_that_shares_nothing_may_be_silent_for_any_time_and_be_closed` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_same_counts_only_for_a_view_of_the_page_that_says_it` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_same_after_nothing_brings_no_old_view_back` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_an_overlay_that_nobody_can_reach_any_more_says_so` | The connection's tests: `rust/link/tests/link.rs` (tests-server.md) |
| `test_the_page_that_is_there_still_draws_when_no_other_can_come` | The connection's tests: `rust/link/tests/link.rs` (tests-server.md) |
| `test_before_any_page_comes_the_notice_names_join` | `tests/overlay.rs`: `a_page_is_waited_for_with_a_code_and_the_player_ends_it` |
| `test_a_code_s_notice_stays_until_it_is_used_or_too_old` | `tests/overlay.rs`: `a_page_is_waited_for_with_a_code_and_the_player_ends_it` |
| `test_a_page_that_joined_earlier_draws_while_a_code_waits` | The connection's tests: `rust/link/tests/link.rs` (tests-server.md) |
| `test_what_kept_a_page_from_joining_is_said_until_one_joins` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_without_a_view_nothing_is_left_of_what_the_last_one_said` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_page_that_went_silent_before_play_leaves_the_whole_dock` | `rust/overlay-program/src/drawing.rs`: `without_a_view_the_dock_is_whole_and_nothing_old_is_said` |
| `test_the_text_size_is_said_to_each_page_that_does_not_know_it` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_wrong_view_is_told_and_does_not_spoil_what_comes_after` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_wrong_view_s_own_words_are_not_logged` | `overlay/src/over_the_game.rs`: `it_ends_and_closes_its_canvas`. The log has the kind of the mistake and its place, never its words; it is told once for each kind and place |
| `test_a_view_s_short_title_is_as_short_as_a_plugin_s_own` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_an_empty_view_draws_nothing_and_does_not_spoil_what_comes_after` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_a_view_without_what_the_overlay_does_not_draw_looks_the_same` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_configure_and_open_logs_say_where_these_are_on_the_page` | `following.rs`: `what_is_shown_follows_from_what_the_page_said`; how a view is read and drawn is in the overlay's book |
| `test_the_file_leads_on_to_the_address_and_only_the_player_can_read_it` | `controls.rs`: `the_file_with_the_code_leads_on_and_goes` |
| `test_nothing_in_an_address_can_end_the_script` | `controls.rs`: `the_file_with_the_code_leads_on_and_goes` |
| `test_a_file_that_is_held_for_a_moment_is_deleted_later` | `controls.rs`: `the_file_with_the_code_leads_on_and_goes` |
| `test_an_address_that_is_no_page_s_is_refused_in_one_line` | commands book: "overlay for the page …", "overlay --join without a page", "overlay at port …" |
| `test_join_without_a_page_and_a_port_that_is_none_are_refused_in_one_line` | commands book: "overlay for the page …", "overlay --join without a page", "overlay at port …" |
| `test_a_second_overlay_and_a_port_of_another_program_end_in_one_line` | `tests/run.rs`: `a_port_that_is_taken_ends_the_overlay_in_one_line_and_leaves_the_first_ones_file` |
| `test_without_the_package_it_says_what_is_missing` | Not needed: the connection is part of the program, so no package can lack |
| `test_without_a_page_it_does_what_it_did_and_needs_no_package` | Not needed: the connection is part of the program, so no package can lack |
| `test_a_first_joining_by_the_address_that_was_opened` | `tests/overlay.rs`: `a_page_is_waited_for_with_a_code_and_the_player_ends_it` |
| `test_the_file_goes_after_ten_minutes_and_an_old_one_at_the_start` | `controls.rs`: `the_file_with_the_code_leads_on_and_goes` |
| `test_a_browser_that_cannot_be_opened_is_told_and_no_code_is_written_down` | `tests/overlay.rs`: `a_page_is_waited_for_with_a_code_and_the_player_ends_it` |
| `test_the_port_and_the_file_are_given_back_when_no_overlay_can_be_drawn` | `tests/overlay.rs`: `where_nothing_can_be_drawn_it_says_so_and_nothing_starts` |
| `test_a_request_to_stop_ends_it_cleanly` | `tests/overlay.rs`: `a_page_is_waited_for_with_a_code_and_the_player_ends_it` |

## tests/test_own_tree.py

| Test | Where |
|---|---|
| `test_the_nearest_copy_is_the_working_tree` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_a_folder_in_no_copy_has_no_working_tree` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_usual_folders_are_allowed` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_same_tree_through_a_link_is_allowed` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_a_command_line_is_quoted_as_each_system_reads_it` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_powershell_is_given_each_word_as_it_was_typed` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_a_command_line_can_set_a_variable_for_that_command_alone` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_command_it_suggests_runs_the_other_copys_code_on_what_was_typed` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_a_script_refuses_with_another_copys_code_and_its_suggestion_works` | Not needed: a script of Python is no part of the program |
| `test_a_script_goes_on_with_its_own_copys_code` | Not needed: a script of Python is no part of the program |
| `test_a_command_refuses_in_another_copy` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_a_command_runs_in_its_own_copy_and_in_none` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_another_command_is_not_stopped_in_another_copy` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_guarded_commands_are_commands` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_look_build_refuses_in_another_copy` | Not needed: a script of Python is no part of the program |
| `test_a_command_says_when_its_folder_was_deleted` | Changed: a built program knows the copy it was built from, and `--copy` names another (`rust/dev/src/making/repository.rs`); the suggested command is Cargo's |
| `test_the_look_build_says_when_its_folder_was_deleted` | Not needed: a script of Python is no part of the program |
| `test_a_script_says_when_its_folder_was_deleted` | Not needed: a script of Python is no part of the program |

## tests/test_rules.py

| Test | Where |
|---|---|
| `test_leafpeek_names_no_forbidden_function` | rules book |
| `test_a_forbidden_name_is_found_with_its_file_and_line` | rules book |
| `test_names_match_as_whole_words_only` | rules book |
| `test_windows_names_are_found_in_their_a_and_w_forms_and_reported_as_found` | rules book |
| `test_the_windows_names_of_the_spec_are_forbidden` | rules book |
| `test_psutil_the_app_diagnostics_and_the_window_text_length_are_found` | rules book |
| `test_ordinary_words_and_the_focus_functions_are_not_found` | rules book |
| `test_every_forbidden_name_is_found_plain_and_in_its_a_and_w_forms` | rules book |
| `test_command_exit_codes` | rules book |
| `test_packages_and_commands_that_break_the_rules_are_found` | rules book |
| `test_every_package_and_command_is_on_the_list` | rules book |
| `test_longer_words_holding_a_package_or_command_are_not_found` | rules book |
| `test_ordinary_named_packages_ps_and_commands_in_any_capitals_are_found` | rules book |
| `test_ordinary_uses_of_those_words_and_python_names_in_other_capitals_are_not_found` | rules book |
| `test_the_command_words_are_on_the_list_and_python_names_are_not_among_them` | rules book |
| `test_a_copy_of_leafpeek_in_another_folder_passes` | rules book |
| `test_a_copy_of_leafpeek_still_catches_real_uses` | rules book |
| `test_nothing_is_skipped_outside_a_leafpeek_package` | rules book |

## tests/test_rust_rules.py

| Test | Where |
|---|---|
| `test_the_rust_code_of_this_repository_breaks_no_rule` | rules book |
| `test_a_folder_with_nothing_wrong_passes` | rules book |
| `test_a_planted_call_is_found_with_its_line` | rules book |
| `test_the_network_is_found_in_a_path_over_several_lines` | rules book |
| `test_a_file_that_may_use_the_network_may_still_not_read_memory` | rules book |
| `test_a_package_that_is_not_approved_is_found_wherever_it_stands` | rules book |
| `test_an_approved_name_from_another_place_is_found` | rules book |
| `test_a_locked_package_that_is_not_approved_or_from_elsewhere_is_found` | rules book |
| `test_an_entry_needs_a_reason_and_a_file_that_cannot_be_read_is_told` | rules book |
| `test_without_a_list_no_package_is_approved` | rules book |
| `test_only_what_cargo_built_is_left_out` | rules book |
| `test_ordinary_lines_are_not_refused` | rules book |
| `test_a_manifest_that_builds_what_is_not_read_is_found` | rules book |
| `test_a_folder_inside_that_is_locked_by_itself_has_the_same_list` | rules book |

## tests/test_cli_openblas.py

| Test | Where |
|---|---|
| `test_every_registered_command_but_host_process_starts_openblas_with_one_thread` | Not needed: the program uses no OpenBLAS |
| `test_argument_shapes` | Not needed: the program uses no OpenBLAS |
| `test_a_value_already_set_is_kept` | Not needed: the program uses no OpenBLAS |
| `test_no_top_level_option_takes_a_value` | Not needed: the program uses no OpenBLAS |
| `test_main_in_pytest_s_process_sets_the_setting` | Not needed: the program uses no OpenBLAS |
| `test_after_main_the_setting_is_put_back` | Not needed: the program uses no OpenBLAS |
| `test_through_main_numpy_is_first_imported_after_the_setting` | Not needed: the program uses no OpenBLAS |
| `test_a_plugin_starts_with_the_core_s_setting_and_without_numpy` | Not needed: the program uses no OpenBLAS |

## tests/test_browser_check.py

| Test | Where |
|---|---|
| `test_a_picture_is_read_and_kept` | `tests/share.rs`: `the_check_reads_what_its_page_sends_until_the_page_is_done` |
| `test_the_page_is_served_only_to_its_own_address` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_page_and_a_picture_are_taken_as_localhost` | The server's book: who may ask is decided there (tests-server.md) |
| `test_every_other_name_is_refused` | The server's book: who may ask is decided there (tests-server.md) |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_look_is_served_to_its_own_address` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` for the share; the check gives the same file by the same server |
| `test_the_look_is_read_at_each_request` | Not needed: the look is built into the program |
| `test_the_page_links_the_look` | `dev/tests/repository/look.rs`: `the_pages_have_the_look_and_no_colour_of_their_own` |
| `test_the_page_has_no_colour_of_its_own` | `dev/tests/repository/look.rs`: `the_pages_have_the_look_and_no_colour_of_their_own` |
| `test_what_is_not_its_own_is_refused` | `tests/share.rs`: `the_check_reads_what_its_page_sends_until_the_page_is_done` |
| `test_the_inventory_s_items_and_the_shop_s_rows_are_listed` | `browser_check.rs`: `runs_of_the_same_text_are_written_once`, `the_summary_counts_what_came`, `a_reading_is_written_as_python_writes_it` |
| `test_runs_of_the_same_text_are_written_once` | `browser_check.rs`: `runs_of_the_same_text_are_written_once`, `the_summary_counts_what_came`, `a_reading_is_written_as_python_writes_it` |
| `test_the_check_reads_from_a_kept_share_and_opens_no_port_of_its_own` | `tests/share.rs`: `the_check_reads_the_share_and_opens_no_port` |
| `test_the_check_says_when_no_share_is_running` | `tests/share.rs`: `the_check_reads_the_share_and_opens_no_port` |
| `test_a_second_check_on_the_same_port_is_refused` | `tests/share.rs`: `what_cannot_start_is_one_line` |
| `test_a_port_out_of_range_is_one_line_and_opens_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line` |
| `test_a_port_in_use_is_one_line_and_opens_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line` |
| `test_a_shared_check_ignores_the_port` | `tests/share.rs`: `the_check_reads_the_share_and_opens_no_port` |
| `test_a_picture_shorter_than_its_length_is_closed_without_an_answer` | The server's book: who may ask is decided there (tests-server.md) |
| `test_a_network_peer_is_closed_without_an_answer` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_check_says_when_the_share_refused_it` | `tests/share.rs`: `a_share_that_refuses_the_check_ends_it` |
| `test_a_refusal_after_pictures_ends_the_check_and_keeps_what_was_read` | `tests/share.rs`, the same name |
| `test_a_refusal_after_an_answer_without_a_picture_gives_only_the_reason` | `tests/share.rs`, the same name |
| `test_one_picture_at_another_scale_says_only_that_the_display_mode_is_unknown` | `tests/share.rs`: `the_check_reads_what_its_page_sends_until_the_page_is_done` |

## tests/test_browser_share.py

| Test | Where |
|---|---|
| `test_a_picture_from_the_page_is_given_to_readers` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` |
| `test_the_page_s_timings_are_kept` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` |
| `test_a_reader_behind_gets_the_newest_picture` | `share.rs`: `a_reader_gets_the_newest_picture_and_never_an_old_one`, `a_waiting_reader_gets_a_picture_when_it_comes` |
| `test_a_reader_slower_than_the_share_reads_the_newest_picture` | `share.rs`: `a_reader_gets_the_newest_picture_and_never_an_old_one`, `a_waiting_reader_gets_a_picture_when_it_comes` |
| `test_a_picture_is_handed_on_as_sent_again_only_when_it_is_the_one_handed_on_last` | `shared_input.rs`: `a_picture_counts_as_sent_again_only_when_it_is_the_one_handed_on_last` |
| `test_a_reader_waits_for_a_newer_picture_and_gets_it_as_soon_as_it_arrives` | `share.rs`: `a_reader_gets_the_newest_picture_and_never_an_old_one`, `a_waiting_reader_gets_a_picture_when_it_comes` |
| `test_an_old_picture_is_never_given` | `share.rs`: `a_reader_gets_the_newest_picture_and_never_an_old_one`, `a_waiting_reader_gets_a_picture_when_it_comes` |
| `test_the_page_is_served_only_to_its_own_address` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_page_and_a_picture_are_taken_as_localhost` | The server's book: who may ask is decided there (tests-server.md) |
| `test_every_other_name_is_refused` | The server's book: who may ask is decided there (tests-server.md) |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_look_is_served_to_its_own_address` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` |
| `test_the_look_is_read_at_each_request` | Not needed: the look is built into the program |
| `test_the_page_links_the_look` | `dev/tests/repository/look.rs`: `the_pages_have_the_look_and_no_colour_of_their_own` |
| `test_the_page_has_no_colour_of_its_own` | `dev/tests/repository/look.rs`: `the_pages_have_the_look_and_no_colour_of_their_own` |
| `test_what_is_not_its_own_is_refused` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` |
| `test_the_app_reads_the_share_s_pictures_as_a_browser_s` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_the_app_names_what_leafpeek_run_learned_and_changes_nothing_in_its_folder` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_a_reader_follows_the_share_through_stops_and_restarts` | `tests/share.rs`: `the_app_follows_a_share_that_is_stopped_and_started_again` |
| `test_a_reader_stopped_or_killed_does_not_trouble_the_share` | `tests/share.rs`: `readers_that_go_away_do_not_trouble_the_share` |
| `test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_a_reader_that_drops_its_connection_mid_answer_prints_nothing` | `tests/share.rs`: `readers_that_go_away_do_not_trouble_the_share` |
| `test_the_share_stops_cleanly_when_asked_to_stop` | `tests/share.rs`: `a_picture_from_the_page_is_given_to_readers_alone` |
| `test_a_second_share_on_the_same_port_is_refused` | `tests/share.rs`: `what_cannot_start_is_one_line`; commands book: "browser-share at port …", "browser-app at port …" |
| `test_a_port_out_of_range_is_one_line_and_starts_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line`; commands book: "browser-share at port …", "browser-app at port …" |
| `test_a_port_in_use_is_one_line_and_starts_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line`; commands book: "browser-share at port …", "browser-app at port …" |
| `test_the_app_s_port_out_of_range_is_one_line_and_starts_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line`; commands book: "browser-share at port …", "browser-app at port …" |
| `test_the_app_s_port_in_use_is_one_line_and_starts_nothing` | `tests/share.rs`: `what_cannot_start_is_one_line`; commands book: "browser-share at port …", "browser-app at port …" |
| `test_a_picture_shorter_than_its_length_is_closed_without_an_answer` | The server's book: who may ask is decided there (tests-server.md) |
| `test_a_closed_connection_is_wrapped_as_the_standard_library_has_it` | Not needed: it is about Python's own errors |
| `test_each_reason_reading_fails_has_its_line` | `shared_input.rs`: `each_reason_has_its_line` |
| `test_on_this_computer_the_lines_do_not_ask_for_network` | `shared_input.rs`: `each_reason_has_its_line` |
| `test_the_share_s_refusal_is_an_os_error_as_before` | Not needed: it is about Python's own errors |
| `test_the_reader_tells_each_new_reason_once_and_when_it_reads_again` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_without_tell_the_reader_says_nothing` | Not needed: in Rust the reader is always given where it tells |
| `test_an_error_in_tell_does_not_end_the_reader` | Not needed: what it is given to tell with cannot fail (`Print`) |
| `test_a_failure_after_closing_tells_nothing` | `shared_input.rs`: `a_question_that_fails_once_the_input_is_closed_tells_nothing` |
| `test_a_picture_that_was_cut_off_is_not_kept` | `tests/share.rs`: `a_picture_that_is_cut_off_on_its_way_is_not_kept` |
| `test_a_question_from_before_the_input_was_opened_again_hands_nothing_on` | `shared_input.rs`, the same name |
| `test_a_picture_that_is_just_handed_on_when_the_input_closes_is_not_mixed_with_the_next_one_s` | `shared_input.rs`: `a_picture_that_waits_while_the_input_closes_is_not_handed_on` |
| `test_a_refused_reader_tells_it_once_and_asks_no_more` | `tests/share.rs`: `an_app_that_the_share_refuses_says_so_once_and_asks_no_more` |
| `test_the_app_s_network_option` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_app_asks_for_its_list` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_app_with_an_address_it_cannot_let_in_is_one_line_and_starts_nothing` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_app_says_who_else_its_page_is_for_and_tells_why_reading_fails` | `server/tests/pages.rs`: `start_says_where_the_page_is_and_who_else_it_is_for`; the lines: `tests/share.rs`, `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder`; the reasons: `shared_input.rs`, `each_reason_has_its_line` |
| `test_without_the_option_the_app_says_nothing_more` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` has every line that is printed |
| `test_the_app_tells_a_reason_in_one_write` | By reading: `print` in `src/computer.rs` writes a whole text under one lock and flushes it |
| `test_without_a_list_the_share_is_on_this_computer_only_and_closes_a_network_peer` | The server's book: who may ask is decided there (tests-server.md) |
| `test_a_listed_computer_reads_the_latest_picture` | `share.rs`: `a_listed_computer_reads_the_pictures_and_can_neither_open_the_page_nor_send` |
| `test_a_listed_computer_cannot_open_the_page_or_send_a_picture` | `share.rs`: `a_listed_computer_reads_the_pictures_and_can_neither_open_the_page_nor_send` |
| `test_a_computer_not_listed_is_closed_without_an_answer` | The server's book: who may ask is decided there (tests-server.md) |
| `test_every_other_name_is_refused_with_a_list` | The server's book: who may ask is decided there (tests-server.md) |
| `test_an_origin_that_is_not_the_page_its_host_names_is_refused_with_a_list` | The server's book: who may ask is decided there (tests-server.md) |
| `test_the_share_s_network_option` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_share_asks_for_its_list` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_share_with_an_address_it_cannot_let_in_is_one_line_and_starts_nothing` | commands book: "browser-share for the network …", "browser-app for the network …" |
| `test_the_share_says_who_else_it_is_for` | `src/share.rs`, the same name |
| `test_the_system_is_the_end_of_what_the_page_says_about_the_browser` | `engine/src/inputs.rs`, the test of `system_of` |
| `test_the_reader_says_which_system_each_picture_comes_from` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_the_reader_says_what_kind_of_share_each_picture_comes_from` | `shared_input.rs`: `each_picture_has_the_kind_of_share_that_it_came_from` |
| `test_the_app_s_view_says_what_is_shared` | `tests/share.rs`: `the_app_reads_the_shares_pictures_and_writes_only_in_its_own_folder` |
| `test_the_page_sends_the_kind_of_share_and_asks_for_a_large_picture` | `dev/tests/repository/look.rs`: `the_share_s_page_sends_the_kind_of_share_and_asks_for_a_large_picture` |
| `test_a_picture_that_cannot_be_read_leaves_the_system_as_it_was` | `shared_input.rs`, the same name |
| `test_the_engine_reads_a_shared_windows_picture_with_the_letters_the_setting_leads_to` | `shared_input.rs`: `a_shared_picture_from_windows_is_read_with_windows_letters_unless_the_player_chose_others`; what the letters read is in the readers' books |
| `test_the_app_reads_a_shared_windows_picture_with_windows_letters_when_left_on_auto` | `shared_input.rs`: `a_shared_picture_from_windows_is_read_with_windows_letters_unless_the_player_chose_others` |
| `test_the_app_s_page_shuts_it_down_and_answers_until_the_host_has_stopped` | `tests/share.rs`: `the_apps_page_shuts_it_down` |
| `test_a_stop_request_tells_the_app_s_page_before_the_host_stops` | `tests/run.rs`: `a_setting_is_saved_though_its_file_is_held_while_leafpeek_stops_and_the_page_is_told_before`; `browser-app` stops through the same `Running` |
| `test_the_app_s_page_opens_its_own_log_and_settings` | `tests/share.rs`: `the_apps_page_opens_its_own_log_and_settings` |
| `test_the_app_s_server_is_closed_even_when_the_host_s_stop_fails` | Not needed: in Rust stopping the host gives no error, and the port goes with the program |

## tests/test_development.py

| Test | Where |
|---|---|
| `test_a_task_file_loads_with_its_defaults` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_wrong_task_file_is_reported_with_its_file_and_field` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_wrong_platform_names_the_three_it_may_be` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_task_s_platform_is_read_and_any_by_default` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_task_file_that_is_not_a_list_of_names_and_values_is_reported` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_wrong_task_file_leaves_the_others_loaded` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_task_file_whose_name_is_not_a_plain_id_is_refused` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_heading_names_the_kind_and_amount` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_task_s_id_is_the_collector_s` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_counts_and_limits_as_the_collector_does` | development book (8,537 cases of the panel, the task files and their words) |
| `test_progress_counts_only_finished_results_of_that_task` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_starts_on_the_first_unfinished_task_and_moves_between_tasks` | development book (8,537 cases of the panel, the task files and their words) |
| `test_only_the_tasks_that_fit_are_shown_with_a_count_of_the_others` | development book (8,537 cases of the panel, the task files and their words) |
| `test_with_no_task_that_fits_the_panel_says_so_and_offers_no_button` | development book (8,537 cases of the panel, the task files and their words) |
| `test_when_the_source_is_not_known_every_task_is_shown_with_a_warning` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_panel_given_a_computer_other_than_mac_or_windows_treats_it_as_not_known` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_starts_on_the_first_unfinished_task_that_fits` | development book (8,537 cases of the panel, the task files and their words) |
| `test_pictures_from_is_mac_or_windows_or_not_known` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_made_from_a_hello_shows_only_the_tasks_that_fit` | development book (8,537 cases of the panel, the task files and their words) |
| `test_previous_and_next_are_shown_only_with_more_than_one_task` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_collected_task_is_green_and_keeps_its_button` | development book (8,537 cases of the panel, the task files and their words) |
| `test_capture_with_a_delay_counts_down_and_then_asks_once` | development book (8,537 cases of the panel, the task files and their words) |
| `test_capture_without_a_delay_asks_at_once` | development book (8,537 cases of the panel, the task files and their words) |
| `test_cancel_during_the_countdown_asks_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_start_recording_asks_and_the_panel_shows_the_time_and_stop` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_recording_that_failed_part_way_is_counted_since_its_pictures_are_kept` | development book (8,537 cases of the panel, the task files and their words) |
| `test_previous_and_next_are_hidden_during_a_countdown` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_refused_recording_gives_the_buttons_back` | development book (8,537 cases of the panel, the task files and their words) |
| `test_an_answer_is_shown_for_ten_seconds_and_a_refusal_in_red` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_stop_sent_at_start_is_answered_quietly` | development book (8,537 cases of the panel, the task files and their words) |
| `test_instructions_are_sent_whole_one_row_a_step_for_the_overlay_to_wrap` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_numbered_step_begins_its_own_row` | development book (8,537 cases of the panel, the task files and their words) |
| `test_every_row_of_the_panel_asks_to_be_wrapped_in_a_tone` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_task_s_buttons_come_directly_under_its_heading_then_the_answer_then_the_instructions` | development book (8,537 cases of the panel, the task files and their words) |
| `test_no_button_text_is_used_twice_in_any_state_of_the_panel` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_missing_tasks_folder_is_said_in_the_panel` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_wrong_task_file_is_listed_in_red` | development book (8,537 cases of the panel, the task files and their words) |
| `test_without_a_tasks_folder_the_panel_is_as_before` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_menu_is_first_even_with_no_tasks` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_menu_steps_through_its_levels_with_back` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_report_is_asked_for_after_the_countdown` | development book (8,537 cases of the panel, the task files and their words) |
| `test_cancel_asks_for_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_no_capture_or_recording_button_while_a_report_counts_down_or_saves` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_hover_that_was_not_counted_is_reported_in_two_clicks` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_report_s_answer_is_shown_and_counts_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_every_reader_that_comes_with_leafpeek_is_named_by_a_kind` | `development`: `every_reader_that_comes_with_leafpeek_is_named_by_a_kind` |
| `test_discard_last_is_offered_only_when_there_is_a_result_and_nothing_under_way` | development book (8,537 cases of the panel, the task files and their words) |
| `test_discard_last_asks_first_and_keep_sends_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_recording_s_length_and_pictures_are_shown_before_discarding` | development book (8,537 cases of the panel, the task files and their words) |
| `test_yes_discard_sends_the_request_and_waits_for_the_answer` | development book (8,537 cases of the panel, the task files and their words) |
| `test_previous_and_next_are_hidden_while_confirming_or_discarding` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_late_discard_answer_changes_no_state` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_report_answer_leaves_an_open_menu_as_it_is` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_recording_answer_for_another_task_leaves_the_recording` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_started_answer_while_nothing_records_sets_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_discard_answer_for_another_result_leaves_discarding` | development book (8,537 cases of the panel, the task files and their words) |
| `test_discard_last_stays_hidden_on_each_task_with_a_capture_being_written` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_capture_with_no_answer_gives_discard_last_back_after_30_seconds` | development book (8,537 cases of the panel, the task files and their words) |
| `test_two_captures_of_one_task_are_given_up_one_at_a_time` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_started_answer_for_another_task_or_a_second_one_changes_nothing` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_late_saved_of_a_recording_given_up_on_does_not_end_the_next_one` | development book (8,537 cases of the panel, the task files and their words) |
| `test_before_started_a_saved_leaves_the_recording_waiting_and_a_refusal_ends_it` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_failure_before_started_ends_the_recording_at_once` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_late_answer_of_a_recording_given_up_on_never_ends_the_next_one` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_recording_that_never_starts_is_given_up_after_30_seconds` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_recording_is_waited_for_until_its_longest_time_and_as_long_again` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_report_with_no_answer_is_given_up_after_60_seconds` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_discard_with_no_answer_is_given_up_after_60_seconds` | development book (8,537 cases of the panel, the task files and their words) |
| `test_a_late_answer_after_giving_up_is_shown_and_counted` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_counts_result_folders_with_no_task_file` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_panel_s_start_opens_no_result_to_count_leftovers` | development book (8,537 cases of the panel, the task files and their words) |
| `test_the_development_plugin_runs_draws_its_panel_and_ends_a_leftover_recording` | `tests/run.rs`: `in_development_mode_a_report_is_saved` |
| `test_a_development_host_shows_report_and_passes_a_report_to_the_collector` | `tests/run.rs`: `in_development_mode_a_report_is_saved` |
| `test_the_development_plugin_is_left_out_of_the_package` | Not needed: they are about the folders of Python's package |
| `test_nothing_outside_devtools_imports_from_it` | Not needed: they are about the folders of Python's package |

## tests/test_tasks.py

| Test | Where |
|---|---|
| `test_each_task_in_the_repository_loads_and_names_a_work_item_that_exists` | `development`: `each_task_of_the_repository_loads_and_names_a_work_item_that_exists` |

## tests/test_task_folders.py

| Test | Where |
|---|---|
| `test_newest_is_the_highest_numbered_result_folder` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_task_folders_matches_task_files_without_regard_to_case` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_task_folders_counts_the_space_deleting_would_free` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_task_folders_with_no_results_folder_is_empty` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_a_folder_spelled_differently_is_counted_under_its_task` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_without_task_file_names_the_folders_task_folders_marks` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_lists_each_folder_with_its_size_and_marks` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_without_git_says_not_a_checkout` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_header_on_a_detached_head_names_the_commit` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_header_in_a_checkout_with_no_commits_names_its_branch` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_a_folder_that_cannot_be_read_gives_one_line` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_counts_a_folder_spelled_differently` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_changes_nothing` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_without_task_files_exits_two` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_command_with_no_results_says_so` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_every_folder_with_a_task_file_says_so` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_sizes_are_in_megabytes_below_a_gigabyte` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |
| `test_the_recording_command_names_task_folders_in_its_help` | development book: its cases of the results' folders and of `leafpeek recording task-folders` |

## tests/test_tables.py

| Test | Where |
|---|---|
| `test_the_tables_keep_only_clean_facts` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_file_that_does_not_match_meta_is_refused` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_wrong_record_count_is_refused` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_missing_field_is_refused` | making book: the 98 cases "tables …" and "icons …" |
| `test_an_unknown_kind_of_item_is_refused` | making book: the 98 cases "tables …" and "icons …" |
| `test_writing_twice_gives_the_same_bytes_and_reports_changes` | making book: the 98 cases "tables …" and "icons …" |
| `test_the_command_leaves_the_tables_alone_when_a_file_is_wrong` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_field_of_another_type_is_refused` | making book: the 98 cases "tables …" and "icons …" |
| `test_neither_table_changes_when_one_cannot_be_written` | `rust/dev/src/making/tables.rs`: `no_table_changes_when_one_cannot_be_written` |
| `test_the_equipment_table_keeps_stats_slots_and_scroll_effects` | making book: the 98 cases "tables …" and "icons …" |
| `test_the_update_refuses_what_it_does_not_expect_and_writes_nothing` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_standard_stat_written_as_text_is_taken_as_its_number` | making book: the 98 cases "tables …" and "icons …" |
| `test_ids_whose_records_agree_are_marked_as_one_item` | making book: the 98 cases "tables …" and "icons …" |
| `test_one_field_that_differs_leaves_the_answer_open` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_third_id_that_differs_leaves_the_answer_open` | making book: the 98 cases "tables …" and "icons …" |
| `test_equipment_whose_records_agree_is_not_marked` | making book: the 98 cases "tables …" and "icons …" |
| `test_a_mark_that_changes_is_among_the_changes_the_update_prints` | making book: the 98 cases "tables …" and "icons …" |
| `test_the_three_tables_carry_one_generation_that_changes_with_any_file` | making book: the 98 cases "tables …" and "icons …" |
| `test_tables_of_one_run_pass_the_check` | The readers, which read the tables while they are built |
| `test_a_failure_between_two_moves_leaves_tables_the_loaders_refuse` | `dev/src/making/tables.rs`: `no_table_changes_when_one_cannot_be_written`; tables of two refreshes are refused when Rust is built (`reader/build.rs`) |
| `test_a_table_of_another_generation_or_none_is_refused` | The readers, which read the tables while they are built |

## tests/test_minimap_font.py

| Test | Where |
|---|---|
| `test_warning_learns_the_pair_wa_not_ar` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_victoria_learns_the_pair_vi_not_ic` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_learned_pair_reads_its_title_back` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_word_two_pair_placements_fit_stays_unsettled` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_pair_with_a_known_letter_s_ink_is_not_taken` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_pair_no_wider_than_a_known_letter_of_it_is_not_taken` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_letter_and_a_pair_never_share_ink_whatever_the_order` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_word_nothing_fits_even_with_a_pair_still_stops_and_names_it` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_line_with_one_piece_fewer_than_its_letters_is_split_into_words` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_line_with_fewer_gaps_than_spaces_is_refused_never_cut_short` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_text_with_an_empty_word_is_refused_with_a_message_naming_it` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_pair_already_known_is_learned_again_from_the_same_title` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_a_pair_must_be_one_piece_of_ink` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_the_gap_of_each_pair_of_letters_is_learned` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_gaps_that_disagree_stop_the_run` | making book: "what titles teach …" (400) and "minimap-font, …" |
| `test_the_pairs_are_written_and_read_back` | making book: "what titles teach …" (400) and "minimap-font, …" |

## tests/test_description_font.py

| Test | Where |
|---|---|
| `test_letters_learned_from_drawn_names_read_those_names_back` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_letter_is_learned_only_when_two_names_agree_on_it` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_learner_can_start_from_letters_already_known` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_pair_never_seen_reads_inside_one_linked_group_and_not_across_two` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_space_is_solved_with_the_letters` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_space_no_gap_settles_is_the_mac_s_and_reads_the_same` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_spacing_no_gap_measured_is_marked_predicted_and_a_run_that_measures_it_drops_the_mark` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_predicted_mark_changes_no_reading` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_pair_seen_with_two_gaps_writes_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_gaps_that_no_spacing_explains_write_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_two_candidates_fit_equally_is_not_taken` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_letters_that_touch_with_nothing_known_around_them_are_not_taken` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_with_two_touching_letters_is_taken_with_the_pair_as_one_entry` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_pair_is_learned_only_when_two_names_show_it` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_single_letters_fit_never_tries_a_pair` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_a_pair_lets_in_never_stops_a_run_that_learns_without_it` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_a_pair_lets_in_may_teach_more_when_it_changes_nothing_learned_without_it` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_a_pair_lets_in_may_set_a_capital_s_before_that_no_gap_set` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_a_pair_lets_in_may_join_two_groups_of_linked_letters` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_a_pair_lets_in_that_changes_what_reading_depends_on_is_set_aside` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_taken_only_after_a_pair_line_keeps_its_reason_when_the_pair_lines_are_set_aside` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_pair_and_a_letter_agreed_in_one_round_with_one_ink_write_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_command_says_which_pair_it_learned` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_name_with_an_empty_word_is_refused_with_a_message_naming_it` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_with_fewer_gaps_than_spaces_fits_no_name` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_pair_with_a_known_letter_s_ink_or_of_two_pieces_or_no_wider_is_refused` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_letter_with_two_inks_writes_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_name_not_in_the_table_is_never_taken` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_committed_improved_name_is_taken_and_teaches_its_signs` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_an_improved_name_is_refused_when_the_table_lacks_it_or_it_was_not_committed` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_one_item_s_name_with_two_n_is_one_witness` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_kept_sample_of_an_improved_name_teaches_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_candidates` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_command_refuses_on_windows_without_a_font_set` | Changed: the program asks for a font set on Windows by the system it was built for; not tried there |
| `test_a_dry_run_writes_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_command_writes_the_overlay_with_every_letter_not_learned_left_out` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_run_that_takes_no_line_or_clashes_writes_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_committed_crops_are_always_read` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_each_group_s_smallest_before_is_0_so_that_every_seen_pair_reads` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_in_a_recording_a_line_counts_only_when_the_frame_before_showed_it_too` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_single_picture_counts_alone` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_broken_samples_are_skipped_and_said` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_run_that_would_lose_letters_writes_nothing_unless_told` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_report_says_when_the_space_is_the_mac_s_and_when_no_letter_had_two_names` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_an_empty_row_is_parsed_as_bool` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_sample_whose_names_are_not_texts_is_skipped_and_said` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_frame_that_cannot_be_read_is_skipped_said_and_breaks_the_chain` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_capture_failure_between_two_frames_breaks_the_chain` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_description_shows_the_gender_of_equipment_only_one_gender_can_wear` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_line_with_the_gender_after_the_name_teaches_it_and_not_another_f` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_missing_source_is_refused_by_name` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_a_task_s_folder_is_refused_and_its_results_named` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_an_empty_folder_and_a_range_with_no_frame_are_refused` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_the_command_says_why_a_source_gave_nothing` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_an_empty_source_or_a_samples_folder_not_made_yet_is_noted_and_the_others_are_read` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_when_every_source_gives_nothing_the_run_stops_with_each_reason` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |
| `test_bold14_given_pictures_says_it_does_not_learn_from_them_not_that_there_are_none` | making book: "what lines of bold 14 teach …" (500), "what lines of bold 12 teach …" (500) and "description-font, …" |

## tests/test_build_templates.py

| Test | Where |
|---|---|
| `test_a_missing_digit_is_added_and_the_others_are_kept` | making book: "build-templates, …" |
| `test_a_digit_unlike_the_stored_one_is_refused_and_nothing_is_written` | making book: "build-templates, …" |
| `test_an_unchecked_label_is_refused` | making book: "build-templates, …" |
| `test_a_large_frame_whose_badge_is_not_an_exact_double_is_refused` | making book: "build-templates, …" |
| `test_a_label_whose_level_does_not_fit_the_badge_is_refused` | making book: "build-templates, …" |
| `test_a_frame_not_named_recording_colon_frame_is_explained` | making book: "build-templates, …" |
| `test_a_missing_frame_is_named` | making book: "build-templates, …" |
| `test_a_label_with_an_empty_level_is_refused_as_having_none` | making book: "build-templates, …" |
| `test_the_full_build_refuses_in_one_line_and_writes_nothing` | making book: "build-templates, …" |
| `test_a_tall_frame_at_normal_size_is_used_as_it_is` | making book: "build-templates, …" |
| `test_a_doubled_frame_is_halved_because_no_bar_shows_at_its_own_size` | making book: "build-templates, …" |
| `test_the_full_build_refuses_a_label_without_a_value_it_needs` | making book: "build-templates, …" |
| `test_the_full_build_writes_no_label_picture_when_a_later_frame_is_refused` | making book: "build-templates, …" |
| `test_the_full_build_refuses_a_level_whose_digits_do_not_match_the_badge` | making book: "build-templates, …" |
| `test_the_full_build_refuses_a_level_digit_that_differs_between_frames` | making book: "build-templates, …" |
| `test_the_full_build_refuses_a_label_of_another_exp_format` | making book: "build-templates, …" |
| `test_the_full_build_refuses_no_frames` | making book: "build-templates, …" |
| `test_the_full_build_keeps_the_stored_level_digits` | making book: "build-templates, …" |
| `test_the_full_build_refuses_a_digit_unlike_the_stored_one` | making book: "build-templates, …" |
| `test_the_full_build_takes_an_empty_exp_format_as_number_and_percent` | making book: "build-templates, …" |

## tests/test_letter_groups.py

| Test | Where |
|---|---|
| `test_the_letters_drawn_here_are_one_piece_each_but_the_split_ones_and_all_differ` | Not needed: about the drawings of that test alone |
| `test_results_are_those_written_before_the_two_copies_became_one` | making book: "what titles teach …", "what lines of bold … teach …" |
| `test_the_shared_groupings_read_the_known_letters_as_they_go` | making book: "what titles teach …", "what lines of bold … teach …" |

## tests/test_collect.py

| Test | Where |
|---|---|
| `test_a_full_guide` | making book: "collect, …" |
| `test_skipping_a_step_and_overriding_the_set` | making book: "collect, …" |
| `test_ctrl_c_keeps_the_finished_steps` | making book: "collect, …" |
| `test_the_summary_counts_capture_failures` | making book: "collect, …" |
| `test_the_summary_counts_capture_failures_of_an_interrupted_step` | making book: "collect, …" |

## tests/test_label_window.py

| Test | Where |
|---|---|
| `test_save_check_move_and_pick_up_a_draft` | Changed: a page in place of a window. `rust/dev/src/making/label.rs`: `save_check_move_and_pick_up_a_draft`, `the_pictures_are_whole_and_only_for_this_page` |
| `test_the_command_is_listed` | `leafpeek-dev label --help` |
