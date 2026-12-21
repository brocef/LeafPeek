"""`tools/test.py`, the one command for both passes (the test speed-up item, spec D13 and acceptance criterion 6)."""

from __future__ import annotations

import importlib.util
import re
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


def _chosen(arguments, where):
    """What the timing pass gets after its own `-m` and `-n 0`."""
    timing = tool.passes(arguments, where)[1]
    assert timing[0] == "-m" and timing[2:4] == ["-n", "0"]
    return timing[4:]


def _marks(arguments, where):
    return tool.passes(arguments, where)[1][1]


def _table(config):
    return {name: action.nargs for action in config._parser.optparser._actions for name in action.option_strings}


READ_OPTIONS = tool.read_options  # the real one, before the fixture below stands in for it


@pytest.fixture(autouse=True)
def options_of_this_run(pytestconfig, monkeypatch):
    """`passes` asks pytest for its options in a process of its own; these unit tests give it this run's instead, read once."""
    table = _table(pytestconfig)
    monkeypatch.setattr(tool, "read_options", lambda arguments: table)
    return table


def test_the_options_read_are_this_run_s_own(pytestconfig, options_of_this_run):
    """What `read_options` learns from the installed pytest is what this run's own parser holds, plugins included."""
    read = READ_OPTIONS(list(pytestconfig.invocation_params.args))  # the same plugins: `-p no:cacheprovider`, for example
    assert {"-k", "--deselect", "--numprocesses", "-p"} <= read.keys()  # the parser was read, xdist included
    assert read == options_of_this_run, (set(read) ^ set(options_of_this_run))


def test_a_plugin_left_out_with_no_has_no_options():
    assert "--cache-show" in READ_OPTIONS([]) and "--cache-show" not in READ_OPTIONS(["-p", "no:cacheprovider"])


def test_options_that_cannot_be_read_stop_the_script_with_a_reason(capsys, monkeypatch):
    monkeypatch.setattr(tool, "read_options", READ_OPTIONS)
    assert tool.main(["--no-such-option-anywhere"], Path.cwd()) == 4
    said = capsys.readouterr().err
    assert "could not learn pytest's options" in said and "--no-such-option-anywhere" in said


@pytest.mark.parametrize("given, split", [
    (["--two", "a", "b", "tests"], [("--two", None), ("", "tests")]),
    (["--many", "a", "b", "-x", "tests"], [("--many", None), ("-x", None), ("", "tests")]),
    (["--maybe", "tests"], [("--maybe", "tests")]),
    (["--maybe", "-x", "tests"], [("--maybe", None), ("-x", None), ("", "tests")]),
    (["-xw", "tests"], [("-w", "tests")]),
])
def test_options_with_other_numbers_of_values_are_split_as_argparse_splits_them(given, split):
    table = {"--two": 2, "--many": "+", "--maybe": "?", "-x": 0, "-w": None}
    assert [(part.option, part.value) for part in tool.parts(given, table)] == split


def test_paths_are_made_absolute_and_everything_else_is_kept(tree):
    given = ["tests/test_a.py::test_a[x-1]", "-k", "a and not b", "-x", "tests/test_b.py"]
    file = str((tree / "tests" / "test_a.py").resolve())
    assert tool.passes(given, tree)[0] == [file + "::test_a[x-1]", "-k", "a and not b", "-x", "tests/test_b.py"]


def test_the_timing_pass_gets_what_chooses_tests_and_no_other_option(tree):
    parallel, timing = tool.passes(["tests", "-k", "quick", "-m", "not slow", "-x", "--tb", "short", "--maxfail=2"], tree)
    folder = str((tree / "tests").resolve())
    assert parallel == [folder, "-k", "quick", "-m", "not slow", "-x", "--tb", "short", "--maxfail=2"]
    assert timing == ["-m", "timing and (not slow)", "-n", "0", "-k=quick", folder]


def test_with_no_arguments_the_timing_pass_runs_every_timing_test(tree):
    assert tool.passes([], tree) == ([], ["-m", "timing", "-n", "0"])


