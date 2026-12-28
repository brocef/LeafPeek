# The Python tests of the reader of descriptions

Where each test function of this part is covered. A function's name or a word such as `named` is that of cases in `descriptions.jsonl` (`tools/answers_descriptions.py`).

- "Drawn": the pictures that the test itself hands to the reader, up to 60 of each test function in each process, 8,237 in all, were gathered while the tests ran and compared outside the repository. All were equal.
- "By chance": pictures made by `tools/answers_descriptions.py many`, 24,000 in the last run, and 15,617 of all kinds for the planted faults. All were equal.
- "Names": every name of the tables, in both kinds of letters, as the game draws it and as both systems send it (`tools/answers_descriptions.py names`), 31,572 pictures. All were equal.
- "Kept": 2,065 pictures of the data folder (`tools/answers_descriptions.py kept`), of which 439 show a description that reads. All were equal; the book of them stays in that folder.

- "At a limit": colours and shares exactly at a limit, which chance does not meet (`at_limits`), added after the review. They are among the cases below by the names of their functions.

## tests/test_descriptions.py

| Test | Where |
|---|---|
| `test_a_requirement_s_digit_is_never_read_as_another` | Written again in Rust: `stats.rs`, `a_requirement_s_digit_is_never_a_part_of_another` |
| `test_the_search_for_a_box_without_its_dot_stays_quick_on_any_picture` | The answers: `line_boxes` in the book. The time limit is not needed: Rust goes over the picture once, whatever it shows |
| `test_recorded_equipment` | Kept |
| `test_recorded_gendered_items` | Kept |
| `test_every_recorded_description_has_a_name` | Kept |
| `test_the_worn_item_is_never_taken_for_the_one_under_the_mouse` | Kept |
| `test_a_recorded_description_with_its_dots_hidden_is_covered` | Kept |
| `test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description` | Kept |
| `test_a_description_moved_up_under_the_pointer_is_covered` | Kept |

Drawn: `test_a_name_is_read_over_any_scenery`, `test_a_maker_s_line_above_the_name_changes_nothing`, `test_a_name_ends_at_the_border_of_a_box_wider_than_usual`, `test_an_improved_item_and_the_worn_one`, `test_a_name_read_two_ways_is_checked_without_its_endings`, `test_the_gender_shown_picks_the_version`, `test_a_name_that_itself_ends_in_a_gender`, `test_a_covered_name_is_never_read_as_another`, `test_a_name_at_the_edge_of_the_picture`, `test_an_equipment_description_whose_dot_the_hand_covers_is_covered`, `test_the_same_description_in_full_view_is_read`, `test_a_line_without_the_rest_of_a_description_is_not_taken_for_one`, `test_nothing_is_read_from_a_box_found_without_its_dot`, `test_a_worn_item_is_never_read_for_a_moved_up_box_beside_it`, `test_lines_without_a_jobs_row_do_not_hide_a_moved_up_box`, `test_a_search_that_cannot_finish_within_its_bound_reads_nothing`, `test_the_name_line_comes_with_the_text_of_the_row_under_the_mouse`, `test_a_pointer_whose_row_depends_on_the_owner_s_line_gives_no_pairing`, `test_two_rows_of_the_same_item_give_it_whichever_the_mouse_is_on`, `test_a_reason_given_before_is_given_still`, `test_a_shortened_row_gives_its_text`, `test_a_row_the_pointer_covers_gives_nothing`, `test_no_dot_an_orange_name_or_a_box_at_the_frame_s_edge_give_nothing`, `test_a_box_pushed_against_the_right_edge_is_seen_by_its_real_ending`, `test_a_box_pushed_up_from_the_bottom_is_seen_though_the_game_leaves_rows_below_it`, `test_a_description_beside_another_whose_dot_is_covered_gives_nothing`, `test_a_worn_item_s_box_at_the_frame_s_edge_beside_the_box_gives_no_line`.

## tests/test_descriptions_browser.py

