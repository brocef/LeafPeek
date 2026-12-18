# Plan: curly and straight apostrophes taken as one

1. **Tests**: `tests/test_curly_apostrophe.py` (new), criteria 1 to 3. Done when they fail on main.
2. **Code**: `leafpeek/tables/__init__.py` (`straight`), `maps.py`, `items.py`; `leafpeek/builtin/minimap.py`, `shop.py`,
   `descriptions.py`, `gain_messages.py`. Done when step 1 and the tests of those readers and tables pass.
3. **Collection task**: `tasks/minimap-curly-apostrophe.yaml`. Done when `tests/test_tasks.py` passes.
4. **Replay** every recorded frame and compare with the branch before this item. Done when each difference has been looked at.

## Documentation Sync

- `docs/game-data.md`: how names are looked up.
- `docs/capabilities/`: `reading/more-panels` (gaps) and `game-data/maps`.
- `docs/release-notes/upcoming/`, one file.
- `docs/compatibility.md`: not touched; no limit of one system or of a browser changes.

## Verification

How the game draws the curly apostrophe waits for the collection task.
