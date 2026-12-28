# Plan: what LeafPeek shows follows every picture

All paths are below the repository's top. No step touches Python code, `web/library/src/share/` or `rust/server/src/page_link*`. Each step ends with the near tests of the packages it names.

## Order

**Stage 1** is steps 1 to 9 without 4b and 4c. 0.4.0 waits for it. **Stage 2** is 4b, 4c and 10: the bare capture and `capture-times` first, then the owner's measurement, and only then the rules. 0.4.0 waits for it only from 15 pictures a second on. Otherwise it is 0.4.1.

| Step | Needs | Size with tests, in lines (a guess) |
|---|---|---|
| 1. The types | nothing | 250 |
| 2. The now | 1 | 600 |
| 3. The schedule, and Windows | 1 | 500 |
| 4a. The Mac, one picture at a time | 1 | 200 |
| 4b, 4c. The Mac's lasting capture (stage 2) | 4a | 800 to 1100 |
| 5. The host | 1 | 700 |
| 6. The kit and the plugins | 1 | 400 |
| 7. The setting, the overlay's pace and the page | 1 | 500 |
| 8. The proof | 2 to 7, all merged together | 600 |
| 9. The documents | 2 to 8 | |

**All of it is built and tested on the Mac.** The Windows PC only builds the Windows program and measures, once step 8 has passed.

**Steps 2, 3, 4a, 5, 6 and 7 can be built at the same time** by six agents. No file is in two of them. A step that finds that it needs another's file asks, and does not change it.

The owner can run the first measurement (`./leafpeek doctor`, five times) at any time. No step waits for it.

## Steps

### 1. The types (built)

What the others build against. Nothing uses it yet.

