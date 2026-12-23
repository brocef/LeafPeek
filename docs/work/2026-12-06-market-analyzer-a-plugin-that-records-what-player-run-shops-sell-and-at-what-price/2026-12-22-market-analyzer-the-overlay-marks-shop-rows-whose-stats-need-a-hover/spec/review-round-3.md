# Review round 3 of the spec (22 December 2026)

One assumption was wrong, found while the rule's new spec was written: **a sold piece in a shop can be hovered.** The recorded browser pictures show the game's full description over
faded, sold rows. The owner wants to know what pieces sold for by their stats, and of 116 sold pieces in the records 1 had been seen for sale before.

| What | Decided | Changed |
|---|---|---|
| The tie refused sold rows | A sold row is a row like any other; `pair` is told of none that is sold, and does not change | Spec 3, rule 3; criterion 5 |
| Sold rows had no mark | The same words in the sold rows' dark colours: the owner's decision of 2026-12-22 | Spec 1; criteria 1 and 2 |
| Which checks are of sold pieces | A column `sold`. Alike rows are alike only when both are for sale or both sold | Spec 1 and 5; criterion 8 |
| A checked row that sells | It keeps its check, now as sold, if it was the only row of that item and price **and** it reads sold at the place of the list where it was hovered; otherwise the check ends | Spec 4; criterion 9 |
| A sold row's check | Ends only when another hover replaces it | Spec 4 |

**Added to part 2** (the owner, 2026-12-22): an item's details on the web page show each listing's stats as read and slots left, sold ones too, or `not checked`, and their
sentence about mixed prices is brought up to date (spec 2; criterion 14; plan, step 8).

## Why the place, which the rule's section 4 does not ask for

"The only row" is known from single pictures, and alike rows far apart in the list are never in one. A list that scrolls to an alike row sold long ago would hand it the check.
In 20,000 made-up lists with sales, scrolling and common alike rows, by two seeds each:

| | Checks kept as sold | Given to another row |
|---|---|---|
| the only row, as the rule has it | 7,637 and 7,601 | 591 and 592 |
| and at its place of the list (chosen) | 6,209 and 6,142 | 0 and 0 |

With lists that also change it is 631 and 594 against 0 and 0. A check that ends needlessly costs one more hover, now that the sold row can be hovered.
**For the rule:** between two visits no place is known, so its part 2 needs another way for a piece that sold in between.

## The recorded hovers

| | One good picture | Two |
|---|---|---|
| Before: rows for sale only | 25 of 79 | 6 of 19 |
| Now, all | 33 of 88 | 9 of 22 |
| of these, sold | 8 | 3 |

- **None was lost,** and none names another row than before. The 9 more hovers are those left out before because they were over a sold row.
- **The rule's spec says 13 and 20 pieces.** It counts different rows with every row read in the hover's own picture; this counts hovers, and those whose row is read soon after.
- **Faded rows** read as well as others, while a description is open and after it, so the 3 seconds and what makes the memory go stay as they are (spec 3).

**Cut from the spec** to make room: the table of ways to know a row (round 1 has it) and the second seed's counts (round 2 has them).
The counts come from `count.py`, `fade.py`, `waits.py`, `marked.py`, `carry.py` and `cases.py` in the author's scratch folder, not in the repository.
