# The Python tests of what a plugin draws, of the kit, and of what may be shown to somebody else

Where each test function of this part is covered. "Case" means a line of `ground.jsonl`; `f:` names its function. "Runner" and "set_aside" are Rust's own tests in `rust/plugin/tests/`. "Shared" are the
cases of `tests/ui_parts/*.json`, which all stand in the book, but for those of `refused.json` that go over a limit of a whole drawing: the host counts those (`rust/host/`).
`rust/dev/tests/repository/shared.rs` reads the files themselves too, all of them, so that a case added for the web library is asked of Rust.

## tests/test_ui_parts_kit.py

| Test | Where |
|---|---|
| `test_every_name_the_request_lists_is_in_the_kit` | f:plugin builds every part and shape by its name; `types::ui::check::TONES` |
| `test_each_part_s_message_leaves_out_its_defaults`, `test_shapes_and_line_as_before`, `test_numbers_at_the_bound_are_kept`, `test_rows_both_ways`, `test_a_row_asks_to_be_wrapped_only_when_told` | f:plugin "alone" |
| `test_a_wrong_field_raises_where_it_is_made`, `test_an_item_is_only_for_a_table_s_cell`, `test_a_cell_names_its_item` | f:plugin "alone"; f:check_panel "the item …". True as a number and 1.5 as an item cannot be written in Rust |
| `test_the_kit_loads_neither_the_icons_nor_opencv` | Not needed: the package `plugin` depends on neither, by its Cargo.toml |
| `test_two_things_with_one_id_are_refused` | f:plugin "… in the panel, … in the card" and "… on the web" |
| `test_input_page_chips_and_table_rows_reach_their_actions` | f:plugin "… used" |
| `test_the_draw_message_holds_parts_and_shapes_in_order` | f:plugin "groups", "alone" |
| `test_leafpeek_version_comes_from_hello` | f:plugin "an old host", "every message" |
| `test_the_part_tones_plugin_names_each_tone_on_each_part_that_draws_one`, `test_the_item_table_plugin_shows_each_way_an_item_can_stand_in_a_table` | Not needed: they look at two example plugins, which stay Python |

## tests/test_ui_parts_host.py

| Test | Where |
|---|---|
| `test_the_host_makes_each_view`, `test_the_host_refuses_each_by_position_never_quoting` | Shared; f:check_panel, f:check_shape, f:check_explains |
| `test_the_kit_makes_each_message_it_can` | f:plugin "alone" |
| `test_the_valid_cases_cover_…`, `test_the_refused_cases_cover_…`, `test_each_refused_case_s_marker_…`, `test_where_the_fault_is_a_text_…` | Not needed: they look at the shared files. `tests/test_answers_ground.py` asks the same of the book's own parts |
| `test_an_item_s_name_counts_among_the_letters_and_what_was_sent_is_not_changed` | f:check_panel "the item Red Potion" (the counts are in the answer); that nothing sent is changed holds by Rust's types |
| `test_today_s_line_without_a_colour_is_still_green`, `test_a_time_is_in_the_years_1_to_9999` | f:check_shape "6 whole"; f:check_panel "the time …" |
| The other tests of the file | The host's, the overlay's and the web page's parts: they start a host or a page |

## tests/test_ui_parts_display.py

| Test | Where |
|---|---|
| `test_the_reader_gives_each_display_case`, `test_the_display_cases_cover_the_number_bounds` | Shared; f:read |
| `test_numbers`, `test_prices`, `test_price_ranges_and_approximate_prices`, `test_the_half_way_cases_the_spec_names_are_there` | f:numbers |
| `test_ages`, `test_clocks`, `test_a_zone_this_computer_does_not_know_is_written_in_utc` | f:times. The zone's own offset is asked of the caller, so the names of zones are the caller's |
| `test_the_reader_never_raises` | f:read "odd", and `tools/answers_ground.py random` |

## tests/test_plugins.py