| Test | Where |
|---|---|
| `test_pictures_without_a_description_are_not_open` | By chance: about one picture in seven has no description |
| `test_even_areas_are_ruled_out_before_anything_is_looked_at_closely` | Not needed: it holds a way of working that Rust does not have. The answers: `dots` |
| `test_both_values_say_it_and_nothing_else_of_them_changes` | By chance and `pointed`: both values are compared whole |
| `test_the_line_kept_for_learning_letters_has_no_border_in_it` | By chance: `why_no_line` gives the line's ink |
| `test_an_ink_s_limits_in_brightness_and_in_colour` | `in_inks`; the limits themselves: `constant` |
| `test_in_inks_gives_each_pixel_the_nearest_ink_it_fits` | `in_inks` |
| `test_a_red_or_orange_ink_is_never_bluer_than_red` | `in_inks`; which inks have the rule: `constant` |
| `test_red_ink_may_be_farther_off_in_colour_the_farther_the_picture_is_off_the_blocks` | `constant` `RED_CHANNEL`, `RED_LIGHT` |
| `test_what_is_taken_for_a_dot` | `dots`: the same picture, with each part at its limit |
| `test_blue_and_red_count_only_after_the_bracket` | `kitted` and By chance, as sent by both systems |
| `test_the_sender_is_told_by_the_jobs_row` | `kitted` and By chance, as sent by both systems |
| `test_a_pixel_s_whole_number_of_brightness_is_the_same_alone_and_in_a_picture` | Not needed: Rust has one function for a pixel's brightness |
| `test_own_capture_never_enters_the_rules_for_a_browser` | Not needed: the rules are chosen by `Context::browser`, which every case sets |
| `test_the_command_refuses_the_leafpeek_of_another_folder` | Not needed: a tool of Python's |
| `test_chrome_s_own_pictures_of_descriptions` | Kept |

Drawn: `test_lined_up_a_description_reads_as_in_the_own_capture`, `test_at_every_start_each_part_is_the_own_capture_s_or_is_not_given`, `test_a_name_with_its_number_is_read_where_the_letters_are_known`, `test_an_improved_piece_reads_with_its_n`, `test_at_normal_size_nothing_is_read`, `test_a_hand_over_the_ends_of_numbers_never_makes_another_number`, `test_a_hand_over_the_end_of_an_improved_name_never_changes_it`, `test_a_description_whose_dot_the_hand_covers_is_covered`, `test_a_worn_item_is_never_read_for_a_box_beside_it_whose_dot_is_covered`, `test_a_worn_item_is_not_read_when_the_box_beside_it_shows_only_its_line`, `test_a_name_on_two_lines_has_no_dot_and_is_not_said_to_be_covered`, `test_a_picture_with_more_places_than_a_game_s_is_not_read`, `test_a_box_at_the_picture_s_edge_is_told_as_in_the_own_capture`, `test_a_hand_beside_the_name_never_makes_a_box_at_the_right_edge_free`, `test_a_free_box_under_a_hand_stays_free`, `test_scenery_in_the_box_s_colour_beside_its_foot_does_not_lengthen_it`, `test_tall_scenery_in_the_box_s_colour_does_not_lengthen_equipment`, `test_scenery_beside_a_hand_over_the_left_margin_does_not_make_a_box_at_the_bottom_free`, `test_a_box_whose_margins_do_not_show_how_low_it_goes_is_at_the_edge`, `test_a_tall_box_is_at_the_bottom_edge_only_where_the_picture_ends`, `test_scenery_beside_the_name_as_far_as_the_picture_goes_may_be_the_box`, `test_scenery_below_a_box_that_passes_the_reader_s_area_is_not_the_picture_s_edge`, `test_a_box_whose_foot_is_lost_in_scenery_is_at_the_edge`, `test_equipment_whose_stats_are_not_read_is_as_wide_as_its_foot_shows`, `test_scenery_beside_the_name_does_not_hide_the_right_margin`, `test_both_values_say_the_same_when_the_word_after_type_is_not_read`, `test_a_box_beside_a_worn_item_s_at_the_right_edge_is_not_trusted_for_its_place`, `test_scenery_beside_a_worn_item_s_box_is_not_the_picture_s_edge`, `test_a_box_beside_a_worn_item_s_at_the_bottom_is_not_trusted_for_its_place`, `test_the_worn_item_s_own_place_says_only_what_its_own_box_shows`, `test_a_worn_item_s_box_whose_dot_is_not_seen_is_not_trusted`, `test_something_white_where_the_worn_item_s_box_would_stand_is_no_box`, `test_a_worn_item_s_box_that_the_picture_cuts_is_not_trusted`, `test_a_long_name_before_a_white_window_is_read`, `test_a_long_name_before_a_white_window_is_read_with_the_mac_s_letters`, `test_a_letter_where_the_narrower_box_would_end_does_not_end_the_name`, `test_something_white_and_wide_over_a_long_name_does_not_end_it`, `test_a_hand_over_the_end_of_a_long_name_never_shortens_it`, `test_two_boxes_side_by_side_before_white_keep_their_names`, `test_a_browser_s_description_gives_no_sample_of_letters`, `test_the_command_compares_descriptions_with_own_captures`, `test_the_command_does_not_pass_when_nothing_was_compared`.

