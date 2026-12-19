# Spec: Replace the kept picture of Torn Ledger Pages, which shows the pointer's hand

Written on 2026-12-19 on branch `ledger-count`, from `a28472da`.

**The request's cause is wrong.** The 64 pixels in the hand's colours are not the item's. They are the mouse pointer's hand
itself, which lay over the slot's corner when the picture was cut from a recording. In the game, a count of 100 or more beside
this item is read today. Only a test that draws counts over the bad picture sees it refused.

Proposal: no new rule in `slots.count`. Replace the one picture, and stop the tool from keeping such a picture again.

## Capability changes

None. No reading changes. `capabilities.yaml` declares nothing.

## Problem

### Where the pixels come from

- The shipped picture (`leafpeek/tables/item-pictures/88249035e047f61c.png`) equals, pixel for pixel, the item's slot in picture
  473 of `auto-session-20261204-105026`. The search for the hand (`pointer.search`) finds the closed hand in it, at row 10, column 13.
- Picture 477 shows the same slot with the open hand over it. From picture 478 on, 68 pictures show it with no hand: 0 pixels in the
  hand's colours, and the search finds nothing.
- The kept picture and the clean slot differ in 143 pixels, all in rows 20 to 31 and columns 19 to 31, where the hand is.
- `tools/learn_pictures.py:75` keeps the first picture it sees of each fingerprint. The fingerprint (`slots.py:209`) covers rows
  2 to 17 and columns 12 to 29, so it is the same with the hand over the corner.

`slots.count` (`slots.py:214`) never looks at the kept picture. It reads the slot on the screen. So the bad corner changes no
reading. Naming compares only the fingerprint's part (`items.py:282`), which is the same in both pictures.

### 1. Can such a count be shown?

Not known for this item, and it no longer decides anything.

- The item was recorded only with a count of 4. It is in none of the Market Analyzer's recorded listings.
- The largest count of one Etc slot in the recorded inventories is 689 (Pumpkin Piece), then 459 (Pie Flour) and 360 (Milk Jug).
  Several other Etc items reach exactly 200, as in player shops.
- This shows that Etc slots can hold over 100. It does not show this item's own limit, since limits differ between items.

### 2. Is it still refused on today's main?

- Over the shipped picture, yes: 100, 589 and 999 are refused, by `hand_hides` (`slots.py:177`). That is the right answer, because a
  hand is there.
- Over the clean slot, no: every count from 1 to 999, and 1000, 1111, 1112 and 1122, is read as drawn, in the game's colours and in
  a simulated browser's copy.

### 3. Which other known pictures have the trouble?

All 100 shipped and 121 learned pictures were tried, with 14 counts that cover each place a next digit can stand (one to four digits).
For the last four rows every count from 1 to 999 was then drawn.

| Picture | Where | Counts refused | Cause |
| --- | --- | --- | --- |
| Torn Ledger Pages (shipped) | both | three digits or more | the hand in the picture |
| `aedf72506fb91f63` (learned, no name) | both | 351 of the 999 in the game's colours | the hand in the picture |
| White Bandana (learned) | game's colours | three digits, except those with two or three "1"s | equipment, so it has no such count |
| Processed Cloth (learned) | browser only | 10 to 99 except 11, and those of three digits with two or three "1"s | its own colours are near the hand's |
| White Dye (learned) | browser only | 10 to 19, and 21, 31 and so on to 91 | its own colours are near the hand's, beside dark pixels |

Processed Cloth and White Dye are the fault the request describes: an item's own colours taken for the hand. They are only in the owner's learned
pictures and in no recording. The browser's copies are simulated (`tests/browser_like.py`), not Chrome's own.

Of the 356 different pairs of item and count read in the recorded inventories without a hand, the simulated browser's copy loses none.

Of the 100 shipped pictures, the hand is found only in Torn Ledger Pages. 89 others agree with a recorded slot without the hand in
the part right of the count. The other 10 have no such slot in the recorded inventories to compare with.

## Goals

- The kept picture of Torn Ledger Pages shows the item and no pointer.
- The test of drawn counts has no exceptions.
- A kept picture with the hand in it fails a test, and the tool does not keep one.

## Non-goals

- **A rule in `slots.count` that subtracts the item's own pixels.** It would gain nothing for this item. It would also weaken the check
  that stops a short count when the search does not find the hand.
- **Processed Cloth and White Dye in a browser's pictures.** They need a separate item, and first a real Chrome picture of either one.
- The owner's learned pictures. They are in the data folder, which this change does not touch.

## Design

1. Replace `88249035e047f61c.png` with the same slot from picture 478 of `auto-session-20261204-105026`. It is a 32 by 32 crop and
   shows no player. Its name stays right, because its fingerprint is the same.
2. `tools/learn_pictures.py`: search for the hand once in each window (`pointer.hand_over`), in shops and in the inventory, and keep the
   first picture of a fingerprint that the hand does not lie over. (Changed on 2026-12-19, at implement: the first version searched each
   slot alone, which misses a hand with fewer than 8 of its own pixels in the slot.)
   - A shop item whose every picture is under the hand is not added to the table: the hand may lie over the part the fingerprint
     covers. A line says so.
   - An item already in the table keeps its name, and gets no picture. A line says so.
3. `tests/test_items.py`: remove `REFUSED` (`:342`) and its comment, and add a test that the search finds no hand in any kept picture.

No file under `leafpeek/` changes except the picture.

### The hand beside the clean slot, as `slots.count` is today

Each of the 9 forms of the hand was placed at each of 3,969 places around the slot, with the counts 100, 112, 589 and 999 (142,884 readings for each row).

| The hand's shape | Read right | Refused | Read short |
| --- | --- | --- | --- |
| given, as when the search finds the hand | 85,384 | 57,500 | 0 |
| not given, so the colour checks alone | 96,165 | 46,627 | 92 |

The 92 are the known limit of the colour checks when the search misses the hand. This change does not touch them, and they are one
more reason not to loosen those checks.

## Acceptance criteria

1. `pointer.search` returns an empty list for each of the 100 kept pictures. Today it finds the hand in one.
2. `test_a_count_drawn_over_a_cleared_kept_picture_is_read` passes for all 100 pictures with no exceptions. Today it fails for
   Torn Ledger Pages at 100, 589 and 999 once `REFUSED` is removed.
3. The new picture's fingerprint is `88249035e047f61c`, and rows 2 to 17, columns 12 to 29 equal the old picture's.
4. Given first a slot with the hand over its corner and then the same slot without it, the tool keeps the second. The test uses a
   generated picture, and fails without the tool's change. When every picture is under the hand, the tool keeps none, does not stop
   with an error and says so, in the shop and in the inventory.
5. `git diff --stat` shows nothing under `leafpeek/` but the one picture.

## Risks

- Another test may rely on the old picture's corner. The full suite, run at implement, would show it. It was not run for this spec.
- A hand with fewer than 8 of its own pixels in the whole window, or one with something drawn over it that no known form has, is not
  found, so the tool could still keep such a picture.

## QA plan

No product changes, so there is nothing for the owner to try. QA confirms that Torn Ledger Pages is still named, with its count of 4, in the recorded Etc
tab (`test_the_recorded_tabs`). Not tested: a real count of 100 or more beside this item, which was never recorded.
