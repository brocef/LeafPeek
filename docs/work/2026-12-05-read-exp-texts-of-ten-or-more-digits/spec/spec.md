# Spec: Read EXP texts of ten or more digits

Written by a planning session on 2026-12-13, against `main` at c4a7d07. Sources:
- `leafpeek/builtin/status_bar.py` and the four committed status bar pictures (`tests/fixtures/status_bar/level-40.png` to
  `level-43.png`, the character's name painted over);
- the numbers font (`leafpeek/builtin/templates/numbers.json`), drawn into memory with `Font.draw`, with both font sets;
- the reference project's EXP table (`~/LeafPeekData/reference/Maple-Classic-Exp-Overlay/maple_exp.py`, lines 248 to 261,
  taken from meowdb.com) and its notes on the percentage-only bar (its `CHANGELOG.md`, "0.9.12-beta").

The probes were scratch scripts outside the repository. They printed measurements and readings only. No picture was written
and no game screenshot was used.

## Capability changes

- **Changed** `leafpeek.capabilities/reading/status-bar`: its gaps gain one line, that an EXP text too long to end before the
  edge of the EXP bar's frame (an eight-digit number with a two-digit percentage, or anything longer) is not read, and that by
  the EXP table and the level-57 boundary players reported no level that shows the number reaches that length. Its description does not change: EXP is already "never
  guessed", and stays so.
- No new capability. No taxonomy change: the status bar's terms (`status-bar-reading`) already cover the EXP text.

## Problem

### What the reader does today

- The EXP area is 106 columns wide and 12 rows high, from column 451 and row -7 relative to the "LV." badge
  (`status_bar.py:74-75`, `"exp": AreaSpec(451, -7, 106, 12)`).
- `number_ink` (`status_bar.py:94-99`) takes as ink every pixel brighter than `INK` (140, line 24), then clears every column
  whose ink reaches the area's top or bottom row (line 98), to leave out the bar's frame.
- `Exp` (`status_bar.py:158-163`) reads that ink with the numbers font, the first character's space beginning at column 3,
  and accepts only the whole pattern `(\d{1,3}(?:,\d{3})*)\[(\d{1,2}\.\d\d)%\]`. `Font.read`
  (`leafpeek/engine/glyphs.py:246-260`) returns nothing unless every pixel of ink is a whole letter at the right spacing.
  Anything else gives `exp`, `exp_percent` and `exp_format` all `None`, reason `unreadable` (`status_bar.py:117-121`).

### Where the frame is

Measured in all four committed pictures, the same in each: the frame's edge is bright in area columns 102 to 105 of the top
row, and 102 to 104 of the bottom row; columns 102 to 104 are bright in every row. Column 101 is never brighter than 92.4.
Columns 0 to 101 of the top and bottom rows hold no ink. So the space a text can use before the frame ends at column 101,
and `number_ink` clears exactly columns 102 to 105.

### How long a text is

Each character's advance in `numbers.json` is 6 columns for a digit, `[` and the `1` alike, 5 for the comma, 4 for the full
stop and 8 for `%`; `]` is 2 wide. Drawn from column 3, the last column of ink is:

| Number | With a one-digit percentage (`[8.88%]`) | With a two-digit percentage (`[88.88%]`) |
|---|---|---|
| 1 to 3 digits | 46 to 58 | 52 to 64 |
| 4 to 6 digits | 69 to 81 | 75 to 87 |
| 7 digits | 92 | 98 |
| 8 digits | 98 | **104** |
| 9 digits | **104** | **110** |
| 10 digits | **115** | **121** |

So every text ends at column 98 or before, or at 104 or after. None ends at 99 to 103.

### What the reader does with each, measured

