# What the other lists only pointed at

On 28 December 2026, before Python was deleted, each Python test function was looked for by its name in the lists, in the books, and among the tests in Rust and for the web. Of 7,145 outside of `test_answers*.py`, 4,814 stand in a
list, 852 in a book and 51 have the name of a test. The other 1,428 are covered by a row for many ("all but …", "38 of 42", "Calls", "Drawn"), or a list said that they belong to another part. This file says for those of the second kind where they are.

"Pictures" below means: the test hands whole pictures to the reader, and all of those were compared; the last section has the counts.

## The pace, and what follows the game

| Tests | Where |
|---|---|
| `test_channel_hurry.py`: the pace before, during and after | `engine/tests/running.rs`: `pictures_come_twice_as_often_while_the_channels_are_shown`, now also with a pace chosen meanwhile and a picture of an unknown size; Runs (`hurry`) |
| `test_pictures_handed_over_or_recorded_keep_their_pace` | By the trait `FrameInput`: `hurry` does nothing unless an input has its own |
| `test_the_player_s_setting_stays_in_the_file_and_on_the_displays` | By reading: the engine tells the faster pace to the input alone (`Core::hurry`), and no setting is touched. What a setting does: `settings.jsonl.gz` |
| `test_the_kept_seconds_hold_twice_as_many_pictures_and_no_more` | `recordings.jsonl.gz`: what is kept goes by the time of a picture, not by how many there are |
| `test_picture_rate.py`: the setting, its usual number for each host, `auto` in the file, a value that does not fit | `settings.jsonl.gz` (44 cases with it), `host-loop.jsonl` (60) |
| `test_picture_rate.py`: when a visit to a shop ends | `market-visits.jsonl.gz` |
| `test_the_commands_that_follow_the_game_read_the_chosen_number`, `test_the_commands_that_follow_the_game_take_that_many_pictures` | `leafpeek/tests/run.rs`: `the_commands_that_follow_the_game_take_as_many_pictures_as_the_player_chose` |
| `test_capture_loop.py` | `commands.jsonl.gz` "record …", `making.jsonl.gz` "collect, …" (a window that comes later, goes and comes), and `engine/tests/running.rs`: `the_capture_keeps_the_pace_that_holds_and_searches_every_two_seconds` |
| `test_whereabouts.py`, the 16 others | The recordings of logins: tests-before-play.md, "Real screens". What the engine makes of them: `engine_whereabouts` (224 cases) |

## Readers

| Tests | Where |
|---|---|
| `test_party_quest_reading.py` | Pictures; names of an item with a shared picture, under the hand and beside a description: `inventory.jsonl` f:inventory_slot, f:dragged, f:slot_in_turn, f:nearest; `engine.jsonl.gz` f:engine_pointing |
| `test_unread.py` | Pictures: why a part does not read is a part of each answer that is compared, with its place. `descriptions.jsonl` f:why_no_line, f:goes_on; `player-shop.jsonl`; what the engine keeps of it: Runs |
| `test_tier_icons.py`, `test_shop_shortened.py` | Calls; `reader/src/tables/items.rs`: `the_tiers_icons_are_those_that_their_table_states`, `names_are_found_whole_shortened_and_by_a_scroll_s_icon`; f:shown_anywhere (749 names) |
| `test_curly_apostrophe.py` | f:shown_anywhere, f:item; pictures; the commands and the Market Analyzer's search: `commands.jsonl.gz`, `market-store.jsonl.gz` |
| `test_windows_bold.py` | Drawn; `making.jsonl.gz` "description-font, …" |
| `test_font_sets.py` | `picture/src/letters.rs`: `windows_letters_lie_over_the_shared_ones`, `every_file_gives_its_letters`; `making.jsonl.gz` "minimap-font, for windows", "description-font, the first letters". Not needed: loaders and memories that are switched while Python runs. In Rust the set of letters is an argument, and a text that a set cannot draw is left out when its table is made |
| `test_inventory.py`, the scroll bar | f:inventory_tab, f:located, f:read_window |
| `test_game_tables.py` | f:table and the `table_…` functions of `helpers.jsonl`; `dev/tests/repository/tables.rs`: `the_tables_are_whole_and_hold_only_facts`, `every_item_seen_in_the_game_is_still_named` |

## Files that the web tests share

The web library's tests, and those in a browser, read files that Python wrote or held to its own answers. In Rust:

| File | What asks it |
|---|---|
| `tests/ui_parts/valid.json`, `refused.json`, `display.json`, `formats.json`; `tests/overlay_link/examples.json` | `dev/tests/repository/shared.rs`; the clocks of `formats.json`: `leafpeek/src/zone.rs` |
| `tests/ui_parts/tones.json` | `overlay/src/tone.rs` |
| `tests/web_cases/answers.json` | `leafpeek/tests/run.rs`, of the whole program |
| `tests/data/market-page.json`, `overview-cards.json` | `shared.rs`: the host takes each drawing and changes nothing in it. **Weaker than before:** Python also made each of the 34 states anew and compared. To do that in Rust would take the made-up shops and sessions of three long test files. So after a change of the page or of a card, look whether these drawings still show what the plugin draws |

**Less than before in one place.** Python also held the two files of drawings to be what the plugins draw today. Rust's plugins were compared with Python's for the same evenings, but nobody notices when a later change of a plugin's drawing leaves the two files as they were. They would still be drawings that LeafPeek could send.

**Found by this:** in the last two hours of the year 9999 Rust wrote a clock in UTC where the other two use the player's zone. Mended.

## Tests that go without a counterpart

| Tests | Why |
|---|---|
| `test_capture_names.py` (8) | They need the owner's data folder, to see that each capture that a document names is there and sorted. The spec of the switch lets them go |
| `test_ui_parts_host.py`: that the shared cases have each part, tone, mark and field | They look at files that are complete and that change with a new part alone |
| `test_count_hovers.py`, `test_count_remembered.py`, `test_investigate.py`, `test_measure_browser_picture.py`, `test_measure_reasons.py` | Their tools go. The spec says of each why |
| `test_conftest.py`, `test_waiting.py`, `test_tools_test.py`, `test_python_version.py`, `test_tree_under_test.py` | They are about how Python's own tests run |
| `test_extension.py` | Readers added in Python end with 0.3 |
| What Windows' list calls MISSING (21) or Partly (36) | tests-windows.md says of each what is not asked. They need Windows |

## Whole pictures of the other tests

On 28 December 2026 all test files that hand pictures to `analyse`, other than the eight of tests-panels.md, ran once more (7,086 tests, none of them on the owner's recordings), and each picture was noted as `tools/answers_panels.py` notes it. Python then
read each of the 48,843 different pictures with **all eight** readers, and `leafpeek-dev books` had Rust do the same: 66,525 values, with their places and the reasons of what does not read, and no difference. By far the most are of
`test_minimap.py` (14,176), `test_equipment_numbers.py` (8,938), `test_minimap_browser.py` (5,290), `test_player_shop_dragged.py` (5,269), `test_change_channel.py` (4,237), `test_minimap_bottom.py` (3,694),
`test_player_shop_browser.py` (2,513), `test_descriptions_browser.py` (1,675) and `test_inventory.py` (712).

The pictures take 4 GB and are not kept. **A later change of a reader is held by the books alone,** which have a choice of them. The cuts of the real game in `tests/fixtures/` stay, though most of them are read by no test any more: nobody can draw them anew.