| Test | Where |
|---|---|
| `test_a_click_that_is_not_a_button_goes_to_on_click_and_a_button_wins` | f:plugin "… used" |
| `test_the_same_traceback_again_is_counted_not_printed`, `test_two_plugins_in_one_python_count_their_repeated_errors_apart` | Runner. The log has the error's kind and text where Python has a traceback |
| `test_finishing_a_plugin_twice_saves_once`, `test_run_hands_the_plugin_over_to_a_host_that_is_loading_it_and_reads_nothing` | Runner. In a browser the host calls `Runner` itself, so nothing is handed over |
| `test_plugin_on_given_an_old_event_name_says_the_new_one` | Not needed: a plugin in Rust names no kind of event in its code. What plugin.yaml names is the host's part |
| `test_two_names_are_the_same_once_every_capital_i_is_a_lowercase_l` | f:same_name |
| `test_set_aside_moves_a_file_to_a_free_name_and_never_replaces_one`, `test_set_aside_moves_companions_to_the_same_new_name` | f:set_aside, on the disk and in memory |
| `test_set_aside_moves_the_file_back_when_a_companion_cannot_be_moved`, `test_set_aside_takes_the_next_name_when_another_program_made_it_meanwhile` | set_aside |
| `test_set_aside_reports_both_errors_when_a_move_cannot_be_undone`, `test_set_aside_without_…`, `test_a_move_without_os_link_…`, `test_an_attribute_error_from_os_link_itself_is_passed_on` | One move of a file is `Files::move_new`: `rust/files/` |
| The other tests of the file | The host's part |

The messages of `types::protocol::send` are f:message: Python's own code sends each of them there to a pretended program. The values in them are f:value, one of each kind that a reader gives. A word that a newer host sends and this kit does not know (a tab, a category, a server, a kind of gain, a gender, a reason, a kind of event) is kept as text, as in Python: f:value "… with another …" and f:plugin "words of a newer host".

## tests/test_unread.py

| Test | Where |
|---|---|
| `test_what_is_not_declared_is_left_out_and_loses_no_reading`, `test_what_is_no_list_of_parts_loses_no_reading`, `test_a_panel_s_odd_answer_loses_no_picture`, `test_a_reader_of_an_extension_that_declares_nothing_says_nothing` | What does not fit the types, such as text of the game or no list, cannot be written. All else that a panel does not declare (`Panel::reasons`), a number too, is left out in `analysis::passed_on`: `what_a_panel_does_not_declare_is_left_out_and_the_log_says_so_once` in `rust/engine/tests/running.rs`. A reader's own word that was forgotten there would be missing in the books' pictures |
| `test_a_declaration_that_says_nothing_certain_is_refused_when_it_is_made` | `types::rules`, `Reasons::fault` |
| `test_two_readings_are_equal_whatever_they_say_of_unread_parts` | `types::readings`, a test of the same name |
| `test_an_extension_can_be_a_key` | Not needed: nothing in Rust takes an extension as a key |
| The other tests of the file | The readers' and the engine's parts |

## tests/test_showable.py

"Book" is `showable.jsonl` with its pictures. Its function `showable` asks which places are shown and hidden, with one small place for the pieces in plain view, which have a book of their own (`overlay.jsonl.gz`, f:pieces).
`page` goes the whole way, from the bytes that a page's worker gives to the text that it is told, with the real pieces: `web::page::Page` in Rust, `BrowserReader` in Python. `counts` reads the covered picture again and counts.
"Chance" are the pictures of `tools/answers_showable.py more`. `rust/dev/src/showable.rs` has the test `a_picture_for_somebody_else_holds_no_name`: two pictures that differ in the names alone show the same, pixel for pixel.

| Test | Where |
|---|---|
| `test_no_name_of_a_shop_or_of_the_character_stays_wherever_the_window_is`, `test_no_name_stays_where_a_shop_and_the_inventory_lie_over_each_other`, `test_of_a_shop_whose_marks_are_all_covered_…` | Book "shop", "shop-cut", "shop-top", "no-coin", "no-arrow", "no-arrows"; f:page; the Rust test; chance |
| `test_the_name_of_an_item_s_maker_does_not_stay_over_a_part_that_is_shown`, `test_the_name_of_a_worn_item_s_maker_does_not_stay` | Book "maker", "no-maker", "maker-…"; the Rust test; chance |
| `test_a_description_that_is_not_found_covers_the_whole_part_it_lies_over` | Book "no-dot", "strip-…", "less-…" |
| `test_another_window_with_a_shop_s_coin_shows_nothing_of_itself` | Book "no-arrows", "no-tabs", "tabs-…", "one-arrow-…" |
| `test_without_the_status_bar_the_known_names_are_covered_all_the_same` | Book "no-bar", at normal and at double size |
| `test_the_places_lie_in_the_picture_and_are_whole_numbers` | Book "shop-cut", "shop-top"; whole numbers by their type |
| `test_a_picture_with_nothing_of_the_game_shows_nothing` | Book "noise" |
| `test_a_failed_search_for_any_panel_gives_nothing`, `test_more_boxes_than_the_game_draws_give_nothing` | Not in the book: Python's tests put a fault into the search. In Rust both are one line of `showable` each, read by eye. When the pieces of one panel cannot be told: `in_browser::tests` in `rust/host/` |
| `test_the_covered_picture_reads_as_the_whole_one`, `test_outside_the_shown_parts_there_is_one_colour`, `test_a_description_covers_the_pieces_…`, `test_each_panel_is_shown_in_part_or_left_out`, `test_the_shown_part_of_a_shop_…` | f:counts, f:page |
| `test_the_owner_s_pictures_read_the_same_…`, `test_the_lines_with_a_maker_in_the_owner_s_pictures_are_covered` | The command below |

