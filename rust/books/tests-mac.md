# The Python tests of the Mac's part, and where Rust has them

"Book" is `rust/books/mac.jsonl`, written by `tools/answers_mac.py` and compared by `leafpeek-dev mac`; the function named is the one in the book. The
other names are files of tests in Rust. "By hand" are tests marked `#[ignore]` (or, in `on_main_thread.rs`, the same by its own runner), which only a person starts.

## tests/test_mac_windows.py

| Python | Rust |
|---|---|
| `test_the_largest_matching_window_wins_and_strips_are_ignored` | book, `choose` |
| `test_while_the_game_starts_its_helper_window_is_not_taken_for_it` | book, `choose` |
| `test_the_launcher_is_not_the_game` | book, `choose` |
| `test_the_launcher_s_size_is_rounded` | book, `choose` |
| `test_a_title_alone_never_identifies_the_game` | book, `choose` |
| `test_nothing_matches_without_the_name` | book, `choose` |
| `test_the_title_bar_is_left_out_of_the_drawing_area` | book, `choose` |
| `test_the_frame_is_the_whole_window_with_its_title_bar` | book, `choose` |
| `test_a_full_screen_window_has_no_title_bar` | book, `choose` |
| `test_the_window_layer_does_not_matter` | book, `choose` |
| `test_a_visible_window_has_no_reason` | book, `reason_without_capture` |
| `test_a_window_not_on_screen_is_minimized` | book, `reason_without_capture` |
| `test_a_window_outside_every_screen_is_off_screen` | book, `reason_without_capture` |
| `test_a_missing_window_is_gone` | book, `reason_without_capture` |
| `test_a_minimised_window_is_still_followed_and_reported_minimized` | book, `reason_without_capture`, and `mac/src/list.rs`: windows of the real list are described by their number. That a minimised game is still described is in the by-hand list |
| `test_what_the_system_hands_out_for_the_window_list_is_freed_at_once` | not needed as a test: each call stands inside `autoreleasepool`, and what leaves it is plain Rust data by its type |
| `test_what_the_system_hands_out_for_the_screen_s_scale_is_freed_at_once` | not needed, for the same reason; the scale itself: book, `backing_scale` |
| `test_the_window_list_gives_python_s_own_values` | the type `WindowInfo` says so; `mac/src/list.rs` reads the real list |
| `test_whether_another_window_covers_the_game` | book, `is_covered` |

## tests/test_mac_capture_pixels.py

| Python | Rust |
|---|---|
| `test_every_game_pixel_comes_back_exactly_however_the_drawing_is_aligned` | book, `game_pixels` |
| `test_a_capture_at_one_pixel_per_point_is_kept_as_it_is` | book, `game_pixels` |
| `test_a_picture_of_one_colour_has_the_right_size` | book, `game_pixels` |
| `test_the_scale_follows_the_screen_the_window_is_on` | book, `scale_at` |

## tests/test_mac_overlay.py

