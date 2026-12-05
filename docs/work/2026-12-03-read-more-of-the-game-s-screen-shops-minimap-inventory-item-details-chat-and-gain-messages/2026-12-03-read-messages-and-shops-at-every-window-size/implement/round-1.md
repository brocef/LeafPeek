# Implement round 1: read messages and shops at every window size

The first implement round; there is no earlier rejection to answer. Commit e63ce58. All plan steps are done.

## Acceptance criteria

1. **Met:** `tests/test_sizes_recording.py`. In the 1280 × 720 window the shop was not opened; the same layout is confirmed in full screen.
2. **Met:** the whole suite.
3. **Met:** about 5 ms at 2560 × 1440.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q`: 382 passed, 4 skipped. `check-rules` and `tcw validate` are clean.

## What the plan or spec got wrong

The documents were written after the code, while the project owner was waiting to play.

## Records changed

The gaps of `reading/status-bar`, `reading/shops` and `helpers/gain-messages`.
