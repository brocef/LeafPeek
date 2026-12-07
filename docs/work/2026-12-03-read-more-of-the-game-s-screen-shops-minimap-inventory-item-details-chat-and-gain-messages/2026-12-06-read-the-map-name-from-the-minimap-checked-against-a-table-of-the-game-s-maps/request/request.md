The project owner (2026-12-06): "the core engine should have knowledge of all the maps in the game and should be able to
read them from the minimap in the top-left."

What is wanted:
- The core knows the game's maps. This is done by `leafpeek.work/2026-12-06-ship-complete-tables-of-the-game-s-items-and-maps-taken-in-bulk-from-a-comprehensive-source`:
  `leafpeek/tables/maps.json` holds all 364 maps from OSMS Data Explorer, and `leafpeek.tables.maps.titled(street, name)`
  gives every map with a minimap title (`docs/game-data.md`). This item reads the title and checks it against that table.
- A built-in minimap panel and reader. They find the minimap in the top left and read the map name in its title, then
  offer it to plugins as a value, `map_name`, with `value_changed` events when the player changes map.

What the design already says:
- Design 6.5 lists "Minimap: map name" as a built-in reader.
- Design 6.4: the map-name reader runs only when the title area changes, or every 30 seconds.
- Design 11: every map is in the table, which is used to check readings.
- `docs/findings-m0-situations.md` rows 17 and 89: the name box changes size from map to map, and the minimap can be
  closed or covered.
- The capability `reading/more-panels` ("Read the minimap and party list") is Missing.

Assumptions, to be confirmed in the spec:
- A name is never guessed. A reading that is not certain is None, with a reason.
- Only the map name is in scope. The minimap's state (minimized, compact, full) and the player's position on it are not;
  the epic marks those as not planned.

Where the table of maps comes from was settled by the owner on 2026-12-06: complete tables from OSMS Data Explorer
(CC BY 4.0), not one that grows as maps are seen (see the item above).

## Added (2026-12-06, the project owner)

What the recordings show (2026-12-06): the minimap shows the map's name in two ways, and in a third state not at all.
- **Minimized**, a one-line bar such as "Dungeon: Regular Sauna". It uses the same pixel lettering as shops and gain
  messages, which LeafPeek already reads exactly. That lettering covers 284 of the 364 maps' titles. The rest need `<`,
  `>` (Free Market rooms) or `*` (one event map).
- **Full**: the street over the name, on two lines ("Hidden Street" / "Monkey Swamp I"), in smoothed white lettering
  with a shadow, on a see-through panel. LeafPeek has none of that lettering yet. The recordings so far show 34 of the
  62 characters map names use.
- **Compact**: "MINI MAP" and the map, with no name.

The owner's decision: **build both readers in this item**. The owner records a session covering the missing letters.
The compact state is reported as showing no name.

**Recording route** for the full minimap's lettering. Keep the minimap full (not minimized) while walking; at a few of
the stops, minimize it once:
- Free Market rooms <1>, <2>, <4>, <5>, <6>, <7>, <8>, <9> and <10>, for the digits, `<` and `>`. Minimize the minimap
  in one of them, which gives the bar's `<` and `>` too.
- Victoria Road / Tree Dungeon, Forest Up North IX (`,NRUXch`)
- Victoria Road / Excavation Site <Camp> (`CEvx`)
- Victoria Road / Before Takeoff <To Orbis>, at Ellinia's station (`Ob`)
- Victoria Road / Kerning City Self-Defence Item Store (`-K`)
- Victoria Road / The Entrance of Golem's Temple (`'G`)
- Yellow Mushroom House / Victoria Road (`Y`)

`*` appears only in the event map "G* Coconut Season". It is left out until it can be seen.
