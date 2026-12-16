# Check the tier-icon reading on the Windows recordings

## What changes

Tests and fixtures only; no product code. The scroll-icon item names a shortened equipment scroll row by its tier icon. This
item checks that on the Windows recordings it was measured on, and commits real Windows rows of the two sold icons that were
pinned only as values.

- `tests/fixtures/windows/tier-icons/dropped-rows.json`: the 45 rows the Windows measurement found dropped (recording, folder,
  frame, row, shown text, sold, fingerprint, expected name, price). No pixels.
- Three crops cut at `player_shop.ROW_PLACE` from report-item-20261214-081847: row 1 (the 450,000 "Overall Armor DEX
  Scroll:..."), row 3 (a sold Lesser) and row 4 (a sold Greater). Each holds only the row's picture, name and price.
- Tests in `tests/test_tier_icons.py`.

## Acceptance criteria

1. The list holds the spec's measured 45 rows: 9 recordings, the same 8 shortened names and counts, each with one of the eight
   known icons (for sale or sold) matching its expected tier.
2. Each listed row, read from its frame with the `windows` font set, has its expected name, price and sold state; its icon has
   the listed fingerprint, and its shown text alone names nothing. Skipped where the recording is not on the computer.
3. The three crops read, with the `windows` font set, as "Overall Armor DEX Scroll: Intermediate" (1 for 450,000), "Overall
   Armor INT Scroll: Lesser" (sold, 130,000) and "Overall Armor LUK Scroll: Greater" (sold, 50,000).
4. The two sold crops' icons give the table's computed sold fingerprints for Lesser and Greater.
5. The crops are the report's own pixels (an `owner_data` test, skipped without the report).

## Non-goals

- Any change to how rows are read.
- Committing whole frames: they show other players and stay in the data folder.
