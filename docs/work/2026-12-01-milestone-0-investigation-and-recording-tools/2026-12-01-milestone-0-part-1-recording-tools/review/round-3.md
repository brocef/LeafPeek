---
verdict: accepted
judges: 3
---

# Review round 3: Milestone 0 part 1, recording tools

**Who reviewed:** a new read-only reviewer agent (TCW reviewer) that did not write the code. The project owner chose
one short review of the round 3 fix only (commit d749f10). It found no defects and recommended `accepted`.

## Checks run (by the reviewer, 2026-12-03, at ca0af53)

- `.venv/bin/pytest -q`: 71 passed, 3 skipped (the live tests).
- `check-rules leafpeek/`: exit 0. `tcw validate`: 0 errors, 0 warnings.

## The round 3 fix

- A failed first capture saves nothing, and the same name works afterwards.
- With a picture, the entries are in time order: the Mac source times a frame after the picture arrives, on the same
  clock doctor uses. Read in the code, not run on the game.
- An existing name is still refused with exit 1.
- `record` and `collect` do not pass the new `start` and behave as before.
- The new test is the only one in its file that fails with the previous `doctor.py`.

## Acceptance criteria

Criteria 1 to 9: **met**, with the evidence in `review/round-2.md`. The only package code changed since is
`doctor.py` and the optional argument in `recording.py`. Criterion 2 (doctor on the running game) was last run live
before this fix; qa should run doctor again.

## capabilities.yaml

As in round 2: every record exists and matches the code. The fix changes none of them.
