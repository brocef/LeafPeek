# The Python tests of the host, the overlay's screen, the collector and the reader in the browser

Where each test function of this part is covered. "book" is `host-loop.jsonl` (`tools/answers_host_loop.py`), followed by the kind of case and the cases' names; an evening's step gives the whole view, what each plugin heard, the settings files and the logs. `threads.rs` and `breaks.rs` are in `rust/host/tests/`. A test that names another book or package is covered there, by its own list. "Not asked for" means that no case or test in Rust would notice it.

In other files: `tests/test_ui_parts_host.py` is in tests-ground.md; `tests/test_overlay_settings.py` and `tests/test_overlay_layout.py` belong to the overlay.

## tests/test_collecting.py

| Test | Where |
|---|---|
| `test_a_capture_for_a_task_is_saved_in_its_folder_and_answered` | book, collecting: a picture is saved |
| `test_results_are_numbered_after_the_highest_already_there` | book, collecting: numbers |
| `test_a_task_id_that_is_not_a_plain_name_is_refused` | book, collecting: task ids |
| `test_a_refused_request_makes_no_folder` | book, collecting: task ids, amounts, seconds (the files after each step) |
| `test_a_recording_for_a_task_is_started_stopped_and_answered_twice` | book, collecting: a recording |
| `test_seconds_outside_one_to_six_hundred_are_refused` | book, collecting: seconds |
| `test_stop_with_nothing_recording_is_refused` | book, collecting: a recording |
| `test_an_unknown_kind_is_refused` | book, collecting: kinds |
| `test_an_error_in_clips_is_answered_failed_and_not_raised` | book, collecting: clips that break |
| `test_stop_needs_no_task_and_ends_any_task_recording` | book, collecting: a recording |
| `test_a_deleted_result_s_number_is_not_used_again` | book, collecting: the highest number |
| `test_a_discarded_result_s_number_is_not_given_again_without_last` | book, collecting: a discard |
| `test_the_highest_number_is_kept_before_the_recording_starts` | book, collecting: the highest number |
| `test_a_refusal_leaves_the_kept_number_as_it_was` | book, collecting: refused by the clips |
| `test_end_stops_a_task_recording` | book, collecting: a recording |
| `test_an_amount_that_is_not_one_to_fifty_is_refused` | book, collecting: amounts |
| `test_a_saved_capture_writes_one_result_line` | book, collecting: a picture is saved |
| `test_reaching_the_amount_writes_complete_once` | book, collecting: complete only once |
| `test_a_new_collector_writes_complete_only_if_the_count_had_not_reached_the_amount` | book, collecting: complete again, complete only once |
| `test_two_captures_in_flight_together_write_one_complete` | `threads.rs`: `pictures_saved_at_the_same_moment_write_whole_lines_and_complete_once` |
| `test_a_recording_writes_its_result_line_and_none_for_started` | book, collecting: a recording |
| `test_a_stop_with_nothing_recording_writes_no_line` | book, collecting: a recording |
| `test_a_refused_capture_writes_a_refused_line_with_no_name_or_folder` | book, collecting: refused by the clips |
| `test_a_request_refused_for_its_amount_writes_amount_null` | book, collecting: amounts |
| `test_a_request_with_a_bad_task_id_or_kind_writes_no_line` | book, collecting: task ids, kinds |
| `test_a_recording_that_fails_part_way_names_its_kept_folder` | book, collecting: a recording that breaks |
| `test_a_failed_capture_writes_failed_with_no_folder` | book, collecting: a failed one |
| `test_a_capture_is_saved_when_the_events_file_cannot_be_written` | book, collecting: no events file |
| `test_the_events_file_is_only_appended_to` | book, collecting: events that are there |
| `test_lines_written_from_two_threads_are_all_whole` | `threads.rs`: `pictures_saved_at_the_same_moment_write_whole_lines_and_complete_once` |
| `test_a_text_longer_than_three_hundred_letters_is_cut` | book, collecting: a failed one, reports that fail |
| `test_a_report_is_a_recording_of_the_picture_with_its_readings` | book, report: all four |
| `test_a_report_has_what_the_plugins_say_at_that_moment` | book, collecting: what plugins say |
| `test_wrong_report_requests_are_refused_and_make_nothing` | book, collecting: reports refused |
| `test_a_report_without_an_engine_is_refused` | book, collecting: reports refused |
| `test_a_second_report_while_one_is_saved_is_refused` | `threads.rs`: `a_slow_report_holds_nobody_up_and_the_stop_waits_for_it` |
| `test_a_hundred_waiting_reports_refuse_another` | book, collecting: a hundred reports |
| `test_no_kept_picture_is_refused` | book, collecting: reports refused |
| `test_an_old_picture_is_refused_with_its_age` | book, collecting: reports refused |
| `test_a_report_that_cannot_be_written_fails_and_leaves_nothing` | book, collecting: reports that fail |
| `test_a_folder_that_resists_removal_is_retried` | book, collecting: reports that fail |
| `test_a_folder_never_removed_is_named_in_the_log_and_the_line` | book, collecting: reports that fail |
| `test_a_folder_that_already_exists_is_refused_and_left_alone` | book, collecting: reports |
| `test_a_header_that_cannot_be_written_fails_and_leaves_nothing` | book, collecting: reports that fail |
| `test_a_rename_that_fails_once_is_retried` | book, collecting: reports that fail |
| `test_a_slow_report_does_not_hold_the_lock` | `threads.rs`: `a_slow_report_holds_nobody_up_and_the_stop_waits_for_it` |
| `test_each_report_adds_one_line_to_the_events_file` | book, collecting: reports |
| `test_a_report_s_long_text_is_cut` | book, collecting: reports that fail |
| `test_a_report_is_saved_when_the_events_file_cannot_be_written` | book, collecting: no events file |
| `test_a_bad_about_writes_no_line` | book, collecting: reports refused |
| `test_a_report_never_lands_between_a_result_and_its_complete_line` | The two lines are written under one lock (`collecting/results.rs`); only asked for by `threads.rs`: `pictures_saved_at_the_same_moment_write_whole_lines_and_complete_once` |
| `test_a_report_s_name_is_numbered_within_one_second` | book, collecting: reports |
| `test_an_age_within_the_limit_says_there_is_no_picture` | book, collecting: reports refused |
| `test_a_thread_that_cannot_start_fails_the_report_and_removes_its_folder` | `collecting/mod.rs`: the test of the same name; and one for a discard, `a_thread_that_cannot_start_fails_the_discard_and_the_next_one_is_done` |
| `test_a_thread_that_cannot_start_names_a_folder_it_could_not_remove` | `collecting/mod.rs`: the test of the same name |
| `test_removal_and_renaming_wait_longer_each_time` | book, collecting: reports that fail (the waits) |
| `test_an_answer_that_fails_is_logged_and_the_report_is_kept` | Not needed: in Rust the answer is a function that cannot fail |
| `test_the_plugin_s_end_does_not_wait_for_a_report` | `threads.rs`: `a_slow_report_holds_nobody_up_and_the_stop_waits_for_it` |
| `test_a_report_asked_for_while_leafpeek_stops_is_refused` | book, collecting: reports refused |
| `test_discarding_the_newest_result_moves_it_and_writes_one_line` | book, collecting: a discard |
| `test_a_discard_is_answered_from_its_own_thread` | book, collecting: a discard (answered after the wait for its thread) |
| `test_a_discard_is_refused_and_moves_nothing` | book, collecting: discards refused |
| `test_a_discard_with_a_bad_task_id_or_kind_writes_no_line` | book, collecting: discards refused |
| `test_a_discard_asked_for_while_leafpeek_stops_is_refused` | book, collecting: discards refused |
| `test_a_second_discard_while_one_runs_is_refused` | `threads.rs`: `while_a_discard_moves_its_result_only_other_tasks_go_on` |
| `test_a_result_still_being_written_cannot_be_discarded` | book, collecting: a discard while one is written |
| `test_a_move_refused_for_a_moment_is_tried_again` | book, collecting: discards that fail |
| `test_a_move_that_keeps_failing_leaves_the_result_counted` | book, collecting: discards that fail |
| `test_each_failure_is_worded_for_its_case` | book, collecting: discards that fail |
| `test_reaching_the_amount_again_after_a_discard_writes_complete_again` | book, collecting: complete again |
| `test_a_capture_of_a_task_being_discarded_is_refused` | `threads.rs`: `while_a_discard_moves_its_result_only_other_tasks_go_on` |
| `test_a_capture_asked_for_as_soon_as_the_discard_answers_is_saved` | book, collecting: complete again |
| `test_a_discard_is_refused_while_any_result_of_its_task_is_written` | book, collecting: a discard while one is written |
| `test_a_result_leaves_writing_in_the_block_that_writes_its_line` | One lock around both, as in Python; book, collecting: a discard while one is written |
| `test_a_failed_move_leaves_the_count_and_writes_no_complete` | book, collecting: discards that fail |
| `test_a_slow_move_does_not_hold_the_lock` | `threads.rs`: `while_a_discard_moves_its_result_only_other_tasks_go_on` |
| `test_join_waits_for_a_discard` | book, collecting: every case with a discard: the step ends with `join`, and then the answer is there |
| `test_join_waits_for_a_report_being_saved` | `threads.rs`: `a_slow_report_holds_nobody_up_and_the_stop_waits_for_it` |
| `test_a_held_file_stops_the_move_on_windows` | On Windows: `rust/files/tests/both.rs`; book, collecting: discards that fail (denied) |

