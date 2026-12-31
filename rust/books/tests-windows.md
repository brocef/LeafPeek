# The Python tests of Windows' part, and where Rust has them

"Book" is `rust/books/windows.jsonl.gz`, written by `tools/answers_windows.py` and compared by `leafpeek-dev windows`; the function named is the one in the
book. What GDI, Windows' library for drawing, measures and draws is compared only on the version of Windows that the book names, and is left out elsewhere:
`text_widths`, and the cases of `drawn` with GDI's letters. The other cases of `drawn` have letters that are worked out, and run on every computer.

The other names are tests in Rust: `given_back.rs`, `here.rs`, `choose.rs` and `own_only.rs` in `rust/windows/tests/`; `grab.rs`, `here.rs`, `own_overlay.rs`, `own_window.rs` and `scaling.rs` in `rust/windows-dev/tests/`;
`canvas.rs`, `own.rs`, `processes.rs` and `details.rs` in `rust/windows/src/`; `capture.rs`, `permissions.rs` and `processes.rs` in `rust/windows-dev/src/`; `kinds.rs` in `rust/system/tests/`. Every other file is named with its folder in `rust/`.

- **live**: a test that shows real windows, started only by a person with `LEAFPEEK_LIVE=1`: most of `own_overlay.rs`, all of `own_window.rs`, and
  `tests/platform_contract/test_win_overlay_rust.py`, which runs Python's own live tests with Rust's canvas (`leafpeek-dev canvas`). **They passed on
  28 December 2026 on f2ea7ee36**, with the game closed, as the Windows session reported: `own_window.rs` 3 of 3, `own_overlay.rs` 4 of 4 and `test_win_overlay_rust.py` 15 of 15.
  1932126fb changed `rust/windows/src/` in three small places after that, and all of them passed again on it the same day (the third 14 of 15 at first, since the test counted the windows of another LeafPeek beside it; with df97ffdf1 15 of 15). Not tried: a drag that ends outside the
  game, and the overlay over the running game. `without_a_game_it_measures_and_shows_nothing` in
  `own_overlay.rs` shows nothing and is not one of them.
- **Partly**: the row says what is checked and what is not.
- **MISSING**: nobody checks it in Rust. The row says what, and where its code is.
- **not needed**: with the reason.

`moved` in the book is only the decision where the two windows go. `place` in `canvas.rs` carries it out, and is tried with hidden windows of the test's own; `stack`, which first asks
what lies above the game, runs in live tests alone.

The tests of `test_mac_overlay.py` that compare the Mac's drawing with Windows' are in `tests-mac.md`, and those of `test_look.py` that read the files of Windows' part in `tests-overlay.md`.

Of the 302 tests listed, 212 are covered, 22 only live, 26 partly, 7 are MISSING, 29 are not needed, and 6 are not for Windows or not for here.

## Planted faults

On 2026-12-27 `tools/rust_faults.py --package windows --book windows:windows.jsonl.gz paint stacking mouse letters canvas` planted 407 faults. 240 were noticed, 121 were not, and 46 stand where the
book does not come. Cases were added after that: a shape that changes at its place, outlines of a single row or column, and the overlay's own windows while they are hidden. What is left:

- `canvas.rs`: only live tests, and those beside it, come there.
- `paint.rs`, `seen`, `line_steps`, `around` and `reached`: which steps are gone through at all. One more is outside what is painted, and one step's way, 1 or -1, counts by its sign.
- `FAR`, `KEPT` and `LONGEST`: limits that nothing real comes near.
- An empty text, area or picture that is painted all the same: nothing is changed by it.
- `0.0`, `1.0` and `MARGIN` a little further: the strength is held between 0 and 1, or the difference is less than one step of a colour.
- `stacking.rs`: `OVERLAP` a little less, since windows lie on whole pixels; a chain that meets a window twice also ends by its length.

## tests/test_win_act_only.py

| Python | Rust |
|---|---|
| `test_the_overlay_names_a_window_changing_function_only_inside_act` | `own_only.rs`, `only_one_file_changes_windows` |
| `test_a_window_changing_function_is_named_nowhere_else_in_leafpeek` | `own_only.rs`, `only_one_file_changes_windows` |
| `test_the_check_finds_a_call_around_act` | `own_only.rs`, `a_planted_call_is_found` |

## tests/test_win_capture.py

| Python | Rust |
|---|---|
| `test_the_drawing_area_starts_at_the_inside_minus_the_frame` | `grab.rs`, `where_the_game_draws_within_the_frame` |
| `test_cut_honours_a_row_length_longer_than_the_width_and_owns_its_pixels` | `grab.rs`, `rows_may_be_longer_than_their_pixels` |
| `test_a_picture_must_have_the_frame_s_size` | `grab.rs`, `where_the_game_draws_within_the_frame` |
| `test_a_grab_gives_the_drawing_area_of_the_newest_picture` | `grab.rs`, `the_drawing_area_is_cut_out_of_the_newest_picture_whatever_its_age` |
| `test_the_newest_picture_is_returned_whatever_its_age` | the same |
| `test_a_picture_from_before_a_size_or_position_change_is_never_returned` | `grab.rs`, `a_picture_from_before_a_move_is_never_used`, `a_picture_that_came_between_the_last_look_and_the_move_counts` |
| `test_a_picture_of_the_old_size_is_not_used_and_the_grab_waits_for_one_of_the_new_size` | `grab.rs`, `a_picture_of_another_size_is_waited_out_or_named` |
| `test_a_picture_replaced_before_it_could_be_read_gives_way_to_the_newer_one` | not needed: a picture stays as long as somebody holds it (`Arc`) |
| `test_a_picture_whose_size_never_fits_fails_naming_both_sizes` | `grab.rs`, `a_picture_of_another_size_is_waited_out_or_named` |
| `test_the_reason_table_is_checked_before_any_session_starts` | `grab.rs`, `a_reason_is_told_before_a_session_starts` |
| `test_a_window_closed_or_minimized_during_a_wait_gives_that_reason_not_timed_out` | `grab.rs`, `no_picture_in_time_or_the_window_gone_meanwhile` |
| `test_no_picture_in_time_is_timed_out` | the same |
| `test_a_closed_source_fails_at_once` | `grab.rs`, `closing_wakes_a_grab_that_waits` |
| `test_close_returns_within_a_second_while_a_grab_waits` | the same, with a made-up session |
| `test_close_returns_within_a_second_when_the_session_takes_two_seconds_to_stop` | `grab.rs`, `closing_does_not_wait_long_for_a_session_that_does_not_stop` |
| `test_windows_refusing_capture_gives_permission_missing_until_a_session_starts` | `grab.rs`, `what_windows_refuses_is_a_missing_permission_until_it_allows_it` |
| `test_a_session_reporting_access_denied_gives_permission_missing` | `grab.rs`, `a_session_in_trouble_is_given_up_and_the_next_grab_starts_another` |
| `test_any_other_failure_to_start_is_failed_with_windows_message` | `grab.rs`, `what_windows_refuses_is_a_missing_permission_until_it_allows_it` |
| `test_a_grab_for_another_window_stops_the_old_session` | `grab.rs`, `another_window_or_one_that_closed_gets_a_session_of_its_own` |
| `test_a_session_whose_window_closed_is_replaced_on_the_next_grab_for_the_same_handle` | the same |
| `test_a_silent_session_is_started_again_once` | `grab.rs`, `a_silent_session_is_started_again_once` |
| `test_two_grabs_at_once_start_one_session` | `grab.rs`: `two_grabs_at_once_start_one_session` |
| `test_after_a_minimize_and_restore_the_picture_from_before_is_not_returned` | `grab.rs`, `a_picture_from_before_a_minimize_does_not_come_back` |
| `test_a_session_whose_window_is_gone_is_stopped` | `grab.rs`, `no_picture_in_time_or_the_window_gone_meanwhile` |
| `test_a_window_that_cannot_be_measured_fails_the_grab_without_raising` | `grab.rs`, `a_reason_is_told_before_a_session_starts` |
| `test_access_denied_is_recognised_in_every_form_windows_gives_it` | `capture.rs`, `only_a_refused_access_is_a_missing_permission` |
| `test_an_access_denied_copy_gives_permission_missing` | **Partly**: `grab.rs`, `a_session_in_trouble_is_given_up_and_the_next_grab_starts_another` has a copy that failed for another reason. A refused copy is not tried |

