# Implement round 2: level-ups, EXP progress, deaths, rates and the EXP tracker

Answers review round 1 (`review/round-1.md`), in commit 6aafedf. Each finding has a test that failed first.

- **1, 2 and 4.** The death rules follow the current HP, not only its changes. A loss seen after the revival goes to the same death. An EXP fall while HP was readable and
  above 0 all the time is a misread, not a death. Design 8.3 says so now.
- **3.** The tracker leaves out both the EXP and the time of a stretch it could not see.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 252 passed, 4 skipped. `check-rules` and `tcw validate` are clean.

## What the plan or spec got wrong

Design 8.3 announced a death for every EXP fall.

## Records changed

None.
