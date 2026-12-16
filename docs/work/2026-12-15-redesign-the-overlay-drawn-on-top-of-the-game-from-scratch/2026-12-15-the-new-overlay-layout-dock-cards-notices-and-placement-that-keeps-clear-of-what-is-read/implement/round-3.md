# Implement round 3

Answers review round 2 (rejected), findings 1 to 3. Findings 4 and 5 were not taken in this change.

## Finding 1: a card folded for want of room stayed folded

- While a card is folded for want of room, its open heights (closed "N more" and open "N more") are no longer held:
  `Held.forget` drops them each picture it is folded. It shows no lines then, so nothing can jump.
- So it "fits" again as soon as there is room for the lines it would show there, and unfolds 3 seconds after that. When it
  unfolds, its height is held from then on as usual.
- Recorded in the spec's "Placement" rules (review round 2 note).
- Test: `test_a_card_folded_for_room_unfolds_once_it_fits_at_fewer_lines`, the reviewer's sequence (300 × 768, the card
  above grows from 60 to 250 at 1 s). The card folds at 1.0 s and unfolds at 6 lines about 3 s later, and stays open to
  60 s. Without the change it fails: the card stays folded.

## Finding 2: the 3-second automatic unfold is tested

New tests, each on a clock the test moves:

- `test_a_card_folded_for_room_unfolds_three_seconds_after_the_room_comes_back`: an area across the column from 1 s to
  2 s; the card is folded from 1 s and unfolds at 5 s.
- `test_the_three_second_wait_starts_again_when_the_room_is_lost_during_it`: the area is back from 3.5 s to 4 s; the card
  unfolds at 7 s, not 5 s.
- `test_a_card_whose_title_bar_has_no_place_is_folded_and_dimmed_and_waits_three_seconds_too`: an area down past the band;
  the card is folded and dimmed, then folded at full strength once the area goes at 2 s, and unfolds at 5 s.
- `test_a_card_folded_for_room_waits_three_seconds_to_unfold_and_its_chip_unfolds_it_at_once`, through the screen: at 6 s
  the room has been back for a second and the card still waits, folded, with the chip's folded dot; a press on the chip
  unfolds it at once.

Checked by temporary changes to `overlay_layout.py`, each undone afterwards:

- `_fold_for_room` replaced by "fold exactly when it does not fit" (no wait): all five tests above fail.
- The wait not started again when room is lost: the "starts again" test fails.
- The `forget` call removed: the finding 1 test fails.

## Finding 3: "Fewer ▴" with nothing to fold

- Placement now decides whether "N more" is open: only for a card with more lines than its cap where it stands. This
  covers the normal search and a dragged card (more than 14 lines). `Placed.opened` records it, and the screen draws
  "Fewer ▴" from it, not from the player's click alone.
- `CardBox` has a second height, `open_height`, with "Fewer" in place of "N more". `height` is now always the closed
  height, so a card no longer has room taken for a "Fewer" it will not show.
- The player's "N more" stays open in the screen, so if the card's lines grow back, it opens again.
- Recorded in the spec's card "Height" rules (review round 2 note).
- The brief asked to restore round 1's `units > cap` test in `card_height`. That test is false once every line is shown
  open (the cap is then the number of lines), so "Fewer" would vanish from a fully open card. Comparing with the closed
  cap in placement avoids that.
- Tests: `test_fewer_is_drawn_only_when_an_open_n_more_has_something_to_fold` (placement) and
  `test_fewer_is_not_drawn_on_a_card_whose_lines_dropped_after_n_more_was_opened` (through the screen: 20 rows opened,
  dropped to 5, grown back to 20). With "N more" opened whatever the lines, both fail.

## Checks

- `leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors.
- `tests/test_overlay_layout.py`: 57 passed, 3 skipped (the Windows twins, on the Mac).
- Full suite, `.venv/bin/pytest` in the worktree with these changes: **4011 passed, 65 skipped in 743 s**, exit 0.