No test in Python: something breaks down in the middle of a discard or of a report, where Python catches every error. `threads.rs`: `a_discard_that_breaks_down_is_answered_and_its_task_goes_on`, `a_report_that_breaks_down_is_answered_and_leaves_no_folder`.

## tests/test_task_folders.py

| Test | Where |
|---|---|
| `test_newest_is_the_highest_numbered_result_folder` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_task_folders_matches_task_files_without_regard_to_case` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_task_folders_counts_the_space_deleting_would_free` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_task_folders_with_no_results_folder_is_empty` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_a_folder_spelled_differently_is_counted_under_its_task` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_without_task_file_names_the_folders_task_folders_marks` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_lists_each_folder_with_its_size_and_marks` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_without_git_says_not_a_checkout` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_header_on_a_detached_head_names_the_commit` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_header_in_a_checkout_with_no_commits_names_its_branch` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_a_folder_that_cannot_be_read_gives_one_line` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_counts_a_folder_spelled_differently` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_changes_nothing` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_without_task_files_exits_two` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_command_with_no_results_says_so` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_every_folder_with_a_task_file_says_so` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_sizes_are_in_megabytes_below_a_gigabyte` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |
| `test_the_recording_command_names_task_folders_in_its_help` | The command `leafpeek recording task-folders` is `commands`'; how the newest result is found: book, collecting: numbers, damaged results |

