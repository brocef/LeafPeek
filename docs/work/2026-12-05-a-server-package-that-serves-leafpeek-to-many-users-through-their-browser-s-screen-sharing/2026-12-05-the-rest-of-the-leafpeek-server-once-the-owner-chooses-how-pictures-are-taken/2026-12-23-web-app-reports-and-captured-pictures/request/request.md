# Web app: reports and captured pictures, with the Development plugin in the browser

The Development plugin runs in the browser. On one's own computer its reports and pictures go to the data folder through the local server; on the official site a picture is downloaded. Developer tasks stay in the repository.

This is child 25 of the plan of 2026-12-23. What it has to do, its criteria and what it must mind stand there.

## Origin

The owner's architecture for the official web app, 2026-12-23, in the comments of this item's parent.

## References

- The parent's `spec/spec.md` and `plan/plan.md` (row 25).

## Added 2026-12-31

**A rule of the owner makes this more pressing.** The Windows session reports their words: "From now on, whenever we test LeafPeek locally we should always start it in development mode".

**In the browser the rule cannot be kept today.** LeafPeek there has no development mode: `rust/host/src/in_browser.rs` gives `development: None`, and `rust/host/src/driven/mod.rs` refuses it, since it starts threads. When the owner tried the overlay on Windows on 31 December, with the web app of `main` on that computer, there was no Report button, no collection task and no Development plugin. Since players run LeafPeek only in the browser, most local tests are of this kind.

**What this adds to the request:**

- Development mode is on by itself when the web app is started for local work (`npm run dev`), and can never be on in a site that is given out.
- Reports, collection tasks and captures work from the shared picture.
- An agent finds the results where it looks today: `tasks/events.jsonl` and `reports/` in the data folder (`docs/recordings.md`, "Watching for results" and "Reports").

**Until then:** a local test uses `leafpeek run` in development mode wherever that shows the thing to be tested. Where only the browser does, whoever gives the steps says plainly that Report and tasks are missing.
