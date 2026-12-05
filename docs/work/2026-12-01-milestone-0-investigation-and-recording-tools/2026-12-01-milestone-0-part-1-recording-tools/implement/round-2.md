# Implement round 2: Milestone 0 part 1, recording tools

Answers `review/round-1.md` (rejected, judges 1), item by item from its list "What implement must do". The
changes are in commit 23519bb, plus one test added with this round.

## What was done

1. **Finding 1, `doctor --save`.** The recording is now started before the first capture and uses the clock
   captures are timed by, so its entries are in time order. An existing name prints an error and exits 1. Tests:
   `test_doctor_saves_its_frame_in_time_order`, `test_doctor_refuses_an_existing_save_name`. Also run on the
   game: `m0-doctor-save-2026-12-03` has `window_found` at 0.0114 s and its frame at 0.1792 s; the same command
   again exited 1 with "a recording already exists".
2. **Finding 2, `recording info`.** Step ends are matched by step and attempt, and labelled frames are counted
   once each. Test: `test_info_shows_each_attempt_of_a_redone_step_and_counts_labelled_frames_once`.
3. **Finding 3, plan items round 1 wrongly called done.**
   - (a) The full-screen probe was **not done**. It is handed to part 2, with a comment there.
   - (b) Done: the live test `test_colours_are_blue_green_red` checks the red fill of the HP bar. It skips itself
     when the game is not at 1366 × 768, where the patch was measured.
   - (c) `legacy.py` was **not made**. The old capture call is in `probe.py`, its only user.
   - (d) Done: `test_doctor_fails_on_a_size_mismatch`.
4. **Finding 7, small corrections.** The doctor capability's Gaps name the display mode and font set; PyYAML is in
   the dependency lists of design section 15 and the spec; the notes in `windows.py` say what was confirmed live;
   `collect` shows the window's size at every step, and its summary counts capture failures. Tests:
   assertions in `test_a_full_session`, `test_the_summary_counts_capture_failures`, and, new with this round,
   `test_the_summary_counts_capture_failures_of_an_interrupted_step`.
5. **Findings 4, 6 and 8** are not part of this round, as the review decided. Finding 4 is the inbox item
   `leafpeek.work/2026-12-02-recording-keeps-following-a-hidden-old-window-after-the-game-restarts`; 6 and 8
   are in a comment on part 3.

**Tests seen red.** In a scratch copy, these behaviours were broken one at a time, and each break turned exactly
one test red: doctor's exit code on a mismatch, doctor's clock, doctor's existing name, the failure count, the
failure count on Ctrl+C, the window size at every step, and matching step ends by attempt. The Ctrl+C count had no
test until this check showed it. The colour test was seen red on the running game with blue and red swapped in
`_bridge.py` (patch: blue 195, green 48, red 33); the file was then restored.

## Test results (run 2026-12-03)

- `.venv/bin/pytest -q`: **70 passed, 3 skipped** (the 3 skipped are the live tests).
- `LEAFPEEK_LIVE=1 .venv/bin/pytest -q tests/platform_contract`, game open at 1366 × 768: **3 passed**.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found."
- `.venv/bin/leafpeek doctor`: exit 0, drawing size and captured size both 1366 × 768, 20 captures averaging
  55.7 ms.
- `tcw validate`: 0 errors, 0 warnings.

## What the plan or spec got wrong

- The plan's steps 6 and 8 now carry "Changed during implementation" notes for 3 (a), (b) and (c) above.
- The spec's dependency list left out PyYAML; corrected.
- Implement round 1's "steps 1–13, in order" was wrong, as finding 3 says. That file is left as it was written.

## Records changed

- Capability `tools/doctor`: its Gaps line. No other capability or taxonomy record changed.
- Documentation Sync: `tcw work docs` reports no entries, and AGENTS.md has no Documentation Sync section, so there
  was nothing to evaluate.
