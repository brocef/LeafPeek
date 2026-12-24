# Implement round 2: the findings of the review

Branch `market-truth`, after round 1. Not merged. The rule on misread sales stays out: no visit, sale or listing changes here.

## What changed, in `checks.py`

1. **A row that was sold before the hover** (point 1 of round 1's end) is not taken for the hovered one. The check remembers how many alike rows of the other sort were seen at the hover.
2. **A page turned and turned back while the bar was hidden** (point 2) ends no check. What the hidden pictures speak against waits, and comes back when the page is just as it was and more than two changes there and back would be needed
   for that. While it waits it counts for no row and is stored as ended.
3. **The last row of a full page** (point 3): the sale is not taken back where the next page's first row can have moved up. The same for any row whose neighbours below are alike.
4. **Rules that no test held** (point 4): `_came` in `_loosen` had no effect, since the page is always looked at before it matters, and is gone. That the doubt goes on to the earlier pages has a test now.

## Before and after

The 6,000 made-up shops of round 1:

| | main | round 1, without the rule on sales | now |
|---|---|---|---|
| Wrong pairs that a picture spoke against | 154 | 29 | 18 |
| Wrong pairs that nothing seen spoke against | 693 | 573 | 572 |
| Rows with another piece's check, of 409,356 | 2,275 | 1,616 | 1,584 |
| Rows with their own check | 125,725 | 125,116 | 125,294 |

Round 1 gave 17 and 573. That was with the rule on sales, which closed cause G too and was then taken out.

The reviewer's shops in which nothing changes (`resources/still_shops.py`, 3,000 of each sort, hovered only while the bar is hidden), checks that ended:

| Items in a shop | main | round 1 | now |
|---|---|---|---|
| Two kinds | 0 | 66 | 4 |
| Five kinds | 0 | 51 | 3 |
| All alike | 8 | 54 | 27 |
| No two alike | 0 | 0 | 0 |

- **What still ends:** a row did not read in the hover's picture, so nobody knows whether it was sold already; or the visit was over before the bar was seen again, and page and next page look alike.
- **12,000 other shops,** not looked at while building: pairs that a picture spoke against 90 before and 65 now, others 1,156 and 1,151, right rows 248,696 and 249,576.

## Checks

- 67 cases in `tests/test_market_alike_pieces.py`, 47 of them new; 22 fail on round 1's code. The others hold the limits of the new rules.
- 42 parts of the new rules were broken one after another in a copy: a test fails for each.
- The Market Analyzer, the shops, the reader, rules and sleeps, 6 workers: 3,407 passed, 33 skipped. `check-rules`: nothing found. `tcw validate`: 0 errors.
- Not run: the full suite, Windows, the game.

## Autonomous decisions

- **Two changes is the limit** for taking a picture for the same page. With one, 8 more wrong pairs came in the shops of round 1; with three, one less, and 13 more checks ended for nothing with two kinds of item and one more with five.
- **A misread picture on the last row of a full page** costs a hover now, as long as nobody knows the next page's first row. In shops with 2 of 100 rows misread, rows with their own check fell by 3 of 100 where all are alike, and by
  at most 2 of 1,000 elsewhere.
- **A check that waits is stored as ended,** should the shop close then. When it comes back, the next writing of the visit says so.

## Open

- **Is what is left small enough for prices to use checks?** As in round 1.
