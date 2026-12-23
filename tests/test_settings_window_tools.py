"""The settings window in `leafpeek run` and `leafpeek overlay` (its plan's step 8): shutting down, and the remote overlay's message
stream kept clean of whatever a started program prints. Nothing is really opened: `subprocess.Popen` is replaced by a recorder."""

from __future__ import annotations

import io
import json
import subprocess
import sys
import threading
import time
from dataclasses import replace

import pytest

import waiting
import leafpeek
from fakes import FakeGame, FakeStopRequests, fake_platform
from leafpeek import desktop
from leafpeek.engine.inputs import PushInput
from leafpeek.frames import data
from leafpeek.host import early
from leafpeek.host.host import Host
from leafpeek.host.targets import ISSUES
from leafpeek.overlay import Button, Dialog
from leafpeek.tools import run
from leafpeek.tools.overlay import Connected
from test_overlay import Remembering

mac_only = pytest.mark.skipif(sys.platform != "darwin", reason="the Mac's command for a web address")


def flat(shapes):
    return [inner for s in shapes for inner in (s.contents if isinstance(s, Dialog) else (s,))]


def press(shapes, text):
    next(s for s in flat(shapes) if isinstance(s, Button) and s.text == text).press()


def last_button(shapes):
    """The settings window's last button: Shut down, or Close overlay."""
    return [s for s in next(s for s in shapes if isinstance(s, Dialog)).contents if isinstance(s, Button)][-1]


class Started:
    """Stands in for `subprocess.Popen`, as the platform layer's `processes().start` calls it: records what was started and how,
    and exits with `code` after printing `output`."""

    def __init__(self, code=0, output=b""):
        self.calls, self.code, self.output = [], code, output

    def __call__(self, command, **given):
        self.calls.append((command, given))
        outer = self

        class Output:
            def read(self, *size):
                return outer.output

            def close(self):
                pass

        class Process:
            pid, returncode, stdin, stderr = 4321, None, None, None
            stdout = Output()

            def wait(self, timeout=None):
                self.returncode = outer.code
                return outer.code

            def communicate(self, timeout=None):
                self.returncode = outer.code
                return outer.output, None

        return Process()


def wait_for_openers():
    waiting.until(lambda: not any(t.name == desktop.THREAD for t in threading.enumerate()), 5,
                  "the thread waiting for the opened program ended (it is started by the code under test, which keeps no hold on it)")


@pytest.fixture
def leafpeek_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.setattr(sys, "excepthook", sys.excepthook)  # play sets both, for the core's log
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    yield tmp_path / "leafpeek"
    early.release(None)


def test_shut_down_from_the_window_stops_the_host_once_and_changes_no_plugin_s_settings(leafpeek_folder, monkeypatch):
    """Criterion 12, `play`'s half: two presses of the window's last button end `leafpeek run`, which returns 0."""
    stops, real_stop, before = [], Host.stop, {}

    def stop(self):
        stops.append(self)
        real_stop(self)

    class Overlay:
        def __init__(self, shapes):
            self.shapes = shapes

        def measure(self, text, size, *, face, weight):  # the canvas's, which `play` gives its screen
            return len(text) * 0.6 * size

        def pointer(self):
            return None

        def run(self, until):
            folder = leafpeek_folder / "settings" / "plugins"
            before.update({f.name: f.read_bytes() for f in folder.glob("*.yaml")})
            press(self.shapes(), "Settings")
            assert last_button(self.shapes()).text == "Shut down"
            last_button(self.shapes()).press()
            assert last_button(self.shapes()).text == "Click again to shut down"
            last_button(self.shapes()).press()
            end = time.monotonic() + 10
            while not until():
                assert time.monotonic() < end, "the button did not end the loop"
                self.shapes()

    monkeypatch.setattr(Host, "stop", stop)
    monkeypatch.setattr(run, "LocalCapture", PushInput)
    monkeypatch.setattr(run, "Overlay", Overlay)
    monkeypatch.setattr(run.platform, "stop_requests", FakeStopRequests)
    assert run.play() == 0
    assert len(stops) == 1 and before
    assert {f.name: f.read_bytes() for f in (leafpeek_folder / "settings" / "plugins").glob("*.yaml")} == before


