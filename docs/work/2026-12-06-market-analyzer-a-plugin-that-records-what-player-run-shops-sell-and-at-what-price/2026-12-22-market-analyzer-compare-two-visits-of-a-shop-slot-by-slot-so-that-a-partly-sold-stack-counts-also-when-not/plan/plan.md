# Plan

1. `leafpeek/plugins/market_analyzer/slot_sales.py`, `tests/test_market_slot_sales.py`: the rule by itself, and the most that can have sold (`most_sold`). Proof: criteria 1 to 4, 7, 11, 12 and 14 on made-up pairs.
2. `checks.py`: what two pictures in a row showed of each slot (`Checks.firm`). `visits.py`: `Visit.sight`, what a part hands to the next, `Record` and `sold_since`. `main.py`: sales by them.
3. `store.py`: the table `places`, `previous`, `_shared`, `_as_of`, `_compared_with`. Steps 2 and 3 pass the tests only together. Proof: `tests/test_market_two_writers.py` with every order (criteria 13, 14), and all tests of the Market Analyzer (criterion 6).
4. The tests' shops are shown as the game shows them: a scroll bar that says what is in sight, and each page in two pictures. An expectation changes only where the spec says so.
5. `tests/test_market_sales_by_place.py`: evenings played through the plugin with what truly sold beside them (criteria 2, 5 to 10, 12).
6. **Documentation Sync:** `docs/design.md` (Market Analyzer), `docs/bundled-plugins.md`, the capability `plugins/market-analyzer`, the release note. The other entries do not fire: no command, setting, reader or plugin interface changes, and no picture of the README shows a sale.

## Verification

The played evenings of step 5 with the code before and after, counted item by item. In the game: a stack of the owner's shop from which some sold shows that sale once on the web page, and a look at one page alone makes up none.
