# The Python tests of the Progression Tracker, and what stands for each in Rust

`python tools/answers_tracker.py tests <file>` runs the tests named below and writes down what each does with a `Bag` or a `Tracker`, as sequences
that Rust plays again. "Recorded" means that every such sequence of a test is in that file, of which the book `rust/books/tracker.jsonl` keeps a choice.
Rust gave the same answers for all of them: 753 sequences of the counting rule alone and 463 of the whole plugin.

## `tests/test_progression_bag.py`

All tests are recorded. The ones on made-up grinds (`tests/made_up_grinds.py`) are too long for the book and are only in the file.

## `tests/test_progression_tracker.py`

All tests are recorded but these:

| Test | In Rust |
|---|---|
| `test_a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over` | `rust/tracker/tests/files.rs`, the same name (a book holds texts, and no bytes that are none) |
| `test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over` | `rust/tracker/tests/files.rs`, the same name |
| `test_a_kept_session_that_cannot_be_opened_is_not_written_over` | `rust/tracker/tests/files.rs`, the same name |
| `test_a_negative_length_is_saved_as_0_and_read_as_0` | Not needed for saving: it sets a field by hand that no message can set so. Reading such a length is in the made-up evenings, which begin with odd kept files |
| `test_an_event_the_state_at_the_click_already_held_does_not_use_up_the_old_exp` | It uses a `Session` alone. The recorded tests on an old EXP before it take the same way |
| `test_the_area_names_are_the_readers_names` | To be made where the readers and the plugins come together: it compares two parts of LeafPeek |
| `test_every_event_it_asks_for_reaches_the_session` | The kit passes every event to one function, so that there is no list in the plugin to be complete. That plugin.yaml names the events is the host's part |
| `test_its_settings` | The host's part: it reads plugin.yaml |
| `test_the_tracker_keeps_counting_and_saving_on_the_host_s_messages` | The plugin gets the host's messages in every sequence of the book |
| `test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing`, `test_through_the_real_game_state` | The plugin's part is recorded; the host's and the engine's are theirs |

## `tests/test_progression_looks.py`

The tests use `Looks` alone, without a tracker, so only the last ones on the way are recorded. The same rules are in the sequences of the whole plugin,
whose pictures of the inventory have covered places, places without a name, half-read counts, a scroll bar in and out of sight, shops of both kinds and
pictures that are sent twice (`Showing` in `tools/answers_tracker_evenings.py`).

## `tests/test_progression_counts.py`, `_asking.py`, `_away.py`, `_overview.py` and `_evening.py`

All tests are recorded but these:

| Test | In Rust |
|---|---|
| `test_what_a_full_disk_took_of_a_line_is_cut_off_again` | The files' part: `append_line` in `rust/files/` |
| `test_after_an_error_in_the_panel_the_card_shows_no_figure` | Not needed: the test makes the panel divide by zero, and Rust's panel has nothing that can fail |
| `test_the_settings`, `test_the_settings_reach_the_tracker` | The settings are in the sequences; that the host reads plugin.yaml is its part |
| `test_the_overlay_shows_every_word_of_the_lines` | The rows are recorded; how the overlay breaks them is its part |
| `test_the_kept_states_are_what_they_are_called` | It is about Python's own pictures of the card |

## `tests/test_same_drawings.py` and `tests/test_overview_cards.py`

They compare two ways to run a plugin and keep the drawings of three plugins. The first belongs to the plugin kit; the second needs all three plugins.
