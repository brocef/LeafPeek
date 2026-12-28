# The Python tests of a player's shop and its scroll bar

Where each test function is covered. A name before a text in quotes is a function of `player-shop.jsonl`, and the text is in the case's name. "Calls": the pictures that the test itself hands to the reader (up to 200 for each test and each function of the reader) were taken down while the Python tests ran, those of the owner's recordings too, and Rust gave Python's answer to every one, about 14,900; they are too many for the repository, and some show players' names. "Kept": the pictures of the data folder (`tools/answers_player_shop.py kept`).

## tests/test_shop_bar.py

| Test | Where |
|---|---|
| `test_all_places_are_187` | constant shop_bar:PLACES, and shop_bar at 186 |
| `test_the_four_page_shop_s_bars` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_a_browser_s_bars` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_every_place_under_every_box` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_every_place_as_a_browser_sends_it` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_another_window_s_bar_under_a_box_has_no_place` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_a_box_that_lets_the_bar_through_a_little_otherwise_gives_no_place` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_the_middle_pages_are_never_taken_for_each_other` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_each_look_reads_in_plain_sight` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_the_hand_on_the_thumb` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_what_is_not_certain_is_not_read` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_an_empty_track_says_nothing` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_another_window_s_thumb_is_not_read` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_the_game_s_own_window_over_the_bar` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |
| `test_a_bar_cut_off_at_the_picture_s_edge_is_not_read` | shop_bar: the looks at 0, 1, 62, 93, 185 and 186, "real", "under", "another window's", the doubtful ones by their functions' names, "the hand"; Calls |

## tests/test_shop_bar_fixtures.py

Not needed: it checks the test's own pictures: `test_a_drawn_bar_under_its_own_box_is_the_real_one`, `test_the_pieces_are_the_ones_listed`, `test_a_box_keeps_nothing_of_what_was_behind_it`, `test_a_look_of_the_thumb_is_every_pixel_that_the_hand_leaves`, `test_the_looks_are_three_and_the_light_one_leaves_out_what_the_hand_hid`.

## tests/test_player_shop.py