## tests/test_win_controls.py

| Python | Rust |
|---|---|
| `test_a_click_on_a_dialog_s_button_gives_that_button_even_over_another_button` | book, `buttons_at` |
| `test_a_click_on_a_dialog_s_background_gives_the_dialog_even_over_a_button` | book, `buttons_at`: no button is found there; `drawn`: the background takes the mouse |
| `test_a_click_on_a_button_outside_a_dialog_gives_it_and_anywhere_else_nothing` | book, `buttons_at` |
| `test_of_two_overlapping_buttons_the_click_goes_to_the_first_as_painted_on_top` | book, `buttons_at` |
| `test_the_hit_test_follows_the_scale` | book, `buttons_at`, at five scales |
| `test_what_each_mouse_message_does` | **Partly**: book, `meaning`. That every other message goes on to Windows' own handling is not checked (`answers` in `own.rs`) |
| `test_a_press_two_moves_and_a_release_press_once_and_drag_in_the_game_s_pixels` | `canvas.rs`, `a_drag_is_told_from_where_it_began_in_the_interface_s_pixels` |
| `test_a_lost_capture_hide_or_close_ends_a_drag_once_at_its_last_position` | `canvas.rs`, `a_drag_is_told_from_where_it_began_in_the_interface_s_pixels` for a lost capture, and `hiding_or_closing_during_a_drag_ends_it_once` |
| `test_a_move_without_the_left_button_ends_the_drag_with_done` | `canvas.rs`, `a_drag_is_told_from_where_it_began_in_the_interface_s_pixels` |
| `test_a_new_press_first_ends_a_drag_still_under_way` | `canvas.rs`, `a_drag_is_told_from_where_it_began_in_the_interface_s_pixels` |
| `test_the_drag_floor_is_on_from_the_press_until_the_drag_ends` | the same test, for how long the button counts as held; book, `drawn` with "dragging", for the picture |
| `test_a_button_without_a_drag_is_only_pressed` | `canvas.rs`, `a_button_that_cannot_be_dragged_is_only_pressed` |
| `test_a_press_in_a_scroll_area_is_taken_on_its_buttons_it_presses_them_and_outside_it_is_the_game_s` | book, `buttons_at` and `scrolls_at`; `drawn` for the area that takes the mouse |
| `test_a_dialog_over_a_scroll_area_takes_the_press_and_the_wheel` | book, `buttons_at` and `scrolls_at` |
| `test_the_wheel_goes_to_the_scroll_area_under_the_pointer_and_nowhere_else` | book, `scrolls_at` |
| `test_a_wheel_message_s_steps_are_its_signed_turn_over_120_positive_toward_the_player` | book, `steps` |

## tests/test_win_dpi.py

| Python | Rust |
|---|---|
| `test_on_a_mac_prepare_process_touches_nothing` | not needed: this part is built only for Windows |
| `test_on_windows_prepare_process_sets_the_awareness_once` | `scaling.rs`, `sizes_are_in_the_screen_s_pixels_for_a_measurement_and_then_for_the_whole_program` |
| `test_a_failing_setter_is_not_an_error_and_is_logged_once_at_debug_level` | `scaling.rs`, the same test: the second time Windows refuses, which gives false and changes nothing. Rust logs nothing of it, since each measurement asks for itself |
| `test_measuring_in_physical_pixels_sets_the_thread_and_puts_it_back` | `scaling.rs`, the same test |
| `test_when_windows_refuses_physical_pixels_nothing_is_measured` | **Partly**: `grab.rs`, `a_reason_is_told_before_a_session_starts`: a look that fails gives no picture. That a refusal of Windows becomes that failure is not tried |
| `test_a_setting_that_cannot_be_put_back_is_logged_once` | not needed: Rust does not look at it. The value put back is the one that Windows gave for this thread, and each measurement sets its own again |
| `test_the_cli_prepares_the_process_before_anything_else` | not needed: Rust sets it when a command first asks for the platform. Until then it makes no window and measures nothing, and each measurement asks for itself |

## tests/test_win_drawing.py

