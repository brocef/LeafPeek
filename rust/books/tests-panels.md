# The Python tests of the status bar and the NPC shop, and of names, gains and letters beside them

Where each test function of this part is covered. "Book" means pictures of `panels.jsonl`: `tools/answers_panels.py` runs the tests and notes every picture that they hand to `analyse`. The number is how many of the test's pictures are kept.

"Compared once" means: on 2026-12-27 all 2,938 pictures of these tests were read by both (`tools/answers_panels.py all <folder>`), and Rust gave Python's answer to each, 16,605 values. Every test below with a picture was among them. Those with pictures over 60 KB, nearly all of them with a browser's noise, are not kept in the repository; `made.jsonl` has others of their kind ("sent-…", "sent-double-…", "double-…").

The other tests hand a piece of a picture to a function within Python's reader. What Rust has for the same rule is named; where the test's own pieces were not compared, that is said. Those "compared once" were noted while the Python test ran, by a tool that is not kept.

## tests/test_status_bar.py

| Test | Where |
|---|---|
| `test_the_status_bar_is_read` | Book: 1; all compared once |
| `test_the_level_digits_seen_on_windows_are_read` | Book: 1; all compared once |
| `test_hidden_first_digits_never_give_a_smaller_number` | Book: 1; all compared once |
| `test_the_exp_pictures_keep_the_bar_s_frame` | Not needed: it looks at the test's own pictures |
| `test_an_exp_text_is_read_when_it_ends_before_the_frame_and_refused_when_it_does_not` | Book: 2; all compared once |
| `test_long_exp_texts_in_a_browser_s_pictures` | Compared once; too large to keep |
| `test_hp_above_its_maximum_is_refused` | Book: 2; all compared once |
| `test_exp_may_begin_with_any_digit` | Book: 1; all compared once |
| `test_a_name_with_letters_that_look_the_same_is_not_guessed` | Book: 1; all compared once |
| `test_a_status_bar_above_the_black_bar_of_full_screen_is_found` | Book: 1; all compared once |
| `test_a_frame_without_a_status_bar_has_no_values` | Book: 1; all compared once |
| `test_read_prints_a_recordings_readings_when_they_change` | `commands.jsonl.gz` "read …" of a recording |
| `test_read_says_whether_the_bar_is_missing_or_drawn_at_a_size_it_cannot_read` | Book: 2; all compared once; what is printed: `leafpeek/src/read.rs` |
| `test_read_follows_the_running_game_and_says_why_there_is_nothing` | `commands.jsonl.gz` "read of the game" |
| `test_a_name_covered_from_above_or_below_is_never_read_as_another` | Book: 1; all compared once |
| `test_names_are_read_when_nothing_covers_them` | Book: 1; all compared once |
| `test_a_third_level_tile_is_not_ignored` | Book: 1; all compared once |
| `test_a_name_of_identical_letters_is_refused_quickly` | Book: 2; all compared once |
| `test_another_extension_is_read_alongside_the_status_bar` | `engine_runs.jsonl.gz`: all panels are read together |
| `test_ctrl_c_while_reading_a_recording_stops_quietly` | `rust/leafpeek/tests/recordings.rs`: `ctrl_c_while_a_recording_is_read_stops_quietly` |
| `test_a_doubled_interface_is_read_over_any_map` | Compared once; too large to keep |
| `test_a_doubled_interface_is_read_from_a_browser_s_picture` | Compared once; too large to keep |
| `test_the_areas_of_a_lower_doubled_picture_are_where_it_shows_them` | `reader/tests`, `a_doubled_interface_is_read_and_its_areas_are_the_picture_s_own`; f:halved_from |
| `test_a_tall_picture_with_the_interface_at_normal_size_is_read_at_normal_size` | Book: 1; all compared once |
| `test_a_covered_status_bar_in_a_tall_picture_stays_covered` | Book: 1; all compared once |
| `test_a_doubled_browser_picture_one_column_to_the_right_is_read_where_it_shows` | Compared once; too large to keep |
| `test_a_doubled_browser_picture_with_black_bars_is_read` | Compared once; too large to keep |
| `test_another_extension_s_panel_does_not_stop_a_doubled_browser_picture_being_read` | `made.jsonl` "double-…", "sent-double-…"; `functions.jsonl` f:exactly_doubled, f:halved, f:halved_from |
| `test_the_interface_is_given_as_the_readers_saw_it` | `made.jsonl` "double-…", "sent-double-…"; `functions.jsonl` f:exactly_doubled, f:halved, f:halved_from |
| `test_an_exact_double_gives_the_interface_as_the_readers_saw_it_where_the_map_is_not_doubled` | `made.jsonl` "double-…", "sent-double-…"; `functions.jsonl` f:exactly_doubled, f:halved, f:halved_from |
| `test_a_very_narrow_tall_picture_does_not_stop_reading` | Book: 2; all compared once |
| `test_a_normal_size_browser_picture_is_read_and_its_job_never_misread` | Compared once; too large to keep |
| `test_the_game_s_own_pixels_are_inked_as_before` | `functions.jsonl` f:read_area |
| `test_the_badge_at_a_scale_ui_size_default_gives_is_found_and_nothing_is_read` | Book: 1; all compared once |
| `test_a_picture_without_the_bar_is_not_taken_for_another_scale` | Book: 1; all compared once |
| `test_default_is_found_in_a_browser_s_picture_of_a_window_with_its_title_bar` | `made.jsonl` "scale-…", "none-…", "limit-any_scale…"; `functions.jsonl` f:default_scales, f:drawn_badge |
| `test_default_is_told_in_the_colours_a_browser_sends_also_from_a_retina_screen` | Book: 1; all compared once |
| `test_ideal_is_never_taken_for_another_scale` | Book: 3; all compared once |
| `test_no_other_scale_is_tried_in_a_window_where_default_reads` | `made.jsonl` "scale-…", "none-…", "limit-any_scale…"; `functions.jsonl` f:default_scales, f:drawn_badge |
| `test_a_whole_screen_is_not_taken_for_a_window_with_a_title_bar` | `made.jsonl` "scale-…", "none-…", "limit-any_scale…"; `functions.jsonl` f:default_scales, f:drawn_badge |
| `test_a_whole_screen_of_the_size_of_a_window_with_a_title_bar_is_tried_as_both` | `made.jsonl` "scale-…", "none-…", "limit-any_scale…"; `functions.jsonl` f:default_scales, f:drawn_badge |
| `test_the_filtered_badge_is_drawn_as_the_filter_draws_it` | `made.jsonl` "scale-…", "none-…", "limit-any_scale…"; `functions.jsonl` f:default_scales, f:drawn_badge |
| `test_the_doubled_interface_is_no_other_scale` | `made.jsonl` "double-…", "sent-double-…"; `functions.jsonl` f:exactly_doubled, f:halved, f:halved_from |
| `test_the_setting_is_called_unsupported_from_the_20th_picture_at_another_scale` | `engine.jsonl.gz` f:engine_display |
| `test_the_count_starts_again_when_the_bar_shows_at_its_normal_size_or_the_size_changes` | `engine.jsonl.gz` f:engine_display |
| `test_readings_without_a_status_bar_pass_unchanged` | Holds by the code: `DisplayModeCount::seen` returns at once without a level |
| `test_read_starts_counting_again_when_the_window_goes` | `leafpeek/src/read.rs`, `a_ui_size_that_cannot_be_read_is_told_from_the_20th_picture_and_counted_anew_when_the_window_goes` |

