# The Python tests of the Market Analyzer's store, prices, verdicts and web page

Where each test function of this part is covered. The other tests of the Market Analyzer are in `tests-market.md`.

- "Asked" means that `tools/answers_market_store.py all <file>` writes down everything that the test asks of the store, the prices and the page, with the database as it is then and Python's answers, and Rust gives the same. That file stays outside the repository (177,000 answers of up to six runs of each test on 2026-12-27, equal but for two, see "What is known to differ"). `market-store.jsonl.gz` has as few of these runs as together take every branch that all of them take.
- "Case" means a line of `market-store.jsonl.gz` that comes from no test; `f:` names its function.
- "Evening" means that the test's pictures are played whole, by `market.jsonl.gz` or, on a real file that is held, by `market-held.jsonl.gz`.
- "Together" means `market-together.jsonl.gz`: several LeafPeeks and other programs on one file (`tools/answers_market_together.py`). The same evenings also give the same database where one LeafPeek is Python's and the other Rust's (`mixed`).
- "Unit" means a test in Rust with the name that follows: in `rust/market/tests/opening.rs` and `reading.rs`, or beside the function.

## How a case is made

**In `market-store.jsonl.gz`** (`leafpeek-dev market-store <book> --show` compares it; the head of `tools/answers_market_store.py` says what a line holds). There are three kinds:

- *A run*: a database, then what is asked of it. It comes from a Python test. Write a test in a `tests/test_market_*.py` that fills a `Store` through its own functions and asks it, `prices` or a `Page`. Then `tools/answers_market_store.py all <file> <the test's file> -k <its name>` writes its runs into a file, and `leafpeek-dev market-store <file> --show` compares them. A run is left out from the moment when the test replaces something of the store, the prices, the page or the tables, or sets a page's state by hand, since Rust cannot know of that.
- *A function*: a line with its arguments, made in `cases()`. A function that is new there needs a line in `FUNCTIONS`, and one in `answer` in `rust/market/src/proof/store.rs`.
- *An opening*: a file as an older LeafPeek or a power cut left it, made in `files()`.

`tools/answers_market_store.py write` makes the book anew. It runs all of the plugin's tests (6 minutes with four processes) and keeps as few runs as take every branch of Python's files. So a new test comes into the book only when it takes a new branch.

**In `market-together.jsonl.gz`** (`leafpeek-dev together <book>`): write a test in `tests/test_market_two_writers.py`, `tests/test_market_two_beside.py` (all of whose evenings are kept) or `tests/test_market_locked_start.py` with several stores or games on one file. `tools/answers_market_together.py all <file> <the test's file> -k <its name>` writes it down, `write` makes the book anew, and `mixed <book> <leafpeek-dev>` plays it with every second LeafPeek in Rust.

## What is known to differ

- A text in `visits.pages`, a column of whole numbers, which only another program can write: Python hands `"x"` on, Rust gives 0. `test_market_sales_by_place.py::test_a_damaged_record_stops_nothing` does this.
- An infinite price or a text for a price, where Python works on with it in `sold` or in a visit's record: Rust ends that question with an error.

## Planted faults

The later run with all five books, the cases made for it, and what is still open: [faults-market.md](faults-market.md). What follows is the first run; the last list here has its cases now.

On 2026-12-27 `tools/rust_faults.py` planted 1,748 faults in the files of this part and `analyzer/shop.rs`, asked with `market-store.jsonl.gz` and `market.jsonl.gz`. 961 were noticed, 700 were not, and 87 stood in places that neither book comes to. The 300 sums and the limits in `cases()` were added after that and are not counted.

These were read and judged harmless, since no answer can change:

- The room that a list is given at its start (`with_capacity`), and how many prepared questions are kept (`READY`).
- The number of rounds, how close is close enough, and the order of equal ways in `scrolling.rs`: the search has ended before, or goes on to the same way.
- The limits of the exact division in `field.rs` and of the exact mean in `prices.rs`, one step further: both ways of working it out give the same there.
- Whole days: `days >= 1.0` and `days - whole > 0.5` stand on numbers that are whole.
- A comparison with 0 where the two sides give the same at 0.

