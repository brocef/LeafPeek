# Implement round 1: Milestone 0 part 1, recording tools

The first implement round; there is no earlier rejection to answer.

## What was done, step by step

The epic plan's steps 1–13, in order, in these commits (f750b5b..c255bec):

| Steps | Commit | What |
|---|---|---|
| 1–5 | f750b5b | package skeleton, `leafpeek check-rules`, platform interfaces, recording format and data folder, replay source, `recording info` |
| 6 | 4945246 | Mac probe (`leafpeek/platform/mac/probe.py`); its output is in `~/LeafPeekData/notes/probe-2026-12-01.txt` |
| 6–8 | ac80755 | Mac window finder, permissions, ScreenCaptureKit frame source |
| 9–10 | 6237226 | capture loop shared by `record` and `collect`, `leafpeek record`, `leafpeek doctor` |
| 11 | 33a9a4c, cefb4c2 | session files, `distinct` sampling, `labels.jsonl`, `leafpeek collect`; then the fix for its hanging tests |
| 12 | cefb4c2, 43412b4 | `leafpeek/frames/labelling.py` (the label form without a window), `leafpeek label` (Tk window); "next unchecked" fixed after the live check |
| 13 | 428ac0c | capability and taxonomy records, README, AGENTS.md Development section, design sections 5.3, 13, 14.2, 15 |
| live fixes | 51f291a, c255bec | a minimised window is followed instead of lost every pass; windows smaller than 800 × 600 are ignored |

Bugs found along the way, each fixed at its cause:

- **`collect` tests hung.** The cause was in the tests: keys were scheduled at the moment a window wait ended, so
  `drain()` (which throws away keys typed before the confirmation prompt, as intended) threw them away, and a
  later step waited forever under the fake clock. The tests now share one helper with corrected times, and a
  test still running after 120 simulated seconds fails, naming the keys it still had.
- **`RecordingWriter` took time 0 from the real clock** while `collect` and `record` passed times from their
  own. It now takes a `clock`, and both pass theirs. Real recordings were not affected (both clocks were the
  monotonic clock); recordings made under a fake clock had wrong times. Seen red: a step's `t` came out as
  −475612.
- **"next unchecked" stopped at every frame without a label** (live, step 12): in a collected recording only
  the sampled frames have labels, so it took 40 presses to reach the second sample. It now goes to the next
  label not yet checked.
- **A minimised game was lost and found again every pass** (live, criterion 4): `windows.window_info` asked the
  window list for one window (`kCGWindowListOptionIncludingWindow`), which leaves a minimised window out, so
  it was reported gone, while finding (which lists all windows) found it again. `window_info` now describes the
  window by identifier (`CGWindowListCreateDescriptionFromArray`), whether or not it is on screen; every
  caller goes through it. Test `test_a_minimised_window_is_still_followed_and_reported_minimized`, red before.
- **While the game starts, its 500 × 500 off-screen helper window was taken for it** (live, criterion 4 again):
  it is then the only window the application owns, and it passed the 400 × 300 limit. The limit is now the
  game's smallest size, 800 × 600. Test `test_while_the_game_starts_its_helper_window_is_not_taken_for_it`,
  red before.

Every new test was seen red. Those that passed on their first run (the label model and window tests) were
checked by breaking, one at a time, the behaviour each covers (uncertain values saved as values, a bad number
guessed, the drafter dropped, next-unchecked ignoring checks, the window ignoring drafts on disk, moving
discarding unsaved changes); each break turned exactly one test red.

## Test results (run just now, 2026-12-02)

- `.venv/bin/pytest -q`: **64 passed, 2 skipped** (the 2 skipped are the live tests).
- `LEAFPEEK_LIVE=1 .venv/bin/pytest -q tests/platform_contract`, with the game running: **2 passed**.
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0, "No forbidden names found."
- `tcw validate`: 0 errors, 0 warnings.
- `.venv/bin/leafpeek doctor`: exit 0, drawing size 1366 × 768, captured 1366 × 768 (matches); 20 captures
  averaged 117 ms this time (48–70 ms in earlier runs today; the game was busier, and this is noted, not
  explained).

## Acceptance criteria (spec, part 1)

1. Met. The `.venv` (Python 3.14.10 installed by uv; see below) installs `-e '.[mac,dev]'`; `--help` lists
   `record`, `collect`, `recording`, `label`, `doctor`, `check-rules`.
