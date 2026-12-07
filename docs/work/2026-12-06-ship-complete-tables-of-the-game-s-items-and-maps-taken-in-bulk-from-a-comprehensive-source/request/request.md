# Ship complete tables of the game's items and maps, taken in bulk from a comprehensive source

Requested by the project owner, Brian Cefali, on 2026-12-06.

## What and why

The owner said: "The only way that people are going to use this project is if it has a complete database of all the key
items, locations, etc., in the game."

Today LeafPeek's item table holds only the items someone has seen in the game. Each was looked up by hand on meowdb.com:
112 items so far (`leafpeek/tables/items.json`, `docs/items.md`). LeafPeek has no table of maps at all. A program built on
LeafPeek therefore cannot name most items, and cannot name any map. That makes the project unusable for the general
public.

The owner wants complete tables shipped with LeafPeek, taken in bulk from a comprehensive source:
- every item in the game, with its name exactly as the game shows it;
- every map, with its street and map name as the minimap shows them.

The owner ruled out tables that grow as things are seen or are looked up one at a time.

## Product changes

- **Complete tables.** LeafPeek ships a complete table of the game's items, and one of its maps, each identified by the
  game's own ID. Programs and plugins can name any item or map the game shows, not only the ones the owner happened to see.
- **Items are named in gain messages, shops, descriptions and the inventory** from the complete table, rather than from
  the items seen so far.
- **IDs change.** An item's ID becomes the game's own ID (Red Potion: 2000000). Before, it was meowdb's number (Red
  Potion: 270). Events and values that carry an item ID change with it. The interfaces are labelled unstable 0.x, so this is
  allowed.
- **Links to meowdb.com.** A separate table pairs each game ID with its meowdb page, used only to link viewers to meowdb's
  articles. Removing it must leave everything LeafPeek reads and reports unchanged, and only drop the links.
- **A refresh step** brings the tables up to date when the game is patched, and records which game client build the data
  came from.
- **Credit and notices** name the source and its licence, and say that the game's names belong to Nexon.

## Out of scope

- Reading the map name from the minimap. That is its own item,
  `2026-12-03-read-more-of-the-game-s-screen-shops-minimap-inventory-item-details-chat-and-gain-messages/2026-12-06-read-the-map-name-from-the-minimap-checked-against-a-table-of-the-game-s-maps`,
  which waits for this one.
- Tables of monsters, NPCs, quests and skills. The same source has them, and they may follow the same way. This item is for
  items and maps; the spec may say whether others come along cheaply. *(Assumption: the owner named items and locations
  first.)*
- Anything taken from a website that belongs only to that site: images, descriptions written by its authors, guides,
  screenshots (the owner's decision, 2026-12-06).
- Filling the meowdb link table for items that need meowdb's pages fetched. That waits for NiaDB's answer to the owner's
  email, or for the owner to run it. meowdb's robots.txt blocks Claude's crawler by name.

## Constraints

- **The game rules hold** (`CLAUDE.md`, design section 2). LeafPeek never reads the game's own data files. A third-party
  dataset that was itself extracted from the game is allowed.
- **Only facts about the game are taken**: names, IDs, categories, regions and similar.
- **The source must allow reuse in a public repository, with credit.** The source found is OSMS Data Explorer, CC BY 4.0;
  details are in this item's comments.
- **meowdb.com** may be used for game facts and its IDs, with credit, but nothing exclusive to it is copied. Its link table
  must be removable if NiaDB refuses.
- **Nothing is fetched while LeafPeek runs** (design section 11). The tables live in the repository, and the refresh step
  is run by a developer.
- **Readings stay strict.** A complete table makes wrong matches more likely: shortened names in messages fit more items,
  and 50 item names belong to more than one ID. A reading that could be several items must still be left unnamed, never
  guessed (design 6.4).

## References

- This item's comments of 2026-12-06: the owner's decisions on sources and the meowdb link table, and the research
  findings on OSMS, meowdb, the Classic Wiki and old-version datasets.
- `docs/design.md` section 11 (Fixed game data): today's rule, which this replaces.
- `docs/items.md`: how items are learned and looked up today. It changes with this item.
- `leafpeek/tables/items.json`, `items.py`, `seen.py`, `pictures.json`, `item-pictures/`: the current tables and their
  users.
- `leafpeek/helpers/gains.py`, `leafpeek/engine/learning.py`: they put item IDs into events and values.
- OSMS Data Explorer, https://osmsdataexplorer.com, with its data licence at `data/api/v1/LICENSE`: the source.
- meowdb.com reuse policy, https://meowdb.com/reuse: the terms for its IDs and links.