@pytest.mark.parametrize("given", [["-k", "web"], ["-kweb"], ["-k=web"], ["-xk", "web"], ["-xkweb"], ["-k", "other", "-k", "web"]])
def test_names_reach_both_passes_in_every_form(tree, given):
    (tree / "web").mkdir()  # a folder named as the value is not a path of tests
    assert tool.passes(given, tree)[0] == given
    assert _chosen(given, tree) == ["-k=web"]


@pytest.mark.parametrize("given", [["-m", "tests"], ["-mtests"], ["-m=tests"], ["-qm", "tests"], ["-m", "slow", "-m", "tests"]])
def test_marks_are_joined_to_the_timing_pass_s_own_in_every_form(tree, given):
    assert tool.passes(given, tree)[0] == given
    assert _marks(given, tree) == "timing and (tests)" and _chosen(given, tree) == []


@pytest.mark.parametrize("given", [["-k", ""], ["-m", ""], ["-k", "a", "-k", ""]])
def test_an_empty_choice_chooses_everything_as_pytest_takes_it(tree, given):
    assert _marks(given, tree) == "timing" and _chosen(given, tree) == []


@pytest.mark.parametrize("option", ["--ignore", "--ignore-glob"])
def test_what_is_ignored_reaches_both_passes_from_the_caller_s_folder(tree, option):
    inside = str((tree / "tests").resolve() / "test_a*")
    for given in ([option, "test_a*"], [f"{option}=test_a*"]):
        parallel, _ = tool.passes(given, tree / "tests")
        assert parallel in ([option, inside], [f"{option}={inside}"]) and _chosen(given, tree / "tests") == [f"{option}={inside}"]


def test_a_deselected_test_is_named_from_the_tree_as_pytest_names_it(tree, monkeypatch):
    monkeypatch.setattr(tool, "TREE", tree.resolve())
    for given in (["--deselect", "test_a.py::test_a"], ["--deselect=test_a.py::test_a"]):
        assert _chosen(given, tree / "tests") == ["--deselect=tests/test_a.py::test_a"]
        assert tool.passes(given, tree / "tests")[0][-1].endswith("tests/test_a.py::test_a")
    # One that names nothing in the caller's folder already starts at the tree's, and is kept.
    assert _chosen(["--deselect", "tests/test_a.py::test_a"], tree / "tests") == ["--deselect=tests/test_a.py::test_a"]


def test_a_deselected_test_seen_from_another_tree_keeps_its_name(tree):
    """Started from the main tree, a worktree's script must not turn the name into a path in the main tree."""
    assert _chosen(["--deselect", "tests/test_a.py::test_a"], tree) == ["--deselect=tests/test_a.py::test_a"]


@pytest.mark.parametrize("option", ["--junitxml", "--basetemp", "--rootdir", "-c", "--log-file"])
def test_another_option_s_path_is_made_absolute_and_goes_to_the_parallel_pass_only(tree, option):
    there = str((tree / "tests").resolve())
    assert tool.passes([option, "tests"], tree) == ([option, there], ["-m", "timing", "-n", "0"])
    assert tool.passes([f"{option}=tests"], tree) == ([f"{option}={there}"], ["-m", "timing", "-n", "0"])


@pytest.mark.parametrize("given", [["-p", "tests"], ["--tb", "tests"], ["-W", "tests"], ["--durations", "tests"], ["--cache-show", "tests"]])
def test_an_option_s_value_is_never_a_path_of_tests(tree, given, options_of_this_run):
    if given[0] not in options_of_this_run:
        pytest.skip(f"{given[0]} belongs to a plugin this run left out; its value is then a path, as pytest takes it")
    if given[0] in tool.ONLY_PRINT:  # `--cache-show`: no timing pass at all, so no path in it either
        assert tool.passes(given, tree) == (given, None)
    else:
        assert tool.passes(given, tree)[0] == given and _chosen(given, tree) == []


