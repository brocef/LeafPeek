# Plan: gain messages read from a browser's pictures

Revised after plan review round 1. Built on Windows, on branch `gain-browser`. Each step's tests are written first and seen
to fail.

1. **Keep the measuring tool.** `tools/measure_browser_gains.py FOLDER` does the spec's measurements, from the scratch
   scripts used for it. It:
   - reads each kept picture with `analyse(..., browser=True, font_set="windows")`;
   - writes the gain area's crops, `line-stats.json` and each line's read beside the pictures, in the data folder;
   - prints the counts by step, kind and strength, the time per picture, what the `gains` helper tells over the pictures at
     their own times, and the status bar's EXP rise;
   - with `--sheets`, writes labelled sheets of the white lines for checking items by eye.

   It writes only inside the folder it is given. A test runs it on three made browser-like pictures in a temporary folder.

2. **D1: the browser ink rule.** In `gain_messages.py`:
   - Add `BROWSER_SLACK = 12` and `BLUE_GAP = 60`, with the measurements in a comment.
   - `_in_range` calls `_in_range_browser` when `from_browser()`. That takes brightness through `status_bar.brightness`
     (BT.709), within `BROWSER_SLACK` of `strength × brightness(colour)` and up to `+ (1 − strength) × 255`. It tells
     yellow (blue ≤ brightness − `BLUE_GAP`) from white (blue > brightness − `BLUE_GAP`).
   - Nothing cached depends on `from_browser()`.

   Tests in `tests/test_gain_messages.py` use a new helper, `browser_area(picture)`: the area drawn at double size, put
   through `browser_like(..., smooth=True)`, then halved as `analysis._halved` does.
   - Each phrase at strengths 1.0, 0.8 and 0.6, on dark, grey and noisy ground, is read right (criterion 3).
   - Today's faded-number and 3-versus-8 tests run in browser pictures too (criterion 3).
   - One made picture read with and without `browser=True`: the exact-colour rule is unchanged (criterion 6).

3. **D3: items by drawing known names.** In `gain_messages.py`, `_item_drawn(line)`, used instead of `_item` when
   `from_browser()`.
   - **Letter-like pixels.** Brightness `b` (BT.709). `low` is the 10th percentile of `b` on the last bracket. `bright`
     means `b >= low - 20`. `shaded[:-1, :-1]` means `b[:-1, :-1] - b[1:, 1:] >= 0.3 * low`. Letter-like is both.
   - **`_fits(ink, left, right)`.** 90 % of the ink is bright, 85 % of its down-right edge is letter-like, and at most
     `EXTRA` (10) letter-like pixels in those columns are not ink.
   - **Order.** Each category's " earned. (Category)", then " xN" for N in 1–100, where exactly one must fit, then each
     shown form of that category's names ending at the count's start. Exactly one may fit, with nothing letter-like in the
     8 columns left of it.
   - **Shown forms.** `_shown_forms(category)` holds, per font set, cached with the font set as its key:
     - each name the letters can draw, with I drawn as l;
     - each beginning plus "..." 70–105 columns wide;
     - its drawing, and the table's name it stands for.
   - **The read.** It gives `GainLine("item", n, shown, category, strength, drawn=True)`. `item_name` is not needed: the
     shown form is the table's own spelling.

   Tests (criterion 4), on made browser lines:
   - a whole and a shortened known name, over dark ground and over pale sky (a bright, shadowless patch left of and behind
     the name), are read with their counts;
   - "Lupin's Banana" is read as itself, not as a shorter name that ends it (a made table entry, as today's I-or-l test
     does with `monkeypatch`);
   - a count hidden by a bright patch is unread;
   - a name not in the table is unread and not told as `item_not_in_table`;
   - " x101 earned." is unread.

   A test that two names drawing alike both fit and leave the line unread uses `monkeypatch` on the table.

4. **D4: unread is told.** `_unread` goes through `_in_range`, so it follows D1. Test: today's "a fresh line of another
   kind is told as unread", in browser pictures (criterion 5).

5. **D6: a drawn item is believed at once.** `GainLine` gains `drawn: bool = False`. In `helpers/gains.py`, `_tell` skips
   the `SURE` wait when `line.drawn`.

   Tests in `tests/test_gains.py`:
   - a drawn item at strength 0.7, seen once, is told;
   - an undrawn one at 0.7 still waits for a second reading, as today.

6. **Owner's data tests (criteria 1, 2, 7).** `tests/test_browser_gains.py`, skipped unless
   `~/LeafPeekData/debug/2026-12-18-browser-gain-frames/` holds the 240 pictures. It uses step 1's functions and checks:
   - at least 600 EXP, party EXP or meso reads;
   - the EXP and party pairs agree;
   - at least 34 of the 44 item lines listed by picture and place are read;
   - every item read is in the list checked by eye, kept in the test as (picture, place, name, count);
   - the helper tells 50–100 % of the bar's EXP rise and at least 30 items;
   - the 95th percentile of the reading time is under 50 ms.

   The list names only items, counts and picture numbers. Nothing from the folder is copied into the repository.

7. **Documents.**
   - `docs/compatibility.md`: a "Read from Chrome on Windows" readers table (D7).
   - The two capabilities' gaps, as the spec says: the tracker's EXP is from the status bar; how many meso and item lines
     come and go unseen is not known.
   - `docs/design.md`, where the browser rules are listed, if it lists the readers that have them.
   - A release note under "Fixed".
   - Implement round 1 names the follow-up for D5, which the orchestrator has filed as the share's picture rate item.

8. **Checks.**
   - `tests/test_gain_messages.py`, `tests/test_gains.py`, `tests/test_browser_gains.py`, `tests/test_browser_like.py` and
     the recording tests.
   - `leafpeek check-rules leafpeek/` and `tcw validate`.
   - The full suite runs only after the owner stops playing.
