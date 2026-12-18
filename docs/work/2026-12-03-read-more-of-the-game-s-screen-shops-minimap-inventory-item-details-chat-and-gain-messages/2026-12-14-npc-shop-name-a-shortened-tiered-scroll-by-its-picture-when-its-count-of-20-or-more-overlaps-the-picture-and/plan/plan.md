# Plan: the tier under a long count, and within the chosen tab

1. **Measure** (scripts in the scratch folder): how far the tiers are apart without the count's rows, what counts cover on recorded
   rows, and which beginnings only the tab settles. Done when the figures are in the spec.
2. **Tests** in `tests/test_shop_shortened.py`, criteria 1 to 3. The existing test that a count of 20 names no tier now expects the
   tier. Done when they fail without the change, or with the rule they guard taken out.
3. **Code**: `leafpeek/tables/items.py` (`shown_anywhere`, `_by_tier`, `icon_above`) and `leafpeek/builtin/shop.py` (`_tier_icon`,
   `_named`, `_rows`). Done when step 2 passes, with the shop, player shop and tier icon tests.
4. **Replay** every recorded frame and compare with the branch before this item. Done when each difference has been looked at.

## Documentation Sync

- `docs/items.md` and `docs/design.md`: what a count of 20 or more does.
- `docs/capabilities/reading/shops/tcw-capability.yaml`, gaps.
- `docs/release-notes/upcoming/`, one file.
- `docs/compatibility.md`: not touched; no limit of one system or of a browser changes.

## Verification

No recording has such a stack, so the owner's everyday use is the first real one.
