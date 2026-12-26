"""Where an engine's pictures come from: the running game, or a recording (design sections 6.1 and 12.2)."""

from __future__ import annotations

import queue
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import cv2
import numpy as np

from leafpeek.frames import data, recording, replay
from leafpeek.frames.parts import Parts
from leafpeek.platform import Platform, here
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size

RATE = 4  # pictures per second, unless the player chose (the setting `pictures_per_second`)
BROWSER_RATE = 2  # the same, where a page in a browser takes the pictures and reads them there
CHANNEL_RATE = 8  # at least so many while "Select a world/channel" is shown: a double click can leave its ring in sight for less than a quarter of a second
SEARCH = 2.0  # seconds between searches for the game window
MOST_WAITING = 4  # pictures that were handed over
LOST = 3.0  # seconds without one
LARGEST = 16_000_000  # pixels in one of them; a small file can hold a huge picture


def decode_png(picture: bytes) -> np.ndarray | None:
    """The blue-green-red pixels of a PNG, or None when it cannot be read. Raises ValueError for what is not a PNG or is too large to unpack."""
    if not picture.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("a picture must be a PNG; others blur the game's letters")
    width, height = (int.from_bytes(picture[i:i + 4], "big") for i in (16, 20))
    if width * height > LARGEST:  # before unpacking it
        raise ValueError(f"a picture of {width} x {height} is too large")
    return cv2.imdecode(np.frombuffer(picture, np.uint8), cv2.IMREAD_COLOR)


def system_of(browser: Any) -> str | None:
    """The system the sharing browser runs on, "mac" or "windows", from what the page tells (`browser`: "Google Chrome 159 on Win32",
    ending with " on " and the browser's `navigator.platform`); None for any other system, or a text that is missing or cut."""
    if not isinstance(browser, str) or " on " not in browser:
        return None
    named = browser.rsplit(" on ", 1)[1]
    return "windows" if named.startswith("Win") else "mac" if named.startswith("Mac") else None


@dataclass(frozen=True)
class Observation:
    """One picture of the game, or the reason there is none."""

    time: float
    window: GameWindow | None
    pixels: np.ndarray | None
    reason: CaptureReason | None
    again: bool = False  # the same picture as the last one, sent again by its sender: no new look at the game (design 7.2)
    parts: Parts | None = None  # how the picture was made, when it was sent as differences (design 5.5); None for one sent as it is
    # What the browser shared when the picture came, in its own word: "window", "monitor" (a whole screen) or "browser" (a tab). None when it said
    # nothing, or the picture comes from no browser. The view's `share` tells displays (docs/displays.md).
    surface: str | None = None


class Stopped(Protocol):
    def wait(self, seconds: float) -> bool: ...


class FrameInput(ABC):
    # The computer the pictures come from, "mac" or "windows", or None when this input cannot tell (pushed pictures, until their program says so). The
    # Development plugin shows only the collection tasks for it (docs/recordings.md, "Collection tasks"), and the engine reads
    # them with that computer's letters (design section 9).
    pictures_from: str | None = None
    # How many pictures a second this input takes itself while the player chose nothing, or None when something else sets the pace: a
    # program that hands pictures over, or a recording. Only with a number does a host have the setting `pictures_per_second`.
    usual_rate: int | None = None

    def set_rate(self, rate: float) -> None:
        """The most pictures a second from now on, but for `hurry`; from any thread. Nothing, for an input whose pace is not its own."""

    def hurry(self, rate: float | None) -> None:
        """At least so many pictures a second for a while, or None when that is over; from any thread. The engine asks for it while the player chooses a
        channel. It never slows an input down, and the number of `set_rate` stays as it is and holds again afterwards. Nothing, for an input whose
        pace is not its own."""

    def open(self) -> None:
        """Called once, before the first observation. Raises an error that explains what is missing."""

    def now(self) -> float:
        """The time now on the clock of its observations' times, so that a picture's age can be told (the monotonic clock unless
        the input says otherwise)."""
        return time.monotonic()

    @abstractmethod
    def next(self, stopped: Stopped) -> Observation | None:
        """The next observation, or None at the end. Waits with `stopped.wait()`, so that stopping the engine ends the wait."""

    def close(self) -> None:
        pass