def test_everything_after_two_dashes_is_a_path(tree):
    folder = str((tree / "tests").resolve())
    assert tool.passes(["-x", "--", "tests"], tree) == (["-x", "--", folder], ["-m", "timing", "-n", "0", folder])


@pytest.mark.parametrize("given", [["-n", "0"], ["-n0"], ["--numprocesses", "0"], ["--numprocesses=0"], ["-n", "4", "-n", "0"], ["-xn0"]])
def test_one_process_asked_for_leaves_the_timing_pass_out(tree, given):
    assert tool.passes(given, tree) == (given, None)


@pytest.mark.parametrize("given", [["-n", "4"], ["-n", "0", "-n", "2"], ["-n", "auto"], [], ["-k", "-n0"]])
def test_workers_asked_for_keep_the_timing_pass(tree, given):
    assert tool.passes(given, tree)[1] is not None


ONLY_PRINTS = ["--help", "-h", "-V", "--version", "--markers", "--fixtures", "--funcargs", "--fixtures-per-test", "--co",
               "--collect-only", "--collectonly", "--cache-show"]


@pytest.mark.parametrize("given", [[option] for option in ONLY_PRINTS] + [["-xh"], ["-qV"], ["tests", "-k", "web", "--co"]])
def test_an_option_that_only_prints_leaves_the_timing_pass_out(tree, given):
    """It runs no test, and the first pass prints all there is to print: the timing pass would only run tests nobody asked for."""
    parallel, timing = tool.passes(given, tree)
    assert timing is None
    assert parallel == [str((tree / "tests").resolve()) if argument == "tests" else argument for argument in given]


@pytest.mark.parametrize("given", [["-k", "h"], ["-kh"], ["-ph"], ["-p", "h"], ["--", "-h"], ["-k=-V"], ["--setup-plan"]])
def test_a_value_that_looks_like_such_an_option_keeps_the_timing_pass(tree, given):
    assert tool.passes(given, tree)[1] is not None


def test_every_option_that_only_prints_is_one_of_pytest_s(options_of_this_run):
    assert set(tool.ONLY_PRINT) == set(ONLY_PRINTS)
    missing = set(tool.ONLY_PRINT) - set(options_of_this_run)
    if "--cache-show" in missing and "--cache-clear" not in options_of_this_run:
        missing.discard("--cache-show")  # belongs to the cache plugin, which this run left out
    assert not missing


@pytest.mark.parametrize("option", ["--help", "--co"])
def test_the_script_given_an_option_that_only_prints_runs_no_test(tmp_path, option):
    ran = _run(_small_tree(tmp_path / "small"), option)
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "The timing tests" not in ran.stdout and not re.search(r"\d+ passed", ran.stdout), ran.stdout  # the help says "(p)assed"
    assert ("usage:" in ran.stdout) if option == "--help" else ("test_timed" in ran.stdout), ran.stdout


@pytest.mark.parametrize("parallel, timing, code", [
    (0, 0, 0), (1, 0, 1), (0, 1, 1), (2, 1, 2), (0, None, 0), (1, None, 1), (5, None, 5),
    (5, 0, 0), (0, 5, 0), (5, 5, 5), (5, 1, 1), (1, 5, 1),
])
def test_the_exit_code_comes_from_both_passes(parallel, timing, code):
    assert tool.exit_code(parallel, timing) == code


LEAVES_OUT = """
def pytest_collection_modifyitems(config, items):
    if config.getoption("numprocesses") is None:  # the first pass, as a run with workers
        items[:] = [item for item in items if item.get_closest_marker("timing") is None]
"""


def _small_tree(folder: Path, timing_test: str = "    pass\n", conftest: str = "") -> Path:
    """A tree of its own with this script, a plain test, a timing test, and the `timing` marker registered."""
    (folder / "tools").mkdir(parents=True)
    (folder / "tools" / "test.py").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "pytest.ini").write_text("[pytest]\nmarkers =\n    timing: a timing test\n", encoding="utf-8")
    (folder / "conftest.py").write_text(conftest, encoding="utf-8")
    (folder / "tests").mkdir()
    (folder / "tests" / "test_small.py").write_text(
        "import pytest\n\ndef test_plain():\n    pass\n\n@pytest.mark.timing\ndef test_timed():\n" + timing_test, encoding="utf-8")
    return folder


