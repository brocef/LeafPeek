"""Pictures of the game sent as differences: what changed since the picture before, in all of it or only in named places (design section
5.5, "Sending less").

A browser on the internet cannot send every picture whole. It sends one whole, and then only differences: for each value of each pixel, new
less old, modulo 256. The picture sent is the interface at its normal size, so one of a doubled interface is halved first. `Held` keeps the
picture they add up to, and gives the engine what it reads: a picture of the full size, black wherever nothing was sent.

What comes in is written by a stranger's browser. Each limit is checked before the work it limits, and whatever comes in is either taken or
`Refused`: no other error may come out of here."""

from __future__ import annotations

import json
import zlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np

LONGEST_HEAD = 1000  # bytes
MOST_CHUNKS = 10_000  # of a PNG; walking more takes long, and a browser writes one for every few kilobytes
LONGEST_SIDE = 1_000_000  # pixels; the decoder takes no more
ROOM = 64 * 1024  # bytes a PNG may have beyond those of its raw pixels
SIGNATURE = b"\x89PNG\r\n\x1a\n"
FILTERS = bytes(range(5))  # how a row of a PNG can say that it was written: its first byte
LARGEST_NUMBER = 2 ** 53 - 1  # of a picture; the largest whole number that JavaScript holds exactly
CHANNELS = {2: 3, 6: 4}  # by a PNG's kind of colour: red, green and blue, without and with how opaque a pixel is

Place = tuple[int, int, int, int]  # left, top, width and height, in pixels of the picture with the interface at its normal size


class Refused(Exception):
    """A message that is not taken, and why."""


@dataclass(frozen=True)
class Parts:
    """How a picture that the engine is given was made: what its sender said of the interface's size, and which places of it were sent."""

    start: tuple[int, int] | None  # the row and column where the 2 x 2 blocks of a doubled interface begin; None at normal size
    exact: bool  # every other pixel was taken, and not each block's average (`ReadArea.exact`)
    places: Mapping[str, Place] | None  # where each named panel is; the rest of the picture is black. None: all of it was sent


def _whole_number(value: Any, least: int, most: float = float("inf")) -> bool:
    return type(value) is int and least <= value <= most  # not true, which Python counts as 1, and not 5.0


def _read_head(content: bytes, keys: tuple[str, ...]) -> tuple[list[Any], bytes]:
    """What a message's head says under these keys, which must be all it has, and the rest of the message. The head is 4 bytes with its length,
    then JSON. The first key is always `picture`: the number its sender gave the picture of the game, the same when that picture is sent again."""
    end = 4 + int.from_bytes(content[:4], "big")
    if not 4 < end <= min(len(content), 4 + LONGEST_HEAD):
        raise Refused(f"its head must have 1 to {LONGEST_HEAD} bytes, within the message")
    try:
        found = json.loads(content[4:end])
    except (ValueError, RecursionError):
        raise Refused("its head is not JSON that can be read") from None
    if not isinstance(found, dict) or found.keys() != set(keys):
        raise Refused(f"its head must have exactly these keys: {', '.join(keys)}")
    if not _whole_number(found["picture"], 0, LARGEST_NUMBER):
        raise Refused(f"its `picture` must be a whole number from 0 to {LARGEST_NUMBER}")
    return [found[key] for key in keys], content[end:]


def numbered(content: bytes) -> tuple[int, bytes]:
    """The number of the picture that a full-size picture's message shows, or that one without a picture means, and what follows its head."""
    (picture,), rest = _read_head(content, ("picture",))
    return picture, rest