| Python | Rust |
|---|---|
| `test_ink_past_the_measured_width_is_drawn_and_the_backing_and_the_place_stay` | book, `drawn` |
| `test_ink_past_a_button_s_edge_is_cut_to_the_button` | book, `drawn` |
| `test_a_box_is_a_one_pixel_outline_in_its_colour_and_nothing_else` | book, `drawn` |
| `test_a_box_follows_the_scale` | book, `drawn` |
| `test_a_line_covers_its_ends_and_one_pixel_a_step_between_them` | book, `drawn` |
| `test_a_text_has_its_dark_see_through_backing_under_its_letters_at_its_top_left` | book, `drawn` |
| `test_a_text_with_a_background_has_it_solid` | book, `drawn` |
| `test_a_text_on_the_right_has_its_top_right_corner_there` | book, `drawn` |
| `test_the_drawing_window_draws_no_button_or_dialog_and_the_controls_window_no_free_box_line_or_text` | live: `own_overlay.rs`, `it_lies_over_the_game_and_takes_only_its_own_clicks`. Without windows only which shapes draw: `system/tests/kinds.rs`, `shapes_have_python_s_defaults_and_are_compared_by_what_they_hold`, for a line and a button. The book never has both sorts in one list |
| `test_a_button_is_on_understory_with_a_bark_border_and_its_text_in_the_middle` | book, `drawn` |
| `test_a_button_with_a_detail_has_its_text_at_the_left_and_the_detail_at_the_right` | book, `drawn` |
| `test_a_button_s_text_is_cut_to_the_button` | book, `drawn` |
| `test_of_two_overlapping_buttons_the_first_lies_on_top_as_on_the_mac` | book, `drawn` |
| `test_a_dialog_lies_above_a_button_under_it_with_its_contents_where_they_are_and_cut_to_it` | book, `drawn` |
| `test_every_pixel_is_premultiplied` | book, `drawn` |
| `test_with_the_drag_floor_every_pixel_has_at_least_its_alpha_and_the_shapes_are_unchanged` | book, `drawn` with "dragging" |
| `test_an_outline_in_four_strips_is_the_outline_drawn_as_one_mask` | book, `drawn`: the pixels are Python's |
| `test_the_area_drawn_again_is_exactly_the_union_of_the_old_and_new_shapes_that_differ` | book, `again` |
| `test_an_old_shape_s_area_is_the_rectangle_it_was_painted_in_never_measured_again` | `paint.rs`: `what_was_painted_is_never_measured_again` |
| `test_a_picture_drawn_again_only_where_it_changed_equals_one_drawn_whole` | book, `again` |
| `test_drawing_again_inside_an_area_leaves_every_pixel_outside_it_as_it_was` | book, `again` |
| `test_a_rounded_surface_covers_exactly_its_size_with_two_radii_its_fill_and_a_border_not_rounded` | book, `drawn` |
| `test_a_radius_is_cut_to_half_the_shorter_side_and_an_empty_surface_draws_nothing` | book, `drawn` |
| `test_dots_rings_and_both` | book, `drawn` |
| `test_a_dashed_box_has_runs_of_its_dash_from_its_top_left_rounded_half_up` | book, `drawn` |
| `test_lines_and_boxes_are_as_thick_as_asked_and_without_a_thickness_exactly_today_s` | book, `drawn` |
| `test_shapes_are_see_through_by_their_opacity` | book, `drawn` |
| `test_text_without_a_backing_and_text_centred_in_its_line` | book, `drawn` |
| `test_a_text_s_face_and_weight_reach_its_font` | book, `drawn` and `text_widths` |
| `test_the_font_table` | book, `drawn` and `text_widths` |
| `test_semibold_below_14_pixels_is_asked_for_in_bold` | book, `drawn` and `text_widths` |
| `test_halves_round_up_whatever_the_whole_part` | book, `drawn`, at scales that give halves |
| `test_a_letter_moves_to_the_fallback_only_when_the_main_font_lacks_it_and_the_fallback_has_it` | book, `drawn` and `text_widths` with GDI |
| `test_the_corner_masks_kept_are_capped_by_their_pixels_and_cannot_be_changed` | not needed: Rust keeps no such masks |
| `test_the_surface_masks_kept_are_capped_by_their_pixels_and_cannot_be_changed` | not needed: Rust keeps no such masks |
| `test_a_part_of_a_surface_s_mask_is_that_part_of_the_whole_mask` | book, `again`: a surface painted in part has Python's pixels |
| `test_a_button_drawn_from_shapes_shows_only_them_and_takes_its_whole_rectangle` | book, `drawn` |
| `test_a_dialog_without_a_frame_paints_only_its_contents_and_still_takes_its_rectangle` | book, `drawn` |
| `test_every_new_shape_s_pixels_are_premultiplied` | book, `drawn` |
| `test_a_surface_drawn_in_parts_is_the_surface_drawn_with_its_whole_masks` | book, `drawn` and `again` |
| `test_a_scroll_area_takes_the_mouse_across_its_rectangle_and_a_button_in_it_keeps_its_pixels` | book, `drawn` |
| `test_a_picture_fills_its_rectangle_and_nothing_else` | book, `drawn` |
| `test_a_picture_is_laid_over_what_is_beneath_by_its_opacity` | book, `drawn` |
| `test_a_picture_in_a_button_is_cut_to_it_and_leaves_no_pixel_without_the_mouse` | book, `drawn` |
| `test_only_the_place_of_a_picture_that_arrived_or_changed_is_drawn_again` | book, `again`: 300 of its cases change one shape at its place in the list, any field of any kind |
| `test_a_picture_too_small_to_see_draws_nothing` | book, `drawn` |

## tests/test_win_overlay_logic.py

