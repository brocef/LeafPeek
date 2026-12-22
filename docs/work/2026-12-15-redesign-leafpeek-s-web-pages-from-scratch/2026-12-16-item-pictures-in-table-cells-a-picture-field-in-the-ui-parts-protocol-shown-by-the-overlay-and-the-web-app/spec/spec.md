# Item icons beside names in tables

The owner decided on 2026-12-22 that tables show an item's name with OSMS Data Explorer's icon beside it, on the web page and on
the overlay. This replaces the request's "`leafpeek/tables/item-pictures`, CC BY 4.0" (comments of 2026-12-22). The icons are the
game's artwork, © Nexon; nothing may say that they are under CC BY.

An **item icon** here is OSMS's picture of an item. An **item picture** (`docs/items.md`) is a slot cut from a recording, used to
recognise items. This item does not touch those.

## Capability changes

- `apps/displays` and `apps/overlay`: a table shows an item's icon beside its name.
- `game-data/items`: a program can get any item's icon, with no network.
- New term: `item-icon`.

## Problem

A table cell holds text, a number, a price, a time, a button or a small chart (`leafpeek/host/ui_parts.py:57`). There is no way to
say "this is an item", so no display can put a picture beside it. The Market Analyzer's page as UI parts (the item after this one)
shows item tables and needs it.

## What was measured (2026-12-22)

**The source**
- OSMS's published `items.json` and `cash_shop.json` give each record an `icon_url`:
  `https://osmsdataexplorer.com/data/current/images/items/<ID in 8 digits>.png`.
- Its `robots.txt` forbids no path and sets no content signal. Its API page asks for "a credit to @ohmi, with a link" where the
  data is used. No request was refused.
- The site is published from a public GitHub repository, `ohmi69/osms_datamine_dashboard`. Its licence file (MIT for the code) and
  the data's licence (CC BY 4.0) both say that the game's images are © Nexon and not covered.

**Coverage and size**, from the repository's file listing (exact, no icon fetched for it):

| | |
|---|---|
| our items (`items.json`) | 5,386 |
| of them with an icon under their own ID | 5,386 (all) |
| size as served | 6,570,336 bytes (6.6 MB) |
| different pictures among them | 4,912 (6,007,221 bytes) |

**A sample of 50 icons**, spread over the categories, fetched one a second:
- all are 8-bit PNG with transparency, 23 to 37 pixels wide and 22 to 35 high; 47 have half-transparent pixels;
- all 50 are byte for byte the files in the repository's listing;
- as lossless WebP every visible pixel stays the same, at about 37% of the size. **All 4,912 pictures come to about 2.2 MB**
  (estimated from the sample). Measured when built: 2,282,134 bytes of pictures, and 2,881,732 with the packed file's own lists. The
  largest icon is 46 pixels wide and 48 high.

**Shared names.** 115 names belong to several IDs. For 56 of them, all the IDs have the same picture (both Red Potions, and all 14
names marked `one_item`). For 59 they differ (Leaf, Red Headband).

**Who draws tables today.** No plugin that ships with LeafPeek sends a `table` part. The Market Analyzer's tables are in its own
`web/index.html`, which the next item deletes.

## Goals

1. A plugin names an item on a table cell, and both displays show its icon beside the text.
2. Every item in LeafPeek's table that OSMS has an icon for has one, offline, from the first start.
3. A wrong picture is never shown.
4. The credit is true wherever it is given.

## Non-goals

- Icons outside tables (pairs, stats, rows, shapes on the game). The field can be allowed there later without breaking a plugin.
- Pictures of monsters, maps or anything else, and pictures a plugin brings itself.
- The Market Analyzer's old `web/index.html`: it is about to be deleted.
- Naming inventory items by their icon (last section).

## Design

### Where the icons are kept

**They ship with LeafPeek, in one file that a developer's command writes.** The two ways compared:

| | Shipped (chosen) | Fetched by each player's LeafPeek |
|---|---|---|
| Repository and package | 2.9 MB more, 2.3 MB of it once Git has compressed it (the repository's pack is 17.9 MB, the package's files 3.8 MB) | nothing |
| Offline | works | no icon until fetched |
| A server with many users | reads its own file | the server, or every browser, asks OSMS |
| Load on OSMS | one download by a developer after a game patch | every player, for every item seen |
| What an outside site learns | nothing | which items a player looks at, and when |
| LeafPeek's rules | fits | against design section 2 ("contacts no internet service on its own") and section 11 ("never fetches anything while running", and no table that grows as things are seen) |

**One packed file, not 4,912 small ones:** small files take a disk block each (about 20 MB on disk) and slow an install. In a trial
with the sample, a packed file grew in Git by about what was added, not by its whole size again.

`leafpeek/tables/item-icons.zip` holds, uncompressed: one lossless WebP file for each different picture, and `icons.json` with an
`about` block (source, repository commit, date, credit) and each item ID's picture.

