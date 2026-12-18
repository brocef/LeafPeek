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

## Acceptance criteria

1. Both titles, drawn on the minimized bar with a straight apostrophe, give their map. So does "Road's End" on the full minimap.
   "Zelya's Home" cannot be drawn there, since the full title's letters have no Z yet.
2. The five items are found by either spelling, whole and shortened, and every list gives the table's spelling.
3. No two names of a table become the same.
4. On every recorded frame, no reading changes.

## Risks

- A table refresh could add two names that differ only in the apostrophe. Criterion 3's test then fails.

## QA plan (for the orchestrator to post)

One product change, which shows only in these two maps and for these five items.

- Scenario, only if the owner happens to be in one of the maps: the Debugger's map label shows its name. The collection task asks
  for the pictures at the same time.
- Elsewhere: map names and item names as before.
