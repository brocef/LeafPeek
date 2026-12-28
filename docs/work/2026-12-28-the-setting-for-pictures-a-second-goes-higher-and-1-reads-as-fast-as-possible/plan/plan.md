# Plan: what LeafPeek shows follows every picture

All paths are below the repository's top. No step touches Python code, `web/library/src/share/` or `rust/server/src/page_link*`. Each step ends with the near tests of the packages it names.

## Order

| Step | Needs | Size with tests, in lines (a guess) |
|---|---|---|
| 1. The types | nothing | 250 |
| 2. The now | 1 | 600 |
| 3. The schedule, and Windows | 1 | 500 |
| 4. The Mac | 1 | 800 to 1000 |
| 5. The host | 1 | 700 |
| 6. The kit and the plugins | 1 | 400 |
| 7. The setting, the overlay's pace and the page | 1 | 450 |
| 8. The proof | 2, 3, 5, 6 | 500 |
| 9. The documents | 2 to 8 | |

**All of it is built and tested on the Mac.** The Windows PC only builds the Windows program and measures, once step 8 has passed.

**Steps 2 to 7 can be built at the same time** by six agents. No file is in two of them. A step that finds that it needs another's file asks, and does not change it.

The owner can run the first measurement (`./leafpeek doctor`, five times) at any time. No step waits for it.

## Steps

### 1. The types, by one agent, merged first

It fixes what the others build against. Nothing uses it yet, so all present tests pass unchanged.

- `rust/engine/src/now.rs` (new), `rust/engine/src/lib.rs`: `Between` (time, window, pixels) and `Now` (time, values, `Looked`, pictures a second), and `NowView`, which holds the newest.
- `rust/engine/src/inputs.rs`: `FrameInput::between`, which gives none unless an input says otherwise.
- `rust/system/src/windows.rs`: `FrameSource::peek`, the same.
- `rust/frames/src/clips.rs`: hands `between` on to its source and keeps nothing.
- `rust/engine/src/engine.rs`: `Options::showing` (false), and `Engine::showing`, which gives the now of the last look.
- `rust/host/src/core/needs.rs`, `rust/host/src/joining.rs`: `Reads::showing` and a way to be woken by a new now. `set_rate` turns -1 into "no limit".
- `rust/types/src/protocol.rs`, `protocol/send.rs`: the message `now` and its type `Now`, with `to_show`.
- `rust/types/src/ui/check/shapes.rs`: the field `follows`, and its check.

**Tests:** the check of `follows`, and criterion 10.

### 2. The now

- `rust/engine/src/state.rs`: `GameState::glance(&self, …)`, which says which readings may be shown.
- `rust/engine/src/learning.rs`: names the slots by what is known, with `&self`.
- `rust/engine/src/glance.rs` (new): reads a `Between` with a memory of its own and makes the now.
- `rust/engine/src/engine.rs`: the run loop asks for pictures between when `showing` is set. Each look makes the now anew.

**Tests** in `rust/engine/tests/glance.rs` (new): criteria 13, 14, 15, and the names of 18.

### 3. The schedule, and Windows

- `rust/engine/src/schedule.rs` (new): when a look is due and when a picture between fits, on any clock.
- `rust/engine/src/inputs.rs`, `LocalCapture`: uses it above 5.
- `rust/windows/src/grab.rs`: `peek`, from the capture that runs.

**Tests** in `rust/engine/tests/schedule.rs` (new) and `rust/windows/tests/grab.rs`: criteria 2 (the capture), 3 to 8. `grab.rs` and its tests make no call to Windows, so they run on the Mac.

### 4. The Mac

In three parts, each with its tests, and each of use without the next.

- **4a. `peek` with today's way.** `rust/mac/src/capture.rs`, `grab.rs`: with the known window alone, and nothing forgotten. Criterion 7.
- **4b. The lasting capture.** `rust/mac/src/stream.rs` (new): the calls to macOS, with the functions declared by hand. `rust/mac/src/lasting.rs` (new): its rules without a call to the system, as `rust/windows/src/grab.rs` has them, with the sign of life for each look. `rust/mac/src/lib.rs`. Criteria 20 and 21 with a made macOS.
- **4c. The measurement.** `rust/dev/src/capture_times.rs` (new), `rust/dev/src/main.rs`: `cargo dev capture-times`. It also answers the spec's other questions for the trial: "idle", equal pictures, and a picture taken alone meanwhile. It never asks macOS for the permission: without it, it says so and ends. Test: its counting, with a made platform.

**Until the owner has measured, the lasting capture is switched off** by one constant in `rust/mac/src/capture.rs`. An agent never runs 4c nor the live tests.

### 5. The host

