# The Python tests of the last tools

Where each test function of `learn_pictures.py`, `cut_pointer_hand.py`, `rust_faults.py` and `readme_pictures.py` is covered. "Case" means a line of `cutting.jsonl.gz`, which `leafpeek-dev cutting` plays: each runs the command on made-up recordings and compares what it prints, its exit code and every file.

## tests/test_learn_pictures.py

All of it is in the cases of `learn-pictures`, whose pictures are drawn with this file's own helpers: `test_the_first_picture_without_the_hand_is_kept`, `test_a_known_item_always_under_the_hand_gets_no_picture_and_is_named`, `test_a_new_shop_item_always_under_the_hand_is_not_added`, `test_a_picture_under_the_hand_still_shows_that_two_items_share_it`, `test_a_frame_is_halved_exactly_when_the_engine_halves_it`. `test_the_places_are_the_tool_s` is not needed: the command takes the places from the readers themselves.

## tests/test_pointer_hand.py, the cutting tool

The cases of `cut-pointer-hand`: `test_the_cutting_tool_knows_each_form_by_what_it_sees`, `test_the_cutting_tool_keeps_the_hand_with_the_mouse_picture_as_a_form`, `test_the_check_tells_a_different_mouse_picture_from_the_known_one`, `test_the_check_tells_a_different_mouse_picture_without_the_uncovered_hand`. The rest of the file asks the readers: `tests-inventory.md`.

## tests/test_rust_faults.py

Each has a test in `rust/dev/src/faults/tests.rs` with the same examples and nearly the same name. `the_words_are_places_and_options` is new there.

## tests/test_readme_pictures.py

In `rust/dev/src/making/readme/tests.rs`:

| Test | Where |
|---|---|
| `test_each_picture_in_the_readme_is_there_and_says_what_it_shows` | `each_picture_in_the_readme_says_what_it_shows`; that it is there: the next one |
| `test_the_folder_holds_the_readme_s_pictures_alone_and_none_is_too_large` | `the_folder_holds_the_pictures_of_the_readme_alone_and_none_is_too_large` |
| `test_the_made_window_is_read_whole_and_only_invented_names_are_kept` | the same name; the sellers in the database are not asked, since the market's writer can only write the names in its list |
| `test_what_a_picture_of_the_game_covers_is_full_black_and_the_rest_is_kept` | the same name. New: `one_pixel_in_a_box_that_is_not_black_is_found` and `a_picture_that_the_boxes_do_not_fit_is_not_given_out`, which the command itself asks before it draws anything |
| `test_a_picture_of_the_game_says_which_recording_is_missing` | the same name |
| `test_a_saved_picture_holds_nothing_but_the_picture` | `a_saved_picture_holds_nothing_but_the_picture_and_is_not_too_large` |
