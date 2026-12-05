# Implement: what the project owner asked for during qa

Commits 8d882a6 (time to level, mesos per hour), ce66209 (buttons, text size, items) and 73e0e56 (debug pictures, no flicker).

- Each button is a small window of its own. All other clicks go to the game, the keyboard stays with the game, and nothing is sent to it.
- While no other program's window covers the game, the overlay is on a layer above the game's. Checked with a stand-in window brought to the front on layers 0 and 26; not yet with the game.
- `Failures` (`leafpeek/tools/overlay.py`) decides when to save a picture, and `leafpeek/frames/debug.py` writes it.

## Known limits

- Debug pictures are never deleted by LeafPeek.
- Another program's window that is moved over the game is under the overlay for up to a tenth of a second.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 414 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
