# Implement round 1

The code is in `leafpeek/host/overlay_layout.py` (`place`, `_fit`, the `_hold` docstring); the tests in
`tests/test_overlay_layout.py`, on a clock the test moves, with no sleeps.

## Each defect

1. **A place below the picture: not fixed by the line cap change; fixed now.** `_fit` returns None once its y reaches the
   picture's bottom (the check used to run only after something was met). Test:
   `test_a_card_is_never_placed_below_the_picture_when_its_column_s_top_is_pushed_past_the_band`.
2. **The unrecorded natural place: fixed by the line cap change, confirmed.** Test:
   `test_a_card_moved_at_once_because_its_held_column_no_longer_fits_stays_there`. It passes on `main` and fails when the
   record in `_hold` is taken out (the card jumps back at 2.1 s and stays until 4.0 s).
3. **A held column index whose x moves: real; fixed now.** Columns made by a search that found no room, from a column still
   empty, kept that x for the cards after it. After each card is placed, the empty columns after its own are dropped and made
   again when needed. Test: `test_a_column_s_x_does_not_depend_on_a_search_that_found_no_room` (the card drawn at 478 and 424
   by turns on `main`; at 424 now). An x change from an area or a held width of an earlier column remains, and is not counted
   as a move: both are held themselves (areas 0.5 s and 3 s, widths 3 s).
4. **A folded title bar with no column hold: fixed now.** Folding for room is decided from the open search; `_hold` then
   runs once, on the place of the card as drawn. Test: `test_a_title_bar_folded_for_want_of_room_is_held_in_its_column`.
   The sweep showed a second cause, a neighbour's drawn height following its lines when its held height met something below
   it; that cut-back now stops 8 u above the thing met, as at the column's end.

Each new test was checked to fail with its change taken out, one at a time, and on `main` (four of five fail there; the
defect 2 test passes, as expected). Taking out the 8 u cut-back fails the two tests changed for it.

## Tests changed

- `test_an_area_opening_over_the_middle_of_the_column_shortens_the_card_in_place`: drawn 180 (to 8 u above the area) from
  1 s, 170 from 4 s; the line changes are as before.
- `test_a_held_open_height_never_carries_a_card_closed_again_onto_what_lies_below`: 272 rather than 270.
- `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` at 1366 x 768, text size 1.5: the Debugger's title bar
  keeps its column for 3 s after it folds (1 s to 4 s), taking the room the long card would open in, so the long card opens
  at 7 s rather than 4 s. The test now draws at 4 s and checks at 7 s. (Corrected in review round 1: drawn every 0.1 s, the
  title bar is held from 0.5 s to 3.5 s and the long card opens at 6.5 s; the test checks only at 7 s. Round 2 removes the
  delay.)

## Sweep

`fuzz4.py` (scratchpad `hold3/`): generators A (`lcr/fuzz.py`), B (`lcr2/oscx.py`) and C (B with 4 to 7 taller cards, so
cards fold for room), 1000 seeds of 20 s each, areas through `Steady`. Over band = a card drawn reaching into the band (all
dimmed); A-B-A = a card's x back where it was within 3 s; flip = the same within three pictures.

| | moves | overlap | past end | over band | A-B-A | A-B-A after 1 s | flip |
|---|---|---|---|---|---|---|---|
| A, main | 2891 | 0 | 0 | 1223 | 13 | 12 | 0 |
| A, now | 2876 | 0 | 0 | 161 | 12 | 11 | 0 |
| B, main | 4442 | 0 | 0 | 2371 | 154 | 127 | 20 |
| B, now | 4239 | 0 | 0 | 0 | 33 | 15 | 3 |
| C, main | 16589 | 0 | 0 | 45643 | 4508 | 4218 | 3796 |
| C, now | 11827 | 0 | 0 | 4713 | 241 | 69 | 29 |

The pictures still over the band are cards with no free place at all, even for a title bar (drawn dimmed, as designed). The
remaining flips are in the first half second, before areas settle and sizes are held, and A-B-A moves after 1 s follow
areas coming and going, a fold or unfold, or a move back at once because the held column is before the card above's or no
longer fits (rules not changed here). The reviews' own scripts, seeds 0 to 399: `lcr/fuzz.py` 1201 to 1193 moves, quick
hops 7 to 10 (the three new ones are title bars moving up and down in their column as an area comes and goes, x unchanged);
`lcr2/oscx.py` A-B-A 66 to 7, most moves in 3 s 14 to 3.

## Documentation

- The spec, the plan and `capabilities.yaml` (no capability change).
- `docs/design.md` 12.8, "Keep-out areas": the cut-back to 8 u above what lies below, and the title bar's column hold; the
  decision log's line cap entry gets this item's bullet.

## Checks

`leafpeek check-rules leafpeek/` exits 0; `tcw validate` gives 0 errors; the full suite in the worktree: 4101 passed, 112 skipped (11 min).