| Test | Where |
|---|---|
| `test_rows_covered_beyond_their_text_read` | Calls |
| `test_the_rows_of_the_owner_s_captures` | Calls |
| `test_titles_are_read_where_the_font_has_their_letters` | Calls (the same pictures as another test here) |
| `test_the_market_analyzer_takes_the_reading_as_it_is` | The market analyzer's part |
| `test_a_covered_row_is_not_read` | Calls |
| `test_the_player_s_own_shop_is_read_like_any_other` | Calls |
| `test_the_window_stays_found_with_the_button_to_buy_lit` | player_shop_place; Kept |
| `test_the_window_stays_found_with_the_pointer_over_the_button_to_buy` | player_shop_place; Kept |
| `test_no_window_is_found_where_there_is_none` | player_shop_place "none", "two", "the other shop's coin"; Kept |
| `test_a_shown_name_is_looked_up_in_every_category` | The tables' part (`items.rs`) |
| `test_the_scroll_bar_says_which_end_of_the_list_is_shown` | Calls (the same pictures as another test here) |
| `test_the_scroll_bar_is_read_with_the_pointer_on_it` | Calls |
| `test_a_thumb_between_the_ends_shows_neither_end` | Calls |
| `test_a_bar_with_no_thumb_is_not_read` | Calls |
| `test_plugins_receive_which_part_is_shown_and_the_same_rows` | The plugins' part |
| `test_a_reading_built_without_the_scroll_bar_knows_neither_end` | Not needed: in Rust every field is given |
| `test_a_whole_thumb_is_read_whatever_covers_the_rest` | Calls |
| `test_a_doubtful_bar_gives_no_position` | Calls |
| `test_a_thumb_with_little_over_it_gives_its_place` | Calls |
| `test_the_quick_rule_is_asked_first_and_alone_where_it_reads` | Not needed: it holds the way of working, not an answer |
| `test_a_list_too_short_to_scroll_shows_its_start_and_its_end` | Calls |
| `test_an_empty_track_is_no_short_list_without_its_grey_arrows` | Calls |
| `test_the_grey_arrows_are_the_ones_the_game_draws` | player_shop_scrolled "short"; shop_bar_limits |
| `test_the_blue_arrows_are_the_ones_the_game_draws` | player_shop_scrolled "in the middle"; shop_bar_limits |
| `test_the_thumb_s_lowest_place_is_named` | constant player_shop:SCROLL_END |
| `test_every_place_of_the_thumb_is_passed_on` | Calls |
| `test_a_bar_that_is_not_the_track_and_one_thumb_gives_no_position` | Calls |
| `test_plugins_receive_the_position_or_none` | The plugins' part |
| `test_a_thumb_between_the_ends_is_drawn_as_at_the_ends` | The market analyzer's part |
| `test_an_empty_row_shows_the_end_and_the_scroll_bar_the_start` | Calls |
| `test_an_empty_row_with_the_scroll_bar_s_thumb_covered_shows_only_the_end` | Calls |
| `test_the_player_s_own_shop_scrolled_to_its_end_does_not_show_its_start` | Calls (the same pictures as another test here); Kept |
| `test_a_seller_with_anything_over_it_is_not_read` | Calls |
| `test_a_title_with_anything_over_it_is_not_read` | Calls |
| `test_covers_beside_the_seller_and_title_leave_them_read_the_same` | Calls |
| `test_a_seller_is_read_only_where_the_game_centres_it` | Calls |
| `test_a_seller_with_capital_i_cannot_decide_is_read_as_the_font_reads_it` | Calls |
| `test_the_same_undecidable_seller_drawn_twice_reads_the_same` | player_shop_seller "Vl" |
| `test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread` | player_shop_title "Vl" |
| `test_a_seller_reaching_either_end_of_its_box_is_not_read` | Calls |
| `test_a_seller_of_twelve_letters_that_fills_its_box_is_read` | Calls |
| `test_a_seller_that_ends_in_its_box_s_last_column_is_read_with_any_first_and_last_letter` | Calls |
| `test_a_seller_that_a_wider_name_cut_off_at_both_ends_looks_like_is_not_read` | Calls |
| `test_a_cover_that_reaches_in_from_an_end_of_the_box_gives_no_other_seller` | Calls |
| `test_a_seller_of_twelve_letters_that_loses_ink_at_an_end_is_not_read` | Calls |
| `test_a_seller_with_room_for_a_letter_out_of_sight_at_each_end_is_not_read` | Calls |
| `test_a_seller_that_the_game_may_have_shortened_is_not_read` | Calls |
| `test_a_seller_wider_than_its_box_gives_no_other_name` | Calls |
| `test_a_real_seller_moved_one_column_is_not_read` | Calls |
| `test_the_seller_s_blue_over_part_of_the_name_does_not_give_another` | Calls |
| `test_sellers_refused_by_the_centring_or_space_check_are_counted_and_logged_once_a_minute` | `player_shop.rs`, `refused_sellers_are_told_at_most_once_a_minute`; player_shop_seller says why each was refused |
| `test_a_seller_matching_no_text_is_counted_apart` | player_shop_seller "no letters" |
| `test_both_counts_are_logged_in_one_line` | `player_shop.rs`, `refused_sellers_are_told_at_most_once_a_minute` |
| `test_a_waiting_refusal_count_is_written_at_the_next_reading_a_minute_later` | `player_shop.rs`, `refused_sellers_are_told_at_most_once_a_minute` |
| `test_a_title_reaching_the_end_of_its_line_is_not_read` | Calls |
| `test_a_title_cut_off_at_a_word_space_is_not_read` | Calls |
| `test_a_title_is_read_only_where_the_game_starts_it` | Calls |
| `test_a_drawn_title_cut_off_at_a_word_space_is_not_read` | Calls |
| `test_white_over_a_title_s_first_words_does_not_give_the_rest` | Calls |

## tests/test_player_shop_browser.py