## tests/test_description_reports.py

| Test | Where |
|---|---|
| `test_the_hand_over_the_end_of_a_long_name_never_changes_it` | `named`: a hand over a name |

Drawn: `test_cromi_plus_5_reads_with_its_n`, `test_zard_plus_5_reads_with_its_n`, `test_a_name_below_the_maker_s_line_reads`, `test_a_long_scroll_name_ends_at_its_box_s_border`.

## tests/test_glowing_name.py

| Test | Where |
|---|---|
| `test_a_further_look_takes_no_name_that_the_picture_s_edge_may_cut` | `named`: pictures that end 3 columns before to 20 after the name |
| `test_equipment_s_box_ends_sooner` | `named` and `kitted` |
| `test_no_item_s_name_that_begins_a_longer_one_ends_where_a_usual_box_does` | Names |
| `test_no_item_s_name_is_taken_for_a_longer_one_that_is_cut` | Names; `named` |
| `test_no_name_that_is_not_asked_is_the_beginning_of_another` | Written again in Rust: `name.rs`, `the_names_that_no_longer_one_begins_with_are_known` |
| `test_no_item_s_name_is_taken_for_a_longer_one_that_is_cut_in_a_browser_s_picture` | Names; `named` |

Drawn: `test_the_name_under_the_glow_of_its_own_picture_is_read`, `test_it_is_read_from_a_browser_s_picture_too`, `test_an_orange_name_under_a_glow_is_read_from_a_browser_s_picture`, `test_a_drawn_name_under_a_glow_is_read`, `test_it_is_read_with_the_windows_letters_too`, `test_only_a_name_of_the_tables_is_taken_under_a_glow`, `test_a_strong_glow_leaves_the_name_unread`, `test_a_name_without_near_coloured_pixels_is_looked_at_once`, `test_a_name_that_reads_stands_where_a_further_look_gives_none`, `test_the_letters_soft_edges_are_not_taken_for_ink`, `test_a_letter_that_a_glow_makes_another_gives_the_name_of_the_tables`, `test_a_name_whose_last_words_alone_lie_under_a_glow_is_not_cut_short`, `test_a_name_is_not_taken_where_the_line_goes_on_under_a_stronger_glow`, `test_nor_in_a_browser_s_picture`, `test_a_name_is_not_taken_where_something_covers_the_line_after_it`, `test_nor_is_it_in_a_browser_s_picture`, `test_an_orange_name_is_taken_with_its_end_whatever_follows`, `test_a_name_with_the_tip_of_the_item_s_picture_under_it_is_read`, `test_so_it_is_from_a_browser_s_picture`, `test_a_tip_harms_no_tail`, `test_a_tip_beside_the_name_s_end_is_no_next_word`, `test_nothing_after_the_box_s_border_is_a_next_word`, `test_a_column_where_no_border_can_stand_may_hide_a_next_word`, `test_a_window_where_the_border_can_stand_may_hide_a_next_word`, `test_the_box_s_brightest_colour_hides_nothing_in_a_browser_s_picture`, `test_a_box_whose_name_the_picture_s_lower_edge_cuts_has_no_name`, `test_a_tip_of_one_pixel_is_left_out_too`, `test_only_a_name_of_the_tables_is_taken_above_a_tip`, `test_a_tail_that_a_glow_cuts_loose_makes_no_other_name`, `test_a_white_name_is_not_taken_where_something_covers_the_line_after_it`, `test_nor_is_a_white_one_in_a_browser_s_picture`, `test_a_white_name_is_not_taken_where_the_picture_ends_just_after_it`, `test_a_name_whose_next_word_alone_is_under_a_strong_glow_is_not_taken`, `test_a_white_name_with_the_box_s_own_colour_after_it_is_taken`, `test_what_stands_beyond_the_box_is_no_next_word`, `test_a_long_name_in_a_box_at_the_picture_s_right_edge_is_taken`, `test_a_name_in_a_box_that_the_game_widened_is_taken`, `test_a_border_over_mixed_scenery_is_no_next_word`, `test_nor_is_it_one_in_a_browser_s_picture`, `test_a_bright_item_behind_the_box_loses_no_name_in_a_browser_s_picture`, `test_a_browser_s_name_that_no_longer_one_begins_with_is_taken_beside_a_window`, `test_a_browser_s_name_that_may_be_longer_is_not`.

