# The table of items

The game's messages shorten long item names ("Horny Mushroo..."). `leafpeek/tables/items.json` says which item each one is, with its number on meowdb.com, so that LeafPeek and meowdb mean the same thing.

It holds only items that were seen in the game.

## What LeafPeek learns while playing

`leafpeek run` records every item that the tables do not have, each one once, in `~/LeafPeekData/items/`: the name, the category, and where and when it was first seen (`seen.json`), and the item's own small picture. Names come from
gain messages, shops and descriptions. A shortened name and the whole one count as one item. For a shortened name in a gain message it also saves a debug picture, which shows the monsters.

It also learns which picture belongs to which name, and from then on recognises the item in the inventory:

- a shop shows the name beside the picture;
- a description shows the name above the same picture at double size, so pointing at an unknown item once is enough.

A picture that two items share gets no name, and a picture is only learned while nothing covers it. Scrolls for equipment ("Dagger Attack Scroll: …") are left out, because they share pictures.

`.venv/bin/leafpeek items` lists what is known and what is still to look up.

## Looking items up

NiaDB, who run meowdb.com, allow using individual facts with a link to the page they came from. Copying their list, and collecting data with scripts, needs their permission (design section 11; `meowdb.com/reuse`, checked 2026-12-03).
So:

1. Take only items from the list above, shortened names first.
2. Search the web for the item on meowdb.com. If that does not give its number, read one page that links to it, such as a monster that drops it or a quest that needs it. Never read the whole item list
   (`item-db/all`), and never fetch pages with a script.
3. Check that no other item of the same category begins with the same letters. If one does, use the monsters in the debug picture. If it is still not certain, leave the item out: a wrong name is worse than a short one.
   When several items really are shown the same way, add them all with the same `shown_as`, and LeafPeek will not guess.
4. Add it to `items.json`, with the page used as `source` and today's date as `checked`, and run `.venv/bin/pytest tests/test_items.py`.

## The pictures of items

The inventory shows no names, so `leafpeek/tables/pictures.json` says which picture is which item, by fingerprint: a hash of the part of
the picture that the count and the frame of the chosen item never cover. Beside it, `leafpeek/tables/item-pictures` keeps each known
item's picture (32 × 32, named by its fingerprint), which the owner chose on 2026-12-06 so that browsers' pictures can be read: their
colours are near the game's, never exact, so no fingerprint matches them, and a slot is named by the kept picture it is clearly nearest
to instead. The pictures are cropped slots and show no players. 98 of the 103 known items have one; the other five (Meba, Bronze Aroa
Boots, Bazlud, Black Sneak Pants, Steel Fingerless Gloves) are named only from the Mac's own capture until a recording shows them.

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
