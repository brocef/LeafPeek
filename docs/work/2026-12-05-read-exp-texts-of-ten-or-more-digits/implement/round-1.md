# Implement round 1

Done on the Mac on 2026-12-13, on branch `exp-ten-digits`, following the plan as revised after review round 1.

## Step 1: tests of long EXP texts (commit 278808d)

`tests/test_status_bar.py` gains `exp_area`, `exp_on_the_bar(text, font_set, ...)` and `ink_end(text, font_set)` (both draw
with `Font.load("numbers", font_set)`), and three tests:
- `test_the_exp_pictures_keep_the_bar_s_frame` (criterion 4);
- `test_an_exp_text_is_read_when_it_ends_before_the_frame_and_refused_when_it_does_not`, for `crossover` and `windows`
  (criteria 1 to 3);
- `test_long_exp_texts_in_a_browser_s_pictures`, for both sets and four kinds of picture: normal size, normal size one
  column in (`across=1`), doubled, doubled and smoothed (criterion 5).

**One change from the plan.** The plan asked the sweep to assert that "977,470[99.99%]" and "99,999,999[9.99%]" are among
the texts read, but its numbers (a first digit, then all 0, all 1 or all 8) never make those two. The first run failed on
that line, for that reason only. The two texts were added to the sweep, so it reads 812 texts in each set, not 810. Every
one gave the expected result.

**The deliberate breaks.** Each was made, the three new tests run
(`pytest tests/test_status_bar.py -k "exp_text or keep_the_bar or long_exp"`), and the change undone; `git diff -- leafpeek`
was empty afterwards and the file's tests pass again.

| Break | Result |
|---|---|
| `Exp.pattern` with the closing bracket optional (`%\]?`) | The sweep fails in both sets: 82 texts are read instead of refused, the first "10,000,000[10.00%]" (ink to 104) read as 10,000,000 and 10.0. The browser test fails too ("10,000,000[10.00%]" and "18,888,888[88.88%]" read). As the spec says, the numbers read are the right ones: the break shows that the tests hold the refusal, not that it stops a wrong value. |
| `number_ink` without the line that clears the columns reaching the top or bottom row | The sweep fails in both sets: 597 texts are refused that should be read, the first "1[9.99%]" (ink to 46), since the frame's ink is no letter. The browser test fails ("1,234,567[88.88%]" and "9,999,999[99.99%]" refused). |
| `exp_on_the_bar` blanking columns 0 to 105 instead of 0 to 101 | `test_the_exp_pictures_keep_the_bar_s_frame` fails: columns 102 to 104 are no longer bright in the middle rows. |

## Step 2: the comment and the documents

- `leafpeek/builtin/status_bar.py`: the `number_ink` docstring only (criterion 6; diff below).
- `docs/design.md` 6.5: the first sentence no longer says the percentage-only bar is read; the rule for long EXP texts with
  each fact credited to its source, and the boundary marked as not yet seen by LeafPeek.
- `docs/capabilities/reading/status-bar/tcw-capability.yaml`: the gap for EXP texts too long to end before the frame.

`git diff main -- leafpeek/builtin/status_bar.py`:

```
@@ -93,7 +93,13 @@ def brightness(area: np.ndarray) -> np.ndarray:
 def number_ink(area: np.ndarray) -> np.ndarray:
     """White characters and green brackets. The EXP area also holds the bright edge at the end of the EXP bar; it spans every row,
-    while characters never reach the area's top or bottom row, so columns whose ink does are left out."""
+    while characters never reach the area's top or bottom row, so columns whose ink does are left out.
+
+    That edge is at the EXP area's columns 102 to 105. An EXP text whose ink ends at column 98 or before (up to seven digits, or
+    eight with a one-digit percentage) is read whole; a longer one loses its closing bracket there, or past the area, and is
+    refused. What keeps a cut-off text from reading short is the closing bracket the pattern asks for and the check that the
+    first letter starts at column 3; and since the number sits left of the "%", which must also be in view, a loss at the right
+    end cannot shorten it (spec of 2026-12-05-read-exp-texts-of-ten-or-more-digits)."""
     ink = brightness(area) > INK
```

## Step 3: checks

- `PYTHONPATH=$PWD .venv/bin/python -m pytest -q -p no:cacheprovider tests`: 2525 passed, 45 skipped, in 6 min 56 s.
- `leafpeek check-rules leafpeek/`: "No forbidden names found.", exit 0.
- `git diff main -- leafpeek/builtin/status_bar.py`: only the `number_ink` docstring (above).
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

All eight acceptance criteria are met; the item is ready for review.
