# Web app: reports and captured pictures, with the Development plugin in the browser

## What and why

Whoever develops LeafPeek can use development mode while LeafPeek runs in the browser: file a report of something that was not read, see the collection tasks, capture a picture for a task, and discard a wrong one. Everything lands in the data folder of the same computer, where agents look for it today.

Players run LeafPeek only in the browser, so most local tests are of the browser too. Development mode exists only in `leafpeek run`, so in such a test nothing can be reported. The owner on 2026-12-31: "From now on, whenever we test LeafPeek locally we should always start it in development mode", and, told that the browser has none: "We should figure out how to support development mode when running in the browser".

## Product changes

- **For developers:** `npm run dev` starts LeafPeek in development mode by itself. The panel "Development" stands on the page and, with the overlay, over the game, with Report, the tasks that a browser's picture can serve, Capture and Discard Last.
- **For developers:** a task file can say whether it needs exact pictures or a browser's, and each result says which it is.
- **For players:** none. What is given out holds nothing of this.

## Out of scope

- **Recordings from the browser:** the item "Web app: recordings of the shared picture for developers". Handing over up to 10 pictures a second for 10 minutes has to be measured first.
- **Downloads on the official site** ("Save this picture", "Save a report"; the parent's criterion 30 and a part of 45). The plan of 2026-12-23 had them in this item. They serve players and need neither the local server nor the Development plugin, so they stand in the item "Data to a file and back, and save a picture", which first asks whether they are still wanted.
- Anything on a site that others can reach.

## Constraints

- A whole picture shows other players' names and chat. It goes to the data folder of the same computer and nowhere else.
- The public plugin kit may not do more than today.
- Nothing in `rust/`, `web/`, `plugins/` or `tools/` may name the official web app.
- Reading the game goes on while a report or a capture is saved.
- An agent must not have to learn a second form: the files and lines are those of `docs/recordings.md`.

## Origin

The owner's architecture for the official web app, 2026-12-23, in the comments of this item's parent: child 25 of its plan. The owner's words of 2026-12-31 above.

## References

- The parent's `spec/spec.md`, sections 14 and 15, and `plan/plan.md`, row 25: what was decided on development mode in the browser.
- `docs/recordings.md`, "Collection tasks", "Watching for results" and "Reports": the forms that stay.
- `docs/design.md`, section 12.5, "The Development plugin": what it may do today, and why only it.
- `2026-12-23-web-app-recordings-of-the-shared`: recordings, which wait for this item.
- `2026-12-20-server-part-7-the-development-share-s`: the page of `browser-share`, which this item makes needless for the owner's local tests.

## Added 2026-12-31

**A rule of the owner makes this more pressing.** The Windows session reports their words: "From now on, whenever we test LeafPeek locally we should always start it in development mode".

**In the browser the rule cannot be kept today.** LeafPeek there has no development mode: `rust/host/src/in_browser.rs` gives `development: None`, and `rust/host/src/driven/mod.rs` refuses it, since it starts threads. When the owner tried the overlay on Windows on 31 December, with the web app of `main` on that computer, there was no Report button, no collection task and no Development plugin. Since players run LeafPeek only in the browser, most local tests are of this kind.

**What this adds to the request:**

- Development mode is on by itself when the web app is started for local work (`npm run dev`), and can never be on in a site that is given out.
- Reports, collection tasks and captures work from the shared picture.
- An agent finds the results where it looks today: `tasks/events.jsonl` and `reports/` in the data folder (`docs/recordings.md`, "Watching for results" and "Reports").

**Until then:** a local test uses `leafpeek run` in development mode wherever that shows the thing to be tested. Where only the browser does, whoever gives the steps says plainly that Report and tasks are missing.
