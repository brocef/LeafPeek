# Plan: read the player's own shop too, and mark it as theirs in the Market Analyzer

Each step leaves `.venv/bin/pytest` passing for the files it names. Tests are written with each step and checked to fail
on the code before it (run the new tests against a copy of the previous commit's code).

## Steps

1. **Reader finds the window by its coin alone.**
   - Change `leafpeek/builtin/player_shop.py`: `locate` returns the window's place when exactly one coin is found; remove
     `BUY`, `MOST_COVERED`, `_buttons`, `_visiting`; rewrite the module description's paragraph on finding the window.
   - Delete `leafpeek/builtin/templates/player-shop-buy.png` and `leafpeek/builtin/templates/own-shop-button.png`.
   - Change `tests/test_player_shop.py`: replace `test_the_player_s_own_shop_is_not_taken_for_another_s` with a test that
     the own-shop recording is read (6 rows, none unread, seller equal to the `character_name` read with
     `status_bar.EXTENSION`); add a test that `capture-20261208-132232` is read; keep the pointer-over-button test.
   - Done when: `.venv/bin/pytest -q tests/test_player_shop.py` passes and spec criterion 2's searches print nothing.
     Spec criteria 1 and 2.

2. **The mark on a visit, and its column.**
   - Change `leafpeek/plugins/market_analyzer/visits.py`: `own(seller, player)`, `Visit.player`, property `Visit.own`;
     `Visits.see` keeps `context["character"]` on the open visit for every picture.
   - Change `leafpeek/plugins/market_analyzer/main.py`: `step` passes `character` from `_known(state, "character_name")`.
   - Change `leafpeek/plugins/market_analyzer/store.py`: `own integer` last in `create table visits`; `ADDED` and the
     `alter table` step in `Store.__init__`; `write` writes `own`; `LISTING` and `listings()` return `own`.
   - Change `leafpeek/plugins/market_analyzer/prices.py`: `own` in `item()`'s listings and in `stream()`; the module
     description says the own shop counts like any other.
   - Change `tests/test_market_analyzer.py`: `Game.state(player=...)`; the positional `insert into visits` in
     `test_the_data_stays_small_and_is_built_only_when_something_changed` gains the new column; new tests for the mark
     (own, another's, unknown, name read after reopening, name kept when not visible), the data's `own`, prices and sales
     with the own shop, and the upgrade of a database with the old table.
   - Done when: `.venv/bin/pytest -q tests/test_market_analyzer.py` passes. Spec criteria 3, 4, 5 (tests).

3. **The upgrade on a copy of the owner's database.**
   - Copy `~/LeafPeekData/plugin-data/market_analyzer/scans.sqlite3` into the scratchpad; open the copy with `Store`;
     compare table columns and row counts before and after, and open it a second time. Check the original's checksum
     is unchanged. Nothing in the repository changes.
   - Done when: counts are equal, `own` is added and null for all old visits. Spec criterion 5 (real database).

4. **The cue on the game: the plugin's row.**
   - Change `leafpeek/plugins/market_analyzer/main.py`: `OWN = "#60c0ff"`; `rows` ends with "Your shop: N cheaper than
     usual" in `OWN` for the own shop (the open visit's mark, else worked out from the seller and the visible name).
   - Test in `tests/test_market_analyzer.py` (own, another's, not known). Done when it passes. Spec criterion 6.

5. **The cue in the Debugger.**
   - Change `leafpeek/plugins/debugger/main.py`: `OWN`; `player_shop(area, value, player=None)` uses "your shop:" and
     `OWN` for rows and outlines when the seller equals `player`; `items` passes the visible `character_name`.
   - Test in `tests/test_debugger.py`, three cases. Done when `.venv/bin/pytest -q tests/test_debugger.py` passes. Spec
     criterion 7.

6. **The cue on the page.**
   - Change `leafpeek/plugins/market_analyzer/web/index.html`: `.own` colour; a `seller(row, below)` helper used by
     both tables; text still put in with `textContent`.
   - Done when the page's script passes `node --check` and a stubbed run (scratchpad script giving `el` a fake
     document) shows "<seller> · your shop" with class `own` only for `own: true`, and `<b>` in a seller as text.
     Spec criterion 8.

7. **Records.** `tcw capabilities set` for `reading/player-shops` (name, body and gaps: own shop read; the lit-button gap
   gone) and `plugins/market-analyzer` (body: the mark and the cue; gaps: old visits unmarked, spelling differences).

8. **Checks.** `.venv/bin/pytest -q` (whole suite), `.venv/bin/leafpeek check-rules leafpeek/`, `tcw validate`. Spec
   criterion 9.

Added in implement round 2, after review round 1 (steps 2, 4 and 5 above took `character_name`, visible only, which is
never read for a name with a capital I or a lowercase l; the spec's Design now says what replaces it):

9. **The folded name.** `leafpeek/builtin/status_bar.py`: reader `FoldedName` producing `character_name_folded`, declared
   with `announced=False`. Tests in `tests/test_status_bar.py` (spec criterion 10); `tests/test_status_bar_recordings.py`
   gives the labelled frames the folded name worked out from the labelled `character_name`, since it checks every reading.
10. **Compare with I and l as one letter, the last name read.** `visits.own` folds the seller; `main._player` takes
    `character_name_folded` as last accepted, for `step` and `rows`; the Debugger takes the same value and folds the seller,
    and skips the folded name's area (`SAME_PLACE`). Tests in `tests/test_market_analyzer.py` and `tests/test_debugger.py`
    (spec criteria 3, 6, 7).
11. **A safe upgrade.** `store._columns`; "duplicate column name" from the `alter table` is taken as done. Test that
    simulates another program adding the column first (spec criterion 5).
12. **Records.** `reading/status-bar` (the folded name), `plugins/market-analyzer` (gap), the item's `capabilities.yaml`,
    `docs/design.md` (the status bar's values), the QA comment's note. Then step 8 again.

## Documentation Sync

The project declares no `work.documentation` entries (`tcw work docs`), and `CLAUDE.md` has no Documentation Sync
section. Its standing rule is to keep `docs/design.md` up to date when a decision changes: `docs/design.md` does not
describe the player-shop reader's button check or the Market Analyzer's tables (searched for "player shop", "own shop",
"BUY"), so it needs no change. The module descriptions of `player_shop.py`, `main.py`, `prices.py` and the page carry
the decision. `README.md:111-112` and `docs/plugins.md:11` say the Market Analyzer "waits for the player-shop reader,
which is not built yet", which is already untrue before this item; left for the lead to decide (not this item's change).

## Verification (beyond the tests)

- In the game (QA plan, posted as a comment): the own shop shows as "your shop" in light blue in the Debugger, the
  plugin's row and the page; "BUY ITEM" lit under the pointer no longer splits a visit.
