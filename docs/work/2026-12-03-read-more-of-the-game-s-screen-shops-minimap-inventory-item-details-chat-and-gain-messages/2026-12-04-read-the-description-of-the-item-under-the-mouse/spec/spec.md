# Spec: read the description of the item under the mouse

## Capability changes

- `reading/item-descriptions` (new, Partial): the name, +N, requirements and stats of the item under the mouse, and of the worn item that the game shows beside it.

## Problem

Nothing reads descriptions. An item that was improved with a scroll has the same picture and name in the inventory and in shops (`leafpeek/builtin/inventory.py`, `shop.py`); only its description says "(+6)" and shows its stats.

## Goals

A program can read, from the snapshot, what the visible descriptions say about equipment: name, +N, type, requirements, jobs, stats with what was added to them, and the remaining enhancements. For every other item it can read the name.

## Non-goals

- **The text** of items that are not equipment ("Restores 250 HP."), "Untradable", "Usable Until" and the success rate of scrolls.
- Remembering which slot of the inventory holds the improved item. The snapshot has what is visible now.
- Other languages, and descriptions of skills, maps and players.

## Design

Measured on `auto-session-20261204-105026` and `sweatbottom-shop`: 112 views of descriptions, in shops, the inventory and the equipment window.

- **Finding.** Each description has a small blue dot before its name. Its solid pixels always have the same colour, whatever shows through the dark background, so it is found anywhere in the picture.
- **Letters.** Names are Arial Bold at 14 pixels and values at 12, smoothed. Where a letter covers a pixel fully, the pixel has exactly the text's colour; only those are compared. Drawn from Arial with that rule, the letters read all 112 names.
  Labels are the Arial at 12 pixels that LeafPeek reads already.
- **Improved items** have an orange name that ends in "(+N)". "(F)" and "(M)" are part of the name as the game writes it, and are given separately, so that the name matches the one in lists.
- **All or nothing.** If any line of the stats cannot be read, there are no stats, since a missing line looks like a missing stat. Where the game shows "+36 (29 +7)", the sum must be right, or the line counts as unread.
- **Values.** `descriptions` is new: a tuple with one entry per visible description. The item under the mouse comes first, the worn one after it. Like `shop` and `inventory`, it is not announced.
- The table of pictures (`leafpeek/tables/pictures.json`) gains the items that descriptions in the recording name.

## Acceptance criteria

1. Every description in the two recordings whose name no other window or the mouse covers is read with the name that was written down by eye, and no other name is ever read.
2. For at least 12 pieces of equipment, +N, requirements, jobs and all stats equal what was written down by eye. They include a lowered stat, "Blood Avarice (+6)" and "Emerald Earrings (+2)".
3. No description is read in a sample of every other recording, unless the picture shows one.
4. All built-in readers together still take less than 50 ms for a picture of 2560 × 1440.

## Risks

- Types, stats and digits that were never recorded are unknown until they are. A description with one is read without stats.
- In the bold letters at 12 pixels, "c" and "o", and "l" and "I", have the same solid pixels. Types and speeds are therefore compared with a list.
