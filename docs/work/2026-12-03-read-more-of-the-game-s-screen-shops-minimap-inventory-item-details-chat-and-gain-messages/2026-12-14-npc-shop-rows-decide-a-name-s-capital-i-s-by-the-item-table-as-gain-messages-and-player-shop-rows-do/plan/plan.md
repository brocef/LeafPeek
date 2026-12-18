# Plan: NPC shop rows decide a name's capital I's by the item table

1. **Tests**: `tests/test_shop_capital_i.py` (new): the spec's criteria 1 to 3, a name the table lacks, and the row under the mouse
   in `descriptions._row_text`. Done when the new behaviour's tests fail on main.
2. **Code**: `leafpeek/builtin/shop.py` (`_text`, `_line`, `_name_line`, `_rows`) and `leafpeek/builtin/descriptions.py`
   (`_row_text`). Done when step 1 passes, with the shop, font set and gain message tests.
3. **Sweep and replay** (scripts in the scratch folder, not committed): every name at every length that fits, and every recorded
   frame, on main and on the branch. Done when each difference has been looked at.

## Documentation Sync

- `docs/design.md`, the NPC shop paragraph.
- `docs/capabilities/reading/shops/tcw-capability.yaml`, gaps.
- `docs/release-notes/upcoming/`, one file.
- `docs/compatibility.md`: not touched; no limit of one system or of a browser changes.

## Verification

No recording shows one of these names in an NPC shop, so the rows are drawn with the same letters the reader uses.
