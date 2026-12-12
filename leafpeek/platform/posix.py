"""Starting programs and stopping LeafPeek on POSIX systems, macOS and Linux (design section 5; spec decision 1 of
"LeafPeek's tests pass on Windows").

A program is started in a session of its own, which also makes it the leader of a new process group: a set of processes that
one signal ends together. The terminal's Ctrl+C then reaches only LeafPeek, which says goodbye to its plugins itself.
"""

from __future__ import annotations

import os
import signal
import subprocess
from collections.abc import Callable, Mapping, Sequence
from typing import IO

from leafpeek.platform.base import Detached, Child, Processes, StopRequests


class PosixChild(Child):
    def __init__(self, program: subprocess.Popen, stoppable: bool) -> None:
        self._program = program
        self._stoppable = stoppable
        self.pid = program.pid
        self.stdin, self.stdout, self.stderr = program.stdin, program.stdout, program.stderr

    @property
    def returncode(self) -> int | None:
        return self._program.returncode

    def running(self) -> bool:
        """Asked without reaping it: until it is reaped, its process id, and so the number of its process group, stays its own,
        so that `end_all` can signal that group and nothing else."""
        if self._program.returncode is not None:
            return False
        try:
            return os.waitid(os.P_PID, self._program.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is None
        except ChildProcessError:  # reaped by something else
            return False

    def wait(self, timeout: float) -> int | None:
        try:
            return self._program.wait(timeout)
        except subprocess.TimeoutExpired:
            return None

    def end_all(self) -> bool:
        """Signals the group only while the program is not reaped, as the system says just now, so that the group's number cannot
        have been given to another. Reaped by LeafPeek's own `wait` (end_all repeated after it): nothing to do. Reaped by something
        else: nothing is signalled, and False."""
        if self._program.returncode is not None:
            return True
        try:
            os.waitid(os.P_PID, self._program.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            return False
        try:
            os.killpg(self._program.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):  # it ended just now; Mac says the second, also when only its unreaped program is left
            pass
        return True

    def ask_to_stop(self) -> None:
        if not self._stoppable:
            raise ValueError("only a program started with stoppable=True can be asked to stop")
        self._program.send_signal(signal.SIGTERM)  # does nothing once it is reaped


class PosixProcesses(Processes):
    def start(self, command: Sequence[str] | str, *, cwd: str | None = None, env: Mapping[str, str] | None = None,
              stdin: int | IO | None = None, stdout: int | IO | None = None, stderr: int | IO | None = None,
              stoppable: bool = False, detached: bool = False) -> Child:
        if detached and stoppable:
            raise ValueError("a detached program cannot be stoppable")
        if isinstance(command, str):
            raise ValueError("a command as one string is only for Windows; give its words as a list")
        program = subprocess.Popen(list(command), cwd=cwd, env=None if env is None else dict(env), stdin=stdin, stdout=stdout,
                                   stderr=stderr, start_new_session=True)
        return DetachedPosixChild(program, False) if detached else PosixChild(program, stoppable)


class DetachedPosixChild(Detached, PosixChild):
    """In a session of its own, which LeafPeek never signals; POSIX ends nothing with its parent."""


class PosixStopRequests(StopRequests):
    def handle(self, handler: Callable[[], None]) -> None:
        for number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(number, lambda *_: handler())

    def ignore(self) -> None:
        for number in (signal.SIGINT, signal.SIGTERM):
            signal.signal(number, signal.SIG_IGN)
