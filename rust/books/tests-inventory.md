# The Python tests of the inventory, the hand, slots, and the tables of items and of shared pictures

Where each test function of this part is covered.

- "Case" means a line of `inventory.jsonl`; `f:` names its function, and the words after it are in the case's name.
- `functions.jsonl` is the trial's book.
- "Asked" means that `tools/answers_inventory.py tests <file>` writes down everything the test asks of the inventory's reader, the counts, the bands, the hand's search, the scroll bar and the title, with Python's answers, and Rust gives the same. Of each test at most 200 questions to each function are written down. Where a test puts other tables in the place of LeafPeek's, Python is asked again with its own. That file stays outside the repository.
- "Unit" means a test in Rust with the name that follows.

## tests/test_inventory.py

Asked: all of them, with the recorded pictures that they use. Besides:

| Test | Where |
|---|---|
| `test_slots_are_read_wherever_the_window_is` | f:read_window "the whole window"; f:located |
| `test_thousands_of_an_item` | f:read_window (2000 Orange Potions); f:counted "2000" |
| `test_an_unknown_item_and_a_closed_window` | f:inventory_slot "unknown"; f:located "none" |
| `test_the_mouse_on_the_end_of_a_count_never_makes_it_shorter`, `test_a_count_under_the_pointer_is_not_read_short`, `test_a_count_whose_next_digit_the_hand_hides_is_never_read_short`, `test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot` | f:counted "the hand at"; f:inventory_slot "under" a form |
| `test_a_picture_is_found_wherever_it_is_exact`, `test_the_recorded_tabs`, `test_covered_counts_are_not_read_shorter_and_moved_shops_are_read` | Asked |
| `test_an_inventory_from_a_browser_is_read_in_full`, `test_at_normal_size_a_browser_s_picture_has_no_start`, `test_without_being_told_it_came_from_a_browser_its_near_colours_are_not_read` | f:read_window "sent" |
| `test_the_engine_finds_the_start_and_names_every_item_there` | The start: the engine's list. The names from every start: f:inventory_slot "sent"; unit `each_kept_picture_is_nearest_to_itself_from_every_start` |
| `test_the_mouse_over_part_of_an_item_is_weighed_against_its_picture_as_sent` | f:nearest "Pet Food under the hand"; f:inventory_slot "pixels of the hand's colour" |
| `test_an_unknown_item_in_plain_view_is_not_covered`, `test_an_item_s_outline_and_shadow_over_its_frame_do_not_cover_it`, `test_an_unknown_item_under_the_hand_is_covered`, `test_an_item_wholly_under_a_box_is_never_said_to_be_in_plain_view`, `test_an_item_with_one_side_of_its_frame_under_a_box_may_be_covered`, `test_an_item_with_a_corner_under_a_box_may_be_covered`, `test_an_item_under_a_hand_of_a_form_never_recorded_is_not_said_to_be_in_plain_view`, `test_a_named_slot_and_an_empty_one_do_not_say_whether_they_are_covered` | f:inventory_slot "unknown", "its left side covered", "the hand"; unit `a_slot_is_empty_or_unknown_and_an_unknown_one_says_whether_it_is_covered` |
| `test_real_slots_from_chrome_on_windows_are_named_by_learned_pictures`, `test_two_items_that_a_browser_cannot_tell_apart_are_both_left_unnamed`, `test_an_item_in_a_flashing_tab_is_learned_and_named` | f:nearest "learned", "two learned pictures"; what is learned: the engine's list |
| `test_a_name_of_two_categories_is_named_within_the_chosen_tab` | f:inventory_slot; f:table "tabs" |
| `test_the_chosen_tab_is_told_while_it_flashes`, `test_the_chosen_tab_is_told_while_it_flashes_in_a_browser`, `test_the_owner_s_reports_while_the_etc_tab_flashes` | f:inventory_tab; unit `exactly_one_tab_must_be_chosen` |
| The nine tests of the scroll bar, from `test_the_scroll_bar_says_which_part_of_the_tab_is_in_sight` to `test_the_recorded_parts` | f:read_window with `inventory_part` |
| `test_the_part_is_not_announced` | f:panel |

## tests/test_browser_cooldown.py and tests/test_cooldown.py

Asked: all of them. Besides: f:cooldown_top; f:counted; f:nearest "a band from"; f:inventory_slot "on cooldown". What is learned in play (`test_a_learned_item_is_named_under_a_band_and_one_without_a_name_stays_unnamed`, `test_a_learned_picture_without_a_name_stops_a_shipped_one_from_naming_a_slot_under_a_band`): f:nearest "learned, on cooldown"; the rest is the engine's.

## tests/test_shared_pictures.py

