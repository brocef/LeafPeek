"""leafpeek/own_tree.py: the commands that rewrite LeafPeek's own files refuse when the program running is not the copy of
LeafPeek the working folder is in, and say what to run instead. No test here writes into the tree being tested."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import leafpeek
from leafpeek import cli, own_tree
from leafpeek.look import build
from leafpeek.platform import command_line
from leafpeek.tools import tables

PACKAGE = Path(leafpeek.__file__).parent
TREE = PACKAGE.parent


def _copy(folder: Path) -> Path:
    """A folder that looks like a copy of LeafPeek: it holds a `leafpeek` package."""
    (folder / "leafpeek").mkdir(parents=True)
    (folder / "leafpeek" / "__init__.py").write_text("", encoding="utf-8")
    return folder


@pytest.fixture
def other(tmp_path, monkeypatch) -> Path:
    """Another copy of LeafPeek, with a space in its path, made the working folder."""
    copy = _copy(tmp_path / "other copy")
    monkeypatch.chdir(copy)
    return copy


def _contents(*places: Path) -> dict[Path, bytes]:
    """Every file at or under these places, with its bytes. Python's own compiled files are left out."""
    files = [path for place in places for path in (place.rglob("*") if place.is_dir() else [place])]
    return {path: path.read_bytes() for path in files if path.is_file() and "__pycache__" not in path.parts}


def _check_message(message: str, copy: Path, words: list[str]) -> None:
    """The message names both copies, and ends with the command to run."""
    assert str(PACKAGE) in message and "nothing was changed" in message and f"LeafPeek copy {copy}. " in message
    assert message.splitlines()[-1] == "  " + command_line([sys.executable, "-P", *words], PYTHONPATH=str(copy))


def _run_line(line: str, folder: Path) -> subprocess.CompletedProcess:
    """Runs a suggested command as it is printed, in the terminal a person of this system has."""
    given = ["powershell", "-NoProfile", "-Command", line] if sys.platform == "win32" else ["/bin/sh", "-c", line]
    return subprocess.run(given, cwd=folder, capture_output=True, text=True, encoding="utf-8", timeout=60)


def test_the_nearest_copy_is_the_working_tree(tmp_path):
    outer = _copy(tmp_path / "outer")
    inner = _copy(outer / "inner")
    (inner / "docs").mkdir()
    assert own_tree.working_tree(inner) == inner
    assert own_tree.working_tree(inner / "docs") == inner
    assert own_tree.working_tree(inner / "leafpeek") == inner
    assert own_tree.working_tree(outer) == outer


def test_a_folder_in_no_copy_has_no_working_tree(tmp_path):
    (tmp_path / "leafpeek").mkdir()  # a folder of that name alone, with no package in it, is not a copy
    assert own_tree.working_tree(tmp_path) is None


@pytest.mark.parametrize("folder", [TREE, PACKAGE / "tools", None], ids=["the tree's top folder", "inside its package", "in no copy"])
def test_the_usual_folders_are_allowed(folder, tmp_path, monkeypatch):
    monkeypatch.chdir(folder or tmp_path)
    assert own_tree.refusal(["-m", "leafpeek", "tables", "update"]) is None


def test_the_same_tree_through_a_link_is_allowed(tmp_path, monkeypatch):
    link = tmp_path / "link"
    try:
        link.symlink_to(TREE, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"this system cannot make the link: {error}")
    monkeypatch.setattr(own_tree.Path, "cwd", lambda: link)  # the system's own answer may already have followed the link
    assert own_tree.working_tree(link) == link
    assert own_tree.refusal(["-m", "leafpeek"]) is None


def test_a_command_line_is_quoted_as_each_system_reads_it():
    words = ["python", "a folder", "it's"]
    assert command_line(words, "Darwin") == command_line(words, "Linux") == """python 'a folder' 'it'"'"'s'"""
    assert command_line(words, "Windows") == "& python 'a folder' 'it''s'"


@pytest.mark.parametrize("word, written", [
    ("--dry-run", "--dry-run"), ("-P", "-P"), ("leafpeek", "leafpeek"),  # plain words stay as they are
    ("$x y", "'$x y'"), ("$(x)", "'$(x)'"), ("`n", "'`n'"), ("a;b", "'a;b'"), ("@x", "'@x'"), ("", "''"),
    ("-a.b", "'-a.b'"), ("--%", "'--%'"),  # PowerShell would split the first in two, and stop reading at the second
    ("it\u2019s", "'it\u2019\u2019s'"),  # it reads a curly apostrophe as a straight one
])
def test_powershell_is_given_each_word_as_it_was_typed(word, written):
    assert command_line(["python", word], "Windows") == f"& python {written}"


def test_a_command_line_can_set_a_variable_for_that_command_alone():
    words = ["python", "a folder"]
    assert command_line(words, "Darwin", PYTHONPATH="/my copy") == "PYTHONPATH='/my copy' python 'a folder'"
    assert command_line(words, "Windows", PYTHONPATH="C:/it's") == (
        "$old_PYTHONPATH = $env:PYTHONPATH; try { $env:PYTHONPATH = 'C:/it''s'; & python 'a folder' } "
        "finally { $env:PYTHONPATH = $old_PYTHONPATH }")


