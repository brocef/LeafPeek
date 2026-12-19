# Plan: the last price the player listed an item for, on the web page and on the game

The tests pass after each step from 2 on. Every new test is first seen failing.

1. **Tests first:** `tests/test_market_own_price.py`, new. Criteria 1 to 13, through `Visits` and `Store` where a case is about what is stored. Seen failing before step 2.
2. **What the last price is** (criteria 1 to 4, 11, 12).
   - `leafpeek/plugins/market_analyzer/store.py`: `Store.own_listings(name)`, the rows of the newest record of the own shop that lists the item. A read-only older database without the mark gives none.
   - `leafpeek/plugins/market_analyzer/prices.py`: `own_last(store, name)`, with no price for what may be equipment; `money` and `own_words`, the words for the game.
3. **The page** (criterion 10): `prices.item` gives `own_last`; `leafpeek/plugins/market_analyzer/web/index.html` draws the box.
4. **The game** (criteria 5 to 9 and 13): `leafpeek/plugins/market_analyzer/main.py`, only in `_caches`, a method after `low`, the loop and the `show_deals` test in `rows`, `_label`'s geometry and a method after it.
   `plugin.yaml`: `show_own_prices`.
5. **Broken on purpose,** one rule at a time, to see a test fail: the mark, the newest record, sold rows, equipment, different items, the order in which the text gives way, the keeping of the answer.

## Documentation Sync

- `docs/design.md` (Design-Decision): a paragraph after the one on the Market Analyzer's verdict.
- `docs/plugins.md`: the plugin's row in the table of plugins.
- `README.md` (Public-API): the Market Analyzer's part.
- `docs/release-notes/upcoming/2026-12-19-market-analyzer-remember-…md` (User-Visible).
- `docs/capabilities/plugins/market-analyzer`: its description and gaps.
- Not fired: `docs/compatibility.md` (no system, way of taking pictures or reader's limit changes), `docs/displays.md`, `docs/game-data.md`.

## Verification

- The label beside rows, drawn by the Mac overlay's own drawing code into a picture, at the usual and the largest text size, with an invented shop.
- The page with made data, in a browser or with jsdom, apart from the owner's LeafPeek.
- A copy of the owner's database, opened and asked: the same tables and rows before and after.
- The Market Analyzer's test files, settings, `check-rules` and `tcw validate`. The orchestrator runs the full suite.
- Nothing at the repository's `web/` changes, so `npm test` and `npm run build:app` are not needed.
- Not checked: the running game.
