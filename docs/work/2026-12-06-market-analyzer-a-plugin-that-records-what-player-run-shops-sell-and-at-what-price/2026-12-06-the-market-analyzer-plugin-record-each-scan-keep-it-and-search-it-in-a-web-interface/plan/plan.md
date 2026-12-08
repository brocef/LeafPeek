# Plan

1. `leafpeek/plugin.py`: `Plugin.on_click(function)` for click ids that are not buttons; buttons win. Test in
   `tests/test_plugins.py` (criterion 8).
2. `leafpeek/plugins/market_analyzer/`:
   - `store.py`: one SQLite store (file or `":memory:"`): shops, visits (rewritten while open), listings, sales.
   - `visits.py`: gathering a visit's listings by what rows show (most of each kind in one picture), ending a visit
     (2 seconds unseen, or another seller), and the sales against the shop's previous finished visit.
   - `prices.py`: the usual price (sales, then listings of 3 or more shops, joke prices left out), summaries, the
     price history in at most 300 points.
   - `main.py`: the plugin: reads `player_shop`, `map`, `channel`, `server` from the state; writes visits; draws the
     boxes and "-N%" and the panel; builds the data only when a visit is written or a search made; `search <name>`.
   - `plugin.yaml`, and `web/index.html` (stream, search, chart drawn on a canvas, summary, listings).
3. `leafpeek/tools/run.py`: `--page` serves `leafpeek/host/web_page.py` on 8770, as `examples/web_page.py` does.
4. Tests `tests/test_market_analyzer.py` with made-up shops and names: criteria 1-7, 9, 11.
5. A scratchpad script writing made-up scans into a data folder, for the page (criterion 10) and QA.
6. Records: new capability `plugins/market-analyzer`; `apps/displays` and `tools/overlay` descriptions; docs/plugins.md
   (the table, `on_click`), docs/displays.md (`run --page`), README, design.md 12.x where plugins are listed.
7. Full suite, check-rules on `leafpeek/`, tcw validate.
