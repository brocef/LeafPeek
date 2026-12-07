# Plan: ship complete tables of the game's items and maps

The steps are ordered so that `pytest` passes after each one. The riskiest part is changing the readers over to game IDs
(step 4). It comes after the tables and their lookups exist and are tested (steps 1-3).

## Step 1: build the tables, with the update tool

**Creates:**
- `leafpeek/tools/tables.py`. Its plain functions are:
  - `check(folder) -> dict`: reads `meta.json` and checks each file's sha256 and record count, and that each record has
    the fields used. A mismatch raises `ValueError`, with the file named.
  - `build(folder) -> (items_doc, maps_doc)`. It cleans names (strips spaces and line breaks at the ends), leaves out
    nameless records and counts them, takes the category from the ID's first digit (1 Equip, 2 Use, 3 Setup, 4 Etc,
    5 Cash), and sets `cash` for Cash Shop records. The sub-category is `sub_category`, or the Cash Shop record's own
    `category`.
  - `write(docs, into)`: writes each file as an `about` block followed by one JSON object per record line, sorted by ID.
    The output is deterministic.
  - `changes(old, new) -> list[str]`: the IDs added or removed, and the names changed.
- The command `leafpeek tables update [--from FOLDER]`. Without `--from`, it downloads `meta.json` and the three files
  with `urllib` into a temporary folder, then checks them, builds and writes. It prints `changes`, and never touches
  `meowdb.json`.
- `tests/osms/`, a fixture of small OSMS-shaped files (`meta.json` with matching sha256s, `items.json`,
  `cash_shop.json`, `maps.json`). It holds a nameless record, a name with a line break, a cash equipment record, a shared
  name, and a map with a trailing space.
- `tests/test_tables.py`. It checks cleaning, categories, nameless counts, a refused sha256, a refused record count, a
  refused missing field, determinism (two writes give the same bytes), and the change report.

**Changes:**
- `leafpeek/cli.py`, to register `tables`.

**Then:** run `leafpeek tables update --from` on the downloaded files of 2026-12-06
(`/private/tmp/claude-501/s/974008623165/scratchpad/osms/`). This writes:
- `leafpeek/tables/maps.json`;
- the new items file, as `leafpeek/tables/game-items.json`. It is a temporary name, so the old table keeps working until
  step 4; step 4 renames it to `items.json`.

**Done when:** `test_tables.py` passes, and so does the whole suite, which is untouched.

## Step 2: lookups in `items.py` and the new `maps.py`

**Changes `leafpeek/tables/items.py`** by adding, beside the old functions, which stay until step 4:
- `GameItem(name, category, ids, sub_category, cash)`, with `id` given only when there is one ID.
- `game_table()`.
- The index: `_index()` gives a dict of (name, category) to `GameItem`, a dict of name to categories, and per category a
  sorted list of names, searched with `bisect` for prefixes.
- `find(name, among=None)`, the `named` to come; `recognise(shown, category)`, the `identify` to come; `known(shown,
  category=None)`, which says whether the name, or a shortened name, is in the tables at all; `by_id(id)`; and
  `meowdb_url(id)`.

**Creates:**
- `leafpeek/tables/maps.py`, with `Map(id, name, street, region, town)`, `table()`, `by_id`, `titled(street, name)` and
  `meowdb_url` (the 9-digit padding rule).
