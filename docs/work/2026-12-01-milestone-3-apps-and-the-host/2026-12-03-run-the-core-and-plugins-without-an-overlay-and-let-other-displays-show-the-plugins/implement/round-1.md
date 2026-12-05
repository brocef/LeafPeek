# Implement round 1

Commit 662de25, as planned.

- The page for every plugin was tried in Chrome, in a sandboxed iframe on a throwaway server: it showed the progression tracker, and Start session and Pause worked.
- A picture from a real browser's screen sharing has not been tried yet. The test for it is ready and needs the project owner.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 480 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
