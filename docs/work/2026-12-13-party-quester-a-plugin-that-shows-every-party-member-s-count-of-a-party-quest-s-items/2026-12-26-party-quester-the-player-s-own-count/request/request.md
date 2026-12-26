# Party Quester, part A: the player's own count

## What and why

A new plugin, "Party Quester". In a party quest's stage that asks for items, it shows how many of them the player holds. Nothing is sent to anybody.

It is the ground for part B, the party's counts: a count that is wrong here would be wrong for everybody there.

## Product changes

- **New:** the plugin, with a card on the game and on the web page's Overview. It is there only on the maps of a stage that it knows.
- **First stage:** Forgotten Hollow's party quest, the map "Hidden Street, The Dimlit Path", the item Glowing Dust.
- **Changed:** the inventory's reading says of an item with a shared picture which items it can be, and its number.
- **Changed:** the map's name reads there with the minimap fully open.

## Out of scope

- The other members' counts and the party's total (part B).
- Kerning City's party quest, until pictures of it exist.

## Constraints

- A wrong count is worse than none.
- A count that something covers, or whose window is closed, is shown with its age, never as new (the parent's section of 2026-12-24).
- How many a stage needs comes from the owner's pictures or from OSMS's data, and from no guide (the owner, 2026-12-26).

## References

- The parent item: the owner's description of both quests.
- `spec/inventory-and-npc-shop.md` of `2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop`: when a remembered place no longer holds.
- The captures `capture-20261213-174125`, `-174133` and `-174140`, on the Windows PC only: the one stage of which there are pictures.

## Added 2026-12-26: the owner's answers

- **Players first get this together with part B.** It is built first, as an item of its own, and not given out alone.
- **Both quests** from the start, Kerning City's too.
- **No new pictures of the quests for a while.** Nothing may wait for them, and what rests on a guess is marked.
- It must work where part B will run: in the browser that reads the game for the official site.
- The minimap's title is mended by another item (branch `minimap-wreath`).
- **The helper for covered slots** goes to the item on market values beside the inventory.
- **Pictures of Coupon and Pass from OSMS's icons:** asked, not answered yet. Both ways are planned, with typing as the fallback.