- `rust/host/src/following.rs` (new), `rust/host/src/lib.rs`: the spec's two tables, and the looks of the last 2 seconds.
- `rust/host/src/core/view.rs`: the values from the now, the shapes in their places without `follows`, and `no_limit` in the declaration.
- `rust/host/src/core/mod.rs`: wakes with a new now, and sends it to the plugins that asked.
- `rust/host/src/plugins/manifest.rs`, `running.rs`, `run.rs`, `drawing.rs`: `every_picture`, and either `state` or `now`.

**Tests** in `rust/host/tests/following.rs` (new) and `drawings.rs`: criteria 2 (the view), 12, 16, 17, and the first part of 19.

### 6. The kit and the plugins

- `rust/plugin/src/lib.rs`, `runner.rs`, `drawing.rs`, `parts/shapes.rs`: `draw_now`, and `follows` on a shape.
- `rust/debugger/src/lib.rs`, `leafpeek/plugins/debugger/plugin.yaml`: it takes the now, and remembers from looks alone. The line in the file is passed over by Python's LeafPeek; a test of Python's reads it once to see that.
- `rust/market/src/analyzer/labels.rs`, `shop.rs`: say what each label and each line of the verdict follows.
- `rust/dev/src/plugins/`: the comparisons with Python's drawings leave `follows` out.

**Tests** beside each file: the outlines of 18, the `follows` of each label, and that a `Now` is refused where a `State` is wanted.

### 7. The setting, the overlay's pace and the page

- `rust/host/src/settings/mod.rs`, `declare.rs`: -1, and the pace's limits and text, put in after the file is read.
- `rust/host/src/in_browser.rs`: tells the page 5 at most.
- `rust/dev/src/host/evenings.rs`: gives this one declaration Python's limits back before it compares.
- `rust/overlay/src/over_the_game.rs`, `rust/leafpeek/src/run.rs`, `elsewhere.rs`: the time between two drawings follows the setting. `run.rs` sets `showing`.
- `rust/leafpeek/src/following.rs`: 5 at most.
- `web/library/src/read/view.ts`, `pages/allowed.ts`, `pages/Settings.tsx`, `connection/polling.ts`.
- `leafpeek/host/web/app/` and `web/library/reader-rust/`: made again by their own builds, last.

**Tests** in `rust/host/tests/settings_files.rs`, `rust/leafpeek/tests/run.rs`, `recordings.rs`, `web/library/test/`: criteria 1, 11, 22, and the rest of 19.

### 8. The proof

- `rust/dev/tests/pictures_between.rs` (new): as the spec says, with the third run that must differ. Criterion 9.

**Nothing of steps 2 to 7 goes into main before this passes.** An agent that built none of them writes it, from the spec alone.

### 9. Documentation Sync

- `README.md` [Public-API]: the range, what it gives and what it costs.
- `docs/plugins.md` [Public-Plugin-API]: `every_picture`, `now`, `draw_now` and `follows`, with the warning not to count or record from `now`.
- `docs/displays.md` [Public-Display-API]: the range, -1, `no_limit`, what the values and the pictures a second go by, and how often to ask.
- `docs/design.md` [Design-Decision]: "Frame rates" (5.5), 5.3, 6.5, 7, and a line in the review history. The 60 to 110 ms there are marked as Python's, beside the new measurement.
- `docs/recordings.md` [Recordings]: recordings and reports hold looks.
- `docs/compatibility.md` [Compatibility]: how many pictures a second each way gives, and the Mac's lasting capture.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the Debugger, and the Market Analyzer's labels.
- `CONTRIBUTING.md` [Development-Workflow]: `cargo dev capture-times`.
- `docs/release-notes/upcoming/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible.md` [User-Visible]: with the note on older versions, and the plugin interface under its own heading.
- `docs/privacy.md` [Privacy]: only if macOS shows its recording sign with the lasting capture.
- The six capabilities and the two new terms.

### 10. After the owner's measurement

- **At least 15 a second:** the constant of step 4 is switched on, and the tests run again.
- **Less:** step 4b is taken out before the merge, and the setting's text and `docs/compatibility.md` say what a Mac reaches.

### 11. Once Python has left main

Move the limits and the text into `settings.yaml`, and take the override out of `declare.rs` and `evenings.rs`. When this branch merges after that, do it before the merge.

## The list of rules

The list of all rules that depend on the pace lies in the item's `resources/pace-rules.md`. The agent of step 8 goes through its class C: each must be fed by looks alone. One that is not is a mistake in this design, and goes back to the spec. Rows of class B are looked up in the spec's table "What follows what".

## Verification

What the tests cannot show, for the owner with the game open:

- How many pictures a second are reached at 10, 20 and no limit, on both computers.
- The load and the battery's use at 4 and with no limit.
- Whether the game's own picture gets less smooth, and whether macOS shows its recording sign.
- Whether labels follow without flicker.

No agent starts LeafPeek for this.
