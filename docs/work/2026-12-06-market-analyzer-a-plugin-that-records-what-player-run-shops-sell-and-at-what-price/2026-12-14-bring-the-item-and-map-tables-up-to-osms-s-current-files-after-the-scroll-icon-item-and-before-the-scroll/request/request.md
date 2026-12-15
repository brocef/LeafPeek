# Bring the item and map tables up to OSMS's current files

## What and why

`leafpeek/tables/items.json` and `leafpeek/tables/maps.json` were made from OSMS Data Explorer's files of 2026-11-24
(items) and 2026-11-18 (Cash Shop): 2,353 records in OSMS's `items.json`. OSMS's `items.json` of 2026-12-09 holds 2,451.
Two reasons to bring the tables up to those files now:

1. **Items the game shows are missing.** The owner's report report-item-20261214-160818 (Mac, 2026-12-14 16:08, Free
   Market <4>, another player's shop) shows a first row "Manhole Cover", "1 for 699,999 mesos", with the item's
   description open. `player_shop.rows[0]` was None and the description's `id` was None. Both lines of the row read whole
   and right; the row is lost only because "Manhole Cover" is not in the item table. OSMS's current `items.json` has it
   (1092023, Equipment, Shield). Until the refresh that row is lost every time the shop is seen.
2. **The scroll-price item needs the newer file.** The scroll-price item
   (2026-12-14-market-analyzer-prices-a-scrolled-item-...) builds an equipment-and-scrolls table from OSMS's `items.json`,
   and that table must come from the same OSMS files as the item table. The refresh was step 1 of its plan; it is its own
   item so that what it changes in naming is checked on its own.

The request as first written said "208 equipment scrolls then, 218 now, two of which share a name". That is left as an
open question for spec to settle: whether 208 and 218 count names or IDs.

## Product changes

- Items and maps added to the game since the tables were made (among them Manhole Cover) are named wherever LeafPeek
  reads an item or a map: shop rows, descriptions, inventory, gain messages, the minimap.
- Names OSMS has corrected since then are read under the new name; IDs OSMS has removed are no longer named.
- A name that now shares a beginning with a new name may stop naming an item from a shortened reading ("Snowman Ca...");
  this is the existing rule (docs/game-data.md), applied to the new names, not a change of rule.

## Out of scope

- The scroll-price item's equipment-and-scrolls table (its own step 2, blocked by this item).
- The Windows check of the 45 dropped scroll rows (its own Windows item, which this item does not wait for).
- Any change to how names are looked up; `meowdb.json`, `pictures.json` and the tier icons are not made from OSMS.

## Constraints

- Use the project's own route: `leafpeek tables update` (docs/game-data.md, "Bringing the tables up to date"). Tables are
  complete from the bulk source, never added to as things are seen (design section 11).
- Keep the downloaded OSMS folder's files outside the repository, so the scroll-price item builds its table `--from` the
  same files.
- Read the printed changes and run the whole suite. A test that fails because a new name now shares a beginning with
  another (`items.identify`, `items.shown_anywhere`) is a real change in what is named: change its expectation only when the
  new answer is what docs/game-data.md's rule says, and otherwise report it on this item.
- Re-run the scroll-icon item's checks (`tests/test_tier_icons.py`), its criteria 4 and 5; check that every scroll kind
  still has four tiers. Re-check the male/female digit rule (`tests/test_game_tables.py`), the shortened-name lookups and
  the tests on recorded frames.
- Check that "Manhole Cover" names its row and gives the description its ID after the refresh.
- The commit message lists the counts added, removed and renamed.
- Order: after the scroll-icon item and the male/female item (both on main), before step 2 of the scroll-price item.
- Another builder is changing `leafpeek/builtin/player_shop.py` at the same time; this item does not edit it.

## References

- docs/game-data.md: the tables, their source and licence, the shared-names rule, and "Bringing the tables up to date".
- design section 11: why the tables are complete and from one bulk source.
- `leafpeek/tools/tables.py`: the update command.
- `tests/test_game_tables.py`, `tests/test_items.py`, `tests/test_tier_icons.py`: tests that pin facts of the tables.
- The scroll-price item and its plan (step 1, the refresh, moved here).
- This item's comment of 2026-12-14 21:10: the Manhole Cover report and its cause.
- Asked: no person to ask in this autonomous run; written from the filed request, the comment and the code.
