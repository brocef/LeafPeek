# Implement round 1

Branch `long-names`, worktree `.claude/worktrees/long-names`, on top of `plus-n` and `at-edge`. It answers no rejection. There was no plan stage: the brief asked for the fix right after the spec, if it was small.

## What was done

1. **Found the cause.** The white is on the box's border: one of its three columns shows what is behind the box. In all seven pictures that column (280) is white in all 13 rows of the name line.
2. **The fix** (`_first_line` in `leafpeek/builtin/descriptions.py`): at column 228 (equipment) or 280 (another item), a column that has the name's colour in all 13 rows, with none of it in the next
   column, is the border, and the line ends before it.
3. **Tests** (`tests/test_descriptions_browser.py`): seven, at fixed places, in own capture and as a browser sends the pictures.

## Own capture has the fault too

- **Made boxes before white:** with the Windows letters 8 of 12 long names were unread, with the Mac's 8 of 13. All read now.
- **Recorded captures:** none shows it. All 829 names in 674 captures read before. The longest ends at column 240 of a box of 282, far from its border.

## Measurements

**Real pictures, everything that is read, before and after**

| | Descriptions | Names before | Names now | Other changes |
|---|---|---|---|---|
| 495 pictures from Chrome on Windows | 338 | 303 | 310 | none |
| 674 own captures from the Mac | 828 | 828 | 828 | none |
| 28 kept pieces from Windows | 28 | 27 | 27 | none |

- The 7 new names are "Gloves Crit. Rate Scroll: Intermediate" (4) and "Overall Armor LUK Scroll: Intermediate" (3). Each was compared with its picture by eye: all right.
- With the name, those 7 also get their place and are no longer called "at the edge". The value `descriptions` is given in 263 pictures, 256 before.
- The own captures were also read with the Windows letters. No name reads that way, before or after, so it says nothing about them.
- One of the 829 boxes is in a picture whose reading is "covered", so it is not among the 828.

**The hand over the end of long names.** All nine forms, 13 names for each letter set (5 scrolls, 8 pieces of equipment; with the Windows letters one piece was taken twice), both letter sets together. "Wrong" is any name that is not the whole one.

| Pictures with a hand | Whole name before | Whole name now | Wrong before | Wrong now |
|---|---|---|---|---|
| Own capture, white behind (31,590) | 4,806 | 12,619 | 0 | 0 |
| Own capture, scenery behind (31,590) | 12,582 | 12,582 | 0 | 0 |
| Browser, white behind (4,680) | 591 | 1,491 | 0 | 0 |
| Browser, scenery behind (4,680) | 1,453 | 1,453 | 0 | 0 |

In the others the name is unread, as it should be where the hand covers letters.

## How wide names are

- **Widest on one line:** "Overall Armor LUK Scroll: Intermediate" ends at column 279 with the Windows letters, right against the border.
- **Wider ones go on two lines.** Two of the browser pictures show it: "Ink-and-Wash Thought Bubble Ring", which would end near 254 in a box of 230. Such a name has no dot, and the reading is "covered", as before.
- **The widest of the item table** would end near 404 ("MapleStory Community VIP Label Ring Exchange Coupon"). No picture of a name wider than the box of 282 is known.

## Test result

- The 26 test files that concern descriptions or read the documents: 1848 passed, 3 skipped. After that only the test of the hand was changed; its file and three others were run again: 385 passed.
- The full suite was not run here. `check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

- Before the code, the tests of the fault failed: white behind in all 9 ways, the Mac's letters, two boxes side by side in all 9 ways, and the line kept for learning.
- **Each part of the rule broken once:** seven changes, and each made a test fail.
- **The test of the hand** fails for all nine forms with a rule that ends the line at the hand's outline. Weaker rules at the border did not make it fail: even a line that always ends at the border gave no
  shortened name there, in 40,392 places.

## What the spec got wrong

Nothing in the rule. Two tests were too weak at first:

- **The wide white cover** passed also with the rule broken, because its cover cut a letter. It now begins between two letters.
- **The hand** used the Windows letters, with which only names of the item table are taken. It now uses the Mac's, where any text counts as a name.

## Known limits

- **White behind only some of the 13 rows,** such as a window's upper edge: the name stays unread, as before.
- **Covers other than the hand:** with the Mac's letters, something dark and at least 13 columns wide over a name ends its line, and the shorter text is given. This was so before and is not changed here. A
  made picture showed it ("Overall Armor LUK Scroll: Inte"); no form of the hand did it.

## Records changed

- The capability `reading/item-descriptions`: the gap is gone, the count is 310 of 338, and names on two lines are named as a gap.
- `docs/compatibility.md`: the row on item names from Chrome on Windows.
- `docs/design.md`: where the name's line ends.
- A release note.
