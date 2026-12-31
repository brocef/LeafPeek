# LeafPeek in the browser saves only the changed parts of a large file, so that a full Market Analyzer database can be saved at all

## What and why

In a browser LeafPeek keeps the player's files in the browser's own database. The Market Analyzer's records are one large file there, and each save writes all of it, twice.

- **A large file cannot be saved.** Chrome refused the made-up database of 136 MB, which stands for some 36,500 shop visits. LeafPeek allows 200 MB, which it can never reach. From then on nothing at all is saved, no settings and no sessions either.
- **The message hides the reason.** It says "Failed to execute 'abort' on 'IDBTransaction'".
- **Saving is expensive long before that.** With 110 MB and a shop open, LeafPeek handed the browser twice 3.8 GB in 2.6 minutes. A save took half a second, and saving took about 13 % of a processor core.
- **LeafPeek's program takes ten times the file's size in memory,** for a reason that nobody knew.

LeafPeek should save such a file up to its own limit, write little when little has changed, and say in plain words when it cannot save.

## Product changes

- Records of up to 200 MB are saved. Today saving ends at some 133 MB.
- With large records LeafPeek takes less of the computer's time, disk and memory.
- When a save fails, the page says why in words that a player understands.
- What was kept before is there after the update. An older LeafPeek does not open what the new one has saved, and says so.

## Out of scope

- Which records the Market Analyzer deletes, and when.
- What is given up first when all of LeafPeek's files together are too large. That is step 5b of the item on the plugin kit.
- SQLite inside a plugin written with the kit. That is the item "The plugin kit has a database".
- LeafPeek on the computer (`leafpeek run`), where SQLite writes its file itself.

## Constraints

- **A browser that is killed at any point must still find a whole state,** the last one that was confirmed. That promise stays in full.
- **It is built once.** The Market Analyzer becomes a plugin that hands its files to LeafPeek through the kit. The same way of saving has to serve it then.
- Older data must open in the newer version. An older version need not open newer data. Only the owner and friends use LeafPeek today.
- No new package.

## References

- `docs/design.md`, "What it keeps" — why there are two copies, and what was turned down in December.
- `docs/displays.md`, "Keeping a player's data" — what a page is promised.
- The work item `2026-12-29-leafpeek-s-own-plugins-are-written-with-the-same-kit-…`, its spec's section 6 and its plan's steps 5a and 5b — how plugins will hand over files.
- The work items `2026-12-29-the-plugin-kit-has-a-database` and `2026-12-29-trial-for-the-market-analyzer-…` — who uses this next.
- The measurements of 30 December 2026 of LeafPeek's time and memory in a browser. Their report lies outside the repository; what matters of it stands above.
