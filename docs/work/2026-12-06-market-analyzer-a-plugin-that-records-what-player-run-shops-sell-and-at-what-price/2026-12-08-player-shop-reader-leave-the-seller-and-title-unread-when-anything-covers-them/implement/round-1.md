# Implement, round 1

## What changed

- `leafpeek/builtin/player_shop.py`:
  - `TITLE` (10, 17, 493): the title's line starts right of the light grey column at the box's left edge (column 16).
  - `SELLER` (137, 13, 85): the seller's box at its full width inside its white edge (before: columns 14-95, missing the
    first column and the last two).
  - `SELLER_BLUE`: the box's blue for each of the line's 11 rows. A pixel within one step of its row's colour in each
    channel is background.
  - `_only(ink, background, centred=False)` holds the check `_line` made (only ink and background; no ink in the last two
    columns), plus the first two columns for centred text. `_line` calls it, unchanged in behaviour.
  - `read_window` reads the title with `_line` (black on white) and the seller with `_only(..., centred=True)`; a seller's
    line cut off by the screen's edge is None.
  - The module docstring says the title and seller are read the same strict way.
- `tests/test_player_shop.py`: `test_a_seller_with_anything_over_it_is_not_read` and
  `test_a_title_with_anything_over_it_is_not_read` (block, strip and pointer at every third column, three captures each:
  spec criteria 2, 3), `test_covers_beside_the_seller_and_title_leave_them_read_the_same` (4),
  `test_a_seller_reaching_either_end_of_its_box_is_not_read` (5), `test_a_title_reaching_the_end_of_its_line_is_not_read`
  (6). They compare with the uncovered reading or check None; no seller name or title is written. They skip when the
  owner's captures are absent.
- `reading/player-shops`: description (a row, the title or the seller's name that anything covers is left unread, as is
  one whose text reaches the end of its box) and Gaps (a cover of exactly the background's colour; the blue measured on
  one machine).

## Measurements

As in the spec. Criterion 1: on all 1,151 frames with the window (the six `capture-20261208-*`, 480 of
`m0-p2-1366-sharp-2026-12-03`, 665 of `m0-p2-dell-2-2026-12-03`), the seller and title read the same before and after
(compared as hashes in the scratchpad). The cover experiment over four captures (block, block to the end, pointer, white
block, grey strip at every column): before, up to 29 wrong sellers and 81 wrong titles per capture; after, none wrong;
every cover inside a line gives None, except white over the title's white, which cannot be seen. No crops were made.

## Checks

- Criterion 7: with the old module restored and the new tests run, 14 failed (all block and strip cases and the end
  cases; the pointer cases already gave None before). The module was put back afterwards.
- `.venv/bin/pytest -q tests/test_player_shop.py`: 60 passed.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.
- Full suite (`.venv/bin/pytest -q`): 1192 passed, 4 skipped, 0 failed. It started before the last small edit (a seller
  line cut off by the screen's edge reads None); `tests/test_player_shop.py` was run again after it: 60 passed.

## Open

- The seller's blue is exact to one machine's captures; another display could make every seller unread (in Gaps).
