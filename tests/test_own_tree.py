"""leafpeek/own_tree.py: the commands that rewrite LeafPeek's own files refuse when the program running is not the copy of
LeafPeek the working folder is in, and say what to run instead. No test here writes into the tree being tested."""

from __future__ import annotations

import os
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
    """The message names both copies, and ends with the two lines to run."""
    assert str(PACKAGE) in message and "nothing was changed" in message
    assert message.splitlines()[-2:] == [f"  cd {command_line([str(copy)])}", f"  {command_line([sys.executable, *words])}"]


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
    assert command_line(words, "Windows") == """python "a folder" it's"""


def test_the_command_it_suggests_runs_the_other_copys_code(other, monkeypatch):
    (other / "leafpeek" / "__main__.py").write_text("import sys\nprint(__file__)\nprint(sys.argv[1:])\n", encoding="utf-8")
    (other / "docs").mkdir()
    monkeypatch.chdir(other / "docs")  # from below the copy's top folder, where `python -m leafpeek` alone finds this tree
    words = ["tables", "update", "--from", "a folder"]
    message = own_tree.refusal(["-m", "leafpeek", *words])
    _check_message(message, other, ["-m", "leafpeek", *words])
    ran = subprocess.run(message.splitlines()[-1].strip(), shell=True, cwd=other, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert ran.returncode == 0, ran.stderr
    file, arguments = ran.stdout.splitlines()
    assert os.path.samefile(file, other / "leafpeek" / "__main__.py") and arguments == str(words)


COMMANDS = [
    ["tables", "update"],
    ["tables", "update", "--from", "empty"],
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
