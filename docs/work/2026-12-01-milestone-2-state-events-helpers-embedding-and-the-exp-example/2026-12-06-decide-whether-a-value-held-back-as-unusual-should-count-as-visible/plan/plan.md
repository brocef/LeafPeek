# Plan

1. **`tests/test_state.py`**: one test with two cases (the level rises, the EXP falls), for criteria 1 and 2. Done when it passes.
2. **Break `leafpeek/engine/state.py` for a moment** in each way criterion 3 names, see the test fail, and put the file back. Done when
   `git diff` shows no change in that file.
3. **Compare the wording** in `docs/plugins.md`, `leafpeek/engine/state.py` and `leafpeek/plugin.py` with design 7.3. Change only a
   sentence that contradicts it.
4. **Read each user of `.visible`**: the deaths and gains helpers, the Progression Tracker, the Market Analyzer and the host's
   diagnostics. Write down a sequence of pictures for any that goes wrong.

## Documentation Sync

No entry fires: no behaviour, interface or decision changes. No release note.

## Verification

`tests/test_state.py`, `check-rules leafpeek/` and `tcw validate`. The orchestrator runs the full suite.
