"""The interfaces between LeafPeek's core and the operating system (design section 5).

Two kinds of position exist (design section 5.1). Screen positions are in the operating system's own units
(points on Mac) and are used only to find and follow the window. Frame positions are pixels inside a frame,
counted from the top-left corner of the game's drawing area. Everything above this layer uses frame positions.
"""

from __future__ import annotations

import enum
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class Size:
    width: int
    height: int


@dataclass(frozen=True)
class Rect:
    """A rectangle in screen position (x, y may be negative on a second monitor)."""

    x: float
    y: float
    width: float
    height: float


@dataclass(frozen=True)
class GameWindow:
    """The game's window as found at one moment.

    `screen` is the drawing area (title bar and border excluded) in screen position; `drawing` is the size in
    pixels at which the game draws, which is the size every frame is captured at.
    """

    id: int
    owner: str
    title: str
    screen: Rect
    drawing: Size


@dataclass(frozen=True)
class Frame:
    """One picture of the game's drawing area: blue-green-red, 8 bits per channel, read-only.

    It keeps its own copy of the window's geometry from the moment it was taken, so a frame taken during a resize
    is never read with the wrong size.
    """

    pixels: np.ndarray
    time: float
    window: GameWindow

    def __post_init__(self) -> None:
        expected = (self.window.drawing.height, self.window.drawing.width, 3)
        if self.pixels.shape != expected or self.pixels.dtype != np.uint8:
            raise ValueError(
                f"frame pixels are {self.pixels.shape} {self.pixels.dtype}, but the drawing size needs {expected} uint8"
            )
        self.pixels.flags.writeable = False


class CaptureReason(enum.Enum):
    """Why there is no frame (design section 5.2)."""

    WINDOW_GONE = "window_gone"
    MINIMIZED = "minimized"
    OFF_SCREEN = "off_screen"
    PERMISSION_MISSING = "permission_missing"
    TIMED_OUT = "timed_out"
    FAILED = "failed"
    STREAM_LOST = "stream_lost"  # recorded by an engine for a frame stream; local capture never gives it


@dataclass(frozen=True)
class CaptureResult:
    """Either a frame, or a reason there is none (with the operating system's message, if any)."""

    frame: Frame | None = None
    reason: CaptureReason | None = None
    detail: str = ""

    def __post_init__(self) -> None:
        if (self.frame is None) == (self.reason is None):
            raise ValueError("a capture result holds exactly one of a frame or a reason")

    @classmethod
    def of(cls, frame: Frame) -> CaptureResult:
        return cls(frame=frame)

    @classmethod
    def failed(cls, reason: CaptureReason, detail: str = "") -> CaptureResult:
        return cls(reason=reason, detail=detail)


class WindowFinder(ABC):
    """Finds the game's window and follows it. Both methods may raise OSError when the system will not measure windows as
    the finder needs (on Windows, when it refuses the thread's display-scaling setting, so sizes would come in other units);
    nothing is then guessed."""

    @abstractmethod
    def find_game_window(self) -> GameWindow | None:
        """The game's window, or None if there is none."""

    @abstractmethod
    def refresh(self, window: GameWindow) -> GameWindow | None:
        """The same window's current geometry, or None if it is gone."""

    def backing_scale(self, window: GameWindow) -> float | None:
        """Pixels per screen unit on the screen showing the window (2 on a Retina screen), or None if unknown."""
        return None


class FrameSource(ABC):
    sees_through_other_windows: bool = True

    @abstractmethod
    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        """One picture of the window's drawing area, or the reason there is none."""

    def close(self) -> None:
        """Release resources; must return within a second, even while a grab is waiting."""


class Permissions(ABC):
    @abstractmethod
    def missing(self) -> str | None:
        """A plain explanation of what the user must allow, or None if nothing is missing."""

    def request(self) -> None:
        """Show the operating system's own permission prompt, if it has one."""


class Canvas(ABC):
    """A see-through window over the game. It lets clicks through, except clicks on `Button` and `Dialog` shapes, and never takes the
    keyboard, so keys always go to the game. It draws a `Dialog` and its contents above every other shape, buttons included: the
    dialog's background first, then its boxes, lines and texts, then its buttons; every click, drag and wheel turn inside a dialog's
    rectangle is taken and goes neither to the game nor to a button beneath it. A `Button` with a `detail` has its `text` at its left
    and the `detail` at its right. Used on the main thread only."""

    @abstractmethod
    def show(self, window: GameWindow, shapes: Iterable[Any]) -> None:
        """Places itself over the game's drawing area and shows `leafpeek.overlay` shapes; hides when the game is not on screen."""

    @abstractmethod
    def hide(self) -> None: ...

    @abstractmethod
    def wait(self, seconds: float) -> None:
        """Waits while the operating system draws."""

    @abstractmethod
    def close(self) -> None: ...
