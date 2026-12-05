# Implement round 1: follow the character

The first implement round; there is no earlier rejection to answer.

## What was done, by plan step

1. **Rules:** `ValueDefinition` and the acceptance rules of `GroupCheck` in `leafpeek/extend.py`.
2. **Accepting values, and 4. sessions and the identity check:** `leafpeek/engine/state.py`, written together.
3. **The status bar's rules:** `LevelAndExp` in `leafpeek/builtin/status_bar.py`.
5. **`leafpeek events`:** `leafpeek/tools/events.py`.
6. **Documents and records:** README, design sections 7, 7.4, 13 and 15, and the four capabilities.

## Acceptance criteria

1 to 8. **Met** with made-up readings: `tests/test_state.py`.
9. **Met:** `test_a_real_recording_gives_only_changes_that_are_in_its_frames`, on `m0-smoke-2026-12-01`.
10. **Met** on 2026-12-03: `leafpeek events --duration 6` on the running game printed the session, the first values, and MP going from 1135
    to 1138.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 161 passed, 4 skipped. `check-rules`: "No forbidden names found." `tcw validate`: 0 errors, 0 warnings.

The tests failed first because `state.py` did not exist, and then passed on their first run. So fourteen behaviours were broken on purpose, one
at a time. Two were not noticed; tests for them were added, and all fourteen are now noticed.

## What the plan or spec got wrong

- The plan named three test files for the state. One, `tests/test_state.py`, holds them all, using the real status bar rules instead of a
  test extension.
- Design 7.4 did not say what happens when a cause for an identity check and the session's name are in the same frame. No check is
  started then; the design says so now.

## Known limits

- The identity check, deaths, level-ups and character switches have been tried only with made-up readings.
- At level 42 the level and EXP stop updating until a frame with a 2 has been recorded (spec, Risks).
- `leafpeek events` and `leafpeek read` each have their own loop over the running game. The engine of part 2 replaces both.

## Records changed

`tools/events` added (Supported); `state/values`, `state/sessions` and `state/events` Partial. This matches `capabilities.yaml`. The project declares no
documentation entries.
