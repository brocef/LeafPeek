# Plan: the price of throwing stars is the price of a stack

1. **Values of today.** A script writes every value the Market Analyzer gives for a copy of the owner's database, before any code changes. The script and the copy stay outside the repository.
2. **Tests first:** `tests/test_market_star_stacks.py`, one or more tests for each acceptance criterion. They fail before step 3, but for those that hold other goods to what they do today.
3. **The rule:** new `leafpeek/plugins/market_analyzer/stacks.py` with `whole_stack(item)` and `priced_as(item, per_bundle)`.
4. **Rows and sales:** `visits.py`. `Row.bundle`, `Row.each`, `Row.items`; `change`, `_kind`, `Rows.unsure`, `Visit.match`, `_stock` and `_newly_sold` use them. Criteria 1, 2 and 3.
5. **The store:** `store.py`. `listings`, `sold`, `sales` and `own_listings`, with the old price and the sales of an older record put right while they are read. Criterion 4.
6. **Prices and words:** `prices.py` (`own_last`, `bundle_words`, `_listed_line`), `main.py` (the words beside a row), `page.py` (notes, stock, titles). Criterion 5.
7. **The comparison:** the script of step 1 again, and the two lists compared by item. Criterion 6.

## Documentation Sync

- `docs/design.md` [Design-Decision]: a paragraph beside "Two market values".
- `docs/bundled-plugins.md` [Bundled-Plugins]: a sentence in the Market Analyzer's part.
- `docs/release-notes/upcoming/<folder>.md` [User-Visible]: "Fixed".
- `docs/capabilities/plugins/market-analyzer` and `docs/taxonomy/market-value`: throwing stars by the stack.

No other entry fires: no command, setting, reader or stored column changes.

## Verification

The near tests after each step, the full suite once at the end, `check-rules` and `tcw validate`. What the tests cannot check is how the game shows a stack of stars once it is sold in the player's own shop: qa step 3.
