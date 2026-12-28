# Plan: more pictures a second, and no limit

All paths are below the repository's top. No step touches Python code, `web/library/src/share/` or `rust/server/src/page_link*`. Each step ends with the near tests of the packages it names.

## Before anything is built

The owner runs `./leafpeek doctor` as the spec says. Its table says what follows:

- **Up to 80 ms:** begin with step 1.
- **80 to 95 ms:** step 0 first.
- **More than 95 ms:** stop, and ask the owner whether Windows alone is worth it.

## Steps

### 0. A developers' command, only if the times lie between

- `rust/dev/src/capture_times.rs` (new), `rust/dev/src/main.rs`: `cargo dev capture-times`. For 20 seconds it takes pictures of the game's window one after the other, keeps none and reads none. It prints how many there were, the middle, the 95th of 100 and the slowest time, how many took more than 95 ms, and how many failed. Nothing of a picture is written or printed.
- It never asks macOS for the permission: without it, it says so and ends.

**Test:** its counting, with a made platform. An agent never runs it. The owner does, with the game open.

### 1. The turn-off

- `rust/engine/src/observation.rs`: `Observation.extra`. Every place that makes one sets it to false; the compiler names them.
- `rust/engine/src/glance.rs` (new): reads the player's shop of an extra picture, with a memory of its own.
- `rust/engine/src/engine.rs`: `take` turns off before anything is noted. `Core::process` refuses an extra picture. The count of pictures a second hears of it.
- `rust/frames/src/clips.rs`, `next`: hands it on and keeps nothing.

**Tests** in `rust/engine/tests/extra.rs` (new): criterion 9.

### 2. The capture

- `rust/system/src/windows.rs`: `FrameSource::peek`, which gives none unless a system says otherwise.
- `rust/mac/src/capture.rs`, `grab.rs`: `peek` with the known window alone; it forgets nothing.
- `rust/windows/src/grab.rs`: `peek` from the session that runs.
- `rust/engine/src/schedule.rs` (new): when a look is due and when an extra picture fits, on any clock.
- `rust/engine/src/inputs.rs`, `LocalCapture`: uses it above 5, and gives extra pictures only to who asks for them.

**Tests** in `rust/engine/tests/schedule.rs` (new) and `running.rs`: criteria 2 to 8 and 10. In `rust/mac` and `rust/windows`, with their made systems: criterion 7.

### 3. The proof

- `rust/dev/tests/extra_pictures.rs` (new): as the spec says, with the run that must fail. The turn-off can be taken out in tests alone.

**Done when** it passes, and the other run fails. Nothing uses an extra picture yet.

### 4. Hiding a label

- `rust/plugin/src/`: a shape can say what it was made for.
- `rust/types/src/ui/check/shapes.rs`: checks it.
- `rust/market/src/analyzer/labels.rs`, `shop.rs`: say it for the labels beside rows.
- `rust/host/src/hiding.rs` (new): the spec's table.
- `rust/host/src/core/view.rs`: leaves the hidden ones out, and the new field too.
- `rust/dev/src/`: the comparisons with Python's drawings leave the new field out.

**Tests** in `hiding.rs`: criterion 12.

### 5. The setting

- `rust/host/src/settings/mod.rs`: `Setting.no_limit`, in `fit` and `allowed`.
- `rust/host/src/settings/declare.rs`: the pace's limits and text, put in after the file is read.
- `rust/host/src/core/view.rs`: `no_limit` in the declaration.
- `rust/host/src/joining.rs`, `rust/leafpeek/src/following.rs`: -1 becomes no limit before the pace is set. `following.rs` asks for no extra pictures.
- `rust/leafpeek/src/run.rs`: asks for them.
- `rust/host/src/in_browser.rs`: tells the page 5 at most.
- `rust/dev/src/host/evenings.rs`, `rust/dev/src/plugins/books.rs`: before a comparison with Python's answers, this one declaration gets Python's limits and text back.

**Tests** in `rust/host/tests/settings_files.rs`, `rust/leafpeek/tests/recordings.rs` and `in_browser.rs`: criteria 1, 11 and 13.

### 6. The page

- `web/library/src/read/view.ts`: reads `no_limit`.
- `web/library/src/pages/allowed.ts`, `Settings.tsx`: the words, and both ways of writing it.
- `leafpeek/host/web/app/`: made again by `npm run build:app`, with new files staged first.
- `web/library/reader-rust/`: made again by its own build.

**Tests** in `web/library/test/pages/`: criterion 1.

### 7. Documentation Sync

- `README.md` [Public-API]: the range, what it gives and what it costs.
- `docs/plugins.md` [Public-Plugin-API]: what a shape was made for.
- `docs/displays.md` [Public-Display-API]: the range, -1, `no_limit`, and what the pictures a second count.
- `docs/design.md` [Design-Decision]: "Frame rates" (5.5), 6.5, 7, and a line in the review history. The 60 to 110 ms there are marked as Python's, beside the new measurement.
- `docs/recordings.md` [Recordings]: recordings hold looks.
- `docs/compatibility.md` [Compatibility]: how many pictures a second each way gives.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the labels.
- `CONTRIBUTING.md` [Development-Workflow]: the developers' command, if step 0 was built.
- `docs/release-notes/upcoming/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible.md` [User-Visible]: with the note on older versions.
- The three capabilities and the new term.

### 8. Once Python has left main

Move the limits and the text into `settings.yaml`, and take the override out of `declare.rs`. When this branch merges after that, do it before the merge.

## Verification

What the tests cannot show, for the QA round with the game open, on the Mac and on Windows:

- How many pictures a second are reached at 10, 20 and no limit.
- The load of LeafPeek and of the system, and the battery's use, at 4 and at no limit.
- Whether the game's own picture gets less smooth.

A person starts LeafPeek for this. No agent does.
