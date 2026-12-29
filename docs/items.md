# Items

LeafPeek knows every item in the game from complete tables (`docs/game-data.md`), so names need no looking up. What it
still learns in play is which **picture** is which item, because the inventory shows pictures, not names.

## What LeafPeek learns while playing

`leafpeek run` learns which picture belongs to which name, and from then on recognises the item in the inventory:

- a shop shows the name beside the picture;
- a description shows the name above the same picture at double size, so pointing at an unknown item once is enough.

It learns only from what is read, and so only while a plugin that is on needs it ([plugins.md](plugins.md#what-your-plugin-reads)). The Progression Tracker and the Debugger need the inventory, NPC shops and descriptions. With both off, and no other
plugin that needs the inventory or NPC shops, nothing is learned and no new picture is kept.

A picture that two items share gets no name, and a picture is only learned while nothing covers it. Some items reach over their slot's frame (Cranberry Sauce, The Green Relaxer): their black outline and their shadow there are not taken for a cover, and in the inventory neither are their own colours (the Maplemas Ham's plate), as long as each side of the frame is still at least half frame, black or shadow, the pointer's hand is not found there, and fewer than 20 pixels of the hand's colours are on the slot and its frame (since something else may still cover part of such a frame, a picture kept this way is marked `"spilled": true` in `seen.json`, and replaced by the first one seen with its whole frame); and their see-through edges, which darken whatever is behind them, are left out when the description's picture is compared with the slot's. Scrolls for equipment ("Dagger Attack Scroll: …") are left out, because every scroll of one tier shares one picture.

Those four pictures (below) never get a name, whichever item they are seen with: an item that is not a scroll can have one too.
Until 2026-12-19 the first such item named every scroll of that tier; "Blackbull's Deed to the Land" did so for the Greater ones. A
name kept in `seen.json` that way is taken away when LeafPeek next starts, and the picture is marked `"shared": true`. So the deed
has no name in the inventory either.

A newly arrived item's slot has an orange frame while its tab flashes, so it is learned after the flashing ends; the other slots of a flashing tab are learned as usual.
The pictures are kept in `~/LeafPeekData/items/`.

### Pictures that several items share

Some items look exactly like another one: Torn Ledger Pages, Zelya's Map Fragment and the four Old Map Pieces are six of ten Etc items with one picture. So a
name that a picture gives counts in the open tab only when **no other item that goes in that tab is known to have the same picture**
(`leafpeek.tables.icons.name_in_tab`). This holds for the pictures that come with LeafPeek and for learned ones, and in a browser's pictures too.

- **Which ones do** is in `leafpeek/tables/shared-icons.json`, under `pictures` (docs/game-data.md). It is made from hashes of the icons' files, so two
  files that differ and look the same are not in it.
- **The Cash Shop's equipment** goes in the decoration tab and all other in the equip tab, so those two never share a tab.
- **The same picture in another tab** does no harm: White Potion keeps its name in the Use tab, though Fresh Milk, an Etc item, looks like it.
- **With the mouse on such an item**, its slot has the name that the description gives it, from the second picture on and as long as the
  description shows. Nothing of it is kept, since another item with that picture could come to lie in the slot.
- **When a description or an NPC shop's row shows another name** for a picture that comes with LeafPeek, the picture gives no name any more on that
  computer. Only a whole name that the tables have can do this, not a misread or shortened one. `seen.json` then has the picture's fingerprint with `"shared": true` and the other name as `other`,
  the log says it in one line, and `leafpeek browser-app` follows it. The name comes back when a later LeafPeek's tables settle it, for example because the picture then belongs to the other item.
- **The slot still says what it can be:** `could_be` has every name of that picture in the open tab, and `count` its number. A picture that a description contradicted has neither.
- **From a browser** the mouse names such an item too, and nothing else. A description takes no name away there, and nothing is learned.
- **The hand hides the item it points at.** So what the slot could be is remembered from before the hand came, until the window closes, another tab opens or the slots change. That says only that a slot can be the item, never
  that it is not: an item can come to a slot under the hand. So while the hand hides a slot under the mouse that did not show the item before, no slot gets a name, since a description does not say which of two slots, one above the other,
  the mouse is on. In the game's own pictures the same holds for a slot whose picture before was not the description's. A slot of which the hand leaves the part free by which items are told apart is not hidden.
- **In the game's own pictures the hand settles it.** A description hangs 24 rows lower on the mouse when it has a line with the item's maker, which is not read, so there are two places for the mouse. The hand stands at one of them (`mouse` in
  `equipment_numbers`), and the box must agree (`has_makers_line`): with the line it reaches 24 rows higher and has the maker's name in orange there, without it neither. Then the slot at the hand gets the name from the third look on in which the mouse rests, also where both slots look the same. What the hand leaves free of the slot must still show what it did before the hand came, since another window can lie over it. **Nothing is learned by this:** when the mouse goes away, the slot has the name only if its picture alone tells the item.
  A picture given again, or the same to the last pixel, is no new look, and pictures between two looks teach nothing. When the list changes under a resting mouse (scrolled, sorted, another tab, also a count), the description that shows can still be of the item that lay there
  before, so the hand gives no name by it, nor by one that comes within two looks after the change, until it has gone, says another name or hangs elsewhere, as when the mouse moves. One that comes later and is still old cannot be told from a new one. When the hand moves up or down by those 24 rows and the description stays, or comes late, the box contradicts the hand, and nothing is named by it. Nor is it where the game behind is so dark
  that nobody can tell how high the box is.

`leafpeek browser-app` learns nothing from a browser's pictures, whose colours are never exact, but it uses what `leafpeek run`
learned on the same computer (below). It only reads that folder: nothing there is written, moved or renamed, also when a file is
damaged or half written. An item that `leafpeek run` learns meanwhile is named in the next picture, with no restart.

A name seen in gain messages, shops or descriptions that the tables lack is recorded there too (`seen.json`), each one once. A shortened name and the whole one count as one item.
For a shortened name in a gain message it also saves a debug picture, which shows the monsters. `leafpeek items` lists such names under "not in the tables": run `cargo dev tables
update`, and if a name is still missing, the source lacks it.

## The pictures of items

The inventory shows no names, so `leafpeek/tables/pictures.json` says which picture is which item, by fingerprint: a hash of the part of
the picture that the count and the frame of the chosen item never cover. Beside it, `leafpeek/tables/item-pictures` keeps each known
item's picture (32 × 32, named by its fingerprint), which the owner chose on 2026-12-06 so that browsers' pictures can be read: their
colours are near the game's, never exact, so no fingerprint matches them, and a slot is named by the kept picture it is clearly nearest
to instead. The pictures are cropped slots and show no players. Many still show the count that was on screen (at the inventory's
height, or two rows higher when cut from a shop); tests that draw a count over one clear it first with `tests/kept_pictures.py`.
101 of the 106 known items have one; the other five (Meba, Bronze Aroa Boots, Bazlud, Black Sneak Pants, Steel Fingerless Gloves)
are named in a browser's pictures only where `leafpeek run` has learned them on the same computer, until a recording shows them.

**Shipped and learned pictures together.** `leafpeek browser-app` compares a slot with the shipped pictures and with those in
`~/LeafPeekData/items/` at once, by the same rule: the nearest one names the slot only when it is near enough and no other is nearly
as near. A learned picture can therefore add its own name, or leave a slot unnamed that the shipped pictures alone would have named;
it never makes a shipped picture name a slot it would not name today.

- A learned picture without a name (nobody pointed at the item yet, or two items share the picture) leaves its slot unnamed.
- A slot whose colours are exactly a shipped picture's keeps that name.
- An item on cooldown is compared with every picture as the dark band would show it (below).
- Left out are learned pictures kept under a cooldown's dark band, which show an item in a passing state, and files that are not
  the picture their name says.

Only the program that starts LeafPeek can name such a folder, and only `browser-app` does. A server's players never see each
other's learned items, nor those of the person who runs the server.

**Pictures that start a row or a column off.** A browser sends one colour for each block of 2 x 2 pixels. At double size, one pixel of the
game usually fills one block. In some shares the picture begins one row, one column, or both, off those blocks: two pixels of the game then
share a block, and an item looks less like its own picture. There LeafPeek compares the slot with the pictures as Chrome would send them at
that start, shipped and learned ones alike. It works them out from the kept pictures when a share first needs them.

- An item's own picture is then 0 pixels off, so fewer are allowed than in a lined-up picture: 26 in place of 30.
- Every recorded name that is read in a lined-up picture is read there too.
- The way Chrome sends colours was measured on a Mac. A real share that starts a row off was recorded; one that starts a column off was not.
- A lined-up picture, and LeafPeek's own capture, are read as before.

**Items on cooldown.** A dark band covers the slot from below while the item cannot be used again. LeafPeek finds the row where the band
begins, darkens each known picture from there, and compares. In a browser's pictures the nearest one names the slot when at most 20 pixels
are off (30 without a band) and no other is nearly as near. In a picture that starts a row or a column off, at most 17 may be. Most items
are named this way; left unnamed are those that look too much like another once darkened (Magic Potion), that hide nearly all of the
slot's background, so that no band is found (Black Kitty, AP and SP Reset Scroll), or whose colours a browser changes too much (Steel
Shield, The Green Relaxer). Magic Potion, Steel Shield and The Green Relaxer are lost only in a lined-up picture. None was named wrongly
when measured.

