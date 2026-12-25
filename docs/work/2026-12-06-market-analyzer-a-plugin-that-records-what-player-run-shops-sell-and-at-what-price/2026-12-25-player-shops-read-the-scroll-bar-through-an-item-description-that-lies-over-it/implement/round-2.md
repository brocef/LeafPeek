# Implement round 2

Branch `bar-through-box`, worktree `.claude/worktrees/agent-a425362bd41c6d386`, with main merged in (bb22c7ac). It answers review round 1 (`review/round-1.md`) and records step 7 of the plan.

## What was done

1. **A row read once keeps waiting** while two pictures confirm other rows (`visits.py`, 5847f664). Before, it was dropped, and a sale of a row whose first count was read once was missed.
2. **Each waiting reading has its own time** (the same commit). A sale has the time of a row that changed, and no longer that of a row misread, or read for the first time, long before.
3. **The spec says where sales are still lost:** also just after the list changed, though all rows differ.
4. **A test for `NEAR_THROUGH`** (14114712): a box whose colours are off by 3 gives no place. It fails with 4 and with 10. Round 1 said that every limit had such a test; it is corrected there.
5. **The tool** (c09e648e):
   - `--truth` takes as much of a picture's path as tells it from others, and stops where a name fits two pictures.
   - `--list` writes a letter that the output cannot show as its number.
   - Folders are numbered. `--show-folders` writes their names, and its help says why that is not the usual way.

The tests of 1, 2 and 5 failed before the code was written. The test of 4 fails with the loosened limit.

## Sales in made-up runs

42,000 runs, half with 2% of the pictures misread. The table with today's code is in the spec, design 8. Against the code of round 1, with the bar read:

| | Counted | Missed | Too many | Stored too early | Stored too late |
|---|---|---|---|---|---|
| No misreads, round 1 | 242,972 | 15,733 | 0 | 191 | 3,051 |
| No misreads, now | 244,717 | 13,988 | 0 | 113 | 3,286 |
| 2% misread, round 1 | 243,289 | 16,141 | 45 | 264 | 4,403 |
| 2% misread, now | 245,083 | 14,347 | 45 | 157 | 4,685 |

- "Too early" and "too late" are by more than two pictures. In the 6,000 runs looked at, each sale stored too early was one of several stored with the same time, which is the earlier one's.
- In 21,000 of these runs, looked at one by one, none has more too many than with round 1's code.
- With the bar hidden the new code gives the same numbers as the code before this item.

## Each limit and condition broken once

- **`shop_bar.py`:** every limit was changed in both directions or in the one that loosens it. A test fails each time but in two cases: `ALIKE` from 8 to 30, and `NEAR_THROUGH` from 1.6 to 2.6.
- **`visits.py`:** each new condition. Three had no test and got one. One change is left that no test notices, since it changes nothing: which of several equal times is taken for a list with another number of places.

## Step 7: Windows

By the session on that computer, at 2d23a1de, on 493 own captures with a shop, none of them used for the limits:

| | Bars | Read before | Read now | Changed | Wrong |
|---|---|---|---|---|---|
| All captures | 493 | 345 | 481 | 0 | 0 |
| Different bars | 152 | 91 | 141 | 0 | 0 |
| Different bars, in the 491 pictures that are not independent | 246 | 173 | 224 | 0 | 0 |

- The 50 and the 51 new places were each looked at by eye. 16 of the 50 are also borne out by other pictures of the same page.
- 11 different bars stay unread, 8 of them under the item's own picture.
- **Five new places are in the middle of the bar under a description, all at 93.** None is at 62 or 124, so the owner's four-page recording is the only real test of those.

The step's conditions are met. The full suite on Windows was still running when this was written, and was at 2d23a1de, before the changes of this round.

## Test result

`tools/test.py` on the code of c09e648e: 16,154 passed and 241 skipped in the parallel part; 141 passed and 4 skipped in the timing part; none failed. `check-rules leafpeek/` finds nothing.
`tcw validate` has no errors, and one warning: review round 1 has no verdict yet.

## Records changed

The spec, the plan (steps 6 and 7), round 1's sentence, `docs/design.md`, the release note, and the gaps of `reading/player-shops`. `docs/compatibility.md` does not change: player shops were supported on Windows before, and still are.

## Not verified

- This round's code on Windows.
- The game itself, the thumb under the mouse in a real browser's picture, and a shop of five pages.