These are not harmless. They need cases, or a run of a test that is recorded but not chosen for the book:

- `sold.rs` (88) and `dates.rs` (40): which places were read, and a clock that was set back. The tests of sales by place ask for them, and all their recorded runs are equal, but the book has few of them.
- `page/cells.rs` (70) and `page/items.rs` (65): the lengths where names are cut, and colours at the very limit.
- `store/writing.rs` (49) and `store/earlier.rs` (35): `market.jsonl.gz` notices only a part.
- `prices.rs`: the 150 points of a curve and the 30 listings of an item.

## tests/test_market_page.py

Asked: all that draw a page or ask the store. Besides:

| Test | Where |
|---|---|
| `test_the_page_reads_an_item_s_records_once` | the answers: asked; how often: unit `ten_drawings_with_nothing_changed_read_the_store_as_one_does` |
| `test_the_section_of_the_item_under_the_mouse_is_always_as_high`, `test_each_problem_the_panel_says_is_on_the_page` | Asked |
| `test_no_item_s_name_is_cut_since_its_icon_is_asked_for_by_it` | Not needed again: it is about the item table alone, which both read |
| `test_a_wrong_field_in_the_store_refuses_no_drawing`, `test_one_wrong_field_shows_as_a_dash_and_costs_nothing_else`, `test_an_item_whose_figures_cannot_be_worked_out_costs_the_list_its_figures_alone` | Asked. The name that begins with half a letter is left out: Rust has no such text |
| `test_words_the_player_types_can_be_anything` | Asked, but for the half of a letter, which the host refuses before |
| `test_a_section_that_fails_leaves_the_others_and_is_logged_once_without_the_store_s_words`, `test_an_opened_item_that_fails_leaves_the_list` | They put a fault into Python. The same way is taken by the wrong fields above, whose parts "could not be drawn" |
| `test_ten_drawings_with_nothing_changed_read_the_store_as_one_does`, `test_a_problem_alone_reads_no_listings_again` | Unit `ten_drawings_with_nothing_changed_read_the_store_as_one_does` |
| `test_each_change_builds_the_page_again`, `test_the_open_shop_is_built_again_when_it_changes_and_the_lists_are_not` | Unit `each_change_builds_the_page_again`; what is drawn: asked |
| `test_stats_in_words` | `tests-market.md`: the function is in `under_mouse` |
| `test_the_plugin_sends_the_page_beside_its_panel`, `test_a_search_a_click_and_a_page_reach_the_page_through_the_plugin` | Evening |
| `test_no_name_goes_to_the_log` | Rust's lines have only the kind of an error, never the database's words |
| `test_the_drawings_kept_for_the_browser_s_test_are_today_s` | Stays in Python: it makes files for the web tests |

## tests/test_market_page_groups.py

Asked: all that draw a page. Besides:

| Test | Where |
|---|---|
| `test_the_host_takes_each_page_with_the_fullest_overlay_panel_and_card`, `test_the_fullest_card_takes_no_more_than_the_page_leaves_it` | What is drawn: asked. The host's limits: part `ground` |
| `test_the_two_last_steps_say_how_to_see_the_item`, `test_the_item_opened_last_keeps_more_lines_when_they_are_cut`, `test_the_item_searched_last_has_the_more_lines`, `test_a_page_that_takes_fewer_lines_reads_the_records_once_and_is_not_built_again` | The whole page and the page cut by its limits: asked. The steps between are what Python's tests look into; the last two steps come up only where a test sets them |
| `test_a_click_reads_no_records_of_equipment_again_and_a_write_or_a_minute_does`, `test_a_write_reads_only_the_items_that_its_seller_ever_had` | What is drawn: asked; how often is read: unit `each_change_builds_the_page_again` |
| `test_the_page_is_the_same_as_one_that_reads_everything_after_each_write` | The first page of its two: asked. The second is given its state by hand |
| `test_the_plugin_has_nothing_left_of_the_old_words` | Not needed: it searches Python's files |

