# Plan: Milestone 0 part 2 — investigation findings

Steps 14 to 16 of the epic's plan (`leafpeek.work/2026-12-01-milestone-0-investigation-and-recording-tools`,
`plan/plan.md`), in the order below. The project owner's in-game shop is open (2026-12-03), so steps A to C come first:
they need no change to the running game. Step D waits until the shop is closed.

## A. Capture durations in recordings

- Changes `leafpeek/frames/recording.py` (`frame()` takes an optional `took`), `leafpeek/tools/capture_loop.py`
  (times each capture), `docs/design.md` section 14.2, and `tests/test_recording.py` and
  `tests/test_record_and_doctor.py`.
- Done when the tests check that a recorded frame's entry holds its capture's duration, and that replay and
  `recording info` read entries without it.

## B. Session files and investigation scripts (epic step 14, without its live part)

- Creates `sessions/m0-s1-endurance.yaml`, `sessions/m0-s2-sizes.yaml`, `sessions/m0-s3-filter.yaml`, and
  `tools/investigate/layout_measure.py`, `filter_measure.py` and `timing.py`.
- Creates `tests/test_investigate.py`, which makes pictures with a known position, scale and sharpening and checks that
  the scripts measure them, and `tests/test_sessions.py`, which checks that every file in `sessions/` loads.
- Done when those tests pass, and `layout_measure.py` finds the interface at 1× in an existing 1366 × 768 recording.

## B2. Sharp frames on a Retina screen (added 2026-12-03)

Found while trying step B's scripts on the running game: frames captured on the built-in Retina screen were blurred, and
their colours duller, so question 3's answer would have been "the size is right, the pixels are not", and every session
recorded there would have been useless for templates.

- Changes `leafpeek/platform/mac/capture.py` (`game_pixels`; capture at physical size, in sRGB), `docs/design.md`
  sections 5.1 and 5.3, and creates `tests/test_mac_capture_pixels.py`.
- Done when the tests pass and the status bar's artwork in a frame from the Retina screen matches a frame from a Dell
  screen. Recordings made on the Retina screen before this change stay as evidence, but must not be used for templates.
- Still to check in step D: the sRGB setting on a Dell screen.

## C. Answers that need no change to the game

- Creates `docs/findings-m0.md` with its ten headings and a "Sessions" section, and answers what can be answered from
  the running 1366 × 768 window and the recordings of part 1: question 2; question 10; and the parts of 1, 3, 6, 7, 8
  and 9 that those show. Anything else says which session will answer it.
- Done when each answer given names its evidence.

## D. The sessions (live)

- The project owner runs the three sessions. Done when `recording info` shows every step.

## E. The remaining answers, and the design (epic steps 15 and 16)

- Changes `docs/findings-m0.md` and `docs/design.md`.
- Done when the epic's criteria 10 to 12 hold.

## Documentation Sync

`tcw work docs` reports no entries, and `AGENTS.md` has no Documentation Sync section, so none fires. The epic's D4 is
step E. `README.md` does not change: no command does.

## Verification

Whether the answers are right is checked in review, by reading each against its evidence.
