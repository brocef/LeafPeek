# Player shops on Windows: in-stock rows of Auto HP and Auto MP Potion Skill are not read at 2560×1440

The owner's recording for the identical-pages item (`tasks/shop-identical-pages/shop-identical-pages-1` on the Windows PC,
2560×1440, 136 pictures, 2026-12-21; another player's shop) was read on 2026-12-21 with `tools/investigate/shop_pages.py`
(branch identical-pages-look, dea635e8) and main 0cd1606c:
- **Page 1 (thumb 0) reads:** all six rows, every one sold and greyed with count 0: Snowy Christmas Label Ring (274,998),
  Auto HP Potion Skill and Auto MP Potion Skill (119,998 each).
- **Pages 2 to 4 (thumbs 62, 124, 186) do not:** 1 of 6 rows at thumb 62 (row 6 only), 0 of 6 at 124 and 186. By eye
  they are Auto HP / Auto MP Potion Skill alternating, in stock (not greyed), at the same price, each icon with a "1" in
  its lower left that overlaps the icon's edge.
- The thumb was read on 123 of 136 pictures, and every unread one was while the list moved. So the shop window was found;
  it is the in-stock rows that fail.

What it asks: find why these in-stock rows are not read (the row's plain colours against the greyed ones, the count over
the icon, or these icons), read them, and say whether other in-stock rows at 2560×1440 are affected.

A bug.

## Origin

Found on 2026-12-21 by the Windows session, running the identical-pages item's script on the owner's recording.

## References

- leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the:
  it cannot compare the pages until these rows read.
- Crops of the list area (pictures 000005, 000045 and one at thumb 62), cut on the PC into
  `recordings/crops/2026-12-21-shop-identical-pages/` in its data folder; the recording itself stays there, category `shop`.
- 2026-12-19-player-shops-the-number-on-a-row-s-picture-may-be-items-and-not-bundles-...: what the "1" on the icon means.
