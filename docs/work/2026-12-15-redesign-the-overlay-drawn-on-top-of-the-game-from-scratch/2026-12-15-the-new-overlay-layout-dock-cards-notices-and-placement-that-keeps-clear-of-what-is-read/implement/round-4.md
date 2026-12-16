# Implement round 4

Answers review round 3 (rejected), findings 1 to 4.

## Finding 1: a card's height changed with each picture while its lines crossed its cap

- A card's height is now held under its name, folded and whether the player opened "N more" (`_held_key` in
  `overlay_layout.py`), on the normal path, the dragged path and the dimmed one. It no longer depends on whether "N more"
  is drawn open, so lines going back and forth across the cap change what the card shows, not its height.
- The check that a held height never carries a card onto what lies below now applies whenever the held height is taller
  than the place found, not only while the card is drawn open. A held open height can now belong to a card drawn closed.
- "Fewer ▴" still appears only while there is something to fold, so with lines crossing the cap it comes and goes; the
  card's height and the cards below it stay still.
- Recorded in the spec's "Width and height held" rule (review round 3 note).
- Tests:
  - `test_an_open_n_more_keeps_its_height_while_its_lines_go_back_and_forth_across_its_cap`: rows 12, 16, 12... at
    1366 x 768; the height stays 370 to 3.9 s, and drops to 270 only 3 s after the rows stay at 12.
  - `test_an_open_n_more_keeps_its_height_through_the_screen_while_its_rows_cross_its_cap`: the same through the screen.
  - `test_a_held_open_height_never_carries_a_card_closed_again_onto_what_lies_below`: rows drop from 16 to 12 as an area
    appears from 422; the card is 270 tall and clear of it.

## Finding 2: a card the player folded stayed folded for room after unfolding

- The card's open heights are dropped whenever it is drawn folded, by the player as well as for want of room.
- Recorded in the spec's "Each card in order" rule (review round 3 note).
- Test: `test_a_card_the_player_folded_unfolds_at_the_lines_that_fit_when_its_room_shrank_meanwhile`, the reviewer's
  sequence: the card opens at 2.0 s at 6 lines, as a fresh layout places it.

## Finding 3: the dimmed card with no place at all

- It now decides "N more" open as the normal path does (open only with more lines than its cap), draws "Fewer ▴" then,
  and takes the open height.
- Its held height is cut back where it would meet something, as on the normal path. The check uses the rectangle as it
  is drawn, after it is kept inside the picture (a card placed below the band is slid up onto what it would meet).
- Test: `test_the_dimmed_card_with_no_place_at_all_shows_fewer_when_its_n_more_is_open`: a card the player unfolded,
  open at full height, then with no place at all: dimmed, opened, 4 lines, 130 tall.

## Finding 4: the dragged card's condition

- Test: `test_a_dragged_card_with_n_more_open_and_nothing_hidden_is_placed_closed`: a dragged card of 10 lines with
  "N more" open is drawn closed and 230 tall; one of 20 lines is drawn open.

## Each test fails without its fix

Checked by temporary changes to `overlay_layout.py`, each undone afterwards:

- The held key following whether "N more" is drawn open (normal path, or the key itself): both height tests of finding 1
  fail.
- The cut only while drawn open: the "never carries a card closed again" test fails.
- Open heights dropped only when folded for room: the finding 2 test fails.
- The dimmed card never opened, or its held height not cut: the finding 3 test fails.
- The dragged card's "more than 14 lines" condition removed: the finding 4 test fails.

## Checks

- `leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors.
- `tests/test_overlay_layout.py`: 63 passed, 3 skipped (the Windows twins, on the Mac).
- Full suite, `.venv/bin/pytest` in the worktree with these changes: **4017 passed, 65 skipped in 701 s**, exit 0.
