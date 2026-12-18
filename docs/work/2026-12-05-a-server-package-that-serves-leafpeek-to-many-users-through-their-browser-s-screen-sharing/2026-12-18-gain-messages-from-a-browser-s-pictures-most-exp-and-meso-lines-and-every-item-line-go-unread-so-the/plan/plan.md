# Plan: gain messages read from a browser's pictures

Built on Windows, on branch `gain-browser`. Each step's tests are written first and seen to fail.

1. **Keep the measuring tool.** `tools/measure_browser_gains.py FOLDER` does the spec's measurements, from the scratch
   scripts used for it:
   - reads each kept picture with `analyse(..., browser=True, font_set="windows")`;
   - writes the gain area's crops and `line-stats.json` beside the pictures, in the data folder;
   - prints the counts by step, by kind and by strength;
   - prints what the `gains` helper tells over the pictures at their own times, and the status bar's EXP rise.

   It writes only inside the folder it is given. A test runs it on three made browser-like pictures in a temporary folder.

2. **D1: the browser ink rule.** In `gain_messages.py`:
   - Add `BROWSER_SLACK = 12` and `BLUE_GAP = 60`, with the measurements in a comment.
   - `_in_range` calls `_in_range_browser` when `from_browser()`. That takes brightness through `status_bar.brightness`
     (BT.709), within `BROWSER_SLACK` of `strength × brightness(colour)` and up to `+ (1 − strength) × 255`. It tells
     yellow (blue ≤ brightness − `BLUE_GAP`) from white (blue ≥ brightness − `BLUE_GAP`).
   - Nothing cached depends on `from_browser()`: `_layouts` and `_digits` are only per font set.

   Tests in `tests/test_gain_messages.py`, in browser pictures made by a new helper `browser_area(picture)`:
   `browser_like(..., smooth=True)` on the area drawn at double size, then halved as `analysis._halved` does.
   - Each phrase at strengths 1.0, 0.8 and 0.6, on dark, grey and noisy ground, is read right (criterion 3).
   - Today's faded-number and 3-versus-8 tests run in browser pictures too (criterion 3).
   - The same made pictures without `browser=True` are read as today. A test reads one made browser picture with and
     without `from_browser()` and asserts the exact-colour rule is unchanged (criterion 6).

3. **D2: ground is not ink.** `_drop_ground(ink, brightness, strength)` removes each connected patch (8-neighbour,
   `cv2.connectedComponents`) that has a pixel whose down-right neighbour is neither ink nor darker than
   `(1 − strength) × 255 / 2 + 60`. It is used only by `_in_range_browser`, and only on whole lines (two dimensions).
   - Test: a line drawn over a bright patch that touches its first letters loses the patch and keeps the letters that do not
     touch it.
   - Test: an EXP line on bright ground beside it (not touching) is still read.

4. **D3: item lines from a browser.** In `_item`, when `from_browser()`:
   - the text must start with a capital letter;
   - no patch was dropped by D2 inside the text's columns or within 8 columns left of them (`_drop_ground` returns the
     columns it cleared);
   - `items.known(name, category)` must be true, or the line is unread.

   Tests (criterion 4):
   - a whole item line over dark ground, with a name the table has, is read;
   - the same line with bright ground over its first letters is not read;
   - a fragment such as "roo... x1 earned. (Etc)" is not read and is not told as an item;
   - a whole line with a name the table lacks is not read in a browser picture. From the game's own capture it is still
     told as `item_not_in_table` (today's test, unchanged).

5. **D4: unread is told.** `_unread` goes through `_in_range`, so it follows D1. Test: today's "a fresh line of another
   kind is told as unread", in browser pictures (criterion 5).

6. **Owner's data tests (criteria 1, 2).** `tests/test_browser_gains.py`, skipped unless
   `~/LeafPeekData/debug/2026-12-18-browser-gain-frames/` holds the 240 pictures. Using step 1's functions it checks:
   - at least 600 EXP, party EXP or meso reads;
   - every EXP read agrees with the party EXP under it where both are read;
   - every item read is one of the names listed in implement round 1, checked by eye;
   - the helper tells between 50 % and 100 % of the bar's EXP rise.

   Nothing from the folder is copied into the repository.

7. **Documents.**
   - `docs/compatibility.md`: the "EXP, meso and item messages" row for the 2× interface, with the numbers from criteria 1
     and 2. The table is "Read from Chrome on a Mac", so add the Windows evidence in the row's note, or a sentence under the
     table.
   - The two capabilities' gaps, as the spec says.
   - `docs/design.md`, where the browser rules are listed, if it lists the readers that have them.
   - A release note under "Fixed".
   - A follow-up item for counting at one picture a second (D5), and one for item lines over pale sky if D3 reads none.
     The orchestrator files them; implement round 1 names them.

8. **Checks.**
   - `tests/test_gain_messages.py`, `tests/test_gains.py`, `tests/test_browser_gains.py`, `tests/test_browser_like.py` and
     the recording tests.
   - `leafpeek check-rules leafpeek/` and `tcw validate`.
   - The full suite runs only after the owner stops playing.