class LocalCapture(FrameInput):
    """The game running on this computer."""

    def __init__(self, platform: Platform | None = None, rate: float | None = None, clock: Callable[[], float] = time.monotonic) -> None:
        """`rate`: pictures a second, for a program that decides this itself; without it, `RATE` until `set_rate`, which a host calls
        with the player's choice."""
        self._platform, self._interval, self._clock = platform, 1 / (RATE if rate is None else rate), clock
        self.usual_rate = RATE if rate is None else None
        self._hurried: float | None = None  # the longest wait between two pictures for now, beside the player's own `_interval`; None for no other
        self._window: GameWindow | None = None
        self._looked: float | None = None  # when the last picture was asked for
        self._wait = 0.0  # from then until the next one, unless it is hurried

    @property
    def pictures_from(self) -> str | None:
        return here()  # the game is captured on this computer

    def set_rate(self, rate: float) -> None:
        """Holds from the next picture on, so a slower pace before it can delay it by at most that pace's own wait. A picture is taken only
        when the engine asks for one: an engine that cannot keep up gets fewer, each new, and none waits."""
        self._interval = 1 / rate

    def hurry(self, rate: float | None) -> None:
        """Holds for the very next picture, as its end does: that one is due by what the last one showed. A faster pace of the player's own stays, and
        the search for a window that is gone is never hurried."""
        self._hurried = None if rate is None else 1 / rate

    def now(self) -> float:
        return self._clock()

    def open(self) -> None:
        if self._platform is None:
            from leafpeek import platform

            self._platform = platform.current()
        missing = self._platform.permissions.missing()
        if missing:
            raise PermissionError(missing)

    def next(self, stopped: Stopped) -> Observation | None:
        if self._looked is not None:
            hurried = self._hurried  # once: another thread can change it
            wait = self._wait if hurried is None or self._window is None else min(self._wait, hurried)
            if stopped.wait(max(0.0, self._looked + wait - self._clock())):
                return None
        started = self._clock()
        windows = self._platform.windows
        self._window = windows.refresh(self._window) if self._window else windows.find_game_window()
        if self._window is None:
            self._looked, self._wait = started, SEARCH
            return Observation(started, None, None, CaptureReason.WINDOW_GONE)
        self._looked, self._wait = started, self._interval
        result = self._platform.frames.grab(self._window, 1.0)
        if result.frame is None:
            return Observation(started, self._window, None, result.reason)
        return Observation(started, result.frame.window, result.frame.pixels, None)

    def close(self) -> None:
        if self._platform is not None:
            self._platform.frames.close()


class Replay(FrameInput):
    """A recording, by name or path: as fast as it can be read, or `paced` as it was recorded."""

    def __init__(self, name: str | Path, paced: bool = False) -> None:
        self._path, self._paced = data.recording_path(str(name)), paced
        self._entries: Iterator[dict] | None = None
        self._started: float | None = None
        self._from: str | None = None
        self._last = 0.0  # the time of the last observation given: a recording's own clock goes no further than that

    @property
    def pictures_from(self) -> str | None:
        """The computer the recording was made on, from its header's `platform`; None for any other value, or before `open()`."""
        return self._from

    def open(self) -> None:
        header = next(recording.read_entries(self._path), None)  # raises an error when there is no recording
        platform = header.get("platform") if isinstance(header, dict) and header.get("type") == "header" else None
        self._from = platform if platform in ("mac", "windows") else None

    def next(self, stopped: Stopped) -> Observation | None:
        if self._entries is None:
            self._entries = recording.read_entries(self._path)
        for entry in self._entries:
            if entry["type"] not in ("frame", "capture_failure", "window_lost"):
                continue
            if self._paced:
                now = time.monotonic()
                self._started = now - entry["t"] if self._started is None else self._started
                if stopped.wait(max(0.0, self._started + entry["t"] - now)):
                    return None
            self._last = entry["t"]
            if entry["type"] == "frame":
                return Observation(entry["t"], replay.window_of(entry), replay.load_pixels(self._path, entry), None)
            reason = CaptureReason(entry["reason"]) if entry["type"] == "capture_failure" else CaptureReason.WINDOW_GONE
            return Observation(entry["t"], None, None, reason)
        return None

    def now(self) -> float:
        """A recording's times are its own: now is the last one given."""
        return self._last


def _known(computer: Any) -> str | None:
    """The same value, when `pictures_from` may have it; ValueError otherwise."""
    if computer not in ("mac", "windows", None):
        raise ValueError("pictures_from must be 'mac', 'windows' or None")
    return computer


