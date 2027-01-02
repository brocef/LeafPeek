# The game's items and maps

LeafPeek ships complete tables of MapleStory Classic World's items and maps, so that any program built on it can
name every item and map the game shows, not only those someone happened to see (design section 11).

| File | What it holds |
| --- | --- |
| `leafpeek/tables/items.json` | Every item: its ID, name, category (Equip, Use, Setup, Etc or Cash), sub-category, whether the Cash Shop sells it, a mark where all the IDs of its name agree, and what an NPC shop pays for it, where that is known (below). |
| `leafpeek/tables/maps.json` | Every map: its ID, name, street, region, and whether it is a town. |
| `leafpeek/tables/equipment.json` | Every piece of equipment's gender, standard stats and slot count, and every equipment scroll's effect, success rate, destroy rate and the kind of equipment it is for. |
| `leafpeek/tables/shared-icons.json` | The names that several items have and whose items all have the same icon, with their IDs; and the IDs of the items of each icon that items of different names have. See "The items' icons" below. |

`leafpeek items` shows where the tables come from and how many records they hold; `leafpeek items --find <text>` looks
items and maps up by name. Programs use `leafpeek.tables.items` (`named`, `identify`, `by_id`) and
`leafpeek.tables.maps` (`by_id`, `titled`), and `leafpeek.tables.equipment` (`of`, `scrolls_for`, `kind_of_type`). The
minimap's reader gives a map only when `titled` has its title. Two maps and five items are written with a curly
apostrophe ("Zelya’s Home"); names are looked up with it and the straight one taken as the same
(`leafpeek.tables.straight`), and the table's spelling is given back. `leafpeek items --find` takes either too, and the tools
that learn letters use only the straight one. The three tables carry one generation id, and are used only
when all three have the same one (below).

`items.osms_url(id)` and `maps.osms_url(id)` give the page of an item or a map on OSMS Data Explorer's site, which `leafpeek items --find` prints. The
address is made from the game's ID, in the form that the site's own "Copy link" button gives. An ID that the tables lack gives None.

## Source and credit

