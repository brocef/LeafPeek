"""The helper that opens a place on this computer (criterion 15). Nothing is ever really opened: the functions that start programs
are replaced by recorders, and the system is named by the test, so the Windows commands are checked on the Mac too."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

import waiting

from leafpeek import desktop
from leafpeek.desktop import Target


class Process:
    """A stand-in for a started program (a `Child`): it exits with `code` after printing `output`, or, with `blocked`, runs until
    that is set. While it runs it holds its output open, as Notepad does. `gave_up` is set when a wait for it ends with it still
    running; a test then sets `blocked`, so that the reading thread ends (the read fails visibly after 10 seconds)."""

    def __init__(self, code=0, output=b"", blocked=None):
        self.returncode, self._output, self._blocked = None, output, blocked
        self.code, self.waited, self.gave_up = code, threading.Event(), threading.Event()
        self.stdout = self  # its output: `read` and `close`

    def read(self):
        if self._blocked is not None:
            waiting.held(self._blocked, 10, "the test let the program end")
        return self._output

    def close(self):
        pass

    def wait(self, timeout):
        if self._blocked is not None and not self._blocked.wait(timeout):
            self.gave_up.set()
            return None
        self.returncode = self.code
        self.waited.set()
        return self.code


class Starter:
    """Records what would have been started, and with what."""

    def __init__(self, process=None):
        self.commands, self.process = [], process or Process()

    def __call__(self, command):
        self.commands.append(command)
        return self.process


@pytest.fixture
def started(monkeypatch):
    starter = Starter()
    monkeypatch.setattr(desktop, "_start", starter)
    monkeypatch.setattr(os, "startfile", lambda *given: pytest.fail("os.startfile was called"), raising=False)  # the Mac has none
    return starter


@pytest.fixture
def files(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "core.log").write_text("a line\n", encoding="utf-8")
    (tmp_path / "core.yaml").write_text("font_set: auto\n", encoding="utf-8")
    return tmp_path


def opened(target, system):
    said = []
    desktop.open(target, said.append, system)
    return said


def test_the_four_mac_commands_are_lists_of_arguments(started, files):
    log, folder, settings = str(files / "logs" / "core.log"), str(files / "logs"), str(files / "core.yaml")
    for target in (Target("show", log), Target("folder", folder), Target("edit", settings), Target("web", "https://example.com/a?b=c")):
        assert opened(target, "Darwin") == []
    assert started.commands == [["open", "-R", log], ["open", folder], ["open", "-t", settings], ["open", "https://example.com/a?b=c"]]


def test_a_path_with_a_space_a_quote_and_a_dollar_reaches_open_unchanged(started, tmp_path):
    odd = tmp_path / "it's $HOME and more"
    odd.mkdir()
    opened(Target("folder", str(odd)), "Darwin")
    assert started.commands == [["open", str(odd)]]


def test_every_program_is_started_detached_without_a_shell_and_away_from_the_overlay_s_own_streams(monkeypatch, files):
    """Through the platform layer's start, detached: the player's program, which ending LeafPeek never closes (spec decision 5)."""
    seen = []

    class Processes:
        def start(self, command, **given):
            seen.append((command, given))
            return Process()

    monkeypatch.setattr(desktop.platform, "processes", lambda: Processes())
    opened(Target("folder", str(files)), "Darwin")
    assert seen == [(["open", str(files)], {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT,
                                            "detached": True})]
    assert wait_for_threads()


def test_windows_shows_a_file_with_one_command_line_written_out(started):
    path = r"C:\Users\A B\Logs, old\core.log"
    with_file = Target("show", path)
    real = desktop._exists
    desktop._exists = lambda target: True  # a Windows path does not exist on this computer
    try:
        assert opened(with_file, "Windows") == []
    finally:
        desktop._exists = real
    assert started.commands == ['explorer /select,"C:\\Users\\A B\\Logs, old\\core.log"']
    assert isinstance(started.commands[0], str)


def test_windows_opens_folders_files_and_addresses_with_startfile(monkeypatch, started, files):
    asked = []
    monkeypatch.setattr(os, "startfile", asked.append, raising=False)
    for target in (Target("folder", str(files)), Target("edit", str(files / "core.yaml")), Target("web", desktop_issues())):
        assert opened(target, "Windows") == []
    assert asked == [str(files), str(files / "core.yaml"), desktop_issues()] and started.commands == []


def desktop_issues():
    return "https://github.com/brocef/LeafPeek/issues"


@pytest.mark.skipif(os.name != "nt", reason="reads Windows' own programs")
def test_windows_is_only_given_window_programs_to_start(monkeypatch):
    """They are started without a console (`_detached` in leafpeek/platform/win/processes.py), which is right for a window program only:
    what a console program starts could wait many seconds for a console of its own."""
    from leafpeek.platform.win.desktop import WinOpener

    def startfile(where):
        raise OSError("nothing is set for it")

    monkeypatch.setattr(os, "startfile", startfile)
    names = set()
    for kind in desktop.KINDS:
        try:
            WinOpener().open(kind, r"C:\some\place", lambda command: names.add(command.split()[0] if isinstance(command, str) else command[0]))
        except OSError:  # a folder or an address: Windows starts its program itself, or nobody does
            pass
    assert names == {"explorer", "notepad.exe"}
    for name in names:
        content = Path(shutil.which(name)).read_bytes()
        header = int.from_bytes(content[0x3C:0x40], "little")
        assert content[header:header + 4] == b"PE\0\0" and int.from_bytes(content[header + 92:header + 94], "little") == 2, name  # 2: windows; 3: console


def test_windows_edits_with_notepad_when_nothing_is_set_for_the_file(monkeypatch, started, files):
    def startfile(where):
        raise OSError("No application is associated with the specified file")

    monkeypatch.setattr(os, "startfile", startfile, raising=False)
    assert opened(Target("edit", str(files / "core.yaml")), "Windows") == []
    assert started.commands == [["notepad.exe", str(files / "core.yaml")]]
    said = opened(Target("folder", str(files)), "Windows")  # for anything else it is reported
    assert len(said) == 1 and "could not be opened" in said[0] and "No application" in said[0]


def test_explorer_s_exit_code_is_ignored(monkeypatch, started):
    started.process = Process(code=1)
    monkeypatch.setattr(desktop, "_exists", lambda target: True)
    said = opened(Target("show", r"C:\core.log"), "Windows")
    assert started.process.waited.wait(10) and wait_for_threads() and said == []


def wait_for_threads():
    """The waiting threads have nothing left to do once the stand-in process has answered; let them end."""
    waiting.until(lambda: not any(t.name == desktop.THREAD for t in threading.enumerate()), 5,
                  "the thread waiting for the opened program ended (it is started by the code under test, which keeps no hold on it)")
    return True


def test_open_failing_reports_its_first_line_from_the_waiting_thread_and_logs_it(started, files, caplog):
    started.process = Process(code=1, output=b"The file /x does not exist.\nmore")
    said = opened(Target("folder", str(files)), "Darwin")
    assert wait_for_threads()
    assert said == ["The file /x does not exist."]
    assert [r.levelno for r in caplog.records if "The file /x does not exist." in r.getMessage()] == [logging.WARNING]


def test_open_failing_silently_reports_its_code(started, files):
    started.process = Process(code=3)
    said = opened(Target("folder", str(files)), "Darwin")
    assert wait_for_threads() and said == ["open stopped with code 3"]


def test_a_missing_file_is_reported_and_nothing_is_started(started, tmp_path, caplog):
    sentence = "~/LeafPeekData/settings/core.yaml does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot"
    assert opened(Target("edit", str(tmp_path / "core.yaml"), missing=sentence), "Darwin") == [sentence]
    said = opened(Target("show", str(tmp_path / "gone.log")), "Darwin")
    assert said == [f"{tmp_path / 'gone.log'} does not exist"] and started.commands == []
    assert sentence in caplog.text


def test_a_folder_that_may_be_made_is_made_and_then_opened(started, tmp_path):
    folder = tmp_path / "data" / "recordings"
    assert opened(Target("folder", str(folder), make=True), "Darwin") == []
    assert folder.is_dir() and started.commands == [["open", str(folder)]]
    assert opened(Target("folder", str(tmp_path / "other")), "Darwin") == [f"{tmp_path / 'other'} does not exist"]  # without `make`
    assert not (tmp_path / "other").exists()


def test_a_folder_that_cannot_be_made_is_reported(started, tmp_path):
    (tmp_path / "a file").write_text("", encoding="utf-8")
    said = opened(Target("folder", str(tmp_path / "a file" / "recordings"), make=True), "Darwin")
    assert len(said) == 1 and said[0].startswith(f"{tmp_path / 'a file' / 'recordings'} could not be made: ") and started.commands == []


def test_a_program_that_never_ends_does_not_hold_up_the_caller(started, files):
    blocked = threading.Event()
    started.process = Process(blocked=blocked)
    said = opened(Target("folder", str(files)), "Darwin")  # a caller that waited would do so until the wait for it is given up
    assert not started.process.gave_up.is_set() and said == []
    blocked.set()
    assert wait_for_threads() and said == []


def test_a_program_still_running_after_the_wait_is_left_and_nothing_is_said(monkeypatch, started, files):
    monkeypatch.setattr(desktop, "WAIT", 0.05)
    blocked = threading.Event()
    started.process = Process(blocked=blocked)
    said = opened(Target("folder", str(files)), "Darwin")
    assert started.process.gave_up.wait(10), "the wait for the program did not end"
    blocked.set()  # it ends late: nothing is said then either
    assert wait_for_threads() and said == []


def test_a_program_that_cannot_be_started_is_reported(monkeypatch, files):
    def refuse(command, **given):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    said = opened(Target("folder", str(files)), "Darwin")
    assert len(said) == 1 and "could not be started" in said[0] and "No such file" in said[0]


def test_other_systems_say_it_is_not_supported(started, files):
    assert opened(Target("folder", str(files)), "Linux") == ["Opening files is not supported on this system yet."] and started.commands == []


def test_paths_in_what_is_said_have_the_home_folder_as_a_tilde(started, monkeypatch, tmp_path):
    monkeypatch.setattr(desktop.Path, "home", classmethod(lambda cls: tmp_path))
    shown = Path("~") / "settings" / "core.yaml"  # the system's own separator (spec decision 6)
    assert opened(Target("edit", str(tmp_path / "settings" / "core.yaml")), "Darwin") == [f"{shown} does not exist"]


def test_a_target_must_be_one_of_the_four_kinds():
    with pytest.raises(ValueError):
        Target("run", "/bin/sh")


def test_the_module_does_not_use_webbrowser():
    import inspect
    assert "webbrowser" not in inspect.getsource(desktop)


def test_a_program_that_cannot_be_started_is_told_apart_from_a_place_that_cannot_be_opened(monkeypatch, files):
    """`CouldNotStart` is not an OSError, so it passes through the opener: Notepad failing to start for a file to edit says
    that Notepad could not be started, not that the file could not be opened."""
    def startfile(where):
        raise OSError("No application is associated with the specified file")

    def refuse(command, **given):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(os, "startfile", startfile, raising=False)
    monkeypatch.setattr(subprocess, "Popen", refuse)
    said = opened(Target("edit", str(files / "core.yaml")), "Windows")
    assert len(said) == 1 and said[0].startswith("notepad.exe could not be started: ") and "No such file" in said[0]


def test_a_folder_windows_cannot_open_is_reported_as_not_opened(monkeypatch, started, files):
    def startfile(where):
        raise OSError(5, "Access is denied")

    monkeypatch.setattr(os, "startfile", startfile, raising=False)
    said = opened(Target("folder", str(files)), "Windows")
    assert said == [f"{desktop._shown(Target('folder', str(files)))} could not be opened: Access is denied"] and started.commands == []


def test_nothing_is_said_or_waited_for_when_the_system_opened_the_place_itself(monkeypatch, started, files):
    class Opener:
        def open(self, kind, where, start):
            return None

    monkeypatch.setattr(desktop.platform, "opener", lambda system=None: Opener())
    assert opened(Target("folder", str(files)), "Windows") == [] and started.commands == []
    assert not any(t.name == desktop.THREAD for t in threading.enumerate())
