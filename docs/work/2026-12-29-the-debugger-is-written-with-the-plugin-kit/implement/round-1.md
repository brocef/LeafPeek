# Implement, round 1

All eight steps of the plan, 30 December 2026 to 1 January 2027.

## What was done

- **Steps 1 to 4:** the Debugger written in TypeScript with the plugin kit, held to what the one in Rust drew (in `main` since 1c30f655a).
- **Step 6, the change-over:** the browser and `leafpeek run` start the new one (8532368d8).
- **Steps 7 and 8:** the one in Rust is deleted, with its manifest, and the documents follow (e22c3782e, ee4420eef). What went with it, and what looks for the same now, is the table in the comment of 1 January 2027, 19:42 UTC.
- **After the reviews** (809bb6ff7): the README's pictures that show plugins which the command cannot start are never written over; reports from 0.4.0 that name `quester` keep their place; `CONTRIBUTING.md` says when `npm test` runs for a change in Rust.

## What the plan or the spec got wrong

- The 45 MB of memory hold only when the count is taken after the browser has cleared up. The owner agreed to that way of counting on 1 January 2027 (12.1).
- The limit of 2 ms for the reader's own work is smaller than the spread of the measurement on Windows, so it can be neither shown nor refuted there. In the mean nothing is added.
- The plan did not see that a tab from before an update cannot start a plugin that is shut in.

## Records

`tools/overlay` and `plugins/write-one`, as `capabilities.yaml` says.

## Left out

- `AGENTS.md` has two sentences that are out of date (16.1 in the owner's list).
- Six pictures of the README cannot be made anew until its command can start plugins that are files: an item of its own.