On the `level-41` picture, with the old text blanked in rows 1 to 10 of columns 0 to 101 (each row's own colour at column 101)
and the frame kept:
- every text ending at 98 or before reads exactly, with `crossover` and with `windows`;
- every text ending at 104 or after gives `None`, `unreadable`, with both sets. At 104 the closing `]` falls in the cleared
  columns 102 to 105; from 106 on it is outside the area. Without the `]` the pattern cannot match;
- the same results in browser-like pictures (`tests/browser_like.py`, `browser=True`): at normal size with the 2 x 2 colour
  blocks starting at the picture's first column and one column in (`across=1`), and of the interface doubled, plain and with
  `smooth=True`, for "977,470[99.99%]", "1,234,567[88.88%]", "9,999,999[99.99%]", "18,888,888[8.88%]",
  "99,999,999[9.99%]" (read) and "10,000,000[10.00%]", "18,888,888[88.88%]", "88,888,888[88.88%]", "100,000,000[1.00%]",
  "100,000,000[10.00%]", "999,999,999[99.99%]" (refused).

This confirms the comment of 2026-12-06 and adds the eight-digit texts with a one-digit percentage, which read.

### What the game can show

Two sources, each giving one fact:
- **EXP per level**: the reference project's EXP table (`maple_exp.py`, lines 248 to 261, taken from meowdb.com) gives
  977,471 EXP for level 56, 1,031,036 for level 57 and 5,684,790 for level 89. It says nothing about the display.
- **Where the number stops being shown**: the reference project's `CHANGELOG.md`, "0.9.12-beta", from players' reports:
  "about Lv 57 and up, where a level needs a million EXP or more", the game shows only the percentage
  (`docs/findings-m0-situations.md`, "EXP display formats").
- Together: in the number-and-percentage layout the number is at most 977,470: six digits, ending at column 87, 14 columns
  clear of the frame.
- LeafPeek has not seen that boundary: the owner's highest character is level 46 (the recordings' labels show levels
  40, 41, 45 and 46), and recording it is its own inbox item. If the boundary were later than the reference says, the number still
  stays below 10,000,000 through level 89 (level 89 needs 5,684,790), and every number below 10,000,000 reads. Only from
  level 90 (11,938,059) could a number reach 10,000,000 with a two-digit percentage, and that text would be refused.
- The EXP digits are the game's artwork, the same under both font sets (design section 9; `numbers.json` has no `windows`
  overlay, `leafpeek/builtin/templates/windows/` holds only `mesos.json`, `minimap.json` and `names.json`).
- **The frame and the digits on Windows** (measured by the Windows session's reviewer, 2026-12-13, review round 1 of this
  spec): in the 14 Windows recordings that show a status bar, the first and last frame of each, at 2560 x 1440 (interface
  doubled) and 1280 x 720 (normal size), the frame's top row is bright at area columns 102 to 105, its bottom row at 102 to
  104, and column 101 is never brighter than 92.4: the same as the Mac's pictures. On three real Windows EXP texts the ink
  matched `Font.draw` with `numbers.json` pixel for pixel.

### Why not read the longer texts

An eight-digit number with a two-digit percentage runs 3 columns into the frame. No picture shows how the game draws text
over its frame (on top, beneath, or cut off), and no level that shows the number can produce such a text. Widening the area
or clearing fewer columns would mean reading pixels whose meaning is guessed, for a value the game does not show. The
2026-12-06 comment asked the owner whether to do it now or once a value is seen; this spec decides: not now (Decision 1).

### Sweep for the same defect elsewhere

A text that outgrows a fixed area: checked in every reader that reads a number from a fixed-width area.
- HP and MP (90 columns each, `status_bar.py:75`): "[99999/99999]" drawn from column -1 ends at column 72.
- Inventory mesos (98 columns, `leafpeek/builtin/inventory.py:24`) and an NPC shop's mesos (88 columns,
  `leafpeek/builtin/shop.py:28`): the largest amount, "2,147,483,647", is 68 columns wide with `crossover` and 71 with
  `windows`.
- Player shop prices can pass their line's end; the completed item `2026-12-13-player-shop-rows-...` handles that.
- Slot counts and gain messages are not fixed-width areas read from one end: counts check for a further digit, and gain
  lines are matched whole. Left out of the sweep for that reason.
No other reader has the problem.

## Goals

1. Settle the question left for the owner, with the reasons, in the design document and the capability.
2. Pin, with tests in both font sets and in a browser's pictures, that every EXP text the reader can see whole is read
   exactly, and every longer one is refused, so a later change cannot start reading one short or wrong.

## Non-goals

- Reading EXP texts that reach the frame (Decision 1).
- The percentage-only bar, the EXP table, and the level-and-EXP check against the table.
- Any change to HP, MP or mesos reading.
- A capture from the game (Decision 4).

## Design

No change to how anything is read. `StatusBar.areas["exp"]`, `INK`, `number_ink` and `Exp`'s pattern stay as they are.
The changes are tests, one comment, and documents.

