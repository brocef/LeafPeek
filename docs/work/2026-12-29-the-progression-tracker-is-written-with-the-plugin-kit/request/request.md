# The Progression Tracker is written with the plugin kit

The Progression Tracker moves from Rust to TypeScript and uses only the kit, as another developer's plugin would. A player notices nothing but the version.

This is step 9 of the parent item. The spec there says what holds for each plugin in sections 5, 6, 9 and 13.

## What is wanted

- `plugins/progression_tracker/` with its manifest and TypeScript, and the built file in `plugins/built/`.
- `current.json` and `sessions.jsonl` stay as they are, and so do the settings and the folder's name.
- The place of a player's shop, from `areas`, still tells the plugin that what is bought there is not gained. Its manifest does not name that panel, and the test on this stays.
- `leafpeek run` starts the new one with Node. The Rust version goes in this item: a plugin exists twice only while it is being moved, and gets no new features in that time.

## What proves it

- Its new answer book agrees, and so does the counting rule in `tracker.jsonl`, which moves.
- The three tests that hold a plugin to the kit pass (the parent's criterion 7).
- The folder that 0.4.0 wrote (`tests/from_0_4_0/folder/`, made by step R of the overlay's item) opens, and the running session shows (the parent's criterion 11).

## When it can begin

After steps 4b and 5b of the parent's plan, and after its new answer book.
