# Name shortened item names in shop rows

## What and why

A shop row shows long names shortened ("Return Scroll - Nearest To..."). shop.py names rows with items.named, which needs the whole name, so a shortened row gets no item or ID. items.identify already names a shortened name when exactly one name of its category begins with it; shop rows could use it with the own tab's category, or any category for the stock.

This is about the NPC shop (`leafpeek/builtin/shop.py`). The player shop already looks a shortened name up as a beginning
(`items.shown_anywhere`) and, since the scroll-icon item (completed 2026-12-14), settles a shortened equipment scroll's tier
by the row's picture. An NPC-shop row whose name the game shortened should be named the same way: with its full name and,
when the name has one, its ID, and never as another item.

## Product changes

- A program reading an open NPC shop gets the full name of a row whose name the game shortened, and its game ID when only one
  item has that name, where today it gets the shortened text and no ID.
- A shortened equipment scroll row on the player's own side ("Dagger Attack Scroll:..."), which could be several tiers, is
  named by the tier its picture shows, as the player shop does, when the picture is known.
- Nothing is removed. A row whose shortened name could still be several items keeps its shortened text and no ID, as now.

## Out of scope

- Whole names that several items share (two "Red Potion"s): they keep no ID, as now.
- The player shop, gain messages, descriptions and the inventory.
- Changes to the item table files (`leafpeek/tables/items.json`, `tier-icons.json`): another builder is refreshing the item
  table at the same time.

## Constraints

- Never name a row as another item: an unsure row stays as it is today.
- `leafpeek/tables/items.py` may change only a little, if at all (the table refresh touches its neighbourhood).
- Measured on the owner's recorded NPC-shop frames, read only, before and after.

## References

- `leafpeek.work/2026-12-06-market-analyzer-a-plugin-that-records-what-player-run-shops-sell-and-at-what-price/2026-12-14-name-a-shop-row-whose-shortened-name-could-be-several-scrolls-by-its-icon-the-icon-shows-the-scroll-s-tier`:
  the scroll-icon item; its spec left the NPC shop out ("Other places that shorten names") and its comment points here.
- `leafpeek/builtin/player_shop.py` (`_row`): how the player shop names a shortened row today.
- `docs/items.md`, "The pictures of the scroll tiers": the four tier pictures.
- The owner's recordings with NPC shops (`sweatbottom-shop`, `auto-session-20261204-105026`, `sizes-lg-2026-12-03`): what the
  measurement is made on.
- Assumptions, written in the owner's place (autonomous run, 2026-12-14): the owner was not asked; the request is read from
  the item as filed and its comment.

## Origin

Found by the spec review of leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source (2026-12-06); behaviour from before that change.
