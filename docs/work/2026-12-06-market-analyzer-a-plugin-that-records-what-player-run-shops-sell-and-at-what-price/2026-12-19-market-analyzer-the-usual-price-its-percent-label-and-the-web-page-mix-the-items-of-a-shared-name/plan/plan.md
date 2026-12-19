# Plan: no percent label for a name the tables show to be different items, and the web page says so

1. **Tests first**, each seen failing before steps 2 to 4.
   - `tests/test_game_tables.py`: the answer for every shared name (12 different, 10 one item, 33 and the 60 of equipment), and no
     answer for Opal (criteria 1 and 2). With tables made in the test: one ID listed twice, two sub-categories, scrolls that differ,
     and a scroll's name that another item has (criteria 4 and 5).
   - `tests/test_market_deals.py`: the labels of the 55 names, the panel's count, the page's data and the page's sentence
     (criteria 1, 2, 4, 6, 7 and 8).
   - `tests/test_player_shop_capital_i.py`: a drawn Hero's Gladius row, read by the reader and given to the plugin (criterion 3).
2. **`leafpeek/tables/items.py`**: an item's record keeps every ID's sub-category, and `all_named(name)` gives a name's items in every
   category. **`leafpeek/tables/equipment.py`**: `shared(name)`, the rule's three answers. Nothing uses it yet.
3. **`leafpeek/plugins/market_analyzer/main.py`**: `_label` gives none for different items. The module's description says so.
4. **`prices.py`**: `item` says whether the prices can be of different items. **`web/index.html`** (the plugin's): the sentence.
5. **Documentation Sync**
   - `docs/design.md`: the rule, beside the one for the cost to make (criterion 9).
   - `docs/capabilities/plugins/market-analyzer`: its gaps, once the item is at implement (criterion 9).
   - `README.md`: the Market Analyzer's part, which says which rows get no mark.
   - `docs/plugins.md`: one sentence in the same place as the cost to make's.
   - `docs/release-notes/upcoming/`: one note for players.
   - Not fired: `docs/game-data.md` (the table files do not change), `docs/displays.md` (the host's messages do not change) and
     `docs/compatibility.md` (no system, window size or reader's limit changes).

## Verification

- The rule broken on purpose, once each way: no name left out, and every shared name left out. The tests must fail both times.
- The page's script run with jsdom (a browser's page without a browser, already among the repository's npm packages), outside the
  repository, to see the sentence for Red Potion and not for Opal. The test in the repository can only check the page's text.
- The tests the orchestrator named, in one process, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
- Not checked in the game: no recorded shop sold one of the 12 names.
