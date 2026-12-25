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

## What must stay true

A check on a wrong piece is worse than a hover too many (docs/design.md, "Checks of equipment"). So each case needs made-up shops at every order of events, and a measurement that no more checks end up on a wrong piece than before.

## Origin

A bug, found on 2026-12-25 while planning the item below. The owner that day: "We shouldn't need to re-check the hovered item details for an item we already saw."

## References

- `2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks` — section 6 of its spec has all cases tried, also those where asking again is right
- `2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover` — made the checks and their carrying over
