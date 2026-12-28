# Plan: more pictures a second, and no limit

All paths are below the repository's top. No step touches Python code, `web/library/src/share/` or `rust/server/src/page_link*`.

Each step ends with the near tests of the packages it names.

## Steps

### 1. The mark on a picture

- `rust/engine/src/observation.rs`: `Picture.between`, and `Observation::is_look()`: not `again` and not `between`.
- Every place that makes a `Picture` sets it to false: `rust/engine/src/inputs.rs`, `rust/leafpeek/src/moments.rs`, `rust/frames/src/replay.rs`, and the tests and developer tools that the compiler names.

**Done when** all answer books still agree. Nothing sets the mark yet.

### 2. The engine's rules

- `rust/engine/src/state.rs`: `Beside.between`. It holds nothing, confirms nothing, and notes no other name.
- `rust/engine/src/learning.rs`: `Learner::complete` and `Pointing::name` are told whether the picture counts.
- `rust/engine/src/engine.rs`: `in_play` and the choice of a channel take only looks; samples are skipped; `new_picture_time` moves with looks only.
- `rust/engine/src/whereabouts.rs`: `choose` counts looks.
- `rust/reader/src/display_mode.rs`: `seen` is told whether to count.
- `rust/engine/src/helping.rs`: `Now.look`. `rust/helpers/src/deaths.rs` and `gains.rs` ask it.

**Tests**, in `rust/engine/tests/between.rs` (new) and beside the helpers: criteria 4 and 5, one test for each row of the spec's first table.

### 3. The last look, whole

- `rust/engine/src/view.rs`: the view also keeps what was shown at the last look (`last_look`).
- `rust/host/src/core/needs.rs`, `rust/host/src/joining.rs`: the host can ask for it.
- `rust/host/src/core/mod.rs`, `step`: a look not sent yet goes first, else the newest.

**Test** in `rust/host/tests/threads.rs`: criterion 9.

### 4. The market's two places

- `rust/market/src/analyzer/shop.rs`: labels from the page's memory only while the list is the last look's; a pairing begins at a look.
- `rust/helpers/src/shop_slots.rs`: says whether the list is still the one of its last look.

**Test** beside them: criterion 10, and that a verdict waits for a look after its pairing.

### 5. Recordings

- `rust/frames/src/clips.rs`, `next`: only looks are kept and recorded.

**Test** beside it: criterion 8.

### 6. The capture's pace

The riskiest step. All that depends on the mark is in place and tested by now.

- `rust/engine/src/inputs.rs`: `LOOK_RATE` (5), the time at which the next look is due, the three waits, and the comparison with the last picture. `set_rate` takes no limit as an infinite rate.
- `rust/host/src/joining.rs`, `rust/leafpeek/src/following.rs`: -1 becomes that.

**Tests** in `rust/engine/tests/running.rs`, on a made clock: criteria 3, 6, 7 and 12.

### 7. The setting

- `rust/host/src/settings/mod.rs`: `Setting.no_limit`, in `fit` and `allowed`.
- `rust/host/src/settings/declare.rs`: the pace's limits and text, put in after the file is read.
- `rust/host/src/core/view.rs`: `no_limit` in the declaration.
- `rust/dev/src/host/evenings.rs`, `rust/dev/src/plugins/books.rs`: before a comparison with Python's answers, this one declaration gets Python's limits and text back. Each other line of the books is compared as before.

**Tests** in `rust/host/tests/settings_files.rs`: criterion 1, and the comment in the file.

### 8. The page

- `web/library/src/read/view.ts`: reads `no_limit`.
- `web/library/src/pages/allowed.ts`, `Settings.tsx`: the words, and both ways of writing it.
- `leafpeek/host/web/app/`: made again by `npm run build:app`. Python's page has no `no_limit` in its view and stays as it was.

**Tests** in `web/library/test/pages/`: criterion 2.

### 9. The browser's reader

- `rust/host/src/in_browser.rs`: marks the pictures between looks when the player's pace is above 5.
- `web/library/src/reader/reading.ts`: -1 becomes an endless pace.
- `web/library/reader-rust/`, `web/library/reader/`: made again by their own builds.

**Tests** in `web/library/test/reader/reading.test.ts`: criterion 11, and 10 a second.

### 10. The cost

Read the kept recordings of the shop and of hunting through the engine at 4, 12, 20 and 60 a second, with pictures between looks. Write the processor's time and the memory into the spec's table. No real screen.

### 11. Documentation Sync

- `README.md` [Public-API]: the setting's range.
- `docs/plugins.md` [Public-Plugin-API]: values can be newer than the last look.
- `docs/displays.md` [Public-Display-API]: the range, -1 and `no_limit`.
- `docs/design.md` [Design-Decision]: "Frame rates" and "The player chooses the rate" (5.5), 6.5, 7, the browser's pace, and a line in the review history.
- `docs/recordings.md` [Recordings]: recordings hold looks.
- `docs/compatibility.md` [Compatibility]: how many pictures a second each way gives.
- `docs/bundled-plugins.md` [Bundled-Plugins]: not fired, unless the labels' short absence shows in use.
- `docs/release-notes/upcoming/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible.md` [User-Visible]: with the note on older versions.
- The four capabilities and the new term.

### 12. Once Python has left main

Move the limits and the text into `settings.yaml`, and take the override out of `declare.rs`. When this branch merges after that, do it before the merge.

## Verification

What the tests cannot show, for the QA round with the game open, on the Mac and on Windows:

- How many pictures a second are reached at 10, 20 and no limit.
- The processor's load of LeafPeek and of the system, at 4 and at no limit.
- Whether the game's own picture gets less smooth.

A person starts LeafPeek for this. No agent does.
