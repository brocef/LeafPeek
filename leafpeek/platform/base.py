"""The interfaces between LeafPeek's core and the operating system (design section 5).

Two kinds of position exist (design section 5.1). Screen positions are in the operating system's own units
(points on Mac) and are used only to find and follow the window. Frame positions are pixels inside a frame,
counted from the top-left corner of the game's drawing area. Everything above this layer uses frame positions.
"""

from __future__ import annotations

import enum
import signal
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import IO, Any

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
    pixels at which the game draws, which is the size every frame is captured at. `frame` is the whole window with its
    title bar, in screen position, which is what a browser pictures; None when the system does not say.
    """

    id: int
    owner: str
    title: str
    screen: Rect
    drawing: Size
    frame: Rect | None = None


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


def canvas_scale(window: GameWindow) -> float:
    """A canvas's screen units per pixel of the game's picture: the drawing area's width over the picture's (1 when the picture's
    is 0). The one scale both canvases draw at, and `Overlay.measure` measures at."""
    return window.screen.width / window.drawing.width if window.drawing.width else 1.0


class Canvas(ABC):
    """A see-through window over the game. It lets clicks through, except clicks on `Button` and `Dialog` shapes, and never takes the
    keyboard, so keys always go to the game. It draws a `Dialog` and its contents above every other shape, buttons included: the
    dialog's background first, then its boxes, lines and texts, then its buttons; every click, drag and wheel turn inside a dialog's
    rectangle is taken and goes neither to the game nor to a button beneath it. A `Button` with a `detail` has its `text` at its left
    and the `detail` at its right. Used on the main thread only.

    Besides boxes, lines and texts it draws `RoundedBox` surfaces, `Dot`s and rings, thicker, dashed and see-through boxes and
    lines, and text in either face at a chosen weight, with or without a backing. A `Button` with `drawn` shapes shows those, cut to
    its rectangle, in place of its own look, and still takes the mouse in its whole rectangle; a `Dialog` that is not `framed` has
    no background or border of its own. Sizes are in pixels of the game's picture; the canvas applies only its own screen scale
    (docs/look.md, "Units").

    A `ScrollArea` draws nothing. Every click and drag inside it that is not on a button is taken and does nothing; buttons inside
    it lie above it and work as elsewhere; a wheel turn the system gives the overlay inside it is handed to it.

    On Windows, wheel turns go to the window with the keyboard focus, so a dialog does not take them; the controls window hands
    a wheel turn it is given inside a scroll area to that area, and drops any other."""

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

    def measure(self, text: str, size: float, face: str, weight: int, scale: float) -> float:
        """The width this canvas draws `text` at, in pixels of the game's picture, with the font of `size` such pixels in `face`
        ("system" or "mono") at the CSS `weight`, `scale` screen units per such pixel."""
        raise NotImplementedError("this canvas does not measure text")

    def pointer(self) -> tuple[float, float] | None:
        """Where the mouse pointer is on the screen, in the same units and from the same corner as `GameWindow.screen`, or None
        when it is not known. It only reads the pointer's place: nothing is sent, no window is changed, and the pointer is never
        moved (design section 2). None by default, for a canvas that does not read it."""
        return None


# Opening a place for the player (design section 5). Needs no capture package: `leafpeek overlay` and the tests use it without one.


@dataclass(frozen=True)
class Started:
    """A program an `Opener` started for the player. `checked`: whether an exit code other than 0 means it failed (Explorer's
    is 1 even when it worked)."""

    process: Any
    checked: bool


class Opener(ABC):
    """Opens a place on this computer with the player's own programs: a file shown in the file browser ("show"), a "folder", a
    file in a text editor ("edit"), or an address in the browser ("web")."""

    @abstractmethod
    def open(self, kind: str, where: str, start: Callable[[Sequence[str] | str], Any]) -> Started | None:
        """Starts the program for the place with `start` (the caller's one way of starting programs) and returns it to wait for,
        or returns None when the system opened the place itself and there is nothing to wait for. Raises OSError when the system
        could not open the place. Whatever `start` raises passes through."""


# Programs LeafPeek starts, and stopping LeafPeek (design section 5). These need no capture package: host-process starts plugins
# on a computer with no game at all.


class Child(ABC):
    """A program LeafPeek started, with every program it starts (its process group on POSIX, its job object on Windows).

    Every caller ends it in the same order on every system: `end_all()`, then `wait(...)`. A caller that waits for it to end by
    itself first asks `running()`, which never reaps it (collects its exit code)."""

    pid: int
    stdin: IO[bytes] | None  # the pipes asked for, always binary; a caller that wants text wraps them itself
    stdout: IO[bytes] | None
    stderr: IO[bytes] | None

    @property
    @abstractmethod
    def returncode(self) -> int | None:
        """Its exit code, once `wait` has reaped it."""

    @abstractmethod
    def running(self) -> bool:
        """Whether the program itself still runs. Never reaps it."""

    @abstractmethod
    def wait(self, timeout: float) -> int | None:
        """Reaps it and gives its exit code, or None if it still runs after `timeout` seconds. There is no default: nothing in
        LeafPeek waits for a program without a limit."""

    @abstractmethod
    def end_all(self) -> bool:
        """Ends every program still in its group, itself too if it still runs. Safe to repeat. False only when the group could
        not be ended: on POSIX, when something other than LeafPeek reaped the program, so its group's number may be another's; on
        Windows, when Windows refused to end the job (TerminateJobObject failed; the job is still closed, which ends its programs
        once nothing else holds it)."""

    @abstractmethod
    def ask_to_stop(self) -> None:
        """The system's polite request to stop (SIGTERM on POSIX, Ctrl+Break on Windows). Only for a child started with
        `stoppable=True`; on any other it raises ValueError, on every system."""


DETACHED = "LeafPeek does not end a program it started for the player"


class Detached:
    """Put before a system's `Child` class: a program started with `detached=True`, which LeafPeek never ends or asks to stop."""

    def end_all(self) -> bool:
        raise ValueError(DETACHED)

    def ask_to_stop(self) -> None:
        raise ValueError(DETACHED)


class Processes(ABC):
    @abstractmethod
    def start(self, command: Sequence[str] | str, *, cwd: str | None = None, env: Mapping[str, str] | None = None,
              stdin: int | IO | None = None, stdout: int | IO | None = None, stderr: int | IO | None = None,
              stoppable: bool = False, detached: bool = False) -> Child:
        """Starts a program in a group of its own, which ends with `end_all()`. The pipes are as `subprocess.Popen` takes them,
        and binary. `stoppable`: it can be sent `ask_to_stop()`; on Windows it then shares LeafPeek's console, so that it can be
        sent Ctrl+Break, while a program that is not stoppable never gets the console's Ctrl+C or Ctrl+Break. Raises OSError when
        the program cannot be started or put in its group.

        `detached`: a program LeafPeek starts for the player (an editor, the file browser) and never ends. It is in no group of
        LeafPeek's, outlives LeafPeek, and gets no Ctrl+C or Ctrl+Break from LeafPeek's console; on Windows it shows its own
        windows. Its `end_all()` and `ask_to_stop()` raise ValueError. With `stoppable` too, ValueError.

        `command` as one string is the command line as written, for a program that reads its own (Explorer's
        `/select,"<path>"`): only on Windows; elsewhere ValueError."""


class StopRequests(ABC):
    """Every way this system asks this program to stop: SIGINT and SIGTERM on POSIX; Ctrl+C and Ctrl+Break on Windows."""

    @abstractmethod
    def handle(self, handler: Callable[[], None]) -> None:
        """From now on each request calls `handler`. Only on the main thread, where Python runs such handlers, between its
        operations: a main thread that blocks in a system call for long does not run them until it returns. `handler` runs in
        the middle of whatever the main thread was doing, so it must take no lock, not even an Event's (`Event.set` takes
        the lock `Event.wait` may hold at that moment): it sets a plain flag, which the waiting loop reads at each step.

        Only the first request calls `handler`: it also puts back the system's default handling, so a second request ends
        the program at once, as it would have without `handle` (a program that hangs while stopping can still be ended from
        its console)."""

    @abstractmethod
    def ignore(self) -> None:
        """From now on they are ignored."""


def handle_once(numbers: Sequence[int], handler: Callable[[], None]) -> None:
    """For `StopRequests.handle`: the first of these signals puts back the system's default for all of them, then calls
    `handler`."""

    def first(*_: object) -> None:
        for number in numbers:
            signal.signal(number, signal.SIG_DFL)
        handler()

    for number in numbers:
        signal.signal(number, first)