- `leafpeek/tables/meowdb.json`: `{"about": {...credit, policy link...}, "items": {"<game id>": <meowdb number>}}`.
  - It is built once, by a throwaway script in the scratchpad (not committed). The script maps each of today's
    `items.json` entries through (name, category) to the new table, keeps those with exactly one ID, and adds Red Potion
    2000000 → 270. Lemon and Pet Food's double entries are both left out.
  - The about block notes that the table may be removed (owner's decision of 2026-12-06).
- `tests/test_game_tables.py`, covering spec acceptance criteria:
  - **1:** the counts equal the about block's, which holds meta.json's.
  - **2:** the allowed keys.
  - **3:** names are clean, and each category matches the ID's first digit.
  - **4:** today's 110 items through `find(name, among={category})`, the 5 shared names, and Leaf.
  - **5:** every `shown_as`, and a made-up prefix shared by two names.
  - **6:** 10,000 calls each of `find`, `recognise` and `known`, averaging under 0.1 ms.
  - **9 (data side):** `maps.titled` and `by_id`.

**Done when:** these tests pass, and so does the whole suite.

## Step 3: links

**Done in step 2:** `items.meowdb_url` and `maps.meowdb_url`.

**Tests**, in `tests/test_game_tables.py`:
- A link for each entry of `meowdb.json`.
- With the module's path pointed at a missing file (monkeypatch), every `meowdb_url` gives None, and `find` and
  `recognise` give the same answers.

**Done when:** they pass.

## Step 4: change the readers over, and retire the old table

This is the riskiest step, done in one commit-sized change. It ends when the full suite passes.

**`leafpeek/tables/items.py`:**
- `GameItem` becomes `Item`, `find` becomes `named(name, among=None)`, and `recognise` becomes `identify`.
- The old `Item`, `table`, `_matching`, `named` and `identify` go, and so do `source`, `checked` and `shown_as`.
- `game-items.json` is renamed to `items.json`, replacing the old file.
- `pictured`, `has_picture` and `nearest` are unchanged.

**Readers:**

| File | Change |
| --- | --- |
| `leafpeek/builtin/inventory.py:78` | `items.named(known, among=_categories(tab))`, with the tab passed in from where `_tab` is read. `equip`, `use`, `setup` and `etc` give that category; `cash`, `deco` and an unknown tab give None. Comment at `:37`: the game's ID. |
| `leafpeek/builtin/shop.py:164` | Own-items rows pass `among={own_tab.capitalize()}`; stock rows pass None. `_rows` takes the category. Comment at `:51`. |
| `leafpeek/builtin/descriptions.py:230` | The call to `_equipment(one)` moves before the lookup. `among={"Equip"}` when it is equipment, otherwise `{"Use", "Setup", "Etc", "Cash"}`. Comment at `:63`. |
| `leafpeek/builtin/descriptions.py:126` | `items.known(t)` instead of `items.named(t)`. The filter only asks "is this a real name", and must not drop a name of two categories. |
| `leafpeek/helpers/gains.py:63-64` | `identify` as before; the event also gets `ids=list(known.ids) if known else []`. |
| `leafpeek/engine/learning.py:60` | `identify(e.data["item"], e.data["category"]) is None` instead of `e.data["id"] is None`. |
| `leafpeek/engine/learning.py:118` | `items.named(name)`, unchanged in meaning. |
| `leafpeek/tables/seen.py:31` | `_in_table` becomes `items.known(name, category)`. `_same` stays, for seen names among themselves. |
| `leafpeek/plugins/progression_tracker/main.py:34,102-103,109,118` | `ids` holds game IDs and is saved as `game_id`; loading reads `game_id` only, so an old `id` is ignored. |

**Tests that change:**
- `tests/test_items.py`: the soundness test, the identify cases (Charm of the Undead is now 4000xxx from the table; "Charm
  of..." now names it too if it is the only Etc name starting "Charm of", which the test pins one way or the other from the
  data), the two-arrow test rebuilt on the new `Item`, and the `leafpeek items` output.
- `tests/test_inventory.py:62`, `tests/test_descriptions.py:40` and `tests/test_shop.py:45`: game IDs.
- `tests/test_learning.py` and `tests/test_state.py` where they rely on the old table.
- New tests:
  - **Criterion 10:** a Red Potion `item_gained` makes no `new_item`; a made-up name makes one, once.
  - **Criterion 11:** an old saved session loads.

**Recording tests** (`test_gain_messages`, `test_shop_recording`, descriptions and inventory recordings) must pass
unchanged apart from IDs.

**Done when:** the full suite passes, `check-rules` exits 0, and a replay of `auto-session-20261204-105026` before and
after shows the same values and events apart from the IDs. This is recorded in the implement round, with the counts
of IDs that changed and of items newly named.

## Step 5: `leafpeek items`

**Changes `leafpeek/tools/items.py`:**
- With no argument, it prints the source and its licence and credit, the client build and each file's date, the counts
  (IDs, entries, those left out, maps), the seen names the tables lack ("not in the tables: run `leafpeek tables
  update`"), and the pictures without a name.
- `--find TEXT` prints matching items (ID or IDs, category, sub-category, meowdb link) and maps (ID, street, name,
  region, meowdb link). The match is case-insensitive and looks for the text anywhere in the name.

**Tests**, in `tests/test_items.py`: criterion 9 (`--find "Red Potion"` gives both IDs with Use; `--find "Henesys"` gives
maps), and the no-argument text.

**Done when:** they pass.

## Step 6: removability check and the replay

- **Criterion 7:** run the whole suite with `meowdb.json` moved away (`mv` it to the scratchpad, run `pytest`, move it
  back). Only the link tests may fail, and they must be the ones that check links' presence. Then replay
  `auto-session-20261204-105026` with and without it, and compare the values and events, which must be identical.
- The commands and results go in the implement round.

## Documentation Sync

The project's guide (`CLAUDE.md`) names `docs/design.md` ("keep it up to date when a decision changes"), and the TCW
records. Steps:

- **D1:** `docs/design.md` section 11. Rewrite the Items paragraph and the Source paragraph's map part: OSMS as the
  source of items and maps; the meowdb link table and its removal rule; `leafpeek tables update`; credit. The EXP table
  text stays as it is.
- **D2:** `docs/design.md` 6.5 and wherever an item ID is described as meowdb's number. Find them with
  `grep -n "meowdb\|NiaDB" docs/design.md` and change them to the game's ID.
- **D3:** `docs/items.md`, rewritten: the tables are complete; what is still learned (pictures); what to do with a name
  not in the tables (run the update); naming in browsers unchanged.
- **D4:** a new `docs/game-data.md`, with the source, licence and credit line and links, the changes made, the Nexon
  notice, the meowdb link table and its status, and how to update.
- **D5:** `README.md:84` and `:98`: `leafpeek items` and the inventory's ID wording; a line of credit pointing at
  `docs/game-data.md`.
- **D6:** capability records:
  - new `game-data/items` and `game-data/maps`, and the changes declared in `capabilities.yaml`, through `tcw
    capabilities`;
  - the `fixed-game-table` taxonomy entry updated;
  - `tcw validate`.
- **D7:** file the follow-ups named in the spec's Non-goals with `tcw work new`: monster/NPC/quest/skill tables; item
  pictures from icons; shortened names in shop rows; the `descriptions.py:126` " (F)"/" (+N)" filter; male/female IDs
  from descriptions.
- **D8:** the map item (`…/2026-12-06-read-the-map-name-from-the-minimap-…`). Rewrite its request's "Open question" and
  grow-as-seen text to point at `maps.json`, `maps.titled` and this item.

## Verification (what the tests cannot check)

- **QA scenario 3**, live naming of items outside the old table, and **scenario 4**, cash equipment's tab and message
  category: these need the game, so they are left for the owner's QA.
- **Running `leafpeek tables update` against the live site:** run once by the implementer after step 1. Expected: no
  changes, unless OSMS has updated since 2026-12-06, in which case the changes are reviewed and committed with the
  tables.
