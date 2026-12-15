# Check the tier-icon reading on the Windows recordings

The scroll-icon item (leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-the-icon-shows-the-scroll-s-tier)
names a player-shop row whose shortened name could be one kind's equipment scroll of any tier by the tier its picture shows.
It was built on the Mac, which does not have the Windows recordings its measurement used. This item does the parts that need
them (that item's spec, criterion 3, and plan step 8). It needs a Windows session, not the owner: the recordings are already
on the Windows PC.

- Commit `tests/fixtures/windows/tier-icons/dropped-rows.json`: the 45 rows the Windows measurement found dropped (recording,
  frame, row, shown text, fingerprint, expected name; no pixels), and an `owner_data` test that reads each from its frame and
  gets its expected name (skipped where the recording is missing).
- Commit Windows crops (cut at `player_shop.ROW_PLACE`, read with the `windows` font set) of a sold Lesser and a sold Greater
  row (their sold icons are pinned only as values; the Mac's tests check the sold Intermediate and Chaos on real pixels), and
  of the 450,000 "Overall Armor DEX Scroll:..." row (report-item-20261214-081847 row 1), with tests that they read with their
  tier. Each crop holds only the row's picture, name and price. (Shortened rows of all four tiers for sale are already
  committed and read: `tests/test_tier_icons.py` `WINDOWS_ROWS`.)
- Report any row that reads otherwise.

## Origin

The Mac session finishing the scroll-icon item, 2026-12-14: the Windows session that planned it had stopped.
