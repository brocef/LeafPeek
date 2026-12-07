# Spec: ship complete tables of the game's items and maps

Revised after spec review round 1 (2026-12-06). The review's findings are answered in the text. The changes, item by
item:
- category from the ID's first digit;
- names cleaned, and nameless records dropped;
- `named` takes categories;
- the missing callers, and an index for speed;
- no price;
- corrected counts;
- the `leafpeek items` lookup;
- the seen-names rules spelled out.

## Capability changes

- **New `game-data/items`**: "As a developer, I can look up any item in the game by its ID or by its name as the game shows
  it."
- **New `game-data/maps`**: "As a developer, I can look up any map in the game by its ID, or by its street and map name
  as the minimap shows them."
- **Changed `tools/items`**:
  - `leafpeek items` shows the tables' source, date and counts, finds items and maps by name (`--find`), and lists seen
    names the tables lack.
  - `leafpeek tables update` brings the tables up to date.
  - The meowdb wording and the "to look up" gap go.
- **Changed `helpers/gain-messages`**: the gap "Long item names … are only whole for items in the table of items" narrows
  to names that several items of one category share.
- **Changed `reading/learned-items`**: items' names are no longer learned, since the tables have them all. Pictures are
  still learned. A name the tables lack is noted as a sign that they need updating.
- **Changed `reading/shops`, `reading/item-descriptions` and `reading/inventory`**: the ID they carry is the game's own
  ID, and items are named from the complete table.
- **Changed `plugins/progression-tracker`**: the item IDs it keeps in sessions are the game's. IDs saved by earlier
  versions are not reused.

## Problem

**Today's table and its readers.**
- `leafpeek/tables/items.json` has 112 lines for 110 items; Lemon and Pet Food are each listed twice. Each was found by
  hand on meowdb.com and keyed by meowdb's own number (`items.py:15-22`, `Item(id, name, category, source, checked,
  shown_as)`).
- Items are named from it in:
  - the inventory, `inventory.py:78`: `items.named(known)`, from a picture's name;
  - shops, `shop.py:164`;
  - descriptions, `descriptions.py:126` and `:230`;
  - gain messages, through `helpers/gains.py:63`: `identify(line.item, line.category)`;
  - learning, `engine/learning.py:118`.
- `learning.py:60` treats an `item_gained` with `id` None as "not in the table".
- The progression tracker keeps the IDs in its saved sessions (`plugins/progression_tracker/main.py:34`, `:102`,
  `:118`).
- `named` and `identify` (`items.py:30`, `:41`) and `seen._in_table` (`seen.py:31`) each scan the whole table, for every
  slot and shop row of every frame.
- There is no table of maps.

**Measured on 2026-12-06** against OSMS Data Explorer's files (client build `697c569e…`; items and maps of 2026-11-24,
Cash Shop items of 2026-11-18):

- **The first digit of an item's ID is its category.** In OSMS's `items.json`, 1 is always Equipment, 2 Consumable,
  3 Setup and 4 Etc. Of `cash_shop.json`'s 3,134 records, 2,775 start with 1 (cash equipment, labelled Equipment) and 359
  with 5.
- **Some names need cleaning.** 212 Cash Shop records have no name. 19 item names have spaces or a line break at an
  end (`"Blue Dragon Horn\r\n"`, `" bel's Gloves"`), and one map name ends in a space (`"A Hill West of Henesys "`).
- **What is left.** Taking the category from the first digit, and leaving out the nameless records:
  - 5,275 item IDs make 5,149 entries of one name in one category;
  - 105 of those entries are shared by several IDs, 231 IDs in all (Megaphone has 4);
  - 10 names appear in more than one category.
- **Our 110 items are all there under the same name.**
  - 5 of them share a name with another ID in their category: Red Potion, Blue Potion, Lemon, Pet Food and Return Scroll
    - Nearest Town.
  - Leaf is also the name of a cash equipment item (4000011 Etc, 1017057).
  - All 103 names in `pictures.json` are present.
- **Shortened names stay unique.** Each of the 7 shortened names in our table (`shown_as`) begins exactly one name of its
  category.
- **Icons cannot give fingerprints yet.** OSMS icons match the game's slot pictures for about 98% of their solid pixels,
  but they differ in size and say nothing of their place in the slot.

## Goals

1. **Complete tables** in `leafpeek/tables/`, made from OSMS's `items.json`, `cash_shop.json` and `maps.json`, keyed by
   the game's own IDs, holding only facts:
   - **Items**: ID, name, category and sub-category.
     - The category comes from the ID's first digit: 1 Equip, 2 Use, 3 Setup, 4 Etc, 5 Cash. These are the names the
       inventory's tabs and the gain messages use.
     - The sub-category is OSMS's `sub_category`, or for a Cash Shop record its own `category` (Pet, Coupon…).
     - A `cash` flag marks the Cash Shop's records.
   - **Maps**: ID, name, street name, region and whether it is a town.
   - **Cleaning**: names and street names lose spaces and line breaks at their ends. Records with no name are left out,
     and their number is recorded.
2. **Each table records where it came from**: the source, its URL, the licence and its credit line, the client build, and
   each file's sha256, record count and date, as `meta.json` gives them.
3. **Lookups by name, with an index.**
   - The index is built once and keyed by (name, category). Shortened names are found from a sorted list of names, so no
     lookup scans the table.
   - A name shared by several IDs in one category still names the item. Its `id` is given only when one ID has it;
     otherwise `id` is None and `ids` lists them all.
   - `named(name, among=None)` takes the categories the reader knows, and gives None only when the name is in more than
     one of them.
   - `identify` names a shortened name ("Horny Mushroo...") only when exactly one name in its category begins with it.
     This replaces today's rule, which matched only the shortened forms listed by hand (`shown_as`, `items.py:30`).
4. **Readers pass the categories they know**:
   - the inventory, its chosen tab (`equip`, `use`, `setup`, `etc` → that category; `cash` and `deco` → no limit);
   - a shop's own-items rows, the shop's own tab; its stock rows, no limit;
   - descriptions, Equip when the description shows equipment's stats, a gender or an improvement; otherwise no limit,
     since `_equipment` also gives None when equipment's stats cannot be read (corrected at implement);
   - gain messages, the message's category, as now.
5. **A separate, removable meowdb link table**, `leafpeek/tables/meowdb.json`:
   - It pairs game item IDs with meowdb's numbers, starting with today's 110 items, each moved to the game ID of its name
     and category. Of the 5 shared names, Red Potion (meowdb 270) is known to be 2000000: the research saved its page,
     which names that ID. The other 4 are left out, since telling which ID their page means would need meowdb's pages.
   - `items.meowdb_url(id)` gives the item's page, or None.
   - `maps.meowdb_url(id)` gives `https://meowdb.com/msclassic/maps/<ID padded to 9 digits>`, a rule that needs no table.
   - Nothing else in LeafPeek reads it.
