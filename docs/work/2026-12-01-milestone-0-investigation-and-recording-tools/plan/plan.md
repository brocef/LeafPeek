# Plan: Milestone 0 — investigation and recording tools

The epic is already split into its three parts, with blockers recorded (parts 2 and 3 are blocked by part 1):

- `leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools/2026-12-01-milestone-0-part-1-recording-tools`
- `leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools/2026-12-01-milestone-0-part-2-investigation-findings`
- `leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools/2026-12-01-milestone-0-part-3-frame-collection`

Each part is implemented, reviewed and checked as its own item, using the epic's spec and the steps below for that
part. Steps marked **(live)** need the game running and the project owner at the Mac; every other step is
checked by `pytest` and needs no game. After every step, `pytest` passes and `leafpeek check-rules leafpeek/`
exits 0 (once step 2 exists).

## Part 1 — recording tools

### Step 1. Package skeleton

- Creates `pyproject.toml` (name `leafpeek`, version `0.0.1`, `requires-python = ">=3.11"`, dependencies
  `numpy`, `opencv-python-headless`; extra `mac` = `pyobjc-framework-ScreenCaptureKit`, `pyobjc-framework-Quartz`;
  extra `dev` = `pytest`; console script `leafpeek = leafpeek.cli:main`), `leafpeek/__init__.py`
  (`__version__`), `leafpeek/cli.py` (argparse with `--version` and a subcommand table), `tests/test_cli.py`.
- Done when `python3.14 -m venv .venv && .venv/bin/pip install -e '.[mac,dev]'` succeeds,
  `.venv/bin/leafpeek --version` prints `0.0.1`, and `.venv/bin/pytest` passes.

### Step 2. Rules scan

- Creates `leafpeek/tools/__init__.py`, `leafpeek/tools/rules.py` (the forbidden names listed in the spec,
  in one tuple; `scan(folder) -> list[Match]` over `*.py` files, matching whole words), the `check-rules`
  subcommand in `leafpeek/cli.py`, `tests/test_rules.py`, and `tests/fixtures/rules/forbidden_example.py`
  (a file whose only content is a comment naming `CGEventPost`).
- `tests/test_rules.py` checks: scanning `leafpeek/` finds nothing; scanning `tests/fixtures/rules/` finds the
  fixture with its file and line; the command exits 1 there and 0 on `leafpeek/`.
- Done when those tests pass.

### Step 3. Platform interfaces

- Creates `leafpeek/platform/__init__.py` (`current()`, returning the Mac implementation on macOS and raising
  a clear error elsewhere), `leafpeek/platform/base.py` (`GameWindow`, `Frame`, `CaptureReason` with the six
  local reasons of design section 5.2, `CaptureResult`, and the `WindowFinder`, `FrameSource`, `Permissions`
  abstract classes as in design section 5), `tests/test_platform_base.py`.
- Done when the tests check that a `Frame`'s pixel array is read-only, that a `CaptureResult` holds exactly one
  of a frame or a reason, and that `current()` refuses an unknown platform with a plain message.

### Step 4. Recording format and data folder

- Creates `leafpeek/frames/__init__.py`, `leafpeek/frames/data.py` (the data folder: `LEAFPEEK_DATA` or
  `~/LeafPeekData/`, with `recordings/` inside), `leafpeek/frames/recording.py` (`RecordingWriter`: header,
  frame, capture_failure, window_found/lost and note entries; PNG written before its line; one flushed line per
  entry; refuses an existing folder. `read_entries(path)`: yields entries, ignoring an incomplete last line),
  `tests/test_recording.py`.
- The tests write a recording from generated blue-green-red frames, read it back, and check: entry order and
  fields as in the spec; PNG pixels equal the original arrays; a recording whose last line is cut short reads up
  to the last full line; writing to an existing folder is refused.

### Step 5. Replay source and `recording info`

- Creates `leafpeek/frames/replay.py` (`Replay(path, paced=False)`, implementing `WindowFinder` and
  `FrameSource` over the entries, and `entries()`), `leafpeek/tools/info.py`, the `recording info` subcommand,
  `tests/test_replay.py`.
- Done when the tests check that replay returns every entry in order (frames as `Frame`s with the recorded
  geometry; failures as reasons), that crops entries are accepted, and that `recording info` prints the counts,
  drawing sizes, gaps and notes of a generated recording.

### Step 6. Mac probe (live) — the riskiest step, isolated

