---
verdict: accepted
judges: 1
---

# Review of round 1

**Who reviewed.** The code was reviewed by an agent that did not write it, and by Codex, which could only read. Both ended with DONE. Their three remarks were mended in 56bef712d. That last commit was written by the lead, who also went through the criteria below against the code.

| | | Evidence |
|---|---|---|
| C1 | met | `a_plugin_from_a_file_that_hangs_is_off_at_the_first_time_whatever_ended_it_before` |
| C2 | met | `rust/host/tests/blame.rs`, with `what_is_our_own_fault_stops_no_plugin_from_a_file` and the one on the order; `a_plugin_whose_files_do_not_load_is_never_turned_off_for_it`, for one from a file and one of LeafPeek's own |
| C3, C4 | met | `one_that_hangs_is_off_at_once_and_says_what_helps_also_when_the_page_is_loaded_again` |
| C5 | met | `one_that_stands_in_and_hangs_gives_the_own_one_its_place_back_at_once` |
| C6 | met | the longer words in `slow_start.rs`, `loaded.rs` and `tests.rs`; for a program `rust/host/src/plugins/running/tests.rs` |
| C7 | met | `what_leafpeek_turned_off_since_it_did_not_answer_waits_45_seconds_when_the_player_starts_it` |
| C8 | met | `while the computer sleeps no second counts, neither in one long sleep nor in many short ones` |
| C9 | met | `a_sleep_of_eight_hours_ends_no_plugin_that_owes_an_answer` |
| C10 | met | `tests/browser/plugin-goes-wrong.test.mjs`, in the whole browser runs on both computers |
| C11 | met | the whole `cargo dev test` on both computers |
| C12 | met | `grep` for "40 seconds" and "one core" in `docs/` and `rust/`: none of the sentences of section 7 is left but in the two older specs, and in this item's own text |

**Records.** Both say what the code does: off at once for one from a file that hangs, and the list tells the player to close all tabs with LeafPeek.

**Not checked by any test:** a real sleep of a real laptop, and how the words read to a person. Both are in the QA plan.
