# Plan: Read EXP texts of ten or more digits

The spec changes no reading. The work is tests that pin what the EXP reader does with long texts (step 1), then one comment
and the documents (step 2), then the checks (step 3). The tests pass after every step, since they describe what the code
already does; step 1 says how to show that each test would fail against a reader that broke the promise.

Who does what: every step runs on the Mac (or any computer with the repository: the tests draw their own pictures and read
no owner data). No step needs the game, the owner, or the Windows session.

## Collection task

None (spec Decision 4): no character the owner has can show an EXP number of seven or more digits, and on Windows the
frame's place and the EXP digits were checked on the 14 Windows recordings that show a status bar (spec, "What the game can
show"). The inbox item for the percentage-only bar carries a comment asking whoever records it to note the largest number
shown in the number-and-percentage layout.

## Step 1: tests of long EXP texts (criteria 1 to 5)

**`tests/test_status_bar.py`** only. Add, after `write` (from line 65):

1. A helper `exp_on_the_bar(text, font_set, width=1366, height=768)`: `frame_with("level-41", width, height).pixels.copy()`; find the
   bar with `StatusBar().locate`; take the EXP area (`StatusBar.areas["exp"]`); for rows 1 to 10, set columns 0 to 101 to
   that row's own pixel at column 101; draw `text` with `Font.load("numbers", font_set).draw(text, 200, start=3)`, keep its first 106
   columns, and set those pixels to 255. Return the pixels. The frame, in columns 102 to 105 and in the top and bottom rows,
   is left as the picture has it. (Unlike `write`, which paints the whole area 60 and so removes the frame.)
2. A helper `ink_end(text, font_set)`: the last column holding ink of `Font.load("numbers", font_set).draw(text, 300, start=3)`.
   Both helpers take the font set under test, so the `windows` leg draws with the `windows` letters (today the same as
   `crossover`'s, but a later overlay would then be tested, not hidden).
3. `test_the_exp_pictures_keep_the_bar_s_frame` (criterion 4): on `exp_on_the_bar("1,234,567[88.88%]", "crossover")`, cut out the EXP
   area and take `brightness(area) > INK`. Assert columns 102 to 104 are True in all 12 rows, columns 102 to 105 True in row 0,
   and rows 0 and 11 False in columns 0 to 101.
4. `test_an_exp_text_is_read_when_it_ends_before_the_frame_and_refused_when_it_does_not` (criteria 1 to 3), parametrized
   over `font_set` in ("crossover", "windows"). For each digit count 1 to 10, first digit 1 to 9, the rest all "0", all "1"
   or all "8", and percentage "9.99", "10.00" or "99.99": the number `int(first + rest * (count - 1))`, the text
   `f"{number:,}[{percentage}%]"`, its `ink_end(text, font_set)`, and `analyse(exp_on_the_bar(text, font_set), [EXTENSION], font_set=font_set)`.
   - `ink_end` must not be 99 to 103 (criterion 3).
   - At 98 or before: `exp` is the number, `exp_percent` is `float(percentage)`, `exp_format` is "number_and_percent"
     (criterion 1).
   - At 104 or after: the three values are `None`, each with reason "unreadable" (criterion 2).
   Collect every text that fails into a list and assert the list is empty, so one run shows them all. The test also asserts
   that "977,470[99.99%]" and "99,999,999[9.99%]" are among the texts read, and "10,000,000[10.00%]" among those refused, so
   the sweep cannot quietly stop covering both sides. (810 texts per font set; about 1 ms each, measured.)
5. `test_long_exp_texts_in_a_browser_s_pictures` (criterion 5), parametrized over `font_set` and over four kinds of
   picture, all read with `browser=True` (`doubled(text)` below is
   `exp_on_the_bar(text, font_set, 1280, 720).repeat(2, 0).repeat(2, 1)`):
   - normal size, blocks from the first column: `browser_like(exp_on_the_bar(text, font_set))`. At width 1366 the area's
     columns 101 and 102 share one 2 x 2 block, so the frame's colour reaches column 101;
   - normal size, blocks one column in: `browser_like(exp_on_the_bar(text, font_set), across=1)`, where column 101 shares its
     block with 100 and column 102 with 103;
   - doubled: `browser_like(doubled(text))`;
   - doubled and smoothed: `browser_like(doubled(text), smooth=True)`, where colour spreads past its own block.
   All four were measured to give the results below with both font sets. READ = "977,470[99.99%]", "1,234,567[88.88%]", "9,999,999[99.99%]", "18,888,888[8.88%]",
   "99,999,999[9.99%]": each gives its number and percentage. REFUSED = "10,000,000[10.00%]", "18,888,888[88.88%]",
   "88,888,888[88.88%]", "100,000,000[1.00%]", "100,000,000[10.00%]", "999,999,999[99.99%]": each gives all three `None`,
   reason "unreadable". (A doubled picture takes about 120 ms to read; 88 readings in all, 44 of them doubled.)
6. Imports: `brightness` and `INK` from `leafpeek.builtin.status_bar` (beside those already imported there).

**Showing the tests would fail without the promise.** These tests pass on today's code, so before committing, make each of
these local changes in turn, run `.venv/bin/pytest tests/test_status_bar.py -k "exp_text or keep_the_bar or long_exp"`,
see the named test fail, and undo the change (`git diff` empty for `leafpeek/` afterwards):
- In `Exp.pattern` (`status_bar.py:160`), make the closing bracket optional (`%\]?`): item 4 fails, reading
  "18,888,888[88.88%]" as 18,888,888 instead of refusing it (its `]` is in the cleared columns). Item 5 fails the same way.
  Note what this shows: the number read is the correct one, not a short one, because the number sits left of the `%`,
  which must still be in view. The tests hold the refusal this item promises; what stops a short reading is the `]` the
  pattern asks for together with `Font.read`'s check that the first letter starts at column 3.
- In `number_ink` (`status_bar.py:98`), remove the line that clears the columns reaching the top or bottom row: item 4
  fails, every text being refused because the frame's ink is not a letter.
- In `exp_on_the_bar`, blank columns 0 to 105 instead of 0 to 101: item 3 fails (no frame).
Write the three results (test name and the first failing text) into the implement round.

**Done when:** `.venv/bin/pytest tests/test_status_bar.py` passes, and the three changes above each made a test fail.

## Step 2: the comment and the documents (criteria 6 and 7)

This step cannot be checked by a test, except that the suite still passes; criterion 6 is checked by the diff in step 3.

1. **`leafpeek/builtin/status_bar.py`**, the docstring of `number_ink` (lines 95-96), comment only. Add: the frame's edge
   is at the EXP area's columns 102 to 105, so an EXP text whose ink ends at column 98 or before (up to seven digits, or
   eight with a one-digit percentage) is read whole, and a longer one loses its closing bracket there, or past the area, and
   is refused. What keeps a cut-off text from reading short is the closing bracket the pattern asks for and the check that
   the first letter starts at column 3; and since the number sits left of the `%`, which must also be in view, a loss at the
   right end cannot shorten it (spec of `2026-12-05-read-exp-texts-of-ten-or-more-digits`).