| Python | Rust |
|---|---|
| `test_its_two_windows_are_layered_never_activated_and_only_the_drawing_lets_every_click_through` | live: `own_overlay.rs`, `it_lies_over_the_game_and_takes_only_its_own_clicks` |
| `test_not_covered_both_are_topmost_controls_above_drawing_and_shown_without_activating` | book, `moved`; the calls: live, the same test |
| `test_covered_they_lie_beneath_the_window_above_the_game_and_never_name_the_game` | book, `moved`; the calls: live, `test_win_overlay_rust.py` |
| `test_covered_by_a_topmost_window_they_go_beneath_it_then_to_the_top_of_the_windows_that_are_not` | book, `moved`, for the decision, and `canvas.rs`, `both_windows_are_placed_as_decided_and_no_other_is_moved`, for the order in which Windows then has them |
| `test_over_a_topmost_game_they_lie_beneath_the_topmost_cover_and_are_never_made_not_topmost` | book, `moved` |
| `test_directly_above_the_game_but_topmost_when_they_should_not_be_they_are_placed_again` | book, `moved` |
| `test_beneath_a_topmost_cover_and_already_directly_above_the_game_nothing_moves` | book, `moved` |
| `test_a_hidden_window_first_above_the_game_is_passed_over` | book, `moved` |
| `test_in_place_with_a_hidden_window_between_them_and_the_covered_game_nothing_moves` | book, `moved` |
| `test_another_leafpeek_s_overlay_does_not_cover_the_game` | book, `moved`; that another overlay is known by its class: live, `test_win_overlay_rust.py` |
| `test_topmost_beside_another_overlay_nothing_moves` | book, `moved` |
| `test_beside_another_overlay_they_are_made_topmost_again_when_they_are_not_in_place` | book, `moved` |
| `test_beside_another_overlay_and_a_window_that_does_not_cover_the_game_they_are_topmost` | book, `moved` |
| `test_alone_they_are_made_topmost_at_every_drawing_even_in_place` | **Otherwise on purpose**: Rust makes them topmost only when they do not lie right (docs/design.md, section 5.3a). `stacking.rs`, `in_place_with_nothing_else_over_the_game_nothing_moves` and `whatever_does_not_lie_right_is_put_on_top`; book, `moved`: 417 cases that differ, each by a second form of the rule in `windows_book.rs`; live, `own_overlay.rs` |
| `test_a_window_whose_class_is_only_like_the_overlay_s_covers_the_game` | **MISSING**: a class name that only resembles the overlay's. The whole name is compared (`above` in `canvas.rs`); a test would need a window of another class, and what is at stake is only what covers the drawing |
| `test_covered_beside_another_overlay_they_go_beneath_the_cover_and_never_beneath_the_other` | book, `moved` |
| `test_covered_nothing_moves_wherever_another_overlay_lies` | book, `moved` |
| `test_a_walk_cut_short_keeps_the_placement_before_it` | **Partly**: book, `walk`: it gives nothing. That no window is then moved is not checked (`stack`) |
| `test_a_walk_cut_short_is_logged_once` | **MISSING**: said once: `unread` in `canvas.rs` is a note of its own, apart from the tested `told`. Only a line in the log hangs on it |
| `test_a_reference_gone_before_it_is_used_moves_nothing_more_and_is_placed_again_next_time` | `canvas.rs`, `both_windows_are_placed_as_decided_and_no_other_is_moved` and `beneath_a_window_that_has_gone_nothing_is_placed`. Rust logs nothing here, where Python has a debug line |
| `test_a_click_through_or_small_window_above_does_not_cover_the_game` | book, `moved` |
| `test_already_in_place_above_the_covered_game_nothing_moves` | book, `moved` |
| `test_a_minimized_game_hides_both_windows` | live: `own_overlay.rs`, `it_lies_over_the_game_and_takes_only_its_own_clicks` |
| `test_the_game_s_handle_reaches_only_questions_and_every_change_only_our_own_windows` | `own_only.rs`, `only_one_file_changes_windows`; the calls there take only the types `Own` and `Other` |
| `test_act_refuses_a_window_not_ours_the_game_anywhere_and_an_insert_after_outside_its_list` | the types `Own`, `Other` and `After` say so; `own.rs`, `the_game_s_window_is_never_the_other` |
| `test_the_game_s_handle_stays_refused_after_the_drawing_that_gave_it` | not needed: nothing is kept: each move is given the game's number of that drawing |
| `test_windows_are_made_only_through_act_with_no_parent` | `own_only.rs`: windows are made in one file alone; `canvas.rs`, `the_windows_belong_to_no_other`: neither parent nor owner |
| `test_unchanged_shapes_are_not_handed_to_windows_again_even_with_new_actions` | **Partly**: book, `again`: nothing changed gives no area. Other actions with the same look, and that Windows is then not called, are not checked (`alike` in `paint.rs`, `Layer::draw` in `canvas.rs`); live only the time that it takes |
| `test_the_window_procedure_never_activates_and_drops_the_wheel` | **Partly**: never activated: live, `own_overlay.rs`, `the_mouse_on_its_buttons`; what is dropped: book, `meaning`. Other messages: not checked |
| `test_a_press_two_moves_and_a_release_drag_a_button_with_the_drag_floor_on_until_the_release` | `canvas.rs`, `a_drag_is_told_from_where_it_began_in_the_interface_s_pixels` |
| `test_a_move_without_the_left_button_ends_the_drag` | `canvas.rs`, `a_held_button_is_let_go_also_after_a_drawing_that_failed` |
| `test_a_click_on_the_dialog_s_background_does_nothing_and_outside_any_button_nothing` | book, `buttons_at` |
| `test_hiding_or_closing_during_a_drag_ends_it` | `canvas.rs`, `hiding_or_closing_during_a_drag_ends_it_once` |
| `test_a_failing_step_in_the_procedure_is_logged_and_answered` | not needed: the procedure only writes messages down, and runs none of the host's code |
| `test_a_button_whose_action_raises_does_not_end_the_canvas` | not needed: the same: a press is handed on as an `Event` |
| `test_ctrl_c_inside_the_procedure_is_raised_by_wait_after_dispatch_returns` | not needed: there are no exceptions; a request to stop is noted |
| `test_wait_waits_in_windows_at_most_50_ms_at_a_time` | not needed: Python does it for Ctrl+C. Rust waits the whole time, and the overlay draws and looks for a request ten times a second |
| `test_messages_arriving_without_end_do_not_hold_wait_past_its_time` | **MISSING**, and it stays so: messages without end (`wait` in `canvas.rs`). LeafPeek's rules forbid the call that would send them, also in a test |
| `test_no_error_crosses_back_through_windows_from_the_window_procedure` | not needed: the same as for a failing step |
| `test_wait_puts_back_a_quit_it_did_not_ask_for` | `canvas.rs`, `a_wish_to_quit_that_is_not_the_canvas_s_is_put_back` |
| `test_wait_returns_early_once_a_drag_move_was_handled_and_smooth_has_passed` | `canvas.rs`, `a_wait_ends_early_after_something_was_dragged` |
| `test_close_twice_destroys_both_windows_once_and_frees_everything` | `given_back.rs`, `a_canvas_that_has_ended_holds_nothing_any_more`, and `own_overlay.rs`, `without_a_game_it_measures_and_shows_nothing` |
| `test_a_bitmap_that_cannot_be_selected_is_freed` | not needed: `Drop` of `Bitmap` gives it back on every way out |
| `test_a_class_windows_refused_to_unregister_keeps_its_procedure_and_is_used_again` | not needed: Rust never takes the class back |
| `test_fonts_are_made_with_the_table_s_face_and_weight_and_two_weights_are_two_fonts_and_two_pictures` | book, `drawn` and `text_widths` with GDI |
| `test_semibold_is_made_as_semibold_from_14_pixels_and_as_bold_below` | book, `drawn` and `text_widths` with GDI |
| `test_a_mark_the_main_font_lacks_is_measured_and_drawn_from_segoe_ui_symbol_on_one_baseline` | book, `drawn` and `text_widths` with GDI |
| `test_a_letter_neither_font_has_stays_with_the_main_font_where_font_linking_draws_it` | book, `text_widths` with GDI: Korean, Chinese and a pictograph |
| `test_close_deletes_every_font_of_every_weight_segoe_ui_symbol_s_included` | `given_back.rs`, `a_canvas_that_has_ended_holds_nothing_any_more` |
| `test_the_measure_is_in_pixels_of_the_game_s_picture_and_kept_in_screen_pixels` | **Partly**: `own_overlay.rs`, `without_a_game_it_measures_and_shows_nothing`: divided by the scale. That a width is kept in the screen's pixels, and that the store is emptied when full, are not checked (`measure` in `canvas.rs`) |
| `test_a_change_to_a_button_s_drawn_shape_or_a_dialog_s_frame_is_drawn_again` | book, `again`: 300 of its cases change one shape at its place in the list, any field of any kind |
| `test_surfaces_and_dots_go_to_the_drawing_window_and_a_drawn_button_takes_its_whole_rectangle` | live: book, `drawn`, for the pixels; which window they go to: live, `it_lies_over_the_game_and_takes_only_its_own_clicks` |
| `test_a_picture_goes_to_the_drawing_window_or_its_button_and_is_drawn_again_only_when_it_changed` | book, `drawn`, and book, `again`: 300 of its cases change one shape at its place in the list, any field of any kind |
| `test_a_gdi_error_on_the_fallback_s_check_leaves_the_letters_with_the_main_font` | **MISSING**: Windows cannot say which letters a font has (`has` in `letters.rs`). It cannot be made to refuse from a test, and only the look of a letter hangs on it |
| `test_the_pointer_is_read_with_getcursorpos_in_physical_pixels` | `canvas.rs`, `the_pointer_is_where_windows_says_in_the_screen_s_pixels` |
| `test_a_scroll_area_changes_only_the_controls_window_and_only_inside_it` | book, `drawn`, for the controls' window; the drawing's gets no such shape: `kinds.rs` for a button, live for the area |
| `test_a_wheel_message_inside_a_scroll_area_scrolls_it_and_outside_it_is_dropped` | book, `scrolls_at`, `steps` and `meaning`; from the screen's place to the window's: live, `the_mouse_on_its_buttons` |

