# Spec: the tables are looked up with curly and straight apostrophes taken as one

Line numbers are of main at 44868084.

## Capability changes

- `leafpeek.capabilities/reading/more-panels`: its gaps say what is not known about these two titles.
- `leafpeek.capabilities/game-data/maps`: a map is found with either apostrophe.

No taxonomy change.

## Problem

Two maps in the table have a curly apostrophe (U+2019) in their name: "Zelya’s Home" (80004600) and "Road’s End" (80004700), both
on Hidden Street. Five items have one too: Nyroth’s Mystery Deco Box, Zelya’s Bronze, Golden and Platinum Statue, and
Hearthkeeper’s Lantern. No other character outside plain ASCII is in either table.

Every letter set LeafPeek has holds only the straight apostrophe. A reading such as "Zelya's Home" therefore never equals the
table's name (`leafpeek/tables/maps.py`, `titled`; `leafpeek/tables/items.py`, `named`, `identify`, `known`, `shown_anywhere`).

## What is not known

How the game draws the curly apostrophe has not been seen. There are two cases:

- It looks like the straight one: these names now read.
- It looks different: the reader still finds no letter for it and gives nothing, as today. The letter must then be learned.

The collection task `tasks/minimap-curly-apostrophe.yaml` asks for a picture of each form of the minimap in one of the two maps.

## Goals

1. A title or item name read with a straight apostrophe finds the table's record.
2. What is given then is the table's own spelling, so that the same item has one name in every list.
3. The tools that learn letters work with the straight apostrophe only, as the letters do (round 2).
4. A name typed by a person is found with either apostrophe (round 2).

## Non-goals

- Learning a letter for the curly apostrophe, which needs the picture.
- Changing the tables, which keep the names as their source writes them.

## Design

- `leafpeek.tables.straight` turns curly apostrophes into straight ones. The two tables' indexes are keyed by that form, and every
  lookup puts the name asked for into it first.
- The full minimap's letters are matched against the titles in that form (`minimap._full`).
- NPC shop rows and descriptions give the found item's own name. Player shop rows and gain events already did.
- A browser's gain messages are found by drawing the known names; the curly one is drawn as a straight one.

This is safe because no two names become the same by it: 377 titles, 5,261 names with their category and 5,250 names alone stay as
many. A test checks this, so a later table that breaks it is noticed.

The items are done too, not only checked, because the fault and the fix are the same and lie in the same tables.

## Learning letters (round 2)

A read shop row now gives the table's spelling, and that name is what `leafpeek description-font` learns letters from.

Measured before the fix, with the description lines of Zelya's three statues drawn over read rows: the tool learned a curly
apostrophe. Its ink was the same as the straight one's. With two such letters in a set, every name with an apostrophe has two
readings ("Fire Boar's Tooth" too), and a name with two readings can be left unread.

- `descriptions.shown_forms`, which says what a name line shows, now gives straight apostrophes. Every name the tool learns from goes
  through it: from pictures, kept samples and committed lines, also samples kept earlier. So this one place is enough.
- It also keeps the rule that a letter needs two different names: one name in two spellings had counted as two.
- `descriptions.candidates` gives the table's spelling for either apostrophe, whole or shortened. A sample of one line is then kept
  once, whichever way its row gave the name. Samples over an unread row of these items were refused before, and are now kept.
- `leafpeek minimap-font` accepts a title typed with either apostrophe, and would have learned a curly one from the curly title. It now
  learns from the straight form.
- `tools/learn_pictures.py` learns no letters. It compared a shop row's name with the name a picture has in `pictures.json`, partly
  typed by hand. The two spellings counted as two items, and the picture lost its name. It now takes them as one.

If the game turns out to draw the curly apostrophe differently, these places must change together with the letters.

## Where else names are compared (round 2)

Every comparison of a read or typed name in `leafpeek/`, its plugins and `tools/` was looked at.

Changed:

- `leafpeek items --find` (`leafpeek/tools/items.py`): items, maps and streets.
- The Market Analyzer's search (`prices.search`): a typed name against the scanned ones, which have the table's spelling.
- `SeenItems.picture` (`leafpeek/tables/seen.py`): a picture's name kept from before the table had the item has the straight
  apostrophe. The table's name counted as a second item, and the picture lost its name. The kept spelling stays as it is.

Needed nothing:

- `verdict._matches` (the Market Analyzer's check of which row a description is under) and `equipment.of` and `equipment.named`, which
  `leafpeek price` uses too. They concern only equipment and its scrolls, and none has a curly apostrophe. A test fails if a table
  refresh brings one; these places then need `straight`.
- `SeenItems.add` and `waiting`, `helpers/gains.py`, `engine/learning.py`, `player_shop.py`, `inventory.py`: they look names up through
  `items.known`, `identify`, `named` or `shown_anywhere`, or compare two names from one source.
- The Market Analyzer's visits and store: both names come from rows, which have the table's spelling.
- The Progression Tracker counts gained items by the name in the event, which is the table's.
- The Debugger, the Development plugin and the other scripts in `tools/` compare no item or map names.

## Acceptance criteria

1. Both titles, drawn on the minimized bar with a straight apostrophe, give their map. So does "Road's End" on the full minimap.
   "Zelya's Home" cannot be drawn there, since the full title's letters have no Z yet.
2. The five items are found by either spelling, whole and shortened, and every list gives the table's spelling.
3. No two names of a table become the same.
4. On every recorded frame, no reading changes.
5. Learning from rows or titles with these names gives no curly letter, whether or not the straight one is known already (round 2).
6. `leafpeek items --find` and the Market Analyzer's search find these names typed with either apostrophe (round 2).

## Risks

- A table refresh could add two names that differ only in the apostrophe. Criterion 3's test then fails.

## QA plan (for the orchestrator to post)

One product change, which shows only in these two maps and for these five items.

- Scenario, only if the owner happens to be in one of the maps: the Debugger's map label shows its name. The collection task asks
  for the pictures at the same time.
- Elsewhere: map names and item names as before.
