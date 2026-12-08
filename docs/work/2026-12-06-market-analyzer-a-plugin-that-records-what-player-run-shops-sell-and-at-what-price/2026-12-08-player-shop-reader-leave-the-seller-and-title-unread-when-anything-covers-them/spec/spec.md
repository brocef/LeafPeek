# Spec: leave a player shop's seller and title unread when anything covers them

## Capability changes

- Changed: `reading/player-shops`. The seller's name and the shop's title are now left unread (None) when anything but
  their own ink and background is on their line, or when their ink reaches the end of their box (and, for the seller's
  name, which is centred, its start). Before, a cover could shorten or change them. The record's description says so;
  its Gaps gain the one case still not caught (a cover of exactly the background colour).

## Problem

In `leafpeek/builtin/player_shop.py` (as of commit 537fca4), `read_window` read the title as
`_text((window[top:top + LINE, left:left + width] == 0).all(axis=-1))` and the seller as the same with `== 255` (lines
158-161). Only the ink's pixels were looked at; anything else in the area was ignored, so a cover over part of a name
removed letters and the rest was read as if it were the whole name. The rows are read by `_line` (lines 121-126), which
gives None when any pixel is neither the ink nor the background, or when ink is in the line's last two columns.

The request measured 78 wrong readings of the seller out of 237 covers on the owner's own-shop recording. Repeated here
(a script in the scratchpad, not kept) on four captures, with covers stepped one column at a time across the seller's box
and the title's line (a 6-pixel green block over the line's height, a block from a column to the box's end, the
pointer cut from `capture-20261208-123018`, a 2 by 3 grey strip): with the old code, 4 to 8 blocks and 12 to 29
blocks-to-the-end per capture gave a different seller that was not None, and up to 81 per capture gave a wrong title.

### Measurements (all frames with the window: the six `capture-20261208-*` captures, 480 frames of
`m0-p2-1366-sharp-2026-12-03`, 665 of `m0-p2-dell-2-2026-12-03`; positions relative to the window's corner)

- **Seller's box.** A white edge at row 133 and row 149 and columns 12 and 98; inside it, rows 134-148, columns 13-97
  (85 columns). The old area (row 137, columns 14-95) missed the box's first column and its last two.
- **Its blue is a gradient**: one colour per row, darker down the box, from (86, 57, 35) at rows 134-137 to (76, 47, 24)
  at rows 147-148 (blue, green, red). Some pixels are one step off their row's colour in one to three channels (row 142
  has (82, 53, 30), (81, 53, 30) and (81, 52, 29), for instance). Every frame of every recording has exactly the same
  colours per row; none differs by more than one step from the row colours listed in the design.
- **The seller's ink** is pure white (255, 255, 255), with no in-between colours (no smoothing). It sits in rows 137-147
  (the old area's rows) and is **centred** in the box: the five sellers seen start at box columns 11 to 28 (counting the box's first column as 0) and end at 55
  to 73, each centred near column 41-42 of 0-84.
- **The title's box** is white, rows 5-25; its first column (16) is a light grey (252, 252, 252) in every row. The ink is
  pure black, no smoothing, rows 10-20 (the old area's rows), starting at column 20 (left-aligned). The area ran to
  column 509; columns 510-511 are white too.
- In `capture-20261208-123000`, something (black and purple) covers the title box from row 21 down, below the title's
  line; it does not touch the line, and that title must still read.
- Today's readings: every frame reads one seller per recording, and the same title in all frames but one
  (`m0-p2-dell-2-2026-12-03` frame 641, where a cover is on the title and the title already reads None). Titles of
  `capture-20261208-123013` and `-123018` read None (a letter the font does not match).

### Sweep

In `player_shop.py`, the title and seller were the only text read without a check of the other pixels. Other readers
that read a line of text already refuse covers: `shop._line` (a text that reaches the end may go on; covered: None),
`status_bar` name and job (`_text_ink` gives None when covered), the minimap's title (both parts must start where the
game puts them, and the street must be a known one). The sweep was by reading those readers, not by testing each.

## Goals

1. The seller's name is read only when every pixel of its line (rows 137-147, the box's full width, columns 13-97) is
   its white ink or the box's blue for that row (within one step), and its ink is in neither the first two nor the last
   two columns of the box. Otherwise None.