| Python | Rust |
|---|---|
| `test_a_text_with_a_background_is_drawn_on_that_colour_solid` | book, `drawn` |
| `test_a_text_without_one_is_on_the_usual_dark_see_through_backing` | book, `drawn` |
| `test_a_button_with_a_detail_has_its_text_at_the_left_and_the_detail_at_the_right` | book, `drawn` |
| `test_a_dialog_is_drawn_on_glass_with_a_bark_border_and_its_texts_moved_to_its_own_corner` | book, `drawn` |
| `test_the_dialog_s_view_takes_every_click_and_wheel_turn_and_does_nothing_with_them` | `mac/tests/on_main_thread.rs`, `a_dialog_and_the_drawing_do_nothing_with_the_mouse` |
| `test_the_dialog_s_window_takes_the_mouse_and_lies_above_every_other_button` | by hand, `the_overlay_s_windows_lie_in_their_order` |
| `test_what_the_system_hands_out_for_a_drawing_is_freed_at_once` | not needed as a test: `show` stands inside `autoreleasepool` |
| `test_what_macos_hands_out_for_a_text_s_width_is_freed_at_once` | not needed as a test: `draw::width` stands inside `autoreleasepool` and gives a number |
| `test_a_font_is_held_so_that_it_is_there_when_it_is_asked_for_again` | `on_main_thread.rs`, `widths_do_not_change_when_asked_again` |
| `test_of_overlapping_buttons_the_first_lies_on_top` | by hand, `the_overlay_s_windows_lie_in_their_order` |
| `test_without_a_dialog_its_windows_are_put_away_and_hide_and_close_leave_none` | by hand, `what_is_not_shown_is_put_away` |
| `test_the_scroll_view_takes_clicks_and_drags_and_hands_the_wheel_to_its_area` | `on_main_thread.rs`, `a_scroll_area_hands_on_the_wheel` |
| `test_a_scroll_area_s_window_takes_the_mouse_above_the_drawing_and_below_every_button` | by hand, `the_overlay_s_windows_lie_in_their_order` |
| `test_without_a_scroll_area_its_window_is_put_away_and_hide_and_close_leave_none` | by hand, `what_is_not_shown_is_put_away` |
| `test_a_rounded_surface_is_drawn_as_windows_draws_it` | book, `drawn`: equal to Python's to the last bit, and Python's is compared with Windows' |
| `test_dots_and_rings_are_drawn_as_windows_draws_them` | the same |
| `test_a_dashed_box_has_its_dashes_where_windows_has_them_and_lines_are_as_thick_as_asked` | the same |
| `test_measures_differ_by_face_and_weight_and_are_what_is_drawn` | book, `text_widths` and `drawn` |
| `test_the_canvas_measure_is_kept_in_points_and_divided_by_the_scale_after` | by hand, `measures_are_kept_in_points`; the widths: book, `text_widths` |
| `test_text_without_a_backing_in_a_line_and_see_through` | book, `drawn` |
| `test_a_button_drawn_from_shapes_and_a_dialog_without_a_frame_paint_only_their_shapes` | book, `drawn` |
| `test_a_button_whose_drawing_is_all_clear_still_takes_the_mouse` | book, `drawn`, for what it draws; by hand, `the_overlay_s_windows_lie_in_their_order`, for the mouse, which does not depend on the drawing |
| `test_the_pointer_is_read_on_the_screen_from_its_top_left` | by hand, `measures_are_kept_in_points` asks for it |
| `test_a_picture_fills_its_rectangle_the_right_way_up_and_nothing_else` | book, `drawn` and `picture_at` |
| `test_a_picture_is_laid_over_what_is_beneath_as_windows_lays_it` | book, `drawn` |
| `test_a_picture_is_drawn_in_a_button_and_on_a_screen_with_two_pixels_a_point` | book, `drawn` with `per_point` 2 |
| `test_a_picture_too_small_to_see_draws_nothing` | book, `drawn` |

## tests/test_processes.py

| Python | Rust, in `mac-dev/tests/processes.rs`; on being asked to stop, on files and on the system's name in `mac/tests/posix.rs` |
|---|---|
| `test_end_all_then_wait_ends_and_reaps_the_program_and_what_it_started` | `ending_a_program_ends_what_it_started_and_may_be_repeated` |
| `test_a_program_that_ended_by_itself_is_not_running_before_it_is_reaped_and_end_all_still_ends_what_it_started` | `a_program_that_ended_by_itself_keeps_its_exit_code_and_its_group_can_still_be_ended` |
| `test_wait_gives_none_while_it_runs_and_the_exit_code_after` | `waiting_gives_nothing_while_it_runs_and_the_exit_code_after` |
| `test_end_all_after_leafpeek_reaped_the_program_is_quiet` | `ending_a_program_ends_what_it_started_and_may_be_repeated` |
| `test_end_all_after_something_else_reaped_the_program_says_so` | `a_program_whose_exit_code_something_else_collected_is_not_signalled` |
| `test_a_stoppable_program_asked_to_stop_runs_its_handler` | `a_request_to_stop_sets_the_flag_and_a_second_one_ends_a_program_that_hangs` |
| `test_only_a_stoppable_program_can_be_asked_to_stop` | the same name |
| `test_a_program_that_leaves_the_group_on_purpose_is_not_ended` | `a_detached_program_outlives_the_group_of_the_program_that_started_it`: it leaves the group in the same way |
| `test_a_program_a_plugin_starts_as_the_guide_says_keeps_off_the_plugin_s_messages` | not here: it tests the guide for plugins in Python |
| `test_a_program_started_as_the_plugins_guide_says_has_a_console_to_share` | Windows only |
| `test_the_test_plugin_that_leaves_its_group_does_it_as_the_plugins_guide_says` | not here: it compares a Python plugin with the guide |
| `test_a_program_started_as_the_plugins_guide_says_outlives_a_group_that_ends_at_once` | Windows only |
| `test_the_programs_of_a_program_ended_by_force_end_with_it` | Windows only |
| `test_the_platform_functions_choose_by_system` | `the_system_is_named_for_a_person`; the names in `system/tests/kinds.rs` |
| `test_a_child_has_the_pipes_it_was_started_with_and_they_are_binary` | `a_program_gets_the_folder_the_environment_and_the_pipes_that_were_asked_for` |
| `test_a_failed_assignment_raises_its_own_error_and_still_closes_the_job` | Windows only |
| `test_a_job_windows_refuses_to_end_is_reported_and_still_closed` | Windows only |
| `test_a_second_stop_request_ends_the_program_at_once` | `a_request_to_stop_sets_the_flag_and_a_second_one_ends_a_program_that_hangs` |
| `test_a_detached_program_outlives_the_group_of_the_program_that_started_it` | the same name |
| `test_leafpeek_never_ends_or_asks_to_stop_a_detached_program` | `leafpeek_never_ends_a_detached_program` |
| `test_a_detached_program_cannot_be_stoppable_on_either_system` | `what_cannot_be_started_is_an_error`; for Windows in its own package |
| `test_a_command_as_one_string_is_refused_on_posix` | `what_cannot_be_started_is_an_error` |
| `test_on_windows_a_command_as_one_string_is_given_to_the_program_as_written` | Windows only |
| `test_on_windows_a_detached_start_refused_by_an_outer_job_is_tried_once_more_inside_it` | Windows only |

