"""The replay source: a recording played back through the platform interfaces (design section 14.2).

As a WindowFinder and FrameSource it hands back the recording's frames and capture failures in their recorded
order, so anything that reads frames can run on a recording without the game. Frames stored as positioned crops
are rebuilt at the recorded drawing size, with everything outside the crops left black.
"""

from __future__ import annotations

import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from leafpeek.frames import recording
from leafpeek.platform.base import (
    CaptureReason, CaptureResult, Frame, FrameSource, GameWindow, Rect, Size, WindowFinder,
)


def window_of(entry: dict[str, Any], owner: str = "", title: str = "") -> GameWindow:
    g, d = entry["geometry"], entry["drawing"]
    return GameWindow(id=entry["window"], owner=owner, title=title,
                      screen=Rect(g["x"], g["y"], g["width"], g["height"]), drawing=Size(d["width"], d["height"]))


def load_pixels(path: Path, entry: dict[str, Any]) -> np.ndarray:
    """A frame entry's pixels, blue-green-red."""
    if "file" in entry:
        pixels = cv2.imread(str(path / entry["file"]), cv2.IMREAD_COLOR)
        if pixels is None:
            raise recording.RecordingError(f"{path / entry['file']} could not be read")
        return pixels
    d = entry["drawing"]
    pixels = np.zeros((d["height"], d["width"], 3), dtype=np.uint8)
    for crop in entry.get("crops", []):
        part = cv2.imread(str(path / crop["file"]), cv2.IMREAD_COLOR)
        if part is None:
            raise recording.RecordingError(f"{path / crop['file']} could not be read")
        h, w = part.shape[:2]
        pixels[crop["y"]:crop["y"] + h, crop["x"]:crop["x"] + w] = part
    return pixels


class Replay(WindowFinder, FrameSource):
    def __init__(self, path: Path, paced: bool = False) -> None:
        self.path = Path(path)
        self.paced = paced
        self._entries = [e for e in recording.read_entries(self.path) if e["type"] != "header"]
        self._next = 0
        self._window: GameWindow | None = None
        self._lost = False
        self._started: float | None = None

    def entries(self) -> Iterator[dict[str, Any]]:
        """Every entry, header first, exactly as the recording holds them."""
        return recording.read_entries(self.path)

    def _advance_window_events(self) -> None:
        while self._next < len(self._entries) and self._entries[self._next]["type"] in ("window_found", "window_lost", "note", "step", "step_end"):
            entry = self._entries[self._next]
            if entry["type"] == "window_found":
                self._window, self._lost = window_of(entry), False
            elif entry["type"] == "window_lost":
                self._lost = True
            self._next += 1

    def find_game_window(self) -> GameWindow | None:
        self._advance_window_events()
        if self._window is None and self._next < len(self._entries) and self._entries[self._next]["type"] == "frame":
            self._window = window_of(self._entries[self._next])
        return None if self._lost else self._window

    def refresh(self, window: GameWindow) -> GameWindow | None:
        self._advance_window_events()
        return None if self._lost else self._window

    def _wait_for(self, t: float) -> None:
        if not self.paced:
            return
        if self._started is None:
            self._started = time.monotonic() - t
        delay = self._started + t - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        self._advance_window_events()
        if self._next >= len(self._entries) or self._lost:
            return CaptureResult.failed(CaptureReason.WINDOW_GONE, "end of the recording" if not self._lost else "")
        entry = self._entries[self._next]
        self._next += 1
        self._wait_for(entry["t"])
        if entry["type"] == "capture_failure":
            return CaptureResult.failed(CaptureReason(entry["reason"]), entry.get("detail", ""))
        frame_window = window_of(entry, window.owner, window.title)
        return CaptureResult.of(Frame(pixels=load_pixels(self.path, entry), time=entry["t"], window=frame_window))
