"""The platform layer's programs and stop requests, on the real system (spec decision 8 of "LeafPeek's tests pass on Windows").

No fakes: small Python programs written by each test start, wait and stop. Every program a test starts here ends within the
test, and every wait has a limit.
"""

import logging
import os
import subprocess
import sys
import textwrap
import time

import pytest

from leafpeek import platform
from leafpeek.platform.base import Child
from system_help import alive

POSIX_ONLY = pytest.mark.skipif(os.name == "nt", reason="tests the POSIX process group; Windows has job objects")
WINDOWS_ONLY = pytest.mark.skipif(os.name != "nt", reason="tests the Windows job object's kill on close")


def program(folder, name, text):
    path = folder / f"{name}.py"
    path.write_text(textwrap.dedent(text), encoding="utf-8")
    return [sys.executable, str(path)]


def read_number(path, seconds=15.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if path.exists() and (text := path.read_text(encoding="utf-8").strip()):
            return int(text)
        time.sleep(0.05)
    raise AssertionError(f"{path.name} was never written")


def until(condition, seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return condition()


def parent_of_a_sleeper(tmp_path, exit_code=None, grandchild_seconds=60):
    """A program that starts a grandchild sleeping `grandchild_seconds`, writes its number, then sleeps, or exits with
    `exit_code`."""
    number = tmp_path / "grandchild.txt"
    ending = f"sys.exit({exit_code})" if exit_code is not None else "time.sleep(60)"
    command = program(tmp_path, "parent", f"""
        import subprocess, sys, time
        grandchild = subprocess.Popen([sys.executable, "-c", "import time; time.sleep({grandchild_seconds})"])
        open(r"{number}", "w", encoding="utf-8").write(str(grandchild.pid))
        {ending}
    """)
    return command, number


def test_end_all_then_wait_ends_and_reaps_the_program_and_what_it_started(tmp_path):
    command, number = parent_of_a_sleeper(tmp_path)
    child = platform.processes().start(command)
    grandchild = read_number(number)
    assert child.running() and alive(grandchild)
    assert child.end_all() is True
    assert child.wait(5) is not None and child.returncode is not None
    assert until(lambda: not alive(grandchild), 2)
    assert child.end_all() is True  # safe to repeat


def test_a_program_that_ended_by_itself_is_not_running_before_it_is_reaped_and_end_all_still_ends_what_it_started(tmp_path):
    command, number = parent_of_a_sleeper(tmp_path, exit_code=3)
    child = platform.processes().start(command)
    grandchild = read_number(number)
    assert until(lambda: not child.running(), 10)
    assert child.returncode is None  # not reaped by asking
    assert alive(grandchild)
    assert child.end_all() is True
    assert child.wait(5) == 3
    assert until(lambda: not alive(grandchild), 2)


def test_wait_gives_none_while_it_runs_and_the_exit_code_after(tmp_path):
    child = platform.processes().start(program(tmp_path, "short", "import time, sys; time.sleep(1); sys.exit(4)"))
    try:
        assert child.wait(0.1) is None and child.running()
        assert child.wait(10) == 4 and not child.running()
    finally:
        child.end_all()
        child.wait(5)


@POSIX_ONLY
def test_end_all_after_leafpeek_reaped_the_program_is_quiet(tmp_path, caplog):
    child = platform.processes().start(program(tmp_path, "quick", "pass"))
    assert child.wait(10) == 0
    with caplog.at_level(logging.DEBUG):
        assert child.end_all() is True
    assert caplog.records == []


@POSIX_ONLY
def test_end_all_after_something_else_reaped_the_program_says_so(tmp_path):
    child = platform.processes().start(program(tmp_path, "quick", "pass"))
    os.waitpid(child.pid, 0)  # reaped behind LeafPeek's back
    assert child.end_all() is False


def test_a_stoppable_program_asked_to_stop_runs_its_handler(tmp_path):
    ready, saved = tmp_path / "ready.txt", tmp_path / "saved.txt"
    command = program(tmp_path, "stoppable", f"""
        import sys, time
        from leafpeek import platform
        asked = []  # a stop request's handler takes no lock (StopRequests.handle)
        platform.stop_requests().handle(lambda: asked.append(True))
        open(r"{ready}", "w", encoding="utf-8").write("ready")
        while not asked:
            time.sleep(0.1)
        open(r"{saved}", "w", encoding="utf-8").write("saved")
        sys.exit(130)
    """)
    child = platform.processes().start(command, stoppable=True)
    try:
        assert until(ready.exists, 15)
        child.ask_to_stop()
        assert child.wait(10) == 130
        assert saved.read_text(encoding="utf-8") == "saved"
    finally:
        child.end_all()
        child.wait(5)


def test_only_a_stoppable_program_can_be_asked_to_stop(tmp_path):
    child = platform.processes().start(program(tmp_path, "sleeper", "import time; time.sleep(60)"))
    try:
        with pytest.raises(ValueError):
            child.ask_to_stop()
    finally:
        child.end_all()
        child.wait(5)


def test_a_program_that_leaves_the_group_on_purpose_is_not_ended(tmp_path):
    number = tmp_path / "escaped.txt"
    command = program(tmp_path, "escaper", f"""
        import os, subprocess, sys, time
        leave = {{"creationflags": subprocess.CREATE_BREAKAWAY_FROM_JOB}} if os.name == "nt" else {{"start_new_session": True}}
        escaped = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(4)"], **leave)
        open(r"{number}", "w", encoding="utf-8").write(str(escaped.pid))
        time.sleep(60)
    """)
    child = platform.processes().start(command)
    escaped = read_number(number)
    child.end_all()
    assert child.wait(5) is not None
    assert alive(escaped)
    assert until(lambda: not alive(escaped), 15)  # it ends by itself, so nothing is left behind


@WINDOWS_ONLY
def test_the_programs_of_a_program_ended_by_force_end_with_it(tmp_path):
    """Kill on close: the program standing for LeafPeek is ended with TerminateProcess, so nothing of its own runs; Windows
    closes its handle to the job, which ends what is in it."""
    command, number = parent_of_a_sleeper(tmp_path)
    middle = program(tmp_path, "middle", f"""
        import time
        from leafpeek import platform
        child = platform.processes().start({command!r})
        time.sleep(60)
    """)
    standing_for_leafpeek = subprocess.Popen(middle)
    try:
        grandchild = read_number(number)
        assert alive(grandchild)
    finally:
        standing_for_leafpeek.kill()
        standing_for_leafpeek.wait(10)
    assert until(lambda: not alive(grandchild), 2)


def test_the_platform_functions_choose_by_system():
    expected = "WinProcesses" if os.name == "nt" else "PosixProcesses"
    assert type(platform.processes()).__name__ == expected and isinstance(platform.processes(), type(platform.processes()))
    assert platform.processes() is platform.processes() and platform.stop_requests() is platform.stop_requests()
    if platform.here() is not None:
        assert platform.system_name() == platform.here()
    assert platform.system_name("Linux") == "linux" and platform.system_name("Darwin") == "mac"
    details = platform.system_details()
    assert details.endswith(")") and "(" in details
    if sys.platform == "darwin":
        assert details.startswith("macOS ")


def test_a_child_has_the_pipes_it_was_started_with_and_they_are_binary(tmp_path):
    child = platform.processes().start(program(tmp_path, "echo", "import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())"),
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert isinstance(child, Child) and child.stderr is None
        child.stdin.write("ü\n".encode())
        child.stdin.close()
        assert child.stdout.read() == "ü\n".encode()
        assert child.wait(10) == 0
    finally:
        child.stdout.close()
        child.end_all()
        child.wait(5)


@pytest.mark.skipif(os.name != "nt", reason="the job object")
def test_a_failed_assignment_raises_its_own_error_and_still_closes_the_job(tmp_path, monkeypatch):
    """Review round 1, fix 7: an error in the clean-up (here `kill`) neither hides the first error nor leaves the job open."""
    from leafpeek.platform.win import _jobs

    closed, close = [], _jobs.close

    def failed(*_):
        raise OSError("first")

    def kill(self):
        raise OSError("second")

    monkeypatch.setattr(_jobs, "assign", failed)
    monkeypatch.setattr(_jobs, "close", lambda job: (closed.append(job), close(job)))
    monkeypatch.setattr(subprocess.Popen, "kill", kill)
    with pytest.raises(OSError, match="first"):
        platform.processes().start(program(tmp_path, "quick", "pass"))
    assert len(closed) == 1


@pytest.mark.skipif(os.name != "nt", reason="the job object")
def test_a_job_windows_refuses_to_end_is_reported_and_still_closed(tmp_path, monkeypatch, caplog):
    from leafpeek.platform.win import _jobs

    child = platform.processes().start(program(tmp_path, "sleeper", "import time; time.sleep(60)"))
    terminate = _jobs.terminate
    monkeypatch.setattr(_jobs, "terminate", lambda job: terminate(0))  # a handle Windows refuses
    try:
        assert child.end_all() is False
        assert "could not be ended at once" in caplog.text
        assert child.wait(10) is not None  # closing the job ended it (kill on close)
    finally:
        child.end_all()
        child.wait(5)
