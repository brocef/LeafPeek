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
