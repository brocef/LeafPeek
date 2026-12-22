# Plan: the player's own shop shows each row's values on the game

"Criterion N" is the spec's. Each step begins with a test seen failing, in `tests/test_market_row_values.py`, and ends with all
`tests/test_market_*.py` passing. Names in tests are made up.

1. **The own shop's labels** (criteria 1 to 8). `main.rows`: the own shop no longer returns before the labels. It says "Your shop", asks for no
   own price and no verdict, and passes `mine` to `_beside_row`, which then colours the percent black. Tests that said "no labels in the
   own shop" (`test_market_row_values.py`, `test_market_deals.py`, `test_market_own_price.py`) now say what stands there.
2. **The dialog** (criterion 9). `main.rows`: in the own shop, no labels while the shop's `covered` holds three or more and no description is
   read. The memory of covered rows is still kept, so the labels come back at once.
3. **Large text** (criterion 10). `main._beside_row`: on one line, the own price is tried only when a known market value was drawn, or none
   was asked for.
4. **The page is untouched** (criterion 11): the page's tests pass unchanged; `_page_shop`, `web/index.html` are not in the diff.
5. **Documents, in the same change:** `docs/design.md` (the decision, dated), `README.md`, `docs/plugins.md`, `plugin.yaml`'s descriptions,
   the capability with its gaps, a release note.
6. **At the end:** `check-rules`, `tcw validate`, the full run on Windows, and the labels drawn with Windows' own text, by figures and by eye.

Risk: the branch market-page changes the same plugin, so `main.py` is changed in as few places as possible.
