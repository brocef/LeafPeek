# Request

Reported by the owner on 2026-12-18, playing on Windows and sharing from Chrome to the Mac: Etc slots shown as "unknown or covered"
"are not covered but rather are simply not recognized".

## What was measured

Nine slots were unnamed (7, 17 to 23 and 30), all in plain view. Comparing the upper part of each slot with the pictures shipped in
`leafpeek/tables/item-pictures` and with those learned on this Mac in `~/LeafPeekData/items`:

| Slots | What the Mac has |
|---|---|
| 18, 19, 20, 21, 30 | Learned in play with a name: Amethyst, Aquamarine, Emerald, Lupin Doll, Processed Leather (difference 1.4 to 3.7; the nearest shipped picture is at 30 or more) |
| 7, 17 | The picture is kept, without a name |
| 22, 23 | No picture at all (both slots show the same item) |

`browser-app` learns into, and reads from, its own folder (`~/LeafPeekData/browser-app/items`), which holds no pictures, and learning
from a browser's pictures is "Not supported" (docs/compatibility.md). So there is no way today to have such an item named there.

Slot 7 is also near a shipped picture (7.0) while the right one is nearer (1.2): check that a near shipped picture never names it wrongly.

## Product changes

- Changed: items learned in play on this computer are named in the inventory read from a browser's pictures too.
- Changed: the Debugger says "unknown" for a slot in plain view whose item is not known, and "covered" only for a covered one, where
  the reader can tell.

## To settle in the spec

- Whether browser-app only reads the main folder's learned items or shares it (two programs may run at once, and a browser's pictures
  are near copies, so they must not be written as exact fingerprints).
- Whether pointing at an item in a browser's pictures could teach its name. If that is large, it is an item of its own.

## Out of scope

Naming items never seen by this computer (2026-12-06, "Name every inventory item by its picture").

## References

- leafpeek/host/host.py (`learn=self.folder / "items"`), leafpeek/tables/seen.py, docs/items.md ("The pictures of items").
- Evidence, not for the repository: `~/LeafPeekData/debug/2026-12-18-browser-gain-lines/inventory.png`.
