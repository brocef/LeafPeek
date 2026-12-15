---
verdict: accepted
judges: 1
---

# Review round 1

**Who reviewed:** the orchestrating session, which did not write the change.

- **Approach:** a root `conftest.py` puts the tree first on `sys.path` and in `PYTHONPATH`, and stops the run (exit 4) if
  `leafpeek` still comes from elsewhere. This is cheaper and harder to forget than a virtual environment per worktree; the
  reasons are in the spec.
- **Checked independently:** a throwaway worktree with `__version__` set to a marker. A new test there saw the marker in
  the test process and in a `python -c` child started from `/`. That test, plus test_rules.py, test_windows_fonts.py and
  test_tree_under_test.py, gave 167 passed (three of those files failed in a worktree before the fix). The worktree and
  its branch were removed.
- **The agent's results:** the full suite on main gave 3457 passed and 46 skipped. Removing each of the three parts made
  one of the new tests fail. check-rules exits 0; `tcw validate` reports 0 errors.
- **Documents:** the implement rule in `.tcw/tcw-config.yaml`, AGENTS.md and CONTRIBUTING.md say how to run tests in a
  worktree.
