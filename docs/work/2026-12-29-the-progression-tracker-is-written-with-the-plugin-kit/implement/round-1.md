# Implement, round 1

All steps of the plan, 30 December 2026 to 1 January 2027.

## What was done

- **Steps 1 to 5:** the Progression Tracker written in TypeScript with the plugin kit, held to what the one in Rust answered (in `main` since 8be9750a8).
- **Step 6, the change-over:** the browser and `leafpeek run` start the new one (9c4361322).
- **The last steps:** the one in Rust is deleted, with its manifest and the tests that played it, and the documents follow (d2a1dc47d, c64e40e84, ee4420eef). What went with it, and what looks for the same now, is the table in the comment of 1 January 2027, 19:42 UTC.
- **After the reviews** (809bb6ff7): its book is played through the built file too, and a damaged session with a tab that has no count is refused by a test again.

## What the plan or the spec got wrong

- The memory holds its limit when it is counted after the browser has cleared up, as the owner agreed on 1 January 2027 (12.1).
- The limit of 2 ms for the reader's own work cannot be told on Windows, also with nine rounds: LeafPeek without the plugin differs from itself by more.
- d2a1dc47d does not stand alone: three tests of `leafpeek-dev` follow in c64e40e84.

## Records

`plugins/progression-tracker` and `plugins/write-one`, as `capabilities.yaml` says.

## Left out

- No played state with the inventory or the gain messages is compared with the core any more, since the Market Analyzer's book has none. The form of each value is still held by `kit-states`.
- `AGENTS.md` and the README's pictures, as in the Debugger's item.
