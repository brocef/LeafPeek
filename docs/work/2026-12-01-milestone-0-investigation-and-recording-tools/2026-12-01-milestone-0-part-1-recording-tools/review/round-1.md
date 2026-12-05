---
verdict: rejected
judges: 1
---

# Review round 1: Milestone 0 part 1, recording tools

**Who reviewed:** a separate read-only reviewer agent (TCW reviewer) that did not write the code, given this
stage's instructions. It recommended `accepted` with findings; the session that wrote the code checked each
finding against the repository and records `rejected`, because two findings are bugs in this change and one is
a false claim in implement round 1, all small and cheap to fix now. Every criterion below is met; the rejection
is for the list under "What implement must do".

## Checks run (by the reviewer, 2026-12-02)

- `.venv/bin/pytest -q`: 64 passed, 2 skipped (the live tests).
- `.venv/bin/leafpeek check-rules leafpeek/`: exit 0; on `tests/fixtures/rules/`: exit 1, naming
  `forbidden_example.py:1` and `CGEventPost`.
- `tcw validate`: 0 errors, 0 warnings.
- `recording info` exit 0 on the five live recordings; a script checked every PNG's size against its entry,
  replay against `read_entries`, and the longest interval between frames.

## Acceptance criteria

1. **Met.** `.venv` is Python 3.14.10 made by uv, leafpeek installed editable, Tk 9.0 imports, `--help` lists
   the six commands.
2. **Met** on the project owner's live run (no doctor output is saved; the reviewer was told not to run it). The
   code exits 0 only when the captured size equals the drawing size (`doctor.py:34-53`).
3. **Met.** `m0-ten-minutes-2026-12-02`: 599.8 s, 2,400 frames, 0 failures, 0 size mismatches, longest interval
   0.291 s.
4. **Met** for minimising and closing in `m0-interruptions-3-2026-12-02` (20 `minimized`, frames again; about 1 s
   of `minimized`, then `window_lost` and 41 `window_gone`). That run predates the 800 × 600 fix (c255bec):
   under the old limit the 500 × 500 helper window was followed for 16 s after reopening. The fix is covered by
   a test only; the project owner chose not to re-run it live. The ~1 s of `minimized` before `window_lost` on
   closing is not in the spec's wording; it is harmless and is recorded here, not changed.
5. **Met.** `m0-kill-2026-12-02`: 22 complete lines, 20 PNGs, reads cleanly. The kill landed between lines; the
   cut-off-line case rests on `test_a_cut_off_last_line_is_ignored`.
6. **Met.** The two tests pass; by hand, replay equals `read_entries` on three live recordings.
7. **Met.** `labels.jsonl` of `example-20261202-142230` shows frame 41 drafted by claude and checked by brian;
   the window test passes; the draft appearing in the open window is the project owner's account.
8. **Met.** `test_collect.py` covers the fake-platform part; the live example recording has 2 steps, 80 frames,
   4 samples with pre-filled labels.
9. **Met.**

## capabilities.yaml

All six records exist with the spec's statuses and describe what the code does, except that
`tools/doctor`'s Gaps line names only readers, while its description also promises the display mode and font
set (both wait for milestone 1). The three taxonomy terms exist and are linked as declared.

## Findings, checked against the code

1. **Accepted, fix now.** `doctor --save` creates its `RecordingWriter` after the first capture and the 20 timed
   captures (`doctor.py:34-51`), so the saved frame's time is negative and before `window_found`. An existing
   `--save` name also raises an unhandled `FileExistsError` where `record` and `collect` print an error and
   exit 1.
2. **Accepted, fix now.** `recording info` keys step ends by step id only (`info.py:40-43`), so a redone step's
   discarded first attempt is shown as kept. Its labelled count (`info.py:51`) counts lines, not distinct frames.
3. **Accepted.** Implement round 1 says "steps 1–13, in order", but four plan items were not done and the round
   does not say so: (a) step 6's full-screen probe on a Dell; (b) step 8's blue-green-red check against a known
   colour patch (the live test checks the shape only); (c) step 8's `legacy.py` (the old capture call sits in
   `probe.py` instead, harmless); (d) step 9's doctor test for a size mismatch.
4. **Accepted, separate work.** Once it follows a window, the capture loop never looks for another
   (`capture_loop.py:53-61`), and `choose` does not prefer windows that are on screen. If the game restarts with
   a new window while the old one is still listed but hidden, recording reports `minimized` until the old one
   goes. No criterion depends on it; part 2's full-screen sessions are where it would show.
5. **No defect** (the 800 × 600 limit refuses no game size or full-screen size; `window_info`'s callers are fine).
6. **No defect** in the label format. Noted for part 3: saving keeps an earlier `checked_by` even when the values
   change after the check.
7. **Accepted, fix now:** `tools/doctor` Gaps line; PyYAML missing from the dependency lists in design section
   15 and the spec; `windows.py` still calls the windowed drawing-area rule an untested assumption; `collect`
   shows the window's size only when it is wrong, while the spec says it shows it at each step. Found while
   checking this finding: `collect`'s summary leaves out capture failures, which the spec lists.
8. **Accepted, part 3:** `collection.yaml` does not record display modes.
9. **No defect:** no forbidden behaviour.

## What implement must do (round 2), and nothing more

1. Finding 1: doctor writes the saved frame with a correct, in-order time, and refuses an existing `--save`
   name with an error and exit 1; tests for both.
2. Finding 2: `recording info` shows each attempt's own discarded state, and counts distinct labelled frames;
   a test.
3. Finding 3: (b) add the colour check to the live test, using a patch whose colour is known; (d) add the
   doctor size-mismatch test; (a) and (c) are recorded in round 2 as not done, (a) handed to part 2 explicitly.
4. Finding 7: the five small corrections listed there.
5. Findings 4, 6 and 8 are not part of round 2: 4 becomes its own work item; 6 and 8 are handed to part 3.
