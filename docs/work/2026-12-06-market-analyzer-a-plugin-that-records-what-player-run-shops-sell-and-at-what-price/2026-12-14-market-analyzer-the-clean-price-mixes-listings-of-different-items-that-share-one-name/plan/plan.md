# Plan: no cost to make for a piece of equipment whose name several items share

1. **`tests/test_scroll_verdict.py`, `tests/test_items.py`, `tests/test_price_command.py`**, seen failing before step 2.
   - Every record of every shared name in the equipment table gives the reason and no figure, and the names hold each of the four
     kinds of the spec (criteria 1 and 2).
   - The overlay's and the panel's words (criterion 4), and the command's, with and without `--id` (criterion 5).
   - A clean item of a shared name is still clean (criterion 6). Blue Avenger's figure is covered by the tests there now (criterion 3).
   - An item listed twice with one ID is one item, in one category and in two (criterion 7).
   - No price is looked up and no cost worked out for a shared name (criterion 8).
   - The two existing tests about Blue Moon's missing scroll prices change with the rule.
2. **`leafpeek/tables/items.py`**: `several(name)`, whether more than one game ID has the name. **`verdict.py`** (Market Analyzer):
   the reason, and the question in `judge` before the first price. Comments there and in `prices.low` that this makes untrue.
3. **Documentation Sync**
   - `docs/design.md`: the Market Analyzer's verdict.
   - `docs/capabilities/plugins/market-analyzer` and `docs/capabilities/tools/price`: their gaps, once the item is at implement.
   - `docs/release-notes/upcoming/`: one note for players.
   - `docs/plugins.md`: one sentence beside `leafpeek price`, which can now answer this.
   - Not fired: `README.md` (its line on the command stays true), `docs/game-data.md` (the tables do not change) and
     `docs/compatibility.md` (no system, way of getting pictures, window size or reader's limit changes).

## Verification

The tests the orchestrator named, in one process, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
No check in the game: no recorded shop has three listings of one of these names.