**A known limit, accepted by the owner (2026-12-06).** A browser changes colours by more than some items differ: Fire Boar's Tooth and
Wild Boar Tooth are told apart only by exact colours, and both are left unnamed in a browser's pictures. An item that has no kept
picture, shipped or learned, but looks that much like one that has would be named as it, in a browser's pictures only. Keeping the pictures of new items
keeps this rare.

1. Record an NPC shop, with the tabs of your own side, and the inventory.
2. `.venv/bin/python tools/learn_pictures.py RECORDING` adds every item whose name a shop row shows, keeps the picture of every item in the table that has none yet, and lists the inventory's pictures that are still unknown. A picture with the pointer's hand over it is never kept; an item seen only that way is printed as left out, and needs another recording. In a Git worktree it refuses when started this way, and prints the command to run instead (CONTRIBUTING.md, "Commands that rewrite LeafPeek's own files").
3. Name those by eye from their descriptions in the recording (`examples/descriptions.py RECORDING`, of version 0.3, prints the names), and add them by hand. `~/LeafPeekData/items/seen.json` already has the names that were learned while playing. Leave out what is not certain, and scrolls for equipment ("Dagger Attack Scroll: …"), whose picture every scroll of the same tier shares (below). Then run the tool again, so that the pictures of the items added by hand are kept too.

