# Implement round 2

Answers `review/round-1.md` (rejected): findings 1 to 6.

## What was done

1. **Criterion 6.** `tests/test_game_tables.py::test_lookups_are_quick` now also times `SeenItems.add`.
2. **Goal 10.** `leafpeek items --find` prints a credit line for meowdb.com (NiaDB, with its reuse page) and OSMS Data
   Explorer under its results (`leafpeek/tools/items.py`, `MEOWDB_CREDIT`). Its test checks for it.
3. **Merged entries.** In `items.py`:
   - `Item.cash` is true when any of the name's IDs is a Cash Shop item;
   - `sub_category` is documented as the first ID's.
   The test is `test_a_name_is_a_cash_item_when_any_of_its_ids_is` (Red Headband).
4. **Tab limits pinned.** Each of these tests uses Leaf, which is both an Etc item and a cash hat:
   - `test_shop.py::test_the_players_rows_are_named_within_the_chosen_tab`: own rows with the Etc tab give 4000011; stock
     rows give None.
   - `test_inventory.py::test_a_name_of_two_categories_is_named_within_the_chosen_tab`: no tab gives None; the Etc tab
     gives 4000011.
   - `test_learning.py::test_a_learned_picture_is_named_within_the_inventory_s_tab`: the Etc tab gives 4000011; the
     cash tab gives None.
   - `test_shop.py::test_items_prices_and_mesos_are_read` now states its game IDs: None for Red Potion, 2022000 and
     4010001.
5. **Capability records.** `reading/shops`, `reading/inventory` and `reading/item-descriptions` say when the game ID is
   none.
6. **Update tool** (`leafpeek/tools/tables.py`):
   - `write` writes both files as `.new` beside their places, and moves them in only once both are written. On an
     error it removes what it wrote.
   - `check` checks each used field's type (`NEEDED` now maps field to type), and that each record is an object.
   - Tests: `test_a_field_of_another_type_is_refused` and `test_neither_table_changes_when_one_cannot_be_written`.

Each new test was seen to fail with its fix removed. I took out all six fixes at once, and seven tests failed: the two
update-tool tests, the cash test, the `--find` credit test, and the three tab tests. I then put the fixes back.

**Filed** for the finding that needs a separate change:
`leafpeek.work/2026-12-06-accept-only-the-game-s-item-categories-in-item-gain-messages`.

## Test results (run just now)

- `.venv/bin/pytest -q`: `916 passed, 4 skipped`.
- `.venv/bin/leafpeek check-rules leafpeek/`: no forbidden names. `tcw validate`: 0 errors.

## What the plan or spec got wrong

- **The spec did not say how merged entries take `cash` and `sub_category`.** Settled as above.
- **The plan's step 1 wrote the tables in place**, and checked only that fields exist. It did not foresee a failed
  second write or a changed field type.

## Records changed

- `reading/shops`, `reading/inventory` and `reading/item-descriptions` descriptions.
