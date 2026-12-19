# NPC shop: read the selected row from a browser's screen sharing

The row a player has selected in an NPC shop's own list has white text on orange. LeafPeek reads it in the game's own pictures, but leaves it unread
in a browser's: there colours only come near the game's, and no browser picture of such a row was ever recorded, so the limits are not known.

**This item waits for the pictures** that `tasks/shop-selected-row-browser.yaml` asks for. `leafpeek browser-check --shared` keeps them in
`browser-check/` in the data folder.

## To do with them

- Measure how far white and the orange colours change, and whether the letters keep their shapes.
- Read the row only if that is certain, with the same tests as for the game's own pictures. Otherwise close this item.

## Origin

Split on 2026-12-19 from `2026-12-19-npc-shop-read-the-selected-row-on-the-shop-s-side-whose-text-is-white` (decision 4 of its spec).

## References

- `leafpeek/builtin/shop.py`: `_white_line`, and the condition `not from_browser()` in `_rows`.
- `docs/compatibility.md`, the row "NPC shops" for browsers, which states the limit.