1. **Tests**, in `tests/test_status_bar.py`:
   - A helper that writes an EXP text onto the real bar with the frame kept: the `level-41` picture, rows 1 to 10 of area
     columns 0 to 101 set to each row's colour at column 101, then the text's ink (drawn with `numbers.json` of the font set
     under test, `Font.load("numbers", font_set)`, from column 3, cut at the area's width) set to white. Drawing with the set
     under test matters: without it the `windows` leg would draw with `crossover` and test nothing of its own.
   - A check of the helper's pictures: the frame is there (area columns 102 to 104 are brighter than `INK` in every row, and
     columns 102 to 105 in the top row), and the top and bottom rows have no ink in columns 0 to 101.
   - A sweep at normal size, with each font set: for every number of 1 to 10 digits made of a first digit (1 to 9) and the
     rest all 0, all 1 or all 8, with the percentages 9.99, 10.00 and 99.99, the text is drawn and the end of its ink found.
     Ink ending at 98 or before must read exactly (`exp`, `exp_percent`, and `exp_format` "number_and_percent"); ink ending at
     104 or after must give all three `None` with reason `unreadable`; no text may end at 99 to 103.
   - The eleven texts listed under "What the reader does with each" in browser-like pictures, with each font set, in four
     kinds: normal size with the colour blocks from the first column, normal size with them one column in (`across=1`),
     doubled, and doubled with `smooth=True`. The five to read are read exactly, the others refused. At width 1366 the
     area's columns 101 and 102 share one 2 x 2 block, so the frame's colour can spread into column 101; with `across=1`
     column 101 shares its block with 100 and column 102 with 103 instead. Both are covered.
2. **A comment** on `number_ink`: the frame's edge is at area columns 102 to 105, a text whose ink ends at 98 or before is
   read whole, and a longer one loses its `]` there (or past the area) and is refused. It also says what holds against a
   short reading: the closing `]` the pattern asks for, and `Font.read`'s check that the first letter starts at column 3.
   Since the number sits left of the `%`, which must also be in view, no loss at the right end can shorten the number
   (spec of this item).
3. **Documents**: design section 6.5 gets the rule and its reasons, each with its source (EXP per level from the reference
   project's table, from meowdb.com; the boundary at about level 57 from players' reports in its CHANGELOG, not yet seen
   by LeafPeek; the frame). Its first sentence, which says the status bar reads EXP as "number and percentage, or
   percentage only", is corrected in the same edit: only the number and percentage is read, and the percentage-only bar is
   a listed gap. The capability's gaps gain the line above.

### Decisions

1. **Longer texts are refused, not read.** By the EXP table and the reported level-57 boundary, the game shows at most six digits in this layout, and every text up
   to seven digits (or eight with a one-digit percentage) already reads. Reading further would mean guessing how the game
   draws text over its frame, from no picture. Refusing is safe, and costs nothing at any level the number is shown.
2. **The area and the clearing stay as they are.** The two choices the request offered (widen the area, or clear fewer
   columns) both read the frame's columns; neither is needed for a text that fits.
3. **Seven-digit numbers, and eight with a one-digit percentage, stay read** although, by the table and the reported
   boundary, the game does not show them. They read exactly (every pixel matched), and refusing a correct reading would only lose data if the
   reference project's boundary turns out to be wrong. The check against the EXP table, once it exists, is where an
   impossible value belongs.
4. **No new capture.** The owner's characters are at most level 46, where the number has at most six digits, which the
   committed pictures already show (`level-41`: "244,913[75.53%]"). A text of seven or more digits cannot be shown to the
   owner, so it cannot be captured; the boundary at level 57 is the existing inbox item's work, and a comment on that item
   asks whoever records it to note the largest number shown in the number-and-percentage layout. If that is ever eight
   digits with a two-digit percentage, this decision is revisited. On Windows the frame is in the same place and the EXP
   digits match the shared letters in the 14 Windows recordings (above), so no Windows capture is needed either.
5. **The title stays.** "Ten or more digits" counts the characters of "18,888,888". Renaming would move the folder that
   other notes point to; the spec says what the item does.

## Acceptance criteria

Each is checked by running the tests named in the plan, with `.venv/bin/pytest`.

