"""The helper that opens a place on this computer (criterion 15). Nothing is ever really opened: the functions that start programs
are replaced by recorders, and the system is named by the test, so the Windows commands are checked on the Mac too."""

import logging
import subprocess
import threading
import time
from pathlib import Path

import pytest

from leafpeek import desktop
from leafpeek.desktop import Target


class Process:
    """A stand-in for a started program: it exits with `code` after printing `output`, or, with `blocked`, waits until that is set."""

    def __init__(self, code=0, output=b"", blocked=None):
        self.returncode, self._output, self._blocked = None, output, blocked
        self.code, self.waited = code, threading.Event()

    def communicate(self, timeout=None):
        if self._blocked is not None and not self._blocked.wait(timeout):
            raise subprocess.TimeoutExpired("open", timeout)
        self.returncode = self.code
        self.waited.set()
        return self._output, None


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
    monkeypatch.setattr(desktop, "_startfile", lambda *given: pytest.fail("os.startfile was called"))
    return starter


@pytest.fixture
def files(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "core.log").write_text("a line\n", encoding="utf-8")
    (tmp_path / "core.yaml").write_text("text_size: 1\n", encoding="utf-8")
    return tmp_path


def opened(target, system):
    said = []
    desktop.open(target, said.append, system)
    return said


def test_the_four_mac_commands_are_lists_of_arguments(started, files):
    log, folder, settings = str(files / "logs" / "core.log"), str(files / "logs"), str(files / "core.yaml")
    for target in (Target("show", log), Target("folder", folder), Target("edit", settings), Target("web", "https://example.com/a?b=c")):
        assert opened(target, "darwin") == []
    assert started.commands == [["open", "-R", log], ["open", folder], ["open", "-t", settings], ["open", "https://example.com/a?b=c"]]


def test_a_path_with_a_space_a_quote_and_a_dollar_reaches_open_unchanged(started, tmp_path):
    odd = tmp_path / "it's $HOME and more"
    odd.mkdir()
    opened(Target("folder", str(odd)), "darwin")
    assert started.commands == [["open", str(odd)]]


def test_every_program_is_started_without_a_shell_and_away_from_the_overlay_s_own_streams(monkeypatch, files):
    seen = []

    class Popen:
        def __init__(self, command, **given):
            seen.append((command, given))
            self.returncode = 0

        def communicate(self, timeout=None):
            return b"", None

    monkeypatch.setattr(subprocess, "Popen", Popen)
    opened(Target("folder", str(files)), "darwin")
    assert seen == [(["open", str(files)], {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT})]


def test_windows_shows_a_file_with_one_command_line_written_out(started):
    path = r"C:\Users\A B\Logs, old\core.log"
    with_file = Target("show", path)
    real = desktop._exists
    desktop._exists = lambda target: True  # a Windows path does not exist on this computer
    try:
        assert opened(with_file, "win32") == []
    finally:
        desktop._exists = real
    assert started.commands == ['explorer /select,"C:\\Users\\A B\\Logs, old\\core.log"']
    assert isinstance(started.commands[0], str)


def test_windows_opens_folders_files_and_addresses_with_startfile(monkeypatch, started, files):
    asked = []
    monkeypatch.setattr(desktop, "_startfile", asked.append)
    for target in (Target("folder", str(files)), Target("edit", str(files / "core.yaml")), Target("web", desktop_issues())):
        assert opened(target, "win32") == []
    assert asked == [str(files), str(files / "core.yaml"), desktop_issues()] and started.commands == []


def desktop_issues():
    return "https://github.com/brocef/LeafPeek/issues"


def test_windows_edits_with_notepad_when_nothing_is_set_for_the_file(monkeypatch, started, files):
    def startfile(where):
        raise OSError("No application is associated with the specified file")

    monkeypatch.setattr(desktop, "_startfile", startfile)
    assert opened(Target("edit", str(files / "core.yaml")), "win32") == []
    assert started.commands == [["notepad.exe", str(files / "core.yaml")]]
    said = opened(Target("folder", str(files)), "win32")  # for anything else it is reported
    assert len(said) == 1 and "could not be opened" in said[0] and "No application" in said[0]


def test_explorer_s_exit_code_is_ignored(monkeypatch, started):
    started.process = Process(code=1)
    monkeypatch.setattr(desktop, "_exists", lambda target: True)
    said = opened(Target("show", r"C:\core.log"), "win32")
    assert started.process.waited.wait(5) and wait_for_threads() and said == []


