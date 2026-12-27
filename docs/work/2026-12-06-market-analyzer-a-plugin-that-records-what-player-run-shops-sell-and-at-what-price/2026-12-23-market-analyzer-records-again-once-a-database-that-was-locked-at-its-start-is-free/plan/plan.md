# Plan

1. `tests/test_market_locked_start.py`: one test or more for each criterion, the lock held by a second connection. They fail first.
2. `leafpeek/plugins/market_analyzer/store.py`: `_locked`, `ready`, `_open_awaited`; `_ask`, `stocks` and `place` go through them. `main.py`: `_take_late` takes what the file says, before the first write. `visits.py`: `Visits.told_late` and `Visit.missed` for the shops being stocked.
3. All tests of the Market Analyzer.
4. **Documentation Sync:** `docs/design.md` (while the database cannot be read), `docs/bundled-plugins.md` (the panel's line), the capability `plugins/market-analyzer`, the release note. The other entries do not fire.

## Verification

Nothing is left that only a person can see: the words are those that a later lock shows already.