class PushInput(FrameInput):
    """Pictures that a program hands over, for example from a browser that shares the player's screen. They must show the game's window and be lossless.
    A class built on this one may name its computer itself (`pictures_from = "windows"`): its objects start with that name."""

    _from: str | None = None  # the computer named, by the class or by the program
    # What the browser shares now (`Observation.surface`). The program sets it before it hands over the first picture of a share, and each picture
    # keeps the one it came with: those of the share before may still be waiting.
    surface: str | None = None

    def __init_subclass__(cls, **others: Any) -> None:
        """A name the class gives would replace the property, and its check with it: keep the name, and put the property back."""
        super().__init_subclass__(**others)
        named = cls.pictures_from
        if not isinstance(named, property):
            cls._from = _known(named)
            cls.pictures_from = PushInput.pictures_from

    def __init__(self, clock: Callable[[], float] = time.monotonic, most_waiting: int = MOST_WAITING,
                 pictures_from: str | None = None) -> None:
        """`most_waiting`: how many pictures may wait for the engine; with 1, a newer picture replaces the one that waits, so an
        engine slower than the pictures always reads the newest. `pictures_from`: the computer they come from (see the property);
        None leaves the one the class names, if it names one."""
        if pictures_from is not None:
            self.pictures_from = pictures_from
        self._clock = clock
        self._waiting: queue.Queue[tuple[float, np.ndarray, int, Parts | None, str | None]] = queue.Queue(most_waiting)
        # Which picture each one shows: its own number, or for one sent again the number of the picture it repeats. A picture
        # sent again is no new look only when the engine took that very picture (`next`); one that replaced or overtook it
        # before the engine read it is new to the engine.
        self._shown = 0  # what the last picture that was unpacked shows; one that was refused changes nothing
        self._unpacking: dict[int, int] = {}  # by its number, what each newer one shows that is still being unpacked; the newest is the last
        self._read = 0  # what the last picture the engine took shows
        self._lock = threading.Lock()
        self._arrived = self._taken = 0  # the numbers of the last picture that arrived, and of the last one that was unpacked in time
        self._last: float | None = None  # when the last one arrived, or its absence was told
        self._window: GameWindow | None = None

    @property
    def pictures_from(self) -> str | None:
        """The computer the pictures come from, "mac" or "windows", or None when the program does not know. It can be changed at any time,
        from any thread: set it before the first picture from there is handed over. ValueError for any other value, which changes nothing."""
        return self._from

    @pictures_from.setter
    def pictures_from(self, computer: str | None) -> None:
        self._from = _known(computer)

    def now(self) -> float:
        return self._clock()

    def submit(self, picture: bytes | np.ndarray, again: bool = False, parts: Parts | None = None) -> np.ndarray:
        """A PNG, or an array of blue-green-red pixels. From any thread. When the engine is too slow, the oldest are dropped.
        `again`: it is the picture handed over last (one that was refused does not count), sent again because the game's window did not change. It keeps the values
        current but is no second reading of them (`Observation.again`). Returns the pixels it took, read-only, also when a newer
        picture overtook this one: handed over again with `again`, they need no second unpacking. `parts`: how the
        picture was made, when it was sent as differences (`leafpeek.frames.parts.Held`). ValueError for a picture it refuses."""
        with self._lock:
            self._arrived += 1
            number, now, surface = self._arrived, self._clock(), self.surface  # unpacking takes longer for some than for others
            last = next(reversed(self._unpacking.values()), self._shown)
            shown = self._unpacking[number] = last if again and last else number
        try:
            pixels = picture.copy() if isinstance(picture, np.ndarray) else decode_png(picture)
            if pixels is None or pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3 or not 0 < pixels.size <= 3 * LARGEST:
                raise ValueError("this is not a picture that can be read")
        except BaseException:
            with self._lock:
                self._unpacking.pop(number, None)
            raise
        pixels.flags.writeable = False
        with self._lock:
            self._unpacking.pop(number, None)
            if number < self._taken:
                return pixels  # a newer one was faster; an old one after it would look like a change back
            self._taken, self._shown = number, shown
            self._unpacking = {one: what for one, what in self._unpacking.items() if one > number}  # a repeat no longer means an older one
            if self._waiting.full():
                try:
                    self._waiting.get_nowait()
                except queue.Empty:  # the engine took it just now
                    pass
            self._waiting.put_nowait((now, pixels, shown, parts, surface))  # nobody else adds any
        return pixels

    def next(self, stopped: Stopped) -> Observation | None:
        while not stopped.wait(0.0):
            if (seen := self._one(0.1)) is not None:
                return seen
        return None

    def poll(self) -> Observation | None:
        """The next observation without waiting, or None when there is none now: for a program that has no thread to wait on."""
        return self._one(0.0)

    def _one(self, wait: float) -> Observation | None:
        """The picture that waits, or the one that comes within `wait` seconds; else, once pictures stopped, that they did; else None."""
        try:
            at, pixels, shown, parts, surface = self._waiting.get(timeout=wait) if wait else self._waiting.get_nowait()
        except queue.Empty:
            now = self._clock()
            self._last = now if self._last is None else self._last
            if now - self._last >= LOST:
                self._last = now
                return Observation(now, None, None, CaptureReason.STREAM_LOST)
            return None
        self._last = at
        height, width = pixels.shape[:2]
        if self._window is None or (self._window.drawing.width, self._window.drawing.height) != (width, height):
            self._window = GameWindow(0, "", "", Rect(0, 0, width, height), Size(width, height))
        again, self._read = shown == self._read, shown
        return Observation(at, self._window, pixels, None, again, parts, surface)


def observations(source: FrameInput, stopped: Stopped | None = None) -> Iterator[Observation]:
    """Every observation of an input, for programs that do not need an engine."""
    stopped = stopped or threading.Event()
    while (found := source.next(stopped)) is not None:
        yield found