6. **`leafpeek tables update [--from FOLDER]`**:
   - It fetches OSMS's `meta.json` and the three files, or reads them from a folder.
   - It refuses a file whose sha256 or record count differs from `meta.json`'s, or that lacks a field the tables need.
   - It writes the tables, sorted by ID, and prints the IDs added or removed and the names changed.
   - It runs only when a developer runs it, and leaves `meowdb.json` alone.
7. **`leafpeek items`**:
   - With no argument, it prints the tables' source, date and counts, the seen names the tables lack ("not in the
     tables: run `leafpeek tables update`"), and the pictures without a name.
   - `--find TEXT` prints the items and maps whose names contain the text, with ID, category or street, and meowdb link.
8. **Seen names.**
   - `SeenItems.add` and `waiting` ask the index whether a name is in the tables, with the category when known, as they
     ask the old table today.
   - `learning.gained` asks `identify(item, category) is None` instead of `id is None`, so a shared name such as Red
     Potion is not taken for an unknown one.
   - The `new_item` event stays, for a name or picture the tables lack.
9. **IDs everywhere are the game's.**
   - Shops, descriptions, the inventory and `item_gained` carry `Item.id`. `item_gained` gains `ids`.
   - The comments on those `id` fields (`shop.py:51`, `inventory.py:37`, `descriptions.py:63`) say so.
   - The progression tracker saves IDs under a new key, `game_id`, and ignores the old `id` when loading a session saved
     before.
10. **Credit and notices.**
    - A new `docs/game-data.md` gives the source, the licence and credit line with links, the changes made (cleaning,
      fields left out, categories from IDs), and that the game's names are (c) Nexon and covered by no licence here.
    - meowdb is credited where its links are given.
    - Design section 11, `docs/items.md` and the README are updated to match.

## Non-goals

- **Reading map names from the minimap**: the next item, which this one unblocks.
- **Tables of monsters, NPCs, quests and skills**: a follow-up, to be filed. The update command can take more files
  later.
- **Recognising every item's picture from OSMS's icons**: a follow-up, to be filed. The icons are not exact (see above).
- **Prices**: OSMS's `price` is an NPC's buying price for items, and is in another currency or missing for Cash Shop
  items. No reader needs it.
- **Naming shortened names in shop rows.** Today `shop.py:164` uses `named`, so a shortened row stays unnamed; that is
  unchanged. A follow-up is to be filed.
- **A bug that exists today**: `descriptions.py:126` filters readings with `named(t)` on the whole text, including any
  " (F)" or " (+N)". It is unchanged here; a follow-up is to be filed.
- **Telling male and female versions apart** by a description's "(M)" or "(F)".
- **Fetching meowdb pages** to fill the link table beyond today's items. That waits for NiaDB's answer.

## Design