## tests/test_desktop.py

| Python | Rust, in `system/tests/desktop.rs` |
|---|---|
| `test_the_four_mac_commands_are_lists_of_arguments` | book, `open_command` |
| `test_a_path_with_a_space_a_quote_and_a_dollar_reaches_open_unchanged` | book, `open_command`; `a_program_is_started_for_the_player_with_its_output_kept_apart` |
| `test_every_program_is_started_detached_without_a_shell_and_away_from_the_overlay_s_own_streams` | `a_program_is_started_for_the_player_with_its_output_kept_apart` |
| `test_windows_shows_a_file_with_one_command_line_written_out` | Windows only |
| `test_windows_opens_folders_files_and_addresses_with_startfile` | Windows only |
| `test_windows_is_only_given_window_programs_to_start` | Windows only |
| `test_windows_edits_with_notepad_when_nothing_is_set_for_the_file` | Windows only |
| `test_explorer_s_exit_code_is_ignored` | `a_program_that_fails_is_told_by_its_first_line_or_its_code` |
| `test_open_failing_reports_its_first_line_from_the_waiting_thread_and_logs_it` | the same, and `what_is_told_is_logged_as_a_warning_too` |
| `test_open_failing_silently_reports_its_code` | `a_program_that_fails_is_told_by_its_first_line_or_its_code` |
| `test_a_missing_file_is_reported_and_nothing_is_started` | `what_does_not_exist_is_told_and_nothing_is_started` |
| `test_a_folder_that_may_be_made_is_made_and_then_opened` | `a_folder_of_leafpeek_s_own_is_made_first` |
| `test_a_folder_that_cannot_be_made_is_reported` | `a_folder_of_leafpeek_s_own_is_made_first` |
| `test_a_program_that_never_ends_does_not_hold_up_the_caller` | `a_program_that_does_not_end_holds_nobody_up_and_nothing_is_said` |
| `test_a_program_still_running_after_the_wait_is_left_and_nothing_is_said` | the same |
| `test_a_program_that_cannot_be_started_is_reported` | `a_program_that_cannot_be_started_is_told_apart_from_a_place_that_cannot_be_opened` |
| `test_other_systems_say_it_is_not_supported` | `nothing_is_waited_for_when_the_system_opened_the_place_and_other_systems_say_so` |
| `test_paths_in_what_is_said_have_the_home_folder_as_a_tilde` | `a_path_in_the_home_folder_is_told_with_a_tilde` |
| `test_a_target_must_be_one_of_the_four_kinds` | the type `Place` says so |
| `test_the_module_does_not_use_webbrowser` | not needed: that is a module of Python |
| `test_a_program_that_cannot_be_started_is_told_apart_from_a_place_that_cannot_be_opened` | the same name |
| `test_a_folder_windows_cannot_open_is_reported_as_not_opened` | the same |
| `test_nothing_is_said_or_waited_for_when_the_system_opened_the_place_itself` | `nothing_is_waited_for_when_the_system_opened_the_place_and_other_systems_say_so` |

