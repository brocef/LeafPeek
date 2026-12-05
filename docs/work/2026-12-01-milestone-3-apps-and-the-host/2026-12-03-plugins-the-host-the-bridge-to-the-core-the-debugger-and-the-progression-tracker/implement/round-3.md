# Implement round 3: what the project owner asked for while trying it

- The Debugger no longer compares the EXP in messages with the status bar (commit 31b2769).
- An ended session can be cleared from the screen (commit 31b2769).
- Lines of text are closer together.
- The overlay's own buttons and each plugin's panel have a handle to drag them by. Their places are kept in `overlay.json` in the data folder.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 463 passed, 4 skipped. `check-rules` and `tcw validate` are clean. The overlay was drawn off screen with the Mac code, and a drag was simulated through it; nobody has dragged anything in the game yet.
