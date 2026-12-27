# Plan

1. `tests/test_market_two_writers.py`: the request's case, every order of looks, closes, restarts and looks again, random orders, the total that never falls, and a database of the version before. All against each LeafPeek alone and what truly sold. They fail first (criteria 1, 2, 3, 5).
2. `leafpeek/plugins/market_analyzer/store.py`: the table `counted`, and `_shared` in place of `_not_counted_yet`. `visits.py`: `stock_of` without its underscore, since the store asks it. Proof: the tests of step 1.
3. One LeafPeek alone (criterion 4): the same random orders with the code before and after, their tables compared; and all tests of the Market Analyzer. `tests/test_market_two_values.py` lists a database's tables and gets the new one.
4. **Documentation Sync:** `docs/design.md` (the own shop's opening), the capability `plugins/market-analyzer`, the release note. `docs/bundled-plugins.md` says nothing of two LeafPeeks and stays. The other entries do not fire: no command, setting, plugin interface or reader changes.

## Verification

Two real LeafPeeks before the game are not tried; the tests drive two whole Market Analyzers on one file, picture by picture.
