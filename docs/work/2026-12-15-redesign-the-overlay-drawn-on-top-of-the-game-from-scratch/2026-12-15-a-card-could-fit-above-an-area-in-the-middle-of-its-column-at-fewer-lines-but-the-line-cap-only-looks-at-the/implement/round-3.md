# Implement round 3

Fixes review round 2 (review/round-2.md), with the orchestrator's decision on finding 2. The code is in
`leafpeek/host/overlay_layout.py` (`place`, the cut-back of a held height); the tests in `tests/test_overlay_layout.py`, on
a clock the test moves, with no sleeps.

## The code

- **An open "N more" card is not cut back at the column's end (finding 1).** The column's-end test now applies only to a
  closed card. An open card's held height is still cut back to its height now where it would meet what lies below it, the
  band included, as on `main`.
- **A closed card is cut back to the room's end (finding 2).** When its held height would pass its column's end, it is drawn
  down to that end (`max(height now, end - y)`) instead of at its height now, so it keeps a steady height there while its
  lines' heights change. It is never drawn past the end. The obstacle test runs after this, on the cut-back height.
- **Wording (finding 3).** The `HOLD` comment now says a card goes back to an earlier column only 3 s after its last move,
  and moves on to a later one at once. The criterion 2 test's docstring says the same, and that in its scenario the card
  moves at most once in 3 s because the neighbour's held height stays tall; its assertion is unchanged.

## Tests

- Changed: `test_a_card_whose_room_shrinks_at_the_column_s_end_gets_shorter_in_place` (criterion 14). "b" is drawn at
  (8, 400), 163 tall (to the column's end at 563) from 1.0 s to 4.0 s, and 150 tall from 4.0 s, when its held height shrinks.
  Its changes of state are unchanged: 14 lines at 0 s, 6 lines at 1.0 s, never folded.
- New: `test_a_card_cut_back_at_the_column_s_end_keeps_a_steady_height_while_its_lines_change` (criterion 14, second part,
  from the reviewer's `q2c.py`): "b"'s lines 20 or 26 tall on alternate pictures; drawn 163 tall at every picture from 1.0 s
  to 4.0 s, never past 563.
- New: `test_an_open_n_more_card_keeps_its_held_height_past_the_column_s_end` (criterion 17, from `q2open.py`): a 28-line
  open card, one line wrapping on every other picture, over 4 s: open and past 563 at every picture, at most 1 height change.

Each was checked to fail without its fix, by a temporary change put back afterwards:

- the column's-end test applied to open cards again: the open-card test fails (alone);
- cut back to the height now instead of the room's end: test 14 and the steady-height test fail.

The reviewer's scripts on this round: `q2open.py` gives 1 height change; `q2c.py` gives 163 from 1.0 s, then one change at
4.0 s.

## Documentation

- The item's spec: the cut-back bullets in "The column's end follows the same rule", criterion 14, the example under it, a
  new criterion 17, and a note at the top.
- `docs/design.md` 12.8: a closed card's held size is cut back to its column's end; an open "N more" card reaches past it.

## Checks

- `.venv/bin/pytest` (whole suite, in this worktree): 4066 passed, 112 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
