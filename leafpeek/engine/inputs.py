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
from leafpeek.platform import Platform, here
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size

RATE = 4  # pictures per second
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


class Stopped(Protocol):
    def wait(self, seconds: float) -> bool: ...


class FrameInput(ABC):
    # The computer the pictures come from, "mac" or "windows", or None when this input cannot tell (pushed pictures, until their program says so). The
    # Development plugin shows only the collection tasks for it (docs/recordings.md, "Collection tasks"), and the engine reads
    # them with that computer's letters (design section 9).
    pictures_from: str | None = None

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

    def __init__(self, platform: Platform | None = None, rate: float = RATE, clock: Callable[[], float] = time.monotonic) -> None:
        self._platform, self._interval, self._clock = platform, 1 / rate, clock
        self._window: GameWindow | None = None
        self._due: float | None = None

    @property
    def pictures_from(self) -> str | None:
        return here()  # the game is captured on this computer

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
        if self._due is not None and stopped.wait(max(0.0, self._due - self._clock())):
            return None
        started = self._clock()
        windows = self._platform.windows
        self._window = windows.refresh(self._window) if self._window else windows.find_game_window()
        if self._window is None:
            self._due = started + SEARCH
            return Observation(started, None, None, CaptureReason.WINDOW_GONE)
        self._due = started + self._interval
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
        self._waiting: queue.Queue[tuple[float, np.ndarray, int, int]] = queue.Queue(most_waiting)
        # Which picture each one shows: its own number, or for one sent again the number of the picture it repeats. A picture
        # sent again is no new look only when the engine took that very picture (`next`); one that replaced or overtook it
        # before the engine read it is new to the engine.
        self._shown = 0  # what the last picture handed over shows
        self._read = 0  # what the last picture the engine took shows
        self._lock = threading.Lock()
        self._used = threading.Condition(self._lock)  # told when the engine takes a picture, or the input is closed
        self.used = 0  # the number of the last picture `next` took: a program that hands pictures over can wait for it (`wait_used`)
        self._closed = False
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

    def open(self) -> None:
        with self._lock:
            self._closed = False

    def close(self) -> None:
        """Ends every `wait_used`, now and until the input is opened again."""
        with self._lock:
            self._closed = True
            self._used.notify_all()

    def submit(self, picture: bytes | np.ndarray, again: bool = False) -> np.ndarray:
        """A PNG, or an array of blue-green-red pixels. From any thread. When the engine is too slow, the oldest are dropped.
        `again`: it is the picture handed over last, sent again because the game's window did not change. It keeps the values
        current but is no second reading of them (`Observation.again`). Returns the pixels it took, read-only, also when a newer
        picture overtook this one: handed over again with `again`, they need no second unpacking. ValueError for a picture it refuses."""
        return self._hand_over(picture, again)[0]

    def submit_numbered(self, picture: bytes | np.ndarray, again: bool = False) -> int | None:
        """Hands a picture over as `submit` does, and returns its number, which `used` reaches once the engine takes it
        (`wait_used`), or None when it was not kept, since a newer picture overtook it. ValueError for a picture it refuses."""
        return self._hand_over(picture, again)[1]

    def _hand_over(self, picture: bytes | np.ndarray, again: bool) -> tuple[np.ndarray, int | None]:
        """What `submit` and `submit_numbered` share: the pixels it took, and the picture's number, or None when it was not kept."""
        with self._lock:
            self._arrived += 1
            number, now = self._arrived, self._clock()  # unpacking takes longer for some than for others
            shown = self._shown = self._shown if again and self._shown else number
        pixels = picture.copy() if isinstance(picture, np.ndarray) else decode_png(picture)
        if pixels is None or pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3 or not 0 < pixels.size <= 3 * LARGEST:
            raise ValueError("this is not a picture that can be read")
        pixels.flags.writeable = False
        with self._lock:
            if number < self._taken:
                return pixels, None  # a newer one was faster; an old one after it would look like a change back
            self._taken = number
            if self._waiting.full():
                try:
                    self._waiting.get_nowait()
                except queue.Empty:  # the engine took it just now
                    pass
            self._waiting.put_nowait((now, pixels, shown, number))  # nobody else adds any
        return pixels, number

    def wait_used(self, number: int, seconds: float) -> bool:
        """Waits, without polling, until the engine has taken picture `number` or a later one, the input is closed, or `seconds`
        have passed; whether it was taken. A program that hands over pictures as fast as the engine takes them, and no faster,
        waits for this before it fetches the next (the faster-share item, D4)."""
        end = time.monotonic() + seconds
        with self._used:
            while self.used < number and not self._closed:
                left = end - time.monotonic()
                if left <= 0:
                    break
                self._used.wait(left)
            return self.used >= number

    def next(self, stopped: Stopped) -> Observation | None:
        while not stopped.wait(0.0):
            try:
                at, pixels, shown, number = self._waiting.get(timeout=0.1)
            except queue.Empty:
                now = self._clock()
                self._last = now if self._last is None else self._last
                if now - self._last >= LOST:
                    self._last = now
                    return Observation(now, None, None, CaptureReason.STREAM_LOST)
                continue
            self._last = at
            with self._used:
                self.used = max(self.used, number)
                self._used.notify_all()
            height, width = pixels.shape[:2]
            if self._window is None or (self._window.drawing.width, self._window.drawing.height) != (width, height):
                self._window = GameWindow(0, "", "", Rect(0, 0, width, height), Size(width, height))
            again, self._read = shown == self._read, shown
            return Observation(at, self._window, pixels, None, again)
        return None


def observations(source: FrameInput, stopped: Stopped | None = None) -> Iterator[Observation]:
    """Every observation of an input, for programs that do not need an engine."""
    stopped = stopped or threading.Event()
    while (found := source.next(stopped)) is not None:
        yield found