**Data from OSMS Data Explorer (https://osmsdataexplorer.com), CC BY 4.0**
(https://creativecommons.org/licenses/by/4.0/). The licence is at
https://osmsdataexplorer.com/data/api/v1/LICENSE. OSMS takes its data from the game client; the client build and the
date of each file are kept in each table's `about` block.

**What was changed** from OSMS's files (`items.json`, `cash_shop.json` and `maps.json`):
- Only IDs, names, categories, sub-categories, streets, regions, whether a map is a town, and whether an item is sold in
  the Cash Shop are kept, and what an NPC shop pays for an item. Descriptions, stats, pictures, links, portals and everything else are left out.
- **What an NPC shop pays the player for one** (2026-12-28) is kept as `npc_price`, from the `price` in `items.json`; more under "What an NPC shop pays", below.
- Names and streets have spaces and line breaks at their ends removed. Records with no name are left out (212 Cash
  Shop records, in the files of 2026-11-18 and in those of 2026-12-09); their number is recorded.
- An item's category is taken from the first digit of its ID (1 Equip, 2 Use, 3 Setup, 4 Etc, 5 Cash), which is the
  inventory tab it goes in. For OSMS's `items.json` this is always the category OSMS gives. Cash Shop equipment, whose
  IDs start with 1, is therefore Equip; the game keeps it in the inventory's decoration tab (seen by the owner,
  2026-12-06).
- The two item files are joined into one table.
- An item gets the mark `one_item` when several IDs have its name and their records agree ("Names whose IDs agree", below). It is an
  answer worked out from the fields that are left out; the fields themselves are not kept.
- **In their own table, `equipment.json`** (2026-12-14), from `items.json` only: each piece of equipment's gender, slot count
  (OSMS's `tuc`; null for the 7 records without one) and standard stats, and each equipment scroll's tier, success and
  destroy rates (as fractions) and effect. Stats are named as the game's descriptions name them (`incDEX` DEX, `incPDD`
  Weapon Def., `incCRT` Critical Rate, ...), and stats of 0 are left out. A scroll's kind, the first three digits of the
  IDs of the equipment it is for, is its ID without the last two digits, less 20300. Requirements, attack speed and the
  rest are left out. One stat written as text in the files of 2026-12-09 (Ribboned Pig Headband's `incPDD` "26") is read as
  its number.

### One item on each line

**In `items.json` each item stands on a line of its own, with its `id` and its `name` first.** This is a promise and not only for the look of a change in Git: the plugin kit finds an item by its line and reads that one alone
(`web/plugin-kit/src/items.ts`). All of the more than 5,000 as objects took each plugin some 7 to 18 MB in the browser. `cargo dev tables update` writes it so, and a test holds the file to it. In another form the kit reads the whole table
once and gives the same answers, with that memory.

**A web page gets the same tables in letters of one byte** (`oneByte` in `tools/plugin-files.mjs`): the few others, such as the curly apostrophe, are written as `\u2019`. The files here stay as they are.

### What an NPC shop pays

`npc_price` in `items.json` is what the player gets for one item in an NPC shop, in mesos. It is not what such a shop asks. Only a record that has one has the field: 2,121 in the files of 2026-12-09.

- **Which records have none:** those without a `price`, or with null or 0 (88), and those that OSMS marks `notSale: 1` (126, of which 113 have a price, for 111 of them 1 meso). An NPC probably refuses the marked ones. Those
  marked `quest: 1` have none either (175, of which 135 have a price, such as 1 for Maria's Letter; 6 of these are marked `notSale` too).
  **Neither was tried in the game,** so LeafPeek gives no price for them until somebody has seen what a shop pays. Records of `cash_shop.json` never have one, since the Cash Shop's prices are not in mesos.
- **What is taken:** a whole number from 1 to 999,999, also where it is written as text (Pink Jester, "1800"). Anything else stops the update and names the record. The highest is 38,000. The upper bound is there because the Market
  Analyzer's line on the game has no room for more.
- **Several items of one name:** `npc_price` in `rust/reader/src/tables/items.rs` gives a price by name only where all items of that name have the same. 14 names do not: Blue Moon, Hero's Gladius, Lie Detector Test, Jr. Sentinel
  Shellpiece and Old Gold Watch, and 9 that an item of the Cash Shop shares, such as Leaf.
- **Throwing stars** (IDs 2070000 to 2070010): the game pays this for the stack, and more for each star in it. The table has the first part alone.
- **How it is known** (2026-12-28): in the owner's two recordings with an NPC shop, 51 of the 55 items on the player's side had exactly this price, and none of the 16 that the shop sold. The other four: Arrows for Bows and Arrows for
  Crossbows, for which the game shows 0 and OSMS has no price; and two throwing stars, Kumbi (1,500 here, 1,527 in the game with 44 stars and 1,920 with 700) and Mokbi (1,000 here, 1,000 with 0 stars and 1,350 with 700).
- **Stats and scrolls do not change it** (the owner, 2026-12-28).
- **Who uses it:** the Market Analyzer, in the player's own shop ([bundled-plugins.md](bundled-plugins.md)).

**The game's names are © Nexon.** No licence here covers them. LeafPeek is not made or endorsed by Nexon.

## The items' icons

**Item icons: the game's artwork, © Nexon.** No licence here covers them, and LeafPeek does not ship them.

- **Where they come from:** LeafPeek's host downloads one when a table first shows its item, from
  `https://osmsdataexplorer.com/data/current/images/items/<the item's ID in 8 digits>.png`, and keeps it in `item-icons/` in the data folder. It may
  download it again after 30 days. The setting `item_icons` turns this off. Design section 2 has the rules.
- **What is kept:** a new PNG file that LeafPeek writes from the picture's pixels, not the file that arrived. All icons together take about 6 MB.
- **What depends on them:** nothing but the picture beside a name. They are not the pictures LeafPeek recognises items by, which are cut from
  recordings (docs/items.md).

**Which icon a name gets.** `leafpeek.tables.icons.find(item)` takes an ID or an exact name and gives the ID whose icon shows it, or None unless the
picture is certain. Of the 115 names that several IDs have, 56 have one picture (both Red Potions); the others, such as Leaf, get none.

- `shared-icons.json` lists those 56 with their IDs, and the commit it was made from. It holds no picture.
- Under `pictures` it lists the 124 icons that items of different names have, each as the IDs of its items. By it LeafPeek knows when a picture does not say which item
  is in an inventory slot (docs/items.md, "Pictures that several items share").
- A name is used only when the list has every ID that `items.json` has for it. An old list can hide an icon but never show a wrong one.

## Names that several items share

Some names belong to more than one ID: the male and female versions of a piece of equipment, two Red Potions, or Leaf,
which is both an Etc item and a cash hat. A reading still names the item, and gives:
- `id` only when one ID has the name in the categories the reader can tell (an inventory tab, a shop's own tab,
  whether a description shows equipment);
- otherwise `id` None (`items.named(...).ids` lists every candidate).

Equipment scrolls are one such case: the tables hold 218 equipment-scroll IDs under 208 names, since ten Lesser scrolls
have two IDs each ("Topwear DEF Scroll: Lesser" is 2040400 and 2040412, and so on), and a reading of one of those names
gives no single ID. These counts are the same in OSMS's files of 2026-11-24 and of 2026-12-09.

**The male and female versions.** Eleven names belong to a male and a female version of a piece of equipment (Red, Blue
and Black Cloth Vest; Green, Blue and Red Bennis Chainmail; Dark Shadow; Red, Blue and Black Cloth Pants; Dark Shadow
Pants). An item's description shows "(M)" or "(F)" after the name of equipment only one gender can wear, and the game's
ID says which version is which: its digit for thousands is 0 for the male version and 1 for the female one
(`items.gender`; 1040010 is the male Red Cloth Vest, 1041011 the female). So a description that shows "(M)" or "(F)"
gives the ID of that version (`Item.of_gender`), and none when no ID of the name, or more than one, has that gender.
- Evidence (2026-12-14): each of the eleven names has one ID with each digit, in one sub-category; of the game's own
  equipment, only tops, bottoms and overalls have the digits 0 and 1 (a few of them 2, for both), and every other kind 2
  or 3; Cash Shop equipment has 2, 5, 6 or 7 (checked by the tests of version 0.3). Every description
  with "(M)" or "(F)" in the owner's Mac recordings agrees (Dark Master Sergeant (M) 1040032, Blue Shark (F) 1041037,
  Red Sauna Robe (F) 1051004, Dark Avenger (F) 1051016, Sky Sneak Pants (F) 1061039), and no other name read there has
  an ID with the digit 0 or 1. OSMS's files were not needed for it, and the tables keep no gender.
- A description without an ending is not taken to mean the item is for both: Blue Moon, an earring (1032011) and a
  female top (1041078), gives no ID unless "(F)" shows.
- Eight Cash Shop items have "(M)" or "(F)" in their own name (Dark Force Horns (M), Dark Force Mail (F) and others);
  a description of one is read with that whole name and no gender.
- Only descriptions show the gender; inventory, shop and message readings of these names still give no ID.

The game's messages shorten long names ("Horny Mushroo..."). A shortened name names an item only when exactly one name
in its category begins with it. LeafPeek never guesses between items (design 6.4).

### Names whose IDs agree

14 names have several IDs whose records in OSMS's files are the same in every field but the ID and the picture's address: Red Potion,
Blue Potion, Elixir, Compensation Box, Maple Leaf, Dark Marble, The Proof of a Hero, Encrypted Document, Old Ring, Omok Table, and the
Omok Pieces Slime, Mushroom, Pig and Octopus (files of 2026-12-09). Their records have `"one_item": true`.

- **Who uses it:** `equipment.shared` answers "one item" for them, and the Market Analyzer's web page then does not say that the prices can
  be of different items. The percent beside a shop row does not depend on it.
- **Every field counts,** one that OSMS adds later too. A single difference, even in the wording of a description, means no mark. No mark
  says nothing: it does not mean that the items differ.
- **Equipment never gets it.** The Cash Shop's records of equipment say so little that 39 names of it agree as well, most of them with an
  empty description.
- **What it does not show:** OSMS's pictures of the IDs were not compared, and the game could treat two IDs differently in a way OSMS does
  not list.

## Where each table's content comes from

| In `leafpeek/tables/` | Source |
| --- | --- |
| `items.json`, `maps.json`, `equipment.json` | OSMS Data Explorer's data files, by `cargo dev tables update`. |
| `shared-icons.json` | The file list of OSMS's public repository, by `cargo dev tables icons`. |
| `pictures.json`, `item-pictures/` | The owner's own recordings of the game, and pictures that LeafPeek learned while the owner played. Every name in it is one of `items.json`'s. |
| `tier-icons.json`, `tier-icons/` | The owner's own pictures of player shops. |

**Nothing from NiaDB.** LeafPeek holds no data of NiaDB (meowdb.com), and needs no permission of theirs (the owner's decision, 2026-12-26). A link to a page of theirs would
be allowed, but none is used. A table of links with 106 of their item numbers was here from 2026-12-06 to 2026-12-26; release 0.1.0 still has it. The first item table,
of 110 items looked up there by hand, was replaced by OSMS's on 2026-12-06. A test of `leafpeek-dev` checks that nothing of LeafPeek's names them.

## Bringing the tables up to date

After a game patch, once OSMS has updated its files:

```
cargo dev tables update
```

Run it in `rust/`, in the working copy or worktree whose tables are to change. LeafPeek's program holds the tables, so build it again afterwards.

It downloads OSMS's `meta.json`, `items.json`, `cash_shop.json` and `maps.json`, refuses any file whose sha256 or
record count differs from `meta.json` or that lacks a field the tables use, rewrites the three tables, and prints the IDs
added and removed and the names and other fields changed. It also refuses, naming the record and writing no table, any
equipment or scroll it does not expect: a stat or effect key it does not know, a success or destroy rate, effect, slot
count or standard stat out of bounds, an equipment scroll's ID without a scroll block or a scroll block on another record,
a scroll for a kind of equipment the file does not have (pet equipment, 180, is the one allowed), or two scrolls of one name
with different effects.

The three tables are written beside their places first and moved in one after another. Each carries the run's
**generation id**, the sha256 of the lines `<file name> <sha256 of its bytes>` for every OSMS file read; if a run is stopped
between two moves, LeafPeek refuses the tables, naming each one's id, until the update is run again. `git status` shows a
half-finished run. `--from FOLDER` reads files already downloaded instead. Review the changes, run `cargo dev kit-answers`,
which writes the answers for the plugin kit's tests anew, then `cargo dev test`, and commit the tables.

**The list of shared icons** has a command of its own, run after `tables update`:

```
cargo dev tables icons
```

It copies the file list of the public repository that OSMS's site is made from (https://github.com/ohmi69/osms_datamine_dashboard) with Git, compares
the hashes of the icons' files, rewrites `shared-icons.json`, and prints the names added, removed and changed, and whether the shared pictures changed. No picture is downloaded.
`--from FOLDER` reads a Git copy of that repository instead.

While it reads the game, LeafPeek fetches nothing but item icons ("The items' icons", above).

A name that `leafpeek run` sees and the tables lack is listed by `leafpeek items` under "not in the tables". Update the
tables first; a name that is still missing afterwards is missing from OSMS's data.
