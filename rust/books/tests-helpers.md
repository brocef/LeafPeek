# The Python tests of the helpers and of the tables of maps and equipment

Where each test function of this part is covered. `tools/answers_helpers.py` runs the Python tests, writes down what they hand to a helper, and asks Python again with those steps alone. So a case is named after its test: `test_presence: test_two_minutes_without_a_sign`, and after its parameters where it has some.

Of a test with many parameters `helpers.jsonl` has two cases at most for each helper, spread over all of them. `answers_helpers.py tests <file>` writes every one. Sequences for `Gains` without a single message are left out in the tests of other helpers. A case says more than the test: after each step it has all that can be asked, not only what the test looks at. Where a test counts something else as well, it stands below.

## Covered by cases of their own name

| File | Tests | Not covered so |
|---|---|---|
| `tests/test_remembered.py` | 81, f:helper_remembered | none |
| `tests/test_shop_slots.py` | 18, f:helper_slots | none |
| `tests/test_presence.py` | 16, f:helper_presence | `test_other_areas_come_and_go` |
| `tests/test_stretches.py` | 3, f:helper_stretches | none |
| `tests/test_covered.py` | 15, f:helper_covered | `test_two_known_key_fields_that_differ_refuse`, `test_every_plugin_can_reach_it` |
| `tests/test_helpers.py` | 71, f:helper_events, f:helper_rate | `test_an_unknown_helper_is_refused` |
| `tests/test_gains.py` | 39, f:helper_events | `test_the_messages_of_a_recording_are_counted_once`, `test_no_single_missing_picture_changes_the_total` |
| `tests/test_gains_names.py` | 10, f:helper_events | the five below |

`tests/test_helpers.py` and `tests/test_gains.py` play whole observations through the engine. The cases have what the engine gave to each helper; what the engine itself does with an observation belongs to the engine's list.

## The others of these files

| Test | Where |
|---|---|
| `test_other_areas_come_and_go` | The book leaves out areas that no sign asks for. An area that is no window is in f:helper_presence "evening …" (`exp`) |
| `test_two_known_key_fields_that_differ_refuse` | The same list as in another test of the file, so it is there once |
| `test_every_plugin_can_reach_it` | Not needed: `helpers::covered` is public, or the plugins do not build |
| `test_an_unknown_helper_is_refused` | The engine's: it looks up the names |
| `test_the_messages_of_a_recording_are_counted_once`, `test_no_single_missing_picture_changes_the_total` | They need the owner's recordings and are left out on purpose (`owner_data`). f:helper_events "messages of evening …" has messages that fade, are hidden and misread |
| `test_which_names_are_alike`, `test_a_letter_misread_twice_is_alike_when_one_letter_can_give_both`, `test_items_of_two_categories_are_not_alike` | `alike` belongs to the gain messages. What `Gains` makes of names that are alike: the other cases of the file |
| `test_two_names_the_table_has_are_never_alike_though_light_could_change_one_into_the_other` | The same; it changes the table of items, which Rust has fixed |
| `test_the_helpers_run_with_the_letters_of_the_picture` | The engine's. That `Gains` compares with them: the `letters` of f:helper_events |
| `tests/test_remembered_on_real_pictures.py` | Needs the owner's pictures; not compared here |

## The tables: tests/test_game_tables.py and tests/test_curly_apostrophe.py

| Test | Where |
|---|---|
| `test_maps_are_found_by_id_and_title` | f:table_map, f:table_titled, f:table_maps (every map) |
| `test_the_equipment_table_holds_the_blue_avenger_and_its_scrolls` | f:table_equipment (every piece), f:table_scrolls_for (every kind) |
| `test_blue_moon_is_two_items_until_its_type_is_known` | f:table_equipment_of "Blue Moon", f:table_same_builds (every pair of one name) |
| `test_what_the_tables_show_of_each_shared_name` | f:table_shared (every name of the items) |
| `test_what_made_up_tables_show_of_a_shared_name` | Not covered: it puts other tables in place, and Rust's are fixed when it is built. Some answers of `shared` come only from tables that the game does not have; with the present ones every name is compared |
| `test_every_description_type_has_a_kind_with_equipment` | f:table_kind_of_type (every type, and none) |
| `test_every_pinned_equipment_description_fits_the_table` | Not needed: it compares the descriptions' tests with the table's file, which both languages read |
| `test_the_tables_are_complete`, `test_the_tables_hold_only_facts`, `test_the_three_generated_tables_are_of_one_run`, `test_nothing_that_leafpeek_gives_out_holds_or_names_niadb_s_data` | Not needed: they look at the files, which stay |
| `test_a_title_drawn_with_a_straight_apostrophe_finds_its_map`, `test_a_title_is_found_with_either_apostrophe` | f:table_titled, every title with a curly apostrophe, in both spellings |
| `test_a_title_with_another_mark_in_the_apostrophe_s_place_finds_no_map` | f:table_titled "Zelya.s Home", "Zelyas Home", "Zelya`s Home" |
| `test_no_equipment_has_a_curly_apostrophe` | f:table_equipment |
| All others of the two files | They belong to the table of items, the readers, the learning or the Market Analyzer |
