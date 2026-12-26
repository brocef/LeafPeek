# Implement round, part C: the Market Analyzer keeps the worlds' markets apart (25 December 2026)

Branch `world-prices`, from `world-channel` with `star-stacks` merged into it. Parts B and D are not in it, so the item stays open.

## Done

1. **The rule** is `leafpeek/plugins/market_analyzer/worlds.py`: for which world a visit counts, and which visits count for a world's prices.
2. **One shop** (`store.py`, `visits.py`): the last visit, the earlier visits' checks, the pieces seen sold and the old price of throwing stars go by it. No table changed and no stored visit is rewritten for it.
3. **An open visit** takes the world when it becomes known and keeps it when it is lost. So does one that ended less than a minute ago, where both count for the same world.
4. **Prices** (`store.py`, `prices.py`, `main.py`, `page.py`, `leafpeek price`): of one world, and what is kept has the world beside it.
5. **Taking the world** from `state.values["server"]`, though it is out of sight during play.
6. **Documents and records:** design, the plugins' guides, privacy, the release note, the capabilities `plugins/market-analyzer` and `tools/price`, and the term `market-value`.

## Criteria

| # | Result |
|---|---|
| 11 | Holds, for sales, earlier checks and the old price, with the world known first or later |
| 11a | Holds, and such a seller is one of the three shops |
| 11b | Holds |
| 11c | Holds beside a row, on the page, for price groups, the clean price, the verdict and the own last price |
| 12 | Holds: see the next two sections. Two older tests gave one of two visits a world and the other none, and wanted two shops. Criterion 11 says one, so they were changed. Five stand-ins for `prices` functions in other tests take the new argument, and one looks for a key that now has the world in it |

## The owner's records

On a copy of the database (67 visits, 55 sellers, 289 items), 9,885 answers were written before and after: each item's values with none or one of 6 sellers left out, for 7 and 30 days, its details, groups, sold pieces, sales and own last price, each shop's earlier visits, and the page. **None differs.**

Then worlds were given to visits of the copy:

| Given | What changed |
|---|---|
| Windia to about half the visits, by chance | nothing but the column itself |
| Windia to all visits of the last third | nothing but the column itself |
| Windia, Zenith or none, one seller in both | each world's prices. All 5,040 answers for Windia and 8,019 for Zenith are those that the old code gives for a database with only that world's visits |

Few items there have a market value: 16 of 289 in 30 days, none in 7. So the same was done with four made-up stores of 500 visits, where most have one, with the same result.

## Random shops

40 random runs of 25 shops, with 15,807 drawings and pages, 941 visits, 401 sales and 296 checks, are the same as with the old code. So are 13,755 without throwing stars against `main`. They are the same too when the world is Windia in some pictures and unknown in others.

## Times

The middle of 15, in milliseconds, on 6,000 made-up visits, on a busy Mac; the second run in brackets.

| | Before | Now, no world | Now, with worlds |
|---|---|---|---|
| a shop drawn, nothing kept | 83.6 (89.0) | 87.2 (91.1) | 86.6 (90.4) |
| the same, drawn again | 2.9 (3.2) | 3.2 (3.3) | 3.0 (3.1) |
| the page, nothing kept | 457 (503) | 495 (513) | 486 (507) |
| an item in full | 17.8 (19.3) | 18.9 (20.7) | 19.1 (19.3) |

## An older LeafPeek

`main`'s code opened a copy with worlds without a notice, wrote a visit to it, and left the others as they were.

## Tests

- `tests/test_market_worlds.py`: 71 tests. 29 rules were broken one at a time. At first 10 were not noticed, so tests were added; now all are but one, which only costs time: what was read of an item is read again.
- The full suite, `tools/test.py`, once: 16,974 passed and 234 skipped, then the timing tests with 149 passed and 2 skipped. After it only documents changed.
- `check-rules leafpeek/` and `tcw validate` find nothing. Nothing under `web/` changed.

## What the plan or spec got wrong

- **The checks taken over.** The plan does not name them. They are asked for once for each title and map, so a world learned during a visit would have left those of the other world's shop. Now they are asked for again then, and the old ones stay until that is answered.
- **`Visits` needs the sellers' known worlds.** Else a visit without a world, of a seller known in Zenith, could be made one of Windia within a minute.
- **The page's open shop** can stand for 2 seconds after it is gone. It is dropped when the world changes.

## Not verified

- Play with the game, on the Mac or Windows, and a share from a browser. QA steps 4 and 5 ask for it.
- How often a seller has one name in both worlds. A visit without a world is then taken for the wrong shop until the seller is seen in the other one too. A false sale noticed meanwhile stays, though: none 10, Zenith 5, then Windia keeps the sale of 5. *(Corrected in round 2: this said that all of it ends then.)*