2. Met: doctor above.
3. Met: `m0-ten-minutes-2026-12-02`, 600 s at 4 per second: 2,400 frames (at least 2,300 needed), every PNG
   its entry's drawing size, no capture failures, no interval over 0.5 s, `recording info` exit 0.
4. Met for minimising and closing, after the two fixes above: `m0-interruptions-3-2026-12-02` shows 20
   `minimized` failures while minimised and frames again after restoring; on closing, about 1 s of
   `minimized` (the window hides before it goes), then `window_lost` and 41 `window_gone` until a window was
   found again. The 800 × 600 fix that followed was checked by a test, not by another live run (the project
   owner chose to skip it).
5. Met: `m0-kill-2026-12-02` killed with signal 9 after 20 frames: 22 complete lines, 20 PNGs, `recording
   info` exit 0. A cut-off last line is covered by the existing test.
6. Met: the test writes and reads a recording with a cut-off last line; by hand, replaying the criterion 3
   recording returned exactly the entries of its `recording.jsonl`.
7. Met, live with the project owner on `example-20261202-142230`: frames shown, labels saved, a draft written
   by Claude into the file appeared in the open window within a second, frame 41 marked `checked_by: brian`.
8. Met: `tests/test_collect.py` covers the fake-platform part; live, `collect sessions/example.yaml` ran to its
   summary (80 frames, both steps ended by time, 4 distinct samples with pre-filled display labels; no
   `collection.yaml`, since the example's set is `none`).
9. Met: `check-rules` above; `tests/test_rules.py` covers the `CGEventPost` case. `record` also exits 0 after
   Ctrl+C (checked by sending SIGINT to the process alone).

## What the plan or spec got wrong

- **Finding the window** (spec): the game was to be matched by "maplestory" in the owning application's name
  **or title**. Titles caught a Discord window; only the application's name is used now. The minimum size of
  400 × 300 let the 500 × 500 helper window through; it is 800 × 600 now. Both corrected in the spec and
  design section 5.3.
- **The built-in screen** is 1800 × 1169 points at scale 2, not about 1512 × 982 as the spec assumed.
  Corrected in the spec.
- **"Tk ships with Python"** (spec) is not always true: no Python on this Mac had it (pyenv builds without
  tcl-tk, Homebrew's Python without python-tk). The project owner chose the route least likely to affect other
  Python projects: uv was installed with Homebrew and Python 3.14.10 with `uv python install 3.14 --no-bin`
  (nothing added to the command search path), and only this project's `.venv` was rebuilt on it, with the same
  package versions. The spec, README and design now say Tk must be present and how to get it; `leafpeek
  label` says so too when it is missing. Plan item D1's setup line (`python3.14 -m venv .venv`) became the uv
  route in the README, with the plain route as an alternative.
- **The plan's design section 15 list** included `tools/investigate/`, which belongs to part 2 and does not
  exist yet; it was left out of the design until part 2 makes it.
- **Not foreseen:** while the window animates (minimising, restoring, opening), frames are captured at sizes
  that are not game sizes (80 × 113, 829 × 549, 1365 × 796, …), some with the title bar still on, because the
  title bar is found by matching a game width. Each PNG still matches its recorded drawing size, so no criterion
  fails, but anything that reads frames must skip frames whose drawing size is not a game size. Carried to
  part 2 (investigation findings) rather than changed here.
- **Not foreseen:** the collect tests' scripted keys had to allow for `drain()`; the session-file design is
  unchanged, but the tests' helper documents that keys must come after the window wait.

## Records changed

- Capabilities: `frames/local-capture` Supported; `tools/check-rules` Supported; `tools/record`,
  `tools/doctor`, `tools/label-and-build` Partial, each with its gap; `tools/collect` added, Supported, Subject
  `recording-and-replay` and `labelling-and-building`. Matches this item's `capabilities.yaml`.
- Taxonomy: `frame/recording/session-file`, `frame/recording/label`, `frame-collection` added; the features
  `labelling-and-building` and `recording-and-replay` link them (their files were changed directly, since no
  `tcw taxonomy` command adds a link to an existing feature).
- Documents: README.md (new content), AGENTS.md Development section, docs/design.md sections 5.3, 13, 14.2,
  15, and the epic's spec as above.
- Documentation Sync: `tcw work docs` reports no entries and AGENTS.md has no Documentation Sync section, so
  no entry fired; the documents above were the plan's own D1–D3.

## Rejections answered

None: this is the first round.