### The command

`leafpeek tables icons` copies the one folder `data/current/images/items` from the public repository with Git (a shallow, partial
copy), so OSMS's site is not asked at all. `--from FOLDER` reads a folder already there.

- It keeps only the icons of items in `items.json`, and prints the IDs added, removed and changed and the items with no icon.
- It refuses the whole run, leaving the old file, on a picture it cannot read or one over 128 pixels on a side.
- It is separate from `tables update`, which stays as it is. Items newer than the pack show no icon until it is run.

### The protocol

One new optional field on a value: **`item`**, the game's ID (a whole number from 1) or the item's exact name.

```json
{"text": "Red Potion", "item": "Red Potion"}
{"text": "Leaf", "item": 4000011}
```

In the kit: `Cell("Red Potion", item="Red Potion")`.

- **The host turns it into an ID.** The view holds `"item": 2000000`, or no `item` at all where there is no picture to show. A
  display therefore needs no table of names.
- **The host's check** refuses an `item` that is not a whole number from 1 or a text, one outside a table's cell, and one on a value
  with neither `text` nor `button`. A name counts among the drawing's letters.
- **An item LeafPeek does not know is not an error.** The text shows without a picture, since the game may be newer than the table.
- **No file and no address.** An address in the field is only a name that no item has. A plugin cannot make LeafPeek load anything.
- **Both readers** give `item` only when it is there (as they do for `wrap`) and is a whole number from 1 beside a text or a button, so
  every present shared case stays as it is.

**Older versions.** An older display drops the field and shows the text. An older LeafPeek refuses the drawing, as it does for every
new field; a plugin that must run there looks at `plugin.leafpeek_version` (docs/plugins.md says so already).

### Which picture

| What the plugin sends | What shows |
|---|---|
| an ID with an icon | that icon |
| a name of one item | its icon |
| a name of several IDs that all have the same picture | that picture (under the lowest ID): it is right whichever is meant |
| a name of several IDs whose pictures differ | the name alone |
| an ID or name not in the table, or an item with no icon | the name alone |
| a cell not read (no `item`) | its text alone |

A shortened name ("Horny Mushroo...") is not completed. A plugin that knows the item sends its ID.

### How it looks

The picture for the owner (scratch, made-up rows) compares sizes on both displays.

| | Web page | Overlay |
|---|---|---|
| The icon's square place | 36 pixels | 20 interface pixels at 100% text size, growing with it |
| The icon in it | its own size, sharp pixels | made smaller to fit, smoothly |
| A row's height | 47 instead of 29 | 20 instead of 16 (a row that can be clicked is 20 already) |
| A card with 6 rows | | 204 high instead of 168 |

- **Wide or tall icons** keep their shape, centred; one larger than the place is made smaller to fit. None is made larger than its
  own size (times the interface scale on the overlay).
- **Own size on the overlay** would make that card 300 high, over the game; so it is 20 there.
- **A column with an icon keeps the place in every row**, so names line up beside a missing icon or a "Not read". A column with none
  looks as today.
- **Nothing jumps:** the place has its size before the picture arrives, and stays empty if it does not.
- **A screen reader says the name once:** the picture has an empty description.
- A cell's hint, tone, mark, sorting and click are unchanged. A mark, the cell's or the row's, stands between the icon
  and the name, so icons line up too.

### The web page

`web_page.py` answers `/item-icons/<ID>.webp` from the packed file, by digits only, and 404 for anything else. The page's own rule
(`img-src 'self'`, `web_page.py:21`) already allows it and nothing outside. The library asks for that address on the page's own
site; a server that shows the library answers the same address with the same function.

### The overlay, and the change in `leafpeek/platform/`

The overlay can draw boxes, lines, text, rounded surfaces and dots, not pictures (`platform/mac/overlay.py:161`,
`platform/win/drawing.py:523`). **So one change there is needed, on each system:**

- a new shape, `Picture`, in `leafpeek/overlay.py` (outside the platform layer): a place, a size, the pixels, an opacity;
- **Mac:** a function in `overlay.py` that draws those pixels, and one line to call it (about 25 lines);
- **Windows:** a function in `drawing.py` that lays them on the bitmap, and its rectangle in `bounds` (about 35 lines). That file is
  NumPy only. No Windows function is added, and `_own_windows.py` does not change.

Neither reads the game, makes a window or adds a package. They go in a commit of their own for the owner's review.

**The web page can go first alone.** Until the overlay's commits are merged it shows the name without a picture, like an older
display.

A plugin cannot send a `Picture`: it stays LeafPeek's own shape.

### The credit

One wording: **"Item icons: the game's artwork, © Nexon, taken from OSMS Data Explorer (https://osmsdataexplorer.com) by @ohmi."**
It stands in the README's Credits, `docs/game-data.md`, the packed file's `about` block, and at the foot of the web page's own
Settings page. The present CC BY credit stays for the data (names, categories, stats) and says that it does not cover icons.

