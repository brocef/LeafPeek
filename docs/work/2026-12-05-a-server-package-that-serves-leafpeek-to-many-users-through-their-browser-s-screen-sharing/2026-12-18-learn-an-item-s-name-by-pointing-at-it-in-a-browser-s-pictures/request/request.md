# Request

Split on 2026-12-18 from "The inventory read from a browser's pictures names the items the player has already taught LeafPeek…" (its
spec, decision 5). With LeafPeek's own capture, pointing at an unknown item once teaches its name. From a browser's pictures that is
"Not supported" (docs/compatibility.md), so a player who only uses a browser can never teach LeafPeek an item.

It needs three things that do not exist yet:
- item names read from descriptions in a browser's pictures (untested today);
- a tolerant match between the slot and the see-through, double-size picture in the description;
- a separate store for near copies, which must never be kept as exact fingerprints, and which on a server belongs to one player.

## Product changes

- Added: pointing at an unknown item teaches its name when the game is shared from a browser (2x interface).