| Test | Where |
|---|---|
| `test_every_part_of_a_shop_in_plain_view_is_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_each_tier_of_a_scroll_is_told_by_its_picture` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_another_item_s_picture_names_no_tier` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_bundle_over_1_keeps_every_digit` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_the_scroll_bar_gives_its_place_or_nothing` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_list_too_short_to_scroll_is_known_by_its_grey_arrows` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_no_cover_gives_a_wrong_place_or_a_wrong_short_list` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_the_two_kinds_of_shop_are_never_taken_for_each_other` | player_shop_place "the other shop's coin"; Kept |
| `test_a_count_under_the_hand_is_never_read_short` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_nothing_over_a_shop_is_read_as_something_else` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_what_is_nearly_the_background_is_seen_over_a_name` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_price_whose_mesos_is_covered_after_the_m_is_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_the_hand_over_the_end_of_a_price_never_gives_another` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_price_line_whose_first_digit_is_hidden_is_not_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_name_whose_first_word_is_hidden_is_not_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_line_whose_beginning_is_hidden_is_not_read_in_the_game_s_own_pictures` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_line_whose_beginning_is_hidden_is_not_read_beside_a_cover_that_is_seen` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_every_seller_in_plain_view_is_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_seller_that_fills_its_box_is_read` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_seller_that_ends_in_its_box_s_last_column_is_read_from_a_browser` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_dark_strip_does_not_make_another_name_of_a_seller` | Calls; the same looks stand in player_shop_row, player_shop_seller and player_shop with a browser's pictures |
| `test_a_misread_picture_that_the_share_sends_again_never_enters_the_market_analyzer` | The market analyzer's part |
| `test_a_sale_in_a_short_own_shop_is_recorded_from_its_pictures` | The market analyzer's part |
| `test_the_command_compares_a_folder_with_own_captures_and_tells_no_player_s_words` | Not needed: it is of a tool |
| `test_a_recorded_shop_sent_by_a_browser_reads_as_the_recording` | Kept |
| `test_chrome_s_own_pictures_of_player_shops` | Kept |

## tests/test_player_shop_dragged.py

