# Implement round 1

Branch `area-edge`, worktree `.claude/worktrees/area-edge`. It answers no rejection. There was no plan stage: the brief asked for a short spec and the fix right after it.

## What was done

All in `leafpeek/builtin/descriptions.py`.

1. **The picture's own end** (`_to_the_picture_s_end`). `at_edge` is measured on the picture from the reader's area's corner to the picture's end, right and below. Everything else is still read from the area.
2. **One answer for both values.** `at_edge` is worked out once for each description. The rule is told whether the stats read (`known`), and no longer guesses it from where the text ended.
3. **The width without the stats** (`_box_touches_edge`). A box counts as 282 wide unless the name's row or a row near its foot ends at 230. This replaces the second measured right edge and its check for tall scenery.
4. **The right margin** is looked for where the box's width puts it, not where scenery in the box's colour ends.
5. **The docstring** says what the code does. For the right edge the code was right and the words wrong; for the right margin the code was wrong.

## Why the picture itself

"An area of full size has no edge" would hold for every box seen so far: the widest pair ends at 468 of 480, and the tallest box at 322 rows, 354 of 380 with the 24 rows a second box can stand lower. A taller box would
break it, and would then be called free at the edge. The picture's own end is right for any box. It costs one look past the reader's area, through `Frame.place`, which other built-in readers use too.

## Measurements

**Real pictures:** every value of every built-in reader, before and after.

| | 495 browser pictures | 677 own captures with a dot, each with both letter sets |
|---|---|---|
| Values compared | 9,900 | 27,080 |
| Values that differ | 0 | 0 |
| The two values disagree, before and after | 0 | 0 |

No `at_edge` changed, so there was none to look at. Letter learning asks the same rule on the whole picture: all 831 answers on the own captures are the same.

**Made boxes under all nine forms of the hand.** "Wrong" is a box 8 or fewer from the picture's edge that was called free. Each was read plain, with scenery in the box's colour beside the name, and with such scenery below the left margin.

| | Readings | Wrong before | Wrong after | Free, "at the edge" before | after |
|---|---|---|---|---|---|
| One box, own capture (every 12 pixels) | 134,152 | 2,379 | 0 | 8,509 | 5,339 |
| One box, browser (every 36) | 6,755 | 101 | 0 | 1,062 | 698 |
| Two boxes, own capture (every 20) | 149,741 | 0 | 0 | 48,067 | 11,338 |
| Two boxes, browser (every 56) | 6,855 | 0 | 0 | 2,655 | 914 |

- Readings in which the hand hid a box's dot or name are counted but not judged: 2,442, 180, 2,310 and 0.
- In none of them did the two values disagree, or anything but `at_edge` change whether the stats read.

**What is newly lost:** free boxes were called "at the edge" 524 times (each box of a pair counted) in the 58,977 readings of two boxes in own capture without scenery; before, never. Four of those scenes were read again one by
one: in each such reading the hand hid the worn item's stats, and neither row showed that its box ends at 230, so it counted as 282 wide. The hovered item's stats were read in most of them, so there a verdict would be lost. In the game the
hand belongs to the hovered item, up and to the left of both boxes, so it is not expected on the worn item's. No real picture shows it.

## Test result

- The 40 test files that concern descriptions or read the documents: 3017 passed, 10 skipped. The full suite was not run here.
- `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- On the code before, 60 of the edge tests fail, in six of the new or changed tests.
- **Each part of the rule broken once:** 17 changes, and each makes a test fail. Four went unnoticed at first (one in the first version of the rule), and tests were added or widened for them.

## What the spec got wrong

- **The first version kept the old width rule** and added a limit on how tall a box can be. The grid then found 815 wrong readings, all with a short patch of scenery below the left margin. The old code had them too. The
  simpler width rule replaced both.
- **"Nothing is lost without the stats"** holds for the hovered box only, not for the worn item's. The spec's risks now say so.

## Known limits

- Scenery in the box's colour from the box to the picture's own edge still makes a free box "at the edge".
- With the stats read, the bottom is still taken from the margins alone. If scenery breaks all of them, a box at the bottom could be called free. No picture showed it. It was so before.

## Records changed

- `docs/design.md`: the descriptions reader. `docs/plugins.md` stays right as it is.
- A release note. No capability or compatibility row says what `at_edge` means.