## tests/test_win_permissions.py

| Python | Rust |
|---|---|
| `test_nothing_is_missing_where_windows_can_capture` | `here.rs`, `nothing_is_missing_and_a_window_that_is_gone_gives_no_picture` |
| `test_an_older_windows_is_told_which_version_it_needs` | `permissions.rs`, `an_older_windows_is_told_which_version_it_needs` |
| `test_a_windows_without_the_capture_classes_is_told_the_same` | the same |
| `test_request_does_nothing` | not needed: Windows' part has no such function; the one of the trait does nothing |
| `test_this_windows_can_capture` | `here.rs`, `nothing_is_missing_and_a_window_that_is_gone_gives_no_picture` |

## tests/test_win_stacking.py

| Python | Rust |
|---|---|
| `test_a_visible_opaque_window_overlapping_by_8_pixels_each_way_covers_the_game` | book, `moved` |
| `test_7_pixels_either_way_does_not_cover_it` | book, `moved` |
| `test_a_click_through_cloaked_minimized_invisible_unread_or_own_window_does_not_cover_it` | book, `moved` |
| `test_the_walk_reaches_the_top` | book, `walk` |
| `test_a_walk_through_a_window_that_went_did_not_reach_the_top` | book, `walk` |
| `test_a_walk_cut_short_by_its_limit_or_a_window_met_twice_did_not_reach_the_top` | book, `walk` |
| `test_the_reference_is_the_first_visible_window_above_that_is_not_ours_and_never_the_game` | book, `moved`; the game does not come up: `walk` ends at a window that it met before |
| `test_not_covered_is_topmost_and_covered_is_beneath_the_reference` | book, `moved` |
| `test_covered_with_a_topmost_reference_is_beneath_it_then_not_topmost` | book, `moved` |
| `test_over_a_topmost_game_they_lie_beneath_the_reference_topmost_too` | book, `moved` |
| `test_the_reference_is_never_the_game_in_any_placement` | book, `walk`, as above; `own.rs`, `the_game_s_window_is_never_the_other` |
| `test_our_windows_are_in_place_only_directly_above_the_game_drawing_then_controls` | book, `moved` |
| `test_in_place_also_needs_controls_topmost_or_not_as_the_placement_wants` | book, `moved` |

## tests/test_win_text.py

| Python | Rust |
|---|---|
| `test_coverage_is_there_and_grows_with_the_size` | book, `drawn` and `text_widths` with GDI |
| `test_no_letter_s_ink_is_cut_off_at_either_end` | book, `drawn` with GDI |
| `test_an_empty_text_has_no_coverage` | book, `text_widths` with GDI |
| `test_gdi_chooses_the_table_s_face_and_weight` | book, `text_widths` and `drawn` with GDI: widths and pixels are those of Python's fonts. GDI is not asked for the name |
| `test_semibold_and_bold_are_wider_than_regular` | book, `text_widths` with GDI |
| `test_the_letter_picture_is_the_measured_width_and_the_room_at_each_end` | book, `drawn` with GDI |
| `test_every_mark_has_a_letter_in_the_font_finally_used` | book, `text_widths` and `drawn` with GDI |
| `test_korean_and_chinese_stay_with_the_main_font_and_are_drawn` | book, `text_widths` and `drawn` with GDI |
| `test_close_leaves_no_font_or_drawing_context_behind` | the same |

## tests/test_win_wgc.py

| Python | Rust |
|---|---|
| `test_three_frame_sources_one_after_another_each_grab_twenty_frames` | **Partly**: live: `own_window.rs`, `how_long_a_picture_takes_and_that_closing_is_quick` takes 20 pictures from one source. Three sources one after another: not checked |
| `test_close_returns_within_a_second_while_a_grab_waits` | **Partly**: `grab.rs`, `closing_wakes_a_grab_that_waits`, with a made-up session. With a real one no grab waits when it is closed |

## tests/test_win_wgc_logic.py

| Python | Rust |
|---|---|
| `test_the_newest_picture_is_kept_and_the_one_it_replaces_is_closed` | `capture.rs`, `the_newest_picture_is_kept_and_after_the_end_none`, with made-up pictures: the older one is given back. Closing: the type `Held` does it when dropped |
| `test_a_picture_of_another_size_makes_the_pool_again_at_that_size_and_the_old_size_is_no_longer_offered` | live: `own_window.rs`, `the_inside_is_pictured_also_after_a_move_and_another_size` |
| `test_nothing_is_published_after_a_drop` | `capture.rs`, `the_newest_picture_is_kept_and_after_the_end_none` |
| `test_stopping_a_session_releases_everything_even_when_one_step_fails` | **MISSING**: a step of `stop` that fails. In the code each step goes on whatever the one before it gave, and no test can make Windows' own objects fail there |
| `test_a_session_that_fails_part_way_through_starting_releases_what_it_made` | not needed: what was made is stopped by `Drop` |
| `test_newest_after_waits_for_a_picture_later_than_the_one_asked_after` | live: `own_window.rs`, `the_inside_is_pictured_also_after_a_move_and_another_size`. `grab.rs` has a made-up session with a wait of its own |
| `test_dropping_closes_the_held_picture` | not needed: the type `Held` does it when dropped |
| `test_a_picture_replaced_while_it_is_read_is_closed_only_when_the_read_ends` | not needed: the reader holds the picture (`Arc`) |
| `test_a_picture_replaced_before_its_read_starts_says_so` | not needed: the same |
| `test_a_copy_refused_by_windows_raises_an_error_access_denied_recognises` | `capture.rs`, `only_a_refused_access_is_a_missing_permission` |
| `test_the_bitmap_is_released_even_when_closing_the_copy_fails` | not needed: Rust copies in another way, and `Drop` gives back what it made |
| `test_starting_a_session_that_fails_part_way_releases_what_it_made_and_raises_the_start_up_error` | **Partly**: giving back: `Drop`. That the start's error keeps whether Windows refused: not checked, as above |
| `test_a_clean_up_that_fails_does_not_hide_the_start_up_error` | not needed: stopping gives no error |