**Files.**
- `leafpeek/tables/items.json` (replacing today's), `maps.json` and `meowdb.json`.
- The items and maps files each have an `about` block, then their records as one JSON object per line, sorted by ID.
- `pictures.json` and `item-pictures/` are unchanged, since they are keyed by fingerprint and name.

**`leafpeek/tables/items.py`.**
- `Item(name, category, ids, sub_category, cash)`: one per name and category, with `id` as above.
- `table()`, an index built once (`_by_name`, and a sorted list for prefixes), `named(name, among=None)`,
  `identify(shown, category)`, `by_id(id)` and `meowdb_url(id)`.
- `pictured`, `has_picture` and `nearest` are unchanged.

**`leafpeek/tables/maps.py`.**
- `Map(id, name, street, region, town)`.
- `table()`, `by_id`, `titled(street, name)` (every map with that title, since some repeat) and `meowdb_url`.

**`leafpeek/tools/tables.py`.**
- The update command. Its parsing and cleaning are plain functions, tested on a small fixture of OSMS-shaped files in
  `tests/`, so no test touches the network.

**Callers.** `inventory.py:78`, `shop.py:164`, `descriptions.py:126,230`, `gains.py:63`, `learning.py:60,99,118`,
`seen.py`, `tools/items.py` and the progression tracker change as goals 4, 8 and 9 say.

**Tests that change with it.**
- These hold meowdb numbers or the old fields, and get game IDs: `test_items.py` (`:20-49`), `test_inventory.py:62`,
  `test_descriptions.py:40` and `test_shop.py:45`.
- `test_learning.py` and `test_state.py` change where they use the old table.

## Acceptance criteria

1. **Complete.**
   - `items.json` holds one record for each named ID in OSMS's `items.json` and `cash_shop.json`: 5,275 on this data.
     Its `about` block records the 212 left out for having no name.
   - `maps.json` holds all 364 maps.
   - A test checks that the records plus those left out equal `meta.json`'s record counts, kept in the `about` block.
2. **Only facts.** A test checks each record's keys against the allowed lists in goal 1: no description, stats, price,
   image or URL.
3. **Clean.** No name or street name has a space or line break at either end. Every ID's category matches its first
   digit.
4. **Today's items still name, through `named` itself.** For each of today's 110 items, `named(name, among={category})`
   gives the same name and category. Its `id` is the game ID OSMS gives, or None with `ids` listing both, for the 5
   shared names. `named("Leaf", among={"Etc"})` gives 4000011.
5. **Shortened names.** Every `shown_as` in today's table still identifies its item. A made-up shortened name that two
   items of one category begin with gives None.
6. **Speed.** `named`, `identify` and `SeenItems.add` each take under 0.1 ms per call on the full table, averaged over
   10,000 calls in a test. *(Assumption: the bound was chosen so that 40 slots and rows a frame cost under 4 ms.)*
7. **Removable links.** With `meowdb.json` removed, every test except the link tests passes, and a replay of
   `auto-session-20261204-105026` gives the same values and events as with it. With it, `meowdb_url` gives a page for
   each item it lists. A map's link follows the padding rule. Whether each page exists is not checked: the research found
   362 of the 364 maps on meowdb, without naming the other two.
8. **Update command.**
   - On the fixture, `tables update --from` writes the tables, refuses a file whose sha256 or record count is wrong or
     that lacks a field, and prints added, removed and renamed IDs.
   - Run on the downloaded files of 2026-12-06, it writes the committed tables. Run twice, it writes them byte for byte
     the same.
9. **`leafpeek items --find "Red Potion"`** prints both IDs, with category Use. `--find "Henesys"` prints the maps with
   Henesys in their name or street.
10. **Seen names.**
    - A Red Potion gain message does not make a `new_item` event.
    - A made-up name does, once.
    - `leafpeek items` lists the made-up name under "not in the tables".
11. **Progression tracker.** A session saved with the old `id` loads without error, and its items keep their counts with
    no ID.
12. **Notices.** `docs/game-data.md` exists with the credit line, the licence link, the changes made and the Nexon
    notice. Design section 11, `docs/items.md` and `leafpeek items`' text no longer describe a table grown by hand.
13. **No regressions.** `pytest` passes, including the recording tests of gain messages, shops, descriptions and the
    inventory. `check-rules` exits 0, and `tcw validate` gives no errors.

## Risks

- **Shared names give no single ID** where today's table gave meowdb's number, as with Red Potion. Programs get `ids`
  instead. Accepted: a wrong ID is worse.
- **Which tab cash equipment is in, and which category its gain message shows, is not confirmed in the game.**
  - Assumed: Equip, like every ID starting with 1.
  - The inventory's `cash` and `deco` tabs are read with no category limit, so a wrong assumption there costs nothing.
  - In gain messages, a cash equipment item shown as "(Cash)" would not be found under Equip. It would be left unnamed,
    never named wrongly.
  - To be checked at QA.
- **More names to match.** A misread letter can now land on a real item. Readers already need every glyph certain, and
  the recording tests check it.
- **OSMS includes items and maps that never appear in play**: data extracted from the client, and the Event and Dev
  regions. Harmless for lookups.
- **OSMS may change shape or disappear.** The tables are a dated copy in the repository, and the update command refuses
  files it does not understand.
- **The names are Nexon's.** The notice says so.
