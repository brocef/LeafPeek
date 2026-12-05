---
verdict: accepted
judges: 2
---

# Review round 2: plugins

**Who reviewed:** the author, against round 1's findings. The practice here is one review by another agent per part, so nobody else has read the fixes.

1. Both plugins work over the running game: **partly checked**. Both run over it, with their buttons on screen. Nobody has clicked the buttons in the game yet, which is what qa is for.
2. Misbehaving plugins do not disturb the others: **met**. `tests/test_plugins.py`, now also with a command that cannot run, a failure in the bridge itself, and drawings sent without a pause.
3. Session totals: **met**. `tests/test_progression_tracker.py`, with a test for each case in round 1.
4. The core has no code for either plugin: **met**. They are found in their folder by `host/plugins.py`.

The records in `capabilities.yaml` were read and say what the code does.

`.venv/bin/pytest -q`: 461 passed, 4 skipped. `check-rules` and `tcw validate` are clean.
