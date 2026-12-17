"""`tools/test.py`, the one command for both passes (the test speed-up item, spec D13 and acceptance criterion 6)."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "test.py"


def _load():
    # Loaded from its file: `test` is also the name of a package in Python's own library.
    spec = importlib.util.spec_from_file_location("leafpeek_tools_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _load()


@pytest.fixture
def tree(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_a():\n    pass\n", encoding="utf-8")
    return tmp_path


def test_only_what_exists_up_to_its_double_colon_is_a_path(tree):
    assert tool.is_path("tests", tree) and tool.is_path("tests/test_a.py", tree)
    assert tool.is_path("tests/test_a.py::test_a", tree) and tool.is_path("tests/test_a.py::test_a[x-1]", tree)
    assert not tool.is_path("tests/test_b.py", tree) and not tool.is_path("-k", tree) and not tool.is_path("test_a", tree)


def test_paths_are_made_absolute_and_everything_else_is_kept(tree):
    made = tool.absolute(["tests/test_a.py::test_a", "-k", "a and not b", "-x"], tree)
    assert made == [str((tree / "tests" / "test_a.py").resolve()) + "::test_a", "-k", "a and not b", "-x"]


def test_the_timing_pass_gets_its_own_options_and_only_the_paths(tree):
    parallel, timing = tool.passes(["tests", "-k", "quick", "-m", "not slow", "-x"], tree)
    folder = str((tree / "tests").resolve())
    assert parallel == [folder, "-k", "quick", "-m", "not slow", "-x"]
    assert timing == ["-m", "timing", "-n", "0", folder]


def test_with_no_paths_the_timing_pass_runs_every_timing_test(tree):
    assert tool.passes(["-k", "quick"], tree)[1] == ["-m", "timing", "-n", "0"]


@pytest.mark.parametrize("given", [["-n", "0"], ["-n0"], ["--numprocesses", "0"], ["--numprocesses=0"], ["-n", "4", "-n", "0"]])
def test_one_process_asked_for_leaves_the_timing_pass_out(tree, given):
    assert tool.passes(given, tree) == (given, None)


@pytest.mark.parametrize("given", [["-n", "4"], ["-n", "0", "-n", "2"], ["-n", "auto"], []])
def test_workers_asked_for_keep_the_timing_pass(tree, given):
    assert tool.passes(given, tree)[1] is not None


@pytest.mark.parametrize("parallel, timing, code", [
    (0, 0, 0), (1, 0, 1), (0, 1, 1), (2, 1, 2), (0, None, 0), (1, None, 1), (5, None, 5),
    (5, 0, 0), (0, 5, 0), (5, 5, 5), (5, 1, 1), (1, 5, 1),
])
def test_the_exit_code_comes_from_both_passes(parallel, timing, code):
    assert tool.exit_code(parallel, timing) == code


def _small_tree(folder: Path, timing_test: str) -> Path:
    """A tree of its own with this script, a plain test, a timing test, and the `timing` marker registered."""
    (folder / "tools").mkdir(parents=True)
    (folder / "tools" / "test.py").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "pytest.ini").write_text("[pytest]\nmarkers =\n    timing: a timing test\n", encoding="utf-8")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_small.py").write_text(
        "import pytest\n\ndef test_plain():\n    pass\n\n@pytest.mark.timing\ndef test_timed():\n" + timing_test, encoding="utf-8")
    return folder


def _run(tree: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(tree / "tools" / "test.py"), "-p", "no:cacheprovider"], cwd=tree,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_the_script_runs_both_passes_from_its_own_tree(tmp_path):
    ran = _run(_small_tree(tmp_path / "small", "    pass\n"))
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "2 passed" in ran.stdout  # the first pass: this small tree's own settings give it no workers, so both tests run
    assert "The timing tests, in one process:" in ran.stdout and "1 passed, 1 deselected" in ran.stdout


def test_a_failing_timing_test_fails_the_script(tmp_path):
    ran = _run(_small_tree(tmp_path / "small", "    assert False, 'too slow'\n"))
    assert ran.returncode == 1, ran.stdout + ran.stderr
    assert "too slow" in ran.stdout
