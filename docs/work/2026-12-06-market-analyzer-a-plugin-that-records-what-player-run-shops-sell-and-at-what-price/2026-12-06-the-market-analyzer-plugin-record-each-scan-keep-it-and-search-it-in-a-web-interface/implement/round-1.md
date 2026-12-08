# Implement, round 1

- `leafpeek/plugin.py`: `Plugin.on_click` gets click ids that are not buttons; a button always wins.
- `leafpeek/plugins/market_analyzer/`:
  - `visits.py`: rows of `player_shop` (an unreadable row or one missing a field is left out); a visit gathers each
    kind of row as many times as most seen in one picture; it ends after 2 seconds unseen or at once for another
    seller (or server); written when it opens, every 10 seconds, and when it ends. `compare` finds sales against the
    shop's previous finished visit (newly sold rows; a stock drop at a price still listed, over all stacks) and the
    old price of an item whose price changed.
  - `store.py`: one SQLite store, on `scans.sqlite3` or `":memory:"`; a visit is one record, its listings and sales
    replaced on each write.
  - `prices.py`: the usual price (sales over the shortest of 1, 3 or 7 days holding 10; else each shop's newest
    listing from 3 or more shops; a judged shop left out; prices below a tenth or above ten times the first median
    left out); an item's summary, current listings (at most 30) and history (at most 150 points each of listed and
    sold, medians of equal spans when there are more); search with matches (at most 20); the stream (30).
  - `main.py`: the plugin: writes visits from the state, marks rows cheaper than usual (not equipment, not sold)
    with a box and "-N%", a panel of two lines, data rebuilt only after a write or a search, `search <name>` clicks.
  - `web/index.html`: search box (a button and Enter, since the sandboxed frame does not allow forms), stream,
    summary, chart (week, 3 days, 24 hours; listed, sold, usual), current listings. All text put in with
    textContent.
- `leafpeek/tools/run.py`: `--page` serves the plugins' page on 8770.
- Tests: `tests/test_market_analyzer.py` (16, made-up sellers only), `tests/test_plugins.py` (on_click).
- Looked at in the Claude browser with 400 made-up visits, served by a real host without the game
  (scratchpad `ma/serve.py`): the stream, a search by a part of a name giving matches, a match opening the item
  with its numbers, chart and listings. Found and fixed there: the search did nothing (a form in a frame sandboxed
  without forms), and the tables were too wide for the 460-pixel frame.
- Records: new capability `plugins/market-analyzer` (Partial, with gaps); `apps/displays` and `tools/overlay`
  descriptions; docs/plugins.md, docs/displays.md, README.md, design.md 12.5.

Not done here: `leafpeek run --page` was not started (it needs the game); the page server it uses is the one
`browser-app` and `examples/web_page.py` use, and the page was looked at through it.

Checks: `.venv/bin/pytest` 1053 passed, 4 skipped; check-rules clean; tcw validate 0 errors.
