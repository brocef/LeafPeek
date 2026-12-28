"""Python's own live checks of the Windows overlay (test_win_overlay.py), with the canvas written in Rust in place of Python's: a program, `leafpeek-dev
canvas`, in a process of its own. They show windows, so they run only on Windows with LEAFPEEK_LIVE=1 and never beside the game.

    cargo build --profile books -p leafpeek-dev                      (in rust/)
    LEAFPEEK_DEV=<that program> LEAFPEEK_LIVE=1 python -m pytest -n 0 tests/platform_contract/test_win_overlay_rust.py

Two of Python's checks look inside its canvas and are left out: the overlay end to end, and the place of a box on a browser's picture. What they look at there
is in the book rust/books/windows.jsonl.gz. A third puts a placement of its own in; the case it makes is in the book too, under `moved`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_win_overlay import (  # noqa: F401  (each test is collected here too)
    drawn,
    no_game_and_the_same_foreground,
    rect,
    standin,
    test_a_drawing_handed_to_windows_in_part_shows_there_and_leaves_the_rest,
    test_a_picture_of_the_stand_in_has_none_of_the_overlay,
    test_a_stand_in_that_quit_hides_both,
    test_covered_by_an_ordinary_window_they_return_from_beneath_the_stand_in_to_directly_above_it,
    test_covered_by_another_window_of_the_stand_in_s_program_they_lie_between_and_are_topmost_again_after,
    test_its_windows_lie_on_the_stand_in_s_inside_topmost_controls_above_drawing,
    test_minimized_or_cloaked_it_hides_both_and_restored_or_uncloaked_shows_them,
    test_moved_to_another_monitor_both_follow_at_the_next_drawing,
    test_our_mouse_capture_leaves_the_stand_in_holding_its_own,
    test_the_drag_floor_gives_our_window_the_whole_game_area_only_while_a_drag_is_under_way,
    test_the_stand_in_receives_no_message_with_the_canvas_that_it_does_not_receive_without_it,
    test_two_overlays_over_one_game_come_to_rest,
    test_wait_keeps_its_time_and_close_leaves_no_window_of_ours,
    topmost,
)

from leafpeek.overlay import Box, Button

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

PROGRAM = os.environ.get("LEAFPEEK_DEV", "")

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(sys.platform != "win32" or os.environ.get("LEAFPEEK_LIVE") != "1" or not PROGRAM,
                       reason="needs Windows, LEAFPEEK_LIVE=1 (it shows windows) and LEAFPEEK_DEV, the program built from rust/dev"),
]


class RustCanvas:
    """The canvas in Rust, with the names that the tests use of Python's."""

    def __init__(self):
        self.process = subprocess.Popen([PROGRAM, "canvas"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                        creationflags=subprocess.CREATE_NO_WINDOW)
        drawing, controls = json.loads(self.process.stdout.readline())
        self._drawing, self._controls = SimpleNamespace(handle=drawing), SimpleNamespace(handle=controls)
        self._drag, self._shapes = SimpleNamespace(active=False), []
        self._act = lambda *given: None  # Python's canvas moves its windows through this; a move here is seen by the windows' order alone

    def _ask(self, what, **given):
        self.process.stdin.write(json.dumps({"do": what, **given}) + "\n")
        self.process.stdin.flush()
        for event in json.loads(self.process.stdout.readline()):
            if "pressed" in event:
                self._drag.active = True
                next(shape for shape in self._shapes if isinstance(shape, Button)).action()
            elif "dragged" in event:
                self._drag.active = not event["dragged"][2]

    def show(self, window, shapes):
        from answers_shapes import shape_of

        self._shapes, screen = list(shapes), window.screen
        place = {name: float(getattr(screen, name)) for name in ("x", "y", "width", "height")}
        self._ask("show", window={"id": window.id, "owner": window.owner, "across": window.drawing.width, "down": window.drawing.height, **place}, shapes=[shape_of(s) for s in shapes])

    def wait(self, seconds):
        """The program takes its messages by itself; what they were is asked at the end."""
        time.sleep(seconds)
        if self.process.poll() is None:
            self._ask("events")

    def _procedure(self, handle, message, keys, place):
        assert handle == self._controls.handle
        self._ask("mouse", message=message, keys=keys, x=place & 0xFFFF, y=place >> 16)

    def close(self):
        if self.process.poll() is None:
            self._ask("close")
            self.process.stdin.close()
            assert self.process.wait(10) == 0
        self.process.stdout.close()


@pytest.fixture(autouse=True)
def in_rust(monkeypatch):
    from leafpeek.platform.win import overlay

    monkeypatch.setattr(overlay, "WinCanvas", RustCanvas)


@pytest.fixture
def canvas(standin):  # noqa: F811
    made = RustCanvas()
    standin.pump = made.wait
    yield made
    standin.pump = None
    made.close()


def test_a_drawing_that_fails_takes_both_windows_away_and_the_next_one_brings_them_back(standin, canvas):  # noqa: F811
    """A text far too large for a picture in memory. The rest of the drawing does not stay at an old place."""
    from leafpeek.overlay import Text

    drawn(canvas, standin)
    assert topmost(canvas._drawing.handle)
    drawn(canvas, standin, (Box(10, 10, 100, 50), Text(4, 4, "W" * 50, size=1_000_000)))
    from test_win_overlay import visible

    assert not visible(canvas)
    drawn(canvas, standin)
    assert visible(canvas) and rect(canvas._drawing.handle) == rect(canvas._controls.handle)
