# Implement round 1

Written by the orchestrating session from the builder's report, since the builder committed (6504c7c) without one.

- **Cause:** `leafpeek/tools/rules.py` skipped only `Path(__file__).resolve()`; the main `.venv` is an editable install of the
  main tree, so a worktree's copy of the list file was scanned (138 names, exit 1).
- **Change:** `_list_file(folder)` finds the outermost folder named `leafpeek` with an `__init__.py` among the scanned folder
  and its parents; `scan` skips only its `tools/rules.py`, or nothing. `_THIS_FILE` removed; docstring updated;
  `docs/capabilities/tools/check-rules/description.md` gains one sentence.
- **Tests (`tests/test_rules.py`):** a copy of the tree elsewhere passes; four kinds of real use in a copy are still caught;
  nothing is skipped outside a `leafpeek` package. Broken four ways, the tests failed each time.
- **Checks:** full suite 3463 passed, 46 skipped on the branch; `tcw validate` 0 errors. No documentation entry fires.
