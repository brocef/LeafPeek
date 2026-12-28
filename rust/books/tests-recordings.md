# The Python tests of recordings, clips, labels, guides and pictures sent as differences

Where each test function of this part is covered. "book" is followed by cases of `recordings.jsonl.gz` (`tools/answers_recordings.py`), whose names there begin with "folder: ", "clips: " or "parts: "; "guides" by cases of `guides.jsonl` (`tools/answers_guides.py`). The Rust files are in `rust/frames/tests/`. "Host", "Commands" and "Engine" mean that the test belongs to the list of that part.

Whole files of other parts: `tests/test_parts_state.py`, `tests/test_parts_reading.py` and `tests/test_parts_engine.py` (the engine and the readers, which are given `Parts`), `tests/test_label_window.py`, `tests/test_collect.py`, `tests/test_record_and_doctor.py` and `tests/test_capture_names.py` (commands). `test_a_picture_that_was_sent_small_is_recognised` of `tests/test_cash_shop.py` is `sent_small.rs`.

## tests/test_recording.py

| Test | Where |
|---|---|
| `test_the_leafpeek_folder_comes_from_the_environment_or_the_home_folder` | book: "the data folder: without LEAFPEEK_DATA, and with ~ in it" |
| `test_the_data_folder_can_be_moved_by_the_core_s_setting` | book: "the data folder: a folder of its own" |
| `test_without_a_usable_data_folder_everything_is_in_the_leafpeek_folder` | book: "the data folder: a folder that cannot be", "the data folder: settings that are broken", "the data folder: nothing in it" |
| `test_entries_come_back_in_order_with_their_fields` | book: "a recording is written and read" |
| `test_png_pixels_equal_the_frame_exactly` | book: "a recording is written and read", "pictures of other sizes" |
| `test_a_cut_off_last_line_is_ignored` | book: "read: an unfinished last line" |
| `test_a_broken_line_before_the_end_is_an_error` | book: "read: a broken line in the middle" |
| `test_an_existing_recording_is_never_overwritten` | book: "a folder that is there already" |
| `test_every_line_is_written_before_the_writer_closes` | book: "a recording is written and read" (the files after each step) |
| `test_a_close_whose_flush_fails_still_closes_the_file` | Not needed: `close` takes the writer, and Rust closes its file whatever happens |
| `test_a_header_that_cannot_be_written_closes_the_file` | Not needed: Rust closes the file with the writer that was not made |
| `test_a_writer_fills_a_folder_its_caller_made` | book: "a folder that was made for it" |
| `test_a_made_folder_must_exist_and_be_empty` | book: "a folder that was made for it" |

## tests/test_replay.py

| Test | Where |
|---|---|
| `test_replay_returns_every_entry_in_the_recorded_order` | book: "replay: a window that is found, lost and found again", "a recording is written and read" |
| `test_replay_works_as_a_window_finder_and_frame_source` | book: "replay: a window that is found, lost and found again"; `replay.rs`: `a_paced_replay_waits_for_each_entry_s_time_from_the_first_on` |
| `test_replay_accepts_frames_stored_as_crops` | book: "replay: crops onto black" |
| `test_recording_info_summarises_a_recording` | Commands: the command `leafpeek recording`, in their book |
| `test_info_shows_each_attempt_of_a_redone_step_and_counts_labelled_frames_once` | Commands: the command `leafpeek recording`, in their book |
| `test_recording_info_reads_a_header_that_names_maplesyrup` | Commands: the command `leafpeek recording`, in their book |
| `test_recording_info_reads_a_part_cut_from_a_maplesyrup_recording` | Commands: the command `leafpeek recording`, in their book |
| `test_recording_info_says_unknown_for_a_header_without_program_created_or_platform` | Commands: the command `leafpeek recording`, in their book |
| `test_recording_info_names_leafpeek_as_before` | Commands: the command `leafpeek recording`, in their book |

## tests/test_cutting.py