## tests/test_equipment_numbers.py

| Test | Where |
|---|---|
| `test_an_improved_item_s_name_comes_with_its_n` | `small`, `named`, By chance: improved names |
| `test_the_name_type_and_place_come_with_the_numbers` | By chance |
| `test_without_the_hand_or_the_whole_picture_nothing_is_said` | `pointed` without the hand near; a reader without a whole picture does not exist in Rust (`Context::whole`) |
| `test_the_recorded_descriptions_give_the_same_numbers_without_the_words` | Kept |

Drawn: `test_each_windows_description_gives_the_numbers_read_by_eye`, `test_the_numbers_do_not_need_the_words`, `test_a_stat_whose_number_holds_an_unlearned_letter_gives_no_numbers`, `test_a_description_without_a_readable_name_gives_its_numbers_and_no_name`, `test_a_made_description_without_any_name`, `test_one_hidden_part_gives_no_numbers`, `test_a_description_without_a_type_line_gives_no_numbers`, `test_a_description_that_shows_only_a_type_has_no_numbers`, `test_a_covered_dot_gives_no_value_at_all`, `test_the_pointer_over_a_description_hides_numbers_and_never_changes_them`, `test_each_description_keeps_its_place_in_the_value_when_its_numbers_do_not_read`, `test_a_box_whose_end_is_not_known_counts_as_at_the_picture_s_edge`, `test_the_hand_says_which_of_the_two_points_the_mouse_is_on`, `test_a_hand_that_is_not_where_the_box_puts_it_says_nothing`, `test_at_the_picture_s_edge_the_hand_alone_says_where_the_mouse_is`, `test_at_the_picture_s_edge_the_hand_is_found_far_from_the_box`, `test_a_hand_in_a_browser_s_picture_or_of_a_form_without_a_known_tip_or_one_of_two_says_nothing`.

They ask the tools that learn letters, the samples' files, the committed files or other programs in Python, not the reader, and belong to those parts: `test_the_numbers_of_every_windows_description_fit_its_item`, `test_what_does_not_fit_is_named`, `test_a_standard_stat_small_enough_to_have_fallen_to_0_may_be_missing`, `test_an_item_whose_slots_the_table_lacks_fits_by_its_stats`, `test_the_tool_prints_each_description_once_and_counts_them`, `test_the_tool_never_prints_a_line_s_text_that_the_tables_do_not_have`, `test_the_tool_says_when_there_are_no_pictures`.

## tests/test_bold_edge.py

| Test | Where |
|---|---|
| `test_a_box_the_game_pushed_against_the_edge_gives_no_line` | Drawn (the same frames as in the last but one of this file) |
| `test_the_reader_measures_the_left_margin_inside_its_own_area` | `box_touches_edge` with `after` |

Drawn: `test_a_box_away_from_the_edges_gives_its_own_item`, `test_the_frame_after_shows_the_last_row_s_description_and_counts_for_nothing`, `test_the_reader_s_at_edge_agrees_with_the_name_line_s_edge_guard`.

They ask the tools that learn letters, the samples' files, the committed files or other programs in Python, not the reader, and belong to those parts: `test_no_sample_is_kept_of_the_lagging_frame`.

## tests/test_windows_bold12.py

