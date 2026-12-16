# Implement round 1

Built from the spec as revised after spec review round 1 (cbd80877). The code is in `leafpeek/host/overlay_layout.py`; the
tests in `tests/test_overlay_layout.py`, each on a clock the test moves, with no sleeps.

## The code

- `_fit`: when the card's rectangle meets something, it gathers everything it meets. If the highest top among them lies
  below the card's top, it tries the room above (`_above`); otherwise, or when that room is too small, it moves below the
  thing that ends highest, plus the 8 u gap (step 1).
- `_above` (new): the room ends 8 u above that top, or at the column's end if that comes first going down, with `force`
  too. The card fits when its held fewest-lines height fits; it shows the most lines whose heights now fit. An open
  "N more" is opened down to the first thing under the card, as on a free place.
- `place`: once per picture, for each default-placed card that is not folded, keeps its fewest-lines height under
  `(name, "least")` before the search. `_forget_open` forgets that key too, so a folded card is judged by its lines now.
- The cut-back of a held height in `place` is unchanged; it draws the card at its height now above the area.
- New helpers `_fewest` and `_least_key`. Docstrings of `Layout`, `_fit` and `_above` say what counts.
- The notices (`_free`) and the dock are unchanged, as the spec says.

## Criteria

Every new test was run once against `main`'s `overlay_layout.py`: all fail there except criteria 3 and 12 (they guard the
rule's other side) and criterion 10's first list order, as the spec expects.

1. `test_a_card_takes_the_room_above_an_area_in_the_middle_of_its_column_at_fewer_lines`: (8, 142), 7 lines, 170 tall, not
   folded or dimmed.
2. `test_a_card_is_placed_above_an_area_at_fewer_lines_rather_than_below_it_at_more`: y 142, 7 lines, in a 300 x 1000
   picture.
3. `test_a_card_goes_below_an_area_when_the_room_above_is_too_small_for_its_fewest_lines`: y 268 with 13 lines; the
   2-line card at y 142, 70 tall. Passes on `main` (the other side).
4. `test_an_area_opening_over_the_middle_of_the_column_shortens_the_card_in_place`: top at 142 at every picture, never
   folded, dimmed or on the area; changes exactly (0 s, 14, 310), (1.0 s, 7, 170), (5.0 s, 14, 310). Also fails when
   `_above` counts lines by held height (checked once).
5. `test_a_card_whose_first_lines_change_height_does_not_hop_above_and_below_an_area`: y 142 at 0 s, 298 from 0.1 s, 142
   at 5.0 s (4 lines). Also fails when the fit is judged by the 4-line height now (checked once).
6. `test_cards_keep_their_order_around_an_area_in_the_middle_of_the_column`: "a" at 142 with 7 lines, "b" at 348 with 14.
7. `test_a_card_takes_the_room_above_a_dragged_card_too`: y 142, 7 lines.
8. `test_an_open_n_more_above_an_area_shows_the_same_lines_as_when_closed`: closed and open both y 142, 7 lines, 170 tall;
   the open one is drawn open and ends at or above 330.
9. `test_a_card_the_player_unfolds_is_judged_above_an_area_by_its_lines_now`: below (y 298) at 0 s; at 1.2 s at y 142
   with 4 lines. Also fails when `_forget_open` keeps the fewest-lines height (checked once).
10. `test_a_card_moves_past_the_thing_it_can_leave_soonest_whatever_order_they_are_listed_in[1]` and `[-1]`: y 218 with
    10 lines for both orders. `main` fails the `[-1]` order (folded).
11. `test_with_every_built_in_plugin_on_nothing_covers_what_is_read` (all six sizes and text sizes) passes. Its docstring
    now says it checks at 1 s, and what is folded when. New assertions: at 150% at 1 s, the folded cards are exactly the
    Debugger at 1280 x 720 and 1024 x 768, and the Debugger and Long at 1366 x 768; at 4 s only the Debugger, at every
    size; at 100% none. The 150% cases at 1280 x 720 and 1024 x 768 fail on `main`.
12. `test_the_column_hold_adds_no_move_when_the_windows_first_settle`: traced every 0.1 s from 0 to 4 s at 1280 x 720 and
    100%: the moves are exactly the Debugger to x 836 and Long to x 376, both at 0.5 s, and the Debugger is never drawn
    in the column at x 376 with its bottom past 515. Passes on `main`; fails when `force` skips the column's end in the
    room above (checked once by hand).
13. Full `.venv/bin/pytest`, `.venv/bin/leafpeek check-rules leafpeek/` (exit 0) and `tcw validate` (0 errors): see
    "Checks".

## The layout item's overstatement (the spec review's item A)

- The capability `apps/overlay`'s Gaps line now says what is true at what time: at 150%, the Debugger's card stays folded
  at each window size tested, and at 1366 x 768 a second, long card is also folded for about the first 3.5 s, then opens.
- The 150% test's docstring says the same, and the test asserts it at 1 s and 4 s (criterion 11).

## Documentation

- `docs/design.md` 12.8, "Keep-out areas": the room above, how it is judged, the column's end being different, moving
  past the thing that ends highest, and "N more" above an area. Section 19: a new dated entry (there were no layout
  entries there to put it under) with the decision, the reason and the trade.
- The parent layout spec: dated notes under "Each card in order" and "Height".
- `docs/plugins.md`: the overlay paragraph says a card shows fewer lines to stay above something in its column.
- Release note: `docs/release-notes/upcoming/2026-12-15-a-card-could-fit-...-looks-at-the.md`, under `## Changed`.
- Capability `apps/overlay`: the player paragraph gains the sentence; Gaps as above.

## Departures from the spec

- None in behaviour. Criterion 11 checks a little more than the spec asks (the state at 4 s), to pin item A's wording.

## Checks

- `.venv/bin/pytest` (whole suite, in this worktree): 4062 passed, 112 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.
