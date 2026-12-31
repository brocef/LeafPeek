# The Python tests of the settings, the plugins, their processes, `leafpeek host-process` and what the settings window's buttons open

Where each test function of this part is covered:

- **book:** `host-plugins.jsonl.gz` (`tools/answers_host_plugins.py`), with the functions that its cases ask. "From the test" means that cases were taken from what that test itself asks (`tools/answers_host_harvest.py`).
- **`settings.jsonl.gz`, `plugin-protocol.jsonl.gz`, `host-process.jsonl.gz`:** the books of `tools/answers_host.py`, compared by `leafpeek-dev host-books`.
- **`program.rs`:** Rust's own tests with real programs, in `rust/host/src/plugins/`.
- Rules that no Python test holds have tests of their own in Rust: `rust/host/src/plugins/running/tests.rs` (turning off, starting and closing at the same moment), `rust/host/tests/settings_files.rs`, `rust/host/tests/plugin_folders.rs` and `rust/files/tests/half_moved.rs`.

For each test the place was chosen by what the test is about; that its every line is asked for there was not checked one by one. **Not covered** marks the ones that nothing asks for.

The tests of files that are damaged, held, refused or cut off were traced one by one on 2026-12-28, and each row names the test or the case. Before that some of them said "from the test", but the cases that were taken from them only read the
settings' declarations or a whole file: nothing held or damaged it. The rows of other matters that say so were not traced again.

## tests/test_settings.py

