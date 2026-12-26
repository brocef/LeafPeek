# Plan: LeafPeek holds and uses nothing of NiaDB's

## Steps

1. **Links to OSMS.** First the tests: `tests/test_game_tables.py` (an address for each kind of item, for a map, None for an unknown ID) and
   `tests/test_items.py` (what `--find` prints). Then `leafpeek/tables/items.py`, `leafpeek/tables/maps.py` and `leafpeek/tools/items.py`.
   Proof: both test files pass.
2. **The numbers go.** First the guard in `tests/test_game_tables.py`, seen to fail on today's files. Then delete `leafpeek/tables/meowdb.json`, and change
   `leafpeek/tables/__init__.py`, `leafpeek/tools/tables.py`, `leafpeek/plugins/progression_tracker/main.py` (a comment only), `tools/build_reader.py`,
   `tests/test_build_reader.py`, `tests/test_progression_tracker.py` and the note in `tests/items_seen_before.json`.
   Proof: these tests pass, and `tests/test_reader_in_browser.py` runs and passes.
3. **Comments on unfinished work items** that planned to use the data (`tcw work comment`).

## Documentation Sync

- `docs/design.md` (Design-Decision): sections 6.5, 11, 15, open questions 1 and 8, and a dated line in the review history.
- `docs/game-data.md` (Game-Tables): the file and its section go; a table of sources comes in.
- `docs/browser-reader.md`: what is left out of the reader's files.
- `docs/release-notes/upcoming/<folder>.md` (User-Visible): the links of `--find`, and the two functions for plugin authors.
- `README.md` (Public-CLI-API): the line of `leafpeek items --find`.

## Verification

- `git grep` as in criterion 1.
- `leafpeek check-rules leafpeek/` and `tcw validate`.
- By hand: a link from `--find` opens the item on OSMS's site. No test opens it, since tests cannot reach the internet.
