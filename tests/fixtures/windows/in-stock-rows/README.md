# In-stock rows of another player's shop (Windows)

Crops from the owner's recording `shop-identical-pages-1` (2026-12-21, Windows, 2560 × 1440, read with the `windows` font set),
made for the Market Analyzer item that counts every page of a shop whose pages show the same items. In this shop every sold
(greyed) row reads, and no row still in stock does.

Every crop is cut from the shop window at x 760, y 256, scale 2: a row is `player_shop.ROW_PLACE` (5, 156, 199, 36) doubled, and a
list is row 1's top to row 6's bottom, `PITCH` 40 apart, at the same x and width. They hold no player's name. The rows'
items: Auto HP Potion Skill and Auto MP Potion Skill (1 for 119,998 mesos each), Snowy Christmas Label Ring (1 for 274,998 mesos).

| File | Picture | Thumb | Rows |
|---|---|---|---|
| `shop-identical-pages-1-000045-thumb124-list.png` | 000045 | 124 | 1-6 in stock: Auto HP, Auto MP, Auto HP, Auto MP, Auto HP, Auto MP |
| `shop-identical-pages-1-000045-thumb124-row1-auto-hp.png` | 000045 | 124 | row 1 alone: Auto HP Potion Skill, in stock |
| `shop-identical-pages-1-000045-thumb124-row2-auto-mp.png` | 000045 | 124 | row 2 alone: Auto MP Potion Skill, in stock |
| `shop-identical-pages-1-000020-thumb62-list.png` | 000020 | 62 | 1-5 in stock: Auto HP, Auto MP, Auto HP, Auto MP, Auto HP; 6 sold: Auto MP |
| `shop-identical-pages-1-000005-thumb0-list-sold.png` | 000005 | 0 | all sold: Snowy Christmas Label Ring twice, then Auto HP, Auto MP, Auto HP, Auto MP |

On 2026-12-21 (main 0cd1606c) the reader read every sold row here and none in stock: 6 of 6 at thumb 0, only row 6 at thumb 62,
none at thumb 124.