## tests/test_host.py

| Test | Where |
|---|---|
| `test_the_overlay_reads_a_view_it_does_not_fully_know` | book, screen: an odd view |
| `test_shutting_down_takes_two_clicks` | book, screen: shut down here |
| `test_the_text_size_is_changed_in_the_window_whose_buttons_stay_under_the_mouse` | book, screen: text sizes |
| `test_cards_do_not_cover_one_another_or_the_status_bar_at_any_text_size` | `overlay` (the shapes): `overlay.jsonl`; book, screen: text sizes |
| `test_a_host_without_an_overlay_or_a_game` | book, evening: nothing at all; `threads.rs`: `a_started_host_steps_by_itself_until_it_is_stopped` |
| `test_what_a_display_cannot_send_is_refused` | book, evening: clicks, settings |
| `test_an_overlay_that_is_connected_only_by_lines` | The command `overlay --connect` is `commands`'; the lines are those of the server |
| `test_pictures_that_are_handed_over` | `engine.jsonl` (what waits and what is dropped); book, page: refused |
| `test_buttons_do_not_move_when_a_panel_beside_them_or_a_notice_changes` | `overlay` (the shapes): `overlay.jsonl`; book, screen: notices |
| `test_the_dock_and_each_card_are_dragged_and_stay_there` | book, screen: dragged |
| `test_nothing_can_be_dragged_out_of_reach` | book, screen: dragged |
| `test_the_places_are_remembered_for_each_size_of_the_picture_with_the_text_size_and_delay_beside_them` | book, screen: dragged, text sizes, the delay (the file after each step) |
| `test_a_size_of_the_picture_is_kept_only_once_something_was_dragged_at_it` | book, screen: dragged |
| `test_a_card_that_grows_past_its_cap_does_not_move_the_next_one_s_buttons` | book, screen: a card that scrolls, too many cards |
| `test_nothing_is_moved_before_the_first_picture` | book, screen: what is missing |
| `test_a_damaged_file_of_places_is_set_aside_and_a_new_one_begun` | book, screen: a damaged file |
| `test_a_second_damaged_file_of_places_does_not_replace_the_first` | book, screen: a damaged file |
| `test_a_file_of_places_that_cannot_be_opened_is_not_written_over` | `overlay` (the shapes): `overlay.jsonl` (the file of places is that package's) |
| `test_a_damaged_file_of_places_that_cannot_be_moved_aside_is_not_written_over` | `overlay` (the shapes): `overlay.jsonl` (the file of places is that package's) |
| `test_a_plugin_can_bring_its_own_page` | book, evening: own pages |
| `test_a_picture_that_was_unpacked_too_late_is_dropped` | `engine.jsonl`: the input |
| `test_a_flood_of_clicks_does_not_keep_a_plugin_from_saving` | `threads.rs`: `a_flood_of_clicks_does_not_keep_a_plugin_from_its_goodbye` |
| `test_the_example_web_page` | Not needed: it tests a Python example of `examples/` |
| `test_capture_and_its_delay_are_in_the_window_only_where_pictures_are_at_hand` | book, screen: a capture, a capture at once |
| `test_a_delayed_capture_closes_the_window_counts_down_in_the_toolbar_and_can_be_cancelled` | book, screen: a capture |
| `test_a_plugin_that_is_not_shown_draws_nothing_but_keeps_its_row_in_the_window` | book, screen: plugins that are off, broken or hidden |
| `test_a_setting_sent_just_before_stopping_is_written` | `threads.rs`: `what_was_sent_just_before_the_stop_is_kept` |
| `test_one_queued_message_that_fails_does_not_keep_the_rest_from_being_handled` | Not needed: handling a message gives nothing that can fail |
| `test_only_plugins_in_the_development_folder_may_collect` | book, evening: development |
| `test_without_a_collector_no_plugin_may_collect` | book, evening: development without a collector |
| `test_a_development_folder_without_a_plugin_says_so_in_the_log` | book, evening: development without a plugin, development without a folder |
| `test_a_development_plugin_that_cannot_be_opened_does_not_stop_the_start` | `host-plugins.jsonl`: finding plugins |
| `test_a_plugin_of_the_same_name_found_first_is_named_in_the_log` | book, evening: development with a plugin found first |
| `test_stop_waits_for_a_stuck_step_only_so_long` | `threads.rs`: `the_view_can_be_asked_for_and_the_stop_waits_only_so_long_while_a_step_is_stuck` |
| `test_a_step_released_after_the_plugins_were_closed_starts_and_ends_nothing` | `threads.rs`: the same, for the end; that nothing starts after it is not asked for |
| `test_a_development_host_keeps_the_last_picture_and_gives_the_collector_its_engine` | book, report (an engine that keeps); that the host asks for it only with a collector: `core/mod.rs`, not asked for |
| `test_a_renamed_copy_of_the_development_plugin_among_the_player_s_plugins_gets_no_leave` | book, evening: development (the plugin `echo` is refused) |
| `test_stopping_leafpeek_waits_for_a_report_being_saved_before_closing_the_plugins` | book, evening: development (the order of `closing`, `join` and `end`) |
| `test_the_dock_stands_beside_the_minimap_during_an_announcement_too` | `overlay` (the shapes): `overlay.jsonl`; book, evening: a minimap without edges |
| `test_the_view_holds_areas_the_minimap_s_right_edge_and_notices_with_tones` | book, evening: a plugin plays, notices |
| `test_the_view_says_where_the_minimap_ends_below` | book, evening: a minimap without edges |
| `test_the_view_says_how_reading_goes` | book, evening: a plugin plays, what does not read now |
| `test_the_view_says_what_kind_of_share_its_pictures_come_from` | book, evening: in a browser |
| `test_the_view_says_whether_the_game_is_before_play` | book, evening: before play |
| `test_the_view_has_the_world_and_the_channel_that_were_chosen` | book, evening: before play |
| `test_pictures_that_come_from_no_browser_are_no_share` | book, evening: a plugin plays |
| `test_the_kind_of_share_is_that_of_the_picture_that_was_read` | Holds by its form: everything shown of one picture is one value (`engine::view::Looked`) |
| `test_a_picture_read_while_a_view_is_made_is_not_half_in_it` | Holds by its form: a view takes one `Shown`, made under one lock |
| `test_only_a_few_unknown_kinds_of_share_are_logged_and_kept` | book, evening: in a browser |
| `test_the_view_says_which_plugins_have_a_page_of_their_own` | book, evening: own pages |
| `test_a_web_folder_that_cannot_be_opened_does_not_stop_the_views` | `threads.rs`: `a_web_folder_that_cannot_be_opened_does_not_stop_the_views_and_is_told_once` |
| `test_a_web_folder_without_permissions_is_told_by_every_python` | Not needed: it is about versions of Python |
| `test_the_view_holds_the_status_bar_s_values` | book, evening: a plugin plays |
| `test_a_value_s_age_goes_by_when_it_was_accepted_not_by_whether_it_was_visible` | book, evening: ages |
| `test_a_picture_handled_while_the_view_is_made_makes_no_new_value_old` | Holds by its form: a view takes one `Shown` |
| `test_plugins_are_told_when_the_newest_new_picture_was_taken` | book, evening: a plugin plays (what the plugin heard) |
| `test_the_engine_sets_the_values_before_the_picture_s_time` | Holds by its form: a view takes one `Shown` |
| `test_an_exp_that_is_read_but_not_accepted_gets_an_age` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_a_level_worked_out_from_the_exp_does_not_turn_old_between_pictures` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_the_exp_is_shown_without_a_level_until_the_level_is_read_twice` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_an_exp_that_does_not_go_with_the_known_level_is_not_shown` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_a_level_held_until_the_next_picture_shows_the_old_one_with_an_age` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_a_character_with_a_lower_level_leaves_no_old_value_looking_current` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_a_character_with_a_higher_level_replaces_the_old_values_without_an_old_one_looking_current` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_a_short_failure_makes_no_value_old_but_a_longer_one_does` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_every_value_has_an_age_at_once_when_no_picture_can_arrive` | `engine.jsonl` (which values are accepted); book, evening: ages |
| `test_while_checking_no_plugin_runs_whatever_is_sent_or_changed_in_its_file` | book, evening: checking |
| `test_begin_starts_those_saved_as_started_after_what_was_sent_before_it` | book, evening: checking |
| `test_all_plugins_are_subscribed_before_the_first_program_starts` | `host-plugins` |
| `test_a_plugin_that_cannot_be_let_go_does_not_hold_the_others` | Not needed: letting go cannot fail |
| `test_only_a_checking_host_can_begin_and_no_display_can_ask_for_it` | book, evening: checking, not checking |
| `test_begin_and_stop_at_once_leave_no_program_running` | `program.rs` of `host-plugins`, for the end of a program; the two calls at once are not asked for |

## tests/test_host_settings.py

| Test | Where |
|---|---|
| `test_files_are_made_with_the_defaults` | book, evening: nothing at all, a plugin plays |
| `test_the_screenshot_limit_s_two_settings` | book, evening: local |
| `test_a_host_that_is_not_local_has_no_local_settings` | book, evening: nothing at all, local |
| `test_declared_settings_reach_the_plugin_in_order_and_wrong_ones_are_left_out` | book, evening: a plugin plays |
| `test_a_missing_setting_is_added_and_started_false_is_kept` | book, evening: settings by hand |
| `test_the_debugger_is_off_until_the_player_turns_it_on` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_the_debugger_stays_on_once_it_was_turned_on` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_file_from_before_the_debugger_was_off_at_first_turns_it_off_once` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_whoever_turns_the_debugger_on_again_keeps_it_on` | book, evening: settings of before |
| `test_a_file_edited_by_hand_keeps_its_other_lines_and_comments` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_file_of_the_player_s_own_that_never_had_leafpeek_s_comment_is_left_as_it_is` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_no_other_plugin_is_turned_off_by_an_old_comment` | book, evening: settings of before |
| `test_one_that_its_manifest_has_on_at_first_is_not_turned_off` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_the_debugger_turned_on_out_of_an_editor_with_the_old_file_stays_on` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_the_debugger_is_off_also_where_the_old_file_cannot_be_written` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_on_false_in_the_manifest_gives_started_false` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_bad_values_give_their_defaults_and_are_reported` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_number_too_large_for_a_float_in_a_settings_file_does_not_stop_the_host` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_core_file_nested_too_deep_or_holding_itself_does_not_stop_the_host` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_font_set_the_engine_does_not_take_is_refused_naming_the_choices` | book, evening: settings, sizes and letters given |
| `test_a_number_too_large_for_a_float_from_a_display_is_refused` | book, evening: settings |
| `test_a_whole_number_too_long_to_write_in_the_core_s_file_does_not_stop_the_host` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_whole_number_too_long_to_write_in_the_core_s_file_while_running_keeps_the_values` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_plugin_s_setting_holding_a_whole_number_too_long_to_write_is_left_out` | `settings.jsonl.gz` of `host-plugins` (the rules of a settings file; tests-host-plugins.md) |
| `test_a_change_in_the_file_reaches_the_plugin_once` | book, evening: settings by hand |
| `test_a_change_to_the_core_s_file_reaches_the_view_and_the_overlay_s_text_size_the_plugins` | book, evening: settings by hand, text sizes |
| `test_messages_from_a_display` | book, evening: settings, turned off and on |
| `test_an_edit_and_a_message_together_are_both_kept` | book, evening: settings by hand |
| `test_crashes_write_nothing_and_turning_on_is_always_acted_on` | book, evening: it crashes, turned off and on |
| `test_a_message_for_a_damaged_file_keeps_it_as_a_copy` | book, evening: settings by hand |
| `test_a_settings_folder_that_cannot_be_written_never_stops_the_host` | book, evening: settings that cannot be written |
| `test_a_settings_block_that_is_not_a_list_of_names_leaves_out_only_the_settings` | book, evening: wrong plugins |
| `test_a_hidden_plugin_still_gets_states_and_clicks` | book, evening: settings |
| `test_the_view_declares_the_core_s_settings_and_each_plugin_s` | book, evening: a plugin plays, local |
| `test_a_plugin_s_declarations_begin_with_started_and_follow_the_host` | book, evening: a plugin plays |
| `test_each_plugin_s_values_are_in_the_view` | book, evening: a plugin plays, settings |
| `test_the_view_names_the_values_the_host_holds_but_could_not_write` | book, evening: settings that cannot be written |

## tests/test_driven_host.py

| Test | Where |
|---|---|
| `test_a_whole_visit_without_threads_programs_or_waits` | book, page: all; the package builds for wasm32, where a thread cannot start |
| `test_four_damaged_files_are_kept_without_threads_or_os_link` | book, evening: settings by hand; the others belong to their packages |
| `test_the_means_of_these_tests_catch_a_host_with_a_thread` | Not needed: it tests the test's own means |
| `test_the_means_of_these_tests_catch_what_happens_inside_a_step` | Not needed: it tests the test's own means |
| `test_the_calls_at_the_wrong_time` | book, evening: after the stop |
| `test_what_needs_threads_or_waits_is_refused` | `threads.rs`: `a_host_without_threads_refuses_what_would_start_one` |
| `test_it_is_not_one_of_the_package_s_names_yet` | Not needed: it is about Python's package |
| `test_a_step_goes_in_the_order_that_is_told` | book, evening: clicks, settings (what is heard and written in one step) |
| `test_a_step_reads_one_picture_at_most_and_starts_reading_none` | book, page: a share |
| `test_pictures_that_stop_are_noticed_by_steps_without_one` | `engine.jsonl`: the input; book, page: a share |
| `test_a_click_for_a_plugin_that_has_not_started_is_lost_and_one_a_step_later_is_not` | book, evening: clicks |
| `test_after_begin_a_plugin_s_first_events_are_those_of_a_later_step` | book, evening: checking |
| `test_after_the_stop_messages_and_pictures_are_checked_and_not_handled` | book, evening: after the stop, where Rust refuses the messages on purpose (`WANTED` in `rust/dev/src/host/mod.rs`) |
| `test_a_message_just_before_the_stop_is_kept` | book, evening: after the stop; `threads.rs`: `what_was_sent_just_before_the_stop_is_kept` |
| `test_a_picture_that_cannot_be_read_does_not_stop_the_step` | Not needed: a reader's fault becomes the reason `failed`; `engine.jsonl` |
| `test_a_message_that_fails_is_logged_and_the_others_are_handled` | Not needed: handling a message gives nothing that can fail |
| `test_a_plugin_that_would_end_is_told_at_the_next_step` | book, evening: it crashes |
| `test_the_log_names_the_places_in_leafpeek_where_a_plugin_broke_and_nothing_that_it_read` | `breaks.rs`: `the_core_s_log_names_the_place_where_a_plugin_broke_and_nothing_that_it_read`; `runner.rs` of the package `plugin`: which errors have a place. The files named are Rust's (a wanted difference), so the book leaves the line out |
| `test_after_any_other_error_the_next_step_does_what_was_left` | Not needed: no part of a step gives an error to the others |
| `test_what_is_no_exception_leaves_the_step_and_the_next_one_is_tried` | Not needed: Rust has nothing like it |
| `test_ctrl_c_during_the_stop_is_raised_once_every_plugin_has_saved` | Not needed: Rust has nothing like it; Ctrl+C is `commands`' |

## tests/test_in_browser.py

| Test | Where |
|---|---|
| `test_a_picture_gives_a_view_with_what_was_read` | book, page: a share |
| `test_only_what_a_plugin_that_is_on_needs_is_read` | book, evening: what is read |
| `test_a_title_bar_moves_the_places_and_changes_no_value` | The books of the readers: a place is found in the picture |
| `test_the_same_view_is_given_once` | book, page: a share |
| `test_a_picture_sent_again_is_no_new_look_and_none_is_left_after_the_share` | book, page: a share |
| `test_each_share_says_its_kind` | book, page: a share |
| `test_a_new_share_has_its_kind_in_the_view_once_a_picture_of_it_is_read` | book, page: a share |
| `test_a_picture_that_is_too_large_is_refused_with_its_size_and_the_next_one_is_read` | book, page: refused |
| `test_a_message_is_taken_or_refused_with_the_host_s_reason_and_a_setting_holds_after_the_next_step` | book, page: a message |
| `test_each_line_of_the_core_reaches_the_right_function_of_the_console_once` | book, page: all (the console) |
| `test_what_is_logged_while_the_host_is_made_reaches_the_console_and_nothing_does_after_the_end` | book, page: all (the console); after the end it is not asked for |
| `test_an_error_while_a_picture_is_read_is_told_and_the_next_picture_takes_it_away` | book, page: it breaks |
| `test_a_reader_that_checks_reads_and_starts_no_plugin_until_begin` | book, page: checking |
| `test_a_page_s_files_from_before_turn_the_debugger_off_once_and_it_stays_on_when_turned_on_again` | book, evening: settings of before |
| `test_a_reader_that_does_not_check_cannot_begin` | book, page: a message |
| `test_the_map_is_in_the_values_as_text` | book, evening: a plugin plays |
| `test_a_click_after_a_long_reading_does_not_say_that_the_pictures_stopped` | book, page: a share |
| `test_a_refused_picture_is_not_followed_by_the_one_before_it` | book, page: refused |
| `test_the_parts_that_may_be_shown_are_those_of_the_last_picture` | book, page: what may be shown; `ground` for the rules |
| `test_what_may_be_shown_is_the_same_whether_a_plugin_needs_the_shop_or_not` | `ground`: tests-ground.md, test_showable |
| `test_after_an_error_nothing_may_be_shown_until_a_picture_is_read_well` | book, page: it breaks |
| `test_after_a_refused_picture_nothing_may_be_shown` | book, page: refused |
| `test_when_a_search_fails_nothing_may_be_shown` | `breaks.rs`: `when_nobody_can_tell_what_may_be_shown_the_log_says_so` |
| `test_no_plugin_leaves_a_transaction_open_between_two_steps` | The plugins' own packages (`market-store`) |

## tests/test_kept_in_browser.py

| Test | Where |
|---|---|
| `test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version` | In a real browser: `tests/browser/reader.test.mjs`, and `tests/browser/store.test.mjs` for a browser that is killed while it saves |
| `test_one_reader_takes_the_data_over_from_another_and_no_two_have_them_at_once` | In a real browser: `tests/browser/reader.test.mjs`, and `tests/browser/store.test.mjs` for a browser that is killed while it saves |

## tests/test_overlay_before_play.py

| Test | Where |
|---|---|
| `test_before_play_it_looks_as_after_hide` | book, screen: before play |
| `test_only_true_means_before_play` | book, screen: before play, an odd view |
| `test_show_opens_it_for_this_time_only` | book, screen: before play |
| `test_hide_makes_it_small_again_and_leaves_play_as_it_is` | book, screen: before play |
| `test_what_the_player_hid_in_play_can_be_opened_before_play_and_is_hidden_again_after_it` | book, screen: before play, minimized |
| `test_hide_all_drawings_before_play_hides_nothing_in_play` | book, screen: before play |
| `test_the_settings_window_is_closed_when_it_is_minimized_by_itself` | book, screen: before play |
| `test_a_settings_window_opened_before_play_goes_with_what_the_player_hid` | book, screen: before play |
| `test_a_settings_window_opened_before_play_stays_in_play` | book, screen: before play |
| `test_a_countdown_for_a_capture_goes_on` | book, screen: a capture |
| `test_it_stays_small_while_the_game_s_window_is_resized` | book, screen: before play |

## tests/test_item_icons_host.py

| Test | Where |
|---|---|
| `test_the_view_names_the_icons_that_are_ready_and_only_those_shown_are_fetched` | book, evening: icons |
| `test_the_view_names_only_icons_of_items_that_are_drawn` | book, evening: icons |
| `test_a_drawing_gathers_the_items_of_every_table_once` | book, evening: icons; `host-plugins.jsonl` |
| `test_a_wrong_message_is_refused` | book, evening: icons, no icons, clicks |
| `test_the_longest_message_fits_what_the_page_may_send` | `server.jsonl`: messages |
| `test_nothing_waits_while_every_download_is_held_back` | `server`: the fetching has its own thread (tests-server.md, test_item_icons_fetching) |
| `test_the_overlay_draws_the_icons_it_asked_for_and_never_waits_for_them` | book, screen: icons |
| `test_an_icon_is_served_at_the_address_with_its_version` | `server`: `pages.rs` |
| `test_every_other_address_is_not_found_and_none_starts_a_download` | `server`: `pages.rs` |
| `test_off_shows_names_alone_at_once_and_on_again_icons_come` | book, evening: icons |
| `test_a_host_that_starts_with_the_setting_off_fetches_nothing` | book, evening: icons that are off |
| `test_a_host_without_icons_has_no_setting_and_takes_the_message` | book, evening: no icons |
| `test_the_setting_says_what_the_other_site_sees` | `settings.jsonl.gz`: the descriptions |
| `test_both_commands_keep_icons_in_one_folder_of_the_data_folder` | `commands` |

## tests/test_item_icons_overlay.py

| Test | Where |
|---|---|
| `test_a_row_is_20_pixels_high_and_nothing_moves_when_its_icon_arrives` | `overlay` (the shapes): `overlay.jsonl` |
| `test_an_icon_fills_the_middle_of_its_place_before_the_mark_and_the_name` | `overlay` (the shapes): `overlay.jsonl` |
| `test_an_icon_smaller_than_its_place_keeps_its_size_and_stands_in_the_middle` | `overlay` (the shapes): `overlay.jsonl` |
| `test_a_table_without_items_and_every_table_with_icons_off_are_drawn_as_before` | `overlay` (the shapes): `overlay.jsonl` |
| `test_every_table_with_icons_stays_in_its_card` | `overlay` (the shapes): `overlay.jsonl` |
| `test_a_table_with_too_many_columns_for_the_places_is_drawn_without_and_asks_for_nothing` | `overlay` (the shapes): `overlay.jsonl` |
| `test_a_place_is_kept_for_a_row_that_is_not_shown` | `overlay` (the shapes): `overlay.jsonl` |
| `test_a_faint_card_s_icons_are_faint` | `overlay` (the shapes): `overlay.jsonl` |
| `test_the_overlay_asks_once_for_what_it_draws_and_draws_it_when_it_is_ready` | book, screen: icons |
| `test_a_missing_icon_is_asked_for_again_after_a_minute_and_at_once_when_icons_are_turned_on_again` | book, screen: icons |
| `test_what_a_card_does_not_show_is_not_asked_for` | book, screen: icons, many buttons |
| `test_off_an_older_host_and_an_overlay_without_pixels_show_names_alone_and_ask_for_nothing` | book, screen: icons, icons that nobody has |
| `test_an_icon_turned_off_between_the_view_and_the_drawing_leaves_its_place_empty` | `overlay` (the shapes): `overlay.jsonl` |
| `test_more_items_than_one_message_may_hold_go_in_several` | `rust/host/src/screen/icons.rs`: the same name |
| `test_leafpeek_run_gives_the_overlay_its_icons` | `commands` |

## tests/test_settings_window.py

| Test | Where |
|---|---|
| `test_the_window_has_a_fixed_size_whatever_the_plugins_and_their_problems` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_a_long_problem_is_shown_in_three_rows_ending_in_an_ellipsis` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_height_locally_and_remotely` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_each_plugin_row_says_its_title_at_the_left_and_its_state_at_the_right` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_a_plugin_that_leaves_the_view_gives_the_choice_back_to_the_first` | book, screen: what was chosen earlier |
| `test_reopening_chooses_the_first_again` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_list_scrolls_with_its_arrows_and_never_past_either_end` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_with_no_plugins_the_list_says_so_and_has_no_plugin_buttons` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_shape_has_no_wheel_function` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_a_plugin_without_shown_or_started_is_drawn_from_on` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_each_group_has_a_switch_whose_meaning_is_shown_once_it_is_pressed` | book, screen: groups |
| `test_a_plugin_without_groups_has_no_switch_but_show_on_game` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_overlay_s_own_things_stand_together_between_the_plugin_s_and_the_core_s` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_buttons_call_what_they_were_given` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_title_bar_drags_and_the_close_button_closes` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_text_size_is_a_percentage_and_does_not_change_the_window` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_notice_is_wrapped_into_its_rows` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_no_shape_but_the_window_s_own_is_inside` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_problem_rows_lie_one_under_another_above_the_plugin_buttons` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_no_button_moves_when_capture_waits_or_shut_down_asks_again` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_dock_holds_the_mark_a_chip_settings_and_hide_and_the_notice_goes_below_it` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_settings_opens_and_closes_the_one_window` | book, screen: the first views, shut down here |
| `test_the_window_is_drawn_last_and_does_not_change_with_the_text_size` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_the_title_bar_moves_the_window_which_opens_there_again` | book, screen: dragged |
| `test_stop_and_start_are_sent_for_the_chosen_plugin_and_show_on_game_is_kept_here` | book, screen: plugins that are off, broken or hidden |
| `test_the_text_size_percentage_and_its_limits` | book, screen: text sizes |
| `test_a_view_that_leaves_things_out_is_drawn_with_the_defaults` | book, screen: what is missing |
| `test_hiding_everything_closes_the_window_and_show_or_settings_bring_it_all_back` | book, screen: minimized |
| `test_remotely_the_last_button_closes_the_overlay_after_a_second_click_and_sends_nothing` | book, screen: close only the overlay |
| `test_each_button_asks_for_its_own_place_locally` | book, screen: opened |
| `test_remotely_only_the_web_address_is_opened_and_the_rest_say_where_things_are` | book, screen: opened |
| `test_a_report_shows_in_the_window_and_as_a_notice_with_its_seconds_left_for_ten_seconds` | book, screen: opened, notices |
| `test_the_opener_s_report_reaches_the_notice_through_the_queue` | book, screen: opened |
| `test_open_web_ui_stands_on_a_line_that_was_free_and_moves_nothing` | `overlay` (the shapes): `overlay.jsonl` (the window's shapes) |
| `test_open_web_ui_opens_the_page_once_and_is_not_there_without_an_address` | book, screen: opened |

## A notice's 10 seconds

`threads.rs`: `a_notice_ends_after_exactly_ten_seconds` asks a host for its view between two steps. The book's case "notices end" also looks at exactly 10 seconds, but right after a step, which has thrown the old notice out already, so it notices no wrong limit in `core/view.rs`. The limit at which the step throws it out (`report` in `core/mod.rs`) shows nowhere, since the view no longer shows such a notice either way.

## Planted faults that no case notices

`tools/rust_faults.py`, over `core/`, `collecting/`, `driven/`, `in_browser.rs` and `screen/` with this book. What is left is of these kinds:

- **Threads and waiting:** the pause between two steps, how long the stop waits, how long files settle at the end, how often a held file is tried. The book's host has no thread and its files are free. `threads.rs` and `held.rs` ask for these.
- **The same either way:** a second look at what an earlier line already made sure of, a comparison at a number that cannot come, a longer line that the log cuts again.
- **Before the first view:** the scale and the dock's place with which the screen begins, which the first view replaces.
- **Too large for a book:** a drawing of a million letters. More than 500 icons in one message are asked for in `screen/icons.rs`.
- **What the stand-ins draw alike:** an icon in another version has the same pixels here.