2. **`docs/design.md`**, section 6.5, the status bar bullet (line 725 onwards).
   - Correct its first sentence, which says "EXP (number and percentage, or percentage only, because the game can show
     either format)": the reader needs the number. It becomes "EXP (the number and percentage; the game shows the
     percentage alone from about level 57, which is not read yet, see the capability's gaps)".
   - After that sentence, add:
     "The EXP text is read only when it ends before the EXP bar's frame: its ink must end by the area's column 98 (up to
     seven digits, or eight with a one-digit percentage); a longer text runs into the frame, whose look under text no
     picture shows, and is refused (`unreadable`), never read short. The EXP each level needs comes from the reference
     project's table, taken from meowdb.com: 977,471 at level 56, 5,684,790 at level 89. That the game shows only the
     percentage from about level 57 comes from players' reports in the reference project's CHANGELOG (0.9.12-beta);
     LeafPeek has not seen that boundary. Together they put the number shown at most at 977,470, and even if the boundary
     were later, the number stays below 10,000,000 through level 89."
3. **`docs/capabilities/reading/status-bar/tcw-capability.yaml`**, `Gaps`: after "the percentage-only EXP bar," add
   "an EXP text too long to end before the EXP bar's frame (eight digits with a two-digit percentage, or more; by the EXP
   table and the level-57 boundary players reported, no level that shows the number reaches it),". The description file does not change.

## Step 3: checks (criterion 8)

1. `.venv/bin/pytest` (the whole suite) passes.
2. `.venv/bin/leafpeek check-rules leafpeek/` exits 0.
3. `git diff main -- leafpeek/builtin/status_bar.py` shows changes only inside the `number_ink` docstring (criterion 6).
4. `tcw validate` passes.

## Documentation Sync

The project's agent guide (`CLAUDE.md`) has no Documentation Sync section, and `tcw work docs` lists no entries. Its
standing rules that fire:
- "keep [docs/design.md] up to date when a decision changes": step 2, item 2 (the decision on long EXP texts).
- "keep the taxonomy and capabilities up to date as part of each change": step 2, item 3 (`reading/status-bar`). No
  taxonomy term changes.
- "Run `tcw validate` before committing" and "`leafpeek check-rules leafpeek/` ... must exit 0": step 3.
No README, recordings guide or findings document changes: none of them describes the EXP area's width. Question 6 of
`docs/findings-m0.md` (the percentage-only format) stays with its own inbox item.

## Verification beyond the tests

- None needed from the game: the readings of real frames do not change, since no reading code changes (criterion 6).
- Optional, by the Windows session when it next runs the suite: `.venv\Scripts\pytest tests/test_status_bar.py` on Windows.
  The tests draw their own pictures, so they should pass there unchanged; a failure would be a platform difference in the
  test helpers, not in the game.

## Self-review against the spec

| Criterion | Step |
|---|---|
| 1, 2, 3 (the sweep, both sets) | 1.4 |
| 4 (the frame is kept) | 1.3 |
| 5 (browser pictures, both sizes, both sets) | 1.5 |
| 6 (no reading change) | 2.1 (comment only), 3.3 |
| 7 (design and capability) | 2.2, 2.3 |
| 8 (suite, rules, validate) | 3 |

Every step traces to a criterion. No other item blocks this one, and this one blocks none: the percentage-only item will
change `Exp`'s pattern, and when it does, step 1's tests must still pass (a percentage alone ends at column 46, far from the
frame).
