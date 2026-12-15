# Spec: bring the item and map tables up to OSMS's current files

## Capability changes

None in the ledger. `leafpeek.capabilities/game-data/items` and `leafpeek.capabilities/game-data/maps` already say that
any item or map can be looked up from tables that come complete from OSMS Data Explorer; this change makes the tables
current, and adds or changes no capability. No taxonomy term changes.

## Problem

The tables (`leafpeek/tables/items.json`, `maps.json`) were written by `leafpeek tables update` from OSMS's files of
client build `697c569e…`: `items.json` of 2026-11-24 (2,353 records), `cash_shop.json` of 2026-11-18 (3,134, of which 212
have no name), `maps.json` of 2026-11-24 (364). Their `about` blocks record this. OSMS now publishes build `02576aca…`,
data of 2026-12-09: `items.json` 2,451 records, `cash_shop.json` 3,147, `maps.json` 396 (downloaded and checked against
`meta.json` on 2026-12-14).

Names the game shows today are therefore missing. Evidence:
- the owner's report report-item-20261214-160818: a player shop's row "Manhole Cover" read whole, but
  `items.shown_anywhere` (`leafpeek/tables/items.py:111`, called at `leafpeek/builtin/player_shop.py:307`) found no such
  name, so the row was None; the description's `items.named(..., among={"Equip"})` (`leafpeek/builtin/descriptions.py:336`)
  likewise gave no ID. OSMS's current file has it: 1092023, Shield. (The report's folder is no longer in the data
  folder, so the frame itself cannot be read again; the comment of 2026-12-14 21:10 records that both lines read right.)
- the owner's debug folder holds `item_not_in_table` records of 2026-12-14 for the gain messages "Codex Page" and
  "Delicious Snow..." (15:46 to 17:04); both are in OSMS's current file (4031154 Codex Page, 4031253 Delicious Snowball).

The scroll-price item needs the same current OSMS files for its own table.

**The open question, "208 to 218 scrolls".** Settled by counting, on the old table, the new one and OSMS's file: both
the old and the new tables hold **218 equipment-scroll IDs** (`id // 10000 == 204`) **under 208 names**. Ten names of
the Lesser tier are each shared by two IDs (Earring Crit. Damage, Earring Evasion, Topwear DEF, Overall Armor
STR/DEX/INT/LUK, Bottomwear DEF, Gloves Attack, Gloves Magic Attack; for example "Topwear DEF Scroll: Lesser" is 2040400
and 2040412). So the request's "208 then, 218 now, two of which share a name" compared names with IDs: nothing about
scrolls changes in this refresh, and ten names, not one, are shared.

## Goals

1. The two tables are exactly what `leafpeek tables update --from <folder>` writes from OSMS's files of 2026-12-09,
   checked against `meta.json` by the command's own check (`leafpeek/tools/tables.py:43`).
2. Every name added is named wherever LeafPeek reads items and maps; "Manhole Cover" names its row and the description.
3. Every test that pins a fact of the tables still passes, or is changed to the new fact with the reason written in this
   item's implement round.
4. The downloaded OSMS files are kept outside the repository for the scroll-price item.

## Non-goals

- The scroll-price item's equipment table (`equipment.json`) and any change to `leafpeek/tools/tables.py`.
- Any change to how names are looked up (`leafpeek/tables/items.py`), or to the player-shop reader (another builder is
  changing `leafpeek/builtin/player_shop.py`).
- `meowdb.json`, `pictures.json`, `item-pictures` and the tier icons, which are not made from OSMS. (Checked: every name
  in `pictures.json` is still in the new table, and none of the removed or renamed IDs is in `meowdb.json`.)
- The Windows check of the 45 dropped scroll rows (its own item).

## Design

Run `leafpeek tables update --from <folder>` on OSMS's four files (`meta.json`, `items.json`, `cash_shop.json`,
`maps.json`) downloaded on 2026-12-14 to a folder outside the repository. The command checks each file's sha256 and
record count against `meta.json`, rewrites both tables, and prints the changes.

What it prints (kept in the implement round): **items: 113 added, 2 removed, 29 renamed; maps: 32 added, none removed or
renamed.** Notable:
- Removed 1017144 Blazing Eyes and 1017145 Frozen Eye; the same names are added as 1027096 and 1027097 (OSMS moved
  them).
- Renamed: the 29 renames are 23 Setup letters (3991001-3991023, OSMS's letters now run Red "B" to Red "Z" and Green
  "A" to "Z", with 3991024-3991051 added), School Uniform with Hoody Jumper (1057115, 1057196) to School Hoodie Uniform
  and School Hoodie Uniform Skirt, Seraphim Suit (1057212) to Seraphim Dress, Silver / Black Stealer Pants to Silver
  Black Stealer Pants, White Jeans (1067187) to Two-Tone White Jeans, Christmas wreath to Maplemas Wreath.
