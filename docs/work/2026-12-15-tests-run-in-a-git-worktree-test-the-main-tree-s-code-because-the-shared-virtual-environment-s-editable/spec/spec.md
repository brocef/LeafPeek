# Spec: tests run in a Git worktree test that worktree's code

## Capability changes

None. Only the project's own test setup changes; no player or plugin author capability is added, changed or removed.
`capabilities.yaml` declares nothing.

## Problem

`.venv/` holds an editable install of LeafPeek: `__editable___leafpeek_0_0_1_finder.py` maps the name `leafpeek` to
`/Users/brian/Projects/LeafPeek/leafpeek` (its `MAPPING`, line 9). The finder is added to the end of `sys.meta_path`
(lines 75-76), so Python's normal search of `sys.path` (`PathFinder`) runs first, and the editable finder answers only when
no folder on `sys.path` holds a `leafpeek` package.

`.venv/bin/pytest` does not put the current folder on `sys.path`, and with `tests/` having no `__init__.py`, pytest puts
only `tests/` itself there. So in a worktree no folder on `sys.path` holds `leafpeek`, and the editable finder loads the
main tree's copy. Checked 2026-12-15: in `.claude/worktrees/agent-afb14cc12a64a3ff8`, plain `python -c "import leafpeek"`
(which puts the current folder first) and `PYTHONPATH=<worktree> python -c ...` both load the worktree's copy; only the
pytest command does not. (The item's comment says `PYTHONPATH` did not help; with `python` it does, so that report was
probably a run that did not pass the variable through. Either way, the fix below does not depend on the owner setting it.)

The tests find the repository through their own file (`tests/test_rules.py:12`, `tests/test_windows_fonts.py:23`), so in a
worktree they compare the worktree's files with the main tree's package. That is why the three tests named in the request
fail; the worse effect is the silent one, where a changed module is never run.

Programs the tests start: most use `sys.executable` with `-m leafpeek` or `-c` and pass `os.environ` on, sometimes with
changes (`tests/test_host_process.py:28`, `tests/test_browser_share.py:224`, `tests/test_cli.py:33`,
`tests/test_cli_openblas.py:26`); the host starts plugins with `{**os.environ, ...}` (`leafpeek/host/plugins.py:247`).
None runs Python with `-I` or `-E`, which would ignore `PYTHONPATH` (searched `tests/` and `leafpeek/`). `python -m`
puts the current folder first, which is the worktree only while no test has changed folder.

## Goals

1. `.venv/bin/pytest` run in any copy of this repository imports that copy's `leafpeek`, with no extra setup.
2. Programs the tests start (`python -m leafpeek`, `python -c`, the `leafpeek` command in `.venv/bin`, host processes,
   plugins) import the same copy, wherever their current folder is.
3. The run stops before any test, with a plain message and pytest's usage-error exit code (4), if `leafpeek` was imported
   from outside the tree being tested.
4. The implement-stage rule and CONTRIBUTING.md say that the plain command is enough in a worktree, and what the guard's
   message means.

## Non-goals

- A virtual environment per worktree.
- Changing the editable install or how players install LeafPeek.
- Removing old worktrees.

## Design

**Options weighed.**

- *A virtual environment per worktree.* Fully separate, but each worktree pays several minutes and a few hundred
  megabytes (OpenCV, NumPy, PyObjC), must find a Python that includes Tk, and an agent that forgets to make one silently
  falls back to the shared `.venv` and the same problem. It still needs the guard.
- *pytest's own `pythonpath = ["."]` setting.* Fixes the tests' own imports, but not the programs they start, and has no
  guard. Two of three parts would still have to live in a conftest file.
- *A conftest file at the repository's root* (chosen). One small file, no setup, covers the test process and the programs
  it starts, and holds the guard.

**The chosen design: a new `conftest.py` at the repository root.** pytest loads it before `tests/conftest.py`, since it
loads the conftest files of parent folders first, and `pyproject.toml` (the root folder) is where it stops looking. When it
is imported it:

1. names the tree being tested: the folder the file is in;
2. puts that folder first on `sys.path`, so `PathFinder` finds its `leafpeek` before the editable finder is asked;
3. puts that folder first in the `PYTHONPATH` environment variable, so every program started with `os.environ` (or a copy
   of it) does the same, wherever its current folder is;
4. imports `leafpeek` and checks that `leafpeek/__init__.py` lies in that folder. If it does not (for example because
   something imported `leafpeek` earlier), it stops the run with a message naming both folders and saying the run would
   have tested the wrong code; the exit code is 4.

The file is at the root rather than in `tests/conftest.py` because `tests/test_conftest.py` copies `tests/conftest.py`
into temporary folders for its inner runs (`tests/test_conftest.py:164`), where a check against "the folder this file is
in" would always fail. Inner runs are in temporary folders outside the repository, so the root file is not loaded there;
`_inner` already puts the real tree on `PYTHONPATH` (`tests/test_conftest.py:166`).

**Tests.** A new `tests/test_tree_under_test.py`:

- the imported `leafpeek` is the tree's own (the guard's condition, checked again as a test);
- a `python -c "import leafpeek"` started from a temporary folder, and the `leafpeek` command in the interpreter's folder
  (found by `PYTHONVERBOSE`, which prints where each module is loaded from), both load the tree's `leafpeek`;
- through `pytester` in a subprocess: a temporary tree holding a copy of the root conftest and a tiny stand-in `leafpeek`
  package runs its tests against that stand-in, and a program its test starts from another folder sees the stand-in too;
- through `pytester` in a subprocess: a temporary tree holding a copy of the root conftest but no `leafpeek` stops with exit
  code 4 and the guard's message, without running its test.

In the main tree the first two bullets pass whatever the fix does, since both copies are the same. The `pytester` tests
prove the mechanism in any tree, and the worktree proof in the implement round shows it on a real worktree.

**Sweep.** Other places that work out the repository from a test file's position (17 files under `tests/`, by searching
for `parent.parent` and `parents[1]`) all name the tree being tested, which after this fix is also where `leafpeek` comes
from; none needs to change. `tests/test_logs.py:486` adds the folder of `leafpeek.__file__` to `PYTHONPATH`, which is now
the same folder. Outside the tests, the `leafpeek` command the owner runs still loads the main tree; that is the editable
install working as intended.

## Acceptance criteria

1. In a throwaway worktree whose `leafpeek/__init__.py` has a changed `__version__`, a test run by `.venv/bin/pytest`
   there sees the changed version both in its own process and from `python -m leafpeek --version` started with
   `os.environ`; the same test in the main tree sees the main tree's version.
2. In that worktree, `tests/test_rules.py` and
   `tests/test_windows_fonts.py::test_every_template_file_is_packaged` pass (all their tests).
3. `tests/test_tree_under_test.py` passes in the main tree, including the guard's exit code 4 and its message.
4. `.venv/bin/pytest` in the main tree passes in full.
5. The implement rule in `.tcw/tcw-config.yaml` and CONTRIBUTING.md say that `.venv/bin/pytest` in a worktree tests that
   worktree, and what to do if the guard stops a run.
6. `.venv/bin/leafpeek check-rules leafpeek/` exits 0 and `tcw validate` passes.

## Risks

- *A test that sets its own environment without `os.environ`* would start a program that misses `PYTHONPATH`; none does
  today (searched). If one is added in a worktree, it would load the main tree's code in that program only; the
  `-m leafpeek` case still works while the current folder is the worktree.
- *Something imports `leafpeek` before the root conftest* (a pytest plugin, for example). None does today; if it happens,
  the guard stops the run rather than testing the wrong code.
- *A worktree made from a commit before this change* has no root conftest and keeps the old behaviour; the guard cannot
  catch that. Worktrees made after it is merged have it.
