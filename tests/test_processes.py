"""The platform layer's programs and stop requests, on the real system (spec decision 8 of "LeafPeek's tests pass on Windows").

No fakes: small Python programs written by each test start, wait and stop. Every program a test starts here ends within the
test, and every wait has a limit.
"""

from __future__ import annotations

import logging
import os
import re
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from leafpeek import platform
from leafpeek.platform.base import Child
from system_help import alive
import waiting

POSIX_ONLY = pytest.mark.skipif(os.name == "nt", reason="tests the POSIX process group; Windows has job objects")
WINDOWS_ONLY = pytest.mark.skipif(os.name != "nt", reason="tests the Windows job object's kill on close")
# The real Python, for programs started without a console. A virtual environment's python.exe on Windows only starts the real one,
# which then needs a console of its own: Windows 11 asks Windows Terminal for it, which can take many seconds on a busy computer.
REAL_PYTHON = getattr(sys, "_base_executable", None) or sys.executable
# How docs/plugins.md tells a plugin on Windows to start a program that is to outlive it: the example's own line.
GUIDE_LEAVES = re.search(r'leave = (\{"creationflags": .*\})', (Path(__file__).parents[1] / "docs" / "plugins.md").read_text(encoding="utf-8"))[1]


def program(folder, name, text, python=sys.executable):
    path = folder / f"{name}.py"
    path.write_text(textwrap.dedent(text), encoding="utf-8")
    return [python, str(path)]


def read_number(path, seconds=15.0):
    def written():
        return path.exists() and path.read_text(encoding="utf-8").strip()

    waiting.until(written, seconds, f"the program wrote {path.name} (a file is all it can tell the test)")
    return int(written())


def until(condition, seconds=10.0):
    waiting.until(condition, seconds, "a program started or ended as waited for (on Windows only a look can tell whether a"
                  " program that is not the test's own child still runs)")
    return True


# A program that runs until it is ended: by the end of its group, which each test that starts one brings about (its `finally`
# ends the group, whatever happens). Not by reading a shared standard input to its end: on Windows a program reading a pipe holds
# up every other program that uses the same pipe, even one only starting.
HOLDS = "import threading; threading.Event().wait()"