## The pictures of the scroll tiers

Every equipment scroll is "<kind> Scroll: <tier>", with one of four tiers (Lesser, Intermediate, Greater, Chaos), and every
scroll of one tier has the same picture: blue grey, copper red, gold and dark grey. (Measured on the owner's pictures of
player shops, 21 of the 52 kinds seen with their tier in the row's text; and OSMS Data Explorer's pictures of all 218 equipment scroll IDs fall into exactly
four, one per tier, compared on 2026-12-14 and not kept.) A player shop shortens many of these names before the tier
("Overall Armor DEX Scroll:..."), which could then be any of four items. `leafpeek/tables/tier-icons` keeps the four
pictures' fingerprint parts (18 × 16, cut from the owner's pictures; `tier-icons.json` gives each one's source), and the
player shop names such a row by the tier its picture shows, when exactly one of the names it could be has that tier. A
sold row shows its picture blended over white, which is computed: 68/255 of each colour over white, exact on all four
tiers' sold rows seen. A covered picture, or one a game update redraws, leaves the row unread, never named with another
tier. The NPC shop names such rows too (on the player's side, where scrolls are sold to the shop). It draws an item's picture
where the inventory does, not where the player shop does. Cut as the inventory cuts its slots (the 32 × 32 picture is the
row's 36 × 36 `shop.slot` from 2, 2), that cut's fingerprint part would be rows 4-19, columns 14-31 of `shop.slot`; a scroll's
18 × 16 part is instead at rows 6-21, columns 12-29, 2 pixels lower and 2 to the left of it. So the NPC shop cuts the slot 2
pixels lower and 2 to the left of the inventory's cut (`shop.TIER_CUT`) before looking the picture up. Exact for Greater (an
NPC-shop row) and Intermediate (inventory slots) in the owner's recordings; Lesser and Chaos were not seen there, and a
picture found elsewhere names nothing. A count is drawn from row 20 of `shop.slot`, and one of 20 or more covers some of
the last 2 of that part's 16 rows. So under a count of 10 or more the tier is told from the 14 rows above, which must be
exactly one tier's; any two tiers differ in at least 207 of those 252 pixels (measured 2026-12-18; the scroll seen had a
count of 1). Other families shortened the same way ("Black Sack: …") are not named by their picture.

## Pictures whose colours look like a digit's

In a slot the count stands over the item's picture. The white cloud of the Moon and Sun Cape has, right of a "1", a colour of the digits, so its count was taken for a partly hidden one and left unread. What stands there with nothing over it is
kept as a picture (`rust/reader/src/slots.rs`), and the count is read where all 88 pixels of the next digit's place are exactly those. It is asked only in the game's own pictures.

To add another item, only where a report shows that its count never reads:

1. Take a lossless picture of the item for sale with a count of 1 and nothing over it, never one of the game's own JPEG screenshots.
2. Cut the digits' 11 rows of its slot (rows 20 to 30), from column 5, right of the "1", to column 31, and save it as `leafpeek/builtin/templates/count-art-<item>.png`. No player's name can be in it.
3. Add its name beside the cape's in `slots.rs`, and a test in Rust that lays every form of the hand and other covers over counts drawn on it: no count may read wrongly that did not without the picture.

## Other sites

**metaroad.gg: do not use it** without written permission. Its terms (section 5, read 2026-12-03) forbid copying data from the site, by hand or by program, "to build, enrich or publish a database, product or service", and there is
no exception for single facts. The address for asking is on its terms page.
