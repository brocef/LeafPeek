# The Python tests of the reader in a web page

Where each test function of this part is covered. "Both" is `tests/test_rust_reader_in_browser.py`: Python's reader and Rust's do the same steps by the same made-up clock, in Chromium and in Firefox, and every view, answer, line of the console and file is compared. "The book" is `rust/books/host-loop.jsonl`, with its visits of a page. "With Rust's files" means that the Python test itself runs again, given the files of the reader in Rust.

On Windows `tests/test_rust_reader_in_browser.py` and `tests/test_rust_reader_after_a_fault.py` are not run (28 December 2026). The reader is the same `.wasm` file on every system, both passed on the Mac, and building it would need
clang and packages that the Windows computer has no other use for.

## tests/test_in_browser.py

| Test | Where |
|---|---|
| `test_a_picture_gives_a_view_with_what_was_read` | both |
| `test_only_what_a_plugin_that_is_on_needs_is_read` | both: the Debugger and the Market Analyzer are turned on and off |
| `test_a_title_bar_moves_the_places_and_changes_no_value` | both: Chrome's pictures lie a row off; the engine's book for the places |
| `test_the_same_view_is_given_once` | both; the book |
| `test_a_picture_sent_again_is_no_new_look_and_none_is_left_after_the_share` | both; the book |
| `test_each_share_says_its_kind` | both: `window` and `monitor`; the book |
| `test_a_new_share_has_its_kind_in_the_view_once_a_picture_of_it_is_read` | both; the book |
| `test_a_picture_that_is_too_large_is_refused_with_its_size_and_the_next_one_is_read` | both |
| `test_a_message_is_taken_or_refused_with_the_host_s_reason_and_a_setting_holds_after_the_next_step` | both; the book |
| `test_each_line_of_the_core_reaches_the_right_function_of_the_console_once` | both; `web/library/test/reader/rust.test.ts` |
| `test_what_is_logged_while_the_host_is_made_reaches_the_console_and_nothing_does_after_the_end` | both |
| `test_an_error_while_a_picture_is_read_is_told_and_the_next_picture_takes_it_away` | not shown: no fault can be planted from outside. By reading, `BrowserReader::read` takes the engine's last error |
| `test_a_reader_that_checks_reads_and_starts_no_plugin_until_begin` | both, "what one kept the other opens"; the book |
| `test_a_page_s_files_from_before_turn_the_debugger_off_once_and_it_stays_on_when_turned_on_again` | "a player's files stay", with Rust's files |
| `test_a_reader_that_does_not_check_cannot_begin` | both: `begin` twice; the book |
| `test_the_map_is_in_the_values_as_text` | both |
| `test_a_click_after_a_long_reading_does_not_say_that_the_pictures_stopped` | both; the book |
| `test_a_refused_picture_is_not_followed_by_the_one_before_it` | both; the book |
| `test_the_parts_that_may_be_shown_are_those_of_the_last_picture` | both: after each kind of picture |
| `test_what_may_be_shown_is_the_same_whether_a_plugin_needs_the_shop_or_not` | both |
| `test_after_an_error_nothing_may_be_shown_until_a_picture_is_read_well` | not shown, for the same reason; by reading, `showable` answers only after `read_well` |
| `test_after_a_refused_picture_nothing_may_be_shown` | both; the book |
| `test_when_a_search_fails_nothing_may_be_shown` | `host::in_browser::what_may_be_shown`, by reading: no fault can be planted from outside |
| `test_no_plugin_leaves_a_transaction_open_between_two_steps` | the market's book; both: the database's bytes open at the end and hold the same rows |

## tests/test_reader_in_browser.py, test_reader_page_in_browser.py, test_kept_in_browser.py

| Test | Where |
|---|---|
| `test_the_browser_reads_what_the_desktop_reads` | both, which compares with Python in the same browser; the books of the readers compare with the desktop |
| `test_a_picture_for_somebody_else_holds_no_known_name` | with Rust's files |
| `test_the_small_page_reads_a_canvas_and_shows_what_it_read` | with Rust's files |
| `test_settings_a_session_and_a_shop_are_there_after_the_browser_was_killed_and_with_another_version` | with Rust's files; and with Python's in the first visit and Rust's in the second |
| `test_one_reader_takes_the_data_over_from_another_and_no_two_have_them_at_once` | with Rust's files |
| `test_the_reader_s_worker_reaches_nothing_but_what_lies_beside_it` | the same policy holds; not dependent on the program |
| the others | they test the tools of the comparison (the search for a browser, `compare_reader.py`), which stay |

## What follows a fault of the program

Python has no such test, since there an error ends only what it happened in. `tests/test_rust_reader_after_a_fault.py` breaks the program that is given out, from outside (`tests/reader_page/breaks.mjs`), and nothing in the program is made for it:

| Test | What it holds |
|---|---|
| `test_in_node_whenever_it_breaks_its_files_are_whole_and_it_goes_on_with_them` | A picture, a click, a setting that is written, and a commit of the Market Analyzer's records, each broken at many moments (the commit at every one) by a real panic and by a full stack. Each file is as before the step or as after it, SQLite finds the records whole, the reason stays the reason, and LeafPeek goes on with the player's data |
| `test_in_chromium_whenever_it_breaks_…` | The same by panics, in a worker of Chromium |
| `test_a_page_s_reader_starts_again_by_itself_…` | The whole reader with the browser's storage: over a picture, over a click, and then over every picture, which ends it with a last save. Then over a save, by the list of its files and by one of them, which counts as any other fault, and as it closes: `finish()` says so once, what was written is saved, and another tab can go on |
| `test_in_node_its_files_can_be_read_wherever_the_browser_gives_it_no_more_memory` | The browser gives no more memory, with 1,500 files of which one has 3 MB: at about 60 limits while the window grows, and with a memory that files fill up to the last 100 bytes, over a picture, a setting, a click and the list for a save. After each fault every file is read. The limit is one number in the file of the program (`tests/reader_page/full.mjs`) |

