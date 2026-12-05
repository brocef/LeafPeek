# Spec: read the items, counts and prices in the inventory and in shops

## Capability changes

- `reading/inventory` (new, Partial): the open inventory's tab, items, counts and mesos. Only items whose picture is in LeafPeek's table have a name.
- `reading/shops` (changed): NPC shops anywhere in the picture, with the item counts.
- `reading/more-panels` (changed): mesos no longer wait for it.

## Problem

- Nothing reads the inventory. It shows only pictures and counts; names appear only in the description under the mouse.
- The NPC shop reader looks only in the middle of the picture (`leafpeek/builtin/shop.py:65`). The player can move that window, as in `auto-session-20261204-105026`, and then nothing is read. It does not read the counts either.

## Goals

A program can read, from the snapshot, the items, counts and mesos of the open inventory, and the items, counts and prices of an open NPC shop, wherever those windows are.

## Non-goals

- **Scrolled items.** An item improved with a scroll has the same picture and the same name in lists; only its description says "+6". The description is its own part ("the item the mouse is over").
- **Players' shops, the player's own included.** The only recording of one (`own-shop-open`) is blurred, so its letters and pictures are not exact. This needs a new recording.
- rows and slots scrolled out of view, the equipment window, and events for gained or sold items.
- Filling the table of pictures while playing. New items are added from recordings.

## Design

Measured on `auto-session-20261204-105026` (955 pictures), in pixels of the interface.

- **Pictures identify items.** An item's picture has exactly the same pixels in the inventory and in a shop. In 69 items with a name in a shop, no two had the same picture. A **fingerprint** is a short hash of the part of the slot that
  neither the count nor the clock of a time-limited item covers. `leafpeek/tables/pictures.json` says which item has which fingerprint. It holds no artwork.
- **Scrolls for equipment are left out of that table** ("Dagger Attack Scroll: …"), since several probably share a picture. This is an assumption; a wrong name is worse than none.
- **Counts** have exact colours per row and a black outline. A count is read only when fill and outline match, from the place where counts begin. The right edge of the slot, which a count of up to three digits never reaches, is part of the
  fingerprint: so a mouse pointer on the last digits makes the slot unreadable instead of the count shorter.
- **Finding windows.** A title or coin that never changes is searched in the whole picture by exact pixels. The search first looks for one rare colour, so it stays quick.
- **Values.** `inventory` is new; `shop` rows gain `count` and `id`. Like `shop`, it is not announced. A slot is empty, known, or unknown. An item that is not in the table and one under the mouse are both unknown, because one picture cannot tell them apart.

## Acceptance criteria

1. In every picture of `auto-session-20261204-105026` with the inventory open, each slot that is read has the item and count written down by eye for that tab (at least the first view of Equip, Use and Etc), and none has another item or a shorter count.
2. A slot under the mouse or a description is unknown, never empty or wrong.
3. The NPC shop is read at both places it has in that recording, with counts, and `sweatbottom-shop` still passes its test.
4. `inventory` and `shop` are not read in any sampled recording that shows none of them.
5. All built-in extensions together still take less than 50 ms for a picture of 2560 × 1440.

## Risks

- A picture that another, unseen item shares would get the wrong name. Return scrolls and potions all differ, so this is expected only for equipment scrolls.
- The inventory may have other sizes or a wider view that was not recorded.
