# Market Analyzer: a check is not lost to one misread picture, to a reopened shop whose bar was hidden, or to a glance in which nothing read

A piece whose stats were read once should not ask for a hover again while it is certain that it is the same piece. In four cases it does.

## The cases

Played with made-up shops at commit 1196259b. How often they happen in play is not measured. `MA` stands for `leafpeek/plugins/market_analyzer`.

| Case | What happens | Where |
|---|---|---|
| A. One picture misreads a row's price or name | that row asks from then on, and in every later visit | `MA/checks.py:216-217`, `MA/later.py:256-258`, `281` |
| B. One picture has the bar of page 1 with the rows of page 2 | all rows ask from then on | the same |
| C. The last hover on a later page was made with the bar hidden, the shop closed so, and opened again within a minute | its row asks, in later visits too | `MA/checks.py:180-184` |
| D. A glance in which neither a row nor the bar read | all rows ask, as after a shop seen empty | `MA/later.py:169`, a known limit |

A sale that one picture alone shows is taken back already (`Checks._take_back`). Another price or name is not.

## Added on 2026-12-25: a fifth case

| Case | What happens | Where |
|---|---|---|
| E. A checked piece is hovered again while its name does not read, for example with the pointer on it | the new check replaces the fuller one, so the number behind the name, (+N), and the gender are lost. No row asks | `MA/checks.py:91-92`, `340`, `344-345` |

Found by a reviewer of `checked-before`, who played it. Wanted: where the stats and the enhancements left are the same and the new hover only knows less, the fuller check stays. Where both know something and it differs, it is another
piece, as today.

## Added on 2026-12-25: what planning found

The cases were played again at commit 13a050c5 and counted on the stored pictures. Three claims above are corrected:

- **B:** only the rows of the page whose bar was shown ask, and not all of the shop. In a shop of three pages it also happens the other way round, with the bar of page 2 over the rows of page 1.
- **C:** only in a shop of two pages, or where a page was not seen. In a longer one the check comes back once every page was seen, if only one row is like it. The lines are 180-184, and 171-174 is why such a check then never counts.
- **D:** a glance in which the rows are in sight unread and the bar reads is no fault: it speaks against nothing.

A to D happened in none of the 974 stored pictures of players' shops. The spec has the numbers.

## What must stay true

A check on a wrong piece is worse than a hover too many (docs/design.md, "Checks of equipment"). So each case needs made-up shops at every order of events, and a measurement that no more checks end up on a wrong piece than before.

## Origin

A bug, found on 2026-12-25 while planning the item below. The owner that day: "We shouldn't need to re-check the hovered item details for an item we already saw."

## References

- `2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks` — section 6 of its spec has all cases tried, also those where asking again is right
- `2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover` — made the checks and their carrying over

## Decided 2026-12-25, after the review of the spec

Only fault E is built now. The spec and plan are to be cut to this before the build.

| Fault | Decision | Why |
|---|---|---|
| A, a misread price or name | Not built | Never seen in 2,341 row readings. The rule gave up to six checks to wrong pieces where a seller takes out two pieces within 2 seconds |
| B, the bar of one page with the rows of another | Not built. Count again once the bar is read through descriptions | Never seen in 46 page turns |
| C, a shop reopened with the bar hidden | The same | Reading the bar through descriptions solves most of it |
| D, a glance in which nothing read | Not built | The rule tried raised wrong checks from 9 to 497 |
| E, a hover without a name replaces a fuller check | Built, in `Checks._take` only | Its cause was seen in 3 of 306 pictures. In `later.changed` it added wrong checks |

- E uses the same comparison as `Numbers.agree`, so that there is one meaning of "the same piece".
- Accepted: where a (+5) piece takes the place of a (+6) one with the same price, stats and enhancements left, and is hovered with its name unread, the check still says (+6).
- If A is ever built, it must not undo a change that one or more removals can explain.

## Decided 2026-12-25, after E was built and measured

E is not built either. This replaces the row of E above, so nothing of this item is built now. B and C are counted again once the scroll bar is read through descriptions; the item stays open for that.

E was built in `Checks._take` alone, with the comparison of `Numbers.agree`, and taken out again. 60 random shops a line were played, of 1 to 7 pages, with alike rows rare, common and every row: 21 lines for each row of the table. Names did not read in 40 of 100 hovers.

| All 21 lines | Rows that ask though hovered | Wrong checks | Checks without (+N) |
|---|---|---|---|
| Every name read | 10,817, then 10,817 | 2,000, then 2,000 | none |
| Names unread | 12,819, then 11,771 | 1,870, then 1,936 | 37,203, then 29,621 |
| Names unread, and pieces that differ in (+N) alone | 12,877, then 11,736 | 1,530, then 1,737 | 37,149, then 29,552 |

- **Wrong checks rose in 5 of 21 lines,** at most from 199 to 227, and in 9 of 21 with pieces that differ in (+N) alone, at most from 40 to 69.
- **Why:** 98 checks were newly wrong in those 5 lines. All 98 rows asked before, and 97 are just as wrong when every name reads. Today the poorer check looks like a changed piece in a later visit, so its row asks, and sometimes that is luck.
- **A narrower rule,** which keeps only a fuller check made in the same visit, rose too: from 199 to 224 with four pages.
- **Why it isn't worth that:** the name did not read in 3 of 306 stored pictures, and not in 40 of 100. In play E saves next to nothing, and a wrong check is worse than a hover too many.

## Counted again on 2026-12-25, with the scroll bar read through descriptions

At commit b3d36e48. **Nothing is worth building,** and the item can be closed. The spec has the numbers for each fault.

- **B:** in 83 page turns of the stored pictures, none has the bar of one page over the rows of another (49 turns could be counted before). They are the four-page recording, 495 pictures from a browser and the older own captures.
- **C:** in the browser's pictures a shop was left 77 times. 3 times that was past the first page with the bar unread (5 before), and 3 times a shop was opened again within a minute. No shop had both.
- **A sixth case, from a reviewer,** is B the other way round: one picture with the bar of the old page and the rows of the new one. A check made on page 1 with the bar read then ends; on a later page it loses its slot. Where that picture's
  bar is hidden, a check made with the bar read keeps its slot, and only one made while the bar was hidden loses it. It also gives a few checks to wrong pieces. Not seen in the 83 turns either.
- **A cure for both kinds of B** was tried and dropped, since it added checks on wrong pieces.
