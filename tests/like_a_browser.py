"""Python as it is in a browser, for a test: nothing on the test's own thread may start a thread or a program, or wait, and `os.link` does
not exist.

LeafPeek catches most errors and logs them, so refusing is not enough: a refused call would only be a line in a log. Each one is also
written down with where it came from, and fails the test at its end. Not seen: a wait inside C code, such as `SimpleQueue.get()`."""

from __future__ import annotations

import os
import sys
import threading
import time
import traceback

import pytest

from leafpeek.host.host import Host

# What Python itself reports as it happens, whatever name the caller knew it by (settings.py keeps `time.sleep` under a name of its own)
REPORTED = {"time.sleep", "_thread.start_new_thread", "_thread.start_joinable_thread", "subprocess.Popen", "os.fork", "os.posix_spawn", "os.exec"}
_now: Refusals | None = None  # an audit hook cannot be taken off again, so it asks this
_hooked = False


class Refusals:
    """`calls` holds a stack for each refused call. A test that means to make one empties it."""

    def __init__(self) -> None:
        self.calls: list[str] = []
        self._thread = threading.get_ident()

    def here(self) -> bool:
        return threading.get_ident() == self._thread  # pytest's own threads go on as always

    def refuse(self, what: str) -> None:
        self.calls.append(f"{what}\n" + "".join(traceback.format_stack(sys._getframe(1), limit=14)))
        raise RuntimeError(f"not possible in a browser: {what}")


def _audit(event: str, args: tuple) -> None:
    if _now is not None and event in REPORTED and _now.here():
        _now.refuse(event)


def _spin(seconds: float) -> None:
    """The pause for a settings file that another program holds when a host is made or stopped. In a browser no other program can, but on Windows a
    virus scanner may hold a test's file for an instant, which is no fault of the host's."""
    until = time.perf_counter() + seconds
    while time.perf_counter() < until:
        pass


@pytest.fixture
def like_a_browser(monkeypatch):
    global _now, _hooked
    if not _hooked:
        sys.addaudithook(_audit)
        _hooked = True
    refusals = Refusals()
    for owner, name in ((threading.Thread, "join"), (threading.Condition, "wait")):
        real = getattr(owner, name)

        def refused(self, *args, _real=real, _what=f"{owner.__name__}.{name}", **more):
            if refusals.here():
                refusals.refuse(_what)
            return _real(self, *args, **more)

        monkeypatch.setattr(owner, name, refused)
    monkeypatch.delattr(os, "link")
    monkeypatch.setattr(Host, "_opening_pause", staticmethod(_spin))
    _now = refusals
    yield refusals
    _now = None
    monkeypatch.undo()
    if refusals.calls:
        pytest.fail(f"{len(refusals.calls)} calls that are not possible in a browser:\n" + "\n".join(refusals.calls), pytrace=False)