| Test | Where |
|---|---|
| `test_a_count_under_a_dragged_item_is_never_read_short` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_the_counts_that_the_sweep_found_read_short` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_count_is_never_read_short_with_the_hand_at_the_list_s_edges` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_name_and_a_price_under_a_dragged_item_are_read_right_or_not` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_scroll_dragged_over_a_scroll_of_another_tier_never_changes_it` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_an_empty_slot_under_a_dragged_item_is_no_row` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_no_price_has_so_wide_a_gap_as_an_empty_slot_must_show` | Not needed: it asks the font, not the reader |
| `test_the_owner_s_pictures_of_an_item_dragged_over_the_list` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_an_inventory_s_empty_slots_under_a_dragged_item_are_none_of_the_shop_s` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_box_over_a_row_s_text_does_not_end_the_list` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_box_with_an_empty_slot_s_colour_and_nearly_its_line_does_not_end_the_list` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_a_window_over_rows_and_an_item_held_there_lose_no_row` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_an_empty_slot_in_sight_is_known_beside_a_hand_that_drags_nothing_and_under_a_description` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |
| `test_the_hand_s_light_pixels_never_sell_a_row_nor_put_it_up_again` | Calls; player_shop "an item dragged over the rows"; player_shop_row "an empty place" |

## tests/test_player_shop_capital_i.py

Calls; player_shop_row "a capital i": `test_a_name_the_capital_i_rule_gets_wrong_is_read`, `test_a_read_row_whose_name_is_a_weapon_and_an_etc_item_gets_no_label`, `test_a_name_the_table_has_both_ways_stays_unread`, `test_no_drawn_name_with_an_l_or_an_i_reads_as_another_item`.

## tests/test_own_shop_button.py

| Test | Where |
|---|---|
| `test_the_button_says_whether_the_own_shop_is_open` | player_shop_button; Calls |
| `test_a_shop_without_either_button_says_nothing` | player_shop_button; Calls |
| `test_a_button_mostly_covered_says_nothing` | player_shop_button; Calls |
| `test_a_window_cut_off_above_the_button_s_end_says_nothing` | player_shop_button; Calls |
| `test_the_button_reads_from_a_browser_s_picture` | player_shop_button; Calls |
| `test_the_owner_s_recordings` | Kept |
| `test_the_opening_that_was_recorded` | Kept |
| `test_the_own_shop_shared_by_a_real_browser` | Kept |
| `test_the_button_reads_beside_a_seller_whose_name_fills_its_box` | player_shop_button; Calls |

## tests/test_shop_text_in_view.py

Calls; the last answer of player_shop_row: `test_a_row_without_its_count_has_its_text_in_view`, `test_a_name_that_no_table_has_is_in_view_too`, `test_a_window_over_any_column_of_the_text_is_seen`, `test_a_window_left_of_the_text_leaves_it_in_view`, `test_a_browser_s_picture_says_it_too`, `test_the_hand_at_the_row_s_end_hides_nothing_of_the_text`, `test_nor_does_it_over_the_last_letters_of_the_price`, `test_but_something_else_there_is_a_cover`.

## tests/test_shop_covers.py

| Test | Where |
|---|---|
| `test_the_scroll_s_count_is_read` | The inventory's part (`slots.rs`) |
| `test_the_scroll_s_count_is_read_in_a_browser_s_copy` | The inventory's part (`slots.rs`) |
| `test_the_hand_hides_a_digit_s_place_wherever_it_could` | The inventory's part (`slots.rs`) |
| `test_a_count_beside_a_scroll_is_never_read_short_under_the_hand` | The inventory's part (`slots.rs`) |
| `test_each_covered_row_reads` | Calls; player_shop_row "… under …" and "the hand" |
| `test_each_covered_row_is_unread_with_the_mac_s_letters` | Calls; player_shop_row "… under …" and "the hand" |
| `test_a_cover_that_could_hide_a_letter_is_refused` | Calls; player_shop_row "… under …" and "the hand" |
| `test_a_cover_after_the_text_is_read` | Calls; player_shop_row "… under …" and "the hand" |
| `test_a_price_is_read_from_its_whole_m_on` | Calls; player_shop_row "… under …" and "the hand" |
| `test_an_m_that_is_cut_is_no_m` | Calls; player_shop_row "… under …" and "the hand" |
| `test_what_is_no_price_is_not_read_before_a_cover` | Calls; player_shop_row "… under …" and "the hand" |
| `test_a_cover_in_front_of_the_price_leaves_it_unread` | Calls; player_shop_row "… under …" and "the hand" |
| `test_the_cover_s_own_ink_beside_the_price_changes_nothing` | Calls; player_shop_row "… under …" and "the hand" |
| `test_the_report_s_row_reads` | Calls; player_shop_row "… under …" and "the hand" |
| `test_real_covers_never_give_a_wrong_line` | Calls; player_shop_row "… under …" and "the hand" |
| `test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line` | Calls; player_shop_row "… under …" and "the hand" |

## tests/test_cape_count.py

| Test | Where |
|---|---|
| `test_the_real_list_reads_with_the_cape` | Calls |
| `test_each_count_beside_the_cloud_is_read` | The inventory's part (`slots.rs`) |
| `test_no_count_beside_the_cloud_is_read_short_for_it` | The inventory's part (`slots.rs`) |
| `test_one_other_pixel_in_the_next_digit_s_place_leaves_the_count_unread` | The inventory's part (`slots.rs`) |
| `test_the_kept_pictures_are_in_an_installed_copy` | Not needed: Rust has the pictures inside the program |

## tests/test_shop_row_covered.py

| Test | Where |
|---|---|
| `test_nothing_is_said_of_rows_that_were_read` | The NPC shop's: made.jsonl |
| `test_a_row_with_the_hand_over_its_text_is_covered` | The NPC shop's: made.jsonl |
| `test_a_row_with_something_over_its_text_and_past_the_row_is_covered` | The NPC shop's: made.jsonl |
| `test_a_row_under_a_see_through_description_is_covered` | The NPC shop's: made.jsonl |
| `test_an_unknown_colour_that_stays_inside_the_row_may_be_the_row_s_own` | The NPC shop's: made.jsonl |
| `test_a_row_whose_look_was_never_recorded_is_not_said_to_be_covered` | The NPC shop's: made.jsonl |
| `test_a_text_the_font_cannot_read_in_plain_view_is_not_covered` | The NPC shop's: made.jsonl |
| `test_a_white_text_the_font_cannot_read_in_plain_view_is_not_covered` | The NPC shop's: made.jsonl |
| `test_an_unreadable_row_with_the_hand_beside_its_text_is_neither` | The NPC shop's: made.jsonl |
| `test_a_row_wholly_under_a_box_is_never_said_to_be_in_plain_view` | The NPC shop's: made.jsonl |
| `test_an_unreadable_row_with_its_picture_under_a_box_is_not_said_to_be_in_plain_view` | The NPC shop's: made.jsonl |
| `test_a_player_shop_s_rows_that_were_read` | Calls; the second and third answers of player_shop_row |
| `test_a_name_no_item_has_in_plain_view_is_not_covered` | Calls; the second and third answers of player_shop_row |
| `test_a_sold_row_with_a_name_no_item_has_is_not_said_to_be_covered` | Calls; the second and third answers of player_shop_row |
| `test_a_name_no_item_has_is_not_said_to_be_covered_past_its_end` | Calls; the second and third answers of player_shop_row |
| `test_a_player_shop_s_line_under_something_is_covered` | Calls; the second and third answers of player_shop_row |
| `test_a_row_whose_name_is_covered_is_covered_also_when_its_price_reads` | Calls; the second and third answers of player_shop_row |
| `test_a_row_that_reads_says_that_something_lies_over_the_end_of_its_price` | Calls; the second and third answers of player_shop_row |
| `test_a_cover_after_the_whole_price_or_over_an_unread_row_covers_no_price_s_end` | Calls; the second and third answers of player_shop_row |
| `test_a_cover_right_against_the_whole_price_covers_no_price_s_end` | Calls; the second and third answers of player_shop_row |
| `test_the_to_sell_dialog_is_known_also_over_rows_that_read` | Calls; the second and third answers of player_shop_row |
| `test_a_count_under_the_hand_is_covered` | Calls; the second and third answers of player_shop_row |
| `test_recorded_rows` | Kept |

## tests/test_shop_empty_slots.py

| Test | Where |
|---|---|
| `test_empty_slots_are_known_under_a_description` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_a_slot_with_a_picture_is_a_row_that_does_not_read` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_a_slot_with_a_letter_in_sight_is_not_empty` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_the_pointer_s_black_outline_is_no_letter` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_an_empty_slot_of_the_inventory_over_the_list_is_none_of_the_shop_s` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_a_slot_whose_picture_is_partly_hidden_is_not_said_to_be_empty` | Calls; player_shop_row "an empty place" and "a place with … pixels of something" |
| `test_the_page_is_said_as_it_is_known` | The helpers' part |

