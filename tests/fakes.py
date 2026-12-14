"""A fake platform for testing tools without the game: it plays a script of window states, one per grab. Also the test pointer hand, for pasting over pictures."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from conftest import make_frame, make_window
from leafpeek.platform import Platform
from leafpeek.platform.base import CaptureReason, CaptureResult, FrameSource, Permissions, StopRequests, WindowFinder


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)


class FakeGame(WindowFinder, FrameSource, Permissions):
    """`script` is a list of states, used one per grab: "frame", "minimized", "gone" (window closed), or a
    (width, height) tuple meaning a frame at that window size. After the script ends, frames continue."""

    def __init__(self, script=(), permitted=True, present=True, clock=None, seed_of=None):
        self.script = list(script)
        self.permitted = permitted
        self.present = present
        self.clock = clock or FakeClock()
        self.size = (32, 24)
        self.grabs = 0
        self.closed = False
        self.seed_of = seed_of or (lambda grab: grab)  # equal seeds give identical pictures

    def _state(self):
        return self.script[0] if self.script else "frame"

    def find_game_window(self):
        if not self.present or self._state() == "gone":
            if self.script and self._state() == "gone":
                self.script.pop(0)
            return None
        return make_window(*self.size)

    def refresh(self, window):
        if self._state() == "gone":
            self.present = True  # the game is reopened on the next search
            return None
        if isinstance(self._state(), tuple):
            self.size = self._state()
        return make_window(*self.size)

    def grab(self, window, timeout):
        self.grabs += 1
        state = self.script.pop(0) if self.script else "frame"
        if state == "minimized":
            return CaptureResult.failed(CaptureReason.MINIMIZED)
        if isinstance(state, tuple):
            self.size = state
        return CaptureResult.of(make_frame(seed=self.seed_of(self.grabs), width=self.size[0], height=self.size[1], at=self.clock()))

    def close(self):
        self.closed = True

    def missing(self):
        return None if self.permitted else "allow Screen Recording for the test terminal"


def fake_platform(game: FakeGame) -> Platform:
    return Platform(windows=game, frames=game, permissions=game)


class FakeStopRequests(StopRequests):
    """The system's stop requests, kept from the test process: what was asked is recorded, and `ask()` plays a request (Ctrl+C,
    SIGTERM, another program asking). A test that runs `leafpeek run`'s `play()` uses it, so that the real handlers, and `ignore()`,
    never reach pytest's own process."""

    def __init__(self):
        self.calls, self.handler = [], None

    def handle(self, handler):
        self.calls.append("handle")
        self.handler = handler

    def ignore(self):
        self.calls.append("ignore")
        self.handler = None

    def ask(self):
        if self.handler is not None:
            self.handler()


# The game's pointer hand, as tests paste it over pictures (fixtures/pointer-hand.png, see-through where the real hand is white).
POINTER_HAND = cv2.imread(str(Path(__file__).parent / "fixtures" / "pointer-hand.png"), cv2.IMREAD_UNCHANGED)


def white_pointer_hand():
    """The test hand with its see-through inside filled white, as the real hand is: in each row, every see-through pixel
    between the row's first and last solid pixel. The colours, and where the hand is."""
    shown = POINTER_HAND[..., 3] > 0
    colours, filled = POINTER_HAND[..., :3].copy(), shown.copy()
    for row in range(POINTER_HAND.shape[0]):
        solid = np.flatnonzero(shown[row])
        if len(solid):
            gap = np.zeros(POINTER_HAND.shape[1], bool)
            gap[solid[0]:solid[-1] + 1] = True
            gap &= ~shown[row]
            colours[row, gap] = 255
            filled[row, gap] = True
    return colours, filled


def pasted(canvas, colours, where, top, left):
    """`canvas` with these colours over it where `where` says, their top left at (top, left); parts outside are cut off."""
    out = canvas.copy()
    height, width = where.shape
    y0, x0 = max(top, 0), max(left, 0)
    y1, x1 = min(top + height, canvas.shape[0]), min(left + width, canvas.shape[1])
    if y0 >= y1 or x0 >= x1:
        return out
    mask = where[y0 - top:y1 - top, x0 - left:x1 - left]
    out[y0:y1, x0:x1][mask] = colours[y0 - top:y1 - top, x0 - left:x1 - left][mask]
    return out