### Other work it meets

| Branch | Where both change | What to do |
|---|---|---|
| `part-tone` | `overlay_layout.py` (`_table`, `_column_widths`), `Table.tsx`, `docs/plugins.md`, the built app | the real clash: merge it before this is built |
| `web-controls` | `Settings.tsx` (its last lines), `styles.css`, the built app | small; build the app again |
| `minimap-height` | `overlay_layout.py`, in other functions; `docs/design.md` | none expected |
| `row-values` | `built-from.json`, `docs/design.md`, one line of `docs/plugins.md` | none in code |

## Acceptance criteria

1. `item-icons.zip` has a picture for every ID in `items.json` but those the command lists as without one (none on 2026-12-22). A
   test fails for any ID in neither place. The file is under 3 MB.
2. Run on a folder with an unreadable file, or a picture 129 pixels wide, the command exits 1, names it, and leaves the old file
   byte for byte as it was. Run twice on one folder, it writes the same bytes.
3. The host's view for a cell's `item`: `2000000` gives `2000000`; `"Red Potion"` the lowest ID of that name; `4000011` gives `4000011`;
   `"Leaf"`, `"No such item"`, `999999999` and `"https://example.com/a.png"` give no `item`, and none is refused.
4. The host refuses, naming the cell: `item` of `true`, `1.5`, `0`, `[]` or `null`; `item` in a stat, in pairs; `item` beside only a
   price. `tests/ui_parts/refused.json` holds these.
5. Both readers give what the new cases in `tests/ui_parts/display.json` say, and no case there before is changed.
6. On the web, an item cell has one `img` with an empty `alt` and the address `/item-icons/<ID>.webp`; the cell's accessible name is
   its text, once. In a column with an item, every cell has the 36-pixel place; in a table without one, the drawn page is the same as
   before.
7. `/item-icons/2000000.webp` answers 200 with `image/webp`. An unknown ID, `/item-icons/../look.json`, `/item-icons/2000000` and
   `/item-icons/%32000000.webp` answer 404. A request with another site's `Host` answers 403.
8. On the overlay, a row with an icon is 20 interface pixels high at 100% text size; names in the column start at the same x; the
   card is never wider than its widest. A table without items gives exactly the shapes it gave before.
9. Each canvas draws a `Picture` inside its rectangle and nowhere else; a pixel drawn at its own size has the icon's colour within 2
   of 255; at opacity 0.4 it is fainter; a see-through pixel leaves the ground as it was. (The Mac part runs on a Mac, the Windows
   part on any computer.)
10. With every network call made to fail, a table with icons is served and laid out.
11. No text in the repository says that the icons are under CC BY. The credit above is in all four places.
12. The platform change is in commits that touch only `leafpeek/platform/` and tests, and every test passes at the commit before them.

## Risks

- **Nexon's artwork in the repository.** Once pushed, about 4,900 of the game's pictures stay in its history even if removed later.
  The owner knows whose they are; the plan asks for a yes to shipping them before they are committed.
- **The repository's layout is not a promise.** If the folder moves, the command fails and the shipped file stays in use.
- **OSMS's pictures lag a game patch.** A new item has no icon until the command is run.
- **Not checked:** the size of every icon (only the 50 of the sample), copying the icon folder itself with Git (the same copy without
  it was tried: 1 second, 4.6 MB), and the look on a real Windows screen.

## The older item about naming inventory items by their icon

`2026-12-06-name-every-inventory-item-by-its-picture-…` gets most of its raw material: every item's icon, offline, with visible pixels
exactly as OSMS has them, so its 98% match can be tried for all items without fetching. It does not get what it lacks: where an icon
lies in a slot, and what a stack count covers. It should also know that 5,386 items have only 4,912 different pictures, so a picture
alone cannot name every item. That item stays as it is.

## QA plan

For the player, on a Mac and on Windows. Needed: LeafPeek from this branch, and the test plugin `tests/plugins/item_table` copied into the
data folder's `plugins`. No account and no game action; the overlay needs the game open.

1. **Web page.** Open the test plugin's page. Expected: icons beside the names, sharp, names in one line; "Leaf" and "Not read" have an
   empty place; sorting by a column keeps each icon with its name.
2. **Overlay.** Look at the test plugin's card. Expected: the same rows with small icons, readable names, and a card that does not hide
   much more of the game than before.
3. **Text size.** Set it to the largest and the smallest. Expected: icons grow and shrink with the names.
4. **No network.** Disconnect and open the page again. Expected: the icons are still there.
5. **Credit.** Open Settings on the page. Expected: the line about the game's artwork, © Nexon.

Not tested here: the Market Analyzer, which gets its icons with its new page. What must not have changed: every other plugin's card
and page.
