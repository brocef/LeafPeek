"""Starting programs and stopping LeafPeek on Windows (design section 5; spec decision 1 of "LeafPeek's tests pass on Windows").

Each program LeafPeek starts goes into a job object of its own, made with "kill on close": `end_all` ends everything in the job,
and Windows ends it all too if LeafPeek itself ends, however it ends. A program may leave the job on purpose
(`CREATE_BREAKAWAY_FROM_JOB`), as a program on POSIX may leave its process group. The program runs for a moment inside
`subprocess.Popen` before it is assigned to its job (about 1.5 ms, measured); this gap is accepted (spec decision 1).

A console control event is how a console tells its programs about Ctrl+C or Ctrl+Break; Python turns them into SIGINT and
SIGBREAK. A program that is not stoppable (a plugin) is started with no console of its own and no share in LeafPeek's
(`CREATE_NO_WINDOW`), so no Ctrl+C or Ctrl+Break reaches it: it is asked to stop with `goodbye` and, failing that, ended with its
job. A stoppable program is started in a console process group of its own (`CREATE_NEW_PROCESS_GROUP`) and shares LeafPeek's
console, so that `ask_to_stop` can send it Ctrl+Break. The two are never combined.

Every handle used is LeafPeek's own: the job it made and the process handle `subprocess` holds for the program it started.
Nothing here opens or asks about any other process.
"""

from __future__ import annotations

import contextlib
import logging
import signal
import subprocess
from collections.abc import Callable, Mapping, Sequence
from typing import IO

from leafpeek.platform.base import Child, Detached, Processes, StopRequests, handle_once

log = logging.getLogger(__name__)

CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000  # out of any job the starting program is in, when that job allows it
DETACHED_PROCESS = 0x00000008  # no console: not even the starting program's, which may end with that program's job
# Right for a window program only: what a console program starts would each need a new console, which can take many seconds. LeafPeek starts
# only Explorer and Notepad so (`desktop.py` here; tests/test_desktop.py holds it).
ACCESS_DENIED = 5


class WinChild(Child):
    def __init__(self, program: subprocess.Popen, job: int, stoppable: bool) -> None:
        self._program = program
        self._job: int | None = job
        self._stoppable = stoppable
        self.pid = program.pid
        self.stdin, self.stdout, self.stderr = program.stdin, program.stdout, program.stderr

    @property
    def returncode(self) -> int | None:
        return self._program.returncode

    def running(self) -> bool:
        """Asks the process handle `Popen` holds, with no wait, and leaves `returncode` to `wait`, as on POSIX. While `Popen` holds
        that handle the program's number cannot be given to another program."""
        if self._program.returncode is not None:
            return False
        import _winapi

        return _winapi.WaitForSingleObject(int(self._program._handle), 0) != _winapi.WAIT_OBJECT_0

    def wait(self, timeout: float) -> int | None:
        try:
            return self._program.wait(timeout)
        except subprocess.TimeoutExpired:
            return None

    def end_all(self) -> bool:
        """Ends everything in its job and closes the job. After the first call there is nothing left to end. False when Windows
        refused to end the job; closing it, which is still done, ends its programs once nothing else holds the job."""
        from leafpeek.platform.win import _jobs

        job, self._job = self._job, None
        if job is None:
            return True
        try:
            _jobs.terminate(job)
        except OSError as error:
            log.warning("the programs of process %d could not be ended at once: %s", self.pid, error)
            return False
        finally:
            _jobs.close(job)
        return True

    def ask_to_stop(self) -> None:
        if not self._stoppable:
            raise ValueError("only a program started with stoppable=True can be asked to stop")
        if self._program.returncode is None:
            self._program.send_signal(signal.CTRL_BREAK_EVENT)


class WinProcesses(Processes):
    def start(self, command: Sequence[str] | str, *, cwd: str | None = None, env: Mapping[str, str] | None = None,
              stdin: int | IO | None = None, stdout: int | IO | None = None, stderr: int | IO | None = None,
              stoppable: bool = False, detached: bool = False) -> Child:
        from leafpeek.platform.win import _jobs

        if detached:
            return self._detached(command, cwd, env, stdin, stdout, stderr, stoppable)
        job = _jobs.new_job()  # made first, so that the moment before the program is in it is as short as it can be
        try:
            program = subprocess.Popen(_line(command), cwd=cwd, env=None if env is None else dict(env), stdin=stdin, stdout=stdout,
                                       stderr=stderr, creationflags=CREATE_NEW_PROCESS_GROUP if stoppable else CREATE_NO_WINDOW)
        except BaseException:
            _jobs.close(job)
            raise
        try:
            _jobs.assign(job, int(program._handle))  # the handle subprocess keeps for the program it started
        except BaseException:
            try:  # nothing the clean-up meets may hide the first error or keep the job open
                with contextlib.suppress(Exception):
                    program.kill()
                with contextlib.suppress(Exception):
                    program.wait(5)
                for pipe in (program.stdin, program.stdout, program.stderr):
                    if pipe is not None:
                        with contextlib.suppress(Exception):
                            pipe.close()
            finally:
                _jobs.close(job)
            raise
        return WinChild(program, job, stoppable)

    @staticmethod
    def _detached(command, cwd, env, stdin, stdout, stderr, stoppable) -> Child:
        """No job, a console process group of its own (so no Ctrl+C or Ctrl+Break from LeafPeek's console), its own windows, and
        out of any job LeafPeek itself is in. It starts without a console: a console program inherits its starter's, and a
        plugin's hidden console (`CREATE_NO_WINDOW`) was seen to take the program with it when the plugin's job ended (item
        "Windows: a detached program dies with the job of the program that started it"; the console's host ending with the job
        is the way, measured by the breakaway item with tools/measure_breakaway.py). If that job does not let it leave, Windows refuses with "access denied" and nothing
        has started: it is started once more inside that job, which the program that started LeafPeek chose, and then it ends
        with that job, if that job ends its programs (a warning in the log says so)."""
        if stoppable:
            raise ValueError("a detached program cannot be stoppable")
        arguments = dict(cwd=cwd, env=None if env is None else dict(env), stdin=stdin, stdout=stdout, stderr=stderr)
        try:
            program = subprocess.Popen(_line(command), creationflags=CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB | DETACHED_PROCESS,
                                       **arguments)
        except OSError as error:
            if getattr(error, "winerror", None) != ACCESS_DENIED:
                raise
            log.warning("starting %s outside the job LeafPeek runs in was refused, so it ends with that job, if that job ends "
                        "its programs", _name(command))
            program = subprocess.Popen(_line(command), creationflags=CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS, **arguments)
        return DetachedWinChild(program, None, False)


class DetachedWinChild(Detached, WinChild):
    """In no job of LeafPeek's."""


def _line(command: Sequence[str] | str) -> list[str] | str:
    """A list of words, or one command line as written (`subprocess` passes a string to Windows unchanged)."""
    return command if isinstance(command, str) else list(command)


def _name(command: Sequence[str] | str) -> str:
    return command.split()[0] if isinstance(command, str) else command[0]


class WinStopRequests(StopRequests):
    def handle(self, handler: Callable[[], None]) -> None:
        handle_once((signal.SIGINT, signal.SIGBREAK), handler)  # Ctrl+C; Ctrl+Break, also as sent by another program

    def ignore(self) -> None:
        for number in (signal.SIGINT, signal.SIGBREAK):
            signal.signal(number, signal.SIG_IGN)
