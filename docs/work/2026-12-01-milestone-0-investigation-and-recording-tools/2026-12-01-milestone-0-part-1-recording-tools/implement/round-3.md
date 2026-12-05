# Implement round 3: Milestone 0 part 1, recording tools

Answers `review/round-2.md` (rejected, judges 2), which has one item.

## What was done

`doctor --save` now makes its recording only once there is a picture to save (`leafpeek/tools/doctor.py`). So that
the entries stay in time order (review round 1, finding 1), `RecordingWriter` takes an optional `start`: the clock
reading that time 0 stands for. Doctor passes the reading from just before the capture. `record` and `collect` do
not pass it and behave as before.

Test: `test_doctor_saves_nothing_when_there_is_no_picture`, red before the fix.

A side effect: an existing name is now refused after the first capture instead of before it. The result is the same
(an error and exit 1).

## Test results (run 2026-12-03)

- `.venv/bin/pytest -q`: **71 passed, 3 skipped** (the live tests).
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found."
- `tcw validate`: 0 errors, 0 warnings.
- Not run on the game since this fix.

## What the plan or spec got wrong

Nothing new. The defect came from implement round 2's own fix.

## Records changed

None. Documentation Sync has no entries.
