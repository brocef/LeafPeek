# The game's items and maps

LeafPeek ships complete tables of MapleStory Classic World's items and maps, so that any program built on it can
name every item and map the game shows, not only those someone happened to see (design section 11).

| File | What it holds |
| --- | --- |
| `leafpeek/tables/items.json` | Every item: its ID, name, category (Equip, Use, Setup, Etc or Cash), sub-category, and whether the Cash Shop sells it. |
| `leafpeek/tables/maps.json` | Every map: its ID, name, street, region, and whether it is a town. |
| `leafpeek/tables/meowdb.json` | Links only: game item ID to meowdb.com's item number. See below. |

`leafpeek items` shows where the tables come from and how many records they hold; `leafpeek items --find <text>` looks
items and maps up by name. Programs use `leafpeek.tables.items` (`named`, `identify`, `by_id`) and
`leafpeek.tables.maps` (`by_id`, `titled`). The minimap's reader gives a map only when `titled` has its title.

## Source and credit

**Data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/). The licence is at
https://osmsdataexplorer.com/data/api/v1/LICENSE. OSMS takes its data from the game client; the client build and the
date of each file are kept in each table's `about` block.

**What was changed** from OSMS's files (`items.json`, `cash_shop.json` and `maps.json`):
- Only IDs, names, categories, sub-categories, streets, regions, whether a map is a town, and whether an item is sold in
  the Cash Shop are kept. Descriptions, stats, prices, pictures, links, portals and everything else are left out.
- Names and streets have spaces and line breaks at their ends removed. Records with no name are left out (212 Cash
  Shop records in the files of 2026-11-18); their number is recorded.
- An item's category is taken from the first digit of its ID (1 Equip, 2 Use, 3 Setup, 4 Etc, 5 Cash), which is the
  inventory tab it goes in. For OSMS's `items.json` this is always the category OSMS gives. Cash Shop equipment, whose
  IDs start with 1, is therefore Equip; the game keeps it in the inventory's decoration tab (seen by the owner,
  2026-12-06).
- The two item files are joined into one table.

**The game's names are © Nexon.** No licence here covers them. LeafPeek is not made or endorsed by Nexon.

## Names that several items share

Some names belong to more than one ID: the male and female versions of a piece of equipment, two Red Potions, or Leaf,
which is both an Etc item and a cash hat. A reading still names the item, and gives:
- `id` only when one ID has the name in the categories the reader can tell (an inventory tab, a shop's own tab,
  whether a description shows equipment);
- otherwise `id` None, with `ids` listing every candidate.

The game's messages shorten long names ("Horny Mushroo..."). A shortened name names an item only when exactly one name
in its category begins with it. LeafPeek never guesses between items (design 6.4).

## Links to meowdb.com

`meowdb.json` pairs game item IDs with meowdb.com's own item numbers, so that a program can send its user to meowdb's
article (`items.meowdb_url(id)`). A map's page needs no table, since meowdb numbers its map pages by the game's map ID
padded to 9 digits (`maps.meowdb_url(id)`); not every map has one.

- It holds the 106 items LeafPeek had looked up on meowdb.com one page at a time before the complete tables, each
  matched to its game ID by name and category. Items whose name several IDs share are left out, except Red Potion,
  whose page names its ID.
- **Nothing else reads it.** Deleting the file changes no reading, value or event; only the links become None
  (`tests/test_game_tables.py`).
- The owner is asking NiaDB, who run meowdb.com, for permission (2026-12-06). If they refuse, the file is deleted.
  Credit: item pages and numbers from meowdb.com (NiaDB), https://meowdb.com/reuse.

## Bringing the tables up to date

After a game patch, once OSMS has updated its files:

```
.venv/bin/leafpeek tables update
```

It downloads OSMS's `meta.json`, `items.json`, `cash_shop.json` and `maps.json`, refuses any file whose sha256 or
record count differs from `meta.json` or that lacks a field the tables use, rewrites the two tables, and prints the IDs
added and removed and the names changed. `--from FOLDER` reads files already downloaded instead. It never touches
`meowdb.json`. Review the changes, run `.venv/bin/pytest`, and commit the tables.

LeafPeek never fetches anything while it reads the game.

A name that `leafpeek run` sees and the tables lack is listed by `leafpeek items` under "not in the tables". Update the
tables first; a name that is still missing afterwards is missing from OSMS's data.
