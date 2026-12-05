# Implement round 2

Commit 8c38323, for the findings of review round 1:

- 1 and 2: the rule allows 3 to 35% more EXP, and counts with how exact the percentages are, so a small percentage before it no longer stops the EXP.
- 3: the area begins at the highest name.
- 4: if there is another description to the left whose dot is covered, nothing is read.
- 5: kept, and written down: two level-ups while the level cannot be read can count as one, until it is read again. A level that is too low corrects itself.

## Test results (2026-12-04)

`.venv/bin/pytest -q`: 531 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