## tests/test_market_two_values.py

Asked and evening: all but

| Test | Where |
|---|---|
| `test_the_words_of_a_row_s_values` | f:value_words, and 24,000 of them asked by all tests |
| `test_the_records_of_an_item_are_read_once_until_a_write_or_for_a_minute` | Evening for what is said; unit `ten_drawings_with_nothing_changed_read_the_store_as_one_does` for the page |
| `test_an_older_database_gives_both_values_and_gets_no_table_or_column_for_them` | f:opening "of 0.1", "of 0.2, with checks", "of 0.3"; asked |
| `test_a_settings_file_from_before_keeps_every_value` | The host's: settings files |

## tests/test_market_names.py

| Test | Where |
|---|---|
| `test_what_the_store_gives_is_what_reading_all_visits_gives` | Asked; unit `what_the_store_remembers_is_what_a_new_one_reads` with only three visits that stand by themselves |
| `test_after_a_write_no_visit_older_than_a_week_is_read` | Unit of the same name |
| `test_the_database_finds_a_visit_s_listings_without_the_others` | Unit `an_older_database_gets_the_new_lists_and_none_when_it_is_only_read` |
| `test_a_database_with_no_room_for_the_indexes_is_used_without_them` | Unit `a_database_with_no_room_for_the_lists_is_used_without_them`, for every size from no room to room for all |
| `test_nothing_that_is_read_needs_room_on_the_disk` | The same `pragma` in `store/opening.rs` (`IN_MEMORY`) for both ways to open |
| `test_a_database_that_refuses_at_the_start_does_not_stop_the_plugin`, `test_a_database_that_another_program_holds_is_told_of_and_forgiven` | Evening (`market-held`); together |
| `test_an_older_file_opened_for_reading_only_says_nothing_of_whose_shop_it_was` | Asked (a run that is only read) |
| `test_the_visits_are_read_before_the_first_drawing` | `Analyzer::open` asks for them; evening |
| `test_a_name_s_records_can_hold_texts_for_numbers` | Unit of the same name in `names.rs` |
| `test_a_database_opened_for_reading_only_that_is_held_says_so` | The same function `ask` as for any other store: evening (`market-held`) |
| `test_a_visit_during_which_the_clock_was_set_back_is_still_one_of_its_shop` | Asked |

## tests/test_market_overview.py

Evening, and the card itself asked: all but

| Test | Where |
|---|---|
| `test_an_error_in_the_card_is_told_without_a_player_s_name` | It puts a fault into Python; see the sections of the page |
| `test_the_card_is_kept_until_something_in_it_changes`, `test_the_page_s_paler_chips_stay_as_they_are`, `test_the_kept_states_are_what_they_are_called` | What is drawn: asked. The kept drawings are files for the web tests: tests-last-pointers.md, "Files that the web tests share" |

## tests/test_market_locked_start.py and tests/test_market_two_writers.py

Together: all but

| Test | Where |
|---|---|
| `test_the_total_of_the_two_records_never_falls` | Unit `the_total_of_two_records_of_one_opening_never_falls` |
| `test_two_rows_with_one_price_for_one_are_shared_as_one_item` | Unit of the same name |
| `test_a_file_that_is_found_damaged_after_the_lock_is_set_aside` | `rust/market/tests/crashes.rs`: `a_file_that_is_found_damaged_after_the_lock_is_set_aside` |
| `test_a_file_that_cannot_be_opened_after_the_lock_is_kept_in_memory` | `rust/market/tests/crashes.rs`: `a_file_that_cannot_be_opened_after_the_lock_is_left_and_the_panel_says_so` |
| `test_a_lock_is_waited_for_as_after_any_refusal_and_as_usual_once_a_write_is_taken` | `rust/market/tests/refused.rs`: `a_lock_is_waited_for_shorter_after_a_refusal`; that a file locked at the start begins so: by reading (`usual_wait` in `store/opening.rs`) |
| `test_two_programs_that_write_at_once` | Tried by hand on 2026-12-27, nine times, with two programs in Python, two in Rust and one of each: always 38 sold, 2 visits, and SQLite's own check found the file whole. Together plays the same steps one after the other |

