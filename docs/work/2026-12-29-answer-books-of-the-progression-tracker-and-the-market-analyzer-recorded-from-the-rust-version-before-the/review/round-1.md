---
verdict: accepted
judges: 2
---
# Review, round 1

The criteria were checked by an agent that did not build the change, on 4d4361793 on a Mac. It ran `cargo dev test picture reader market screen overlay web dev` (723 passed, 0 failed, 11 left out) and the comparisons with the books. The verdict is the orchestrating session's, from that report and from the implement rounds.

| Criterion | Result | Evidence |
|---|---|---|
| 1. The 91 earlier runs | met | `the_earlier_runs_are_answered_as_in_their_own_book` |
| 2. The 12 kinds of events | met | `the_evenings_have_what_the_books_are_for`, and the reviewer's own count |
| 3. Only messages that the host can send | met, with a limit | `every_state_is_one_that_the_core_makes`. The comparison with the core leaves out the 91 earlier runs, as the spec's design says; their values are still read back as the core's own types |
| 4. The newer parts of the market | met | The same test as 2; `follows` for a row and for a description was found by hand |
| 5. The same bytes when written again | met | `the_books_are_what_would_be_written_now` |
| 6. A changed answer fails | met | `a_book_with_another_answer_file_row_or_line_of_the_log_is_told_of` |
| 7. The planted faults are listed | met, not repeated | `rust/books/faults-played.md`. Its figures for `analyzer/labels.rs` are from before the item on spot prices changed that file |
| 8. Less than 4 MB | met | 3.53 MB |
| 9. No real player's name | met, as far as was looked | All names in the messages are made up. Of the databases with which some runs begin a sample was looked at |

- **Records:** none is declared, and none had to change. No player or plugin author can notice the item.
- **Windows:** the whole run on 5186550b8 there had no failure, these comparisons included.
