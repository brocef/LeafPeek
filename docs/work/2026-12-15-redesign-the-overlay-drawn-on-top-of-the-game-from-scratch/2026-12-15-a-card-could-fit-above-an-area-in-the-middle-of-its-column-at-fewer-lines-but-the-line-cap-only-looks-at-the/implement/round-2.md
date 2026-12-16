# Implement round 2

Fixes review round 1 (review/round-1.md), with the orchestrator's decisions. The code is in
`leafpeek/host/overlay_layout.py`; the tests in `tests/test_overlay_layout.py`, each on a clock the test moves, with no
sleeps.

## The code

- **One rule for a card's room (finding 1).** `_above` is now `_room`: the card's place at `y` in the room down to a given
  end, judged by its held fewest-lines height and showing the lines whose heights now fit. `_fit` calls it in both cases:
  with the room ending 8 u above the highest thing the card meets, or, where it meets nothing, at the column's end. So when
  the room at the column's end shrinks, the card gets shorter in place, and it is folded only when its fewest lines do not
  fit. `_fit` still finds what the card meets by its rectangle at the lines that fit before the column's end by held height,
  as before, so the 8 u gap and criterion 10 keep their numbers. A folded card is placed as before.
- **The held height is cut back at the column's end too.** In `place`, a held height never carries a card onto what lies
  below it, nor past its column's end (new `_end`, the column's end for a card of that width). Without this, a card in a
  chat-box column would be drawn at its held height past the column's end for 3 s.
- **The column hold never places a card past its column's end (finding 2).** `force` is gone from `_fit`: the hold's fit is
  the same as the search's. `_hold` now:
  - takes the natural place at once, and records it, when it is in a later column (the search tried the card's own column
    first, so it does not fit there within the end) or before the card above it (as before);
  - for an earlier column, still waits until the card has fitted there for 3 s and 3 s after its last change of column;
  - when the held column has no place, takes the natural place and records it. Recording it here is what makes giving up a
    move the hold knows about; it also covers the review's S2 on this path (S2 asked for exactly this).
- **Duplication.** The free place and the room above share one function, so the "N more" block is written once. `place`'s
  dimmed card with no place uses `_fewest`.

## Existing tests changed

- `test_a_card_folded_for_room_unfolds_once_it_fits_at_fewer_lines` is now
  `test_a_card_whose_room_shrinks_at_the_column_s_end_gets_shorter_in_place`, as decided. It pinned the 3 s fold at the
  column's end (folded at 1.0 s, open at 6 lines about 3 s later). It now pins: 14 lines at 0 s, 6 lines at 1.0 s, never
  folded, and drawn at (8, 400), 150 tall, at every picture from 1 s (its held 310 never drawn past the column's end).
- `test_a_card_held_in_its_column_moves_back_after_three_seconds_and_away_again_no_sooner_than_three_after` is now
  `..._and_away_again_at_once_when_it_no_longer_fits`. Its scenario relied on passing the column's end: when the neighbour
  grows at 8 s, card "b" no longer fits in the first column before 563, and the hold kept it there, past the end, until
  10.0. A scenario that tests the hold keeping a card from moving on within the end cannot be made: a card whose natural
  place is in a later column never fits in its own (the search tries it first). So the test keeps its scenario and its first
  half (back only at 7.0, once it has fitted for 3 s), and now asserts the move on at 8.0 and that "b" is never drawn in the
  first column past 563.
- `test_a_wide_card_never_takes_a_column_too_narrow_for_it_at_the_picture_s_right_edge` calls `_fit` without `force`.

## New tests

- Criterion 15, `test_the_column_hold_never_keeps_a_card_past_its_column_s_end` (from the review's `holdend.py`): "b" moves
  once, at 0.5 s, to (216, 142), above the shop; never past 563, folded, dimmed or on an area.
- Criterion 16, `test_a_card_ends_8_u_above_what_it_meets_in_the_middle_of_its_column`: an area at 316; 6 lines, 150 tall.
- Criterion 14 is the changed column's-end test above.

Each was checked to fail without its fix, by a temporary change put back afterwards:

- gap removed (`min(top, end)`): criterion 16 fails;
- the cut-back at the column's end removed: criterion 14 fails;
- round 1's `overlay_layout.py`: criteria 14 and 15 and the changed hold test fail.

## Criterion 11 and the 150% screens

The 150% test passes at every size and text size. The review's `screen150.py` trace (every 0.1 s to 8 s) gives the same
output as round 1 at all six cases: no overlap, keep-out or outside problems; at 1366 x 768 and 150% the long plugin's card
opens at 3.5 s; no other card changes after 0.5 s. The Gaps line stays true.

The review's random sweep (`fuzz.py`, seeds 0 to 149): this round 384 moves, 0 overlaps, 0 cards past their column's end,
1 quick return (seed 116, also on `main` and round 1); round 1: 458 moves, 20 overlaps, 482 past the column's end;
`main`: 808, 72 and 449. The overlaps there were the review's S1 (a forced fit placed below the picture); with `force`
gone that path no longer exists.

## Documentation

- The item's spec: "The column's end is different" is replaced by "The column's end follows the same rule" and a section on
  the column hold, both marked as review-round-1 decisions; the non-goals, the rule and the column hold paragraph say the
  same; criteria 14 to 16 added.
- `docs/design.md` 12.8: the column's end follows the same rule; a card goes back to an earlier column only once it has
  fitted there for 3 s, and is never kept past its column's end; "4-line height" is now "fewest-lines height". Section 19:
  the column's end bullet replaced, and a bullet for the column hold.
- The parent layout spec: the dated note under "Each card in order" corrected, and a dated note under "Sizes that change
  with content" (a move back can now be followed at once by a move on).
- `docs/plugins.md`, the capability's player sentence, and the release note (two more bullets).

## Checks

- `.venv/bin/pytest` (whole suite, in this worktree): 4064 passed, 112 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
