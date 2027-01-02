# The Market Analyzer is written with the plugin kit

The Market Analyzer moves from Rust to TypeScript and uses only the kit. It is by far the largest plugin, with about 17,100 lines. A mistake in it gives wrong prices without a sound. So it comes last, and has a spec of its own.

This is step 11 of the parent item. What is decided already stands in the spec there, sections 5, 6, 12 and 13.

## What is decided

- The spec begins with the numbers of the trial.
- **"To sell" and "Character Info" move with it.** They stay in local development until the browser can read them. About 900 lines rest on them.
- **The store stays the same file.** `scans.sqlite3` of 0.4.0 opens, with the same tables.
- **The inner books move too:** `market-store.jsonl.gz`, `market-visits.jsonl.gz`, and `market-held.jsonl.gz` in part. `market-together.jsonl.gz` is given up. So the new code keeps the same parts: visits, pages, rows.
- **The fallback,** if a limit of the trial fails and the owner chooses it: the Rust version as WebAssembly, shut in like every plugin and with no special access, for the time between only.
- The Rust version goes in this item.

## What its spec has to answer

- What is deleted first, so that the store never reaches 180 MB. Today nothing is deleted by age, and a year can be more than 100 MB.
- How a player deletes old records alone. Since 31 December 2026 a store that is full gets nothing new while everything else is saved, and the page says so. But the only way to make room is to delete all of LeafPeek's data in the browser, settings and sessions too. The sentence for the player (`web/library/src/read/held-back.ts`) changes with it.
- That nothing is lost where one step changes the database and another file: the browser can hold back the one and save the other (`docs/browser-reader.md`, "Who gives up room first").
- How a label that comes a step late is kept from showing what no longer holds.
- In which order its parts are moved, so that each can be compared alone.

## What proves it

- All books that are kept agree, also the new ones, but for the listed cases with numbers above 2^53 (the parent's criterion 10).
- The three tests that hold a plugin to the kit pass (criterion 7).
- With the folder that 0.4.0 wrote it shows the same prices (criterion 11).
- After a kill during an open shop at most 15 seconds of that shop are missing (criterion 18).
- The limits of the gate hold with the real four plugins, before the Rust version goes (section 11).

## When it can begin

After the trial, the kit's database, its new answer books, and step 2 of the overlay's item (`follows` for every plugin).

## Added on 1 January 2027

The owner decided that old market records are summed up, which can be configured, and that the places of things in a shop may go after 30 days (comment of that day). So "The store stays the same file … with the same tables", above, holds no more: an old store is opened and changed once into a new form. `spec/spec.md` says how.