@dataclass(frozen=True)
class Head:
    """What a message with a difference says of its picture."""

    picture: int  # the number its sender gave the picture of the game
    on: int | None  # the checksum of the picture it builds on; None for a first whole, which builds on nothing
    start: tuple[int, int] | None  # as in `Parts`
    exact: bool
    places: int | None  # the number under which its places were asked for; None for a whole
    strip: int  # how many bytes at the message's end are the check strip's PNG

    @classmethod
    def read(cls, content: bytes) -> tuple[Head, bytes, bytes]:
        """The head of a message, its PNG and its check strip's (empty for none)."""
        (picture, on, start, exact, places, strip), rest = _read_head(content, tuple(cls.__dataclass_fields__))
        if on is not None and not _whole_number(on, 0, 2 ** 32 - 1):
            raise Refused("its `on` must be a checksum or null")
        if start is not None and not (isinstance(start, list) and len(start) == 2 and all(_whole_number(one, 0, 1) for one in start)):
            raise Refused("its `start` must be two numbers, each 0 or 1, or null")
        if type(exact) is not bool or exact and start != [0, 0]:
            raise Refused("its `exact` must be true or false, and true only with the start [0, 0]")
        if places is not None and (on is None or not _whole_number(places, 1)):
            raise Refused("its `places` must be the number they were asked for with, or null, and null in a first whole")
        if not _whole_number(strip, 0, len(rest)) or strip and (places is not None or start is None):
            raise Refused("its `strip` must be a number of bytes within the message, and 0 in a part and at normal size")
        cut = len(rest) - strip
        return cls(picture, on, None if start is None else (start[0], start[1]), exact, places, strip), rest[:cut], rest[cut:]


def checksum(pixels: np.ndarray) -> int:
    """The CRC-32 of a picture: row by row, each pixel as blue, green and red."""
    return zlib.crc32(np.ascontiguousarray(pixels))


