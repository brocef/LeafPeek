# Spec

## Capability changes

- **Changed:** `leafpeek.capabilities/helpers/gain-messages`: item names whose words have a lowercase l where the
  reader's guess put a capital I are read as the table has them.

## Problem

The gain messages' letters (`font()`, `leafpeek/builtin/gain_messages.py`) have no capital I, because it looks
exactly like a lowercase l, so every I is read as l. `with_capital_i` then guesses: an l starting a word becomes I,
and so does every l of an all-capitals word. "Blue One-lined T-Shirt" becomes "Blue One-Iined T-Shirt", and the
shortened "Pig Il..." becomes "Pig II...". Since the previous change, a name the item table lacks is not counted.

## Goals

1. An item line's name is tried with each l both ways (l and I); the one reading the item table has, in the line's
   category, whole or shortened (`items.known`), is the name read.
2. When the table has more than one reading, the line is not read at all, so no wrong name is ever given.
3. When the table has none, the name is `with_capital_i`'s guess as before, so it is still told as
   `item_not_in_table` and its picture is saved.
4. A name with more than 8 l's (256 readings) is left to `with_capital_i` alone; no name in the table has that many.

## Non-goals

Shop rows and item descriptions, which also use `with_capital_i`, are unchanged: they have their own checks against
the table. "Return Scroll to El Nath" was out of the request's scope, but goal 1 reads it too, since only "El" is in
the table.

## Acceptance criteria

1. Every name in the item table (5149), written with every I as l, is read back as itself.
2. Every shortened form of every name (each beginning of 4 letters or more followed by "...": 56904 counted once per name, 46524 different ones), written the same way, is read back
   as itself or not at all; never as another name.
3. Made pictures of "Blue One-lined T-Shirt" (Equip), "Pig Il..." (Equip), "Return Scroll to El Nath" (Use),
   "Iron Hog's Tooth" (Etc) and "Orange Potion" (Use) are read with those names.
4. When the table has two readings, `item_name` gives None.
5. A name the table lacks keeps `with_capital_i`'s guess.
6. Every existing test passes.

## Risks

- Speed: at most 256 table lookups for one line, each a dictionary lookup or a sorted search; the whole table's
  check takes 0.03 s.