- Names now shared by more IDs: "Rudolph's Red Nose" (Equip, 1017009 and the new 1017146) and "Snowman" (Cash, 5000024
  and the new 5010010) now give no single ID, by the existing rule. "School Uniform with Hoody Jumper", "Seraphim Suit"
  and "White Jeans" stop being shared, so the remaining one (Seraphim Suit 1057121, White Jeans 1067027) now gives an ID.
- New names that share a beginning with old ones in the same category make a few shortened readings stop naming an item,
  by the existing rule (docs/game-data.md: a shortened name names an item only when exactly one name begins with it):
  for example "Silver Black Stealer..." is now Silver Black Stealer or its Pants, and "Rudolph's H..." Rudolph's Hat or
  Rudolph's Horn, so both give None (checked); "Snowman Ca..." names the new Snowman Cape alone. This is the rule
  working, not a defect.
- Scrolls: none added, removed or renamed. All 52 kinds of "<kind> Scroll: <tier>" still have all four tiers, and no new
  name begins with a kind, so `_by_tier` (`leafpeek/tables/items.py:146`) decides as before.
- Gender: the eleven male/female names are unchanged, and the digit rule's test still holds (no new item with
  thousands digit 0 or 1 is anything but the game's own top, bottom or overall).

The two count tests change to the new counts: `tests/test_game_tables.py:32` (5,275 to 5,386 items, which is 2,451 + 3,147
- 212 with no name) and `:34` (364 to 396 maps), and `tests/test_items.py:54` (the same two numbers as `leafpeek items`
prints them). A new test in `tests/test_game_tables.py` pins the names the owner's play showed missing: "Manhole Cover"
through `shown_anywhere` and through `named(..., among={"Equip"})` (1092023), and "Codex Page" and "Delicious Snow..."
through `identify(..., "Etc")`.

docs/game-data.md: the line on names left out gains the new files' date (212 Cash Shop records still have no name), and
the scroll count is stated (218 IDs under 208 names, ten Lesser names shared by two IDs) so the question does not come
back.

The OSMS folder is kept at `/private/tmp/claude-501/s/756149184907/scratchpad/osms-2026-12-14` (the run's scratch
folder; the owner's data folder is read-only to builders). It may not last: the tables' `about` blocks record every
file's sha256, so a fresh download is the same set of files exactly when `leafpeek.tools.tables.check` passes and its
sha256s equal those in `items.json`'s and `maps.json`'s `about`. If OSMS has moved on by then, the scroll-price item
refreshes both tables again first.

## Acceptance criteria

1. `items.json`'s `about` names client build `02576acaad3c1500e01ac72bb0418b0f2f822b36`, `items.json` sha256
   `d4c60f2b…`, 2,451 records, 2026-12-09, `cash_shop.json` sha256 `f0460a48…`, 3,147 records, 212 left out;
   `maps.json`'s names sha256 `596e1953…`, 396 records. Running `leafpeek tables update --from <the folder>` again prints
   "the tables were already up to date" and leaves both files byte for byte the same.
2. The table holds 5,386 items and 396 maps (`tests/test_game_tables.py::test_the_tables_are_complete`,
   `tests/test_items.py`).
3. `items.shown_anywhere("Manhole Cover")` is ("Manhole Cover", the item 1092023) and
   `items.named("Manhole Cover", among={"Equip"}).id == 1092023`; `items.identify("Codex Page", "Etc").id == 4031154`
   and `items.identify("Delicious Snow...", "Etc").id == 4031253` (a new test).
4. 218 equipment-scroll IDs under 208 names, unchanged from the old table; every kind has four tiers;
   `tests/test_tier_icons.py` passes unchanged (its criteria 4 and 5 included).
5. `tests/test_game_tables.py`'s gender tests pass unchanged (eleven pairs; only the game's own tops, bottoms and
   overalls have digit 0 or 1).
6. No test's expectation changes other than the counts in criterion 2; every test on recorded frames passes.
7. The full suite passes; `leafpeek check-rules leafpeek/` exits 0; `tcw validate` has no errors.
8. The commit that changes the tables lists in its message: items 113 added, 2 removed, 29 renamed; maps 32 added.

## Risks

- **A shortened reading that named an item may now give None** (new names sharing a beginning). Nothing pinned in the
  tests changes, and the rule is the documented one; a reading seen in play that stops naming an item is the rule, not a
  defect.
- **Renamed letters (3991001-3991023).** A program that stored a letter by name before the refresh sees a different
  letter for the same ID. LeafPeek stores Market Analyzer rows by name and ID as read; no stored data is rewritten.
- **OSMS's data may differ from the live game**; `leafpeek tables update` follows OSMS (design section 11).
- **The kept OSMS folder is in a scratch folder** that can be cleared; the sha256s in the tables let a fresh download be
  checked against it.
