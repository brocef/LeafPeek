# The Python tests of the Debugger and Party Quester

Where each test function of these two plugins is covered. "Book" means `debugger.jsonl` or `quester.jsonl`: `tools/answers_small_plugins.py` runs the tests, writes down every state, event and click that they give the plugin, and what Python draws after each; the runs have the tests' names. `leafpeek-dev small-plugins <book>` plays them again in Rust. What a test itself asserts is thereby proven for Rust too, since Rust draws the same.

The books have at most 8 states of one Debugger test. All others were compared once outside the repository, with 400 to 700 more made evenings.

The `data` of an answer is compared as its exact text, since pages pass Party Quester's on to players who can have another LeafPeek: 5.0 is not 5 there, and the order of the fields counts. The Rust test `what_is_shared_has_exactly_the_text_that_python_sends` (`quester/src/lib.rs`) holds that text too.

## In the book under their own names

- `tests/test_party_quester.py`: all but the 3 below.
- `tests/test_party_quester_party.py`: all but the 2 below.
- `tests/test_debugger.py`: all but the 11 below.
- `tests/test_debugger_unread.py`: all but the 20 below.

## tests/test_party_quester.py and test_party_quester_party.py

| Test | Where |
|---|---|
| `test_the_whole_way_from_pictures_to_the_card` | It joins the reader and the plugin: each has its own book. The way through a host belongs to the host's tests |
| `test_the_host_takes_every_drawing` | The kit checks every drawing as the host does (`plugin`, `Part::check`), and the book has every drawing |
| `test_in_a_host_the_player_types_a_number_and_says_that_there_is_none` | Book, "made: what a player types" and the evenings (messages `input` and `click`); the host's part belongs to the host |
| `test_no_number_is_cut_on_the_overlay`, `test_the_party_its_total_and_the_page_s_note_are_in_sight_before_the_player_has_a_number` | They measure letters on the overlay. The parts are equal (book, "made: names and notes that a page hands over"); how they are drawn belongs to the overlay |

## tests/test_debugger.py

"TypeScript" is `plugins/test/debugger.test.ts`, here and below: the Debugger in Rust was deleted on 1 January 2027, and `npm test` plays its two books.

| Test | Where |
|---|---|
| `test_everything_the_core_reads_is_shown` | TypeScript: "the Debugger knows how to show what each reader reads, but for two of which it has the box alone" |
| `test_the_groups_are_declared` | TypeScript: "it listens to each event that its file declares, and every group that it uses is declared" |
| `test_the_debugger_is_told_about_the_events_it_lists` | the same |
| `test_the_last_events_are_listed`, `test_the_world_and_the_channel_are_told_in_words` | Book, "made: the last events" |
| `test_what_is_read_in_a_recording_can_be_drawn` | Never in a book, since the recording shows players' names |
| `test_every_label_names_the_values_it_uses` | Not needed: a Rust label gets only the values that it names |
| `test_the_first_picture_s_events_are_listed_however_late_the_debugger_starts`, `test_a_host_stopped_before_it_started_leaves_no_subscription`, `test_with_every_group_hidden_the_overlay_draws_nothing_of_it_and_the_page_everything`, `test_the_newest_picture_s_time_reaches_a_plugin` | They ask the host, not the Debugger, and belong to the host's list |

## tests/test_debugger_unread.py

| Test | Where |
|---|---|
| `test_it_does_not_tell_of_the_parts_for_which_it_had_no_room` | Book, "made: odd parts" (more letters than there are); TypeScript, "lines with more letters than there are left are left out" |
| `test_each_code_of_the_item_descriptions_has_words`, `test_each_code_of_a_shop_s_row_has_words` | TypeScript, "each code of the item details and of a shop's row has words", with the codes of `leafpeek/reasons.yaml` |
| `test_every_code_has_such_a_picture` | It holds that the Python test above it has a picture for each code; the pictures belong to the readers' books |
| `test_a_row_says_how_far_the_reading_came`, `test_the_words_of_a_row_say_what_the_reader_saw` | Book, "made: odd parts" (rows) |
| `test_the_end_of_a_box_is_told_by_a_line_that_does_not_read`, `test_a_box_of_another_item_is_wider` | Book, "made: item details" and the tests of boxes, whose lines stand beside them |
| `test_the_width_counted_on_is_enough_for_the_mac_s_font`, `test_the_width_counted_on_is_enough_for_windows_font` | They measure the fonts against the table of widths, which is the same now (book: every place of a text rests on it) |
| `test_the_item_details_are_kept_free_with_their_margins` | TypeScript, the same name |
| `test_a_width_counts_small_text_wider_and_an_unknown_letter_widest` | TypeScript, the same name |
| `test_a_text_is_cut_to_the_room_and_left_whole_where_nothing_would_be_left_of_it` | TypeScript, "a text that is cut to a width is as long as it can be" |
| `test_without_any_room_there_is_no_letter_and_no_number_over_what_it_is_about` | TypeScript, the same name |
| `test_a_place_past_the_list_s_end_where_something_reads_is_not_called_empty` | Book, "made: windows" |
| `test_a_line_moves_within_its_row_before_it_is_shortened` | TypeScript, the same name |
| `test_any_number_of_parts_is_a_drawing_that_the_host_takes`, `test_the_fact_box_of_another_reader_is_one_of_its_facts` | TypeScript, "any number of parts is one line with as many outlines as a drawing takes"; book, "made: odd parts" (a box of others) |
| `test_more_parts_than_a_drawing_holds`, `test_the_outlines_of_all_readers_together_have_a_limit` | Book, "made: odd parts" (more than 400 outlines) |

## tests/test_remembered_on_real_pictures.py

| Test | Where |
|---|---|
| `test_covered_places_in_real_pictures_are_remembered` and the others that show the Debugger a state | Book, as far as they call it; the reading itself belongs to the readers' books |
| `test_each_crop_reads_as_on_windows` | The readers' books |
