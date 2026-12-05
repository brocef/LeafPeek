---
verdict: rejected
judges: 2
---

# Review round 2: Milestone 0 part 1, recording tools

**Who reviewed:** a new read-only reviewer agent (TCW reviewer) that did not write the code. It recommended
`rejected` for one small defect; the session that wrote the code checked it against `doctor.py` and agrees.

## Checks run (by the reviewer, 2026-12-03, at c75ec35)

- `.venv/bin/pytest -q`: 70 passed, 3 skipped (the live tests, which it was told not to run).
- `check-rules leafpeek/`: exit 0; on `tests/fixtures/rules/`: exit 1, naming `forbidden_example.py:1` and
  `CGEventPost`.
- `tcw validate`: 0 errors, 0 warnings.
- It broke the seven behaviours implement round 2 lists, one at a time; each break failed exactly one test.

## Round 1's "What implement must do"

All done, or recorded as not done where that round allowed it (3a, 3c). The fix for item 1 introduced the finding
below.

## Acceptance criteria

Since round 1 the only package code changed is `doctor.py`, `collect.py`, `info.py` and a docstring in
`windows.py`, so round 1's live evidence for the rest is reused.

1. **Met.** Python 3.14.10 with Tk 9.0; `--help` lists the six commands. The install was not repeated.
2. **Met**, partly on implement round 2's account of the live run; the recording saved by that run has a
   1366 × 768 frame and window.
3. **Met.** `m0-ten-minutes-2026-12-02`: 2,400 frames, no failures.
4. **Met**, with round 1's caveat: the run predates the 800 × 600 limit, which only a test covers.
5. **Met.** `m0-kill-2026-12-02` reads cleanly; the cut-off line rests on its test.
6. **Met.** The replay tests pass; round 1's check by hand is reused.
7. **Met.** Frame 41 of `example-20261202-142230` was drafted by claude and checked by brian; the live window is
   the project owner's account.
8. **Met.** `test_collect.py` passes; the live example has 2 steps, 80 frames and 4 labelled samples. It predates
   round 2's two output changes, which are tested.
9. **Met.**

## capabilities.yaml

All six capability records exist with the spec's statuses and match the code. The three taxonomy terms exist and
are linked.

## Findings

**Belongs to this change:**

1. **Accepted.** `doctor --save NAME` creates the recording before the first capture (`doctor.py:38-58`). When no
   picture can be taken (the game is minimised), it leaves a recording without a picture, does not say so, and
   refuses the same name next time. Before round 2 a failed capture saved nothing.

**Needs a separate change:** nothing new.

## What implement must do (round 3), and nothing more

1. Save nothing when the first capture fails, with a test.
