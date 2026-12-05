# Implement round 1: name the items that dropped, with meowdb's numbers

Commit 7760dd0, as planned.

## Known limits

- The table has three items: those whose names the game shortened in the recordings. 17 others, with whole names, are still to look up.
- The shortened names were matched with what a web search and two pages of meowdb.com show. Their whole item list was not read, so another item that is shown the same way cannot be ruled out.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 428 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
