# Descriptions: use a name's (M), (F) and (+N) endings: strip them before the real-name check, and tell the male and female versions of an item apart

## What and why

Two requests about the endings the game writes after an item's name in its description ("(M)" or "(F)" for equipment
only one gender can wear, "(+N)" for equipment improved N times), merged into one item on 2026-12-14 because both change
how the description reader handles those endings.

1. **Tell the male and female versions of an item apart.** Some pieces of equipment have a male and a female version
   under one name, with two game IDs, so a description of them gives no single ID today
   (leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source).
   The description shows "(M)" or "(F)" after such a name. If OSMS's data, or the ID ranges (1040xxx and 1041xxx), say
   which version is which, the description could give the one ID.
2. **Keep the check of real names working for gendered and improved items.** When a description's name can be read two
   ways (a point and a comma look alike), the reader keeps only the readings that are real item names. It checks the
   whole text, " (F)", " (M)" or " (+N)" included, which no item name has, so for such items every reading is dropped and
   the description is unreadable. Only the Windows letters strip the endings first. Strip them before the check with
   every set of letters. Found by reading the code; not yet seen in a recording.

## Product changes

- A program reading a description of a gendered piece of equipment whose name both versions share gets that version's
  game ID instead of none.
- A description whose name reads two ways and ends in (M), (F) or (+N) is read instead of being unreadable.

## Out of scope

- Telling the two versions apart anywhere else (inventory, shops, gain messages): only descriptions show the gender.
- Other names that several items share (two Red Potions, Leaf), which no ending tells apart.

## Constraints

- LeafPeek never guesses between items (design 6.4): an ID is given only when the description and the tables leave one.
- Read-only rules of the game's Terms of Service (design section 2); the tables come only from OSMS's files.

## References

- leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source:
  where the shared names and the "no single ID" rule come from (its spec's Non-goals left this out).
- leafpeek.work/2026-12-06-keep-descriptions-check-of-real-names-working-for-gendered-and-improved-items: the second
  request, merged in (its text is in this item's comments).
- `leafpeek/builtin/descriptions.py` (`_name`, around lines 138-155): where the endings are read and the check is made.
- docs/game-data.md, "Names that several items share".
- Asked: no person to ask in this autonomous run; written from the two filed requests and the code.
