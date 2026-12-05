# Spec: Milestone 0 — investigation and recording tools

This spec covers the whole epic. Its three parts
(`…/2026-12-01-milestone-0-part-1-recording-tools`, `…-part-2-investigation-findings`,
`…-part-3-frame-collection`) use it as their spec; each part's own spec stage only adds what is specific to it.

## Capability changes

| Capability | Now | After | Why |
|---|---|---|---|
| `leafpeek.capabilities/frames/local-capture` | Missing | Supported | the Mac window finder and frame source exist and pass their checks |
| `leafpeek.capabilities/tools/record` | Missing | Partial | recording and the replay source exist; replay *through an engine* waits for milestone 2 |
| `leafpeek.capabilities/tools/doctor` | Missing | Partial | doctor runs without readers |
| `leafpeek.capabilities/tools/label-and-build` | Missing | Partial | labelling exists; building templates and tables waits for milestone 1 |
| `leafpeek.capabilities/tools/check-rules` | Missing | Supported | the rules scan is cheap and should exist from the first line of code |
| `leafpeek.capabilities/tools/collect` (new) | — | Supported | guided data collection, added at the project owner's request (request, "Added 2026-12-01") |

Taxonomy: three new vocabulary terms, `session-file` (under `frame/recording`: a description of a guided
collection session, step by step), `label` (under `frame/recording`: the correct values for a recorded frame,
written down by a person or drafted and then checked), and `frame-collection` (the labelled set of recordings
used to build templates and to test, split into building and checking sets).

## Problem

