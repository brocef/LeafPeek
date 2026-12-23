# Implement round 1 (23 December 2026)

Branch `two-values-build`, worktree `.claude/worktrees/two-values-build`, from deb23836. Not merged. It answers no rejection.

## What was done

| Step | Commit | What |
|---|---|---|
| 1 | 29934aa5 | The tests' helpers make both values at one price |
| 2 | c232ce09 | `prices.sold_from`, `listed_from`, `values`, `shown`, `against`, `seen_sold`, `seen_listed`; a shop that sold out no longer gets its older price back; `Usual` is now `MarketValue` |
| 3 | 1525fde7 | The verdict and `leafpeek price` take listed values alone |
| 4 | 3acc0939 | The labels on the game |
| 5, 6 | c358b0f8 | The web page, and the tests that named the usual price; `prices.usual` and the rule for 10 sales are gone |
| 7 | 76eb5a95 | The settings' descriptions; older settings files and databases are kept |
| 8 | aa147d35 | Design, README, plugin table, release note, capability, the new term `market-value` |

The tests of each step were seen failing first, except those of older settings and databases, which were made to fail afterwards. Each new rule was broken once and a test failed. Five breaks
first went unnoticed (each sold row weighing in a shop's price, a shop's highest price as its listed one, two shops being enough, equipment having values, averages weighing by rows). Their tests were made stricter.

**The two open answers** are decided in `prices.shown` and `prices.against`, one line each. All four pairs are tested on the game and on the page.

## Tests

- `tools/test.py`, on aa147d35: 11,926 passed and 156 skipped, then the timing tests, 141 passed and 2 skipped.
- `npm test`: 564 and 6 passed. `tcw validate`: 0 errors. `check-rules`: nothing found.

## Measured

**On copies of both records of this Mac,** 7 days, equipment and names of different items apart. 30 days give the same counts.

| | LeafPeek's own capture | From a browser |
|---|---|---|
| Items | 102 | 197 |
| Had a value before; the listed value is the same | 3; 3 | 17; 17 |
| Have a sold value now; had no value at all before | 1; 1 | 22; 19 |
| Both values: sold lower, sold higher | 0, 0 | 2, 1 |
| Equipment names that lose their "~" value | 11 | 32 |
| Lowest prices that differ | 0 | 0 |

- **No listed value changes or goes,** since hardly a shop was visited twice. So the fault with sold-out shops shows in made-up shops only.
- **Rows for sale** of each seller's newest visit, from a browser: 34 of 199 had a value to compare with, now 54 (26 sold, 28 listed). 8 become bad deals and 12 get a percent between, all without a value before. One bad deal
  is none any more. In LeafPeek's own capture none of 107 has a value, before or after.

**The page's time** after each write, on a made-up year of 36,500 visits, middle of two runs taken in turns: nothing opened 486 ms before and 450 now; the list of one category 465 and 437; a piece of
equipment searched 526 and 527; an item searched 417 and 414; two rows opened 494 and 489; six rows' values on the game 17 and 17.

## What the plan or spec got wrong

The plan is corrected at its end. The spec holds. Two things it does not say:

- **In the player's own shop on one line,** `sold ?, listed 450` also goes before the percent, as the order in section 5 says word for word.
- **A row that sells while another player's shop is open** is stored for sale and sold, so it still counts in the listed value until the next visit. That was so before; mending it means changing what is stored, a non-goal.

## Records changed

`leafpeek.capabilities/plugins/market-analyzer` (description and Gaps), the new `leafpeek.taxonomy/market-value`, and `leafpeek.taxonomy/cost-to-make` ("listed prices"), which `capabilities.yaml` does not name since only its wording changed.

## The code review's findings (23 December 2026)

Nothing blocked. Each fix has a test that failed first; for the four rules that no test held, the rule was broken again and a test now fails.

| Finding | Decision |
|---|---|
| Hero's Gladius, the one name of 5,250 that needs a hover and is recorded without a category, had both values and a coloured percent on the page | Fixed: `prices.by_stats` asks the category and `needs_hover`, for the values, the reason given and the percent |
| A row of the open shop and the item opened under it can show different percents | Said in the title: "The last 7 days, every shop's prices, for one" |
| Four rules could be broken with every test passing: the whole upper line in the own shop, `against` in `_page_shop`, alike sold pieces, `--days` for scrolls | A test each |
| The own shop's single value at a large text had its own `sold or listed` | It comes from `prices.against`. Where that gives none there is no percent, and the known value stays |
| "Market price" in four places; the README did not say what the own shop's percent compares with | Reworded |
| The page rounded in its own way: 1,025 against 1,000 was +2% there and +3% on the game | It uses `prices.percent` |
| "Seen sold" of equipment can be 1 more than the pieces in the sold table, since noticed sales count too | Left as it is |

`Blue Moon` in `tests/test_market_deals.py` and the 12.5% worked out there by hand changed with the first and the sixth.

`tools/test.py` on bd228e60: 11,951 passed and 156 skipped, then the timing tests, 141 passed and 2 skipped. `npm test`: 564 and 6 passed.

## Not checked

The running game, Windows and its own text, and the owner's PC's records (the plan's script for them runs here).
