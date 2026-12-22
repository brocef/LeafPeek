# Plan: a browser's counts beside the pointer's lightest cream

## Steps

1. **Failing tests,** in `tests/test_shop_in_stock_rows.py`.
   - The list crops through `through_browser` for each system and start (criterion 1): these must fail first.
   - The hand over the icon and over a harder picture (criterion 2), and counts under the hand (criterion 3). These pass before the
     change, so they are checked by loosening the rule until they fail.
2. **The rule,** in `leafpeek/builtin/slots.py`.
   - Add `TOO_BLUE` (80) and `HAND_LEFT` (8) with their measurements, and `_beside_blue`.
   - Use them in the browser branch of `hand_hides`, only when `count` asks (`beside_count`). Corrected in step 5: at first they applied
     to `in_plain_view` too, which a test in `tests/test_inventory.py` refused. Leave the branch for the game's own pictures alone.
   - Correct the comment on `BESIDE_HAND`: the icon's neighbours are blue, not yellow.
   - Done when the whole test file passes.
3. **The real pictures.** Read all 545 before and after, and compare every value, count and plain-view answer (criterion 4). Not a test in the
   repository, since the pictures are the owner's.
4. **Processed Cloth and White Dye:** counts 1 to 999, before and after. Report only.
5. **Wider tests:** the files that use `slots`, with at most two workers. No test is loosened.
6. **Documentation Sync,** then `check-rules` and `tcw validate`.

## Documentation Sync

- `docs/design.md` [Design-Decision]: the inventory paragraph, after the rule for the game's own pictures.
- `docs/compatibility.md` [Compatibility]: the note of player shops from Chrome on Windows says these rows rest on simulated pictures.
- `docs/release-notes/upcoming/` [User-Visible]: a "Fixed" note.
- The gap sentence of the three capabilities, and the README beside the crops.
- The others do not fire: no command, interface, setting, table, item picture or workflow changes.

## Verification the tests cannot do

- That Chrome's own picture of these icons reads. Showing the committed crops, unscaled, in a window shared from Chrome on the
  Windows PC would settle the colours without the game.
