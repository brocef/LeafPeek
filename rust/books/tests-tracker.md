# The Python tests of the Progression Tracker, and what stands for each now

Since January 2027 players have the Tracker in `plugins/progression_tracker/`, written in TypeScript. Its tests are in `plugins/test/`; it answers the book `tracker-played.jsonl.gz` like the version in Rust that is described here, which was deleted on 1 January 2027.

`python tools/answers_tracker.py tests <file>` runs the tests in `tests/test_progression_*.py` and writes down what each does with a `Bag`, a `Looks` or a
`Tracker`, as sequences that Rust plays again. The book `rust/books/tracker.jsonl` keeps a choice of them. On 27 December 2026 Rust gave the
same answers as Python for all: 753 sequences of the counting rule alone and 525 of the whole plugin, of 419 test functions. No sequence had to be left out because Python itself failed at it.
The book also has sequences written by hand for each limit from both sides (`tools/answers_tracker_limits.py`, `tools/answers_tracker_bag_limits.py`).

The 91 sequences of the whole plugin, and more, are also in `tracker-played.jsonl.gz`, as messages for a version in another language (`faults-played.md`).

What follows is what a sequence does not cover.

| Test | Where |
|---|---|
| `test_progression_bag.py`: `test_the_running_sums_of_messages_are_the_sums` | Written again in `plugins/test/progression-tracker-bag.test.ts` |
| `test_progression_tracker.py`: `test_an_event_the_state_at_the_click_already_held_does_not_use_up_the_old_exp` | Written again in `plugins/test/progression-tracker.test.ts` |
| `test_a_negative_length_is_saved_as_0_and_read_as_0` | Recorded, and in the book by hand: "a kept session of -1.5 seconds" and "a length below 0" |
| `test_a_kept_session_that_is_not_utf8_is_set_aside_and_not_written_over` | Recorded with a text in place of the bytes; written again with the bytes in `plugins/test/progression-tracker-files.test.ts` |
| `test_a_kept_session_that_cannot_be_moved_aside_is_not_written_over`, `test_a_kept_session_that_cannot_be_opened_is_not_written_over` | Recorded without the refusal; written again with it in `plugins/test/progression-tracker-files.test.ts` |
| `test_progression_asking.py`: `test_what_a_full_disk_took_of_a_line_is_cut_off_again` | `rust/files/src/disk.rs`: `what_a_full_disk_took_of_a_line_is_cut_off_again`; that the session is then tried again: `plugins/test/progression-tracker-files.test.ts`: "a session that cannot be saved after the wait is tried again" |
| `test_progression_tracker.py`: `test_a_crash_keeps_the_session_and_pauses_it` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a crash keeps the session and pauses it" |
| `test_progression_away.py`: `test_a_crash_while_it_waits` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a crash while it waits for the player keeps the time until the last EXP" |
| `test_progression_tracker.py`: `test_a_session_that_cannot_be_saved_is_not_lost` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a session that cannot be saved is not lost" |
| `test_progression_tracker.py`: `test_a_second_damaged_kept_session_does_not_replace_the_first` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a second damaged kept session does not replace the first" |
| `test_progression_asking.py`: `test_a_session_that_cannot_be_saved_after_the_wait_is_tried_again` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a session that cannot be saved after the wait is tried again" |
| `test_progression_asking.py`: `test_a_crash_in_the_wait_leaves_an_ended_session` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a crash after the end and before the list leaves an ended session, which the next start writes once" |
| `test_progression_asking.py`: `test_a_crash_in_the_wait_of_a_second_session` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a crash after the end and before the list leaves an ended session, which the next start writes once" |
| `test_progression_asking.py`: `test_a_crash_between_the_two_files_writes_no_second_line` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "a crash between the list and current.json writes no second line" |
| `test_progression_asking.py`: `test_after_a_half_written_line_the_next_session_has_its_own` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "after a line that was written by half the next sessions have their own" |
| `test_progression_asking.py`: `test_the_session_whose_line_was_half_written_is_written_again` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "the session whose line was written by half is written again" |
| `test_progression_asking.py`: `test_an_ended_session_that_cannot_be_written_at_the_start_is_not_lost` | Recorded; written again in `plugins/test/progression-tracker-files.test.ts`: "an ended session that cannot be written at the start is not lost" |
| `test_progression_overview.py`: `test_after_an_error_in_the_panel_the_card_shows_no_figure` | Not needed: the test makes the panel divide by zero, and the tracker's panel in Rust never returns an error. That an error is shown is the kit's part |
| `test_progression_asking.py`: `test_it_does_not_ask_where_no_inventory_can_be_read` | Recorded as if outside a web page; the made-up evenings in the book are inside one in five cases |
| `test_progression_tracker.py`: `test_what_is_bought_in_a_player_s_shop_that_is_not_read_counts_for_nothing` | Only its pictures are recorded, since it runs the plugin through a whole host; that is written again in `plugins/test/progression-tracker.test.ts` |
| `test_progression_tracker.py`: `test_the_area_names_are_the_readers_names`, `test_its_settings`, `test_every_event_it_asks_for_reaches_the_session` | Not the plugin's own: they compare plugin.yaml and the names of the readers' areas with it, and need the host and the readers beside it |
| `test_progression_asking.py`: `test_the_overlay_shows_every_word_of_the_lines` | The rows are recorded; how the overlay breaks them is its part |
| `test_progression_looks.py`: `test_two_own_pieces_dropped_and_picked_up_again_are_no_gain` | Left out: it reads the owner's recordings |
| `test_same_drawings.py`, `test_overview_cards.py` | They are about the plugin kit, and about the drawings of three plugins together |