@pytest.mark.parametrize("words", [["tables", "update", "--from", "../a folder"], ["tables", "update", "--from=../a folder"],
                                   ["description-font", "../samples", "a-recording:1-2"],
                                   ["description-font", "it's $HOME", "$HOME", "-a.b"]], ids=" ".join)
@pytest.mark.parametrize("below", [".", "docs", "leafpeek"])
def test_the_command_it_suggests_runs_the_other_copys_code_on_what_was_typed(words, below, other, monkeypatch):
    """Word for word and in the same folder, so that a path given from that folder still names the same place."""
    (other / "leafpeek" / "__main__.py").write_text("import os, platform, sys\nprint(__file__)\nprint(os.getcwd())\nprint(sys.argv[1:])\n", encoding="utf-8")
    (other / "leafpeek" / "platform").mkdir()  # as in the real package: a name the standard library has too
    (other / "leafpeek" / "platform" / "__init__.py").write_text("raise ImportError('not the standard library')", encoding="utf-8")
    (other / "docs").mkdir()
    monkeypatch.chdir(other / below)
    message = own_tree.refusal(["-m", "leafpeek", *words])
    _check_message(message, other, ["-m", "leafpeek", *words])
    ran = _run_line(message.splitlines()[-1].strip(), other / below)
    assert ran.returncode == 0, ran.stderr
    file, folder, arguments = ran.stdout.splitlines()
    assert os.path.samefile(file, other / "leafpeek" / "__main__.py") and os.path.samefile(folder, other / below)
    assert arguments == str(words)


# The scripts in tools/ that write into the tree they are in, each with words that make it read no recording.
SCRIPTS = {"learn_pictures": [], "cut_pointer_hand": ["--jobs", "1", "--out=../some pictures"]}


@pytest.fixture
def whole_copy(tmp_path) -> Path:
    """A copy of this tree's package and of the scripts in SCRIPTS, and a data folder with no recording in it."""
    copy = tmp_path / "whole copy"
    shutil.copytree(PACKAGE, copy / "leafpeek", ignore=shutil.ignore_patterns("__pycache__"))
    (copy / "tools").mkdir()
    for name in SCRIPTS:
        shutil.copy(TREE / "tools" / f"{name}.py", copy / "tools")
    (tmp_path / "data" / "recordings").mkdir(parents=True)
    (copy / "leafpeek" / "tables" / "pictures.json").write_text('{"pictures": {}}', encoding="utf-8")  # not as the tool writes it
    return copy


def _start(name: str, copy: Path, package_from: Path, folder: Path) -> subprocess.CompletedProcess:
    """The copy's own script, started in `folder` with `leafpeek` imported from `package_from`."""
    return subprocess.run([sys.executable, str(copy / "tools" / f"{name}.py"), *SCRIPTS[name]], cwd=folder, capture_output=True,
                          text=True, encoding="utf-8", timeout=60, env={**os.environ, "PYTHONPATH": str(package_from)})


@pytest.mark.parametrize("name", SCRIPTS)
def test_a_script_refuses_with_another_copys_code_and_its_suggestion_works(name, whole_copy):
    written = whole_copy / "leafpeek" / "tables", whole_copy / "leafpeek" / "builtin" / "templates"
    before = _contents(*written)
    ran = _start(name, whole_copy, TREE, whole_copy.parent)  # a working folder in no copy: only the script's own tree counts
    assert ran.returncode == 1 and not ran.stdout, ran.stderr
    assert ran.stderr.startswith(f"{name}: ")
    assert "the script belongs to" in ran.stderr and "refuses with every option" in ran.stderr and "writes" not in ran.stderr
    _check_message(ran.stderr, whole_copy, [str(whole_copy / "tools" / f"{name}.py"), *SCRIPTS[name]])
    assert _contents(*written) == before
    suggested = _run_line(ran.stderr.splitlines()[-1].strip(), whole_copy.parent)
    assert suggested.returncode == 0, suggested.stderr
    if name == "learn_pictures":  # it went on: even with no recording it writes its table, its own way
        assert _contents(*written) != before
    else:
        assert "0 frames" in suggested.stdout


@pytest.mark.parametrize("name", SCRIPTS)
def test_a_script_goes_on_with_its_own_copys_code(name, whole_copy):
    ran = _start(name, whole_copy, whole_copy, TREE)  # nor does it matter that the working folder is in another copy
    assert ran.returncode == 0, ran.stderr


COMMANDS = [
    ["tables", "update"],
    ["tables", "update", "--from", "empty"],
    ["tables", "icons"],
    ["build-templates", "x:1"],
    ["build-templates", "--levels-only", "x:1"],
    ["minimap-font", "--title", "x", "y", "z"],
    ["minimap-font", "--dry-run", "--title", "x", "y", "z"],
    ["description-font", "x"],
    ["description-font", "--dry-run", "x"],
]


