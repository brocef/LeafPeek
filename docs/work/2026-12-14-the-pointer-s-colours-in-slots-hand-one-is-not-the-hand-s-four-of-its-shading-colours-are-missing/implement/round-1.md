# Implement round 1

Done on the Mac, 2026-12-18, in the worktree `.claude/worktrees/hand-colours`, branch `hand-colours`. The code is commit 86086c6f.

The hand's ten true colours now stand in one place. What the readers count as the hand did not change, so no reader's result
changes.

## What was done

1. **The lists.** `leafpeek/builtin/slots.py` defines `HAND_CREAMS` and `HAND_SHADES`. `pointer.HAND_COLOURS` is made from both, and
   `pointer.HAND_SHADES` is gone. `tools/cut_pointer_hand.py` takes `HAND_CREAMS`.
2. **`slots.HAND`** is the creams and (204, 204, 187), the same six colours in the same order. A comment says that the last one is in
   no form of the hand, and why it stays.
3. **The two distances.** Comments beside `NEAR_HAND` (12) and `NEAR_HAND_PICTURE` (24) say what each is for and why they differ.
4. **Wrong comments corrected**, in `slots.py`, `pointer.py` and `tests/test_shop_covers.py`: they called (204, 204, 187) a colour of the
   hand.

## The candidates

Measured on the game's own pictures, with the code before the change. The sweep read 892,080 places of the hand, the replay 7,028
recorded frames with 42,377 counts.

| | today | creams | all ten |
| --- | --- | --- | --- |
| Counts read short with the finder's result | 0 | 0 | 0 |
| Counts read short by the colour checks alone | 734 | 902 | 690 |
| Recorded counts no longer read | - | 0 | 504 |
| Recorded slots that fail a learning rule they passed | - | 0 | 4 |
| Out? | - | yes | yes |

"+ties" gives the same figures as without it, for both lists.

- **Creams** reads 168 more counts short than today and none fewer: 128 over the Lesser scroll's picture, 40 over Blue Potion's.
- **All ten** loses 489 counts of Horny Mushroom Cap and 15 of Return Scroll to Lith Harbor.

By the colour checks alone, for each form:

| Form | today | creams | all ten |
| --- | --- | --- | --- |
| closed | 38 | 52 | 0 |
| closed-thumb-out | 218 | 266 | 160 |
| leaning | 22 | 28 | 28 |
| leaning-far | 14 | 22 | 20 |
| leaning-mouse-red | 22 | 28 | 28 |
| open | 408 | 482 | 430 |
| pointing | 4 | 8 | 8 |
| pointing-thumb | 4 | 8 | 8 |
| pointing-thumb-mouse | 4 | 8 | 8 |

So all ten colours read seven of the nine forms short more often, the open hand included.

## The browser sweep

Today's list alone: 9 forms, 12 counts, 4 backgrounds, both slot sizes, seeds 0 to 3; 1,784,160 places in browser copies.

- **With the finder's result: 0 counts read short.** This is criterion 2, with the 0 above for the game's pictures.
- By the colour checks alone: 765 read short. That stands for a cover that is no known form.

The sweep read the tree at b08e5792, before this change and before `main` was last merged in. `slots.py` and `pointer.py` are the same
there as at e4d2244a, where this change began.

## Not measured, and why

- **The browser's sweep for the four candidates.** The game's pictures had already ruled them out, so it was stopped.
- **The recordings as browser copies, before and after (criteria 4 and 5), and the time (criterion 7).** The values the readers use
  are the same as before, so there is nothing to compare.

`same_lists.py` prints `slots.HAND`, `HIDES`, `HAND_BODY`, both distances, `pointer.HAND_COLOURS` and the cutting tool's `CREAM`. Its
output for this tree and for the code before is the same. Nothing else under `leafpeek/` or `tools/` changed but comments.

The scripts and results are in `/private/tmp/claude-501/s/188118116391/scratchpad/hand-colours/` and its `out/`. That folder may be
cleared.

## Tests

| New test | Before the change |
| --- | --- |
| `test_the_hand_s_colours_are_those_of_its_pictures` | failed: the lists were not there |
| `test_the_colour_checks_count_the_creams_and_one_colour_the_hand_does_not_have` | passed; fails when the sixth colour is dropped |
| `test_the_scroll_s_count_is_read_in_a_browser_s_copy` (criterion 6) | passed; fails when `HAND_BODY` is 0 |

The first also fails when one shade is taken out of the list.

Run after the code change, in one command: `test_pointer_hand`, `test_shop_covers`, `test_inventory`, `test_items`, `test_cooldown`,
`test_learning`, `test_one_pointer_finder`, `test_browser_recordings`, `test_shop` and `test_own_tree`: 531 passed. `check-rules` exits 0,
and `tcw validate` finds no errors. The full suite was not run in this round: the orchestrator runs it.

## What the spec and plan got wrong

- They expected a corrected list to read no more counts short. The false colour helps the colour checks: some item pictures have it
  beside their count, and it makes the checks leave those counts unread.
- They put no number on what the shades would cost among recorded counts. It is 504.
- Both are amended with a dated note.

## Records

- `reading/inventory` and `reading/shops`: the sentence "From a browser's screen sharing a few counts beside the hand's outline are
  still read short" is removed. The sentence before it stays: a form that is not known could still leave a count read short.
- `docs/design.md`: not changed. It names neither the lists nor the colour.
- No release note: players see no change. No other documentation entry fires.

## Autonomous decisions

- **The orchestrator's decision: choice C for what the readers count, with Design 1's single place for the lists.** Every candidate
  broke a rule of Design 3: the creams read more counts short, and all ten colours lose recorded counts. Today's list reads none
  short with a known form of the hand, so leaving the result alone risks nothing.
- The sentence about browsers was removed and not reworded, since the sweep found no such count for a known form.

## Left as it is

The colour checks alone still read some counts short, in both kinds of picture. This matters only for a form of the hand that was
never recorded, or one with something else drawn over it. The capability gaps say so.
