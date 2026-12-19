# Plan: read the selected row of an NPC shop's list

Decisions and criteria are those of `spec/spec.md`.

## Step 1. Tests, seen failing (criteria 2 to 5)

- `tests/test_shop_selected_row.py` (new): made pictures of a selected row with white text; the rows that must stay unread; the hand and
  boxes at every place over the row; a browser's copy; the recorded row, where the owner's data is present.
- `tests/fixtures/shop-selected/`: the recorded row alone, cut from frame 640, and the shop's coin that places the window (no other part of the frame).
- `tests/test_shop_row_covered.py`: the selected row with white text is no longer the example of an unreadable row. A white text that the font
  cannot read takes its place, on both sides of the shop. Frame 640 leaves the list of recorded unread rows.

## Step 2. The reader (decisions 1 to 3)

- `leafpeek/builtin/shop.py`: `_line` and `_name_line` take whether the text is white; `_rows` decides it once for each row of the stock.
- `leafpeek/builtin/shop_rows.py`: the example in the module's description.
- Done when step 1's tests pass, with those of the shops, the inventory, learning and the Debugger.

## Step 3. Over all recordings (criteria 1 and 6)

- Read every picture again, compare with the list made before the change, and look at each changed row.
- Time both versions in turns on the same pictures.

## Step 4. The collection task (decision 4)

- `tasks/shop-selected-row-browser.yaml`. `tests/test_tasks.py` checks that it loads.

## Step 5. Documentation Sync

- `docs/design.md` [Design-Decision]: the NPC shop's text.
- `docs/compatibility.md` [Compatibility]: the limit from a browser.
- `docs/release-notes/upcoming/<item>.md` [User-Visible].
- The record `reading/shops`.
- Not fired: `docs/plugins.md` (`covered` means what it did), README, examples, displays, and the others.

## Verification

Tests cannot show the running game. The spec's last section says what to look at in QA.
