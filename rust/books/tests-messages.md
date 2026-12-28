# The Python tests of the gain messages, the minimap and the letters of names

Where each test function of this part is covered. "Book" means cases of `messages.jsonl` that carry the test's name: `tools/answers_messages.py` runs the tests and notes what they ask the readers. The number after "of its" is how many different questions the test asked when every one was compared once (`answers_messages.py all`, 43,000 without a difference); a question that an earlier test asked too is counted there. "Odd cases" are pictures made from numbers and changed near the limits (`answers_messages.py odd`): 290,000 were compared once, and those that notice a planted fault are in the book. The cases "edge" are pairs of pictures on both sides of a limit (`answers_messages.py edges`): 7,400 were compared once.

A review on 2026-12-27 compared another 85,000 made by chance without a difference, and made 43 cases for limits and rules that had none (`tools/answers_messages_limits.py`). These can still be
moved or left out unnoticed, and may matter: FOR_ANOTHER (0.8) in `gain_messages.rs`; the limit of 64 readings in `minimap.rs` and `minimap/title_font.rs`; `letter_gaps.contains` in
`minimap/title_font.rs`; `!browser` and `shown.is_none()` in `frame.rs`.

## tests/test_gain_messages.py

| Test | Where |
|---|---|
| `test_a_fresh_message_is_read_on_any_background` | Book: 6 of its 45 questions |
| `test_a_faded_number_is_never_read_wrongly` | Book: 4 of its 357 questions |
| `test_an_item_line_whose_last_bracket_is_on_something_bright_is_read` | Book: 2 of its 2 questions |
| `test_lines_are_listed_newest_first` | Book: 2 of its 4 questions |
| `test_nothing_is_read_where_there_is_no_message` | Book: the same lines, which other tests of this file ask too |
| `test_the_messages_need_the_status_bar` | `locate` asks `status_bar::badge`, whose answers the trial's book has; Book: 1 of its 1 questions |
| `test_a_3_that_the_background_nearly_makes_an_8_is_not_guessed` | Book: 1 of its 1 questions |
| `test_the_messages_are_found_in_a_picture_with_black_bars` | f:gains, whole pictures with black bars; f:gains_place; Book: 1 of its 1 questions |
| `test_a_black_bar_at_the_bottom_is_not_a_doubled_interface` | The trial's book (the status bar and the size) |
| `test_a_fresh_line_of_another_kind_is_told_as_unread` | Book: 2 of its 6 questions |
| `test_a_fresh_line_is_read_or_told_as_unread_and_a_faded_or_absent_one_is_neither` | Book: 4 of its 10 questions |
| `test_a_name_whose_l_could_be_a_capital_i_is_read_as_the_table_has_it` | Book: 4 of its 8 questions |
| `test_a_name_the_table_has_with_either_letter_is_not_read` | Rust: `names.rs`, `of_two_known_readings_neither_is_taken` |
| `test_a_name_not_in_the_table_keeps_the_usual_guess_so_it_is_told_as_unknown` | Book: 1 of its 1 questions |
| `test_an_item_line_cut_off_at_a_word_space_by_the_area_s_edge_is_not_read` | Book: 2 of its 5 questions |
| `test_an_item_line_is_read_only_with_8_empty_columns_before_it_in_the_area` | Book: 5 of its 5 questions |
| `test_a_message_in_a_browser_s_picture_is_read` | Book: 4 of its 87 questions |
| `test_the_same_messages_off_the_colour_blocks_are_read_right_or_not_at_all` | Book: 4 of its 159 questions |
| `test_a_faded_number_in_a_browser_s_picture_is_never_read_wrongly` | Book: 6 of its 1431 questions |
| `test_a_3_that_the_background_nearly_makes_an_8_is_not_guessed_in_a_browser_s_picture` | Book: 3 of its 4 questions |
| `test_outside_a_browser_ink_is_still_the_exact_colour` | f:gain_line, exact lines with a pixel at each limit of the colour: the cases "odd" and "edge" |
| `test_a_fresh_line_of_another_kind_in_a_browser_s_picture_is_told_as_unread` | Book: 6 of its 36 questions |
| `test_an_item_in_a_browser_s_picture_is_read_by_drawing_its_name` | Book: 4 of its 15 questions |
| `test_an_item_s_count_hidden_by_something_bright_is_not_read` | Book: 2 of its 2 questions |
| `test_every_count_from_1_to_999_is_read_on_dark_ground` | Book: 4 of its 2000 questions |
| `test_a_count_that_bright_ground_takes_most_of_the_way_to_another_is_not_read_as_it` | Book: 2 of its 4 questions |
| `test_counts_on_other_ground_are_read_and_never_wrongly` | Book: 2 of its 1350 questions |
| `test_a_count_over_999_is_not_read` | Book: 2 of its 2 questions |
| `test_a_count_between_two_counts_is_not_read` | Book: 2 of its 3 questions |
| `test_a_name_the_table_lacks_is_not_read_in_a_browser_s_picture` | Book: 1 of its 1 questions |
| `test_a_name_that_ends_another_is_read_as_the_one_shown` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_a_longer_name_whose_beginning_is_hidden_does_not_give_the_shorter_one` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_without_the_longer_name_the_same_picture_reads_the_shorter_one` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_a_name_whose_own_shortened_form_fits_as_well_is_read_whole` | Book: 2 of its 10 questions |
| `test_a_shortened_name_that_its_own_whole_name_fits_as_well_is_read_whole` | Book: 4 of its 4 questions |
| `test_a_name_whose_shortened_form_could_be_another_item_is_not_read` | Book: 2 of its 3 questions |
| `test_a_longer_name_hidden_before_any_form_that_fits_leaves_the_line_unread` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_without_that_longer_name_the_same_picture_is_read` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_letters_on_pale_sky_do_not_fit_a_name_with_more_ink_where_they_cast_no_shadow` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_a_name_with_less_ink_does_not_fit_letters_with_more` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_a_yellow_amount_over_pale_sky_is_read` | Book: 2 of its 3 questions |
| `test_a_yellow_amount_over_pale_sky_off_the_colour_blocks_is_read_right_or_not_at_all` | Book: 4 of its 9 questions |
| `test_every_name_in_the_table_is_read_as_itself_or_not_at_all` | Book: 5 of its 5188 questions |
| `test_a_name_shortened_by_up_to_three_letters_is_never_read_as_another_item` | Book: 4 of its 6580 questions |
| `test_star_word_bubble_ring_raises_no_error` | Book: 1 of its 1 questions |
| `test_two_names_that_are_drawn_alike_are_not_read` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_the_same_picture_given_again_through_the_engine_tells_each_message_once` | The engine and the helper `gains`, another part; its lines are in the book; Book: 2 of its 2 questions |
| `test_all_phrases_asked_at_once_give_the_same_difference_as_one_by_one` | Not needed: Rust adds up one by one and has no quick search before it |
| `test_the_exact_check_decides_whatever_the_quick_one_lets_through` | Not needed, for the same reason; the limit itself: odd cases |