The loop's part, with a made-up clock, is in `web/library/test/reader/reading.test.ts`, "a program that breaks off".

## tests/test_build_reader.py, test_built_worker.py

`test_built_worker.py` checks both workers. `test_build_reader.py` is about Python's files and goes with them. For Rust's: `tests/test_rust_reader_files.py`.

## The other tests in a real browser

What each needs from LeafPeek besides the web library. Those marked with * ask for LeafPeek's program in Python. The others ask for no program, so they hold for the version in Rust as they stand. All are driven by Python (`tools/browser_reading/chromium.py`, `tests/page_answers.py`) for as long as Python is on `main`. The next section says what takes their place.

| Tests | What they ask | For Rust |
|---|---|---|
| `test_overlay_page_in_browser.py` * | `leafpeek overlay --page` in Python with the library's end in a browser | `test_rust_overlay_in_browser.py` asks the same two things of the overlay in Rust: joining by the opened address, a click, a reload, the end; and another site with the right code |
| `test_store_in_browser.py`, `test_hold_in_browser.py`, `test_deleting_in_browser.py` | a player's files over a killed browser, two tabs, deleting: only `web/library/src/reader/` and the browser's storage | the same code runs beside both programs (`work.ts`). `test_rust_reader_in_browser.py` asks the whole reader in Rust besides |
| `test_share_page_in_browser.py` | the page `leafpeek/tools/browser_share.html`, given out by the test | Rust gives out the same file (`rust/leafpeek/src/share.rs`). Its server is in `rust/leafpeek/tests/share.rs` |
| `test_overview_in_browser.py`, `test_opened_row_in_browser.py` | the built web app with kept drawings | the same files; no program is asked |
| `test_rust_reader_in_browser.py`, "both say the same" * | Python's reader and Rust's, side by side | needs Python by its nature. After it, what Python answered has to be kept as a book, or it goes |
| `test_reader_in_browser.py`: `test_the_browser_reads_what_the_desktop_reads` * | Python in the browser and on the desktop | goes with Python |

## In Node, without Python

`npm run test:browser` runs `tests/browser/*.test.mjs`. `tools/browser.mjs` starts the same Chromium in the same way as `chromium.py`, and `tests/browser/page.mjs` stands for `page_answers.py`. The pages in `tests/reader_page/`, `overview_page/`,
`opened_row_page/` and `overlay_link/` are the same files. For each test, but for the last three rows, a fault was planted once in what it guards, and the test failed (27 December, on the Mac).

| Python | Node | The fault that was planted |
|---|---|---|
| `test_store_in_browser.py` (9) | `store.test.mjs` | The list of files is written before the files; a save that is refused is not taken back; a damaged copy is not made good; the bucket is not held; a deletion by an old page is not told; what was kept is emptied before the first new save; the first copy is written before the second |
| `test_hold_in_browser.py` (2) | `hold.test.mjs` | Each reader has a lock of its own |
| `test_deleting_in_browser.py` (1) | `deleting.test.mjs` | The mark of a deleted copy stays |
| `test_share_page_in_browser.py` (7) | `share-page.test.mjs` | A share that was stopped goes on, from the page and from the worker; its request is not given up; a second window is shared too |
| `test_opened_row_in_browser.py` (6) | `opened-row.test.mjs` | The table is no container; it has no width of its own |
| `test_overview_in_browser.py` (16) | `overview.test.mjs` | Seven changes of the page's look, each noticed by the tests of what it breaks |
| `test_rust_reader_in_browser.py`, `test_both_say_and_keep_the_same` (Chromium, Firefox) and `test_what_one_kept_the_other_opens` | `as-python.test.mjs` | The end of a share is not told; a player's settings from before are left out |
| `test_rust_reader_in_browser.py`, the others; `test_reader_page_in_browser.py`; `test_kept_in_browser.py`; `test_a_picture_for_somebody_else_holds_no_known_name` | `reader.test.mjs` | The kind of a share is lost; the policy lets the worker reach everything; one file is not put back; each reader has a lock of its own; one hidden place is not covered |
| `test_rust_reader_after_a_fault.py` (4) | `after-a-fault.test.mjs` | The session, or the settings, are not taken over into the new program; no memory is held back |
| `test_rust_overlay_in_browser.py` (2) | `overlay.test.mjs` | The page does not keep its key; the overlay does not look at `Origin` |
| `test_reader_in_browser.py`, the search for a browser and what is told when one ends or is silent | `driver.test.mjs` | Not planted |
| `test_reader_in_browser.py`, `test_the_browser_reads_what_the_desktop_reads` and the tests of `compare_reader.py` | `tools/compare-reader.mjs`, `tests/node/compare-reader.test.mjs` | Not planted |
| `test_build_program.py` | `tests/node/build-program.test.mjs` | Not planted |

`tests/test_answers_in_browser.py` sees that the made-up pictures in `tests/browser/pictures/` are still those that Python draws. It ends with Python: the pictures are kept as they are.

**What Python answered is kept** in `tests/browser/python.json.gz`, with the files that it had written, so `as-python.test.mjs` asks the same as the comparison side by side. Two things need both programs and end with Python: that Python opens what Rust kept, and
the first visit of `test_a_player_s_files_from_python_are_there_with_rust`, in which Python runs. In its place Rust goes on with the files that Python had written.

**When Python goes,** `tests/reader_page/both-worker.js` must no longer import `python.js`, and the comments in these pages name the Node files.
