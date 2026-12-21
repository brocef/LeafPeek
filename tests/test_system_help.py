"""The tests' system-specific helpers (tests/system_help.py)."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from system_help import alive, unwritable


def test_alive_is_true_for_a_running_program_and_false_once_it_has_ended():
    program = subprocess.Popen([sys.executable, "-c", "import threading; threading.Event().wait()"])  # runs until killed
    try:
        assert alive(program.pid)
    finally:
        program.kill()
        program.wait(10)
    assert not alive(program.pid)


def test_an_unwritable_folder_takes_nothing_new_but_can_be_read_and_is_put_back(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "inside.txt").write_text("before", encoding="utf-8")
    with unwritable(folder):
        with pytest.raises(PermissionError):
            (folder / "new.txt").write_text("x", encoding="utf-8")
        with pytest.raises(PermissionError):
            (folder / "sub").mkdir()
        assert (folder / "inside.txt").read_text(encoding="utf-8") == "before"
        assert os.listdir(folder) == ["inside.txt"]
    (folder / "new.txt").write_text("x", encoding="utf-8")
    assert sorted(os.listdir(folder)) == ["inside.txt", "new.txt"]


def test_an_unwritable_file_can_be_read_but_not_written_and_is_put_back(tmp_path):
    file = tmp_path / "file.txt"
    file.write_text("before", encoding="utf-8")
    with unwritable(file):
        assert file.read_text(encoding="utf-8") == "before"
        with pytest.raises(PermissionError):
            file.write_text("after", encoding="utf-8")
        with pytest.raises(PermissionError):
            with open(file, "a", encoding="utf-8") as appending:
                appending.write("more")
    file.write_text("after", encoding="utf-8")
    assert file.read_text(encoding="utf-8") == "after"
