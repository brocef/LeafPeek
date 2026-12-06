# Spec: read double-size interface pictures from a browser's screen sharing

## Capability changes

- Changed: `leafpeek.capabilities/reading/status-bar`. Its gap "only where the interface is drawn at 1x or exactly
  doubled" narrows: a doubled interface whose pixels are near copies (a browser's video pictures) is read too.
- Changed: `leafpeek.capabilities/tools/browser-check`: the check now reads the status bar from Chrome's pictures of
  a double-size interface. Its status stays Supported.
- No taxonomy change.

## Problem

All findings below are from the owner's run (`browser-check/20261205-170652` in the data folder: pictures 001, 005,
010, 015, 020, Chrome 158 on Mac, NV12, 2560 x 1440, interface at double size) and one picture from the Mac's own
capture taken straight afterwards.

1. **The double-size test needs exact copies.** `_scale` (`leafpeek/engine/analysis.py:51-58`) calls a picture
   double size only when more than 95 % of the status bar's 2 x 2 blocks are one colour exactly. In Chrome's
   pictures 25 % to 50 % are. The picture is then read at normal size, and the status bar is not found
   (`unsupported_display_mode`, `leafpeek/builtin/status_bar.py:73`).
2. **The blocks may start on an odd row.** Picture 001 is one row lower than the others. Taking every other pixel, or
   averaging blocks that start on even rows, mixes two of the game's pixels. The mean difference inside a block
   tells the right start apart clearly: 1.26 to 1.31 at the right one, 9.3 or more at the three others (0.06 for
   the Mac's capture). Finding the "LV" badge does not: it is found at either row.
3. **The level's digits are fainter.** `level_tiles` (`status_bar.py:82-88`) takes white as all three channels above
   235. Chrome's averaged pixels at the digits' edges are 200 to 235, so the digits do not equal any stored digit.
   With 200 they equal the stored ones exactly (implement round 1 lowered it to 170 for blocks that start on an odd row). The Mac's capture has no pixel between 150 and 235 in the badge.
4. **The bar behind the job varies a little more.** `_text_ink` (`status_bar.py:157-171`) treats the job or name as
   covered when the bar behind it differs by more than 2 within a row. In Chrome's pictures it differs by 3. A real
   cover differs by tens (97 in picture 001 read at the wrong row).
5. **The brackets' corners are fainter.** `number_ink` (`status_bar.py:76-79`) takes the brackets as green minus blue
   above 90. In picture 001, a bracket's corner pixels fall between 60 and 90, so HP, MP and EXP are not read. In
   the Mac's capture the brackets are 153 and the bar is 0 or below.

Averaging each 2 x 2 block with all five fixes in place (tried by hand, outside the code), all five pictures read
every value right: level 44, the job, the name, and EXP, HP and MP matching the screen.

## Goals

- A picture whose interface is drawn at double size with near copies, starting on an even or an odd row or column,
  is read as well as an exact one.
- Every picture that is read today reads exactly the same.

## Non-goals

- A browser's pictures of the interface at normal size.
- The inventory, shops, item names and gain messages in browser pictures: they are measured in QA, not changed.
- Pictures from browsers other than Chrome on Mac.

## Design

1. **Analysis** (`leafpeek/engine/analysis.py`).
   - An exactly doubled picture is handled as today (every other pixel, no offset).
   - Otherwise the picture is first read at normal size, as today. When it is at least 1440 rows tall and no panel
     is found at normal size, the core also tries it at double size. It picks the block start (row 0 or 1, column
     0 or 1) at which the 2 x 2 blocks of the status bar strip differ least, and averages each block into one pixel.
     If any panel is found in that picture, that reading is used.
   - The block start is only chosen by this measure; whether the picture is double size is decided by a panel
     being found, since the measure alone separates near copies (about 1.3) from a normal-size interface (about
     4.0, the committed pictures in a 2560 x 1440 window) by too little.
   - `ReadArea` places add the block start, so the overlay and the debugger draw in the right place.
2. **Status bar readers** (`leafpeek/builtin/status_bar.py`): the level's white from 235 to 170 (200 at first; see implement round 1); the brackets' green
   from 90 to 60; the bar behind a job or name may differ by 4 within a row instead of 2.
3. **Nothing else**: `browser-check`, the host and the engine loop all call `analyse`, so they gain it.

## Acceptance criteria

1. `.venv/bin/pytest` passes, with every existing test unchanged.
2. A new test builds a double-size picture from a committed status bar picture, turns it into a browser-like
   picture (BT.709 limited range, colour averaged over 2 x 2 blocks, as `tools/measure_tolerant_reading.py`'s
   `browser_like` does) and reads every value of `EXPECTED` from it, with the blocks starting at row 0 and at row 1.
3. A new test: a picture 1440 rows tall with the interface at normal size reads as before and reports scale 1.
4. A new test: the areas reported for an odd-row picture are at the picture's own coordinates (the level badge's
   area starts on the odd row).
5. On the owner's five pictures, `leafpeek.tools.browser_check.read` gives level 44, the job Bandit, the name, and
   EXP, HP and MP equal to the screen in each (checked in QA; the pictures are not committed).
6. The Mac's capture picture taken during the investigation reads the same values before and after the change.
7. `leafpeek check-rules leafpeek/` exits 0; `tcw validate` reports no errors.

## Risks

- Lower thresholds could let a cover through or misread a digit. Mitigation: the Mac's capture has no pixel values
  in the new ranges, and every existing test (covers included) must still pass.
- Extra work for tall pictures in which nothing is found at normal size: one halving and one search per frame.
  Accepted; it does not apply when the status bar is found.
- Five pictures from one computer are little evidence. QA reruns the check with more on screen.