def _run(tree: Path, *arguments: str, where: str = ".") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(tree / "tools" / "test.py"), "-p", "no:cacheprovider", *arguments],
                          cwd=tree / where, capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_the_script_runs_both_passes_from_its_own_tree(tmp_path):
    ran = _run(_small_tree(tmp_path / "small"))
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "2 passed" in ran.stdout  # the first pass: this small tree's own settings give it no workers, so both tests run
    assert "The timing tests, in one process:" in ran.stdout and "1 passed, 1 deselected" in ran.stdout


def test_a_failing_timing_test_fails_the_script(tmp_path):
    ran = _run(_small_tree(tmp_path / "small", "    assert False, 'too slow'\n"))
    assert ran.returncode == 1, ran.stdout + ran.stderr
    assert "too slow" in ran.stdout


@pytest.mark.parametrize("arguments, where, code, passed", [
    (["-k", "plian"], ".", 5, 0),  # mistyped: neither pass may run something else and call it a success
    (["-kplian"], ".", 5, 0),
    (["-m", "timming"], ".", 5, 0),
    (["tests", "-k", "tools"], ".", 5, 0),  # a folder has the value's name
    (["--ignore", "tests/test_small.py"], ".", 5, 0),
    (["--ignore=test_small.py"], "tests", 5, 0),
    (["--deselect", "test_small.py"], "tests", 5, 0),
    (["--deselect", "tests/test_small.py::test_plain"], ".", 0, 1),
    (["-m", "timing"], ".", 0, 1),
    (["-m", "not timing"], ".", 0, 1),
    (["-k", "timed"], ".", 0, 1),
    (["-k", "plain"], ".", 0, 1),
    (["test_small.py"], "tests", 0, 2),
])
def test_the_script_succeeds_only_when_a_test_asked_for_ran(tmp_path, arguments, where, code, passed):
    ran = _run(_small_tree(tmp_path / "small", conftest=LEAVES_OUT), *arguments, where=where)
    assert ran.returncode == code, ran.stdout + ran.stderr
    assert ran.stdout.count("1 passed") == passed, ran.stdout


def test_one_process_asked_for_runs_one_pass(tmp_path):
    ran = _run(_small_tree(tmp_path / "small", conftest=LEAVES_OUT), "-n", "0")
    assert ran.returncode == 0 and "2 passed" in ran.stdout and "The timing tests" not in ran.stdout, ran.stdout + ran.stderr


EXTRA = """
def pytest_addoption(parser):
    parser.addoption("--extra-wait", help="a value that is not a path of tests")
"""


@pytest.mark.parametrize("how", ["-p", "PYTEST_ADDOPTS"])
def test_an_extra_plugin_s_option_with_a_value_is_split_from_the_paths(tmp_path, how, monkeypatch):
    """A plugin loaded for the run, by `-p` or PYTEST_ADDOPTS, has an option whose value names a test file that does not exist.
    Taken for a path, the timing pass would be given that file and fail; taken as the option's value, both passes run."""
    tree = _small_tree(tmp_path / "small")
    (tree / "extra_plugin.py").write_text(EXTRA, encoding="utf-8")
    monkeypatch.setenv("PYTHONPATH", str(tree))
    assert "--extra-wait" not in READ_OPTIONS([])  # not one of this run's plugins: only what the run is given loads it
    loading = ["-p", "extra_plugin"] if how == "-p" else []
    if how == "PYTEST_ADDOPTS":
        monkeypatch.setenv("PYTEST_ADDOPTS", "-p extra_plugin")
        assert "--extra-wait" in READ_OPTIONS([])
    ran = _run(tree, *loading, "--extra-wait", "tests/test_none.py")
    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "2 passed" in ran.stdout and "1 passed, 1 deselected" in ran.stdout
