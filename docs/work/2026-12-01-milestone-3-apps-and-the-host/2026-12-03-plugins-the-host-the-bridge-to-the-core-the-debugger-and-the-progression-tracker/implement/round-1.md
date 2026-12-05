# Implement round 1: plugins

Commits 8613cac and c25d79f, as planned. The answers to the spec review are in the second.

## Known limits

- The buttons have not been clicked in the real game yet.
- Nothing shows ended sessions; they are in `sessions.jsonl` in the plugin's data folder.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 451 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
