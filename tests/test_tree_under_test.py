"""The tests test the tree they are run in, Git worktrees included, and so do the programs they start.

The shared `.venv` holds an editable install that points at the main working tree; the repository's root `conftest.py` puts
the tree being tested first on `sys.path` and in `PYTHONPATH`, and stops the run if `leafpeek` still comes from elsewhere
(leafpeek.work/2026-12-15-tests-run-in-a-git-worktree-test-the-main-tree-s-code-because-the-shared-virtual-environment-s-editable).
In the main tree the first three tests would pass without it, since both copies are the same; the two inner runs show the
mechanism in any tree.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import leafpeek

TREE = Path(__file__).resolve().parents[1]
OWN = TREE / "leafpeek" / "__init__.py"
ROOT_CONFTEST = TREE / "conftest.py"


def test_leafpeek_comes_from_the_tree_being_tested():
    assert Path(leafpeek.__file__).resolve() == OWN


def test_a_program_started_from_another_folder_imports_the_same_tree(tmp_path):
    done = subprocess.run([sys.executable, "-c", "import leafpeek; print(leafpeek.__file__)"], cwd=tmp_path, capture_output=True,
                          text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stderr
    assert Path(done.stdout.strip()).resolve() == OWN


def test_the_leafpeek_command_imports_the_same_tree(tmp_path):
    """Python's verbose mode names the file each module is loaded from, on standard error."""
    command = Path(sys.executable).with_name("leafpeek.exe" if os.name == "nt" else "leafpeek")
    if not command.exists():
        pytest.skip(f"no leafpeek command next to {sys.executable}")
    done = subprocess.run([str(command), "--version"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=60, env={**os.environ, "PYTHONVERBOSE": "1"})
    assert done.returncode == 0, done.stderr[-2000:]
    # Counted rather than parsed, since a path may hold spaces: every mention of a leafpeek/__init__.py is this tree's.
    mentions = len(re.findall(r"[\\/]leafpeek[\\/]__init__\.py", done.stderr))
    assert mentions > 0
    assert done.stderr.count(str(OWN)) == mentions


def _inner_tree(pytester):
    """A tree of the inner run's own, with a copy of the repository's root conftest and one test."""
    pytester.makeconftest(ROOT_CONFTEST.read_text(encoding="utf-8"))
    pytester.makepyfile(test_inner="""
        import subprocess, sys
        import leafpeek

        def test_the_stand_in_is_used(tmp_path):
            assert leafpeek.WHERE == "stand-in"
            done = subprocess.run([sys.executable, "-c", "import leafpeek; print(leafpeek.WHERE)"], cwd=tmp_path,
                                  capture_output=True, text=True, timeout=60)
            assert done.stdout.strip() == "stand-in", done.stderr
    """)


def test_an_inner_tree_s_own_leafpeek_is_used_by_its_tests_and_their_programs(pytester):
    _inner_tree(pytester)
    pytester.mkpydir("leafpeek").joinpath("__init__.py").write_text('WHERE = "stand-in"\n', encoding="utf-8")
    # Run by hand, not through pytester, which would add the inner tree to PYTHONPATH itself; and without this tree's
    # PYTHONPATH, so that only the inner tree's root conftest can lead the inner test's program to the stand-in.
    environment = {name: value for name, value in os.environ.items() if name != "PYTHONPATH"}
    # The pytest command, as people run it: `python -m pytest` would put the inner tree on the path by itself.
    command = Path(sys.executable).with_name("pytest.exe" if os.name == "nt" else "pytest")
    if not command.exists():
        pytest.skip(f"no pytest command next to {sys.executable}")
    # importlib mode, in which pytest does not put the conftest's folder on sys.path, so the root conftest must.
    done = subprocess.run([str(command), "-p", "no:cacheprovider", "--import-mode=importlib", f"--basetemp={pytester.path / 'inner-temp'}"],
                          cwd=pytester.path, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "1 passed" in done.stdout


def test_a_run_stops_before_any_test_when_leafpeek_comes_from_elsewhere(pytester):
    """The inner tree has no leafpeek, so it is imported from this tree (through PYTHONPATH): the guard stops the run."""
    _inner_tree(pytester)
    result = pytester.runpytest_subprocess(timeout=60)
    output = result.stdout.str() + result.stderr.str()
    assert result.ret == pytest.ExitCode.USAGE_ERROR, output
    assert "would test the wrong code" in output
    assert str(TREE / "leafpeek") in output
    assert "passed" not in output and "failed" not in output
