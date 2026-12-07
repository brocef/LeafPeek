# Spec

## Capability changes

- **Changed:** `leafpeek.capabilities/helpers/gain-messages`: an item name the table lacks is told as
  `item_not_in_table`, not counted.
- **Changed:** `leafpeek.capabilities/tools/overlay`: `leafpeek run` saves pictures of the message area.
- **Changed:** `leafpeek.capabilities/reading/learned-items`: names the tables lack are recorded only from shops
  and descriptions, no longer from gain messages.

*(Corrected after review round 1, which found that `reading/more-panels` had been named by mistake.)*

## Problem

`Gains._tell` (`leafpeek/helpers/gains.py:59-66`) emits `item_gained` for every item line, with `id` None when
`identify` finds nothing. The reader `_item` (`leafpeek/builtin/gain_messages.py:154-169`) starts a name after
the last 8 empty columns (`_first_column`, lines 172-180), so a line whose name's beginning is not found as ink
reads as a shorter, complete-looking line, such as "ur x1 earned. (Etc)". `learning.gained`
(`leafpeek/engine/learning.py:59-60`) then records the name as seen, and the tracker counts it.

## Goals

1. An item line whose name `items.known(name, category)` rejects is never told as `item_gained`, and so is never
   learned as a new name.
2. It is told instead as `item_not_in_table` (with `item`, `count`, `category`), once, like any line.
3. `leafpeek run`'s watcher saves a debug picture on `item_not_in_table`, saying what was read.

## Non-goals

As the request's out of scope.

## Design

In `_tell`, after the two-readings rule for faded names, check `known(line.item, line.category)`; when false,
emit `item_not_in_table` and mark the line told. `Gains.produces` gains the kind (not frequent). The watcher
subscribes to it and calls `_picture({"item": ...})`. `docs/design.md` and README name the new event.

## Acceptance criteria

1. A made line "ur x1 earned. (Etc)" gives no `item_gained` and one `item_not_in_table` with item "ur".
2. A shortened real name ("Lupin's Ban...", Etc) and a full real name are still told as `item_gained`.
3. A real name under a category that does not exist ("Orange Potion", "Etcc") is not told as `item_gained`.
4. No new name is added to the seen names for such a line.
5. The watcher saves a debug picture for `item_not_in_table`.
6. Every existing test passes, including the recordings counted once (`test_the_messages_of_a_recording_are_counted_once`).

## Risks

- A new item the game adds after the table was taken is not counted until the table is updated. The debug
  picture shows it.

## Amendment (2026-12-07, after the request's Added section)

4. The reader gives a second value, `gain_unread`: the places (0 = newest) of lines that no pattern read but that
   end in a fresh bracket (strength at least 0.85, ink and its shadow as the game draws them). It is not announced.
5. The pictures are of the message area alone (`debug.save_area`), with the area's place in the JSON beside it:
   always for `item_not_in_table`, and at most once a minute for `gain_unread`.

Added acceptance criteria:

7. A fresh line of another kind ("Your pet earned a reward. (Etc)") is in `gain_unread`; a fresh line is always
   either read or in `gain_unread`; a faded line and an empty background are in neither.
8. The area picture holds exactly the area's pixels.
9. The watcher saves the area for every `item_not_in_table`, and for `gain_unread` at most once in 60 seconds.