- Creates `leafpeek/platform/mac/__init__.py` and `leafpeek/platform/mac/probe.py`
  (`python -m leafpeek.platform.mac.probe`): prints every window-list entry whose owner or title contains
  "maplestory" or "wine" (owner name, title, identifier, bounds, layer), the screen and backing scale each is
  on, and what ScreenCaptureKit's shareable content reports for the same windows (frame, and content rectangle
  where available); then captures one picture of the largest match with ScreenCaptureKit and with
  `CGWindowListCreateImage`, and prints their sizes.
- **(live)** The project owner opens the game windowed at 1366 × 768 and runs the probe; then the same in full
  screen on a Dell. The output is saved to `~/LeafPeekData/notes/probe-<date>.txt`.
- Done when the output is saved and the window-matching rule and drawing-area rule are decided from it and
  written into step 7's code comment. If ScreenCaptureKit cannot capture the window from Python, stop and
  return the epic to spec (`tcw work advance <epic> --to spec`), because the design's Mac capture section would
  change.
- *Changed during implementation (2026-12-02):* only the windowed probe was run. The full-screen run moved to
  part 2, whose full-screen sessions check the full-screen drawing area and whether capture sees the game in
  its own desktop Space (comment on part 2).

### Step 7. Mac window finder and permissions

