# Implement round 1

## What was done, step by step

1. **The update tool** (`leafpeek/tools/tables.py`, registered in `leafpeek/cli.py`).
   - `check`, `build`, `text`/`write`, `changes` and `update`, as planned.
   - The fixture is `tests/osms/`; the tests are `tests/test_tables.py` (7 tests).
   - Run on the downloaded files of 2026-12-06, it wrote `maps.json` (364 maps) and the new item table (5,275 IDs; 212
     nameless Cash Shop records left out).
2. **Lookups** (`leafpeek/tables/items.py`), built once into an index: by (name, category), by name, by ID, and a sorted
   list of names per category for shortened names.
   - Added: `in_tab`, `by_id`, `known` and `meowdb_url`.
   - New module `leafpeek/tables/maps.py`.
   - `leafpeek/tables/meowdb.json`: 106 links. These are today's 110 items, less the 5 shared names, plus Red Potion →
     2000000, whose saved meowdb page names that ID. Lemon and Pet Food had two entries each.
   - Tests: `tests/test_game_tables.py`, and `tests/items_seen_before.json` (the old table's 110 names, categories and
     shortened forms, without meowdb's numbers).
3. **Links**: `items.meowdb_url` and `maps.meowdb_url`. A test with the link file missing checks that only the links go.
4. **Readers changed over, and the old table retired.**
   - The new `Item` replaced the old one. `items.json` was replaced, and `source`, `checked` and `shown_as` are gone.
   - Readers: `inventory.py` (tab → categories), `shop.py` (own tab), `descriptions.py` (the filter uses `known`; the
     lookup is limited to Equip when equipment shows), `gains.py` (adds `ids`), `learning.py` (`gained` uses
     `identify`; slots named from learned pictures use the tab), `seen.py` (`known`).
   - The progression tracker saves `game_id` and ignores an old `id`.
   - Tests changed: `test_items.py`, `test_inventory.py:62`, `test_descriptions.py:40`, `test_gains.py:82,96`,
     `test_progression_tracker.py`, `test_learning.py`.
   - New tests: an old session loads (`test_progression_tracker.py`); a shared name is not new
     (`test_learning.py`).
5. **`leafpeek items`** (`leafpeek/tools/items.py`): a summary of source, credit, build, files and counts; `--find`; and
   "not in the tables".
6. **Removability and the replay**: see Verification.

Every new test was seen to fail before it passed: by breaking the code it checks (cleaning, sha256 and field checks,
category filtering, the prefix rule, the session loader, and both guards on new items), then restoring it.

## Documentation Sync

`CLAUDE.md` asks that `docs/design.md` be kept up to date, and that TCW's records be kept true.

- **D1/D2, design section 11:** rewritten for OSMS, the update command, shared names and the removable link table. Also
  changed: 16.1's closing lesson, open questions 1 and 8, and the maps line. The EXP-table text is unchanged.
- **D3:** `docs/items.md`, rewritten: names come from the tables; pictures are still learned. The old "Looking items
  up" process is removed.
- **D4:** a new `docs/game-data.md` with the credit line, licence, the changes made, the Nexon notice, shared names,
  the link table and how to update.
- **D5:** `README.md`: the items line, now with credit, and the inventory's ID wording.
- **D6, capabilities and taxonomy:**
  - new `game-data/items` and `game-data/maps` (Supported);
  - `tools/items` renamed and set Supported, with its gap removed;
  - gaps changed: `helpers/gain-messages` and `plugins/progression-tracker`;
  - descriptions changed: `reading/learned-items` (also renamed), `reading/shops`, `reading/inventory` and
    `reading/item-descriptions`;
  - the taxonomy's `fixed-game-table` description updated.
- **D7, follow-ups filed:**
  - `2026-12-06-add-tables-of-the-game-s-monsters-npcs-quests-and-skills-from-osms-data-explorer`
  - `2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons`
  - `2026-12-06-name-shortened-item-names-in-shop-rows`
  - `2026-12-06-keep-descriptions-check-of-real-names-working-for-gendered-and-improved-items`
  - `2026-12-06-tell-the-male-and-female-versions-of-an-item-apart-from-a-description-s-m-or-f`
- **D8:** the map-name item's request now points at `maps.json` and this item.
- **Two items at qa that this change affects** were each given a comment, for the owner's verdict:
  `2026-12-03-name-the-items-that-dropped-with-meowdb-s-numbers` and
  `2026-12-04-learn-new-items-by-themselves-and-note-each-one-once`.

## Test results (commands run just now)

- `.venv/bin/pytest -q` with every change in place, but `meowdb.json` moved away: `2 failed, 908 passed, 4 skipped`.
  The two failures are the tests that check links are present:
  - `test_game_tables.py::test_meowdb_links_come_only_from_their_own_table`
  - `test_items.py::test_items_and_maps_are_found_by_part_of_their_name`
- With the file back: `.venv/bin/pytest -q tests/test_items.py tests/test_game_tables.py tests/test_tables.py` gave
  `143 passed`.
- The full suite run before the descriptions fix showed 6 failures. All six were the expected ID changes, plus
  descriptions' category rule (see below); they pass now (`tests/test_descriptions.py tests/test_gains.py
  tests/test_inventory.py`: 66 passed).
- `leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

## Verification

- **Replay of `auto-session-20261204-105026`**, old code (HEAD, in a throwaway worktree) against new, with
  `scratchpad/replay/run.py`. It writes every event and each frame's shop, inventory and descriptions values.
  - Ignoring item IDs, all 955 frames are identical.
  - Events other than `new_item` are identical.
  - The 8 `new_item` events of before (Blue Hawkeye, Dagger Attack Scroll: Greater, Item Megaphone, Megaphone, Black
    Green-Lined Shoes, Emerald Earrings, Dark Cleave, Black Justice Cape) are gone, since the tables know them.
  - Named but given no ID: before, 14 names; after, 10. Black Kitty, Blue Hawkeye and others gained IDs. Red Potion,
    Blue Potion and Return Scroll - Nearest Town lost theirs, since their names are shared.
- **Removability (criterion 7):** the replay without `meowdb.json` and with it give byte-identical output.
- **Live source (criterion 8):** `tables.update(None, <empty folder>)` downloaded OSMS's current files. Its output
  matches the committed `items.json` and `maps.json` byte for byte.

## What the plan or spec got wrong

- **Spec goal 4, descriptions.** The spec said a description without equipment is looked up among every category but
  Equip. But `_equipment` also gives None when a piece of equipment's stats cannot be read, and its gender and +N still
  show. The rule is now: Equip when equipment, a gender or an improvement shows; otherwise no limit. A shared name then
  gets no ID rather than a wrong one. The spec was corrected, and so was criterion 4's Leaf case.
- **Spec goal 3 claimed `identify` kept "today's rule".** Today's rule matched only hand-listed shortened forms
  (`shown_as`). The prefix rule is new. The spec was corrected before planning, and `test_items.py` now pins `"Charm
  of..."` (unique in Etc) and `"Ch..."` (not unique).
- **Spec criterion 7 originally named two maps without meowdb pages**, which the research had not named. It was
  corrected before planning.
- **The plan kept old and new lookups side by side in steps 2-3**, with `find` and `recognise` as temporary names.
  That was done, then renamed in step 4 as planned.

## Rejections answered

None: this is the first round.

## Autonomous decisions

None needed: the owner's decisions are recorded in the item's comments. The spec review's findings and how each was
taken are in the comment of 2026-12-07T01:15:01Z.