## tests/test_shop.py

| Test | Where |
|---|---|
| `test_items_prices_and_mesos_are_read` | Book: 1; all compared once |
| `test_the_players_rows_are_named_within_the_chosen_tab` | Book: 1; all compared once |
| `test_a_covered_row_is_never_read_as_a_shorter_text` | Book: 1; all compared once |
| `test_a_selected_row_with_its_darker_edge_is_read` | Book: 1; all compared once |
| `test_stars_that_can_be_recharged_are_read` | Book: 1; all compared once |
| `test_a_covered_row_with_the_button_is_never_read_wrongly` | Book: 1; all compared once |
| `test_a_line_whose_beginning_is_hidden_in_a_browser_is_not_read` | Compared once; too large to keep |
| `test_a_line_whose_beginning_is_hidden_is_not_read_in_the_game_s_own_pictures` | Book: 1; all compared once |
| `test_the_price_of_stars_that_can_be_recharged_is_not_read_when_its_beginning_is_hidden` | Book: 1; all compared once |
| `test_a_line_that_begins_at_any_other_column_is_not_read` | `made.jsonl` "limit-shop_first_column…" |
| `test_a_covered_total_is_not_read` | Book: 1; all compared once |
| `test_a_closed_shop` | Book: 2; all compared once |
| `test_a_capital_i_is_told_from_a_lowercase_l` | Book: 1; all compared once |
| `test_a_word_that_could_be_either_is_not_read` | Book: 1; all compared once |
| `test_a_name_that_is_cut_off_is_never_read_as_a_shorter_one` | Book: 1; all compared once |
| `test_a_shop_from_a_browser_is_found_and_read` | Compared once; too large to keep |
| `test_without_being_told_it_came_from_a_browser_its_shop_is_not_found` | Compared once; too large to keep |
| `test_a_price_under_the_pointer_in_a_browser_is_never_read_wrongly` | Compared once; too large to keep |
| `test_a_coin_under_the_pointer_in_a_browser_is_not_found` | Compared once; too large to keep |
| `test_a_v_is_spaced_as_the_game_spaces_it` | `functions.jsonl` f:constant (the letters' own tables) |

## tests/test_shop_capital_i.py

| Test | Where |
|---|---|
| `test_a_name_the_word_start_rule_gets_wrong_is_read` | `reader/src/names.rs`, its tests of capital I's; `messages.jsonl` f:item_name; of whole rows `made.jsonl` has "Return Scroll to El Nath" only. The test's own windows were compared once, 2026-12-27: all equal |
| `test_a_name_the_table_has_both_ways_stays_unread` | `reader/src/names.rs`: `of_two_known_readings_neither_is_taken`, with a table of its own, as the test has |
| `test_the_chosen_tab_settles_a_name_that_two_categories_spell_differently` | `reader/src/names.rs`: `of_two_known_readings_neither_is_taken`, with a table of its own, as the test has |
| `test_a_name_the_table_lacks_is_kept_with_the_rule_s_guess` | `reader/src/names.rs`, its tests of capital I's; `messages.jsonl` f:item_name; of whole rows `made.jsonl` has "Return Scroll to El Nath" only. The test's own windows were compared once, 2026-12-27: all equal |
| `test_the_unread_row_under_the_mouse_gives_its_name_for_learning_letters` | `reader/src/names.rs`, its tests of capital I's; `messages.jsonl` f:item_name; of whole rows `made.jsonl` has "Return Scroll to El Nath" only. The test's own windows were compared once, 2026-12-27: all equal |
| `test_every_drawn_name_with_an_l_or_an_i_reads_as_itself` | `reader/src/names.rs`, its tests of capital I's; `messages.jsonl` f:item_name; of whole rows `made.jsonl` has "Return Scroll to El Nath" only. The first 1,500 of the test's own windows were compared once, 2026-12-27: all equal |

## tests/test_shop_in_stock_rows.py

| Test | Where |
|---|---|
| `test_every_row_reads` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_crops_are_placed_where_the_reader_saw_them` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test asks about the crops or the letter files themselves, which Rust shares |
| `test_the_icon_s_cream_beside_the_count_is_not_the_hand` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The row's count, which is read only when that place is not taken for the hand, was compared with the rows of `test_every_row_reads` |
| `test_the_hand_s_colours_touch_only_black_white_or_its_own` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test asks about the crops or the letter files themselves, which Rust shares |
| `test_every_row_reads_as_a_browser_sends_it` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_browser_s_hand_over_such_a_picture_still_hides_the_place` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. In part: Rust's `hand_hides` was compared through the counts of the two tests below, not with this test's own places |
| `test_a_browser_s_count_on_such_a_picture_is_never_read_short_under_the_hand` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. 20,016 of the counts that the tests of this file ask for were compared once, 2026-12-27: all equal |
| `test_a_browser_s_hand_over_the_whole_icon_is_refused_wherever_its_colours_alone_say_so` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own 10,088 counts were compared once, 2026-12-27: all equal |

## tests/test_shop_selected_row.py

| Test | Where |
|---|---|
| `test_the_selected_row_is_read` | Book: 1; all compared once |
| `test_its_price_is_read` | Book: 1; all compared once |
| `test_its_count_is_read` | Book: 1; all compared once |
| `test_the_recorded_row_is_read` | Book: 1; all compared once |
| `test_white_text_on_the_plain_background_is_not_read` | Book: 1; all compared once |
| `test_white_text_on_the_player_s_side_is_not_read` | Book: 1; all compared once |
| `test_a_row_with_one_white_and_one_dark_line_is_not_read` | Book: 1; all compared once |
| `test_a_selected_row_is_not_read_when_the_beginning_of_a_line_is_hidden` | Book: 1; all compared once |
| `test_a_selected_row_from_a_browser_is_not_read` | Book: 1; all compared once |
| `test_a_selected_row_under_the_hand_is_never_read_wrongly` | `made.jsonl` "limit-shop_selected…", "limit-shop_hand…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_selected_row_with_a_box_over_it_is_never_read_wrongly` | `made.jsonl` "limit-shop_selected…", "limit-shop_hand…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_recorded_pictures` | The owner's recordings, which this book leaves out; `made.jsonl` "limit-shop_selected…" |

## tests/test_browser_names.py

| Test | Where |
|---|---|
| `test_a_name_under_a_cover_from_above_or_below_is_never_read_as_another` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_whose_last_letters_are_under_a_greyer_cover_is_not_read_as_a_shorter_one` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_in_plain_view_is_read` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_on_a_bar_of_two_mixed_colours_is_read` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_covered_name_on_a_mixed_bar_is_never_read_as_another` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_in_a_picture_darker_as_a_whole_is_read` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_under_the_pointer_s_hand_is_never_read_as_another` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_every_job_in_plain_view_is_read` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_job_is_read_in_a_whole_picture` | Book: 1; all compared once |
| `test_something_brighter_or_darker_over_the_first_column_still_counts_as_a_cover` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_job_hidden_from_the_left_is_never_read_as_another` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_name_hidden_from_the_left_is_never_read_as_another` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The first 1,500 of the test's own pieces were compared once, 2026-12-27: all equal |
| `test_both_real_shares_give_the_same_job_and_name` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's pictures are the owner's recordings, which are not compared here |
| `test_the_helper_sends_what_chrome_sent` | Not needed: it checks the test's own helper |

## tests/test_browser_gains.py

| Test | Where |
|---|---|
| `test_the_tool_reads_kept_pictures_and_writes_only_where_it_is_told` | Not needed: it asks a tool of Python, or how a letters file was learned, not the reader |
| `test_most_exp_and_meso_lines_are_read_and_the_pairs_agree` | `messages.jsonl` f:gain_line, among them lines in the letters of Windows. The test's pictures are the owner's recordings, which are not compared here |
| `test_item_lines_are_read_and_none_wrongly` | `messages.jsonl` f:gain_line, among them lines in the letters of Windows. The test's pictures are the owner's recordings, which are not compared here |
| `test_the_helper_tells_half_the_exp_and_the_items` | Not needed: it checks the test's own helper |

## tests/test_windows_fonts.py

| Test | Where |
|---|---|
| `test_the_job_reads_with_the_windows_letters_only` | `functions.jsonl`, f:read_area (texts and jobs drawn, covered and sent by a browser); `made.jsonl` "bar-…", "sent-…". The test's own pieces were compared once, 2026-12-27: all equal |
| `test_each_gain_line_reads_with_the_windows_letters_only` | `messages.jsonl` f:gain_line, among them lines in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_each_shop_row_reads_with_the_windows_letters_only` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_signs_are_as_the_captures_show_them` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test asks about the crops or the letter files themselves, which Rust shares |
| `test_a_seller_with_a_j_reads_where_the_game_centres_it` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_title_with_a_new_sign_reads` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_hand_never_shortens_a_seller_with_a_j_or_a_title_that_ends_in_a_new_sign` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. 1,500 sellers and 1,500 titles of the test's own were compared once, 2026-12-27: all equal |
| `test_no_two_letters_beside_each_other_read_as_a_new_sign_nor_a_new_sign_as_others` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test asks about the crops or the letter files themselves, which Rust shares |
| `test_the_overlay_holds_only_letters_that_differ_and_none_is_still_predicted` | Not needed: it asks a tool of Python, or how a letters file was learned, not the reader |
| `test_a_text_with_a_predicted_letter_is_read_rightly_or_not_at_all` | `player-shop.jsonl` f:player_shop_row, f:player_shop_seller, f:player_shop_title, 777 of whose cases are in the letters of Windows. The test asks about the crops or the letter files themselves, which Rust shares |
| `test_every_template_file_is_packaged` | Not needed: the files are part of the program. `picture`, `every_file_gives_its_letters` |
| `test_the_inventory_mesos_read_with_the_windows_comma_only` | `inventory.jsonl` f:inventory_mesos, f:inventory_slot, in both kinds of letters |
| `test_the_mesos_overlay_holds_only_the_comma` | Not needed: it asks a tool of Python, or how a letters file was learned, not the reader |
| `test_an_inventory_count_reads_with_either_set` | `inventory.jsonl` f:inventory_mesos, f:inventory_slot, in both kinds of letters |
| `test_a_full_minimap_title_reads_with_the_windows_letters_only` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_minimized_minimap_bar_reads_with_the_windows_letters_only` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_title_with_letters_that_touch_reads_as_nothing_with_the_shared_letters` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_title_with_touching_letters_reads_with_the_windows_letters` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_the_titles_that_taught_the_rest_of_the_letters_read` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_a_title_beside_an_icon_with_white_on_its_dark_edge_reads` | `messages.jsonl` f:minimap. The test's own pieces were compared once, 2026-12-27: all equal |
| `test_every_title_in_the_windows_letters_reads_as_itself_alone` | `messages.jsonl` f:minimap. The test's own pictures were not compared one by one |
| `test_the_minimap_overlay_is_learned_from_windows_pictures_alone` | Not needed: it asks a tool of Python, or how a letters file was learned, not the reader |
| `test_each_npc_shop_row_reads_with_the_windows_letters_only` | `made.jsonl` "shop-…-own-windows", in both kinds of letters |
| `test_the_npc_shop_mesos_read_with_the_windows_comma_only` | `made.jsonl` "shop-…-own-windows", in both kinds of letters |
| `test_a_description_whose_dot_is_covered_is_found_by_its_line` | `descriptions.jsonl` f:dots, f:line_boxes, f:described. The test's own picture was not compared |

## Tests that need the owner's recordings

`tests/test_status_bar_recordings.py`, `test_shop_recording.py`, `test_sizes_recording.py` and `test_browser_recordings.py` read recordings that never leave the owner's computer. No book has their pictures.

## The whole comparison, once more

On 28 December 2026, before Python was deleted, `tools/answers_panels.py all` wrote every picture that the Python tests of this list hand to `analyse`: 2,938 pictures with 16,605 values that Python read by the two readers.
`leafpeek-dev books` found no difference. All tests of the books' own tools passed on the same day too (254, and one for Windows alone): Python still gave each answer that the books hold. What the other tests hand to the reader:
tests-last-pointers.md.