| Test | Where |
|---|---|
| `test_each_value_line_holds_only_its_white_ink_in_two_colours` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_with_the_windows_letters_each_value_line_reads_as_its_text` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_with_the_shared_letters_no_value_line_reads_as_its_text` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_nothing_reads_wrong_and_these_read_in_full` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_a_requirement_of_90_is_read_in_white_and_in_red` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_a_scrolled_piece_whose_name_is_not_read_gives_its_stats_but_is_not_told_as_an_item` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_requirements_and_changes_read_with_the_windows_letters` | By chance: the 34 real descriptions of `tests/fixtures/windows/bold12`, in both kinds of letters |
| `test_type_comes_from_the_item_s_kinds` | `value_labels`; with a picture: `value_boxes` |
| `test_a_type_that_does_not_fit_the_line_is_not_taken` | `value_labels`; with a picture: `value_boxes` |
| `test_an_unchanged_stat_takes_the_one_build_s_standard` | `value_labels`; with a picture: `value_boxes` |
| `test_an_item_with_two_builds_labels_no_unchanged_stat` | `value_labels`; with a picture: `value_boxes` |
| `test_a_changed_stat_is_its_base_and_change_when_the_base_is_the_table_s` | `value_labels`; with a picture: `value_boxes` |
| `test_remaining_enhancements_knockback_and_unknown_labels_get_none` | `value_labels`; with a picture: `value_boxes` |
| `test_a_value_touching_the_frame_s_edge_is_found` | `value_boxes`: pictures that end at the box |
| `test_a_changed_total_that_is_not_base_plus_change_gets_no_candidate_and_the_others_still_teach` | `value_labels`; with a picture: `value_boxes` |

Drawn: `test_a_box_at_the_frame_s_edge_is_used_when_its_last_line_shows_and_no_value_touches_the_edge`, `test_a_dry_run_over_a_picture_says_what_each_line_teaches_and_writes_nothing`, `test_an_unread_description_keeps_its_labelled_value_lines_once`, `test_a_description_read_in_full_and_the_shared_set_keep_none`.

They ask the tools that learn letters, the samples' files, the committed files or other programs in Python, not the reader, and belong to those parts: `test_the_committed_lines_teach_the_letters_learned`, `test_every_letter_learned_so_far_is_in_the_overlay_and_none_falls_back_to_a_mac_letter`, `test_the_shared_letters_are_as_they_were`, `test_every_committed_crop_holds_only_the_reader_s_colours_and_no_player_s_name`, `test_from_no_letters_the_digits_are_learned_from_totals_of_two_texts_each`, `test_a_table_text_is_kept_on_two_different_items_but_not_on_one`, `test_two_inks_for_one_letter_write_nothing`, `test_a_way_that_contradicts_a_line_already_taken_does_not_count`, `test_an_attack_speed_s_letters_are_learned_from_one_text_on_two_items_and_the_report_says_so`, `test_an_attack_speed_on_one_item_alone_teaches_nothing`, `test_two_items_whose_very_fast_differs_in_ink_teach_nothing`, `test_another_line_with_one_text_on_two_items_teaches_nothing`, `test_a_speed_that_the_letters_known_leave_open_teaches_nothing`, `test_the_order_of_the_lines_changes_nothing`, `test_a_wrongly_labelled_line_never_makes_a_right_one_read_wrongly`, `test_a_taken_line_with_a_second_unknown_letter_rules_nothing_out`, `test_two_lines_that_each_fit_one_way_and_disagree_stay_a_named_clash`, `test_bold14_s_learning_is_unchanged_by_the_size`, `test_the_command_writes_the_overlay_with_every_letter_not_learned_left_out`, `test_a_failure_to_keep_value_samples_is_said_once_and_never_stops_the_name_samples`, `test_value_samples_in_a_folder_that_cannot_be_written_are_tried_once_and_said_once`, `test_an_empty_or_missing_samples_folder_is_noted_and_the_other_sources_are_read`, `test_when_every_bold12_source_gives_nothing_the_run_stops_with_each_reason`, `test_a_debug_folder_s_pictures_are_read_though_a_json_lies_beside_each`, `test_a_sample_that_clashes_is_named_by_its_file`, `test_a_description_read_in_full_on_windows_gets_the_market_analyzer_s_verdict`.

## Other files

`tests/test_curly_apostrophe.py`, `tests/test_font_sets.py`, `tests/test_scroll_price_hover.py`, `tests/test_windows_bold.py` and `tests/test_samples.py` also hand pictures to this reader; they are among "Drawn". 
`test_a_description_shows_the_gender_of_equipment_only_one_gender_can_wear`, `test_candidates` of `tests/test_description_font.py`: `shown_forms` and `candidates` in the book.

