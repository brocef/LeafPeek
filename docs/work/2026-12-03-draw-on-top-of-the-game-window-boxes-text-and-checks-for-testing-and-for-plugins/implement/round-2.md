# Implement round 2: draw on top of the game window

Answers review round 1. Commit 4559d0c.

1. **Finding 1:** the comparison needs both the level and the EXP, and starts again after EXP whose amount is not known.
2. **Finding 2:** shapes are checked when they are made, inside `draw()`.
3. **Finding 3:** a recording that cannot be written ends, and the overlay says why.
4. **Finding 4:** without pictures nothing is counted, so the last answer stays.
5. **Finding 5:** at most one such recording in ten minutes.
6. **Finding 6:** both corrected when pictures come back. These two have no test.

Also run over the game on 2026-12-03 at 1920 × 1200: it started and drew. The status bar is read there; the messages are not yet.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 373 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