1. With the frame kept on the `level-41` picture, at normal size, and with each font set (`crossover`, `windows`): every
   EXP text in the sweep (Design 1) whose ink ends at column 98 or before reads exactly, giving `exp` equal to the number,
   `exp_percent` equal to the percentage and `exp_format` "number_and_percent". This includes "977,470[99.99%]", the largest
   number the game shows by the table and the reported boundary, and "99,999,999[9.99%]".
2. In the same pictures, every text in the sweep whose ink ends at column 104 or after gives `exp`, `exp_percent` and
   `exp_format` all `None`, each with reason `unreadable`. No text of the sweep gives any other value.
3. No text of the sweep has its last ink at columns 99 to 103.
4. The helper's pictures keep the frame: area columns 102 to 104 are brighter than `INK` in all 12 rows, columns 102 to 105
   in the top row, and the top and bottom rows have nothing brighter than `INK` in columns 0 to 101.
5. In browser-like pictures (`browser_like`, `browser=True`) of the four kinds in Design 1 (normal size; normal size with
   `across=1`; doubled; doubled with `smooth=True`), with each font set: "977,470[99.99%]", "1,234,567[88.88%]", "9,999,999[99.99%]", "18,888,888[8.88%]" and "99,999,999[9.99%]" read
   exactly, and "10,000,000[10.00%]", "18,888,888[88.88%]", "88,888,888[88.88%]", "100,000,000[1.00%]",
   "100,000,000[10.00%]" and "999,999,999[99.99%]" give all three values `None`, reason `unreadable`.
6. `leafpeek/builtin/status_bar.py` changes only in comments: `git diff main -- leafpeek/builtin/status_bar.py` shows no
   changed line outside a comment or docstring.
7. Design section 6.5 says: the EXP text is read when its ink ends before the frame (column 98 or before); a longer one is
   refused; by the reference project's EXP table (from meowdb.com) and the level-57 boundary from players' reports in its
   CHANGELOG, each credited to its own source and the boundary marked as not yet seen by LeafPeek, the number shown is at
   most 977,470, and below 10,000,000 through level 89. Its first sentence no longer says the percentage-only bar is read.
   The capability `reading/status-bar` lists, under gaps, EXP texts too long to end before the frame.
8. The whole suite passes (`.venv/bin/pytest`), `.venv/bin/leafpeek check-rules leafpeek/` exits 0, and `tcw validate`
   passes.

## Risks

- **A wrong value.** The only way to get one would be a text the reader sees only in part that still matches the whole
  pattern. What protects against a short reading is two checks already in the code: the pattern asks for the closing `]`,
  and `Font.read` asks the first letter to start at column 3 (so no letters can be missing on the left). A text that does
  not fit loses its `]` (cleared at columns 102 to 105, or outside the area from 106). Even without the `]` check the
  number could not come out short, since it sits left of the `%`, which must still be in view: making the `]` optional
  (the deliberate break in plan step 1) makes the reader give the correct number, not a wrong one, and no change the
  reviewers or this spec found makes a cut-off text read wrong. So the tests of criteria 1, 2 and 5 hold the refusal,
  which is the promise this item makes; they are not themselves what stops a short reading.
- **The reference project's boundary is wrong.** Then numbers of seven digits may appear at levels 57 to 89; they read
  (criterion 1). From level 90 a number of 10,000,000 or more with a two-digit percentage would be refused: EXP stops for
  that player, and the group check holds the last accepted value. That is the accepted cost of Decision 1, and the
  percentage-only item would bring it back up when it records a high character.
- **The game moves or redraws its frame.** The tests use the committed pictures, so they would not notice. The four
  committed pictures and the 14 Windows recordings agree on the frame's place; a change would show first as
  unreadable EXP in a replay, never as a wrong one, since the clearing works on whatever reaches the top or bottom row.
- **A Windows overlay for the numbers later.** Then the widths in the table above could change. The sweep runs with the
  `windows` set, so it would fail and the boundary would be measured again.
- **A browser's colour spread.** In a browser's picture the frame's brightness could spread into column 101. Where it
  reached the top or bottom row the column would be cleared, which takes nothing of a text ending at 98; where it showed
  only in middle rows it would be ink no letter explains, and the text would be refused, not misread. At width 1366 the
  area's columns 101 and 102 share a 2 x 2 colour block, so criterion 5 tests both that alignment and the one a column
  in (`across=1`), and the doubled picture with `smooth=True`, where colour spreads past its own block. All read as at
  normal size (measured).
