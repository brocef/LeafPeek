# Spec: player-shop rows whose name could be several items

**Recommendation: close this item without a code change.** No recorded row has the fault, and no row's picture could settle it today.

## Capability changes

None. `reading/player-shops` already says that a shortened name is read only when one item fits it.

## Problem

A player-shop row shows a name and no category. `items.shown_anywhere` (leafpeek/tables/items.py:134) looks it up in every category:

- a whole name that several categories have gives the row its name, with no ID and no category;
- a shortened name that could be several names leaves the row unread.

Both follow the rule that LeafPeek never guesses between items (design 6.4). The question is whether the row shows enough to decide.

### What was measured (2026-12-19)

- All 7,559 PNG pictures kept on the Mac: the data folder's recordings, tasks, debug and other picture folders, and the repository's tests and docs.
- 1,393 of them show a player shop whose coin is in view, with 8,356 rows. Most are the owner's own shop, seen again and again: there are only 44
  different listings (name and price).
- The Market Analyzer's own records, opened read-only: 457 listings of 274 names, from 63 visits on 2026-12-08 and 2026-12-14.

### Where a shop cuts a name

- A name is shown whole when it is at most 150 columns wide in the game's letters. Otherwise the shop shows as many letters as fit in 150 columns
  together with "...", and no space before the dots.
- All 10 shortened rows of the Mac's recordings fit this exactly. The widest whole name seen is 150 columns, the narrowest shortened one 151. The
  shortened names of the Windows measurement (`tests/fixtures/windows/tier-icons/dropped-rows.json`) fit it too.

### Which names could be several items

Worked out for all 5,250 names of the table, with the Mac's letters. 62 names hold a character the font lacks, so a row of one is not read at all.

| What the shop shows | How many | Names |
|---|---|---|
| A whole name in several categories | 10 | Free Spirit, GM's Blessing of Wind, Hero's Gladius, Inkwell's Blessing, Leaf, Maplemas Wreath, Moon Bunny's Rice Cake, Pepe Beak, Red Snail Invasion, Ribbon Pig Invasion |
| A shortened name of one name in several categories | 1 | Orange Mushroom Invasion |
| A shortened name of several names, in several categories | 7 | Green and Red Christmas Recharger Chair (each with its coupon), Frieren Outfit Set (Ringlets) and (Sleep), MapleStory Community VI..., MapleStory Fest 2026 Ch... and La... |
| A shortened name of several names in one category | 12 | Adventurer's Journal - Pa..., Alternate, Away and Home Wildcats Baseball..., Blue Celebration Hanbok..., Kerning Engineering Sch..., MapleStory Fest 2026 Gift... and Sp..., Maplemas Wooden Doll (..., Maroon Chinese Undead..., Orihalcon Master Sergea..., Ticket to Construction Site... |

- That is 30 in all. With the Windows letters there are 30 too; one form differs (Basic instead of Away Wildcats Baseball...) and one is cut a letter earlier.
- The 16 shortened scroll names that could be several tiers are not counted: the tier's picture already settles them.
- The shorter clashes in the request (Checkered Resort Shirt, Maple Snail and the others) cannot happen: the shop shows those names whole.

### How many recorded rows have the fault

**None.**

- 8,314 of the 8,356 rows were read with an item. The other 42 are rows of the owner's own shop with something over them.
- No row was left unread for its name, and none was read without a category.
- None of the 274 names in the Market Analyzer's records is one of the affected names. It records only rows that were read, so it can show the
  absence of the first kind (a name with no category), not of the second (unread).
- The Windows measurement of 2026-12-14 found 45 rows dropped for their name. All were scrolls, and all are read now. Those recordings are not on the Mac.

A different case is left out here: 93 whole names are several IDs of one category (Elixir, Blue Potion). Their rows have a category and no ID. 7 of the
457 recorded listings are like that.

### Whether the picture could settle it

Not for any of the 30.

- The shipped table has 105 pictures, the learned ones 121 (89 with a name). Together they name 191 of the 5,250 names.
- Of the affected names, only **Leaf** has a known picture, in the shipped table. That table gives a name, not a category, so it does not say which Leaf.
- For the 20 shortened names, not one candidate has a known picture. For none of the 30 are all candidates' pictures known.
- A known picture would not match as the reader stands. A player shop draws an item 1 or 2 rows higher and 1 to 4 columns further right than the
  inventory does, differently for each item. All 15 items on the Mac that have a known picture, and one on Windows, missed it at the reader's cut
  and matched it exactly when the cut was moved.

### Whether the row shows the category in another way

- The window has no tabs and no mark of a category. The items of all categories stand in one list.
- "N for" does not help: 447 of the 457 recorded listings are 1 per bundle. Larger bundles were seen for Use and Etc items only, which cannot tell
  those two apart.
- The stock says a little. All 282 recorded equipment listings had at most 1 in stock, while Etc and Use items had up to 200 and 700. So more than 1 in stock speaks against
  equipment. One in stock, which the 9 Setup and Cash listings had too, says nothing. It could help at most the names that are equipment and something else
  (Maplemas Wreath among them), and never the chairs and their coupons.

## Goals

1. Decide, from numbers, whether a rule is worth having.

## Non-goals

- Any guess between items, such as the likelier one.
- Learning the pictures of these items for their own sake.

## Design

No change now.

### The rule, if it is ever needed

A picture names the row only when the pictures of **all** the items it could be are known, all differ, and the row shows exactly one of them.

- Knowing one candidate's picture is not enough. Two items can share a picture, and the item table holds no pictures, so nothing says that an unknown
  picture is different. The scroll tiers show that sharing happens.
- So the answer to "how does the rule know that the picture cannot be another candidate's" is: only by knowing every candidate's picture.
- It needs three things that do not exist: pictures kept by item ID instead of by name, a search for the shop's own place of each picture, and the
  pictures of both candidates. For the chairs that means four pictures that nobody has recorded.

### Considered and left out

- **A shortened name cannot be a name that fits whole.** This needs no picture and guesses nothing. It would settle 4 of the 30: the Blue Celebration
  Hanbok Dress, the Orihalcon Master Sergeant Kilt and the two Frieren coupons. None has been seen in a shop, and the rule would add the 150 columns as
  something to keep right. If one of the four turns up, this is the rule to add first.
- **More than 1 in stock is not equipment.** It settles only some rows of some names, and rests on what was seen, not on something the row says.

### When to open it again

When a recorded or reported shop row is one of the 30. A report's picture would also give the first of the missing pictures.

## Acceptance criteria

1. The item is closed with this spec as the record, and no file outside the item's folder changes.

If a rule is wanted after all, this spec needs new criteria first.

## Risks

- **The sample is small**: 44 different listings in the Mac's pictures and 457 recorded ones, with 52 of the 63 visits on one day. No visit in the Market Analyzer's
  records is later than the new item tables. Whether the Christmas items are sold more at this time of year is not known.
- **The fault is silent.** An unread row of a chair is not recorded, so the Market Analyzer misses the listing. It never shows a wrong one.
- **The two Maplemas Wreaths** would stand under one name in the Market Analyzer, with their prices mixed. None has been recorded.

## QA plan

Nothing for a player to check: nothing changes.
