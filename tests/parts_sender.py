"""A small sender of pictures in parts, as the kit in a player's browser will be (work item 2026-12-20-server-part-6a-sending-less-the-python,
the spec's sections 2 and 12), for the tests of `leafpeek.frames.parts` and of the engine."""

from __future__ import annotations

import json
import struct
import threading
import zlib
from collections.abc import Mapping

import cv2
import numpy as np

from leafpeek.engine.inputs import PushInput
from leafpeek.engine.loop import Engine
from leafpeek.frames.parts import Head, Held
from leafpeek.helpers import BUILT_IN
from parts_pictures import places_of

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(kind: bytes, data: bytes, wrong: int = 0) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) ^ wrong)


def header(width: int, height: int, depth: int = 8, colour: int = 2, interlaced: int = 0) -> bytes:
    return chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, depth, colour, 0, 0, interlaced))


def png_of(pixels: np.ndarray, alpha: bool = False) -> bytes:
    """As Chrome writes one with `alpha`: four channels, every pixel opaque."""
    if alpha:
        pixels = np.dstack([pixels, np.full(pixels.shape[:2], 255, np.uint8)])
    return cv2.imencode(".png", pixels)[1].tobytes()


def full_size(png: bytes, picture: int = 1) -> bytes:
    """The content of a `P` for a process that was started with `--less`."""
    return message({"picture": picture}, png)


def message(head: Mapping | bytes, png: bytes, strip: bytes = b"") -> bytes:
    """The content of an `H`, or of another message with a head."""
    head = head if isinstance(head, bytes) else json.dumps(head).encode()
    return struct.pack(">I", len(head)) + head + png + strip


def halve(full: np.ndarray, start: tuple[int, int] | None, exact: bool = False) -> np.ndarray:
    """The picture with its interface at normal size, as the spec's section 12 words it for the kit."""
    if start is None:
        return full
    down, across = start
    height, width = (full.shape[0] - down) // 2 * 2, (full.shape[1] - across) // 2 * 2
    part = full[down:down + height, across:across + width].astype(np.uint16)
    a, b, c, d = part[::2, ::2], part[::2, 1::2], part[1::2, ::2], part[1::2, 1::2]
    return (a if exact else (a + b + c + d + 2) >> 2).astype(np.uint8)


def strip_of(full: np.ndarray) -> np.ndarray:
    """The check strip: the true pixels of the lowest 128 rows and the middle 1,584 columns."""
    height, width = full.shape[:2]
    left = max(0, (width - 1584) // 2)
    return full[max(0, height - 128):, left:left + 1584]


class Sender:
    """Holds what it last sent, and makes the next message from the next picture (at its interface's size). `again`: it is the picture of the last
    message once more, so its number stays the same."""

    def __init__(self, held: np.ndarray | None = None, start: tuple[int, int] | None = None, exact: bool = False, alpha: bool = False) -> None:
        self.held, self.start, self.exact, self.alpha = held, start, exact, alpha
        self.picture = 0  # the number of the picture in the last message

    def full(self, pixels: np.ndarray, again: bool = False) -> bytes:
        """A `P`."""
        self.held, self.start, self.exact = pixels, None, False
        self.picture += not again
        return full_size(png_of(pixels), self.picture)

    def repeat(self) -> bytes:
        """An `R`."""
        return message({"picture": self.picture}, b"")

    def head(self, on: int | None, places: int | None = None, strip: int = 0) -> dict:
        return {"picture": self.picture, "on": on, "start": None if self.start is None else list(self.start), "exact": self.exact, "places": places, "strip": strip}

    def first(self, pixels: np.ndarray, strip: bytes = b"", again: bool = False) -> bytes:
        """A first whole: it builds on nothing."""
        self.held = pixels
        self.picture += not again
        return message(self.head(None, strip=len(strip)), png_of(pixels, self.alpha), strip)

    def next(self, pixels: np.ndarray, places: Mapping | None = None, number: int = 1, strip: bytes = b"", again: bool = False) -> bytes:
        """A whole, or with `places` a part: the difference, zero outside them, and what is held changes only there."""
        on = zlib.crc32(self.held.tobytes())
        difference = pixels - self.held  # modulo 256
        if places is not None:
            inside = np.zeros(pixels.shape[:2], bool)
            for left, top, width, height in places.values():
                inside[top:top + height, left:left + width] = True
            difference[~inside] = 0
        self.held = self.held + difference
        self.picture += not again
        return message(self.head(on, None if places is None else number, len(strip)), png_of(difference, self.alpha), strip)


class Reads:
    """An engine that is shown pictures half a second apart, each handed over as a `P`, a whole or a part, as the host process will do it.
    A part's places are those of the panels the engine found so far. Nothing runs in the background."""

    def __init__(self, browser: bool = False, **engine) -> None:
        self.now = 100.0
        self.frames = PushInput(clock=lambda: self.now)
        self.engine = Engine(self.frames, helpers=BUILT_IN, browser=browser, **engine)
        self.held, self.sender, self.stopped = Held(), Sender(), threading.Event()
        self.events, self.new = [], []  # all, and those of the last picture
        self.sent = None  # the pixels last handed over, with how they were made
        self.size = (0, 0)  # of the pictures

    def hand_over(self, full: np.ndarray, way: str, places: Mapping | None = None) -> None:
        """Hands a picture over; `places` for a part are those of `named` when none are given."""
        if way == "P":
            taken = self.frames.submit(full)
            self.held.full(taken)
            self.sender.held, self.sender.start, self.sender.exact = taken, None, False
            self.sent, self.size = (taken, None), (full.shape[1], full.shape[0])
            return
        area = self.engine.state.areas().get("level_badge")
        if area is not None:
            self.sender.start, self.sender.exact = (area.down, area.across) if area.scale == 2 else None, area.exact
        small = halve(full, self.sender.start, self.sender.exact)
        if way == "part" and places is None:
            places = self.named()
        first = self.sender.held.shape != small.shape  # after a `P` of a doubled interface
        assert way == "whole" or not first
        content = self.sender.first(small) if first else self.sender.next(small, places if way == "part" else None)
        head, png, _ = Head.read(content)
        pixels, made = self.held.take(head, png, places if way == "part" else None, 1 if self.sender.start is None else 2)
        self.sent = self.frames.submit(pixels, parts=made), made

    def named(self) -> dict[str, tuple[int, int, int, int]]:
        """The places of the panels now known."""
        areas, scale = self.engine.state.areas(), 1 if self.sender.start is None else 2
        down, across = self.sender.start or (0, 0)
        return places_of(areas, ((self.size[0] - across) // scale, (self.size[1] - down) // scale))

    def read(self):
        """The engine reads the next picture that waits; its observation."""
        seen = self.frames.next(self.stopped)
        self.new = self.engine.process(seen)
        self.events += self.new
        return seen

    def show(self, full: np.ndarray, way: str, places: Mapping | None = None):
        self.now += 0.5
        self.hand_over(full, way, places)
        return self.read()

    def again(self):
        """The picture last handed over, once more, as for the message `R`."""
        self.now += 0.5
        self.frames.submit(self.sent[0], again=True, parts=self.sent[1])
        return self.read()

    def value(self, name: str):
        found = self.engine.state.snapshot().get(name)
        return found and (found.value, found.read_at, found.visible)