## tests/test_win_windows.py

| Python | Rust |
|---|---|
| `test_only_a_visible_unminimized_game_class_window_of_at_least_800_by_600_is_chosen` | `choose.rs`, `only_a_visible_window_of_the_game_s_class_and_size_is_chosen` |
| `test_the_largest_of_two_game_windows_wins` | `choose.rs`, `the_largest_wins_and_the_first_of_equal_ones` |
| `test_a_window_titled_maplestory_of_another_class_is_never_chosen` | `choose.rs`, `only_a_visible_window_of_the_game_s_class_and_size_is_chosen` |
| `test_the_class_can_be_given_so_tests_can_find_their_own_window` | the same |
| `test_the_game_window_is_built_from_the_drawing_area` | `choose.rs`, `a_window_is_followed_and_keeps_its_place_while_minimized` |
| `test_the_frame_is_the_visible_window_and_stays_the_last_one_while_minimized` | the same |
| `test_each_reason_without_a_picture_in_the_table_s_order` | `choose.rs`, `the_reasons_for_no_picture_in_their_order` |
| `test_refresh_keeps_the_last_geometry_while_minimized_and_loses_a_window_whose_class_changed` | `choose.rs`, `a_window_is_followed_and_keeps_its_place_while_minimized` |
| `test_backing_scale_is_one_because_screen_units_are_physical_pixels` | `here.rs`, `windows_answers_the_questions_about_windows` |
| `test_on_windows_the_finder_gives_a_window_of_the_game_s_class` | **Partly**: live, with a window of the test's own: `own_window.rs`. With the game's class no test asks Windows |
| `test_every_system_function_has_its_result_and_argument_types_declared` | not needed: the package `windows` declares them |

## tests/platform_contract/test_win_overlay.py