| Test | Where |
|---|---|
| `test_when_a_picture_s_name_counts`, `test_every_picture_of_the_list_belongs_to_different_items_of_the_table` | f:table "tabs", "names"; f:same_picture |
| `test_a_curly_apostrophe_is_no_other_item`, `test_the_kinds_of_apostrophe_are_no_contradiction` | f:item "Zelya's Golden Statue" with both; the contradiction: the engine's list |
| `test_without_the_list_names_are_given_as_before` | Not needed: the list is built into the program and cannot be missing |
| `test_a_shipped_picture_in_the_inventory`, `test_a_shipped_picture_in_a_browser_s_picture` | Asked; unit `a_name_that_several_items_of_the_tab_share_is_not_given` |

The rest, from `test_a_learned_picture_of_an_item_that_shares_it_gives_no_name` on, asks what is learned and taken away (`leafpeek/engine/learning.py`, `leafpeek/tables/seen.py`): the engine's list.

## tests/test_one_pointer_finder.py

| Test | Where |
|---|---|
| `test_a_piece_of_the_picture_knows_its_place_and_a_copy_does_not`, `test_a_piece_of_a_wider_picture_past_this_one_s_edge_has_no_place` | Not needed: a Rust view always knows its place in the picture that it was cut from, and a copy is a picture of its own |
| `test_a_window_searched_after_the_pointer_was_found_is_not_searched`, `test_a_second_whole_hand_in_a_later_window_is_not_looked_for` | f:hands_in_turn "two hands, one in the first window" |
| `test_the_next_window_gets_the_part_of_the_hand_its_own_search_would_find` | f:hands_in_turn; unit `one_whole_hand_is_given_from_window_to_window` |
| `test_on_black_each_window_gets_the_pointer_s_part_of_what_its_own_search_finds`, `test_on_black_the_first_window_too_gets_only_the_pointer` | f:hands_in_turn "over black" |
| `test_a_hand_cut_by_the_picture_s_edge_is_not_shared` | f:hands_in_turn "at -4, 20" |
| `test_every_window_is_searched_in_a_browser_s_pictures_and_in_copies` | f:hands_in_turn "sent" |
| `test_sharing_can_be_turned_off` | f:dragged with `alone` |
| `test_two_whole_hands_share_nothing` | f:hands_in_turn "two hands" |
| `test_analyse_gives_its_readers_the_picture_and_one_search`, `test_a_doubled_interface_shares_through_the_halved_picture` | The book `made.jsonl` |

## tests/test_pointer_browser_search.py

Asked: all that ask `pointer.search`. `functions.jsonl`, f:hands has the limits and the forms that fit equally well. Not needed, since they hold Python's way of searching and not an answer: `test_correlations_a_little_off_whole_numbers_change_nothing`, `test_the_transform_s_counts_are_the_correlations`, `test_a_window_with_a_hand_over_it_needs_no_correlation`, `test_a_counts_column_with_no_hand_needs_at_most_two_correlations_a_form`, `test_counting_one_placement_gives_the_correlation_s_count`, `test_a_counts_column_is_searched_quickly`.

## tests/test_pointer_hand.py

| Test | Where |
|---|---|
| `test_the_nine_forms_are_there`, `test_each_form_is_a_whole_hand`, `test_each_form_is_where_it_was_recorded` | The files are Python's own; that each is found: unit `each_form_is_found_inside_a_window_and_over_its_edges` |
| `test_the_hand_s_colours_are_those_of_its_pictures`, `test_the_colour_checks_count_the_creams_and_one_colour_the_hand_does_not_have` | f:constant in `functions.jsonl` |
| `test_the_hand_is_found_wherever_it_is_over_a_slot`, `test_nothing_is_found_in_the_kept_item_pictures`, `test_in_a_browser_s_pictures_only_the_best_fitting_of_overlapping_placements_is_kept`, `test_a_flat_pale_area_is_not_the_hand`, `test_the_mouse_picture_alone_is_not_the_hand`, `test_an_empty_inventory_from_a_browser_has_no_hand` | Asked; f:hands in `functions.jsonl` |
| The seven tests of counts, from `test_a_count_is_never_read_short_with_the_hand_s_shape_given` to `test_a_count_at_the_window_s_edge_under_a_dragged_item_is_never_read_short`, and `test_the_open_hand_was_read_short_without_its_shape` | Asked; f:dragged |
| `test_the_inventory_s_reader_looks_for_the_hand_beside_its_window`, `test_an_inventory_at_the_picture_s_edge_has_its_hand_found_too` | f:read_window "closed at column"; f:dragged; unit `a_closed_hand_beside_a_window_covers_what_its_item_can_reach` |
| The five tests of the cutting tool and of the check | Not needed: they are of `tools/cut_pointer_hand.py`, which stays in Python until its own part |
| `test_the_first_test_finds_what_a_search_in_full_finds`, `test_the_counts_inside_an_area_are_those_of_a_correlation_over_it` | Not needed: Python's way of searching |

## tests/test_items.py and tests/test_game_tables.py

