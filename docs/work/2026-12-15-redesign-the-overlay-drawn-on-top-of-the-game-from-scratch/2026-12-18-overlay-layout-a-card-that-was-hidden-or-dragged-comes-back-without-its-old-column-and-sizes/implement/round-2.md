# Implement round 2

The independent review of round 1, and what came of it. Same branch, `card-memory`.

## The reviewer's findings

1. **A dragged card that went missing was never forgotten** (confirmed). Round 1 counted a card's time only while the layout
   placed it, and kept "dragged" in a set of its own. So a card dragged, then gone for 3 s or more, came back with its old
   heights. A drag that ended while the card was missing was not seen either: the card came back as if it had never been
   dragged. Fixed: `_last_placed` and `_dragged` are now one memory, `_last_seen`, holding for each card its last picture and
   whether it was dragged in it. A card is forgotten when that picture is 3 s old or more, or when it comes back placed after
   being dragged, or dragged after being placed. Two tests are new, and both were seen failing first:
   `test_a_dragged_card_missing_for_three_seconds_comes_back_as_a_new_card` and
   `test_a_card_whose_drag_ended_while_it_was_missing_comes_back_as_a_new_card`.
2. **Cards still shown are forgotten after a gap of 3 s between pictures.** Kept: the layout knows only the pictures' times,
   and a gap that long means LeafPeek saw nothing of the game, so nothing it remembers can be trusted to hold. The spec's
   design says so now.
3. **`max(end_of, end_at_band)` is `end_at_band`**, since the band is never above the chat box's top. Simplified (the other
   item's code).

With each part of the change taken out alone, at least one test fails, as in round 1, and now also for "dragged cards are
remembered" and for each end of a drag.

## The sweep, after the fix

Kind D again, seeds 0 to 999, 8d23b6d1 / this branch, on the code of this round (`sweep2.py` and `sweep4.py`, the
session's scratchpad). Outside the 3 s after a comeback the fix changes nothing: every count is as in round 1. Inside them
it changes two counts a little, as cards dragged and gone for 3 s now come back placed afresh: height changes there are
18895 / 12822 (12816 in round 1), and moves up or down 6948 / 6987 (6981). Outside the 3 s: height changes 29369 / 17575, moves to another x 14765 / 14636, moves
up or down 9129 / 8900, x back within three pictures 353 / 358, y back 430 / 259. The scenes that are worse are the same
(18, 9, 14, 5 and 3 outside 3 s; 8, 3, 6, 1 and 0 outside 4 s), with the same causes as round 1 traces.

## Also

A stray empty file at the repository's top, made by a mistyped command and committed with the fix, is removed.

## Where this stands (end of the run, 2026-12-19)

Done: both items' code, tests, sweep and review fixes; origin/main (eea2b3ec or later, fetched at about 09:50) merged in
cleanly at c00180b9. Checked on Windows on that merge: the full suite gives 6227 passed, 354 skipped and 1 failed in 25 min;
`leafpeek check-rules leafpeek/` exits 0; `tcw validate` lists 26 errors, all `capabilities-start.yaml` files of other items
that came from main, none in these two items.

The one failure is not this branch's: `tests/test_port_in_use.py::test_no_connection_is_tried_where_it_says_nothing[port 0]`,
from main's 436c7a11, fails alone too, and the branch changes neither it nor `leafpeek/host/quiet_server.py`. With
`allow_reuse_address` set to True on Windows, `setsockopt(SO_REUSEADDR)` raises `OSError: [WinError 10022] An invalid argument
was supplied` (Python 3.14) before the test's check is reached.

Missing: nothing for these items, apart from the merge into main and QA. Both stay at implement.
