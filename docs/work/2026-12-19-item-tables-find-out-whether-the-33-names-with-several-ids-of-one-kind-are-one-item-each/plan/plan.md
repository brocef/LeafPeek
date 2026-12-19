# Plan: the item table keeps whether a shared name's IDs agree

1. **Tests first**, each seen failing before steps 2 and 3.
   - `tests/test_tables.py`, with made-up files: two IDs that differ only in the ID and the picture's address get the mark; one other field
     that differs takes it away, for several fields, one the tables do not otherwise use among them; equipment never gets it (criteria 4
     and 5).
   - `tests/test_game_tables.py`: the answer for each of the 55 names (criterion 1), with made-up tables too; the only new key in the
     item table is the mark (criterion 6); 397 maps.
   - `tests/test_market_deals.py`: the page's data for 91 names (criterion 2). Its tests of the labels stay as they are (criterion 3).
   - `tests/test_items.py`: 397 maps in what `leafpeek items` prints.
2. **The update and the answer.** `leafpeek/tools/tables.py`: `build` marks the records of a name whose IDs agree, and the tables' text on
   what was changed says so. `leafpeek/tables/items.py`: an item says whether it has the mark. `leafpeek/tables/equipment.py`: `shared`
   gives "one item" for it, after the rules for scrolls and for two categories.
3. **The tables**, `leafpeek/tables/items.json`, `maps.json` and `equipment.json`: made with `tables update --from` and the files fetched on
   2026-12-19, kept outside the repository. Then each table is compared with the one before (criterion 7), and `git status` of the main
   tree is looked at.
4. **Documentation Sync**
   - `docs/game-data.md`: the mark, how the update makes it, and what it does not show.
   - `docs/design.md`: the rule for the web page's sentence, beside the one for the percent.
   - `docs/capabilities/plugins/market-analyzer`: its gaps, once the item is at implement.
   - `docs/release-notes/upcoming/`: one note for players.
   - Not fired: `README.md` and `docs/plugins.md` (they speak of the percent, and of the page only in general), `docs/displays.md` and
     `docs/compatibility.md`.

## Verification

- The rule broken on purpose, twice: one field ignored, and equipment not left out. The tests must fail both times.
- The tests that read the tables, in one process, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
- Not checked: OSMS's pictures of the IDs, and whether the game itself treats two IDs of one name differently.