2. The title is read only when every pixel of its line (rows 10-20, columns 17-509) is black ink or white, and no ink
   is in the line's last two columns. Otherwise None.
3. Every seller and title that reads today on the recordings above reads the same.
4. Tests paste covers over each and check None, comparing with the uncovered reading, never with written names.

## Non-goals

- The Market Analyzer (`leafpeek/plugins/market_analyzer/`): another agent is changing it; it takes the reading as it is.
- Reading a seller or title under a cover. Strict: unread rather than wrong.
- The letters the font cannot match (titles of `-123013`, `-123018`) and the capital I / lowercase l question.
- Telling a cover that is exactly the background colour (white over the title, the box's blue over the name). It cannot be
  seen in the picture.

## Design

- `TITLE` becomes (10, 17, 493): its line starts right of the grey column, and ends at column 509 as before. Its white
  box goes on to column 517, past the window's area (review round 1, finding A), so the title has its own end width,
  `TITLE_END = 8`: ink in the line's last 8 columns leaves it unread. A word space leaves at most 7 empty columns between
  two letters in the font (3 after a "1", 3 for the space, 1 before the next letter), so a title cut off at a word space
  always has ink there. Reading on to the box's real end was not chosen: it needs the window's area widened for every
  reader, and the end rule would still be needed at the box's end.
- `SELLER` becomes (137, 13, 85): the box's full width inside its white edge.
- A new constant `SELLER_BLUE`: the 11 row colours of the seller's line. A pixel is background when each channel is
  within 1 of its row's colour.
- `_line`'s check moves to a helper `_only(ink, background, centred=False)`: None when any pixel is neither, when ink is in
  the last `end` columns (2 unless given), and for centred text also in the first two. `_line` calls it; the title is read with
  `_line(area, (0, 0, 0), (255, 255, 255), end=TITLE_END)`; the seller with `_only(white, blue, centred=True)`.
- The module docstring says the title and seller are read the same strict way.

## Acceptance criteria

1. On every frame with the window in the eight recordings above, `read_window` gives the same seller and title before and
   after the change (compared in a script, by value, without writing them anywhere).
2. A 6-pixel green block over the line, a 2-pixel-high grey strip inside it, or the pointer, pasted at every third column
   of the seller's box (columns 13-97), gives seller None, on `m0-p2-1366-sharp-2026-12-03` frame 1,
   `capture-20261208-123008` and `capture-20261208-132223`.
3. The same covers at every third column from the title's start to 8 pixels per letter of its reading give title None,
   on the same three captures.
4. Green blocks just above and just below each line leave both read the same (own-shop frame 1).
5. The seller's name moved (on its blue) so its ink ends two columns before the box's end, or starts two columns after its
   start, reads the same; one column further gives None (own-shop frame 1 and `capture-20261208-132223`).
6. A dot of black ink in the title line's last column gives title None.
7. Criteria 2 and 5's block, strip and end cases fail with the old code (checked by running the new tests against it).
9. A real title (the three captures whose titles have spaces) moved right on its white, cut off at the line's end, with
   the end anywhere inside one of its word spaces, gives title None; moved so its ink ends just short of the last
   `TITLE_END` columns, it reads the same. A drawn title with the font's widest word space (after a "1") cut off the same
   way gives None. (Added in implement round 2, from review round 1's finding A.)
8. `.venv/bin/pytest -q tests/test_player_shop.py` passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no
   errors; the full suite has no failures from this change.

## Risks

- The seller's blue was measured on one machine's captures (two monitors, the same colours exactly). If another display
  setup or a game update shifts it by more than one step, every seller reads None: strict, not wrong, and the tests on the
  captures would not show it. The capability's Gaps say so.
- A name long enough to reach within two columns of the box's ends is left unread. None seen comes closer than 10 columns.
- A title that really ends within the last 8 columns of its line is left unread. None seen comes closer than 300 columns.
  A title with two or more spaces in a row where the line ends could still be read as its first words; whether the game
  keeps two spaces in a row is not known.
- A cover of exactly the background colour (white over the title, say) can still hide letters: nothing in the picture
  tells it from no text.
