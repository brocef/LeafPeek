# Learn new items by themselves and note each one once

## What and why

When the core sees an item it does not know, it should record it somewhere, once, and use what it learned from then on. There is a lot in the game that LeafPeek has not seen, and so far somebody has to add every item by hand.

The project owner said (2026-12-04): "We should make a lot of the core design capable of learning in the sense that new items we haven't seen should be recorded somewhere. Ideally in a way where we don't double record the same item. There's a lot in the game that we haven't seen."

## Product changes

- Items in shops, descriptions, gain messages and the inventory that are new are recorded, each one once.
- An item's picture that was seen together with its name is recognised from then on, without a new version of LeafPeek.
- `leafpeek items` lists what was found.

## Out of scope

Learning other things, such as maps, monsters and letters. Looking anything up on the web. Sending what was learned anywhere.

## Constraints

Only item pictures and names are kept, never whole pictures of the game. Wrong names are worse than missing ones.

## References

- `docs/items.md`, the table of items and the list of those to look up.
- `leafpeek.work/2026-12-03-name-the-items-that-dropped-with-meowdb-s-numbers`, which notes only items from gain messages.