| Test | Where |
|---|---|
| `test_one_setting_of_each_type_is_kept_in_the_order_declared` | book, from the test: declarations |
| `test_a_declaration_that_breaks_a_rule_is_left_out_and_the_others_stay` | book, from the test: declarations |
| `test_a_number_s_default_or_limit_too_large_for_a_float_leaves_out_only_that_setting` | book, from the test: declarations |
| `test_a_declaration_holding_a_whole_number_too_long_to_write_is_left_out_plainly` | `rust/yaml/tests/limits.rs`; book: yaml |
| `test_a_setting_whose_name_is_a_whole_number_too_long_to_write_is_left_out_plainly` | `rust/yaml/tests/limits.rs`; book: yaml |
| `test_a_whole_number_setting_may_have_any_whole_number_as_a_limit` | book, from the test: declarations |
| `test_restart_is_allowed_for_the_core_only` | book, from the test: declarations |
| `test_names_that_yaml_or_the_core_would_take_are_refused` | book, from the test: declarations |
| `test_every_plugin_gets_started_first` | `settings.jsonl.gz`: file (what is declared) |
| `test_values_that_fit` | `settings.jsonl.gz`: declarations (tries) |
| `test_values_that_do_not_fit` | `settings.jsonl.gz`: declarations (tries) |
| `test_a_number_too_large_for_a_float_does_not_fit` | `settings.jsonl.gz`: declarations (tries) |
| `test_a_problem_names_the_file_the_setting_the_value_and_what_is_allowed` | book, from the test: excerpt |
| `test_a_value_is_written_as_the_player_would_write_it` | book: file, excerpt |
| `test_the_core_s_declarations_read_without_problems` | book, from the test: declarations, excerpt |
| `test_the_written_text_has_a_comment_above_each_setting_and_reads_back_as_the_values` | book: file; `settings.jsonl.gz` |
| `test_the_core_s_file_warns_about_windows_paths_and_says_what_applies_later` | `settings.jsonl.gz`: file, with the core's own settings |
| `test_the_data_folder_s_advice_holds_in_a_file_and_on_a_page` | `settings.jsonl.gz`: file, with the core's own settings; the page has its own tests |
| `test_windows_forms_of_a_file_are_read` | book, from the test: parse |
| `test_a_file_that_cannot_be_read_says_why` | book, from the test: parse |
| `test_an_empty_file_holds_no_values` | book, from the test: parse |
| `test_a_missing_file_is_written_with_the_defaults` | book, from the test: declarations |
| `test_a_missing_setting_is_added_and_the_others_kept` | book, from the test: parse |
| `test_a_name_that_is_not_declared_is_kept` | book, from the test: parse |
| `test_a_bad_value_gives_that_setting_s_default_only` | book, from the test: parse |
| `test_a_number_too_large_for_a_float_in_a_file_gives_the_default` | book, from the test: excerpt, parse |
| `test_a_value_yaml_cannot_build_makes_the_file_unreadable` | book, from the test: parse |
| `test_a_whole_number_too_long_to_write_makes_the_file_unreadable` | book, from the test: parse |
| `test_a_whole_number_too_long_to_write_while_running_keeps_the_values_it_had` | book, from the test: parse |
| `test_a_file_nested_too_deep_cannot_be_read` | book, from the test: parse |
| `test_repeated_aliases_too_deep_are_refused_quickly` | `rust/yaml/tests/limits.rs`; book: yaml |
| `test_a_file_100_deep_is_read_and_written_back` | book, from the test: parse |
| `test_a_value_that_holds_itself_cannot_be_read` | book, from the test: parse |
| `test_a_file_nested_too_deep_while_running_keeps_the_values_it_had` | book, from the test: parse |
| `test_a_declaration_nested_too_deep_or_holding_itself_is_left_out` | book, from the test: declarations |
| `test_a_damaged_file_at_start_gives_every_default_and_is_kept_and_copied_before_a_write` | `settings.jsonl.gz`: "others: broken at the start, then set" |
| `test_a_change_is_taken_in_only_when_it_is_the_same_at_two_checks` | book, from the test: parse |
| `test_a_change_is_taken_in_and_only_once` | book, from the test: parse |
| `test_while_running_a_damaged_file_keeps_the_last_good_values_and_is_reported_once` | `settings.jsonl.gz`: "others: broken while it runs" |
| `test_a_number_too_large_for_a_float_while_running_keeps_the_host_going` | book, from the test: parse |
| `test_a_deleted_file_is_written_again_with_the_defaults_and_the_remembered_started` | book: file; `settings.jsonl.gz` |
| `test_an_edit_and_a_change_from_a_display_are_both_kept` | book, from the test: parse |
| `test_its_own_write_is_not_taken_for_the_player_s` | book: file; `settings.jsonl.gz` |
| `test_a_folder_that_cannot_be_written_keeps_the_values_for_the_run` | `settings.jsonl.gz`: "others: cannot be written at the start" |
| `test_a_replacement_that_keeps_failing_is_tried_three_times_and_reported` | `settings.jsonl.gz`: "others: cannot be written at the start"; `rust/host/tests/settings_files.rs`: `a_new_file_that_does_not_reach_the_disk_takes_nobody_s_place` (a full disk: three tries, and no file is left over) |
| `test_a_setting_of_another_version_is_kept_exactly` | book, from the test: declarations, parse |
| `test_a_number_is_written_with_its_meaning` | book, from the test: declarations, parse |
| `test_a_number_with_a_long_tail_is_written_short` | book, from the test: declarations |
| `test_a_written_number_always_passes_its_own_setting_s_checks` | book, from the test: declarations, parse |
| `test_a_number_the_player_typed_is_written_back_exactly` | book, from the test: parse |
| `test_a_number_leafpeek_worked_out_is_written_short` | book: file; `settings.jsonl.gz` |
| `test_a_number_the_player_typed_over_a_display_s_change_is_kept_exactly` | book, from the test: parse |
| `test_a_deleted_file_is_written_again_with_the_defaults_in_full` | `settings.jsonl.gz`: "others: deleted" |
| `test_a_file_that_cannot_be_opened_counts_as_damaged_and_is_kept_as_a_copy` | `rust/host/tests/held_settings.rs`: `a_file_that_the_player_may_not_read_is_kept_beside_the_new_one` |
| `test_a_file_that_cannot_be_opened_or_kept_is_not_written_over` | `rust/host/tests/held_settings.rs`: `a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before` |
| `test_a_broken_file_is_kept_under_the_next_name_when_one_appears_before_the_move` | `rust/host/tests/held_settings.rs`: `a_damaged_file_is_kept_under_the_next_name_when_one_appears_before_the_move` |
| `test_a_broken_file_is_kept_without_os_link` | not needed: in Rust the system's own call is always there. A disk that refuses it: book: file (unmovable) |
| `test_a_broken_file_on_a_disk_without_hard_links_is_left_where_it_is_and_not_written_over` | `rust/host/tests/held_settings.rs`: `a_damaged_file_that_cannot_be_kept_as_a_copy_is_not_written_over` |
| `test_excerpt_cuts_a_long_value_and_never_fails` | book, from the test: excerpt |
| `test_a_value_that_grows_when_written_gives_a_short_problem` | book, from the test: excerpt, parse |
| `test_a_declaration_whose_default_grows_when_written_gives_a_short_problem` | book, from the test: declarations |
| `test_a_mapping_named_by_dates_gives_a_problem_not_an_error` | book, from the test: declarations, parse |
| `test_names_that_share_a_list_are_written_so_the_file_reads_back` | book, from the test: parse |
| `test_a_setting_s_declaration_as_a_display_reads_it` | `host-process.jsonl.gz`: session (the view) |
| `test_a_failed_write_names_only_the_values_the_file_does_not_hold` | book: file; `settings.jsonl.gz` |
| `test_with_no_file_every_value_is_unsaved_until_the_player_s_own_file_is_taken_in` | book: file; `settings.jsonl.gz` |
| `test_a_damaged_file_that_cannot_be_kept_as_a_copy_leaves_every_value_unsaved` | `rust/host/tests/held_settings.rs`: `a_damaged_file_that_cannot_be_kept_as_a_copy_is_not_written_over` |