def wait_for_threads():
    """The waiting threads have nothing left to do once the stand-in process has answered; let them end."""
    end = time.monotonic() + 5
    while any(t.name == desktop.THREAD for t in threading.enumerate()):
        assert time.monotonic() < end, "the waiting thread did not end"
        time.sleep(0.01)
    return True


def test_open_failing_reports_its_first_line_from_the_waiting_thread_and_logs_it(started, files, caplog):
    started.process = Process(code=1, output=b"The file /x does not exist.\nmore")
    said = opened(Target("folder", str(files)), "darwin")
    assert wait_for_threads()
    assert said == ["The file /x does not exist."]
    assert [r.levelno for r in caplog.records if "The file /x does not exist." in r.getMessage()] == [logging.WARNING]


def test_open_failing_silently_reports_its_code(started, files):
    started.process = Process(code=3)
    said = opened(Target("folder", str(files)), "darwin")
    assert wait_for_threads() and said == ["open stopped with code 3"]


def test_a_missing_file_is_reported_and_nothing_is_started(started, tmp_path, caplog):
    sentence = "~/LeafPeekData/settings/core.yaml does not exist; LeafPeek writes it within a few seconds, or the log says why it cannot"
    assert opened(Target("edit", str(tmp_path / "core.yaml"), missing=sentence), "darwin") == [sentence]
    said = opened(Target("show", str(tmp_path / "gone.log")), "darwin")
    assert said == [f"{tmp_path / 'gone.log'} does not exist"] and started.commands == []
    assert sentence in caplog.text


def test_a_folder_that_may_be_made_is_made_and_then_opened(started, tmp_path):
    folder = tmp_path / "data" / "recordings"
    assert opened(Target("folder", str(folder), make=True), "darwin") == []
    assert folder.is_dir() and started.commands == [["open", str(folder)]]
    assert opened(Target("folder", str(tmp_path / "other")), "darwin") == [f"{tmp_path / 'other'} does not exist"]  # without `make`
    assert not (tmp_path / "other").exists()


def test_a_folder_that_cannot_be_made_is_reported(started, tmp_path):
    (tmp_path / "a file").write_text("", encoding="utf-8")
    said = opened(Target("folder", str(tmp_path / "a file" / "recordings"), make=True), "darwin")
    assert len(said) == 1 and said[0].startswith(f"{tmp_path / 'a file' / 'recordings'} could not be made: ") and started.commands == []


def test_a_program_that_never_ends_does_not_hold_up_the_caller(started, files):
    blocked = threading.Event()
    started.process = Process(blocked=blocked)
    before = time.monotonic()
    said = opened(Target("folder", str(files)), "darwin")
    assert time.monotonic() - before < 0.5 and said == []
    blocked.set()
    assert wait_for_threads() and said == []


def test_a_program_still_running_after_the_wait_is_left_and_nothing_is_said(monkeypatch, started, files):
    monkeypatch.setattr(desktop, "WAIT", 0.05)
    started.process = Process(blocked=threading.Event())  # never set
    said = opened(Target("folder", str(files)), "darwin")
    assert wait_for_threads() and said == []


def test_a_program_that_cannot_be_started_is_reported(monkeypatch, files):
    def refuse(command):
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(desktop, "_start", refuse)
    said = opened(Target("folder", str(files)), "darwin")
    assert len(said) == 1 and "could not be started" in said[0] and "No such file" in said[0]


def test_other_systems_say_it_is_not_supported(started, files):
    assert opened(Target("folder", str(files)), "linux") == ["Opening files is not supported on this system yet."] and started.commands == []


def test_paths_in_what_is_said_have_the_home_folder_as_a_tilde(started, monkeypatch, tmp_path):
    monkeypatch.setattr(desktop.Path, "home", classmethod(lambda cls: tmp_path))
    shown = Path("~") / "settings" / "core.yaml"  # the system's own separator (spec decision 6)
    assert opened(Target("edit", str(tmp_path / "settings" / "core.yaml")), "darwin") == [f"{shown} does not exist"]


def test_a_target_must_be_one_of_the_four_kinds():
    with pytest.raises(ValueError):
        Target("run", "/bin/sh")


def test_the_module_does_not_use_webbrowser():
    import inspect
    assert "webbrowser" not in inspect.getsource(desktop)