- Creates `leafpeek/platform/mac/windows.py` (`MacWindowFinder`: the matching rule from the spec, as adjusted
  by step 6; the drawing area's screen position and size), `leafpeek/platform/mac/permissions.py`
  (`MacPermissions`), `tests/test_mac_windows.py` (runs only on macOS; feeds recorded window-list dictionaries
  from step 6's output to the matching rule).
- Done when the tests pass and `leafpeek.platform.current()` returns these on this Mac.

### Step 8. Mac frame source

- Creates `leafpeek/platform/mac/capture.py` (`MacFrameSource`: ScreenCaptureKit on its own thread, output at
  the drawing size, cropped to the drawing area; reasons as in design section 5.2; `close()` returns within a
  second) and `leafpeek/platform/mac/legacy.py` (a `CGWindowListCreateImage` capture used only by the probe and
  by question 2), `tests/platform_contract/test_mac_capture.py` (marked live: skipped unless
  `LEAFPEEK_LIVE=1`).
- The live tests check: frame size equals drawing size; three channels, blue-green-red (a known-colour patch of
  the game's interface, chosen in step 6, is checked); `close()` during a waiting `grab()` returns within one
  second.
- **(live)** Done when `LEAFPEEK_LIVE=1 pytest tests/platform_contract` passes with the game open, and a manual
  check gives `minimized` while the game is minimised and `window_gone` after it is closed.
- *Changed during implementation (2026-12-02):* the `CGWindowListCreateImage` capture lives in `probe.py`, its
  only user, rather than in a separate `legacy.py`. The known-colour patch is the left end of the HP bar's red
  fill at 1366 × 768, measured from a recording rather than chosen in step 6.

### Step 9. `leafpeek doctor`

- Creates `leafpeek/tools/doctor.py` and the `doctor` subcommand, with `--save <name>` writing one frame as a
  recording; `tests/test_doctor.py` (runs doctor against a fake platform and checks its text and exit codes:
  0 when a right-sized frame is captured, 1 for no permission, no window, or a size mismatch).
- **(live)** Done when the tests pass and doctor exits 0 with the game open (spec criterion 2).

### Step 10. `leafpeek record`

- Creates `leafpeek/tools/record.py` and the `record` subcommand (rate, duration, notes typed on standard
  input, one status line per second, Ctrl+C stops cleanly, waits when there is no window, refuses an existing
  name), `tests/test_record.py` (records from a fake platform that produces frames, a minimise, a window loss and
  a window found again, and checks the entries written).
- **(live)** Done when the tests pass and the project owner's 10-minute recording meets spec criteria 3, 4 and 5
  (the `kill -9` check included), and the replay source reads that recording back in order (criterion 6, by hand).

### Step 11. Guided collection: `leafpeek collect`

- Needs `leafpeek/frames/labels.py`, so that module (described in step 12) is created in this step, with its
  tests in `tests/test_labels.py`; step 12 then adds the label window.
- Creates `leafpeek/frames/session.py` (reads and checks a session file: purpose, set, steps with
  instructions, expected window size and full-screen flag, declared settings, duration, rate, sampling rule;
  plain error messages for a bad file), `leafpeek/frames/sampling.py` (the `distinct` rule: keep a frame when
  its bottom eighth differs from the last kept frame by more than a threshold, mean absolute difference over 4
  on the 0–255 scale to begin with, adjustable in the session file), `leafpeek/tools/collect.py` and the
  `collect` subcommand (the step loop described in the spec: instructions, waiting for the window size,
  confirming settings, countdown, Return to end early, `r` to redo, `s` to skip; then sampling, pre-filled
  display labels, `collection.yaml` and the summary), `sessions/example.yaml` (a two-step session used by the
  test and as a template), `tests/test_collect.py`.
- It reuses the recorder of step 10 for capture and writing, so `collect` and `record` produce the same format.
- The test drives `collect` with a fake platform and scripted key presses and checks spec criterion 8: no step
  starts before the fake window reaches the expected size; `step` and `step_end` entries carry the settings; a
  redone step's first attempt is marked discarded; `samples.jsonl` holds only distinct frames; sampled frames'
  labels carry the display settings; `collection.yaml` lists the recording in the session's set.
- **(live)** Done when the test passes and the project owner runs `sessions/example.yaml` against the real game
  through to its summary.

### Step 12. Labels and `leafpeek label`

- Uses `leafpeek/frames/labels.py` from step 11 (read and write `labels.jsonl`; saving one frame's label
  re-reads the file and replaces only that frame's line, then writes through a temporary file and a rename, so
  a draft written by another process is never lost). Creates `leafpeek/tools/label.py` (the Tk window described in the spec)
  and the `label` subcommand, and extends `tests/test_labels.py` (merging with a concurrent draft; `checked_by` set only by
  the check action; `uncertain` values kept apart).
- **(live)** Done when the tests pass and the project owner opens a recording in the label window, saves a label,
  sees a draft written meanwhile, and marks a frame checked (spec criterion 7).

### Step 13. Part 1 records and documents

- Changes the capability records: `tcw capabilities set frames/local-capture --status Supported`,
  `tools/record --status Partial`, `tools/doctor --status Partial`, `tools/label-and-build --status Partial`,
  `tools/check-rules --status Supported`, and adds the new capability with
  `tcw capabilities add tools/collect "Collect data with guided sessions" --status Supported` (body: "As a
  developer or player, I can run a session file that guides me through each step of a recording, checks the
  window size, tags the frames with the declared settings, and samples distinct frames for labelling."), with
  `Subject` set to `recording-and-replay` and `labelling-and-building`. Adds the three taxonomy terms of the spec with `tcw taxonomy add`
  (`Label` and `Session file`, each with `--parent frame/recording`, and `Frame collection`); the features
  `labelling-and-building` and `recording-and-replay` are re-written with their `--vocab` links extended to the
  new terms, or, if `tcw taxonomy` offers a command to add links to an existing feature, that command is used.
- Then the Documentation Sync steps D1 and D2 below.
- Done when `tcw validate` passes and the capability list shows the new statuses.

## Part 2 — investigation findings

### Step 14. Session files and investigation scripts

- Creates `docs/findings-m0.md` with its ten question headings and a "Sessions" section naming the session files
  below, the session files themselves in `sessions/`, and `tools/investigate/` with `layout_measure.py` (finds the 1× "LV." badge and HP/MP/EXP labels, cropped
  from a 1× frame, at a range of scales with OpenCV template matching, and reports the interface area's position
  and scale for each frame), `filter_measure.py` (the question 5 measurement in the spec), and `timing.py`
  (capture times per window size from a recording).
- Session files, each at most 10 minutes, each run with `leafpeek collect`:
  - **`sessions/m0-s1-endurance.yaml`** (questions 1, 8, 9): 1366 × 768 windowed, UI Size Default; steps: play
    normally 2 minutes; minimise for 20 s; play 2 minutes; drag another window over the game for 20 s; play
    2 minutes; resize the window once; play until 10 minutes, typing a note if a macOS permission reminder
    appears. Separately, a note of what happens when the terminal's
    Screen Recording permission is turned off and on (written notes and screenshots of the prompts).
  - **`sessions/m0-s2-sizes.yaml`** (questions 3, 4, 6, 7): one step per combination in the spec's question 4
    list, each with its expected window size and declared settings: 30 seconds standing in a town with the
    status bar clear, then open and close the inventory once, then switch the EXP display format if the game
    allows it.
  - **`sessions/m0-s3-filter.yaml`** (question 5): 1920 × 1080 full screen on a Dell and full screen on the
    built-in screen, UI Size Default; for each, a 20-second step with the filter off then one with it on, without
    moving.
- **(live)** Done when the project owner has run the three sessions and `recording info` shows every step.

### Step 15. Answer the questions

- Changes `docs/findings-m0.md`: for each question, the answer, its evidence (recording names, frame files, probe
  output, measurement output) and its effect on the design. Question 10 reads the reference project's source
  (a fresh copy of `github.com/beanguri/Maple-Classic-Exp-Overlay` in the data folder, never committed) and lists
  each situation with its code location and mark. Small artwork crops without player names, where a picture
  helps, go in `docs/findings-m0/`.
- Done when spec criteria 9 and 11 hold.

### Step 16. Apply the findings to the design

- Changes `docs/design.md`: every change the findings require (for example the window-matching rule, the
  drawing-area rule, display-mode table rows, the filter decision in sections 6.2 and 10), each noted in
  section 19; anything not settled goes in section 18.
- Done when spec criterion 10 holds.

## Part 3 — frame collection

### Step 17. Collection sessions

- Creates one session file per display mode in the spec's collection list (`sessions/m0-collect-<mode>.yaml`),
  each run three times: twice with set `building` and once with set `checking` (the set is given on the command
  line, overriding the file, so a whole recording goes to one set). Each run is about 2 minutes, each mixing ordinary play with the status bar
  clear (most of the time) and partly covered by the inventory (about a quarter of the time), and, once per
  display mode, a moved window, a moved or covered panel, and a minimise and restore.
- **(live)** Done when the project owner has run every session and `collection.yaml` lists every recording.

### Step 18. Draft labels

- Creates `tools/investigate/collection_report.py` (reads `collection.yaml` and the labels, and prints per display mode
  and per set: frames labelled, frames checked, fully visible, partly covered, against the spec's targets).
- `leafpeek collect` has already sampled the frames and filled in their display labels. Claude drafts the
  status-bar values for the sampled frames into each recording's `labels.jsonl`, reading the frames, and
  leaves out and marks `uncertain` anything not readable with certainty.
- Done when every sampled frame has a draft label and `collection_report.py` runs.

### Step 19. Checking

- **(live)** The project owner checks every checking-set frame in `leafpeek label`, and a sample of at least
  one in five building-set frames, correcting drafts as needed.
- Done when `collection_report.py` shows every display mode meeting the spec's targets, with every checking-set
  frame checked (spec criteria 12 and 13), and `docs/findings-m0.md` lists the display modes not collected
  (criterion 14).

## Documentation Sync

`tcw work docs` reports no documentation entries for this project, and `AGENTS.md` has no Documentation Sync
section, so no entry fires. These documents still change with the work, in these steps:

- **D1 (part 1, step 13)**: create `README.md`: what LeafPeek is (one paragraph pointing to
  `docs/design.md`), setup (`python3.14 -m venv .venv`, `pip install -e '.[mac,dev]'`), the Screen Recording
  permission, the data folder, and one line per command.
- **D2 (part 1, step 13)**: add a short "Development" section to `AGENTS.md`: the virtual environment, `pytest`,
  live tests behind `LEAFPEEK_LIVE=1`, `leafpeek check-rules leafpeek/` before committing, and that
  recordings stay in the data folder.
- **D3 (part 1, step 13)**: `docs/design.md`: section 15, add `leafpeek/tools/`, `sessions/` and
  `tools/investigate/` to the package layout, matching what was built; section 13, add `leafpeek collect` and
  session files; section 14.2, add the `step`, `step_end` and `samples.jsonl` parts of the recording format.
- **D4 (part 2, step 16)**: `docs/design.md` changes required by the findings, as step 16 says.

## Verification

What the tests cannot check, and who checks it:

- Spec criteria 2, 3, 4 and 5 (live capture, minimise, window loss, `kill -9`): the project owner runs the
  commands in steps 9 and 10 while Claude reads the output and the recording.
- Spec criterion 7 (the label window): the project owner, in step 12.
- That `close()` really returns within a second under ScreenCaptureKit, and the blue-green-red check: the live
  contract tests in step 8, run by hand, since they need the game.
- The findings' quality (criteria 9–11): the review stage of part 2 reads each answer against its evidence.
- Label correctness in the checking set (criterion 13): the project owner's check in step 19 is the only check;
  nothing automatic can say a label is right.