## tests/test_plugins.py

| Test | Where |
|---|---|
| `test_a_plugin_gets_values_events_and_clicks_and_saves_at_the_end` | book, from the test: drawing |
| `test_misbehaving_plugins_do_not_disturb_the_others` | book, from the test: drawing |
| `test_a_plugin_that_keeps_crashing_is_turned_off_and_can_be_turned_on_again` | book: plugins |
| `test_turning_a_plugin_off_ends_it_and_takes_its_drawing_away` | book: plugins |
| `test_a_plugin_with_a_wrong_manifest_is_left_out` | book, from the test: manifests |
| `test_a_plugin_whose_folder_cannot_be_opened_is_left_out_and_the_log_says_why` | `rust/host/tests/plugin_folders.rs`: `a_plugin_yaml_that_cannot_be_opened_is_told` |
| `test_a_plugin_that_hangs_is_started_again_and_its_drawing_goes_away` | book: plugins; `program.rs`: `a_plugin_that_reads_nothing_hangs_after_ten_seconds` |
| `test_what_could_not_be_drawn_is_refused` | book, from the test: drawing |
| `test_a_command_that_cannot_run_turns_off_only_its_plugin` | `program.rs`: `a_program_that_is_not_there_is_named`; book: plugins |
| `test_a_failure_in_the_bridge_itself_counts_as_a_crash_of_that_plugin` | not needed: a step of Rust has no error of its own to raise there |
| `test_drawings_sent_without_a_pause_are_held_back` | book, from the test: drawing |
| `test_no_pause_in_reading_plugin_output` | `program.rs`: `of_a_flood_of_drawings_the_newest_is_shown` |
| `test_a_burst_of_stale_drawings_does_not_delay_the_newest` | book, from the test: drawing |
| `test_a_collect_between_drawings_is_handled_and_only_the_newest_is_checked` | book, from the test: drawing |
| `test_an_unreadable_line_does_not_drop_a_waiting_drawing` | book, from the test: drawing |
| `test_a_click_s_extra_drawing_does_not_leave_the_plugin_a_step_behind` | book, from the test: drawing |
| `test_a_step_renews_only_within_the_share` | book: plugins |
| `test_a_renewal_allows_two_checks_and_no_more` | book, from the test: drawing |
| `test_a_huge_line_each_step_counts_its_reading_as_work` | `program.rs`: `a_line_that_is_too_long_is_refused_and_the_next_one_is_read` |
| `test_a_refused_check_is_recorded_before_the_run_settles` | book, from the test: drawing |
| `test_a_run_s_threads_end_without_another_step` | `program.rs`: `a_plugin_is_greeted_draws_is_told_goodbye_and_ends_by_itself` |
| `test_a_run_closed_while_its_reader_is_held_says_goodbye` | `program.rs`: `a_plugin_is_greeted_draws_is_told_goodbye_and_ends_by_itself` |
| `test_a_plugin_that_runs_well_again_has_no_problem` | book: plugins |
| `test_too_many_buttons_or_letters_are_refused` | book, from the test: drawing |
| `test_today_s_drawing_reaches_a_display_converted` | book, from the test: drawing |
| `test_data_that_a_browser_could_not_read_is_refused` | `plugin-protocol.jsonl.gz`: draw, lines |
| `test_a_click_that_is_not_a_button_goes_to_on_click_and_a_button_wins` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_the_manifest_s_on_is_read_although_yaml_turns_the_key_into_true` | book, from the test: manifests |
| `test_a_plugin_in_a_folder_named_core_is_not_started` | book, from the test: manifests |
| `test_a_plugin_is_told_the_stint_of_each_event` | book, from the test: drawing |
| `test_a_plugin_on_at_the_start_gets_the_events_from_before_its_program_ran` | `plugin-protocol.jsonl.gz`: sent |
| `test_a_plugin_turned_on_later_gets_the_events_from_its_start_on` | book, from the test: drawing |
| `test_a_plugin_turned_off_and_on_gets_no_event_from_before` | book, from the test: drawing |
| `test_a_start_that_fails_leaves_no_subscription_behind` | book: plugins |
| `test_too_many_events_before_the_first_step_count_as_a_crash_and_it_starts_again` | book: plugins |
| `test_closing_before_the_first_step_ends_the_subscriptions` | book: plugins |
| `test_a_plugin_asking_for_an_old_event_name_is_told_the_new_one` | book, from the test: manifests |
| `test_plugin_on_given_an_old_event_name_says_the_new_one` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_a_plugin_reads_its_settings_and_is_told_when_they_change` | `plugin-protocol.jsonl.gz`: sent |
| `test_what_a_plugin_writes_on_standard_error_is_in_its_log_with_the_time` | book, from the test: drawing |
| `test_a_loud_plugin_does_not_hold_up_the_host_and_its_log_keeps_its_size` | book, from the test: drawing |
| `test_a_crash_is_in_the_plugin_s_log_after_its_last_lines_and_in_the_core_s` | book: plugins |
| `test_a_plugin_turned_off_after_crashes_says_so_in_both_logs` | book: plugins |
| `test_a_crash_noticed_on_a_step_does_not_wait_for_output_that_never_ends` | book: plugins |
| `test_a_plugin_that_reads_nothing_and_one_that_does_not_end_say_so` | `program.rs`: `a_plugin_that_reads_nothing_hangs_after_ten_seconds`; book: plugins |
| `test_turning_a_plugin_off_and_shutting_down_are_in_its_log` | book: plugins |
| `test_the_same_traceback_again_is_counted_not_printed` | book, from the test: drawing |
| `test_a_plugin_cannot_draw_a_dialog` | book, from the test: drawing |
| `test_nothing_of_a_running_plugin_s_drawing_with_a_dialog_is_drawn` | book, from the test: drawing |
| `test_a_crash_ends_the_programs_the_plugin_started` | `program.rs`: `a_program_that_does_not_end_is_ended_with_what_it_started` |
| `test_ending_politely_ends_the_programs_too` | `program.rs`: `a_program_that_does_not_end_is_ended_with_what_it_started` |
| `test_the_group_is_ended_only_while_its_leader_is_unreaped` | `rust/mac-dev/tests/processes.rs` |
| `test_a_program_collected_behind_the_host_s_back_is_not_signalled` | `rust/mac-dev/tests/processes.rs` |
| `test_nothing_follows_leafpeek_s_line_about_a_crash` | `program.rs`: `a_long_line_on_standard_error_is_cut_and_a_silenced_run_says_nothing_more` |
| `test_a_program_outside_the_group_is_left_alone_and_silent` | `program.rs`: `a_long_line_on_standard_error_is_cut_and_a_silenced_run_says_nothing_more`; `rust/mac-dev/tests/processes.rs` |
| `test_a_plugin_the_host_could_not_finish_starting_is_ended_with_its_programs` | `rust/host/src/plugins/program.rs`: `a_program_whose_threads_cannot_start_is_not_left_running`, and `a_program_that_does_not_end_is_ended_with_what_it_started` for the programs that it started |
| `test_a_closed_plugin_log_is_not_opened_again` | the logs: `rust/telling/tests/logs.rs` |
| `test_a_run_turned_off_is_silenced_once_its_output_had_its_time` | book: plugins; `program.rs`: `a_long_line_on_standard_error_is_cut_and_a_silenced_run_says_nothing_more` |
| `test_two_names_are_the_same_once_every_capital_i_is_a_lowercase_l` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_moves_a_file_to_a_free_name_and_never_replaces_one` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_without_links_leaves_no_empty_file_when_the_new_one_cannot_be_closed` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_moves_companions_to_the_same_new_name` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_moves_the_file_back_when_a_companion_cannot_be_moved` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_takes_the_next_name_when_another_program_made_it_meanwhile` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_reports_both_errors_when_a_move_cannot_be_undone` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_a_manifest_value_that_grows_when_written_is_refused_quickly` | book: plugins |
| `test_a_manifest_s_on_that_grows_when_written_gives_a_short_reason` | book: plugins |
| `test_a_manifest_value_of_the_wrong_kind_is_refused` | book: plugins |
| `test_a_manifest_with_a_number_or_true_or_false_for_text_is_read` | book: plugins |
| `test_only_the_development_plugin_may_ask_to_collect` | `plugin-protocol.jsonl.gz`: sent; `plugin-protocol.jsonl.gz`: lines |
| `test_a_plugin_allowed_to_collect_is_answered_and_told_the_tasks_folder` | `plugin-protocol.jsonl.gz`: sent |
| `test_a_plugin_allowed_to_collect_is_told_where_the_pictures_come_from` | `plugin-protocol.jsonl.gz`: sent |
| `test_a_plugin_not_allowed_to_collect_is_not_told_the_tasks_folder` | `plugin-protocol.jsonl.gz`: sent |
| `test_a_plugin_allowed_to_collect_on_a_host_without_a_collector_is_not_told_the_tasks_folder` | `plugin-protocol.jsonl.gz`: sent |
| `test_a_yaml_cannot_give_a_plugin_leave_to_collect` | `plugin-protocol.jsonl.gz`: manifest |
| `test_turning_the_development_plugin_off_ends_its_task_recording` | the collector's list (the host's loop) |
| `test_a_crash_of_the_development_plugin_ends_its_task_recording` | `rust/host/src/plugins/running/tests.rs`: `a_crash_of_the_development_plugin_ends_its_task_recording_and_that_of_another_does_not` |
| `test_another_plugin_ending_ends_no_task_recording` | the collector's list (the host's loop) |
| `test_a_plugin_that_cannot_be_ended_is_left_with_one_warning_and_the_host_goes_on` | book: plugins |
| `test_a_short_title_for_the_dock_is_read_and_a_wrong_one_ignored_with_one_log_line` | book, from the test: manifests |
| `test_two_plugins_in_one_python_count_their_repeated_errors_apart` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_finishing_a_plugin_twice_saves_once` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_run_hands_the_plugin_over_to_a_host_that_is_loading_it_and_reads_nothing` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_without_os_link_takes_the_first_free_name` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_set_aside_without_os_link_never_replaces_a_name_taken_after_the_look` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_a_move_without_os_link_that_fails_leaves_the_file_and_says_why` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_an_attribute_error_from_os_link_itself_is_passed_on` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_a_plugin_turned_off_just_before_the_program_ends_is_still_ended` | book: plugins |
| `test_python_does_not_wait_at_its_end_for_the_lines_about_a_crash` | not needed: a Rust program does not wait for its threads at its end |
| `test_plugins_start_the_kind_of_run_they_are_given` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_the_tests_that_need_a_program_are_the_reviewed_ones` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_a_test_left_to_programs_without_a_reason_stops_the_run` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |
| `test_start_starts_the_kind_of_run_that_the_test_is_named_after` | not here: Python's plugin library or the test tools; the Rust one has its own tests in `rust/plugin/tests/` |

