# Plan: bring the item and map tables up to OSMS's current files

Spec: `spec/spec.md`. Branch `b-tables`, from main at e3794f9 (the scroll-icon item and the male/female item both on it).

## Steps

1. **Download and keep OSMS's files outside the repository.** Fetch `meta.json`, `items.json`, `cash_shop.json` and
   `maps.json` with the command's own downloader (`leafpeek.tools.tables._download`) into
   `/private/tmp/claude-501/s/756149184907/scratchpad/osms-2026-12-14`, and check them with `leafpeek.tools.tables.check`.
   Changes no repository file. Done when `check` passes and `meta.json` says client build `02576aca…`, data of
   2026-12-09, `items.json` 2,451 records, `cash_shop.json` 3,147, `maps.json` 396.

2. **Rewrite the tables and pin the new counts, in one commit** (the count tests fail between the two halves, so they are
   one step).
   - `leafpeek/tables/items.json`, `leafpeek/tables/maps.json`: written by
     `PYTHONPATH=$PWD .venv/bin/leafpeek tables update --from <the folder>`; its printed changes are kept in the
     implement round (expected: items 113 added, 2 removed, 29 renamed; maps 32 added).
   - `tests/test_game_tables.py::test_the_tables_are_complete`: 5,275 to 5,386 items, 364 to 396 maps.
   - `tests/test_items.py::test_each_unknown_item_is_listed_once_until_it_is_in_the_table`: "Maps: 396", "5386 IDs".
   - Done when: a second run of the command with the same folder prints "the tables were already up to date" and
     `git diff` of the two tables is empty after it (criterion 1); `tests/test_game_tables.py`, `tests/test_items.py`,
     `tests/test_tables.py` pass. Commit message lists the counts (criterion 8).

3. **Pin the names the owner's play showed missing.** `tests/test_game_tables.py`: a new test
   `test_names_missing_before_the_refresh_are_named`: `items.shown_anywhere("Manhole Cover")` gives
   ("Manhole Cover", item with id 1092023); `items.named("Manhole Cover", among={"Equip"}).id == 1092023` (the
   description's lookup, `descriptions.py:336`); `items.identify("Codex Page", "Etc").id == 4031154`;
   `items.identify("Delicious Snow...", "Etc").id == 4031253`. Done when it passes (criterion 3), and fails on the old
   table (checked in a separate Python process that reads `git show e3794f9:leafpeek/tables/items.json` from a scratch
   copy in place of the table, never touching the committed file).

4. **Check the facts the spec says do not change** (no file changes unless one fails):
   - Scrolls: count `id // 10000 == 204` IDs and names in the old and new tables (218 and 208 both), every kind of
     "<kind> Scroll: <tier>" has the four tiers, no added or renamed name begins with a kind (criterion 4); run
     `tests/test_tier_icons.py` unchanged.
   - Gender: `tests/test_game_tables.py` gender tests unchanged (criterion 5).
   - The other tables: every name in `pictures.json` is still `items.known`; no removed or renamed ID is in
     `meowdb.json`.
   - Results recorded in the implement round.

4b. **Compare every lookup, old table against new** (criterion 9): for every whole name and every shortened form of
   4 letters and up, of both tables, `identify` in its category and `shown_anywhere`, loaded from scratch copies of the
   old and new `items.json`. List the names whose readings change in the implement round, grouped; each is one of the
   spec's Design changes or is added there. Changes no repository file.

4c. **The kept OSMS files** (criterion 10): `check` passes on the scratch folder and its sha256s equal the `about`
   blocks; the report asks the orchestrator to copy it to the main checkout's `build/osms-2026-12-09/`.

4d. **Follow-up items** for what the comparison shows the refresh makes unreadable (filed in the inbox on 2026-12-14):
   the player-shop rows whose name now belongs to several categories, and the two curly-apostrophe maps.

5. **Documentation** (`docs/game-data.md`): in "What was changed", the left-out line names the files of 2026-11-18 and
   2026-12-09 (212 Cash Shop records with no name in both); after "Names that several items share"'s first list, a
   sentence that the 218 equipment-scroll IDs have 208 names, ten Lesser names each having two IDs, and that a reading of
   one of them gives no single ID. Done when the file says so.

6. **Whole checks**: the full suite, run on the Mac with the owner's data folder present, reporting the skipped
   tests and why (criterion 6); `PYTHONPATH=$PWD .venv/bin/leafpeek check-rules leafpeek/` exits 0; `tcw validate`
   no errors (criteria 6 and 7). A timing test that fails under the other builders' load is re-run alone and both results
   reported.

## Documentation Sync

The project's agent guide (`CLAUDE.md`) declares no documentation entries, and `tcw work docs` lists none. The
documents this change touches are named in step 5 (docs/game-data.md). docs/design.md section 11 states no counts or
dates and needs no change. The capabilities ledger and taxonomy do not change (`capabilities.yaml` is empty).

## Verification

- The Manhole Cover frame of report-item-20261214-160818 is no longer in the owner's data folder, so the row and the
  description cannot be read again from pixels. Criterion 3 checks the two lookups the readers make
  (`player_shop.py:307`, `descriptions.py:336`); the comment of 2026-12-14 21:10 records that the row's lines and the
  description read right and failed only on the lookup. The owner's QA (the QA plan) confirms it in the game.
- Whether OSMS's data matches the live game cannot be checked by tests (Risks).