## tests/test_gain_checks.py

| Test | Where |
|---|---|
| `test_a_letter_or_digit_made_by_light_is_not_read` | Book: 6 of its 19 questions |
| `test_a_name_whose_beginning_is_lost_is_not_read_as_a_shorter_one` | Book: 6 of its 18 questions |
| `test_a_name_whose_beginning_is_under_a_see_through_window_is_not_read_as_a_shorter_one` | Book: 8 of its 1314 questions |
| `test_a_short_name_beside_a_window_is_read` | Book: 2 of its 12 questions |
| `test_a_faded_name_under_a_darker_window_is_not_read_as_a_shorter_one` | Book: 2 of its 6 questions |
| `test_a_lost_beginning_is_found_when_a_part_of_it_shows_nothing` | Book: 2 of its 6 questions |
| `test_a_short_name_is_read_beside_ground_with_a_pattern` | Book: 2 of its 12 questions |
| `test_a_shortened_name_narrower_than_the_game_cuts_it_is_not_read` | Book: 8 of its 16 questions |
| `test_a_name_is_read_though_a_longer_one_that_ends_with_it_is_wider_than_the_area` | Book: 3 of its 3 questions |
| `test_a_right_name_passes_the_checks` | Book: 4 of its 37 questions |
| `test_a_name_the_table_lacks_is_still_read_so_it_can_be_told` | Book: 3 of its 3 questions |
| `test_names_that_end_a_longer_one_are_read_on_dark_ground` | Book: 4 of its 47 questions |
| `test_a_message_that_one_picture_misreads_is_told_once_by_the_next` | The helper `gains`, another part; its lines are in the book; Book: 6 of its 8 questions |