def parent_of_a_sleeper(tmp_path, exit_code=None):
    """A program that starts a grandchild, writes its number, then runs until it is ended, or exits with `exit_code`."""
    number = tmp_path / "grandchild.txt"
    ending = f"sys.exit({exit_code})" if exit_code is not None else "threading.Event().wait()"
    command = program(tmp_path, "parent", f"""
        import subprocess, sys, threading
        grandchild = subprocess.Popen([sys.executable, "-c", {HOLDS!r}])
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
    assert child.wait(10) is not None and child.returncode is not None
    assert until(lambda: not alive(grandchild))
    assert child.end_all() is True  # safe to repeat


def test_a_program_that_ended_by_itself_is_not_running_before_it_is_reaped_and_end_all_still_ends_what_it_started(tmp_path):
    command, number = parent_of_a_sleeper(tmp_path, exit_code=3)
    child = platform.processes().start(command)
    grandchild = read_number(number)
    assert until(lambda: not child.running(), 10)
    assert child.returncode is None  # not reaped by asking
    assert alive(grandchild)
    assert child.end_all() is True
    assert child.wait(10) == 3
    assert until(lambda: not alive(grandchild))


def test_wait_gives_none_while_it_runs_and_the_exit_code_after(tmp_path):
    child = platform.processes().start(program(tmp_path, "short", "import sys; sys.stdin.read(); sys.exit(4)"), stdin=subprocess.PIPE)
    try:
        assert child.wait(0.1) is None and child.running()  # it runs until its standard input closes
        child.stdin.close()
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
    child = platform.processes().start(program(tmp_path, "sleeper", HOLDS))
    try:
        with pytest.raises(ValueError):
            child.ask_to_stop()
    finally:
        child.end_all()
        child.wait(5)


def released(release, number=None, done=None):
    """A program that runs until the file `release` exists, or for 60 seconds at most: one that outlives its group on purpose,
    so that only the test can end it (a named exception in tests/test_no_fixed_sleeps.py). With `number`, it first writes its
    own process number there: the sign that it has started. With `done`, it writes that file once released: the sign that it
    was still running then."""
    first = f"open(r'{number}', 'w', encoding='utf-8').write(str(os.getpid()))\n" if number is not None else ""
    last = f"\nif os.path.exists(r'{release}'): open(r'{done}', 'w').write('done')" if done is not None else ""
    return (f"import os, time\n{first}end = time.monotonic() + 60\n"
            f"while not os.path.exists(r'{release}') and time.monotonic() < end: time.sleep(0.05)" + last)


def test_a_program_that_leaves_the_group_on_purpose_is_not_ended(tmp_path):
    """The escaped program writes its own number once it runs, and the test waits for that. On Windows, a program that leaves the
    group with the breakaway flag alone, as here, shares its starter's hidden console, and ends with it when the group ends while
    the program is still starting; a test below has the flags docs/plugins.md gives, with which it does not."""
    number, release = tmp_path / "escaped.txt", tmp_path / "release.txt"
    command = program(tmp_path, "escaper", f"""
        import os, subprocess, sys, threading
        leave = {{"creationflags": subprocess.CREATE_BREAKAWAY_FROM_JOB}} if os.name == "nt" else {{"start_new_session": True}}
        subprocess.Popen([sys.executable, "-c", {released(release, number)!r}], **leave)
        threading.Event().wait()
    """)
    child = platform.processes().start(command)
    try:
        escaped = read_number(number)
        child.end_all()
        assert child.wait(10) is not None
        assert alive(escaped)
    finally:
        release.write_text("done", encoding="utf-8")
        child.end_all()
        child.wait(5)
    assert until(lambda: not alive(escaped), 15)  # it ends once released, so nothing is left behind


def test_a_program_a_plugin_starts_as_the_guide_says_keeps_off_the_plugin_s_messages(tmp_path):
    """docs/plugins.md: a program a plugin starts gets no input, and its output and errors on the plugin's standard error. Here
    it prints a line and reads its input; the stand-in plugin's message pipe gets nothing, and the plugin reads its own message.
    On Windows it also leaves the group with the guide's flags, where a program given only some streams gets the plugin's own
    for the rest."""
    read, child_read = tmp_path / "plugin read.txt", tmp_path / "program read.txt"
    talks = f"import sys\nprint('printed by the program', flush=True)\nopen(r'{child_read}', 'w').write(repr(sys.stdin.readline()))"
    plugin = platform.processes().start(program(tmp_path, "plugin", f"""
        import os, subprocess, sys
        sys.stdout = sys.stderr  # as leafpeek/plugin.py does
        if os.name == "nt":
            leave = {GUIDE_LEAVES}
        else:
            leave = {{"start_new_session": True}}
        started = subprocess.Popen([sys.executable, "-c", {talks!r}], stdin=subprocess.DEVNULL, stdout=sys.stderr,
                                   stderr=sys.stderr, **leave)
        assert started.wait(10) == 0
        open(r"{read}", "w").write(sys.stdin.readline())
    """), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        plugin.stdin.write(b"a message for the plugin\n")
        plugin.stdin.close()
        assert plugin.stdout.read() == b""  # to its end: the plugin has ended
        assert b"printed by the program" in plugin.stderr.read()
        assert plugin.wait(10) == 0
        assert read.read_text(encoding="utf-8") == "a message for the plugin\n"
        assert child_read.read_text(encoding="utf-8") == "''"
    finally:
        plugin.stdout.close()
        plugin.stderr.close()
        plugin.end_all()
        plugin.wait(5)


@WINDOWS_ONLY
def test_a_program_started_as_the_plugins_guide_says_has_a_console_to_share():
    """Without a console, each console program it starts needs a new one, and a virtual environment's python.exe always starts one:
    the real Python. On Windows 11 that can take many seconds, and it left hidden consoles behind (the item on DETACHED_PROCESS)."""
    leave = eval(GUIDE_LEAVES, {"subprocess": subprocess})
    asks = "import ctypes, sys; sys.exit(0 if ctypes.windll.kernel32.GetConsoleCP() else 3)"  # 0: no console
    asked = subprocess.Popen([REAL_PYTHON, "-c", asks], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **leave)
    assert asked.wait(15) == 0


def test_the_test_plugin_that_leaves_its_group_does_it_as_the_plugins_guide_says():
    assert GUIDE_LEAVES in (Path(__file__).parent / "plugins" / "escapes" / "main.py").read_text(encoding="utf-8")


BREAKAWAY_ROUNDS = 5  # with the breakaway flag alone, the first round failed in every run when this test was made (the breakaway item)


@WINDOWS_ONLY
@pytest.mark.parametrize("flag", ["DETACHED_PROCESS", "CREATE_NO_WINDOW"])
def test_a_program_started_as_the_plugins_guide_says_outlives_a_group_that_ends_at_once(tmp_path, flag):
    """docs/plugins.md tells a plugin on Windows to start a program meant to outlive it with CREATE_BREAKAWAY_FROM_JOB and
    CREATE_NO_WINDOW; DETACHED_PROCESS lets it outlive the plugin too, and is tried with the real Python (REAL_PYTHON says why).
    With the breakaway flag alone, the program shares the plugin's hidden console, and
    ends with it when the group ends while the program is still starting. Here the group ends as soon as the stand-in plugin
    has started the program. The program writes its number, then waits until it is asked, so it is seen running after the
    group's end; it ends by itself after 60 seconds, so that it is never left behind."""
    python = REAL_PYTHON if flag == "DETACHED_PROCESS" else sys.executable
    for round_ in range(BREAKAWAY_ROUNDS):
        folder = tmp_path / f"round-{round_}"
        folder.mkdir()
        number, asked, done = folder / "number.txt", folder / "asked", folder / "done"
        waits = released(asked, number, done)
        plugin = platform.processes().start(program(folder, "plugin", f"""
            import subprocess, sys, threading
            flags = subprocess.CREATE_BREAKAWAY_FROM_JOB | subprocess.{flag}
            subprocess.Popen([{python!r}, "-c", {waits!r}], creationflags=flags, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("started", flush=True)
            threading.Event().wait()  # until its group is ended
        """), stdout=subprocess.PIPE)
        try:
            assert plugin.stdout.readline().strip() == b"started"
            plugin.end_all()  # at once, while the program may still be starting
            assert plugin.wait(10) is not None
            read_number(number)  # it ran its first line, which it never does when it ends with the group
            asked.write_text("", encoding="utf-8")
            assert until(done.exists, 10), f"round {round_}: the program ended with the group"
        finally:
            asked.write_text("", encoding="utf-8")  # so that it ends at once, whatever happened
            plugin.stdout.close()
            plugin.end_all()
            plugin.wait(5)


@WINDOWS_ONLY
def test_the_programs_of_a_program_ended_by_force_end_with_it(tmp_path):
    """Kill on close: the program standing for LeafPeek is ended with TerminateProcess, so nothing of its own runs; Windows
    closes its handle to the job, which ends what is in it."""
    command, number = parent_of_a_sleeper(tmp_path)
    middle = program(tmp_path, "middle", f"""
        import time
        from leafpeek import platform
        import threading
        child = platform.processes().start({command!r})
        threading.Event().wait()
    """)
    standing_for_leafpeek = subprocess.Popen(middle)
    try:
        grandchild = read_number(number)
        assert alive(grandchild)
    finally:
        standing_for_leafpeek.kill()
        standing_for_leafpeek.wait(10)
    assert until(lambda: not alive(grandchild))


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

    child = platform.processes().start(program(tmp_path, "sleeper", HOLDS))
    terminate = _jobs.terminate
    monkeypatch.setattr(_jobs, "terminate", lambda job: terminate(0))  # a handle Windows refuses
    try:
        assert child.end_all() is False
        assert "could not be ended at once" in caplog.text
        assert child.wait(10) is not None  # closing the job ended it (kill on close)
    finally:
        child.end_all()
        child.wait(5)


def test_a_second_stop_request_ends_the_program_at_once(tmp_path):
    """The first request calls the handler; a program that then hangs while stopping is still ended by a second one, as it
    would be without a handler (StopRequests.handle)."""
    ready, first = tmp_path / "ready.txt", tmp_path / "first.txt"
    command = program(tmp_path, "hangs", f"""
        import sys, time
        from leafpeek import platform
        asked = []
        platform.stop_requests().handle(lambda: asked.append(True))
        open(r"{ready}", "w", encoding="utf-8").write("ready")
        while not asked:
            time.sleep(0.05)
        open(r"{first}", "w", encoding="utf-8").write("first")
        import threading
        threading.Event().wait()  # hangs while stopping, until the second request ends it
        sys.exit(0)
    """)
    child = platform.processes().start(command, stoppable=True)
    try:
        assert until(ready.exists, 15)
        child.ask_to_stop()
        assert until(first.exists, 10)
        assert child.running()
        child.ask_to_stop()
        code = child.wait(10)
        assert code is not None and code != 0  # ended by the system's default handling, not by the program
    finally:
        child.end_all()
        child.wait(5)


# Programs started for the player: `detached` (part 3, spec decision 5; acceptance criterion 15)


@pytest.mark.parametrize("round_", range(10 if os.name == "nt" else 1))  # rounds of their own, which workers run side by side
def test_a_detached_program_outlives_the_group_of_the_program_that_started_it(tmp_path, round_):
    """An editor opened from a plugin's settings window must outlive the plugin, and LeafPeek: its parent here is in a group of
    LeafPeek's (on Windows, a job that ends everything in it), and ending that group leaves the detached program running, while
    a program the parent started in the ordinary way ends with it. On Windows the editor once died with the parent's hidden
    console in most runs, but not all, so there it is tried 10 times: stress coverage, while the flags test below is the exact
    check (item "Windows: a detached program dies with the job of the program that started it")."""
    _outlives_round(tmp_path)


def _outlives_round(tmp_path):
    numbers, release = tmp_path / "numbers.txt", tmp_path / "release.txt"
    waits = released(release)
    command = program(tmp_path, "opener", f"""
        import subprocess, sys, threading
        from leafpeek import platform
        editor = platform.processes().start([{REAL_PYTHON!r}, "-c", {waits!r}], detached=True)
        plain = subprocess.Popen([sys.executable, "-c", {waits!r}])  # in the parent's group, as any program it starts
        open(r"{numbers}", "w", encoding="utf-8").write(f"{{editor.pid}} {{plain.pid}}")
        threading.Event().wait()
    """)
    child = platform.processes().start(command)
    editor = None
    try:
        until(lambda: numbers.exists() and len(numbers.read_text(encoding="utf-8").split()) == 2, 15)
        editor, plain = map(int, numbers.read_text(encoding="utf-8").split())
        child.end_all()
        assert child.wait(10) is not None
        assert until(lambda: not alive(plain), 10)  # the control: an ordinary program ends with the group
        # Not one look: it must keep running a while after its parent's group ended, since on Windows it once died with the
        # parent's hidden console some time after. Nothing signals that it did not, so this second of real time is a named
        # exception in tests/test_no_fixed_sleeps.py.
        end = time.monotonic() + 1
        while time.monotonic() < end:
            assert alive(editor)
            time.sleep(0.1)
    finally:
        release.write_text("done", encoding="utf-8")  # the editor ends by itself, so nothing is left behind
        child.end_all()
        child.wait(5)
        gone = editor is None or until(lambda: not alive(editor), 15)  # waited for even when the test fails
    assert gone


def test_leafpeek_never_ends_or_asks_to_stop_a_detached_program(tmp_path):
    child = platform.processes().start(program(tmp_path, "short", "import sys; sys.exit(5)", REAL_PYTHON), detached=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for asked in (child.end_all, child.ask_to_stop):
        with pytest.raises(ValueError, match="does not end a program it started for the player"):
            asked()
    assert child.wait(15) == 5 and not child.running() and child.returncode == 5
    assert child.stdout.read() == b""
    child.stdout.close()


def test_a_detached_program_cannot_be_stoppable_on_either_system():
    from leafpeek.platform.posix import PosixProcesses
    from leafpeek.platform.win.processes import WinProcesses

    for processes in (PosixProcesses(), WinProcesses()):
        with pytest.raises(ValueError):
            processes.start([sys.executable, "-c", "pass"], detached=True, stoppable=True)


def test_a_command_as_one_string_is_refused_on_posix():
    from leafpeek.platform.posix import PosixProcesses

    with pytest.raises(ValueError, match="only for Windows"):
        PosixProcesses().start(f'"{sys.executable}" -c pass', detached=True)


@WINDOWS_ONLY
def test_on_windows_a_command_as_one_string_is_given_to_the_program_as_written(tmp_path):
    child = platform.processes().start(f'"{REAL_PYTHON}" -c "import sys; print(sys.argv[1:]); sys.exit(7)" /select,"a b"',
                                       stdout=subprocess.PIPE, detached=True)
    assert child.wait(15) == 7
    assert child.stdout.read().decode().strip() == "['/select,a b']"  # quotes read by the program itself, not added again
    child.stdout.close()


class Refusal(OSError):
    def __init__(self, winerror):
        super().__init__(13, "refused")
        self.winerror = winerror


def test_on_windows_a_detached_start_refused_by_an_outer_job_is_tried_once_more_inside_it(monkeypatch, caplog):
    """Windows refuses CREATE_BREAKAWAY_FROM_JOB with error 5 when the job LeafPeek runs in does not let programs leave it. Faked
    here, so it runs on any computer."""
    from leafpeek.platform.win import processes as win

    seen = []

    class Popen:
        def __init__(self, command, creationflags=0, **given):
            seen.append(creationflags)
            if creationflags & win.CREATE_BREAKAWAY_FROM_JOB:
                raise Refusal(5)
            self.pid, self.stdin, self.stdout, self.stderr, self.returncode = 1, None, None, None, None

    monkeypatch.setattr(win.subprocess, "Popen", Popen)
    with caplog.at_level(logging.WARNING, "leafpeek"):
        child = win.WinProcesses().start(["editor", "file"], detached=True)
    assert "ends with that job" in caplog.text  # the player's program may end with LeafPeek after all: a warning says so
    assert seen == [win.CREATE_NEW_PROCESS_GROUP | win.CREATE_BREAKAWAY_FROM_JOB | win.DETACHED_PROCESS,
                    win.CREATE_NEW_PROCESS_GROUP | win.DETACHED_PROCESS]  # no console of the parent's: it would end with its job
    assert not any(flags & win.CREATE_NO_WINDOW for flags in seen)  # the player's program shows its own windows
    with pytest.raises(ValueError):
        child.end_all()
    seen.clear()

    def other(command, creationflags=0, **given):
        seen.append(creationflags)
        raise Refusal(2)

    monkeypatch.setattr(win.subprocess, "Popen", other)
    with pytest.raises(OSError):
        win.WinProcesses().start(["editor", "file"], detached=True)
    assert len(seen) == 1  # any other error is raised as it is
