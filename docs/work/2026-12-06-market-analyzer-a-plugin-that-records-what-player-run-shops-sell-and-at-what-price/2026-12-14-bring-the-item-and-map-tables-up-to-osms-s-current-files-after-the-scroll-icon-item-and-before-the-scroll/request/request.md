# Bring the item and map tables up to OSMS's current files

`leafpeek/tables/items.json` and `leafpeek/tables/maps.json` were made from OSMS Data Explorer's files when they held 2,353
item records; OSMS's `items.json` of 2026-12-09 holds 2,451 (208 equipment scrolls then, 218 now, two of which share a
name). The scroll-price item (2026-12-14-market-analyzer-prices-a-scrolled-item-...) needs the newer file for its
equipment-and-scrolls table, and that table must come from the same OSMS files as the item table. Until now the refresh
was step 1 of that item's plan; it is its own item so that what it changes in naming is checked on its own.

What it asks for:

- Run `.venv/bin/leafpeek tables update`, which rewrites both tables and prints the IDs added and removed and the names
  changed. Keep the downloaded OSMS folder's files (out of the repository) so the scroll-price item builds its table
  `--from` the same files.
- Read the printed changes and run the whole suite. A test that fails because a new name now shares a beginning with
  another (cut-short names, `items.identify`, `items.shown_anywhere`) is a real change in what is named: change the test's
  expectation only when the new answer is what docs/game-data.md's rule says, and otherwise report it on this item.
- Re-run the scroll-icon item's checks on the new table (`tests/test_tier_icons.py`): its criterion 4 (a newly named row reaches the Market Analyzer) and its criterion 5 (`shown_anywhere` with an icon,
  including two candidates sharing a tier). Its criterion 3 (the 45 Windows rows) became a separate Windows item
  (2026-12-14-windows-check-the-tier-icon-reading-on-the-45-dropped-windows-scroll-rows-...), which this item does not wait for. A new scroll that shares a kind's beginning without being one of the four
  tiers, or two scrolls sharing a name, make that kind's cut-short rows fall back to None until checked.
- The commit message lists the counts added, removed and renamed.

Order (Risks): this item lands after the scroll-icon item (branch `scroll-icon`, which names cut-short scroll rows by
their icon and was measured on today's tables), and before step 2 of the scroll-price item, which is blocked by this one.

Origin: split out of the scroll-price item's plan by the orchestrator after its review round of 2026-12-14.
