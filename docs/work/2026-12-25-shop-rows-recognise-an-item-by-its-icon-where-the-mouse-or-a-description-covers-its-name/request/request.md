# Shop rows: recognise an item by its icon where the mouse or a description covers its name

A shop row is known by its name's text. Its icon is only used to tell the four tiers of equipment scrolls apart. The owner thinks that an icon is generally better than text, "because we don't have to worry about the mouse covering it as often".

**Asked for (25 December 2026):** measure whether a row should be recognised by its icon too, and write it up. Nothing is built yet.

1. What covers names, icons, prices and counts, and how often an icon would give a whole row.
2. How often a row is still unknown at the end of a visit to a shop, and the row under the mouse.
3. Whether an icon names one item for certain.
4. Where the icons would come from.
5. Whether an icon that disagrees with the name would have shown a misread name.

A wrong item is worse than none.

## Origin

A question of the owner's, on how shop items are recognised.

## References

- leafpeek.work/2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-name-every-inventory-item-by-its-picture-using-osms-data-explorer-s-item-icons — names the inventory's items by their icons; it has the same question of where the pictures come from.
- 2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-the-icon-shows-the-scroll-s-tier — the one use of a shop row's icon today.
- 2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop — covered rows that were read before stay on the web page.
- `leafpeek/builtin/player_shop.py` (`_row`), `leafpeek/builtin/shop.py`, `docs/items.md`, design section 11.

No blockers.