| Test | Where |
|---|---|
| `test_a_part_is_whole_without_the_recording_it_came_from` | book: "cut: the source is deleted, and the part keeps its pictures" |
| `test_pictures_take_no_extra_space` | book: "cut: the source is deleted, and the part keeps its pictures", "listing: pictures with two names count nowhere" |
| `test_nothing_is_replaced_and_an_empty_part_is_refused` | book: "cut: a target that is there", "cut: nothing in it" |
| `test_categories_are_listed_and_can_change` | book: "describe", "listing: many kinds" |
| `test_the_moments_of_a_recording` | Commands: the command `leafpeek recording`, in their book |
| `test_a_level_up_with_a_level_not_known_shows_a_question_mark` | Commands: the command `leafpeek recording`, in their book |
| `test_a_recording_can_be_described_while_it_is_being_written` | `labels.rs`: `a_draft_that_another_program_writes_meanwhile_stays` |
| `test_an_interrupted_cut_leaves_nothing_behind` | book: "cut: something left over from a cut that never ended", "cut: a picture that is missing"; `cutting.rs`: `what_broken_off_cuts_left_is_removed_and_what_a_cut_is_building_in_is_not` |
| `test_a_missing_picture_and_a_part_inside_the_recording_are_refused` | book: "cut: a picture that is missing"; the part inside the recording is refused as a folder that is there |
| `test_the_listed_size_is_what_deleting_frees` | book: "listing: pictures with two names count nowhere" |

## tests/test_clips.py

