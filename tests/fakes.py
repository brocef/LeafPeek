"""A fake platform for testing tools without the game: it plays a script of window states, one per grab."""

from __future__ import annotations

from conftest import make_frame, make_window
from leafpeek.platform import Platform
from leafpeek.platform.base import CaptureReason, CaptureResult, FrameSource, Permissions, WindowFinder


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
