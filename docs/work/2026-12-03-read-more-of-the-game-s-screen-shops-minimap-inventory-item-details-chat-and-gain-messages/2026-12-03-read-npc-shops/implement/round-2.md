# Implement round 2: read NPC shops

Answers review round 1. Commit 4559d0c.

1. **Finding 1:** `with_capital_i` decides by the other letters of the word, and refuses words that could be either ("VI" and "Vl"). The gain messages use it too. Words are still taken to begin with a capital, which the capability's gaps say.
2. **Finding 2:** the row is read to the end of its colour, and a text that reaches the end is not read. One row fewer is read in the recording (771): the mouse pointer covers its last columns.
3. **Finding 4:** corrected in the example and the README.

Findings 3 and 5 are older engine behaviour and need an item of their own.

## Test results (2026-12-03)

`.venv/bin/pytest -q`: 373 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
