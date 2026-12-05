# Implement round 1: cut recordings into key moments

The first implement round; there is no earlier rejection to answer. Commits 3393533 and 2e5297f.

## What was done, by plan step

1. **Cutting:** `leafpeek/frames/cutting.py`.
2. **Commands:** `recording moments`, `cut`, `describe` and `list`.
3. **Instructions and records:** `docs/recordings.md`, CLAUDE.md, and the capability.

The first leftovers were deleted on 2026-12-03 with the project owner's agreement.

## Acceptance criteria

1. to 4. **Met:** `tests/test_cutting.py`. `recording list` was also run on the real recordings today.

## Test results (run just now, 2026-12-03)

`.venv/bin/pytest -q tests/test_overlay.py tests/test_clips.py tests/test_cutting.py`: 19 passed.

## What the plan or spec got wrong

Both were written after the code.

## Records changed

`tools/cut-recordings` added, Supported. The project declares no documentation entries.
