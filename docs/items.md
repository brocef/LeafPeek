# Items

LeafPeek knows every item in the game from complete tables (`docs/game-data.md`), so names need no looking up. What it
still learns in play is which **picture** is which item, because the inventory shows pictures, not names.

## What LeafPeek learns while playing

`leafpeek run` learns which picture belongs to which name, and from then on recognises the item in the inventory:

- a shop shows the name beside the picture;
- a description shows the name above the same picture at double size, so pointing at an unknown item once is enough.

A picture that two items share gets no name, and a picture is only learned while nothing covers it. Some items reach over their slot's frame (Cranberry Sauce, The Green Relaxer): their black outline and their shadow there are not taken for a cover, and their see-through edges, which darken whatever is behind them, are left out when the description's picture is compared with the slot's. Scrolls for equipment ("Dagger Attack Scroll: …") are left out, because they share pictures.
The pictures are kept in `~/LeafPeekData/items/`.

A name seen in gain messages, shops or descriptions that the tables lack is recorded there too (`seen.json`), each one once. A shortened name and the whole one count as one item.
For a shortened name in a gain message it also saves a debug picture, which shows the monsters. `.venv/bin/leafpeek items` lists such names under "not in the tables": run `leafpeek tables
update`, and if a name is still missing, the source lacks it.

## The pictures of items

The inventory shows no names, so `leafpeek/tables/pictures.json` says which picture is which item, by fingerprint: a hash of the part of
the picture that the count and the frame of the chosen item never cover. Beside it, `leafpeek/tables/item-pictures` keeps each known
item's picture (32 × 32, named by its fingerprint), which the owner chose on 2026-12-06 so that browsers' pictures can be read: their
colours are near the game's, never exact, so no fingerprint matches them, and a slot is named by the kept picture it is clearly nearest
to instead. The pictures are cropped slots and show no players. Many still show the count that was on screen (at the inventory's
height, or two rows higher when cut from a shop); tests that draw a count over one clear it first with `tests/kept_pictures.py`.
100 of the 105 known items have one; the other five (Meba, Bronze Aroa Boots, Bazlud, Black Sneak Pants, Steel Fingerless Gloves)
are named only from the Mac's own capture until a recording shows them.

**A known limit, accepted by the owner (2026-12-06).** A browser changes colours by more than some items differ: Fire Boar's Tooth and
Wild Boar Tooth are told apart only by exact colours, and both are left unnamed in a browser's pictures. An item that has no kept
picture but looks that much like one that has would be named as it, in a browser's pictures only. Keeping the pictures of new items
keeps this rare.

1. Record an NPC shop, with the tabs of your own side, and the inventory.
2. `.venv/bin/python tools/learn_pictures.py RECORDING` adds every item whose name a shop row shows, keeps the picture of every item in the table that has none yet, and lists the inventory's pictures that are still unknown.
3. Name those by eye from their descriptions in the recording (`examples/descriptions.py RECORDING` prints the names), and add them by hand. `~/LeafPeekData/items/seen.json` already has the names that were learned while playing. Leave out what is not certain, and scrolls for equipment ("Dagger Attack Scroll: …"), whose picture may be shared. Then run the tool again, so that the pictures of the items added by hand are kept too.

## Other sites

**metaroad.gg: do not use it** without written permission. Its terms (section 5, read 2026-12-03) forbid copying data from the site, by hand or by program, "to build, enrich or publish a database, product or service", and there is
no exception for single facts. The address for asking is on its terms page.
