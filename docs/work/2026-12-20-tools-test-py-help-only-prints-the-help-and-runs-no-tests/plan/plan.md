# Plan: tools/test.py with an option that only prints runs one pass

One small change in one file, with its tests and one document. No blockers: `tools/test.py` is already on main.

## Steps

1. **Tests first** (`tests/test_tools_test.py`). Add:
   - A parametrized unit test over every spelling in the spec's list, plus `-xh` and `-qV`: `passes` returns the arguments
     unchanged and `None` for the timing pass (criterion 1).
   - A parametrized unit test that `-k h`, `-kh`, `-ph`, `-p h`, `-- -h` and `--setup-plan` keep the timing pass
     (criteria 3 and 4).
   - A test that every name in `tool.ONLY_PRINT` is an option of this run's parser, skipping `--cache-show` when the cache
     plugin was left out (criterion 5).
   - Two program tests in the existing small tree (`_small_tree`, `_run`), for `--help` and `--co`: exit code 0, no
     "The timing tests, in one process:" line, and no "passed" count (criterion 2).

   Done when: run against the current `tools/test.py`, the criterion 1 and 2 tests fail, and the criterion 3 and 4 tests
   pass. The criterion 5 test fails only because `ONLY_PRINT` does not exist yet (criterion 6).

2. **The fix** (`tools/test.py`).
   - Add `ONLY_PRINT`, a frozenset of the spec's option names, next to `VALUE_IS_A_PATH`, with a comment saying why each
     is there.
   - Add a small helper that gives the option names a part stands for: one for a long option; each letter before the
     value for short options written together.
   - In `passes`, return `(parallel, None)` when a part names an option in `ONLY_PRINT`, next to the `-n 0` check.
   - Say so in the module docstring, next to the `-n 0` rule.

   Done when: every test in `tests/test_tools_test.py` passes, and `tests/test_no_fixed_sleeps.py` passes.

3. **Documentation Sync.** Entries checked:
   - `CONTRIBUTING.md` [Development-Workflow] fires: running the tests changes. Add one sentence to "Running the tests"
     after the two passes: an option that only prints (`--help`, `--version`, `--markers`, `--fixtures`, `--co`, ...)
     runs the first pass alone.
   - `AGENTS.md` [Agent-Rules]: does not fire; the command agents run is the same.
   - `docs/design.md` [Design-Decision]: does not fire; how the suite runs (two passes) is unchanged.
   - Release notes [User-Visible]: does not fire; tooling only.
   - The others (README, examples, plugins, displays, recordings, game data, items, compatibility): do not fire.

   Done when: `.venv/bin/python -m leafpeek check-rules leafpeek/` exits 0 and `tcw validate` reports 0 errors.

## Verification

- By hand, once: `tools/test.py --help` from the worktree prints the help and returns in well under the 12 seconds the
  timing pass took, with no "The timing tests" line. The program tests cover this; the hand check is for the real tree.
- Write `implement/round-1.md` with the test counts and the failures seen before the fix.
