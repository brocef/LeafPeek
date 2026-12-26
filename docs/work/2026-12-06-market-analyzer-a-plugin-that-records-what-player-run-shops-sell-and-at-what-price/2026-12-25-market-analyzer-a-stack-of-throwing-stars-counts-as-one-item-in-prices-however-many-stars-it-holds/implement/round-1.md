# Implement, round 1: the price of throwing stars is the price of a stack

Branch `star-stacks`, in the worktree `.claude/worktrees/agent-ab1aefedc94b2326c`. Not merged.

## What was done

1. **The rule** is `stacks.py`: `whole_stack` and `priced_as`, by the item's number.
2. **Rows and sales** (`visits.py`) go by it. A stack for sale and the same one sold are one row, in the own shop too. A stack with fewer stars is no sale.
3. **The store** gives whole prices, and puts an older record's old price and sales right while it reads. No table changed.
4. **Words** (`prices.py`, `main.py`, `page.py`): no "each" for a stack, and "a stack of 700" as a fact.

## The owner's records

A script wrote 99,774 values for a copy of the owner's database before and after. Only four items differ, all throwing stars. The rest are the same, but for an item number now told with each line of `prices.item`, which the page needs and does not show.

| Item | Price for one before | Now |
|---|---|---|
| Mokbi, 700, also the own last price | 428.57 | 299,999 |
| Kumbi, 700 | 920.63 | 644,444 |
| Wolbi, 64 | 46.69 | 2,988 |
| Wolbi, 500 | 5.98 | 2,988 |
| Icicle, 800 | 1,062.50 | 850,000 |

Their averages, lowest and highest prices, history and charts follow. Fewer than 3 shops had each, so none had a market value before or has one now. No sale of stars was stored.

## Tests

- `tests/test_market_star_stacks.py`: 25 tests. With the old code 20 fail; the other 5 hold what has to stay.
- The full suite, `tools/test.py`: 16,491 passed and 234 skipped, then the timing tests with 141 passed and 2 skipped.
- `check-rules leafpeek/` and `tcw validate` find nothing. Nothing under `web/` changed.

## What the plan or spec got wrong

- The tests were written after the code, not before it. They were then run against the old code to see them fail.
- `Store.sold`, `checked_listings` and the page's "Not checked" list serve equipment only, so stars reach them only when asked by name.

## Records changed

The capability `plugins/market-analyzer`, the term `market-value`, `docs/design.md`, `docs/bundled-plugins.md` and a release note.

## Left as it is

- When a stack of stars sells while the shop is in sight, `ShopSlots` and `Checks` take its slot for another row, as before. That can cost hovers, but no price.
- How the game shows a stack sold in the player's own shop was never recorded there. The one sold stack on record is in another player's shop.
