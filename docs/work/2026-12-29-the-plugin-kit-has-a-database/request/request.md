# The plugin kit has a database

A plugin can keep its records in SQLite, inside its own shut-in worker. The Market Analyzer needs this: about 60 questions to 10 tables, and a store that can have more than 100 MB after a year.

This is a part of step 11 of the parent item. The spec there says it in section 6 and 10.

## What is wanted

- `leafpeek.database` in the kit. It is SQLite with a thin layer in Rust, a small WebAssembly program of its own (`rust/kit-store`), from the package `rusqlite` that LeafPeek has already.
- Questions are answered at once, without a message to the reader.
- It is loaded only for a plugin whose manifest asks for it. The program goes over as bytes and not as a compiled program.
- The kit hands the whole file to the reader after a change, at most once in 5 seconds.
- The reader takes it only when its length, its first 16 bytes and the number of pages in its header are right. The file before it stays until then.
- With Node, the same SQLite, and the same behaviour in the plugin's own folder.
- A database with a journal left beside it (`-journal`, `-wal`) is not opened. A line says to start 0.4.0 with it once.
- A whole number above 2^53 is refused and not given wrongly.
- A store that has no room is held back by itself, and the player is told (step 5b of the parent's plan).

## What proves it

- `scans.sqlite3` as 0.4.0 wrote it opens and gives the same rows.
- A worker that is ended in the middle of handing over a database leaves the file before it, whole (the parent's criterion 18).
- `packages.json`, `package-lock.json` and `rust/approved.toml` name no new package.

## When it can begin

After the trial, whose numbers decide between saving the whole file and only its changed pages, and after step 5b of the parent's plan.

## Added 31 December 2026: what the request stage asks for besides

Written by the agent that plans the item, from the parent's documents and the comment on this item. Nobody was asked.

**Product changes**

- A plugin can keep a database, and its author can use SQL.
- A player who loads a plugin from a file reads that it keeps one.

**Out of scope**

- The Market Analyzer itself. It has an item of its own.
- Sharing a database between plugins, or with a page.

**Constraints**

- No package from outside.
- A store that version 0.4.0 wrote must open. A damaged file is never written over.
- An endless loop in WebAssembly cannot be ended in WebKit. That has to be decided here (comment of 30 December).

**References**

- The comment with the trial's numbers, `comments/20270101T031728Z.md` of `2026-12-29-trial-for-the-market-analyzer-sqlite-and-a-year-s-records-in-a-shut-in-plugin`: what is fast enough, and what is not.
- The parent's spec, sections 3 to 6, 8, 10 and 12: what was decided already.
- `2026-12-30-leafpeek-in-the-browser-saves-only-the-changed-parts-of-a-large-file…`: how large files reach the browser's storage.
- More was not asked for; none provided.

**Changed by the trial's numbers:** a save hands over only the changed parts, not the whole file as "What is wanted" says. The reason stands in the spec, section 4.
