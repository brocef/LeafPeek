"""The capture loop shared by `record` and `collect`: find the window, take pictures at a steady rate, and write
frames, capture failures and window events to a recording.

Each call to `run_once()` is one pass: it follows the window (finding it again if it was lost), takes one
picture or records why there is none, then waits until the next pass is due. If a pass runs late, the next one
starts at once rather than trying to catch up.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform import Platform
from leafpeek.platform.base import CaptureReason, Frame, GameWindow


@dataclass
class LoopStatus:
    window: GameWindow | None = None
    frames: int = 0
    failures: int = 0
    last_reason: CaptureReason | None = None
    last_frame: Frame | None = None
    seen_window: bool = False


class CaptureLoop:
    def __init__(self, platform: Platform, writer: RecordingWriter, rate: float,
                 clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep,
                 on_frame: Callable[[Frame, str], None] | None = None, timeout: float = 1.0) -> None:
        if not 0 < rate <= 10:
            raise ValueError("the capture rate must be above 0 and at most 10 frames per second")
        self.platform = platform
        self.writer = writer
        self.interval = 1.0 / rate
        self.clock = clock
        self.sleep = sleep
        self.on_frame = on_frame
        self.timeout = timeout
        self.status = LoopStatus()
        self._next: float | None = None

    def _failure(self, reason: CaptureReason, detail: str = "") -> None:
        self.writer.capture_failure(reason, detail, at=self.clock())
        self.status.failures += 1
        self.status.last_reason = reason

    def _follow_window(self) -> GameWindow | None:
        s = self.status
        if s.window is not None:
            current = self.platform.windows.refresh(s.window)
            if current is None:
                self.writer.window_lost(s.window, at=self.clock())
                s.window = None
                self._failure(CaptureReason.WINDOW_GONE)
                return None
            s.window = current
            return current
        found = self.platform.windows.find_game_window()
        if found is None:
            if s.seen_window:
                self._failure(CaptureReason.WINDOW_GONE)
            return None
        self.writer.window_found(found, at=self.clock())
        s.window, s.seen_window = found, True
        return found

    def run_once(self) -> None:
        if self._next is None:
            self._next = self.clock()
        window = self._follow_window()
        if window is not None:
            started = self.clock()
            result = self.platform.frames.grab(window, self.timeout)
            took = self.clock() - started
            if result.frame is not None:
                name = self.writer.frame(result.frame, took)
                self.status.frames += 1
                self.status.last_frame = result.frame
                self.status.last_reason = None
                if self.on_frame is not None:
                    self.on_frame(result.frame, name)
            else:
                self._failure(result.reason, result.detail)
        self._next += self.interval
        now = self.clock()
        if self._next < now:
            self._next = now  # running late: start the next pass at once, without catching up
        self.sleep(self._next - now)