| Test | Where |
|---|---|
| `test_the_seconds_before_and_after_are_saved` | book: "the seconds before and after", "both edges belong to it" |
| `test_a_second_moment_lengthens_the_recording` | book: "a second moment makes it longer and keeps its name" |
| `test_stopping_early_keeps_what_there_is` | book: "LeafPeek is closed" |
| `test_an_automatic_recording_leaves_out_what_came_before_play` | book: "only pictures of play" |
| `test_an_automatic_recording_that_runs_on_into_a_login_ends_without_it` | book: "play that ends, with times without a picture" |
| `test_a_picture_goes_into_an_automatic_recording_only_once_it_was_read` | book: "only pictures of play" (the files after each picture) |
| `test_the_last_picture_is_asked_about_before_the_recording_ends` | book: "only pictures of play", "the input ends" |
| `test_an_automatic_recording_with_nothing_of_play_is_not_made` | book: "no picture of play at all" |
| `test_the_time_without_a_picture_is_in_an_automatic_recording` | book: "times without a picture", "play that ends, with times without a picture" |
| `test_an_automatic_recording_of_nothing_but_times_without_a_picture_is_made` | book: "only times without a picture" |
| `test_what_the_player_asks_for_holds_the_screens_before_play_too` | book: "a capture shows what is not play too", "a task's recording holds what is not play" |
| `test_everything_recorded_from_now_on_goes_on_with_a_moment_s_recording` | book: "until it is closed, asked for while a moment is written" |
| `test_a_replayed_login_is_not_in_an_automatic_recording` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice); the clips' side is book: "no picture of play at all" |
| `test_everything_can_be_recorded_until_the_end` | book: "until it is closed" |
| `test_a_level_that_cannot_be_read_is_noticed_once` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_recording_that_cannot_be_written_ends_and_says_so` | book: "the disk is full" |
| `test_reading_that_fails_for_five_seconds_is_noticed_once` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_missing_status_bar_is_a_failure_but_a_missing_picture_is_not` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_the_failures_of_one_moment_share_a_picture_and_soon_after_there_is_no_other` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_the_time_in_which_a_panel_is_closed_does_not_count` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_panel_that_is_never_open_for_long_gets_its_picture_too` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_panel_keeps_its_time_while_the_status_bar_is_away` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_panel_seen_closed_before_the_status_bar_goes_away_counts_as_closed_until_it_is_seen_again` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_without_a_picture_of_the_game_a_closed_panel_is_forgotten_too` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_panel_that_fails_each_time_it_is_open_gets_one_picture_until_it_reads` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_debug_picture_says_what_failed` | book: "debug pictures that are written" |
| `test_a_name_that_can_never_be_read_saves_no_pictures_however_often_the_status_bar_goes_away` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_capture_is_a_recording_of_the_newest_picture` | book: "a capture is the newest picture there is" |
| `test_a_capture_s_note_says_where_it_was_asked_for` | book: "a capture is the newest picture there is" |
| `test_what_a_capture_told_is_saving_saved_or_failed` | book: "a capture is the newest picture there is", "a capture while the disk is full" (`state`) |
| `test_captures_in_one_second_have_names_of_their_own` | book: "captures in the same second" |
| `test_with_no_picture_nothing_is_captured` | book: "no picture is young enough for a capture", "nothing to save before the first picture" |
| `test_a_capture_that_cannot_be_written_leaves_nothing_and_says_so` | book: "a capture while the disk is full" |
| `test_the_overlay_says_what_a_capture_did_for_five_seconds` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_capture_whose_header_cannot_be_written_leaves_nothing` | book: "a file where the recordings would be" |
| `test_a_failed_capture_does_not_speak_for_a_later_one_that_took_its_name` | Not needed: a capture is known by a number, which no other has (`Captured::number`), and not by its name |
| `test_an_area_picture_holds_only_that_area` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_the_message_area_is_saved_for_an_unknown_item_always_and_for_unread_lines_once_a_minute` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_what_is_saved_by_itself_follows_the_core_s_settings` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_no_debug_picture_is_asked_for_before_play` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_what_failed_before_the_window_s_first_status_bar_is_saved_once_it_shows_play` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_debug_picture_is_never_the_one_that_the_engine_has_not_read_yet` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_debug_picture_and_a_capture_saved_are_in_the_core_s_log_without_read_text` | `clips.rs`: `the_log_says_what_became_of_each_recording_and_capture`; the debug picture's line is the host's |
| `test_after_a_capture_the_newest_are_kept` | book: "a capture beyond the limit" |
| `test_the_capture_just_written_is_kept_when_others_are_named_later` | book: "a limit of one, and the clock was put back" |
| `test_a_part_cut_from_a_capture_still_plays_after_the_capture_is_deleted` | book: "cut: the source is deleted, and the part keeps its pictures" |
| `test_a_changed_value_deletes_nothing_until_the_next_capture` | book: "a capture beyond the limit"; the limit is asked for only after a capture |
| `test_a_capture_that_cannot_be_deleted_does_not_stop_the_next_or_change_what_the_overlay_says` | `clips.rs`: `a_capture_is_saved_though_an_old_one_cannot_be_deleted` |
| `test_an_error_escaping_the_limit_leaves_the_new_capture` | Not needed: every error of the limit is a value in Rust, and the capture is saved before it is asked |
| `test_a_failed_capture_deletes_nothing` | book: "a capture while the disk is full" |
| `test_a_clips_of_its_own_keeps_the_default` | Host: it hands the limit in |
| `test_after_a_debug_picture_the_newest_two_are_kept` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_the_debug_picture_just_saved_is_kept_when_others_are_named_later` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_changed_value_deletes_no_debug_picture_until_the_next` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_a_debug_picture_keeps_the_folder_it_was_asked_in` | Host: what decides about pictures and notices is in `diagnostics.py`, in the book of the server's part (watcher, notice) |
| `test_an_automatic_recording_keeps_the_folder_it_was_asked_in` | The folder is worked out in `Clips::save`, before the thread begins, and handed to it as a value |
| `test_a_task_capture_is_saved_where_it_is_asked_with_its_notes` | book: "a task's capture" |
| `test_a_task_capture_is_not_counted_by_the_screenshot_limit` | book: "a task's capture" |
| `test_a_task_capture_with_no_picture_is_refused_and_writes_nothing` | book: "nothing to save before the first picture", "no picture is young enough for a capture" |
| `test_a_task_recording_starts_with_the_newest_picture_and_ends_when_stopped` | book: "a task's recording is stopped" |
| `test_a_task_recording_ends_by_itself_after_its_longest_with_no_further_requests` | book: "a task's recording and its longest time" |
| `test_a_task_recording_is_refused_while_a_moment_is_saved` | book: "a task's recording while a moment is written" |
| `test_a_task_recording_is_refused_while_everything_is_recorded` | book: "until it is closed" |
| `test_a_task_recording_is_refused_while_another_task_records` | book: "a task's recording and its longest time" |
| `test_no_moment_is_recorded_while_a_task_recording_runs` | book: "a task's recording and its longest time" |
| `test_a_task_recording_that_cannot_be_written_tells_the_task_and_not_the_overlay` | book: "a task's recording and a full disk" |
| `test_after_a_task_recording_fails_moments_are_recorded_again` | `clips.rs`: `a_task_s_recording_that_fails_part_way_is_kept_and_the_log_names_its_folder` |
| `test_a_task_recording_that_fails_part_way_keeps_its_pictures_and_names_its_folder_in_the_log` | `clips.rs`: `a_task_s_recording_that_fails_part_way_is_kept_and_the_log_names_its_folder` |
| `test_a_task_capture_s_thread_is_noted_under_the_lock` | Not needed: in Rust the list can be reached only through the lock |
| `test_the_pictures_come_from_the_computer_of_the_input` | Host: `Clips::pictures_from` hands on what its source says |

## tests/test_keeping.py

| Test | Where |
|---|---|
| `test_the_oldest_unsorted_captures_beyond_the_limit_are_deleted` | book: "captures: 3 are kept" |
| `test_captures_of_the_same_second_go_by_their_number` | book: "captures: 3 are kept", "names" |
| `test_number_10_is_newer_than_number_9` | book: "captures: 9 are kept", "names" |
| `test_nothing_but_an_unsorted_capture_holding_only_its_picture_is_ever_deleted` | book: "captures: those that are the owner's, or are not captures" |
| `test_sorted_captures_are_not_counted` | book: "captures: those that are the owner's, or are not captures" |
| `test_a_capture_with_an_empty_category_is_counted` | book: "captures: those that are the owner's, or are not captures" |
| `test_no_recording_is_read_in_a_folder_whose_name_is_not_a_capture` | `counted_captures` looks at the names first; that nothing else is counted: book: "captures: those that are the owner's, or are not captures" |
| `test_a_name_with_digits_of_another_script_is_not_a_capture` | book: "names" |
| `test_symbolic_links_named_like_captures_are_neither_counted_nor_followed` | `links.rs`: `links_are_neither_counted_nor_followed_nor_changed` |
| `test_a_capture_holding_a_link_is_kept` | `links.rs`: `links_are_neither_counted_nor_followed_nor_changed` |
| `test_a_missing_folder_counts_nothing` | book: "captures: no folder" |
| `test_the_capture_just_written_is_never_deleted` | book: "captures: the one just made stays" |
| `test_the_picture_just_written_is_never_deleted` | book: "debug pictures: 2 are kept" |
| `test_at_most_10_captures_go_in_one_application` | book: "captures: only so many at once" |
| `test_at_most_10_debug_pictures_go_in_one_application` | book: "at the start all three"; the same function as for captures |
| `test_debug_pictures_of_both_name_shapes_are_counted_by_the_time_in_their_name` | book: "debug pictures: 5 are kept", "names" |
| `test_lone_files_and_other_files_are_never_counted_or_deleted` | book: "debug pictures: halves and strangers" |
| `test_an_older_shape_pair_is_counted` | book: "names", "debug pictures: 5 are kept" |
| `test_a_picture_is_deleted_png_first` | `keeping.rs`: `a_picture_s_large_file_goes_first` |
| `test_a_capture_is_under_its_dot_name_while_it_is_deleted` | `keeping.rs`: `a_capture_is_under_its_dot_name_while_it_is_deleted` |
| `test_a_capture_sorted_while_it_is_deleted_is_renamed_back` | `keeping.rs`: `a_capture_sorted_while_it_is_deleted_gets_its_name_back` |
| `test_a_sorted_capture_whose_rename_back_fails_is_left_whole` | `keeping.rs`: `a_sorted_capture_that_cannot_get_its_name_back_is_left_whole` |
| `test_leftovers_are_deleted_or_renamed_back` | book: "leftovers of deletions that did not end" |
| `test_leftovers_do_not_count_toward_the_10` | book: "at the start all three" |
| `test_a_capture_that_cannot_be_deleted_does_not_stop_the_next` | `keeping.rs`: `one_that_cannot_be_deleted_does_not_stop_the_next` |
| `test_a_debug_picture_that_cannot_be_deleted_does_not_stop_the_next` | `keeping.rs`: `one_that_cannot_be_deleted_does_not_stop_the_next` |
| `test_one_line_names_every_capture_deleted_and_nothing_is_said_when_nothing_is` | book: "captures: 3 are kept", "captures: 9 are kept" (`log`) |
| `test_at_start_applies_both_limits_and_survives_any_error` | book: "at the start all three"; `keeping.rs`: `an_error_in_one_limit_at_the_start_does_not_stop_the_other` |
| `test_at_start_with_no_folders_does_nothing` | `keeping.rs`: `an_error_in_one_limit_at_the_start_does_not_stop_the_other` |
| `test_a_value_that_is_not_a_whole_number_of_at_least_1_gives_the_default` | `keeping.rs`: `a_limit_that_is_no_whole_number_from_1_is_the_default` |
| `test_a_function_that_raises_gives_the_default` | Not needed: in Rust the function gives a number and cannot fail |
| `test_change_refuses_anything_but_its_three_changes` | `keeping.rs`: `only_the_three_changes_are_made`; an action of another name does not exist in Rust |
| `test_change_refuses_symbolic_links_and_leaves_their_targets` | `links.rs`: `links_are_neither_counted_nor_followed_nor_changed` |
| `test_change_does_not_rename_onto_an_existing_folder` | `keeping.rs`: `only_the_three_changes_are_made` |
| `test_change_makes_its_three_changes` | `keeping.rs`: `a_capture_is_under_its_dot_name_while_it_is_deleted`, `a_capture_sorted_while_it_is_deleted_gets_its_name_back`, `a_picture_s_large_file_goes_first` |
| `test_the_defaults_come_from_the_settings_declaration` | Host: it hands the defaults in |
| `test_captures_from_the_page_and_the_overlay_are_counted_together` | book: "captures: those that are the owner's, or are not captures" |
| `test_the_capture_notes_never_change` | book: "captures: 3 are kept", "a capture is the newest picture there is" |

## tests/test_labels.py

| Test | Where |
|---|---|
| `test_prefill_adds_display_settings_without_touching_existing_labels` | book: "labels: made, changed and checked" |
| `test_saving_one_label_keeps_a_draft_written_meanwhile` | `labels.rs`: `a_draft_that_another_program_writes_meanwhile_stays` |
| `test_only_the_check_action_sets_checked_by` | book: "labels: made, changed and checked" |
| `test_the_form_becomes_a_label_with_uncertain_and_covered_values_kept_apart` | book: "the label form" |
| `test_a_value_that_is_not_its_kind_is_refused_not_guessed` | book: "the label form", "form" |
| `test_saving_keeps_a_draft_written_by_another_process_and_its_drafter` | `labels.rs`: `a_draft_that_another_program_writes_meanwhile_stays` |
| `test_checking_needs_a_saved_label_and_only_the_check_action_sets_checked_by` | book: "the label form" |
| `test_next_unchecked_skips_frames_without_a_label` | book: "the label form" |

## tests/test_guide_and_sampling.py

| Test | Where |
|---|---|
| `test_the_example_guide_is_valid` | guides: "guides/example.yaml" |
| `test_a_bad_guide_gets_a_plain_message` | guides: "settings {ui_size: huge}" |
| `test_a_guide_needs_steps` | guides: "no steps" |
| `test_distinct_keeps_only_frames_whose_bottom_eighth_changed` | book: the nine cases "distinct: …" |
| `test_all_keeps_everything` | Not needed: `Sampler::All` has no other branch |

## tests/test_guides.py

| Test | Where |
|---|---|
| `test_each_guide_loads_and_lasts_at_most_ten_minutes` | guides: every file of `guides/` is a case, with its steps' lengths |
| `test_there_is_at_least_one_guide` | guides: every file of `guides/` is a case |

## tests/test_pictures.py

| Test | Where |
|---|---|
| `test_a_picture_under_a_folder_named_in_korean_and_accented_letters_is_read_back_equal` | book: "other letters in the names and the notes" |
| `test_the_suffix_chooses_the_format_and_none_means_png` | book: "pictures that are written". Rust writes PNG alone and refuses every other ending |
| `test_a_missing_an_empty_and_a_non_picture_file_read_as_none` | book: "pictures that are read" |
| `test_a_write_that_cannot_be_done_raises_os_error` | book: "pictures that are written" |

## tests/test_parts.py

| Test | Where |
|---|---|
| `test_a_message_sent_twice_that_changes_a_pixel_is_refused` | book: "a checksum that is wrong, and nothing is held then" |
| `test_a_message_after_one_that_was_lost_is_refused` | book: "a checksum that is wrong, and nothing is held then" |
| `test_a_message_that_builds_on_a_first_whole_that_was_lost_is_refused` | book: "a checksum that is wrong, and nothing is held then" |
| `test_a_message_that_builds_on_a_full_picture_that_was_lost_is_refused` | book: "a checksum that is wrong, and nothing is held then" |
| `test_a_message_that_changed_nothing_can_be_lost_or_repeated` | Follows from the checksum being that of the pixels alone: book: "a first whole, a difference and one more" |
| `test_the_checksum_is_that_of_the_blue_green_red_bytes_row_by_row` | book: "a first whole, a difference and one more" |
| `test_a_wrong_head_is_refused` | book: "heads of a difference that are wrong" |
| `test_a_right_head_is_read_and_its_strip_cut_off` | book: "heads that are right", "a strip at the end" |
| `test_a_wrong_head_of_a_full_size_picture_is_refused` | book: "heads of a full picture, right and wrong" |
| `test_the_number_of_a_full_size_picture_is_read_and_its_head_cut_off` | book: "heads of a full picture, right and wrong" |
| `test_a_nested_head_is_refused_on_a_thread_with_a_small_stack` | `parts.rs`: `a_deeply_nested_head_is_refused_on_a_thread_with_a_small_stack` |
| `test_before_any_full_picture_everything_is_refused` | book: "without a full picture, or a size of the interface" |
| `test_without_a_known_size_of_the_interface_everything_is_refused` | book: "without a full picture, or a size of the interface" |
| `test_a_start_that_does_not_fit_the_interface_s_size_is_refused` | book: "a start that does not fit the interface's size" |
| `test_another_start_or_exact_needs_a_first_whole` | book: "another start or exact than before" |
| `test_a_full_picture_of_a_doubled_interface_needs_a_first_whole` | book: "another start or exact than before" |
| `test_places_that_are_not_known_are_refused_and_so_are_places_nobody_asked_for` | book: "places that nobody knows" |
| `test_a_full_picture_that_was_refused_leaves_nothing_held` | book: "a checksum that is wrong, and nothing is held then" |
| `test_a_wrong_png_is_refused_before_it_is_decoded` | book: the cases "parts: a PNG: …" |
| `test_a_side_longer_than_the_decoder_takes_is_refused_before_it` | `parts.rs`: `a_side_longer_than_python_s_decoder_takes_is_refused` |
| `test_every_filter_a_row_can_have_is_taken` | book: "a PNG: every filter" |
| `test_a_damaged_png_writes_nothing_in_the_program_s_log` | Not needed: it holds OpenCV's messages, and Rust's decoder writes none |
| `test_an_error_of_the_decoder_is_a_refusal` | Not needed: an error of Rust's decoder is a value, which `pixels_of` turns into a refusal |
| `test_a_right_png_is_decoded_from_its_three_kinds_of_chunk_alone` | book: "a PNG: in pieces", "a PNG: with a text" |
| `test_a_png_with_four_channels_loses_only_the_opaque_one` | book: "four channels lose the last" |
| `test_the_longest_png_and_the_most_chunks_are_taken_and_one_more_is_not` | `parts.rs`: `the_longest_png_and_the_most_chunks_are_taken_and_one_more_is_not` |
| `test_a_png_that_hides_much_is_unpacked_only_as_far_as_its_size_needs` | `parts.rs`: `timing_a_picture_made_to_take_long_is_refused_soon` |
| `test_nothing_is_unpacked_after_the_stream_s_end` | book: "a PNG: bytes after the stream in a chunk of their own", "a PNG: a second stream" |
| `test_a_halved_picture_is_made_full_size_and_halves_back_to_itself` | book: the eight cases "parts: doubled from …" |
| `test_the_kit_s_way_of_averaging_is_the_engine_s` | Not needed: it compares two helpers of the tests |
| `test_differences_add_up_to_the_true_picture` | book: "a first whole, a difference and one more", "places, which may overlap; what is outside them is not looked at", "a difference at normal size builds on the full picture" |
| `test_what_a_part_says_outside_its_places_is_not_looked_at` | book: "places, which may overlap; what is outside them is not looked at" |
| `test_what_is_held_and_given_cannot_be_changed_from_outside` | Not needed: both are given as shared values, which Rust lets nobody change |
| `test_a_picture_too_small_to_halve_is_refused` | book: "a picture too small to halve" |
| `test_a_rebuilt_picture_passes_the_test_for_a_double` | Engine: what the engine or the readers make of a picture sent in parts, with `Parts` given |
| `test_every_other_pixel_is_what_numpy_s_steps_take` | Not needed: it holds a helper of OpenCV's |

## tests/test_parts_timing.py

| Test | Where |
|---|---|
| `test_the_dearest_picture_is_taken_in_time` | `parts.rs`: `timing_the_dearest_picture_is_taken_in_time`: 23 and 26 ms as built for players, where Python takes 26 and 27 |
| `test_a_part_costs_less_than_a_full_picture` | Engine: what the engine or the readers make of a picture sent in parts, with `Parts` given |
| `test_the_check_strip_is_compared_in_time` | Engine: what the engine or the readers make of a picture sent in parts, with `Parts` given |
| `test_a_picture_made_to_take_long_is_refused_in_time` | `parts.rs`: `timing_a_picture_made_to_take_long_is_refused_soon` |

## Small faults that nothing notices

`tools/rust_faults.py` plants 478 small faults in `rust/frames/src/`, of which the compiler refuses 44. The two books notice 310 of the rest, and the Rust tests in `rust/frames/tests/` were asked of the others by hand (the tool asks books alone). What is left, by the function it is in:

| Fault | Why it stays |
|---|---|
| `Inner::begin` counts by 2; the first numbers in `Clips::new` are 1 | The same: a number only has to differ from the others |
| `Clips::save`: `until.max(0.0)` with another small number | No clock reads less than 0, so the end is always later |
| `Clips::settle` and `wait_until_written`: another `PATIENCE` | The same: they wait again until the thread has ended |
| `Clips::close`: another `PATIENCE` | A test would have to wait ten seconds |
| `Recording::written`: `why.is_file()` left out | No other error comes from writing a recording today; it stands there so that a fault of the program never deletes one |
| `cut`: the target itself counted among its folders | A target that is there was refused before |
| `alone`: `is_file` left out, and 1 byte for a file that cannot be asked | What is no file has two names or no size; a file would have to vanish between two questions |
| `in_ascii`: `<=` for `<`, and `[1; 2]` | `Json::written` has written U+007F as its code before, and the two numbers are overwritten |
| `json` of the guides: a name one level less deep | Its value stands as deep, and is refused too |
| `header` of the captures: the header looked at too | It is always an object, and never a picture's entry |
| `check_data`: other first values, one byte of room more, none, or `ended` left out | The first values are overwritten; data that is too long or unfinished is refused in the same words by the last check |
| `side`: another limit than 1e15 | No screen has such a place |
| `load_pixels`: exactly `MOST_PIXELS` refused | A test would need 800 MB |