| Test | Where |
|---|---|
| `test_the_table_is_sound`, `test_several_items_share_a_name_only_when_their_ids_differ`, `test_a_shortened_name_and_the_whole_one_are_the_same_item`, `test_an_item_is_recorded_once_whatever_its_category` | f:table: Rust has the same table, item by item; f:item. The list of unknown items: the engine's list |
| `test_an_item_is_identified_by_its_whole_or_shortened_name`, `test_a_shortened_name_of_two_items_is_not_guessed` | f:item; f:shown_anywhere in `functions.jsonl` |
| `test_items_and_maps_are_found_by_part_of_their_name` | The host's search, not this part |
| `test_no_picture_as_sent_is_made_or_used_unless_the_start_is_off`, `test_the_limits_are_those_of_the_start` | f:nearest, for each start and at each limit |
| `test_learned_pictures_as_sent_are_made_once_for_each_start_and_only_new_ones_when_more_are_learned` | By `ItemPicture` itself: each picture keeps its own forms as sent |
| `test_each_kept_item_picture_is_named_by_its_fingerprint_and_is_in_the_table`, `test_a_kept_picture_once_its_recorded_count_is_cleared_shows_no_digit`, `test_no_kept_picture_shows_the_pointer_s_hand`, `test_a_count_drawn_over_a_cleared_kept_picture_is_read` | f:table "pictures"; Asked |
| The tests of lists and of learned pictures on the disk, from `test_each_unknown_item_is_listed_once_until_it_is_in_the_table` on | The engine's list (`leafpeek/tables/seen.py`) |
| In test_game_tables.py: names, genders, ids, pages on OSMS's site, cash items | f:table, which compares each of them for every item; f:by_id |

## tests/test_item_icons.py

| Test | Where |
|---|---|
| `test_which_picture`, `test_a_name_that_has_gained_an_item_since_the_list_was_made_shows_none`, `test_a_straight_apostrophe_finds_a_name_written_with_a_curly_one`, `test_the_shipped_list_fits_the_item_table` | f:table "ids", "names", for every id and every name; f:item |
| `test_without_the_list_only_shared_names_lose_their_icon` | Not needed: the list is built in |
| The four tests of the command (`test_the_command_…`, `test_it_says_what_changed_…`, `test_a_repository_that_cannot_be_used_…`) | Not needed here: the command that makes the list is not this part |

## tests/test_chrome_like.py

`test_leafpeek_s_own_pictures_as_sent_are_those_of_the_tests_helper`: f:nearest from each start. The pictures themselves are compared on one computer alone (f:as_sent, not in the book, since OpenCV's last digits are part of them). The other tests are of the tests' own helper.

## Planted faults that nothing notices, and why

`python tools/rust_faults.py inventory slots pointer items item_pictures icons colours --book inventory --book descriptions`: 937 faults planted, 803 noticed. (The first run, with the inventory's book alone and the 956 pictures as Chrome sends them besides, f:as_sent, outside the repository, noticed 782.) The rest:

- **They change no answer.** The number that stands for an unknown start in the memory's key; the room kept for a list or in the memory of answers; a mask's 255 or 254; what stands in a list before it is filled, or for an empty one; a part of the window that is cut a little larger than what is looked at; an outline of a side that lies outside the window, where nothing is seen; 0.48 or 0.5 of 32 pixels, which both ask for 16.
- **A first, quicker test whose places are all tested in full afterwards**: in `pointer.rs` the two early exits when the whole window has fewer than 8 pixels of the hand's colours, the share 1.0, the dark limit, and the limit of near colours a step up. The full tests ask for 8 of a form's own pixels again: f:hands_in_turn "too few of its own pixels in sight" (made after that run; planted by hand, 8 as 7 is noticed).
- **A size that is compared although only one can come**: the pieces of the scroll bar, the cape's picture, the tiers' icons.
- **In the game's own pictures, the rule on the hand's colours beside a blue** (`slots.rs`, `!browser ||`): there a pixel beside a blue does not count for the hand at all.
- **The cape's picture beside a count** (`known_plain`): in a browser's picture, and outside its columns, the answer is the same with it and without it.
- **As Chrome sends a picture** (`as_sent`): rows and columns made round the picture that are cut off again.
- **The rows below the window** in which the inventory's reader looks for the hand (0): f:dragged has them with other numbers.
- **Asked for by other parts**: `lies_on` in `pointer.rs` is asked for by the descriptions, whose book notices every fault in it. Of the inks (`in_inks` in `colours.rs`) it notices all but one, that an ink which must be redder also fits a pixel as blue as it is red: unit `an_ink_that_must_be_redder_does_not_fit_a_pixel_as_blue_as_it_is_red`. `restored` and `restored_by_rows` are asked for by a player's shop, whose book notices all eight faults in their rules.

`SOLID_COMPARED` (40) is held by f:cooled_alike and f:engine_learner with 39 and 40 pixels. No kept picture comes near it (under a band from any row, fewer than 34 or more than 46 of its pixels are compared), but an item learned in play can.

The memory of slots (`whole_slot`) is held by f:slot_in_turn, which asks about the same pixels several times with one memory. Its key was planted with one part left out at a time, by hand, since the tool does not plant that: the column, the row, the tab, the start's row, its column, the hand's mask, and whether the picture is a browser's. Each was noticed.