class Scripted(Remembering):
    """A canvas whose waits press the overlay's buttons in turn, as a player would between two drawings."""

    def __init__(self, steps):
        self.steps = list(steps)

    def measure(self, text, size, face, weight, scale):
        return len(text) * 0.6 * size

    def wait(self, seconds):
        if self.steps:
            self.steps.pop(0)(self.shown[1])


def sent(out):
    """The messages on a remote overlay's stream, where each line must be one."""
    return [json.loads(line) for line in out.getvalue().splitlines()]


SAID = [{"type": "text_size", "size": 1.0}, {"type": "text_size", "size": None}]  # what an overlay says by itself: at its first view, and when it goes


def remote(tmp_path, steps, views_done):
    """A `Connected` overlay fed one view and then kept waiting, as standard input is while the core runs."""
    host = leafpeek.Host(PushInput(), tmp_path / "core")
    line = json.dumps({**host.view(), "picture": [1366, 768]})

    def views():
        yield line
        waiting.held(views_done, 10, "views_done was set")

    canvas, out = Scripted(steps), io.StringIO()
    return Connected(views(), out, replace(fake_platform(FakeGame()), overlay=lambda: canvas)), out


@mac_only
def test_report_issue_on_a_remote_overlay_writes_nothing_to_its_message_stream(tmp_path, monkeypatch, caplog):
    """Criteria 16 and 12's remote half: the program is started away from the overlay's streams, its failure goes to the log and
    to overlay.log, never to the buffer the core reads; Close overlay pressed twice ends `run`. The buffer holds the overlay's text size, and
    that it goes, and nothing else."""
    started, done = Started(code=1, output=b"LSOpenURLsWithRole() failed with error -10814.\n"), threading.Event()
    monkeypatch.setattr(subprocess, "Popen", started)

    def report_issue(shapes):
        press(shapes, "Report issue")
        wait_for_openers()

    steps = [lambda shapes: press(shapes, "Settings"), report_issue, lambda shapes: None,
             lambda shapes: last_button(shapes).press(), lambda shapes: last_button(shapes).press()]
    connected, out = remote(tmp_path, steps, done)
    try:
        connected.run()
    finally:
        done.set()
    # started for the player (detached): on a Mac, in a session of its own
    assert started.calls == [(["open", ISSUES], {"cwd": None, "env": None, "stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE,
                                                 "stderr": subprocess.STDOUT, "start_new_session": True})]
    assert sent(out) == SAID
    assert any(r.levelname == "WARNING" and "LSOpenURLsWithRole() failed" in r.getMessage() for r in caplog.records)
    assert "LSOpenURLsWithRole() failed" in (data.data_folder() / "logs" / "overlay.log").read_text(encoding="utf-8")


def test_the_remote_overlay_s_window_has_no_capture_and_closes_the_overlay(tmp_path):
    done, seen = threading.Event(), []
    steps = [lambda shapes: press(shapes, "Settings"), lambda shapes: seen.append([s.text for s in flat(shapes) if isinstance(s, Button)]),
             lambda shapes: last_button(shapes).press(), lambda shapes: last_button(shapes).press()]
    connected, out = remote(tmp_path, steps, done)
    try:
        connected.run()
    finally:
        done.set()
    assert seen and seen[0][-1] == "Close overlay" and not {"Capture", "View screenshots"} & set(seen[0]) and sent(out) == SAID


def test_a_remote_overlay_whose_views_end_has_nobody_to_tell_that_it_goes(tmp_path):
    """The other end is gone, so a message would only fail."""
    done = threading.Event()

    def end(shapes):
        done.set()
        waiting.until(lambda: connected._ended, 10, "the views ended; the reading thread only sets a flag")

    connected, out = remote(tmp_path, [end], done)
    connected.run()
    assert sent(out) == SAID[:1]