The pictures of the owner, in Rust and in Python: from the top of the repository, with the program built by `cargo build --profile books -p leafpeek-dev`,

    python tools/answers_showable.py kept rust/target/books/leafpeek-dev 4

It only reads `~/LeafPeekData`, writes nothing, and prints counts alone. `4` takes four times as many pictures as the tests do. On 27 December 2026: 120 pictures of three folders, all places, counts and whole ways equal;
336 names read in the pictures, none in what is made of them, and no value reads otherwise there. The test of the maker's lines looks for orange ink by itself; here its places are compared, not the ink.

## tests/test_overlay.py

`test_a_wrong_shape_is_a_mistake_in_the_drawing`, `test_text_can_have_a_solid_backing_of_a_colour_checked_like_its_own`, `test_a_plugin_s_shapes_keep_the_protocol_s_fields_only`: f:plugin "alone", with the shapes `Box` and `Text`.
That such a shape cannot have a field that the protocol lacks holds by Rust's types. All others are about the overlay's window and its own shapes: `rust/system/` and `rust/overlay/`.

## Planted faults that nothing notices

`types` and `plugin` with `ground.jsonl` (804 planted):

- `types/src/json_reader.rs`: the reader of JSON, which has its cases in `host-loop.jsonl`.
- `plugin/src/errors.rs` 70 to 80, `types/src/rules.rs`, `types/src/repr.rs`: Rust's own tests ask them. `plugin/src/errors.rs` 46: an error's text always has a space, so neither 0 is reached.
- A default that is the same as the value left out (`ui/read.rs` 53, 106, 262), a second check behind the first (`ui/read.rs` 222, `ui/check/fields.rs` 111, `plugin/src/storage.rs` 38), and steps in the sum of a date or a price that give the same (`ui/format.rs`).
- `State::at`, `Around::for_tests`, `Object`'s equality and `bits.rs`: for tests, or for other books. `is_number`: for the host.

`reader/src/showable.rs` with its book: 209 planted, and each that is not noticed has its reason here. In none of them more could be seen than now.

- `blocks` (both numbers): `cut` ends at the picture's edge and `halved` leaves out an odd row or column, so more room is the same room.
- A tab's 1 x 1 place made larger: only its first pixel is looked at.
- `rows` and `columns` of the coin's places, one more: a coin that the picture's edge cuts has another size, and never counts.
- ANY_COIN stands twice in one line, the first time to give up early: either one larger is stopped by the other. `<=` for `<` there: OpenCV rounds, so no case can stand on the limit, and one that did would be covered as well.
- The neighbourhood of a coin (its four 2s, and `best`): two coins up to 3 pixels apart differ from each other by 7,407 at least. For both to be nearer than 1,000 to the same pixels, it could be 4,000 at most. So there is never a second one, and
  the rule does nothing, in Python too.
- How far around a coin that of the game's own shop is looked for (3, 6, and the first and last place): it lies 2 columns and 2 rows further in, where the two differ by 139. At any other place they differ by more than 4,200, too much for both to be near.
  `<` for `<=` there: the two are never equally near but by rounding.
- `every > 0`: without pixels the share is no number, and no number is below NO_BOX. One pixel alone cannot be there, since the dot has more of its box beside it.
- A piece smaller than STRIP: `eroded` finds nothing in it either. As wide or high as STRIP exactly: a window whose coin or title is in the picture always shows more than that of the part looked at.
- `along`: a length is never below nothing. `parts.retain`: between the holes and the edges are 9 columns at least, and a part without width is left out by `in_the_picture` too.
- Without the first question of `by_arrows` the search finds no end, which counts as noticed.
