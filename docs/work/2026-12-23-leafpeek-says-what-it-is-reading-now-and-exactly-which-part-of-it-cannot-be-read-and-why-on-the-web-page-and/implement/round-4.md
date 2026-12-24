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

On a quiet Windows PC (3 % busy), against 52d77f4e, milliseconds. The limit is 1 ms at the median and the 95th percentile.

| What | Pictures | Median | 95th percentile | Largest |
|---|---|---|---|---|
| **As in play:** one after another, with an engine's memory, the quickest of 5 passes | 535 | -0.19 | **+0.81** | +10.2 |
| `measure_reasons.py`, desktop | 292 | +0.40 | +2.80 | +10.17 |
| of these, a part failed | 20 | +3.46 | +4.87 | +10.17 |
| the noise beside it | 292 | +0.09 | +1.04 | +1.85 |
| `measure_reasons.py --in-browser` | 292 | +1.00 | +6.80 | +14.60 |
| of these, a part failed | 20 | +7.30 | +11.30 | +14.60 |
| the noise beside it | 292 | +0.10 | +0.90 | +1.20 |

- **As in play the limit holds** on the desktop. That was not measured in a browser.
- **The tool ends with exit code 1.** It reads each picture without the memory, so it shows what a first search costs: 3 to 5 ms on the desktop, 7 to 11 in a browser. In play that is paid once for a box, and again when something moves over its name.
- **The tool's +0.40 where nothing failed is not the reader's.** Each version alone, three times in turns, took 29.13, 28.96 and 28.94 ms before and 29.07, 29.07 and 29.11 after.

## After the last look

A fresh reader took a last look at this together with `unread-seller`, and found nothing to mend before the merge. Mended all the same:

- With a full memory, the search for the hand could push out the very answer that it was to replace, and the reason was then wrong for one picture. No value was. A test failed first.
- The page said that LeafPeek records every shop. It says now that it does so once it has read the seller's name.
