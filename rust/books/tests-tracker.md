# The Python tests of the Progression Tracker, and what stands for each in Rust

`python tools/answers_tracker.py tests <file>` runs the tests in `tests/test_progression_*.py` and writes down what each does with a `Bag`, a `Looks` or a
`Tracker`, as sequences that Rust plays again. The book `rust/books/tracker.jsonl` keeps a choice of them. On 27 December 2026 Rust gave the
same answers as Python for all: 753 sequences of the counting rule alone and 525 of the whole plugin, of 419 test functions. No sequence had to be left out because Python itself failed at it.

What follows is what a sequence does not cover.

| Test | In Rust |
|---|---|
| `test_progression_bag.py`: `test_the_running_sums_of_messages_are_the_sums` | Written again in `rust/tracker/src/bag/told.rs` |
| `test_progression_tracker.py`: `test_an_event_the_state_at_the_click_already_held_does_not_use_up_the_old_exp` | Written again in `rust/tracker/src/session.rs` |
| `test_a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over` | Recorded with a text in place of the bytes; written again with the bytes in `rust/tracker/tests/files.rs` |
| `test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over`, `test_a_kept_session_that_cannot_be_opened_is_not_written_over` | Recorded without the refusal; written again with it in `rust/tracker/tests/files.rs` |
| `test_progression_asking.py`: `test_what_a_full_disk_took_of_a_line_is_cut_off_again` | Recorded without the full disk; that is the part of `append_line` in `rust/files/` |
| `test_progression_overview.py`: `test_after_an_error_in_the_panel_the_card_shows_no_figure` | Not needed: the test makes the panel divide by zero, and the tracker's panel in Rust never returns an error. That an error is shown is the kit's part |
| `test_progression_asking.py`: `test_it_does_not_ask_where_no_inventory_can_be_read` | Recorded as if outside a web page; the made-up evenings in the book are inside one in five cases |
| `test_progression_tracker.py`: `test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing` | Only its pictures are recorded, since it runs the plugin through a whole host; the rest is the host's part |
| `test_progression_tracker.py`: `test_the_area_names_are_the_readers_names`, `test_its_settings`, `test_every_event_it_asks_for_reaches_the_session` | Not the plugin's own: they compare plugin.yaml and the names of the readers' areas with it, and need the host and the readers beside it |
| `test_progression_asking.py`: `test_the_overlay_shows_every_word_of_the_lines` | The rows are recorded; how the overlay breaks them is its part |
| `test_progression_looks.py`: `test_two_own_pieces_dropped_and_picked_up_again_are_no_gain` | Left out: it reads the owner's recordings |
| `test_same_drawings.py`, `test_overview_cards.py` | They are about the plugin kit, and about the drawings of three plugins together |