## Planted faults that change no answer

`python tools/rust_faults.py --package tracker --book tracker` plants a fault in each number, limit and condition of the tracker, one at a time. The book has
a sequence that notices each of them, but for those below. Beside the book, some 34,000 sequences were tried on them: the tests, made-up evenings, and
sequences of both that were changed by chance.

| Where | Why no answer changes |
|---|---|
| `changes`, `visit` and `openings` in `bag/`, and `session_number`: another beginning, or steps of 2 | They are only compared with an earlier value of their own. `Bag::keep` may leave `changes` as it is, since the loose item that it takes over is gone from the others, which are compared too. Each click is followed by a drawing, so two sessions are never drawn with the same numbers on the card, whatever their number |
| The numbers that `Bag::new`, `Tracker::new`, `Session::new`, `Gone::new` and the first line of a list of tabs begin with (`opened`, `now`, `saved_at`, `ended_at`, `fall`, `came`, `start`), and longer lists of places | They are set before they are read. A picture never has more than 30 places here |
| `counts.rs`, `map_or(0, …)` in `told_between` and `fallen`; `things.rs`, `unwrap_or(0)` of a kept count | The value is always there: `least` and `kept::check` came before |
| `rise.count != 0`, `count != 0`, `missing <= 0`, `moved < most`, `first >= end`, `left == 0`, `.max(0)` of what is left, in `bag/` | They spare work on nothing: 0 of a thing added, matched or moved gives the same sums |
| `stretch.rs`, `left != 0`, and `told.rs`, what is left of a stack: -1 in place of 0 | It would put 0 or -1 of a thing on the ground, which no message can be of. A thing on the ground also takes the mark away, but it only got there by being seen to go, which took the mark already |
| `compare.rs`, `*old == Unnamed` beside `had_unnamed` | The second holds whenever the first does |
| `compare.rs`, `fallen` -1 in place of 0 | `.max(0)` follows |
| `compare.rs`, `less > before.at` | A look is dated before the picture in which something left, so the two times are never the same |
| `compare.rs`, `(untold, back_untold) = (0, 0)` | -1 counts as nothing. With 1, the rise that was noted a line before is found again and stays as it is, and no sequence was found in which a message is then moved |
| `compare.rs`, `now.part != Whole` in `go_on`; `counts.rs`, `*part != Whole` | The whole tab is taken out of the list at that time; and it was never seen later than itself |
| `counts.rs`, `first.at >= since` | They are the same only when the part was first seen with the whole tab, which had gained nothing by then |
| `counts.rs`, `begins(name, short)` in `only_for` | `fits` asks it too |
| `look.rs`, `now.what != *place`; `mod.rs`, `rise.stretch + 1 < newest` | They spare work: what is the same changes nothing, and what is forgotten is worked out again |
| `look.rs`, 0.0 and `A_SHOT` in `most` | Counts are whole: more than 0 and more than 0.04 are the same, as are more than 5 and more than 5.2 |
| `look.rs`, `fewer(old, new) <= 0` | 0 would mean that nothing changed |
| `look.rs`, `only_empty` | Something is covered whenever it is asked, and a thing without a name under the hand ends it anyway |
| `look.rs`, `MOST_ROWS` higher | Six rows further down the halves have no place in common |
| `look.rs`, `landed += 1` | It is only asked whether it is 0 |
| `card.rs`, 0.0 -> -0.04, and either side of it for the length | No time to a level and no length is below 0, no time goes back, and less than a minute is written without its seconds |
| `looks.rs`, how many places a tab of another size gets | They are all unread, and say nothing |
| `panel.rs`, `!exp_reads` and `since.is_some()` in `gap`; `self.ended` | The next line asks the first again, no stretch begins without the EXP, and an ended session does not run |
| `session.rs`, `now > first`; `running_since.is_none()` in `too_late`; the count in `fall` after a death | 0 seconds are added, `paused_at` is None while it runs, and the count is only read with its time |
| `things.rs`, `!tab.is_empty()`, `loose.is_empty()`, `*count != 0` and the total 0 of a name that is not among the totals | The same item is put back in its place, nothing is gone through, and names of which none were gained come last in either case |
| `tracker.rs`, `!self.ended` in `close` | An ended session does not run |
