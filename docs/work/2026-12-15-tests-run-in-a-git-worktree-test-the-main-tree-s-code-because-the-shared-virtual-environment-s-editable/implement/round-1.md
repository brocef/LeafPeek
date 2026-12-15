# Implement round 1: tests run in a worktree test that worktree's code

The first implement round; there is no earlier rejection to answer. The work was done in the main working tree, not a
worktree, as the request requires (this item fixes testing in worktrees). Nothing is committed; the orchestrator reviews and
commits.

## What was done, by plan step

1. **Root conftest:** a new `conftest.py` at the repository root. When pytest imports it, it puts its own folder (the
   tree being tested) first on `sys.path` and first in `PYTHONPATH`. A `pytest_configure` hook marked `tryfirst` then
   checks that `leafpeek/__init__.py` is in that tree. If it is not, it calls `pytest.exit` with exit code 4 and a message
   naming both folders.
2. **Tests:** a new file, `tests/test_tree_under_test.py`, with five tests:
   - the in-process `leafpeek` is this tree's;
   - `python -c` started from another folder imports this tree's `leafpeek`;
   - the `leafpeek` command loads only this tree's `leafpeek/__init__.py` (checked with `PYTHONVERBOSE`);
   - an inner run on a stand-in tree uses the stand-in's `leafpeek`, in its own process and in a program it starts;
   - an inner run on a tree with no `leafpeek` stops with exit code 4 and the guard's message, without running a test.

   Each test was checked by breaking the conftest one way at a time: without the `PYTHONPATH` line, without the
   `sys.path` line, and without the guard. Each break made a test fail, and the tests passed again once the file was put
   back.
3. **Worktree proof:** see below. The throwaway worktree and its branch were removed afterwards.
4. **Documentation:** see Documentation Sync.
5. **Checks:** see Test results.

## Worktree proof

The throwaway worktree was `.claude/worktrees/wt-check`, made from fff69d5. Its `leafpeek/__init__.py` had
`__version__ = "9.9.9-worktree-marker"`. A scratch test there printed `leafpeek.__version__` and `__file__` in its own
process, and ran `python -m leafpeek --version` from a temporary folder.

- **Before the fix, in the worktree:** the run printed `in-process: 0.0.1 /Users/brian/Projects/LeafPeek/leafpeek/__init__.py`
  and `subprocess: leafpeek 0.0.1`. Four tests failed: the scratch test, `test_rules.py`'s two check-rules tests, and
  `test_every_template_file_is_packaged`; 103 passed.
- **After the fix, in the worktree** (with the uncommitted files copied in): the run printed
  `in-process: 9.9.9-worktree-marker …/.claude/worktrees/wt-check/leafpeek/__init__.py` and
  `subprocess: leafpeek 9.9.9-worktree-marker`. The scratch test, all of `tests/test_rules.py`,
  `test_every_template_file_is_packaged` and `tests/test_tree_under_test.py` passed: 112 tests.
- **The same scratch test in the main tree** saw `0.0.1` from the main tree, in its own process and in the program it
  started.

## Test results

- `.venv/bin/pytest` in the main tree, full run: **3457 passed, 46 skipped** in 11:43, exit code 0.
- After that run, the inner-run tests were changed (see below) and one comment was added to `conftest.py`. These were
  rerun afterwards:
  - `tests/test_tree_under_test.py`, `tests/test_conftest.py`, `tests/test_rules.py`, `tests/test_cli.py` and
    `tests/test_host_process.py`: 164 passed, 2 skipped.
- `.venv/bin/leafpeek check-rules leafpeek/`: "No forbidden names found", exit code 0.
- `tcw validate`: 0 errors, 0 warnings, 0 unresolved.

## What the plan or spec got wrong

- **The guard could not stop the run while the conftest was being imported.** The plan expected `pytest.exit` to work
  there, but pytest reports it as "ImportError while loading conftest". The check therefore moved into a
  `pytest_configure` hook in the same file. The plan's step 1 had allowed for this.
- **pytest already puts the root conftest's folder on `sys.path`.** Its default "prepend" import mode does this when it
  imports the file, so the conftest's own `sys.path` line matters only under `--import-mode=importlib`. The line was kept,
  with a comment saying why, and the stand-in test now runs its inner run in that mode, so the line has a test of its own.
- **pytester adds its own folder to `PYTHONPATH` for inner runs.** That hid a missing `PYTHONPATH` line from the
  stand-in test. That test now starts its inner run itself, through the `pytest` command, with `PYTHONPATH` removed.
- **A worktree has no `.venv/`.** `.venv/` is ignored by Git, so a worktree has none of its own. "The plain command"
  therefore means the main tree's `.venv/bin/pytest`, given by its path. The implement rule and CONTRIBUTING.md now say
  so.
- **The spec's reading of the item's comment.** The comment said `PYTHONPATH=<worktree>` did not help. It does help when
  passed to `python` (checked); the comment's run most likely did not pass it through. The fix does not rely on it.

## Records changed

- `capabilities.yaml` declares nothing, and no capability or taxonomy record changed.

## Documentation Sync

Fired, and updated:

- **`AGENTS.md` [Agent-Rules]:** one line saying that the same command, run in a worktree, tests that worktree, and that
  the run stops with exit code 4 otherwise.
- **`CONTRIBUTING.md` [Development-Workflow]:** "Running the tests" says how to run the tests in a worktree, and what the
  guard's message means.
- **`.tcw/tcw-config.yaml`:** the implement rule says how to run the tests in a worktree.

Not fired, each for the reason given:

- **`README.md` (all three entries) and `examples/`:** players and the Python interface see no change.
- **`docs/plugins.md`, `docs/displays.md`, `docs/recordings.md`, `docs/game-data.md`, `docs/items.md`:** no plugin,
  display, recording or data change.
- **`docs/compatibility.md`:** no system, window or reader change.
- **`docs/design.md`:** test tooling only; the design does not describe it.
- **Release notes:** tests and tooling only.

## Files

- New: `conftest.py`, `tests/test_tree_under_test.py`.
- Changed: `AGENTS.md`, `CONTRIBUTING.md`, `.tcw/tcw-config.yaml`.
- The item's records: the request, spec, plan, `capabilities.yaml`, the QA plan comment, and this round.