## tests/test_held_files.py

| Test | Where |
|---|---|
| `test_a_file_refused_for_a_moment_is_read` | `rust/host/tests/as_on_windows.rs`: `a_held_file_is_tried_again_and_then_told_as_held` |
| `test_a_file_that_stays_refused_is_told_from_every_other_error` | `rust/host/tests/as_on_windows.rs`: `a_held_file_is_tried_again_and_then_told_as_held` |
| `test_any_other_error_comes_at_once` | `rust/host/tests/held_settings.rs`: `any_other_error_of_a_file_comes_at_once` |
| `test_what_a_refusal_means_where_the_system_tells` | `rust/host/tests/as_on_windows.rs`; on Windows itself `rust/host/tests/held.rs`: `a_file_that_the_player_may_not_read_is_told_after_the_last_try`, `a_file_that_is_held_is_none_that_the_player_may_not_read` |
| `test_windows_is_asked_after_the_last_try_only` | `rust/host/tests/as_on_windows.rs` |
| `test_a_file_that_the_player_may_not_read_is_treated_the_same_everywhere` | `rust/host/tests/held_settings.rs`: `a_file_that_the_player_may_not_read_is_kept_beside_the_new_one` |
| `test_a_file_that_windows_really_holds` | `rust/host/tests/held.rs`, on Windows alone |
| `test_a_change_while_the_file_is_held_for_a_moment_is_written` | `rust/host/tests/held_settings.rs`: `a_change_while_the_file_is_held_for_a_moment_is_written` |
| `test_a_change_while_the_file_stays_held_is_written_once_it_is_free` | `settings.jsonl.gz`: "others: held while it runs", "others: held while it runs, changed too" |
| `test_two_changes_while_the_file_is_held_are_both_written_and_the_second_does_not_wait_again` | `rust/host/tests/held_settings.rs`: `two_changes_while_the_file_is_held_are_both_written_and_the_second_does_not_wait_again` |
| `test_a_file_that_was_deleted_after_it_was_held_is_written_with_the_change` | `rust/host/tests/held_settings.rs`: `a_file_that_was_deleted_after_it_was_held_is_written_with_the_change` |
| `test_half_a_save_seen_as_the_hold_ends_is_not_believed` | `rust/host/tests/held_settings.rs`: `half_a_save_seen_as_the_hold_ends_is_not_believed` |
| `test_a_file_that_is_damaged_when_the_hold_ends_is_set_aside_and_the_change_written` | `rust/host/tests/held_settings.rs`: `a_file_that_is_damaged_when_the_hold_ends_is_set_aside_and_the_change_written` |
| `test_another_error_after_the_hold_changes_nothing` | `rust/host/tests/held_settings.rs`: `another_error_after_the_hold_changes_nothing` |
| `test_a_file_that_can_be_read_but_not_yet_replaced_is_written_later_and_the_change_is_never_shown_as_saved` | `settings.jsonl.gz`: "others: cannot be replaced" |
| `test_a_value_that_does_not_fit_in_an_edit_made_during_the_hold_is_told` | `settings.jsonl.gz`: "others: changed in both, wrong in the file" |
| `test_a_waiting_change_is_written_at_the_end` | `settings.jsonl.gz`: "others: held at the start, free at the end" |
| `test_the_last_write_is_tried_as_often_as_any_other` | `rust/host/tests/held_settings.rs`: `the_last_write_is_tried_as_often_as_any_other` |
| `test_a_change_is_written_when_the_damaged_file_it_waited_for_is_deleted` | `rust/host/tests/held_settings.rs`: `a_change_is_written_when_the_damaged_file_it_waited_for_is_deleted` |
| `test_a_change_after_a_damaged_file_was_deleted_is_written_at_once` | `rust/host/tests/held_settings.rs`: `a_change_after_a_damaged_file_was_deleted_is_written_at_once` |
| `test_a_change_that_cannot_be_written_is_tried_again_each_second` | `settings.jsonl.gz`: "others: cannot be replaced" |
| `test_an_edit_does_not_undo_a_change_that_could_not_be_written` | `rust/host/tests/held_settings.rs`: `an_edit_saved_between_two_tries_is_taken_in` |
| `test_a_change_that_could_not_be_written_is_written_at_the_end` | `settings.jsonl.gz`: "others: cannot be replaced, free at the end" |
| `test_the_player_is_told_when_the_file_and_a_display_changed_the_same_setting` | `settings.jsonl.gz`: "others: changed in both, the same setting", "others: held while it runs, changed too" |
| `test_nothing_looks_saved_while_a_file_held_since_the_start_is_taken_in` | `settings.jsonl.gz`: "others: held at the start, set meanwhile" (what is unsaved after each step; at the moment of the write itself: by reading) |
| `test_what_is_not_saved_while_the_file_is_held_is_all_that_cannot_be_compared` | `rust/host/tests/held_settings.rs`: `a_file_held_at_the_look_before_a_try_is_not_replaced` |
| `test_a_damaged_file_that_cannot_be_moved_is_tried_again` | `rust/host/tests/held_settings.rs`: `a_damaged_file_that_cannot_be_moved_is_left_and_tried_again` |
| `test_at_the_end_a_file_that_is_just_being_written_is_left_alone` | `rust/host/tests/held_settings.rs`: `at_the_end_a_file_that_is_just_being_written_is_left_alone` |
| `test_at_the_end_the_two_looks_are_a_moment_apart` | `rust/host/tests/held_settings.rs`: `at_the_end_the_two_looks_are_a_moment_apart_and_another_error_is_named` |
| `test_at_the_end_another_error_is_named` | `rust/host/tests/held_settings.rs`: `at_the_end_the_two_looks_are_a_moment_apart_and_another_error_is_named` |
| `test_a_waiting_change_that_cannot_be_written_at_the_end_is_told_and_the_file_left` | `settings.jsonl.gz`: "others: held while it runs until the end", "others: held at the start until the end" |
| `test_a_change_while_windows_holds_the_file` | `rust/host/tests/held.rs`, on Windows alone |
| `test_a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before` | `rust/host/tests/held_settings.rs`: `a_healthy_file_is_not_set_aside_since_it_could_not_be_read_or_moved_before` |
| `test_a_damaged_file_is_still_set_aside_at_once` | `rust/host/tests/held_settings.rs`: `a_damaged_file_is_set_aside_at_once_and_one_that_is_not_held_is_never_waited_for` |
| `test_a_file_held_for_a_moment_at_the_start_is_read` | `rust/host/tests/held_settings.rs`: `a_file_held_for_a_moment_at_the_start_is_read` |
| `test_a_start_without_a_held_file_never_waits` | `rust/host/tests/held_settings.rs`: `a_damaged_file_is_set_aside_at_once_and_one_that_is_not_held_is_never_waited_for` |
| `test_a_plugin_stays_off_until_its_held_file_can_be_read` | `settings.jsonl.gz`: "others: held at the start" |
| `test_a_file_that_is_missing_or_damaged_after_it_was_held_at_the_start_counts_as_at_a_start` | `rust/host/tests/held_settings.rs`: `a_file_that_is_missing_or_damaged_after_it_was_held_at_the_start_counts_as_at_a_start` |
| `test_a_change_made_while_the_file_was_held_since_the_start_is_put_on_top` | `settings.jsonl.gz`: "others: held at the start, set meanwhile" |
| `test_an_old_file_that_was_held_at_the_start_is_turned_off_once` | `rust/host/tests/held_settings.rs`: `an_old_file_that_was_held_at_the_start_is_turned_off_once` |
| `test_the_data_folder_is_found_in_a_file_held_for_a_moment` | `rust/host/tests/held_settings.rs`: `the_data_folder_is_found_in_a_file_held_for_a_moment_and_never_taken_for_the_usual_one` |
| `test_the_usual_data_folder_is_never_taken_since_the_file_is_held` | `rust/host/tests/held_settings.rs`: `the_data_folder_is_found_in_a_file_held_for_a_moment_and_never_taken_for_the_usual_one` |
| `test_a_command_ends_with_one_line_when_the_settings_stay_held` | `rust/leafpeek/tests/run.rs`: `neither_a_command_nor_leafpeek_starts_while_the_settings_stay_held` |
| `test_run_does_not_start_when_the_settings_stay_held` | `rust/leafpeek/tests/run.rs`: `neither_a_command_nor_leafpeek_starts_while_the_settings_stay_held` |
| `test_a_list_of_learned_items_held_for_a_moment_is_read` | `rust/leafpeek/tests/run.rs`: `a_list_of_learned_items_held_for_a_moment_is_read` |
| `test_the_engine_starts_and_leaves_a_held_list_alone` | `rust/leafpeek/tests/run.rs`: `a_held_list_of_learned_items_is_told_and_left_alone` |
| `test_items_says_in_one_line_that_the_list_is_held` | `rust/leafpeek/tests/run.rs`: `a_held_list_of_learned_items_is_told_and_left_alone` |
| `test_a_plugin_that_the_player_turned_off_does_not_start_while_its_file_is_held` | `rust/host/tests/threads.rs`: `a_plugin_that_the_player_turned_off_does_not_start_while_its_file_is_held` |
| `test_a_change_that_waits_for_a_held_file_is_saved_when_leafpeek_stops` | `rust/leafpeek/tests/run.rs`: `a_setting_is_saved_though_its_file_is_held_while_leafpeek_stops_and_the_page_is_told_before` |
| `test_no_host_is_made_while_the_core_s_file_is_held` | `rust/host/tests/threads.rs`: `no_host_is_made_while_the_core_s_file_is_held_and_one_is_after_a_moment` |
| `test_several_held_files_wait_for_one_second_together` | `rust/host/tests/threads.rs`: `at_the_start_several_held_files_wait_for_one_second_together` |
| `test_a_driven_host_is_made_though_the_core_s_file_is_held_for_a_moment` | `rust/host/tests/threads.rs`: `no_host_is_made_while_the_core_s_file_is_held_and_one_is_after_a_moment` |
| `test_at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together` | `rust/host/tests/threads.rs`: `at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together` |
| `test_at_the_stop_writes_that_fail_share_the_same_second` | `rust/host/tests/threads.rs`: `at_the_stop_the_plugins_save_first_and_held_files_wait_for_one_second_together`, with files that are held; the pauses of writes that fail are the same ones, by reading |
| `test_the_files_of_a_host_whose_thread_is_stuck_are_left_to_it` | `rust/host/tests/threads.rs`: `a_change_that_waits_is_not_written_by_the_stop_while_a_step_is_stuck` |
| `test_following_the_game_goes_on_when_only_the_letters_and_the_rate_are_not_known` | book, from the test: parse |
| `test_an_edit_saved_between_two_tries_is_taken_in` | `rust/host/tests/held_settings.rs`: `an_edit_saved_between_two_tries_is_taken_in` |
| `test_what_another_program_has_half_written_between_two_tries_is_left_alone` | `rust/host/tests/held_settings.rs`: `what_another_program_has_half_written_between_two_tries_is_left_alone` |
| `test_a_file_held_at_the_look_before_a_try_is_not_replaced` | `rust/host/tests/held_settings.rs`: `a_file_held_at_the_look_before_a_try_is_not_replaced` |
| `test_a_file_deleted_between_two_tries_is_made_again` | `rust/host/tests/held_settings.rs`: `a_file_deleted_between_two_tries_is_made_again` |
| `test_an_empty_file_is_not_believed_at_one_look` | `settings.jsonl.gz`: "others: emptied, then set" |
| `test_a_file_that_stays_empty_is_filled_again` | `settings.jsonl.gz`: "others: emptied, looked at twice" |
| `test_an_empty_file_at_the_start_is_looked_at_twice` | `rust/host/tests/held_settings.rs`: `an_empty_file_at_the_start_is_looked_at_twice`; `settings.jsonl.gz`: "others: empty at the start" |
| `test_an_empty_core_file_is_looked_at_twice_before_the_data_folder_is_chosen` | book, from the test: parse |
| `test_the_file_is_looked_at_before_the_first_try_too` | `settings.jsonl.gz`: "others: saved by another program just before, another setting", "others: broken by another program just before" |
| `test_what_is_said_of_a_file_held_at_the_look_before_a_try` | `rust/host/tests/held_settings.rs`: `a_file_held_at_the_look_before_a_try_is_not_replaced` |
| `test_what_is_said_of_an_edit_during_a_write_without_a_change_of_the_player_s` | book, from the test: parse |

