# Spec: an equipment scroll's picture is never given another item's name

## Capability changes

- Changed: `reading/learned-items`. A picture that every equipment scroll of one tier shares names no item, also when an item
  that is not a scroll has it too.

## Problem

Every Greater scroll in the owner's inventory is shown as "Blackbull's Deed to the Land" (`report-item-20261216-145524`, two
slots), while the description of the hovered one reads "Claw Attack Scroll: Greater".

### Was the deed paired wrongly?

Most likely not: the deed has the same picture as the Greater scrolls. This is worked out, not seen.

- A name reaches a picture in two ways only. A description under that name must show the picture's own pixels exactly
  (`_shows`, learning.py:266; 225 pixels for this picture), or a shop row with that name must show the same picture 3 times
  (learning.py:107-110). In both, the name and the picture come from the same frame (loop.py:191-192).
- No recording shows the deed. All 7,193 pictures kept in the data folder (recordings, tasks, debug) were read on 2026-12-18:
  the deed's name is in none, so the frame that gave the name is gone.
- The time in `first_seen` (2026-12-05 11:02) is the picture's, not the name's. The name came after 2026-12-06 21:11, when the
  complete item table arrived (commit 0db0007c). Until then the table lacked the deed, so reading its name would have put it
  in the file's list of names, and it is not there.
- Not checked: the deed's picture in OSMS Data Explorer, which would have to be fetched. The fix does not depend on it.

### Why the scroll's description did not correct it

The learner leaves out every name containing "Scroll: " before it looks at the picture, in descriptions (learning.py:85) and
in shop rows (learning.py:107), because scrolls share their pictures. So it never learns that the picture is shared.
`SeenItems.picture` takes a name away only when a second name comes (seen.py:116), and here the second name never comes. The
first item that is not a scroll and has the picture names every scroll of that tier, for good.

### How many pictures

- Four pictures can have this fault, one per tier. All four are in the owner's file. One has a name (Greater); Lesser,
  Intermediate and Chaos have none.
- No other of the 121 learned pictures (89 with a name) is a scroll's. Every name in the item table that contains "Scroll: "
  belongs to one of the four tiers, so there is no fifth.
- `tools/learn_pictures.py:78` leaves scrolls out the same way, so it could put such a name in the shipped table. It has not:
  none of the shipped pictures is a scroll's.

## Goals

1. A tier's picture never gets a name, whichever item it is seen with.
2. A wrong name already in a player's file goes away without the player doing anything.
3. The tool that fills the shipped table follows the same rule.

## Non-goals

- Naming a scroll in the inventory. Its picture tells the tier, not the kind.
- Naming the deed in the Etc tab, where no scroll can be. The deed loses its name there too; no name is better than a wrong one
  (design 6.4).
- Other names the learner shares between two items. Those are already handled when both names are read.

## Design

LeafPeek already ships the four pictures (`leafpeek/tables/tier-icons`), and the NPC shop already looks them up. The learner
does not use them. It will.

- `items.scroll_picture(slot)` says whether a slot's picture, cut as the inventory cuts it, is one of the four. In that cut the
  tier's 18 × 16 part is at rows 4 to 19, columns 10 to 27. This was found exactly for all four tiers on the owner's learned
  pictures, and a count starts below it.
- `SeenItems` marks such a picture as shared, with no name: when it is first kept, when it is seen again, and when the file is
  read. The file is corrected at the next save.
- `LearnedPictures`, which reads the file for `browser-app` and may not write it, gives such a picture no name.
- `tools/learn_pictures.py` leaves such a picture out.

**Considered instead:** letting a scroll's description or shop row count as a second name. It needs the player to point at a
scroll first, so a wrong name would be shown until then, and for good to a player who never does.

## Acceptance criteria

1. With the deed's description read over a Greater scroll's picture, before or after the picture is first seen in the
   inventory, no slot with that picture gets a name. The same after a shop row with the deed's name.
2. This holds for each of the four tiers' pictures, with and without a count drawn over the slot.
3. A `seen.json` with the deed's name on that picture, and `"shared": false`, names no slot from the first picture read, and
   after the next save the entry has `"name": null, "shared": true`.
4. `LearnedPictures` gives that same file's picture no name, and the file is left as it is.
5. An item that is not a scroll is still learned and named as before.
6. Over every recorded picture, the only names that change are those on the four tiers' pictures. Each changed name is looked at.
7. `tools/learn_pictures.py` adds no name for a tier's picture.

## Risks

- A game update that redraws the scrolls makes the four pictures out of date, and the fault could come back. Shortened scroll
  names in shops would then stop being named too, which shows it.
- The deed is no longer named in the inventory for a player for whom it was.