## tests/test_market_card_width.py

Not needed again: it measures the longest lines with the system's font, through the host's overlay. The lines are the same (evening).

## tests/test_scrolling.py

| Test | Where |
|---|---|
| `test_reachable_ignores_prices_and_agrees_with_the_solver`, `test_the_solver_agrees_with_the_owner_s_method_on_random_cases` | f:cost and f:reachable, 250 made-up cases each, and those that the tests ask |
| All other tests that ask for a cost | Asked |
| `test_the_guesses_come_down_from_above_the_answer`, `test_taking_q_as_one_less_a_chance_of_starting_again_would_lose_its_digits`, `test_a_policy_that_never_finishes_is_a_defect_not_a_figure` | They look into the function; the costs are equal to the last bit |
| `test_three_stats_are_worked_out_quickly` | Measures time; Rust takes less |

## tests/test_scroll_verdict.py

| Test | Where |
|---|---|
| From `test_the_blue_avenger_s_verdict` to `test_money_is_written_as_the_owner_writes_it`, and `test_a_bow_s_knockback_chance_does_not_stop_its_verdict` | f:judge, 700 made-up descriptions and those that the tests ask, each with its lines at three widths and its sentence; f:mesos |
| `test_both_points_on_one_row_give_its_price` and the seven after it about points and rows | `tests-market.md`: `pairing.rs` |

## tests/test_market_analyzer.py, worlds, star_stacks and own_price

What these ask of the store, the prices or the page directly is asked; what they show in pictures is in `tests-market.md`. Those of `test_market_analyzer.py` that need a word:

| Test | Where |
|---|---|
| `test_two_programs_upgrading_one_older_database_at_once_both_open_it` | Unit `several_programs_that_upgrade_one_old_database_at_once_all_open_it` |
| `test_a_damaged_database_is_set_aside_and_a_new_one_begun`, `test_a_damaged_database_is_kept_without_os_link` | f:opening with eight damaged files; unit `a_damaged_database_is_set_aside_and_a_new_one_begun_each_time_under_another_name`. The same cases are equal in WebAssembly |
| `test_a_database_that_cannot_be_opened_is_left_alone` | Unit `a_folder_in_the_database_s_place_is_left_alone` |
| `test_a_damaged_database_whose_journal_cannot_be_moved_is_left_alone` | Unit `where_the_journal_cannot_be_moved_the_damaged_database_stays_with_it` |
| `test_a_damaged_database_that_cannot_be_moved_aside_is_said_to_be_damaged` | Unit `a_damaged_database_that_cannot_be_moved_is_said_to_be_damaged` |
| `test_a_good_database_is_opened_as_it_is` | Unit of the same name |
| `test_a_store_that_fails_after_opening_closes_its_file` | Unit `a_database_that_may_not_be_written_is_refused_and_not_called_damaged`; Rust closes a file by itself |
| `test_a_read_only_store_reads_what_a_running_one_holds_and_changes_nothing` | Unit `a_store_that_only_reads_sees_what_a_running_one_wrote_and_writes_nothing` |
| `test_a_read_only_store_reads_an_older_database_without_the_own_column` | Asked; f:opening |
| `test_a_read_only_store_refuses_a_database_in_wal_mode_before_connecting`, `test_a_read_only_store_says_a_database_needs_recovery_and_changes_nothing`, `test_a_read_only_store_says_when_there_is_no_database_or_a_damaged_one` | Unit `a_store_that_only_reads_says_why_it_cannot_and_changes_nothing`; f:opening |
| `test_the_data_folder_can_be_found_without_being_made` | The host's |