## tests/test_measure_shop_bar.py

Not needed: it is of a tool: `test_it_counts_what_each_rule_reads_and_names_what_differs`, `test_a_known_place_belongs_to_one_picture_also_where_two_folders_have_the_same_file_name`, `test_folders_are_numbered_unless_their_names_are_asked_for`, `test_a_name_that_the_output_cannot_show_stops_nothing`, `test_same_bars_once_folders_left_out_and_crops_of_the_bar_alone`, `test_it_writes_no_crop_into_a_repository`, `test_made_up_bars_have_no_wrong_place`.

## Of these files, only what reads a player's shop

Calls, all of them: `test_shop_shortened.py`, `test_shop_slots.py`, `test_scroll_price_hover.py`, `test_tier_icons.py`, `test_curly_apostrophe.py`, `test_names_font.py`, `test_unread.py`, `test_plain_view.py`, `test_bold_edge.py`. Their other tests belong to the tables, the item descriptions, the helpers and the host.

## Limits that have cases of their own

Each stands at a limit on both sides, or as near as a picture comes. The fault was planted in Rust (`python tools/rust_faults.py player_shop shop_bar --book player-shop`, 635 faults), or for `BELOW` by hand, and noticed.

| Limit | Cases |
|---|---|
| `NEAR_LIGHT` in `lines_covered` (4), too large | player_shop_row "the price line … off": 3.5 and 4.1 brighter. Too small changes nothing: the row's lines were put into the row's own colours with the same limit before, so nothing between is left |
| `LEAST` (60) | shop_bar "60 pixels for the thumb", and 59 |
| `AGAINST` (8) | shop_bar "8 pixels against the thumb and 64 for it", and 63 |
| `BESIDE` (3) | shop_bar "20 pixels beside the thumb and 60 for it", and 61 |
| `COLUMN` (0.5) | shop_bar "a column beside the thumb that fits in 12 of 24 rows", and in 13 |
| `BELOW` (12) | player_shop "… its hand partly below the window": 7 is noticed by the count, 9 by the reason. 10, 11, and everything above 12 give the same answers in every picture that was tried, so that nothing holds them |