There is no code yet (the repository holds only `docs/`, `.tcw/` and project files). Every later milestone
needs lossless recordings of the game, labelled with correct values, and needs facts the design so far takes on
trust from the reference project: how the interface is laid out and enlarged at each setting
(`docs/design.md` section 6.2), whether the filter can be imitated (section 6.2, "Whether the filter can be
drawn"), what frame size macOS gives on a Retina screen (section 5.1), and whether ScreenCaptureKit works from
Python at all (section 5.3). Building readers before checking these would lock wrong assumptions into
templates and tests.

Environment facts, checked on 2026-12-01:

- Python 3.14.6 through pyenv; no `uv`. numpy, OpenCV and PyObjC are not installed yet.
- Wheels exist for Python 3.14 on this Mac: `pyobjc-framework-ScreenCaptureKit` 13.1 (cp314, universal2),
  `opencv-python-headless` 5.1.0.95 (abi3, arm64), `numpy` 2.5.5 (cp314, arm64).
- Displays: the built-in Retina screen (1800 × 1169 points at a backing scale of 2, as the probe reported on
  2026-12-01; the earlier guess of 1512 × 982 was wrong) and two Dell U2417H at 1920 × 1080. No display is 1440 points tall.

## Goals

1. **A Python package** that installs on Python 3.14 (minimum version to be found, design open question 4),
   with a `leafpeek` command and the `[mac]` extra for PyObjC.
2. **The platform layer for Mac** (design section 5): `WindowFinder`, `FrameSource`, `Permissions`, `GameWindow`,
   `Frame`, `CaptureResult` with the reasons of section 5.2 (`stream_lost` is not produced by local capture).
3. **`leafpeek record`**: lossless recordings in the format below, with capture failures, window events and
   notes.
4. **`leafpeek collect`**: a guided data collection mode that runs a session file against the local game
   window, step by step, and turns the result into labelled-for-display, sampled, collection-ready recordings.
5. **The replay source**: reads a recording and hands back its entries in order, as frames and reasons, through
   the same `WindowFinder` / `FrameSource` interfaces, and `leafpeek recording info` summarising a recording.
6. **`leafpeek label`**: a window for viewing recorded frames and writing or checking their labels.
7. **`leafpeek doctor`** without readers.
8. **`leafpeek check-rules`** and the rules test of design section 2.
9. **`docs/findings-m0.md`** answering the ten questions of design section 17.
10. **The frame collection** for every display mode this hardware can show, labelled for the status bar.

## Non-goals

- Readers, display-mode detection, font-set detection, templates, tables, the engine, events (milestones 1–2).
- The frame stream over a network, the capture agent, and crops for the public repository (milestones 4 and 1).
- Window sizes 1440 pixels tall or more, as the request says. The findings list them as not collected.
- Hotkeys (design section 5.3 defers them). Notes during recording are typed into the recorder's own terminal.
- Windows.

## Design

### Package and environment

- `pyproject.toml` at the repository root; package `leafpeek/`; console script `leafpeek`. Dependencies:
  numpy, opencv-python-headless, PyYAML (session files and `collection.yaml`; added during implementation);
  extra `mac`: `pyobjc-framework-ScreenCaptureKit`, `pyobjc-framework-Quartz`.
  The label window uses Tk. Tk does not come with every Python (corrected 2026-12-02): the python.org
  installers and Pythons installed by uv include it, but pyenv builds made without tcl-tk, Homebrew's Python
  without python-tk, and most Linux distributions do not. `leafpeek label` says so when Tk is missing, and the
  README names the Pythons that have it. On the project owner's Mac the virtual environment uses a Python
  installed by uv, so other Python projects there are not touched.
- Developers use a virtual environment inside the repository (`.venv/`, already ignored by `.gitignore`).
- Layout follows design section 15 for the parts this milestone builds: `leafpeek/platform/`,
  `leafpeek/frames/` (recording format and replay), `leafpeek/tools/` (label, doctor, rules scan),
  `leafpeek/cli.py`, `tests/`.

### Platform layer on Mac

As design sections 5.1 to 5.3 say. Specifically:

- **Finding the window.** `CGWindowListCopyWindowInfo`; a window matches when its owning application's name
  contains "maplestory" (ignoring letter case); windows smaller than the game's smallest size, 800 × 600 points
  (the launcher, and the thin strips and 500 × 500 off-screen window the game's application also owns), are
  ignored; the largest match wins. (The limit was 400 × 300 until the live check of 2026-12-02 found the 500 ×
  500 window taken for the game while the game was starting, when it is the only window.) The
  window layer is not used, since it changed between runs. Changed 2026-12-01 from the probe's findings: the
  game runs as the application "MapleStory Classic World", and **titles are not used**, because a Discord
  window titled "...Maplestory Classic World - Discord" was taken for the game when they were.
- **The drawing area.** Frames cover the game's drawing area only, without the macOS title bar. How to find the
  drawing area's offset inside the captured window is a question for part 1 (it may come from the window list,
  or from ScreenCaptureKit's content rectangle); the finding is recorded.
- **Capturing.** ScreenCaptureKit's single-picture capture of one window, with the output size set to the
  drawing size in points, run on its own thread; `grab()` waits up to its timeout. The deprecated
  `CGWindowListCreateImage` is implemented only as a probe for question 2, not as a frame source, unless the
  findings say ScreenCaptureKit cannot be used.
- **Permissions.** `CGPreflightScreenCaptureAccess` for `missing()`, `CGRequestScreenCaptureAccess` for
  `request()`; the message names System Settings › Privacy & Security › Screen & System Audio Recording and the
  application running Python (the terminal when run from source).
- **Pixels** are blue-green-red, 8 bits per channel, as numpy arrays.

### Recording format

Design section 14.2 describes it; this pins it down. A recording is a folder:

```
<name>/
  recording.jsonl      one JSON object per line, in time order
  frames/000001.png    one lossless PNG per whole frame
  labels.jsonl         labels, written by the label tool (absent until labelled)
```

- **First line, the header**: `{"type": "header", "format": 1, "created": "<ISO 8601 with time zone>",
  "clock": "monotonic", "leafpeek": "<version>", "platform": "mac", "os": "<version>", "notes": "<text>"}`.
- **Times** (`t`) are seconds, as decimal numbers, from a monotonic clock, counted from the header's moment.
- **Entries**:
  - `{"type": "frame", "t", "window": <id>, "geometry": {"x", "y", "width", "height"}, "drawing": {"width",
    "height"}, "format": "png", "file": "frames/000001.png"}`, or with `"crops": [{"x", "y", "file"}]` instead
    of `"file"` (crops are written by later milestones; the replay source accepts both now);
  - `{"type": "capture_failure", "t", "reason": "<a section 5.2 reason>", "detail": "<text>"}`;
  - `{"type": "window_found" | "window_lost", "t", "window", "geometry", "drawing"}`;
  - `{"type": "note", "t", "text"}`: a marker typed by the person recording;
  - `{"type": "step", ...}` and `{"type": "step_end", ...}`: the start and end of a guided step (see
    `leafpeek collect` below).
- **Samples** (`samples.jsonl`, written by `leafpeek collect`): one line per sampled frame,
  `{"frame": "<file>", "step": "<id>"}`.
- The recorder appends and flushes one line at a time and writes each PNG before its line, so a recording cut
  short by a crash is valid up to its last complete line. Readers ignore an incomplete last line.
- **Labels** (`labels.jsonl`): one line per labelled frame: `{"frame": "<file>", "display": {"ui_size":
  "default" | "ideal", "filter": true | false | null}, "values": {"level", "exp", "exp_percent", "exp_format",
  "hp", "hp_max", "mp", "mp_max", "character_name", "job"}, "covered": [<value names not visible>],
  "blurred": [<rectangles>], "drafted_by": "<who>", "checked_by": "<who>" | null}`. A value that is visible but
  that the labeller cannot read with certainty is left out and listed in `"uncertain"`. Labels never guess,
  for the same reason readers never do.

### Where recordings live

Recordings show other players' names and chat (design section 14.5), so they are kept **outside the
repository**, in a data folder: `~/LeafPeekData/` by default, or the folder named by the `LEAFPEEK_DATA`
environment variable. The findings and the collection refer to recordings by name and frame file. Nothing from a
recording is committed in milestone 0, except small crops of the game's own artwork that show no player names
or chat, placed in `docs/findings-m0/` when a finding needs a picture.

### `leafpeek record`

`leafpeek record <name> [--rate 4] [--duration <seconds>] [--note <text>]`: finds the game window, captures at
the rate given, writes the recording to the data folder, and prints a one-line status every second (frames,
failures, current drawing size). Typing a line and pressing Return adds a `note` entry. Ctrl+C stops it cleanly.
It refuses to overwrite an existing recording. With no window it waits, writing nothing but the header, and says
so.

### `leafpeek collect`: guided data collection

`leafpeek collect <session file>` runs a **session file** against the game window on this machine. Session
files are YAML, kept in the repository under `sessions/` (they hold no private data), and written by whoever
wants the data. Each names its purpose (for example the findings questions it serves), the collection set its
recordings belong to (`building`, `checking`, or none), and a list of **steps**. Each step gives:

- the instructions shown to the player (what to set and what to do in game);
- the expected window size, if any, and whether the game should be full screen;
- the declared settings (`ui_size`, `filter`), which become the display part of every frame's label in that step;
- how long to record and at what rate;
- how to sample: `all` frames, or `distinct` frames only.

What the player sees and does:

1. The tool shows the step's instructions and the game window's current size, and **waits until the window
   matches the expected size**, saying what is wrong while it does not (it can read the window's size; it cannot
   read the in-game settings, so it asks the player to confirm those by pressing Return).
2. It records for the step's duration with a countdown, writing a `step` entry at the start
   (`{"type": "step", "t", "id", "settings", "instructions"}`) and a `step_end` entry at the end. Return ends a
   step early; `r` then Return redoes it (the earlier attempt's `step_end` says `"discarded": true`); `s` then
   Return skips it.
3. After the last step it **samples** each step's frames (`distinct`: a frame is kept when its bottom eighth,
   where the status bar sits, differs from the last kept frame by more than a set amount, so near-identical
   frames are dropped), writes the samples to `samples.jsonl`, **pre-fills each sampled frame's label** with the
   step's declared display settings, adds the recording to `collection.yaml` with the session's set, and prints a
   summary: frames, failures, samples per step, and steps skipped or redone.

`--set building|checking` on the command line overrides the session file's set, so the same session can be
run several times into different sets. One session is one recording. A session can be stopped with Ctrl+C and the recording keeps every finished step.
`leafpeek record` remains for free-form recording without a session file.

### Replay source and `leafpeek recording info`

`Replay(path)` yields every entry in order; as a `FrameSource` it returns frames and capture reasons in order,
optionally at their recorded pace. `leafpeek recording info <name>` prints the time span, counts of each entry
type, drawing sizes seen, gaps, notes, and how many frames are labelled and checked.

### `leafpeek label`

`leafpeek label <name>`: a Tk window showing one frame at a time, zoomable, with the status bar enlarged
beside it, a form for the label fields, the recording's notes, previous/next, "jump to next unchecked", and a
"checked" button that records who checked it. It reads and writes `labels.jsonl`, keeping drafts written by
another process. Claude drafts labels by reading frames directly and writing `labels.jsonl`; the project owner
spot-checks them in this window.

### `leafpeek doctor`

Prints, in plain words: whether screen recording is permitted (and how to permit it); the game window found
(owner, title, identifier, screen position, size); its screen's backing scale; the drawing size; one capture's
size and whether it equals the drawing size; the time for 20 captures (mean and slowest). Exit code 0 when a
frame of the right size was captured, 1 otherwise. It saves nothing unless `--save <name>` is given.

### `leafpeek check-rules` and the rules test

`leafpeek check-rules <folder>` scans Python files for the forbidden names of design section 2
(process-memory functions such as `task_for_pid`, `mach_vm_read`, `vm_read`, `ReadProcessMemory`,
`WriteProcessMemory`, `OpenProcess`, `ptrace`; input functions such as `CGEventPost`, `CGEventPostToPid`,
`CGEventCreateKeyboardEvent`, `CGEventCreateMouseEvent`, `SendInput`, `keybd_event`, `mouse_event`,
`PostMessage`, `SendMessage`) and prints each match with file and line; exit code 1 on any match. `tests/
test_rules.py` runs it on `leafpeek/`. The list lives in one module so it can grow.

### Findings (`docs/findings-m0.md`)

One section per question of design section 17, each with **Answer**, **Evidence** (recording names and frame
files, log excerpts, measurements), and **Effect on the design** (each change the answer requires, which is
then made to `docs/design.md` in the same change, or listed as an open question). Question-specific decisions:

- **Question 4 (layout and scaling)** covers the combinations this hardware can show, at least: 800 × 600 and
  1366 × 768 windowed (Default and Ideal), 1920 × 1080 full screen on a Dell (Default with the filter off and on,
  and Ideal), and full screen on the built-in screen (Default with the filter off and on, and Ideal) as an extra
  scale. For each, it gives the interface area's position and scale measured from the frames, and the design's
  prediction. The 1440-tall combinations are listed as not collected.
- **Question 5 (the filter)** is answered by measurement: crop the "LV." badge and the EXP-bar digits from a 1×
  frame; enlarge them with the reference project's sharpening model (`SHARP_SIGMA` 0.55, `SHARP_AMOUNT` 1.1)
  and without it; compare each with real frames of the same area at the same scale, filtered and unfiltered,
  using normalised cross-correlation. The answer is **yes** if, at every measured scale, the filtered model's
  score against filtered frames is within 0.02 of the plain model's score against unfiltered frames; otherwise
  **no**, and design section 10's fallback applies. The 0.02 margin is provisional and may be revised in the
  finding, with the reason.
- **Question 8 (timing)** times capture only, per window size, as the request says.
- **Question 10** lists every game situation the reference project handles, with the reference's code location
  and a mark: framework, helper, example program, or not needed.

### Sessions the project owner plays

Part 2 and part 3 each write their **session files** in `sessions/` before recording: the window size and
settings, what to do in game (for example: stand still 20 s; open and close the inventory over the status bar;
drag the window; minimise and restore; gain some EXP). The project owner runs each with `leafpeek collect`.
Each session is at most 10 minutes.

### Frame collection

- A collection file, `collection.yaml`, in the data folder, lists each recording, its display mode, and its set:
  **building** or **checking**; `leafpeek collect` adds each session's recording to it. A whole recording goes to one set, so near-identical frames never end up in both.
- Targets for each display mode collected: at least 30 labelled frames with the status bar fully visible and 10
  with it partly covered in the checking set, at least as many in the building set, plus at least one recording
  each of a moved window, a moved or covered panel, and minimise and restore.
- Display modes collected: 1× `exact` (from 800 × 600 or 1366 × 768, under both UI sizes), 1.40625× `smooth` and
  `smooth_filtered` (1920 × 1080 full screen), and, if question 4 confirms the scale, the built-in screen's
  full-screen scale under `smooth` and `smooth_filtered`.

## Acceptance criteria

Part 1, recording tools:

1. `python -m venv .venv && .venv/bin/pip install -e '.[mac]'` succeeds on this Mac with Python 3.14, and
   `.venv/bin/leafpeek --help` lists `record`, `collect`, `recording`, `label`, `doctor` and `check-rules`.
2. With the game running, `leafpeek doctor` exits 0 and reports a drawing size equal to the size of the frame
   it captured.
3. A 10-minute `leafpeek record` at 4 frames per second produces a recording that `leafpeek recording info`
   reads with no errors, holding at least 2,300 frame entries (allowing for some capture time), each PNG's size
   equal to its entry's drawing size.
4. Minimising the game during a recording produces `capture_failure` entries with reason `minimized`;
   restoring it resumes frames. Closing the game produces `window_lost` and then capture failures with
   `window_gone` until a window is found again.
5. Killing `leafpeek record` with `kill -9` mid-recording leaves a recording that `recording info` reads, up to
   the last complete line.
6. The replay source returns the same entries, in the same order, as `recording.jsonl` holds. A test checks this
   on a small recording it writes itself from generated frames, including a cut-off last line; it is also run by
   hand on the recording from criterion 3.
7. `leafpeek label` opens a recording, shows its frames, saves a label, keeps a draft written by another
   process, and marks a frame checked.
8. `leafpeek collect` runs a session file step by step against a fake platform in a test: it does not start a
   step until the window has the expected size; it writes `step` and `step_end` entries with the declared
   settings; a redone step's first attempt is marked discarded; afterwards `samples.jsonl` holds only distinct
   frames, each sampled frame's label carries the step's display settings, and `collection.yaml` lists the
   recording in the session's set. **(live)** The project owner runs one real session file through to its summary.
9. `leafpeek check-rules leafpeek/` exits 0; on a test file containing `CGEventPost` it exits 1 and names the
   file and line. `pytest` passes.

Part 2, findings:

10. `docs/findings-m0.md` has a section for each of the ten questions, each with an answer, evidence that names
   recordings, frame files, logs or measurements, and its effect on the design.
11. Every design change the findings require is made in `docs/design.md` in the same change, or listed in
    design section 18.
12. Question 5's answer states the scores it measured and applies the rule above.

Part 3, frame collection:

13. `collection.yaml` lists recordings for every display mode named above, each in exactly one set.
14. Each display mode collected meets the targets above, with every frame in the checking set labelled and
    marked checked by the project owner.
15. The findings list the display modes not collected (at least the three 1440-tall ones).

## Risks

- **ScreenCaptureKit from Python may not work well** (its results arrive asynchronously, and permission prompts
  attach to the terminal application). If it fails, part 1 tries the deprecated call (question 2), and the
  design's Mac capture section changes. This is the largest risk, so part 1 tries it first.
- **The game's window under CrossOver** may report an unexpected owner name, title or size, or include a title
  bar in the capture; full-screen mode may put the game in its own Space that capture cannot see. Part 1's
  first task is a probe that prints what the window list and ScreenCaptureKit report.
- **macOS 26 repeats the screen-recording permission reminder** for some applications; recordings may be
  interrupted by it. Question 9 records what happens.
- **Labelling effort.** Hundreds of frames need labels; drafting by Claude and spot-checking keeps the project
  owner's time low, but a drafting mistake that the spot check misses would put a wrong value in the checking
  set. Checking-set frames are therefore all checked, not sampled (criterion 14).
- **The project owner's time to play.** Sessions are short and scripted in advance.
- **Private data.** Recordings stay outside the repository; `.gitignore` already ignores `recordings/` in case
  one is placed in the repository by mistake.
