# Plan: tests run in a Git worktree test that worktree's code

Done in the main working tree, as the request requires. Each step leaves the tests passing.

## Step 1: the root conftest

Create `conftest.py` at the repository root. When imported it names its own folder as the tree being tested, puts it first
on `sys.path` and first in `PYTHONPATH` (joined with `os.pathsep`, keeping any value already there), imports `leafpeek`,
and if `Path(leafpeek.__file__).resolve()` is not `<tree>/leafpeek/__init__.py` it calls
`pytest.exit(<message>, returncode=pytest.ExitCode.USAGE_ERROR)`. The message names the tree and the folder `leafpeek`
came from, and says the run would have tested the wrong code.

Done when: `.venv/bin/pytest tests/test_rules.py` passes in the main tree, and a quick check shows the run stops with exit
code 4 when the check fails (first confirming that `pytest.exit` raised while pytest imports a conftest file reaches the
user as a stop with code 4, not as a conftest import error; if it does not, move the check into a `pytest_configure` hook
in the same file).

## Step 2: tests for it

Create `tests/test_tree_under_test.py` with:

- `leafpeek` in this process is the tree's own (the tree being `Path(__file__).resolve().parents[1]`);
- `python -c "import leafpeek; print(leafpeek.__file__)"` started with `cwd=tmp_path` prints the tree's file;
- the `leafpeek` command next to `sys.executable` (`leafpeek`, or `leafpeek.exe` on Windows; the test is skipped if it is
  not there), run with `PYTHONVERBOSE=1` and `--version`, reports loading `leafpeek/__init__` from the tree, read from
  standard error;
- `pytester` (subprocess form): a stand-in tree with the root conftest copied in, a `leafpeek/__init__.py` holding
  `WHERE = "stand-in"`, and a test that checks `leafpeek.WHERE` in its own process and in a `python -c` program started
  from another folder; the inner run passes;
- `pytester` (subprocess form): the same without a `leafpeek` folder; the inner run's exit code is 4 and its output holds
  the guard's message, and its test did not run.

Done when: the file passes in the main tree.

## Step 3: worktree proof (not committed)

`git worktree add .claude/worktrees/wt-check -b wt-check`; in it, change `__version__` in `leafpeek/__init__.py` to a
marker, and add a scratch test there that checks `leafpeek.__version__` in its own process and through
`python -m leafpeek --version`. Run it in the worktree (the marker is seen) and the same check in the main tree (the main
version is seen). Run `tests/test_rules.py`, `tests/test_windows_fonts.py::test_every_template_file_is_packaged` and
`tests/test_tree_under_test.py` in the worktree. The worktree needs the uncommitted files from steps 1 and 2 copied in,
since they are not committed yet. Then `git worktree remove --force` it and `git branch -D wt-check`.

Done when: the outputs are recorded in the implement round.

## Step 4: Documentation Sync

Fired entries:

- `AGENTS.md` [Agent-Rules]: the test setup and its guards change. Add one line: the root `conftest.py` makes a test run
  use the tree it is run in (worktrees included), and stops the run if `leafpeek` came from elsewhere.
- `CONTRIBUTING.md` [Development-Workflow]: running tests changes. Under "Running the tests", say the plain command works in
  a Git worktree too, and what the guard's message means.
- `.tcw/tcw-config.yaml`, the implement rule's `blob`: say `.venv/bin/pytest` in the worktree tests the worktree's code
  (the root `conftest.py` sees to it); no other setup.

Not fired: README.md (all three), `examples/`, docs/plugins.md, docs/displays.md, docs/recordings.md, docs/game-data.md,
docs/items.md, docs/compatibility.md (no player-facing, plugin, display, data or compatibility change), docs/design.md (no
design decision about LeafPeek itself; this is test tooling, which design.md does not describe), release notes (tests and
tooling only).

Done when: `tcw work docs` entries are answered.

## Step 5: checks

Run `.venv/bin/pytest` in full in the main tree (in the background, about 11 minutes),
`.venv/bin/leafpeek check-rules leafpeek/` (exit 0), and `tcw validate`.

## Verification

All six acceptance criteria are checked by the steps above: 1 and 2 by step 3, 3 by step 2, 4 and 6 by step 5, 5 by step
4. Step 3 cannot be a committed test, since it needs a real Git worktree with a changed file; its output is recorded in the
implement round instead.
