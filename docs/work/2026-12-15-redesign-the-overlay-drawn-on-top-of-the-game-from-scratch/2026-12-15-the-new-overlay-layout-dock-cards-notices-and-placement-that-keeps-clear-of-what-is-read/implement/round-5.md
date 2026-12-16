# Implement round 5

Answers review round 4 (rejected), findings 1 to 3.

## Finding 1: a height held from before "N more" was opened went on counting

- Each card's height is now kept through `Layout._keep_height` in `overlay_layout.py`, on the normal path, the dragged
  path and the dimmed one. For a card that is not folded, it drops the height held under the other "N more" key before
  keeping the new one. So once the player opens "N more", the closed height from before is gone, and `_fit` judges by the
  closed height of the moment.
- Recorded in the spec's "Width and height held" rule (review round 4 note).
- The round 3 reproduction of lines crossing the cap still holds at 370: that card's "N more" stays open, so only one key
  is kept.
- Tests, from the reviewer's two sequences (card "a" 60 tall above "b" with 20 lines; "N more" opened at 1 s, lines down
  to 4 at 3 s, "a" grows to 300 at 8 s):
  - `test_a_height_held_from_before_n_more_was_opened_no_longer_counts_once_it_is_open`, at 1366 x 768: from 8 s on, "b"
    is at (8, 450), 110 tall, in the first column, as a fresh layout places it, and never folded.
  - `test_a_card_with_n_more_open_is_never_folded_for_room_by_a_height_from_before_it_was_opened`, at 300 x 768: "b" is
    never folded, and from 8 s on it is at (8, 450), 110 tall.

## Finding 2: reopening "N more" showed an old open height

- Cured by the fix for finding 1: closing "N more" drops the open height held.
- Test: `test_reopening_n_more_shows_its_open_height_now_not_one_from_before_it_was_closed`: open at 20 lines (450),
  closed at 1 s (330), reopened at 12 s with 16 lines: 370 at once.

## Finding 3: the dragged path's dropping of open heights when folded

- Test: `test_a_dragged_card_unfolded_shows_its_height_now_not_one_from_before_it_was_folded`: a dragged card of 14 lines
  (310 tall) is folded by the player at 0.5 s, its lines drop to 4, and it is unfolded at 1 s: 110 tall at once.

## Each test fails without its fix

Checked by temporary changes to `overlay_layout.py`, each undone afterwards:

- `_keep_height` not dropping the other key: the two finding 1 tests and the finding 2 test fail.
- The dragged path's `if card.folded: self._forget_open(card.name)` removed: the finding 3 test fails.

## Checks

- `leafpeek check-rules leafpeek/`: exit 0.
- `tcw validate`: 0 errors.
- `tests/test_overlay_layout.py`: 67 passed, 3 skipped (the Windows twins, on the Mac).
- Full suite, `.venv/bin/pytest` in the worktree with these changes: **4021 passed, 65 skipped in 713 s**, exit 0.