## tests/test_host_process.py, test_host_process_less.py and test_host_process_server.py

These run against Rust themselves: `tools/answers_host_process.py` hands each message to a Rust process too and compares the answers, and starts the Rust program where a test starts `leafpeek host-process` (`tests/test_answers_host_process.py`).

- `test_a_player_s_times_are_in_the_time_zone_the_process_was_given` and `test_a_time_zone_python_cannot_use_stops_the_start` are about the program `leafpeek`: `rust/leafpeek/tests/zones.rs`.
- **They say nothing of Rust:** tests that ask one of Python's own functions and hand a process no message, such as `test_a_stop_request_takes_no_lock` and the 3 of nesting. The nesting is asked for in `host-process.jsonl.gz`.
- `test_a_player_s_host_never_uses_the_items_learned_on_the_computer_it_runs_on`: `rust/leafpeek/tests/learned_elsewhere.rs`, with the program that players have.
- `test_a_request_to_stop_while_stopping_does_not_cut_it_short`: `rust/leafpeek/tests/closing.rs`, `a_closed_terminal_stops_leafpeek_in_order_whatever_the_system_sends_after_it`, with `leafpeek run`. Every command takes such requests in the one place (`rust/leafpeek/src/around.rs`), so for `host-process` it is by reading.

## tests/test_targets.py

Written again in `rust/host/tests/targets.rs`: the same buttons, places and sentences, and the names that lead out of the logs folder.