## tests/test_platform_base.py and tests/test_platform_here.py

| Python | Rust |
|---|---|
| `test_a_frame_cannot_be_changed_in_place` | the type `Frame` says so: it lends its pixels only for reading |
| `test_a_frame_must_match_its_drawing_size` | `system/tests/kinds.rs`, `a_frame_must_have_the_size_of_the_drawing` |
| `test_a_capture_result_holds_a_frame_or_a_reason_never_both` | the type `Result` says so |
| `test_local_reasons_match_the_design` | `kinds.rs`, `the_reasons_have_the_words_of_the_design` |
| `test_current_refuses_an_unknown_platform` | not needed: which package a system uses is decided when the program is built |
| `test_current_on_windows_without_the_windows_packages_names_the_extra` | not needed: there are no packages to install |
| `test_current_on_windows_does_not_prepare_the_process` | Windows only |
| `test_the_windows_platform_does_not_prepare_the_process_and_makes_its_overlay_only_when_asked` | Windows only |
| `test_each_system_has_its_opener_and_any_other_none` | `leafpeek/src/computer.rs`: `a_place_is_opened_with_the_mac_s_own_program`; another system has none, as above |
| `test_here_names_mac_and_windows_and_nothing_else` | `kinds.rs`, `only_mac_and_windows_have_a_name_in_collection_tasks` |
| `test_here_asks_the_operating_system_when_not_told` | the same: it is known when the program is built |

## tests/platform_contract/test_contract.py

| Python | Rust, in `mac-dev/tests/live.rs`, all by hand with the game open |
|---|---|
| `test_a_frame_has_the_drawing_size_and_three_channels` | `a_picture_has_the_size_and_the_colours_of_the_game` |
| `test_colours_are_blue_green_red` | `a_picture_has_the_size_and_the_colours_of_the_game` |
| `test_close_returns_within_a_second_in_the_middle_of_grabs` | `closing_ends_a_picture_under_way_within_a_second` |
| `test_three_frame_sources_one_after_another_each_give_a_frame` | `three_sources_one_after_another_each_give_a_picture` |

## tests/test_canvas_widths.py

| Python | Rust |
|---|---|
| `test_the_kept_file_holds_the_mac_s_widths_of_every_text_in_every_step` | not needed: it checks a file of Python's |
| `test_the_mac_s_widths_are_still_those_kept` | book, `text_widths`: the same texts, to the last bit |
| `test_windows_fixed_width_text_is_within_a_tenth_of_the_mac_s` | Windows only |
| `test_windows_system_face_text_is_as_much_narrower_than_the_mac_s_as_segoe_ui_is` | Windows only |
| `test_the_sample_sheet_is_drawn_over_a_dark_and_a_light_ground` | book, `drawn`: the whole sheet at three scales |

## tests/test_item_icons_fetching.py, what macOS does of it

The rest is in `rust/server`. These are in `mac-dev/src/web.rs`, and ask a server on this computer alone.

| Python | Rust |
|---|---|
| `test_the_address_is_osms_s_and_no_other` | `no_other_address_is_asked` |
| `test_the_request_holds_nothing_of_the_player` | the same name. macOS adds an empty `Accept-Language` and says `Connection: keep-alive` |
| `test_a_redirect_is_not_followed` | `a_redirect_is_the_answer_and_is_not_followed` |
| `test_the_size_is_limited_also_when_the_server_does_not_say_it`, `test_a_file_that_is_too_large_is_left_without_waiting_for_the_rest` | `what_is_too_large_is_left_without_waiting_for_the_rest` |
| `test_a_server_that_never_answers_is_given_up`, `test_an_answer_that_goes_on_past_the_time_limit_is_given_up` | `silence_and_a_slow_answer_are_given_up` |
| `test_a_connection_that_ends_early_is_tried_again` | `a_connection_that_ends_early_says_so`; trying again is the server's part |
| `test_the_log_holds_nothing_the_server_sent`, `test_the_log_names_the_kind_of_error_alone` | `an_error_s_words_hold_nothing_that_was_sent` |
| `test_certificates_are_checked`, `test_the_log_says_why_a_certificate_is_not_accepted` | `a_certificate_that_nobody_vouches_for_is_not_accepted` |
| `test_a_proxy_s_text_does_not_reach_the_log` | not tested: the proxy is macOS' own setting, which a test must not change |