- `rust/engine/src/now.rs`: `Between`, a picture between two looks, and `Showing`, what is shown (the spec's "now"), with `Showing::of_look`.
- `rust/engine/src/view.rs`: `StateView::both` and `replace`, which hold and replace the look and the now together, and `wake`.
- `rust/engine/src/glance.rs`: empty but for its head. `rust/engine/src/schedule.rs`: `LOOKS` and `between_looks`. Both are declared in `lib.rs`.
- `rust/engine/src/inputs.rs`: `FrameInput::between`, which gives none. `set_rate` takes 5 looks a second at most, and a number below 0 as no limit.
- `rust/engine/src/engine.rs`: `Options::showing`, not used yet. Each look is given on as the now.
- `rust/system/src/windows.rs`: `FrameSource::peek`, with the moment at which it must be done. It gives none.
- `rust/frames/src/clips.rs`: `between` goes through, and nothing is kept.
- `rust/host/src/core/needs.rs`, `joining.rs`: `Reads::both` and `Reads::wake`.
- `rust/types/src/protocol.rs`, `protocol/send.rs`: the message `now` and its type `Now`, with `to_show` and `is_look`.
- `rust/types/src/ui/check.rs`, `check/shapes.rs`: `follows`, which is refused unless `Count::own` is set.
- `rust/plugin/src/runner.rs`: passes a `now` over, until step 6.

**Tests:** beside each, and criterion 10.

### 2. The now

- `rust/engine/src/state.rs`: `GameState::glance(&self, …)`, which says which readings may be shown, by the rules for an unusual change and for another character.
- `rust/engine/src/learning.rs`: names the slots by what is known, with `&self`.
- `rust/engine/src/glance.rs`: reads a `Between` with a memory of its own and makes the `Showing`. It keeps a reading for 1 second where looks do not read the value, and counts all pictures a second.
- `rust/engine/src/engine.rs`: the run loop asks for pictures between when `showing` is set, on a way beside `take`, with a catch of its own. After a reader broke down it asks for none.
- `rust/engine/src/view.rs`: one more function, which replaces the now alone.

**Tests** in `rust/engine/tests/glance.rs` (new): criteria 13, 14, 15, and the names of 18.

### 3. The schedule, and Windows

- `rust/engine/src/schedule.rs`: when a look is due and when a picture between fits, on any clock. "Fits" counts the system's answer and reading, with the reserve, which goes by how long copying took. After one that ran out of its time there is none for 5 looks.
- `rust/engine/src/inputs.rs`, `LocalCapture`: uses it above 5.
- `rust/windows/src/grab.rs`: `peek`, from the capture that runs.

**Tests** in `rust/engine/tests/schedule.rs` (new) and `rust/windows/tests/grab.rs`: criteria 2 (the capture), 3 to 8. `grab.rs` and its tests make no call to Windows, so they run on the Mac.

### 4a. The Mac, one picture at a time

- `rust/mac/src/capture.rs`, `grab.rs`: `peek`, on a path of its own, with the known window alone and until the moment given. It neither refreshes nor clears the list of windows. While a request that came too late is under way, it gives none.

**Tests** there, with a made macOS: criterion 7.

### 4b. The Mac's lasting capture (stage 2)

**First the bare capture,** which starts, hands over pictures and stops:

- `rust/mac/src/stream.rs` (new), `lib.rs`. Declared by hand, since they stand behind packages that are not approved:
  - of ScreenCaptureKit: `setMinimumFrameInterval`, `addStreamOutput`, and the method `stream:didOutputSampleBuffer:ofType:` of its output;
  - of CoreMedia: the type `CMTime`, `CMSampleBufferGetImageBuffer`, `CMSampleBufferGetSampleAttachmentsArray`;
  - of CoreVideo: `CVPixelBufferLockBaseAddress`, `CVPixelBufferUnlockBaseAddress`, `CVPixelBufferGetBaseAddress`, `CVPixelBufferGetBytesPerRow`, `CVPixelBufferGetWidth`, `CVPixelBufferGetHeight`.
- The pixels are copied inside macOS' call, before it returns.

**After the measurement its rules,** in `rust/mac/src/lasting.rs` (new), without a call to the system:

- **Generations and times.** Each start and each new size has a number, and each picture carries it. A late picture of an older one is never paired with a new window.
- **Signs of life:** a new picture and "idle". "Blank", "suspended" and "stopped" are none.
- **It ends or begins anew** after sleep and waking, a permission taken back, minimising and back, the game closed and opened again, and when the setting goes below 6.
- **After a failure it is tried again** after a pause, a few times, and not off for good.

**Tests:** criteria 20 and 21, and one for each line above.

### 4c. The measurement (stage 2, before the rules of 4b)

- `rust/dev/src/capture_times.rs` (new), `rust/dev/src/main.rs`: `cargo dev capture-times`. It also answers the spec's other questions for the trial. It never asks macOS for the permission: without it, it says so and ends. Test: its counting, with a made platform.

An agent never runs it, nor the live tests.

### 5. The host

- `rust/host/src/following.rs` (new), `rust/host/src/lib.rs`: the spec's two tables, the looks of the last 2 seconds, and the shapes that are hidden for now.
- `rust/host/src/core/view.rs`: the values from the now, the shapes in their places without `follows`, and `no_limit` in the declaration.
- `rust/host/src/core/mod.rs`: wakes with a new now, and sends it to the plugins that asked. The other plugins, the settings and the events keep their 0.1 seconds.
- `rust/host/src/plugins/manifest.rs`, `running.rs`, `run.rs`, `drawing.rs`: `every_picture`, and either `state` or `now`. `Count::own` is set for LeafPeek's own plugins. One of somebody else with `every_picture` is refused.

**Tests** in `rust/host/tests/following.rs` (new) and `drawings.rs`: criteria 2 (the view), 12, 16, 17, and the first part of 19.

### 6. The kit and the plugins

- `rust/plugin/src/lib.rs`, `runner.rs`, `drawing.rs`, `parts/shapes.rs`: `draw_now`, and `follows` on a shape.
- `rust/debugger/src/lib.rs`, `leafpeek/plugins/debugger/plugin.yaml`: it takes the now, and remembers and fills its card from looks alone. The line in the file is passed over by Python's LeafPeek; a test of Python's reads it once to see that.
- `rust/market/src/analyzer/labels.rs`, `shop.rs`, `rust/plugin/src/parts/shapes.rs`: say what each label and each line of the verdict follows.
- `rust/dev/src/plugins/`: the comparisons with Python's drawings leave `follows` out.

**Tests** beside each file: the outlines of 18, the `follows` of each label, and that a `Now` is refused where a `State` is wanted.

### 7. The setting, the overlay's pace and the page

- `rust/host/src/settings/mod.rs`, `declare.rs`: -1, and the pace's limits and text, put in after the file is read.
- `rust/host/src/in_browser.rs`: tells the page 5 at most.
- `rust/dev/src/host/evenings.rs`: gives this one declaration Python's limits back before it compares.
- `rust/overlay/src/over_the_game.rs`, `rust/leafpeek/src/run.rs`, `elsewhere.rs`: 20 drawings a second, and 30 with no limit.
- `rust/leafpeek/src/making.rs`: a field `showing` in `Wants`, given on to the engine. `run.rs` sets it, `served.rs` and the others do not.
- **The usual value 10:** a constant in `run.rs`, given to the host through a field in `Wants` in place of the input's own `usual_rate`. The host then sets the capture's pace before the first picture, as it does today. `RATE` (`rust/engine/src/inputs.rs`), `rust/host/src/driven/mod.rs` and Python's `settings.yaml` keep 4: `read`, `events` and the comparisons with Python go by them.
- `rust/leafpeek/src/following.rs`: 5 at most.
- `web/library/src/read/view.ts`, `pages/allowed.ts`, `pages/Settings.tsx`, `connection/polling.ts`.
- `leafpeek/host/web/app/` and `web/library/reader-rust/`: made again by their own builds, last.

**Tests** in `rust/host/tests/settings_files.rs`, `rust/leafpeek/tests/run.rs`, `recordings.rs`, `web/library/test/`: criteria 1, 11, 22, and the rest of 19.

### 8. The proof

- `rust/dev/tests/pictures_between.rs` (new): as the spec says, with the third run that must differ. Criterion 9. The usual value, 10, is the main case, reached by a file that says `auto`.
- The full runs before the merge use 10 too. The tests of gain messages and of the market's two looks run with looks 0.2 seconds apart, beside their present times.

It goes through the final wiring of `leafpeek run`, after all other steps are in. Then `leafpeek/host/web/app/` and `web/library/reader-rust/` are made again.

**Nothing of steps 2 to 7 goes into main before this passes.** An agent that built none of them writes it, from the spec alone.

### 9. Documentation Sync

- `README.md` [Public-API]: the usual value 10, the range, what it gives and what it costs.
- `docs/plugins.md` [Public-Plugin-API]: nothing. `every_picture`, `now` and `follows` are for LeafPeek's own plugins in 0.4.0.
- `docs/displays.md` [Public-Display-API]: the range, -1, `no_limit`, what the values and the pictures a second go by, and how often to ask.
- `docs/design.md` [Design-Decision]: "Frame rates" (5.5), 5.3, 6.5, 7, and a line in the review history. The 60 to 110 ms there are marked as Python's, beside the new measurement.
- `docs/recordings.md` [Recordings]: recordings and reports hold looks, about 375 MB a minute in place of 300.
- Comments in the code that reckon with 4 a second: `rust/frames/src/clips.rs`, `waiting.rs`, `rust/host/src/collecting/mod.rs`.
- `docs/compatibility.md` [Compatibility]: how many pictures a second each way gives, and the Mac's lasting capture.
- `docs/bundled-plugins.md` [Bundled-Plugins]: the Debugger, and the Market Analyzer's labels.
- `CONTRIBUTING.md` [Development-Workflow]: `cargo dev capture-times`, in stage 2.
- `docs/release-notes/upcoming/2026-12-28-the-setting-for-pictures-a-second-goes-higher-and-1-reads-as-fast-as-possible.md` [User-Visible]: with the note on older versions.
- `docs/privacy.md` [Privacy]: only if macOS shows its recording sign with the lasting capture.
- The six capabilities and the two new terms.

### 10. After the owner's measurement (stage 2)

- **At least 15 a second:** the rules of 4b are built, and 0.4.0 waits for them.
- **Less:** 0.4.0 goes out without it, it stays on its branch for 0.4.1, and the setting's text and `docs/compatibility.md` say what a Mac reaches.

### 11. Once Python has left main

Move the limits and the text into `settings.yaml`, and take the override out of `declare.rs` and `evenings.rs`. When this branch merges after that, do it before the merge.

## The list of rules

The list of all rules that depend on the pace lies in the item's `resources/pace-rules.md`. The agent of step 8 goes through its class C: each must be fed by looks alone. One that is not is a mistake in this design, and goes back to the spec. Rows of class B are looked up in the spec's table "What follows what".

## Verification

What the tests cannot show, for the owner with the game open:

- How many pictures a second are reached at 10, 20 and no limit, on both computers.
- **Before the release, on both systems:** the processor's load at 10, the usual value, and at 4 to compare. Also with no limit, and the battery's use at 10.
- Whether the game's own picture gets less smooth, and whether macOS shows its recording sign.
- Whether labels follow without flicker.

No agent starts LeafPeek for this.
