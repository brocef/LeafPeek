# Implement round 4: the review's four points, and tests for rules that broke unnoticed

Branch `unread-parts`. A review of round 3 on a Windows PC found four points to mend before the merge. All were tried again there first, and all were right.

## Mended

1. **The search for the hand** was done for nearly every picture in which a name failed: 15 of 18 in stored pictures, since the memory went by the exact pixels. It is now remembered for its place until something changes there by more than
   a browser's noise (spec, section 5; `while_alike`). An answer can so depend on an earlier picture. It says only why something did not read, never what was read.
2. **Pictures in parts:** a closed box was called open, after one look. The engine keeps an old part only for a reader whose panel has an area. "Name not read" for a box comes with the second look now, like its sentence, so nothing comes and goes.
3. **The worn item's box** has the number 2, and nothing is said of the hovered item from it. Where the dots of both are hidden, the hovered item's box is the one that is named.
4. **`no_last_line`** no longer gives "Remaining Enhancements", which can be in plain sight.

Beside them: what a reader of others puts in `unread` cannot lose a picture, whatever it is; `Extension` can be hashed again; one picture with a covered box does not lose "Kept for this row."; docs/plugins.md says what `not_known` stands for.

## Two tests that failed on Windows

- `test_windows_fonts.py`, the covered dot: its cut-out has no hand in it, so `no_dot` is right, and the test says so now. The owner's whole picture gives `covered`.
- `test_measure_reasons.py`: it depended on which LeafPeek is installed. It brings its own worker now, and the tool says so when a worker ends without a line.

## Checked

- **2,874 stored pictures** read by round 3 and by this: no value and no reason differs, and no part except that the 28 covered boxes have their number.
- **29 rules broken one after another,** and a test fails for each: those of this round, and those that the review could break unnoticed where a player would be told something untrue or a place would be wrong.
- **Left without a test,** since they only move the bounds of a search or a log line: how far round the name the hand is searched, `_box_top` with the higher of its two columns, the width of a name without ink, and the first row in `_white_line`
  for a box at the picture's top.

## Time

TIME
