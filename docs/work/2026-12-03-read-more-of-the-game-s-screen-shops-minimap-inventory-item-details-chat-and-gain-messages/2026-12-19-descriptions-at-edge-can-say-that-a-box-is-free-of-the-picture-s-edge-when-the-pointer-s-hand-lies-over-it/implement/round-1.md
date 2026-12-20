# Implement round 1

Branch `at-edge`, worktree `.claude/worktrees/at-edge`. It answers no rejection. There was no plan stage: the brief asked for the fix right after the spec, if it was small.

## What was done

1. **Reproduced and sorted.** The right edge was measured along the name's top row only, and the hand cut that row short. In own capture every wrong case had the hand on that row. The
   bottom edge was never wrong there.
2. **The fix** (`_box_touches_edge` in `leafpeek/builtin/descriptions.py`):
   - No box is taken for narrower than 230. With the stats read, that is its width.
   - Without the stats, the right edge is measured a second time, near the box's foot.
   - Without the stats, a box whose margins do not show a box's height is "at the edge".
3. **Tests** (`tests/test_descriptions_browser.py`): six at fixed places, in own capture and as a browser sends them.

## Whether it could do harm

The request says that the stats were unread in every wrong case. That was not so everywhere: in own capture, 1,025 of the wrong readings had the stats read. All were boxes of equipment 3 to 8 columns from the
right edge. At 1 and 2 columns there were none, and the only pushed box whose distance was measured ended 1 column from the edge. So no real picture is known in which the verdict was wrong.

## Measurements

"Wrong" is a box at the edge that was called free. The grids use all nine forms of the hand, every 4 pixels in own capture and every 10 from a browser, and a coarser grid away from the margins.

| Made boxes at the edge, under a hand | Wrong before | Wrong after |
|---|---|---|
| Grid, own capture (386,748 readings, the free boxes included) | 16,827 | 0 |
| Grid, browser (35,446 readings, the free boxes included) | 1,874 | 0 |
| Real pieces, hands at random, own capture (538) | 4 | 0 |
| Real pieces, hands at random, browser (2,145) | 17 | 0 |

| Free boxes called "at the edge" | Before | After |
|---|---|---|
| Under a hand, own capture (64,522) | 23 | 0 |
| Under a hand, browser (15,216) | 30 | 3 |
| Without a hand, 400 made pictures, own capture | 50 | 50 |
| Without a hand, 398 made pictures, browser | 66 | 65 |

- The 3 have their stats unread. Browser scenes whose scenery makes the box look "at the edge" without a hand too are left out of that row.
- The 50 and 66 come from made scenery in the box's colour.
- The before numbers of the two rows with real pieces are from the round in which the fault was found.

**Real pictures:** nothing that is read changed, `at_edge` included, in the 495 browser pictures (338 descriptions) and in the 670 recorded captures with a description (of 7,028), each read with both
letter sets.

## Test result

- The 40 test files that concern descriptions or read the documents: 2795 passed, 10 skipped, 1 failed. The failing one is the test changed below. After that change its file and six others that concern descriptions were run again: 458 passed.
- The full suite was not run here. `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.
- Before the code, the tests of the fault failed (9 of 9 ways, each of the two).
- **Each part of the new rule broken once:** nine changes to it, and each made a test fail.

## What the spec got wrong

- **The second row was first used for equipment too.** One of the 495 browser pictures then called a free box "at the edge", with its stats read and no hand near. The known width replaced it there.
- **Broken margins** were not foreseen. One real piece from a browser showed them.

## A test that was changed

`test_a_box_whose_end_is_not_known_counts_as_at_the_picture_s_edge` had a name over bare scenery without any box, and expected "free". No margin shows a box there, so the answer is now "at the edge". Its picture now has
a box, and the test says the same as before.

## Known limits

- With the stats read, the bottom is still taken from the margins alone. If scenery breaks all of them, a box at the bottom edge could be called free, with or without a hand. No picture showed it.
- No real picture of a pushed box with the hand beside its name is recorded.

## Records changed

None: no capability, design text or compatibility row says how the edge is measured. There is no release note, since no picture is known in which a player would see a difference.
