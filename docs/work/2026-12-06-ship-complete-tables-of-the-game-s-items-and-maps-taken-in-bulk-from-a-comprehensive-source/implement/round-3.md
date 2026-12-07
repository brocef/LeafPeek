# Implement round 3

Answers `review/round-2.md` (rejected): findings 1 to 3.

1. **Duplicate test.** The second copy of `test_the_players_rows_are_named_within_the_chosen_tab` was removed from
   `tests/test_shop.py`. The `shop_module` import was moved into order.
2. **Partial `.new` files.** `tables.write` now names both `.new` files first, writes both, then moves both in. A
   `finally` removes any `.new` file still there, whether written whole, in part, or not at all.
   - The test's failing write now writes part of a file before raising.
   - With the clean-up removed, the test fails (1 failed, 8 passed); with it, it passes.
   - What is still possible: if the operating system fails to rename the second file just after the first was renamed,
     the tables could differ. Accepted as very unlikely: both renames are in one folder.
3. **Capability records.** The descriptions of `reading/shops`, `reading/inventory` and `reading/item-descriptions`
   now say exactly when the game ID is none.

## Test results (run just now)

- `.venv/bin/pytest -q`: `916 passed, 4 skipped`.
- `check-rules`: no forbidden names. `tcw validate`: 0 errors. No `.new` file is left in `leafpeek/tables/`.

## What the plan or spec got wrong

Nothing new. The duplicate test was an editing slip in round 2: the replacement's anchor text appeared twice.