def _never(*given, **named):
    raise AssertionError("the command went on")


@pytest.mark.parametrize("argv", COMMANDS, ids=" ".join)
@pytest.mark.parametrize("typed", [False, True], ids=["given", "typed"])
def test_a_command_refuses_in_another_copy(argv, typed, other, monkeypatch, capsys):
    monkeypatch.setattr(tables, "_download", _never)
    monkeypatch.setattr(tables, "write", _never)
    if typed:  # as a person starts it: the words come from the command line
        monkeypatch.setattr(sys, "argv", ["leafpeek", *argv])
    before = _contents(PACKAGE / "tables", PACKAGE / "builtin" / "templates")
    assert cli.main(None if typed else argv) == 1
    out, err = capsys.readouterr()
    message, silent, opening = (out, err, "not updated: ") if argv[0] == "tables" else (err, out, f"{argv[0]}: ")
    assert message.startswith(opening) and not silent
    _check_message(message, other, ["-m", "leafpeek", *argv])
    assert _contents(PACKAGE / "tables", PACKAGE / "builtin" / "templates") == before


@pytest.mark.parametrize("folder", [TREE, TREE / "docs", None], ids=["the tree's top folder", "below it", "in no copy"])
@pytest.mark.parametrize("argv", COMMANDS, ids=" ".join)
def test_a_command_runs_in_its_own_copy_and_in_none(argv, folder, tmp_path, monkeypatch):
    """Each command's own function is replaced, so nothing is read or written."""
    started = []
    monkeypatch.setattr(cli, "_commands", lambda real=cli._commands: [(name, text, arguments, lambda args: started.append(args.command) or 0)
                                                                     for name, text, arguments, _ in real()])
    monkeypatch.chdir(folder or tmp_path)
    assert cli.main(argv) == 0 and started == [argv[0]]


def test_another_command_is_not_stopped_in_another_copy(other, capsys):
    assert cli.main(["items"]) == 0
    assert "nothing was changed" not in "".join(capsys.readouterr())


def test_the_guarded_commands_are_commands():
    assert set(cli.WRITES_OWN_TREE) == {"tables", "build-templates", "minimap-font", "description-font"}
    assert set(cli.WRITES_OWN_TREE) <= {name for name, *_ in cli._commands()}


@pytest.mark.parametrize("argv", [[], ["--css", "a file.css"], ["--no-such-option"]], ids=["alone", "with a place", "before options are read"])
@pytest.mark.parametrize("typed", [False, True], ids=["given", "typed"])
def test_the_look_build_refuses_in_another_copy(argv, typed, other, monkeypatch, capsys):
    monkeypatch.setattr(build, "_write", _never)  # its first write goes through this
    if typed:
        monkeypatch.setattr(sys, "argv", ["build.py", *argv])
    written = PACKAGE / "look", TREE / "docs" / "look.md", TREE / "web" / "library" / "look"
    before = _contents(*written)
    with pytest.raises(SystemExit) as stopped:
        build.main(None if typed else argv)
    assert stopped.value.code == 1
    out, err = capsys.readouterr()
    assert err.startswith("look.build: ") and not out
    _check_message(err, other, ["-m", "leafpeek.look.build", *argv])
    assert _contents(*written) == before


@pytest.fixture
def deleted(tmp_path, monkeypatch) -> None:
    """Makes a folder that has been deleted the working folder."""
    folder = tmp_path / "deleted"
    folder.mkdir()
    monkeypatch.chdir(folder)
    try:
        folder.rmdir()
    except OSError as error:  # Windows keeps a folder a program is working in
        pytest.skip(f"this system cannot delete the working folder: {error}")


def _check_deleted(message: str, opening: str) -> None:
    assert message.startswith(f"{opening}: nothing was changed: ") and "no longer exists" in message
    assert len(message.splitlines()) == 1


@pytest.mark.parametrize("argv", COMMANDS, ids=" ".join)
def test_a_command_says_when_its_folder_was_deleted(argv, deleted, monkeypatch, capsys):
    monkeypatch.setattr(tables, "_download", _never)
    monkeypatch.setattr(tables, "write", _never)
    assert cli.main(argv) == 1
    _check_deleted("".join(capsys.readouterr()), "not updated" if argv[0] == "tables" else argv[0])


def test_the_look_build_says_when_its_folder_was_deleted(deleted, monkeypatch, capsys):
    monkeypatch.setattr(build, "_write", _never)
    with pytest.raises(SystemExit) as stopped:
        build.main([])
    assert stopped.value.code == 1
    _check_deleted(capsys.readouterr().err, "look.build")


@pytest.mark.parametrize("name", SCRIPTS)
def test_a_script_says_when_its_folder_was_deleted(name, deleted):
    with pytest.raises(SystemExit) as stopped:  # a text as the code is printed to standard error, with exit status 1
        own_tree.refuse_script(str(TREE / "tools" / f"{name}.py"), [])
    _check_deleted(stopped.value.code, name)