def pixels_of(png: bytes, width: int, height: int) -> np.ndarray:
    """The blue-green-red pixels of a PNG that must have this size. Only its header, its pixel data and its end reach the decoder, and only
    when nothing in them is damaged: libpng writes a line in the program's log for each picture it finds wrong."""
    if not png.startswith(SIGNATURE):
        raise Refused("its picture is not a PNG")
    header = png[8:33]
    size, colour = (int.from_bytes(header[at:at + 4], "big") for at in (8, 12)), CHANNELS.get(header[17] if len(header) > 17 else -1)
    if header[:8] != b"\0\0\0\x0dIHDR" or len(header) < 25 or colour is None or header[16] != 8 or header[18:21] != b"\0\0\0":
        raise Refused("its PNG must have 8 bits for each of three or four channels, and not be interlaced")
    if tuple(size) != (width, height) or not width or not height or max(width, height) > LONGEST_SIDE:
        raise Refused(f"its PNG must have {width} x {height} pixels")
    if len(png) > width * height * colour + ROOM:
        raise Refused("its PNG is longer than its pixels")
    data, at, kind = [], 33, b"IHDR"
    for _ in range(MOST_CHUNKS - 1):
        length, kind = int.from_bytes(png[at:at + 4], "big"), png[at + 4:at + 8]
        after = at + 12 + length
        if after > len(png):
            raise Refused("its PNG is cut off")
        if kind == b"IDAT":
            data.append((at, after))
        elif kind == b"IEND":
            break
        at = after
    if kind != b"IEND":
        raise Refused(f"its PNG has more than {MOST_CHUNKS} chunks")
    if length or after != len(png):
        raise Refused("its PNG goes on after its end")
    if any(zlib.crc32(png[one + 4:other - 4]) != int.from_bytes(png[other - 4:other], "big") for one, other in ((8, 33), *data, (at, after))):
        raise Refused("one of its PNG's checksums is wrong")
    _check_data(png, data, 1 + width * colour, height)
    needed = b"".join([png[:33], *(png[one:other] for one, other in data), png[at:]])
    try:
        pixels = cv2.imdecode(np.frombuffer(needed, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        pixels = None
    if pixels is None or pixels.shape != (height, width, 3):
        raise Refused("its PNG cannot be read")
    return pixels


def _check_data(png: bytes, chunks: list[tuple[int, int]], row: int, rows: int) -> None:
    """Refuses pixel data that does not unpack to exactly these rows of so many bytes, or that something follows, or in which a row's first
    byte names no filter. No more than one byte too many is unpacked."""
    stream, unpacked, needed, whole = zlib.decompressobj(), 0, row * rows, memoryview(png)
    try:
        for start, end in chunks:
            if stream.eof and end - start > 12:
                raise Refused("its PNG has bytes after its pixel data")
            found = stream.decompress(whole[start + 8:end - 4], needed + 1 - unpacked)
            if found[-unpacked % row::row].strip(FILTERS):
                raise Refused("its PNG has a row with a filter that does not exist")
            unpacked += len(found)
            if unpacked > needed:
                break
    except zlib.error:
        raise Refused("its PNG's pixel data cannot be unpacked") from None
    if unpacked != needed or not stream.eof or stream.unused_data:
        raise Refused("its PNG's pixel data does not have the length its size needs")


class Held:
    """The picture that the next difference is added to, and the size of the game's window."""

    def __init__(self) -> None:
        self.size: tuple[int, int] | None = None  # the width and height of the last full-size picture taken
        self.pixels: np.ndarray | None = None  # with the interface at its normal size; None when nothing is held
        self._start: tuple[int, int] | None = None
        self._exact = False

    def full(self, pixels: np.ndarray) -> None:
        """Holds a full-size picture that was taken. `pixels` must not change after this."""
        self.size = (pixels.shape[1], pixels.shape[0])
        self._hold(pixels, None, False)

    def empty(self) -> None:
        """Holds nothing, as after every refusal: only a full-size picture or a first whole is taken next."""
        self.pixels = None

    def _hold(self, pixels: np.ndarray, start: tuple[int, int] | None, exact: bool) -> None:
        pixels.flags.writeable = False
        self.pixels, self._start, self._exact = pixels, start, exact

    def take(self, head: Head, png: bytes, places: Mapping[str, Place] | None, scale: int | None) -> tuple[np.ndarray, Parts]:
        """Adds a message's difference to what is held, and gives the full-size picture for the engine, with how it was made. `places` are
        those asked for with the head's number, inside the picture; None when it has no number or nothing is known under it. `scale` is
        the interface's size in the full-size pictures, 1 or 2; None when it is not known. After a refusal nothing is held."""
        old = self.pixels
        self.empty()  # until this one is taken
        if self.size is None or scale is None:
            raise Refused("there was no full-size picture yet that shows the interface's size")
        if (head.start is None) != (scale == 1):
            raise Refused("its `start` does not fit the size the interface is drawn at")
        if head.on is not None:
            if old is None or head.on != checksum(old):
                raise Refused("it builds on a picture that is not the one held")
            if (head.start, head.exact) != (self._start, self._exact):
                raise Refused("its `start` or `exact` is not that of the picture it builds on")
        if (head.places is None) != (places is None):
            raise Refused("its `places` are not known for pictures of this size")
        (width, height), (down, across) = self.size, head.start or (0, 0)
        difference = pixels_of(png, (width - across) // scale, (height - down) // scale)
        if head.on is None:
            new = shown = difference
        elif places is None:
            new = shown = old + difference  # modulo 256, as the numbers of a picture's kind add up
        else:
            new, shown = old.copy(), np.zeros_like(old)
            for left, top, wide, high in places.values():  # from `old` each time, since places can overlap
                part = np.s_[top:top + high, left:left + wide]
                new[part] = shown[part] = old[part] + difference[part]
        self._hold(new, head.start, head.exact)
        return _full_size(shown, head.start, width, height), Parts(head.start, head.exact, places)


def _full_size(pixels: np.ndarray, start: tuple[int, int] | None, width: int, height: int) -> np.ndarray:
    """The picture with each pixel repeated 2 x 2 from the start, and cut edges like their neighbours; itself at normal size."""
    if start is not None:
        (down, across), high, wide = start, 2 * pixels.shape[0], 2 * pixels.shape[1]
        pixels = cv2.copyMakeBorder(pixels.repeat(2, 0).repeat(2, 1), down, height - down - high, across, width - across - wide, cv2.BORDER_REPLICATE)
    pixels.flags.writeable = False
    return pixels
