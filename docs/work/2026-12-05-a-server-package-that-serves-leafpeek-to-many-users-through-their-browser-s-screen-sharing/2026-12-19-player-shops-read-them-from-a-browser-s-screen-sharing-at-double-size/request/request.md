# Player shops: read them from a browser's screen sharing at double size

While the game is shared from a browser, the Market Analyzer shows nothing. It works from player shops, and LeafPeek does not look for them in a browser's pictures: `PlayerShopWindow.locate` in
`leafpeek/builtin/player_shop.py` returns "not open" there, with the note "not measured on a browser's pictures yet". `docs/compatibility.md` says "Not supported".

## Asked for

Read another player's shop, and the player's own, from a browser's pictures at double size, as NPC shops and the inventory are read already. A wrong price or name is worse than none, since prices
are kept. Measure first: the window's place, names, prices, counts, the scroll bar and the icons, at the four starts of `tests/chrome_like.py`.

It needs real pictures of player shops from Chrome, as a collection task in `tasks/`.

This is feature work, so it waits for the owner to choose it.

## Origin

The owner noticed it on 2026-12-19, sharing the game from the Windows computer to LeafPeek on the Mac.

## References

- 2026-12-06-read-the-inventory-and-shops-from-a-browser-s-screen-sharing-at-normal-size: the same question at normal size.
- 2026-12-19-item-names-are-lost-when-a-browser-s-picture-starts-one-row-or-column-off-…: compares items with their pictures as Chrome sends them, which shop icons may need too.
