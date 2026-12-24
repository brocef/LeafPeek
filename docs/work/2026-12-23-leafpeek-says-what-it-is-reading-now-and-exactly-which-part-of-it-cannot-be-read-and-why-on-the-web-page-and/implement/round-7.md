# Implement round 7: no line over what it is about, at any text size

Branch `debugger-mends`, after round 6. Not merged. It answers the second review, which counted the lines on 3,615 stored pictures on the Windows PC. That count was of 2faad14d, the version before round 6.

## What the review found

- In 51 of 274 pictures a line of a shop's row lay over the open item details. At text size 1.5 it was 203, and in 20 a line left the picture.
- In 9 of 12 pictures the line of a covered box lay on the same box's first stats, since it was too long for either side.

## What changed

- **The width of a text is counted letter by letter.** Before, every letter counted the same: up to 40% too much, and for texts with many wide letters up to 10% too little. Now it is never less than the Mac draws, and at most 15% more. So lines beside the shop stay whole more often.
- **`box covered`** says `the pointer lies on the place of the name's dot: nothing reads`, and **`box no_dot`** says `no dot is found before the name: nothing reads`. Round 6 had longer words for both.
- **Without any room nothing is drawn over the part.** Before, a letter or a row's number then went over the end of the part itself. Now the outline stands alone, and the panel has the line.

## Counted on made-up pictures

With the widths that the Mac really draws. Each cell is for text sizes 1, 1.5 and 2.

| | 2faad14d | Now |
|---|---|---|
| A row's line over the item details, of 300 pictures | 42, 120, 186 | 0, 0, 0 |
| A row's line beyond the picture, of 300 | 0, 18, 60 | 0, 0, 0 |
| A covered box's line over its own stats, of 980 | 182, 548, 788 | 0, 0, 0 |
| A covered box's line beyond the picture, of 980 | 0, 0, 143 | 0, 0, 0 |

Round 6 alone had 0 in every cell too. This round's gain is in what can be said: a covered box's line stands beside it in 980, 947 and 819 of 980 pictures, where it was 819, 490 and 234 after round 6.

## Autonomous decisions

- **Not `the pointer hides the dot`,** which the review proposed. The reader does not see the dot. It finds the pointer's hand on the place where the dot should be.
- **`SIDES` stays near the label's real two sides** (0.85). With 0, as the review tried, a label can go past the picture's edge or touch the details.
- **A small letter may still stand inside the item details' box,** right of its part, where there is no room beside the box. Only whole lines are kept out.

## Checked

- **Seen failing:** with the code of round 6, 9 of the changed tests failed. The test of the details' margins came later, and was seen failing with its rule broken.
- **57 rules broken one after another** in a copy: a test fails for each.
- **Tests:** 9,745 passed, 96 skipped, with four workers. That was meant to be the near tests, but the choice of files was too wide. The timing tests were left out, and nothing was run on Windows.
- `check-rules leafpeek/` and `tcw validate` find nothing.
- **Pictures** were drawn again, with four new ones: a shop with item details at text size 1.5, and a covered box at 1, 1.5 and 2.

## Time

One drawing in milliseconds, the median of 1,500, two runs each.

| What does not read | 2faad14d | Now |
|---|---|---|
| Nothing | 0.12 to 0.13 | 0.12 to 0.13 |
| One line of the stats | 0.16 to 0.17 | 0.18 |
| Three covered rows | 0.16 to 0.19 | 0.19 to 0.20 |
| Three covered rows and three lines of a box | 0.24 to 0.25 | 0.30 |
| Six rows and three lines in each of two boxes | 0.36 to 0.37 | 0.47 |

## Open

- **The count on the stored pictures** has to be repeated on the Windows PC. The goal is 0 of 274 at text sizes 1, 1.5 and 2.
- **The Debugger's card** can lie over the item details at text size 2, as in the picture of the covered box. Where cards stand is the overlay's rule, not the Debugger's.
