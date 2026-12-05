# Implement round 2

Commit fd084bb, for the findings of review round 1:

- 1 and 2: the EXP and its percentage tell how much EXP the level needs. Levels 41 to 43 each need 9.6 to 10.2% more than the one before (measured in the recordings). Below 0.5% of a level nothing is accepted until the level can be told.
- 3: a count is not read when part of another digit can be seen after it.
- 4: a picture that two items share has no name.
- 5: four digits are read. In the last column the fourth digit is cut off, and the count is then unknown.
- 6: not fixed here. Added to the item "Notice a quick change to another character when the name cannot be read".
- 7: windows over the screen's edge no longer ask for a debug picture.

Also, in a commit of its own: a test of the plugins failed at normal priority, before this change too, because an ended plugin's leftover output was read slowly.

## Test results (2026-12-04)

`.venv/bin/pytest -q`, at normal priority: 507 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
