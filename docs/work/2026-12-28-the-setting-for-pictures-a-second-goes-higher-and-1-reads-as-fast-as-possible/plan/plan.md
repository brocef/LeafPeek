# Plan: more pictures a second, and no limit

All paths are below the repository's top. No step touches Python code, `web/library/src/share/` or `rust/server/src/page_link*`. Each step ends with the near tests of the packages it names.

## Steps

### 1. The gate

- `rust/engine/src/observation.rs`: `Observation.between`.
- Every place that makes an `Observation` sets it to false; the compiler names them.
- `rust/engine/src/glance.rs` (new): `Glances`, with a readers' memory of its own, and `Now`.
- `rust/engine/src/engine.rs`: `take` sends an extra picture there. `Core::process` refuses one. The count of pictures a second hears of it.

**Test** in `rust/engine/tests/between.rs` (new): a faulty extra picture changes no state, and a fault in reading one neither ends the engine nor stands as its error.

### 2. The recordings

- `rust/frames/src/clips.rs`, `next`: hands an extra picture on and keeps nothing.

**Test** beside it: the kept seconds, a moment and a whole recording are the same with extra pictures.

### 3. The proof

- `rust/web/src/proof/engine_runs.rs`, `rust/dev/src/engine.rs`: each recorded run a second time, with wrong pictures between its looks. The answers must be the book's.
- `rust/dev/tests/between.rs` (new): a made evening with a shop, a hunt and a death, through host, plugins and recordings, with and without.

**Done when** criteria 4 to 6 hold, but for the browser. Nothing gives extra pictures yet.

### 4. The schedule and the capture

The riskiest step for the game. All that must not notice it is proved by now.

- `rust/engine/src/schedule.rs` (new): when a look is due, on any clock. The browser's reader uses it too.
- `rust/engine/src/inputs.rs`, `LocalCapture`: extra pictures above 5, the two waits, the dropped ones, and looks first.
- `rust/host/src/joining.rs`, `rust/leafpeek/src/following.rs`: -1 becomes no limit.

**Tests** in `rust/engine/tests/running.rs`, on a made clock: criteria 3, 7 to 10 and 14.

### 5. What a shape belongs to

- `rust/types/src/ui/check/shapes.rs`: checks `belongs_to`.
- `rust/host/src/following_now.rs` (new): the last looks' parts, the comparison, and the shapes shifted or left out.
- `rust/host/src/core/view.rs`: uses it, and takes the field out of what a display gets.
- `rust/plugin/src/`: a plugin's way to say it.

**Tests** beside them: each row of the spec's table.

### 6. The first two uses

- `rust/market/src/analyzer/shop.rs`, `labels.rs`: the labels beside rows.
- `rust/debugger/src/items.rs`: the outlines in the inventory.
- `rust/dev/src/`: the comparisons with Python's drawings leave the new field out.

**Tests** in `rust/dev/tests/between.rs`: criteria 11 and 12.

### 7. The setting

- `rust/host/src/settings/mod.rs`: `Setting.no_limit`, in `fit` and `allowed`.
- `rust/host/src/settings/declare.rs`: the pace's limits and text, put in after the file is read.
- `rust/host/src/core/view.rs`: `no_limit` in the declaration.
- `rust/dev/src/host/evenings.rs`, `rust/dev/src/plugins/books.rs`: before a comparison with Python's answers, this one declaration gets Python's limits and text back.

**Tests** in `rust/host/tests/settings_files.rs`: criterion 1, and the comment in the file.

### 8. The page

- `web/library/src/read/view.ts`: reads `no_limit`.
- `web/library/src/pages/allowed.ts`, `Settings.tsx`: the words, and both ways of writing it.
- `leafpeek/host/web/app/`: made again by `npm run build:app`, with the new files staged first.

**Tests** in `web/library/test/pages/`: criterion 2.

### 9. The browser's reader

- `rust/host/src/in_browser.rs`: looks and extra pictures by the schedule, and the first repeat as a look.
- `web/library/src/reader/reading.ts`, `pace.ts`: -1 leaves only the rest; the repeat is asked for when the next look is due.
- `web/library/reader-rust/`, `web/library/reader/`: made again by their own builds.

**Tests** in `web/library/test/reader/reading.test.ts` and beside `in_browser.rs`: criterion 13, and the proof for the browser.

### 10. The cost

Read kept recordings of a shop and of a hunt at 4, 12, 20 and 60 a second. Write the processor's time and the memory into the spec's table. No real screen.

### 11. Documentation Sync

- `README.md` [Public-API]: the range, what it gives and what it costs.
- `docs/plugins.md` [Public-Plugin-API]: `belongs_to`.
- `docs/displays.md` [Public-Display-API]: the range, -1, `no_limit`, and that the number counts every picture that is read.
- `docs/design.md` [Design-Decision]: "Frame rates" (5.5), 6.5, 7, the browser's pace, and a line in the review history. The 60 to 110 ms there are marked as Python's.
- `docs/recordings.md` [Recordings]: recordings hold looks.
- `docs/compatibility.md` [Compatibility]: how many pictures a second each way gives.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the labels.
- `docs/release-notes/upcoming/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible.md` [User-Visible]: with the note on older versions, and `belongs_to` for plugin authors.
- The five capabilities and the new term.

### 12. Once Python has left main

Move the limits and the text into `settings.yaml`, and take the override out of `declare.rs`. When this branch merges after that, do it before the merge.

## Verification

What the tests cannot show, for the QA round with the game open, on the Mac and on Windows:

- How many pictures a second are reached at 10, 20 and no limit.
- The load of LeafPeek and of the system, and the battery's use, at 4 and at no limit.
- Whether the game's own picture gets less smooth.

A person starts LeafPeek for this. No agent does.