| Python | Rust |
|---|---|
| `test_its_windows_lie_on_the_stand_in_s_inside_topmost_controls_above_drawing` | live: `test_win_overlay_rust.py` (Python's own test); `own_overlay.rs`, `it_lies_over_the_game_and_takes_only_its_own_clicks` |
| `test_a_browser_s_picture_of_the_window_puts_a_box_on_the_corner_of_its_inside_to_the_pixel` | **Partly**: the place: the overlay's book, `shared_place`; the pixels: book, `drawn`. Both together on a real window with a title bar: not checked |
| `test_covered_by_another_window_of_the_stand_in_s_program_they_lie_between_and_are_topmost_again_after` | live: `test_win_overlay_rust.py` |
| `test_covered_by_an_ordinary_window_they_return_from_beneath_the_stand_in_to_directly_above_it` | live: `test_win_overlay_rust.py` |
| `test_beneath_a_topmost_window_they_lie_above_the_stand_in_and_return_there_from_beneath_it` | book, `moved`, for the decision, and `canvas.rs`, `both_windows_are_placed_as_decided_and_no_other_is_moved`, with hidden windows of its own |
| `test_two_overlays_over_one_game_come_to_rest` | **Partly**: live, `test_win_overlay_rust.py`: the order of the windows. That nothing is moved any more is not seen there, since Python counts its own canvas's calls |
| `test_the_stand_in_receives_no_message_with_the_canvas_that_it_does_not_receive_without_it` | live: `test_win_overlay_rust.py` |
| `test_our_mouse_capture_leaves_the_stand_in_holding_its_own` | live: `test_win_overlay_rust.py` |
| `test_minimized_or_cloaked_it_hides_both_and_restored_or_uncloaked_shows_them` | live: `test_win_overlay_rust.py`; `own_overlay.rs` for minimized |
| `test_a_stand_in_that_quit_hides_both` | live: `test_win_overlay_rust.py` |
| `test_moved_to_another_monitor_both_follow_at_the_next_drawing` | live: `test_win_overlay_rust.py`, where there is a second monitor |
| `test_a_picture_of_the_stand_in_has_none_of_the_overlay` | live: `test_win_overlay_rust.py`, with Python's pictures; `own_overlay.rs`, with Rust's |
| `test_the_drag_floor_gives_our_window_the_whole_game_area_only_while_a_drag_is_under_way` | live: `test_win_overlay_rust.py`; `own_overlay.rs`, `the_mouse_on_its_buttons` |
| `test_wait_keeps_its_time_and_close_leaves_no_window_of_ours` | **Partly**: closing: live, `test_win_overlay_rust.py`. The wait there is Python's. Rust's own: `own_overlay.rs`, `without_a_game_it_measures_and_shows_nothing`, for one wait of 40 ms with nothing to do |
| `test_the_overlay_end_to_end_over_the_stand_in_draws_the_toolbar_a_panel_and_the_settings_window` | **Partly**: `leafpeek/tests/overlay.rs`, `leafpeek_run_draws_over_the_game_and_shuts_down_from_the_settings_window`, with a made-up canvas. The whole program on real windows: not checked |
| `test_a_drawing_handed_to_windows_in_part_shows_there_and_leaves_the_rest` | live: `test_win_overlay_rust.py` |

## tests/platform_contract/test_win_overlay_rust.py

| Python | Rust |
|---|---|
| `test_a_drawing_that_fails_takes_both_windows_away_and_the_next_one_brings_them_back` | live: this file itself, made for Rust. Without showing a window: `canvas.rs`, `a_held_button_is_let_go_also_after_a_drawing_that_failed` |

## tests/platform_contract/test_win_own_window.py

| Python | Rust |
|---|---|
| `test_a_frame_is_the_inside_in_physical_pixels_with_the_title_bar_and_border_cut_off` | live: `own_window.rs`, `the_inside_is_pictured_also_after_a_move_and_another_size` |
| `test_after_a_resize_the_next_frame_has_the_new_size` | live: the same |
| `test_moved_to_another_monitor_the_frame_is_the_same` | **MISSING**: no real picture from another monitor, which needs a computer with two. `choose.rs` and `grab.rs` have places left of the first one, made up |
| `test_off_every_monitor_is_off_screen` | **Partly**: `choose.rs`, `the_reasons_for_no_picture_in_their_order`. That `look.rs` finds a real window to be on no monitor is not checked |
| `test_cloaked_by_windows_is_off_screen_hidden_by_windows` | **Partly**: the same test for the reason; that Windows' answer is read: live, `test_win_overlay_rust.py`. A picture asked of such a window: not tried |
| `test_minimized_then_restored` | live: `own_window.rs`, `a_minimized_window_comes_back_and_a_closed_one_is_gone` |
| `test_destroyed_is_window_gone` | live: the same |
| `test_destroyed_while_a_grab_waits_is_window_gone_not_timed_out` | **Partly**: `grab.rs`, `no_picture_in_time_or_the_window_gone_meanwhile`, made up. With a real window: not checked |
| `test_close_returns_within_a_second_while_a_grab_waits` | **Partly**: `grab.rs`, `closing_wakes_a_grab_that_waits`, made up. With a real session: not checked |
| `test_how_often_windows_sends_pictures_of_a_window_that_does_not_change` | not needed: it measures Windows |

## tests/platform_contract/test_contract.py

| Python | Rust |
|---|---|
| `test_a_frame_has_the_drawing_size_and_three_channels` | **Partly**: live, with a window of the test's own: `own_window.rs`. With the game open: no test |
| `test_colours_are_blue_green_red` | **Partly**: the same |
| `test_close_returns_within_a_second_in_the_middle_of_grabs` | **Partly**: live, `own_window.rs`, `how_long_a_picture_takes_and_that_closing_is_quick`: closed between two grabs. In the middle of one: only `grab.rs`, made up |
| `test_three_frame_sources_one_after_another_each_give_a_frame` | **MISSING**: three real sources one after another, with the game open. `own_window.rs` makes several sources in one run, live |

## tests/test_processes.py

The Rust tests are in `here.rs`, unless another file is named.

| Python | Rust |
|---|---|
| `test_end_all_then_wait_ends_and_reaps_the_program_and_what_it_started` | `ending_a_program_ends_those_that_it_started` |
| `test_a_program_that_ended_by_itself_is_not_running_before_it_is_reaped_and_end_all_still_ends_what_it_started` | `here.rs`, `what_a_program_started_is_ended_also_after_that_one_ended_by_itself` |
| `test_wait_gives_none_while_it_runs_and_the_exit_code_after` | `ending_a_program_ends_those_that_it_started`, `a_program_s_folder_environment_pipes_and_exit_code` |
| `test_end_all_after_leafpeek_reaped_the_program_is_quiet` | `a_program_s_folder_environment_pipes_and_exit_code` |
| `test_end_all_after_something_else_reaped_the_program_says_so` | not Windows |
| `test_a_stoppable_program_asked_to_stop_runs_its_handler` | `a_program_is_asked_to_stop_and_a_second_request_ends_it` |
| `test_only_a_stoppable_program_can_be_asked_to_stop` | `what_cannot_be_started_or_asked` |
| `test_a_program_that_leaves_the_group_on_purpose_is_not_ended` | `here.rs`, `a_program_that_a_plugin_started_to_outlive_it_does` |
| `test_a_program_a_plugin_starts_as_the_guide_says_keeps_off_the_plugin_s_messages` | not here: it tests the guide for plugins in Python |
| `test_a_program_started_as_the_plugins_guide_says_has_a_console_to_share` | not here: the same |
| `test_the_test_plugin_that_leaves_its_group_does_it_as_the_plugins_guide_says` | not here: the same |
| `test_a_program_started_as_the_plugins_guide_says_outlives_a_group_that_ends_at_once` | the same test, five times, which also looks for the flags in `docs/plugins.md` |
| `test_the_programs_of_a_program_ended_by_force_end_with_it` | `here.rs`, `what_a_program_started_ends_when_that_one_is_ended_by_force` |
| `test_the_platform_functions_choose_by_system` | `kinds.rs`, `only_mac_and_windows_have_a_name_in_collection_tasks`; `details.rs`, `windows_by_its_build` |
| `test_a_child_has_the_pipes_it_was_started_with_and_they_are_binary` | `a_program_s_folder_environment_pipes_and_exit_code` |
| `test_a_failed_assignment_raises_its_own_error_and_still_closes_the_job` | `processes.rs`, `a_program_that_windows_does_not_take_into_its_job_is_ended_and_the_error_told` |
| `test_a_job_windows_refuses_to_end_is_reported_and_still_closed` | `processes.rs`, `where_windows_does_not_end_a_job_that_is_said_and_its_programs_end_all_the_same` |
| `test_a_second_stop_request_ends_the_program_at_once` | `a_program_is_asked_to_stop_and_a_second_request_ends_it` |
| `test_a_detached_program_outlives_the_group_of_the_program_that_started_it` | `here.rs`, `a_detached_program_outlives_the_one_that_started_it` |
| `test_leafpeek_never_ends_or_asks_to_stop_a_detached_program` | `what_cannot_be_started_or_asked` |
| `test_a_detached_program_cannot_be_stoppable_on_either_system` | `what_cannot_be_started_or_asked` |
| `test_a_command_as_one_string_is_refused_on_posix` | not Windows |
| `test_on_windows_a_command_as_one_string_is_given_to_the_program_as_written` | `a_whole_line_reaches_the_program_as_written` |
| `test_on_windows_a_detached_start_refused_by_an_outer_job_is_tried_once_more_inside_it` | `here.rs`, `a_detached_program_starts_also_where_an_outer_job_lets_nothing_out`. Rust leaves out Python's warning in the log |

## tests/test_desktop.py

Only what concerns Windows. The rest is in `tests-mac.md`.

| Python | Rust |
|---|---|
| `test_windows_shows_a_file_with_one_command_line_written_out` | `here.rs`, `a_place_is_opened_as_windows_has_it_set` |
| `test_windows_opens_folders_files_and_addresses_with_startfile` | **Partly**: the same, with a stand-in for Windows' call. The real one, `open_address` in `rust/windows/src/open.rs`, is tested with a file that is not there; that it opens one runs in no test |
| `test_windows_is_only_given_window_programs_to_start` | **Partly**: the same, for which programs are started. That they are window programs is a fact of Windows, which no Rust test asks |
| `test_windows_edits_with_notepad_when_nothing_is_set_for_the_file` | the same |
| `test_explorer_s_exit_code_is_ignored` | `system/tests/desktop.rs`, `a_program_that_fails_is_told_by_its_first_line_or_its_code` |
| `test_a_folder_windows_cannot_open_is_reported_as_not_opened` | `here.rs`, as above; `system/tests/desktop.rs`, `a_program_that_cannot_be_started_is_told_apart_from_a_place_that_cannot_be_opened` |
| `test_nothing_is_said_or_waited_for_when_the_system_opened_the_place_itself` | `system/tests/desktop.rs`, `nothing_is_waited_for_when_the_system_opened_the_place_and_other_systems_say_so` |

## tests/test_canvas_widths.py

Only what concerns Windows. The rest is in `tests-mac.md`.

| Python | Rust |
|---|---|
| `test_windows_fixed_width_text_is_within_a_tenth_of_the_mac_s` | book, `text_widths`: each width is Python's |
| `test_windows_system_face_text_is_as_much_narrower_than_the_mac_s_as_segoe_ui_is` | book, `text_widths`: each width is Python's |
| `test_the_sample_sheet_is_drawn_over_a_dark_and_a_light_ground` | book, `drawn`: the whole sheet at three scales, with GDI's letters too |

## tests/test_platform_base.py

Only what concerns Windows. The rest is in `tests-mac.md`.

| Python | Rust |
|---|---|
| `test_a_frame_must_match_its_drawing_size` | `kinds.rs`, `a_frame_must_have_the_size_of_the_drawing` |
| `test_local_reasons_match_the_design` | `kinds.rs`, `the_reasons_have_the_words_of_the_design` |
| `test_current_on_windows_without_the_windows_packages_names_the_extra` | not needed: there are no packages to install |
| `test_current_on_windows_does_not_prepare_the_process` | not needed: Rust does the opposite, `platform` sets the scaling of the whole program: `scaling.rs` |
| `test_the_windows_platform_does_not_prepare_the_process_and_makes_its_overlay_only_when_asked` | not needed: the same for the scaling. The overlay is made only when asked, since `overlay` is a function |
| `test_each_system_has_its_opener_and_any_other_none` | **Partly**: `leafpeek/src/computer.rs` names Windows' own when it is built, and `here.rs` tests that one. No test asks `computer.rs` |

## tests/test_platform_here.py

| Python | Rust |
|---|---|
| `test_here_names_mac_and_windows_and_nothing_else` | `kinds.rs`, `only_mac_and_windows_have_a_name_in_collection_tasks` |
| `test_here_asks_the_operating_system_when_not_told` | the same: it is known when the program is built |

## tests/test_ports.py

| Python | Rust |
|---|---|
| `test_a_port_from_0_to_65535_is_in_range` | not needed: the type `u16` holds just these numbers (`checked` in `leafpeek/src/ports.rs`) |
| `test_a_port_out_of_range_is_one_line_naming_it_and_the_default` | the commands book: "run at port 70000", "run at port -1" and the same for other commands |
| `test_a_port_in_use_suggests_the_next_one_up` | `leafpeek/src/ports.rs`, `a_port_in_use_suggests_one_that_exists` |
| `test_a_port_in_use_at_65535_suggests_the_one_below_never_65536` | the same |

## tests/test_port_in_use.py

Only what runs on Windows. The rest is in `tests-server.md`.

| Python | Rust |
|---|---|
| `test_a_port_that_is_only_closing_is_used_again_at_once` | `here.rs`, `a_port_is_taken_by_one_program_alone`; `server/tests/pages.rs`, `it_answers_from_start_to_stop_and_gives_the_port_back` |
| `test_what_counts_as_served` | `link/src/port.rs`, the same name |
| `test_no_connection_is_tried_where_it_says_nothing` | `port.rs` in `link`: `a_served_port_is_not_looked_for_where_that_says_nothing`, with a made-up system |

## tests/test_web_page.py

Only what concerns Windows. The rest is in `tests-server.md`.

| Python | Rust |
|---|---|
| `test_a_second_server_on_the_same_port_is_refused` | `here.rs`, `a_port_is_taken_by_one_program_alone`; `leafpeek/tests/share.rs`, `what_cannot_start_is_one_line`, through the program's own way of taking a port |
| `test_a_port_another_program_listens_on_is_refused` | `here.rs`, `a_port_is_taken_by_one_program_alone`; `leafpeek/tests/run.rs`, `a_port_in_use_stops_it_before_anything_is_written` |
| `test_only_windows_keeps_a_port_to_itself` | which way is taken is settled when it is built: `link/src/port.rs` has none for Windows, and `leafpeek/src/ports.rs` has the one of `here.rs` |
| `test_every_leafpeek_server_keeps_its_port_to_itself` | `run.rs` and `share.rs`, as above, for the page and the share; every server takes its port through the trait `Ports` |
| `test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served` | the server's book, `page` |

## tests/test_held_files.py

Only what concerns Windows. The rest is in `tests-host-plugins.md`.

| Python | Rust |
|---|---|
| `test_what_a_refusal_means_where_the_system_tells` | not Windows: it is asked as on a Mac |
| `test_windows_is_asked_after_the_last_try_only` | `host/tests/held.rs`, `a_file_that_the_player_may_not_read_is_told_after_the_last_try`, with a file that Windows itself forbids; `host/tests/as_on_windows.rs`, made up |
| `test_a_file_that_the_player_may_not_read_is_treated_the_same_everywhere` | the host's book and `as_on_windows.rs`, made up, and `host/tests/held.rs` with a file that Windows itself forbids |
| `test_a_file_that_windows_really_holds` | `host/tests/held.rs`, `a_held_file_is_tried_again_and_then_said_to_be_held`, `a_file_given_back_between_two_tries_is_read` |
| `test_a_change_while_windows_holds_the_file` | `host/tests/held.rs`, `held_at_the_start_the_file_stays_and_counts_once_it_is_free`, `held_while_leafpeek_runs_a_change_waits_and_is_written_at_the_end`; an edit under way: the host's book, `file` |

## tests/test_overlay_layout.py

Only the two that use Windows' canvas. The rest is in `tests-overlay.md`.

| Python | Rust |
|---|---|
| `test_the_widths_hold_with_the_windows_canvas_s_real_measure` | **Partly**: book, `text_widths`: GDI gives Python's widths for the texts there; the layout: the overlay's book. Rust's layout with GDI's widths, card by card, is not checked |
| `test_the_widths_hold_with_the_windows_canvas_s_measure_on_fake_gdi` | not needed: it uses a stand-in for GDI; the layout with a made-up measure is in the overlay's book |

## tests/test_debugger_unread.py

Only the one that measures with Windows' font.

| Python | Rust |
|---|---|
| `test_the_width_counted_on_is_enough_for_windows_font` | not needed: it compares Windows' font with the table of widths, which Rust shares (`tests-small-plugins.md`) |
