---
verdict: accepted
judges: 2
---

# Review round 2: gain messages

**Who reviewed:** the author, for the two fixes only. The project owner asked for one quick review per part, and that was round 1.

- Criteria 1 to 5: met. Criterion 3 is now met by tests that fail on the code of round 1.
- `helpers/gain-messages` is Partial and names its limits.
- `.venv/bin/pytest -q`: 329 passed, 4 skipped.