## tests/test_gain_digits.py

| Test | Where |
|---|---|
| `test_an_8_whose_colour_is_partly_lost_is_not_read_as_a_3` | Book: 4 of its 60 questions |
| `test_85_mesos_before_something_brown_is_not_read_as_35_at_normal_size` | Book: 4 of its 6 questions |
| `test_numbers_with_digits_that_look_alike_are_still_read` | Book: 4 of its 332 questions |
| `test_a_3_beside_something_bright_that_casts_no_shadow_is_still_read` | Book: 4 of its 15 questions |

## tests/test_gain_lit_letters.py

| Test | Where |
|---|---|
| `test_the_letters_that_light_can_change_are_worked_out_from_the_font` | Rust: `names.rs`, `light_can_make_these_letters_from_others` |
| `test_another_font_has_other_letters_that_light_can_change` | Rust: `picture/src/glyphs.rs`, `a_bright_ground_can_make_a_smaller_letter_look_like_a_larger` |
| `test_a_letter_changed_by_light_is_put_right` | Book: 4 of its 11 questions |
| `test_an_i_lit_up_into_a_j_s_shape_gives_no_other_name_on_windows` | Book: 2 of its 2 questions |
| `test_a_letter_with_its_shadow_is_kept_so_an_item_the_table_lacks_is_told_as_unknown` | Book: 2 of its 4 questions |
| `test_a_name_that_fits_no_item_is_kept` | Book: 2 of its 2 questions |
| `test_a_name_that_fits_two_items_is_kept` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_a_name_the_table_has_is_never_changed` | Made table of names, which Rust cannot be given. The rule itself: odd cases of the real table |
| `test_more_than_three_added_pixels_are_not_explained_away` | Book: 4 of its 6 questions |
| `test_the_two_recorded_lines_are_read_right` | The owner's recordings: `answers_messages.py kept`, compared by counts |

## tests/test_gain_second_try.py

| Test | Where |
|---|---|
| `test_an_item_over_pale_ground_is_read_with_its_own_strength` | Book: 6 of its 285 questions |
| `test_recorded_lines_over_pale_ground` | Compared once: 6 questions, whose pictures are too large for the book |
| `test_a_name_that_ends_a_longer_one_is_never_read_by_the_second_try` | Book: 4 of its 11 questions |
| `test_a_window_over_a_name_s_beginning_gives_no_other_name` | Book: 4 of its 508 questions |
| `test_a_name_the_table_lacks_is_not_read_as_one_it_resembles` | Book: 2 of its 6 questions |
| `test_one_missing_pixel_of_ink_or_one_too_many_leaves_the_line_unread` | Book: 4 of its 6 questions |
| `test_a_digit_made_by_light_is_not_read_by_the_second_try` | Book: 4 of its 4 questions |
| `test_a_line_fainter_than_the_first_try_takes_is_not_read` | Book: 2 of its 2 questions |
| `test_the_second_try_is_only_for_lines_the_first_cannot_take_apart` | Not needed: the way of working. The lines it reads are in the book |
| `test_the_second_try_draws_nothing_where_no_message_is` | Not needed: the way of working. Its grounds are in the book |
| `test_the_names_of_a_category_are_listed_without_drawing_them` | Not needed: `shown_names` in `gain_messages/drawn.rs` draws nothing |
| `test_a_listed_name_begins_where_its_drawing_does` | f:gain_line, lines of items in a browser's pictures: a name with another beginning would not be found |

## tests/test_names_font.py

| Test | Where |
|---|---|
| `test_the_gaps_around_v_and_j_are_the_game_s` | Rust: `names.rs`, `the_gaps_around_some_letters_are_the_game_s` |
| `test_texts_with_v_and_j_read_back` | Rust: `names.rs`, the same test |
| `test_a_j_drawn_a_column_off_is_not_read` | Rust: `picture/src/glyphs.rs`, `a_text_reads_back_and_a_wrong_start_or_pixel_gives_none` |
| `test_the_measured_spacing_is_the_font_s` | Rust: `names.rs`, `the_ends_of_letters_are_the_game_s` |
| `test_the_end_spacings_confirmed_by_the_game` | Rust: `names.rs`, `the_ends_of_letters_are_the_game_s` |
| `test_the_gaps_after_a_1_are_the_game_s` | Rust: `names.rs`, `the_gaps_around_some_letters_are_the_game_s` |

## tests/test_minimap.py

| Test | Where |
|---|---|
| `test_every_title_on_the_bar_reads_back` | Book: 2 of its 375 questions |
| `test_every_title_the_full_letters_cover_reads_back` | Book: 2 of its 370 questions |
| `test_titles_read_back_when_every_gap_is_one_that_letters_and_words_share` | Made gaps, and a time. Titles with other gaps than the game's: odd cases |
| `test_the_full_title_reads_on_any_panel` | Book: 2 of its 3 questions |
| `test_a_shared_title_gives_its_maps` | Book: the same picture, among the cases of `test_every_title_on_the_bar_reads_back`, which was compared whole |
| `test_states_and_reasons` | Book: 5 of its 5 questions |
| `test_a_covered_end_gives_no_map` | Book: 2 of its 8 questions |
| `test_a_covered_beginning_gives_no_map` | Book: 2 of its 16 questions |
| `test_a_title_reads_beside_an_icon_with_white_on_its_dark_edge` | Book: 2 of its 3 questions |
| `test_the_title_of_a_map_without_an_icon_reads` | Compared once: 1 questions, whose pictures are too large for the book |
| `test_every_title_reads_without_an_icon_too` | Book: 2 of its 370 questions |
| `test_a_box_over_the_beginning_of_a_title_without_an_icon_gives_no_map` | Book: 2 of its 6298 questions |
| `test_a_covered_icon_is_not_a_map_without_one` | Book: 3 of its 6 questions |
| `test_a_title_without_an_icon_needs_the_whole_border_and_a_bare_panel_after_it` | Compared once: 3 questions, whose pictures are too large for the book |
| `test_the_titles_of_kerning_city_s_party_quest_read` | Book: 1 of its 1 questions |
| `test_a_box_of_any_height_over_the_beginning_never_leaves_a_shorter_title` | Book: 2 of its 4561 questions |
| `test_a_hidden_i_after_a_v_gives_no_map` | Book: 2 of its 9 questions |
| `test_no_name_with_letters_hidden_inside_it_reads_as_another` | Asks the letters without a picture. Rust reads with the same letters and gaps, as every title shows |
| `test_a_measured_pair_is_read_up_to_its_gap_and_no_wider` | Rust: `minimap/title_font.rs`, `a_pair_is_read_up_to_its_gap_and_no_wider` |
| `test_a_pair_never_measured_is_held_to_the_gap_the_others_settle` | Rust: `minimap/title_font.rs`, `a_pair_is_read_up_to_its_gap_and_no_wider` |
| `test_gaps_between_words_settle_pairs_only_when_they_settle_the_space` | Rust: `minimap/title_font.rs`, the test of the same name |
| `test_the_mac_s_measured_gaps_settle_v_before_i` | The titles with "VI" in the book |
| `test_recordings` | The owner's recordings: `answers_messages.py kept`, compared by counts |
| `test_speed` | A time; Rust's own are measured with `leafpeek-dev time` |
| `test_letters_that_could_be_two_titles_give_none` | Rust: `minimap.rs`, `letters_that_could_be_two_titles_give_none` |
| `test_no_street_ends_with_another` | Rust: `minimap.rs`, `no_street_begins_or_ends_with_another` |
| `test_too_many_readings_give_none` | Rust: `minimap/title_font.rs`, `more_than_64_readings_are_none` |
| `test_too_many_readings_on_the_bar_give_none` | Not written again: it puts another font in place of the true one, which never gives so many |
| `test_a_street_with_a_space_before_the_colon_is_read` | Book: 2 of its 3 questions |
| `test_no_street_is_another_followed_by_more_words` | Rust: `minimap.rs`, `no_street_begins_or_ends_with_another`, which asks more |
| `test_the_gap_before_the_bar_s_colon_may_vary` | Book: 2 of its 4 questions |
| `test_a_gap_before_the_colon_wider_than_any_seen_is_not_read` | Book: 1 of its 1 questions |
| `test_no_street_begins_with_another` | Rust: `minimap.rs`, `no_street_begins_or_ends_with_another` |
| `test_an_entry_of_two_characters_reads_its_titles` | Rust: `minimap/title_font.rs`, `two_letters_that_touch_are_read_only_as_themselves` |
| `test_a_title_with_a_touching_pair_reads_on_the_full_minimap` | Rust: `minimap/title_font.rs`, `two_letters_that_touch_are_read_only_as_themselves`; titles with Windows' letters in the book |
| `test_a_touching_pair_and_its_two_letters_apart_each_read_only_as_themselves` | Rust: `minimap/title_font.rs`, `two_letters_that_touch_are_read_only_as_themselves` |
| `test_a_pair_s_letters_are_compared_through_alike` | Rust: `minimap/title_font.rs`, `two_letters_that_touch_are_read_only_as_themselves` |
| `test_the_minimap_s_edge_is_the_world_button_s_x_plus_40` | Book: `minimap_edge` in every case of f:minimap |
| `test_an_announcement_hides_neither_the_map_nor_the_minimap_s_edge` | Book: 1 of its 1 questions |
| `test_under_an_announcement_the_bar_s_name_is_not_read_but_its_edge_is` | Book: 1 of its 1 questions |
| `test_under_an_announcement_the_compact_minimap_has_no_name` | Book: 1 of its 1 questions |
| `test_a_whole_picture_at_half_its_brightness_gives_no_map` | Book: 1 of its 1 questions |
| `test_buttons_of_which_only_one_is_dark_give_no_map` | Book: 1 of its 1 questions |
| `test_the_map_in_every_bright_picture_of_the_change_of_channel` | The owner's recordings: `answers_messages.py kept`, compared by counts |
| `test_the_pointer_s_hand_on_the_title_never_makes_another_name` | Book: 6 of its 2134 questions |

## tests/test_minimap_bottom.py

| Test | Where |
|---|---|
| `test_each_piece_holds_one_button_and_its_state` | The same pieces in the book, by what is read of them |
| `test_the_lower_edge_is_the_first_row_below_the_minimap` | Book: 2 of its 6 questions |
| `test_the_pointer_on_a_button_hides_no_edge` | Book: 4 of its 910 questions |
| `test_with_the_state_not_known_one_changed_pixel_of_the_frame_still_gives_no_edge` | Book: 2 of its 1177 questions |
| `test_one_changed_pixel_of_the_right_border_gives_no_edge` | Book: 2 of its 862 questions |
| `test_one_changed_pixel_of_the_corner_gives_no_edge_unless_it_lies_outside_the_curve` | Book: 2 of its 270 questions |
| `test_a_cover_over_the_lower_line_left_of_the_corner_changes_nothing` | Book: 1 of its 3 questions |
| `test_a_picture_that_ends_above_the_corner_s_last_row_gives_no_edge` | Book: 4 of its 15 questions |
| `test_a_browser_s_pixels_may_be_off_by_16_and_no_more` | Compared once: 8 questions, whose pictures are too large for the book |
| `test_an_announcement_across_the_top_hides_no_edge` | Book: 3 of its 8 questions |
| `test_under_an_announcement_a_changed_pixel_of_the_border_still_gives_no_edge` | Book: 2 of its 431 questions |
| `test_a_whole_picture_at_half_its_brightness_gives_no_edge` | Book: 1 of its 3 questions |
| `test_a_map_read_with_no_sure_edge_leaves_the_area_s_reason_empty` | Book: titles without a frame, whose `minimap_bottom` has neither a value nor a reason |
| `test_with_no_button_the_reason_is_not_open` | Book: the cases of f:minimap without a button |
| `test_the_reader_s_area_stays_at_most_560_by_66` | The area is `AreaSpec` in `minimap.rs`; a wider one would change the edges in the book |
| `test_a_reader_given_an_area_alone_has_no_edge` | Not needed: a Rust reader always has the whole picture, by its type |

## tests/test_minimap_browser.py

| Test | Where |
|---|---|
| `test_chrome_s_own_pictures_read` | Book: 2 of its 8 questions |
| `test_a_captured_title_reads_as_either_system_sends_it` | Book: 1 of its 54 questions |
| `test_a_title_beside_an_icon_with_white_on_its_dark_edge_reads` | Compared once: 40 questions, whose pictures are too large for the book |
| `test_a_covered_title_beside_that_icon_is_whole_or_not_given` | Compared once: 1032 questions, whose pictures are too large for the book |
| `test_the_title_of_a_map_without_an_icon_reads` | Compared once: 40 questions, whose pictures are too large for the book |
| `test_a_covered_title_without_an_icon_is_whole_or_not_given` | Compared once: 1968 questions, whose pictures are too large for the book |
| `test_every_title_on_the_bar_reads_as_itself` | Compared once: 375 questions, whose pictures are too large for the book |
| `test_every_full_title_the_letters_cover_reads_as_itself` | Compared once: 370 questions, whose pictures are too large for the book |
| `test_the_compact_minimap_has_no_name_but_an_edge` | Compared once: 8 questions, whose pictures are too large for the book |
| `test_a_button_of_another_colour_gives_no_map` | Compared once: 64 questions, whose pictures are too large for the book |
| `test_at_normal_size_nothing_is_read` | Compared once: 2 questions, whose pictures are too large for the book |
| `test_the_search_allows_each_channel_what_it_is_given` | The trial's `functions.jsonl`, f:near; odd cases in a browser's colours |
| `test_the_own_capture_never_uses_near_colours` | Not needed: the way of working. Its pictures are in the book; Book: 1 of its 1 questions |
| `test_a_title_under_the_pointer_s_hand_is_whole_or_not_given` | Compared once: 432 questions, whose pictures are too large for the book |
| `test_a_covered_end_never_leaves_a_shorter_title` | Compared once: 624 questions, whose pictures are too large for the book |
| `test_a_covered_beginning_never_leaves_a_shorter_title` | Compared once: 224 questions, whose pictures are too large for the book |
| `test_a_hidden_stroke_inside_a_name_gives_no_map` | Compared once: 24 questions, whose pictures are too large for the book |
| `test_a_cover_over_the_icon_gives_no_map` | Compared once: 24 questions, whose pictures are too large for the book |
| `test_without_soft_edges_the_readings_are_the_own_capture_s` | f:minimap, a browser's titles |
| `test_a_soft_pixel_may_be_ink_or_not_but_sure_ink_must_be_a_letter_s` | Rust: `minimap/title_font.rs`, the test of the same name |
| `test_sure_ink_between_two_letters_is_never_passed_over` | f:minimap, the covers in a browser's pictures and the odd cases |
| `test_a_letter_under_a_cover_as_bright_as_a_soft_edge_is_not_guessed` | f:minimap, the covers in a browser's pictures and the odd cases |
| `test_only_the_panel_may_show_before_a_line_and_after_its_shadow` | f:minimap, odd cases |
| `test_too_many_readings_give_none` | Rust: `minimap/title_font.rs`, `more_than_64_readings_are_none`; both searches share the count |
| `test_the_owner_s_browser_pictures` | The owner's recordings: `answers_messages.py kept`, compared by counts |