## Where Python and Rust can differ

- More than 8 dots (`MOST_BOXES`): Rust gives up, and Python reads each of them. A test in `mod.rs` holds it, in the game's own picture and in a browser's; exactly 8 are in the book.
- Numbers beyond 64 bits: Python reads them. In Rust a name with such a number, a stat, a base or a change does not read. Tests in `name.rs` and `stats.rs`.
- An empty picture: Python fails, Rust says `not_open`. A test in `mod.rs`.
- `box_touches_edge` for a picture that is narrower than a box and shows none of its margins: Python raises there, Rust says that the box touches the edge. No window of the game is that small, and the cases leave it out. A test in `edge.rs`.
- A Mac's OpenCV multiplies and adds in one step, a PC's in two. The whole numbers of brightness can then be 1 apart; that decides otherwise for 4 colours of the dot and 1 of the line, none near enough to be either.

## Planted faults that nothing notices, and why

`python tools/rust_faults.py --book descriptions descriptions/mod descriptions/name descriptions/stats descriptions/boxes descriptions/browser descriptions/edge descriptions/learning`: 984 faults planted, 715 noticed. A pool of 15,617 cases noticed none of the rest either. The cases "At a limit" then noticed at least 13 more, all in `browser.rs` and one in `mod.rs`: they had wrong reasons here.

- **They change no answer.** A mask's 254 for 255, what stands under a mask; what is given for an empty list; how many texts are remembered; a part cut larger than what is looked at; a column or row beside a part where the game draws nothing (after a value's last column, at the right end of the jobs row and of a stat's line, in the rows above and below the letters).
- **A first, quicker test whose places are all tested in full afterwards**: `may_have_dots` and the white columns in `browser.rs`, the first tests of a row in `boxes.rs`, and in `name.rs` whether anything is below the letters. Whether a name is `sure` is of this kind too: it only spares the further looks, except where `more_ink` tells of a longer name, and that is noticed (`glowing`).
- **The same test stands a second time**: the dot's blue beside its red in `near_dots`, which `may_have_dots` has asked before.
- **Never asked**: `fits` in `browser.rs` about an ink with `redder`; it is used for white and for the mark's orange only.
- **A limit that no letter meets**: one that begins exactly `GAP` columns in.
- **The memory of answers** (`RIM`, `STILL`, 4 and 256): a case reads one picture. The engine's runs have it.
- **Where the hand is looked for** (`SIZE` round a place, `HAND_LEFT` and `HAND_ABOVE` a step off): a hand that lies on the place is inside in any case, and one that is so far off is not at one of the two points where the mouse can be.
- **How high a box is above its white line** (`box_top`): the two columns looked at are of the same margin, and the higher one counts, so a column beside them says the same; a height that is wrong gives a place of the dot where no hand lies. In a browser's picture (`NEAR_TINT`) the cases have the box's colours well inside their limits.
- **The other box's own dot** (`beside` in `mod.rs`): when the first box lacks its dot too, it is told itself.
- **The reader's area** (480 by 380): the pictures of the data folder have it in their answers, not this book.
- **`MOST_TEXTS`** (40): one name of the tables has more texts than that, a scroll's in the letters of Windows (64), and all of them begin with the same letter, so the limit cuts none that is a name.
- **A gender that makes the name one of equipment** (`item_of`): no name of the tables is both equipment for one gender and something else.
- **One table's test covers the other's** (`value_labels`): "Blue Moon" is the only name whose two genders have other stats, and they are of two kinds as well; no label that has none (`UNLABELLED`) is a stat of the tables.
- **A value at the picture's last column or row** (`ink_touches_edge`): with the last line showing, a value lies well inside. Python's own words say that this guard is not expected to act.
- **The width given for a box whose stats read** (`NARROWEST`), one column less or more: the box's border is found within a column of it. A width that is far off is noticed, where the box's own colour goes on behind the border and something bright follows.
- **Tested in Rust instead**: a text taken apart, a number's digits, the slot under the mouse (`name.rs`, `stats.rs`, `learning.rs`).
- **An area that begins off the picture** (`window` in `learning.rs`), and a scale of 1: the drawn frames of `test_bold_edge.py` have it.
