"""Writes Python's answers for the readers of the screens before play, of the window "Change Channel" and of the Cash Shop. Rust then has to give the same.

    python tools/answers_before_play.py write     rust/books/before-play.jsonl
    python tools/answers_before_play.py check     says whether Python still gives the book's answers, and writes nothing
    python tools/answers_before_play.py kept      reads the pictures of the data folder: rust-books/before-play-kept.jsonl there. Only counts are printed
    python tools/answers_before_play.py sent <folder>     screens as the tests make them, also as a browser sends them, and their answers, in this new folder.
                                                  Then: leafpeek-dev screens <folder>/book.jsonl --pictures <folder>

The book has the form of rust/books/functions.jsonl. Whole pictures would make it very large. So a case tells how its picture is drawn, step by step, mostly
from the pieces that LeafPeek compares with, and Rust (rust/web/src/proof/screens.rs) draws it in the same way."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Callable, Iterator
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from itertools import combinations
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]  # this tree's LeafPeek, and the tools beside this file

from answers import BOOKS, WORKERS, head, line, read_back, write, written  # noqa: E402
from leafpeek.builtin import before_play, cash_shop, change_channel, world_channel  # noqa: E402
from leafpeek.engine.analysis import ReadArea, UnreadPart, analyse, decided_start  # noqa: E402
from leafpeek.engine.glyphs import TEMPLATES  # noqa: E402
from leafpeek.frames import data, pictures  # noqa: E402

BOOK = BOOKS / "before-play.jsonl"
MODULES = {"before_play": before_play, "cash_shop": cash_shop, "change_channel": change_channel, "world_channel": world_channel}
NAMES = {  # the named numbers that both have
    "before_play": "NORMAL PLACES MATCH ENOUGH TITLE_BAR",
    "cash_shop": "SIZE PLACES MATCH ENOUGH",
    "change_channel": ("TITLE NAME NAME_ENDS WORLD CHANNELS IN_A_ROW FIRST STEP BUTTON CURRENT OTHER PLAIN LEAST MOST NEAR_TITLE NEAR_NAME NEAR_BAR NEAR_BLUE NEAR_GREY "
                       "APART UNDER_TITLE BESIDE_NAME"),
    "world_channel": ("SIGN NAME SIGNS WORLDS BESIDE CONNECTING CONNECTING_IN_FILE BOX SCROLL CHANNELS IN_A_ROW FIRST STEP LABEL LABELS_IN_FILE RING MATCH AHEAD IN_SIGHT "
                      "OUT_OF_SIGHT EVEN LABEL_MATCH LABELS RINGED NOT_RINGED ENOUGH"),
}
# How far two computers may be apart: numbers of 32 bits are added up in an order of the computer's, and OpenCV enlarges otherwise on a Mac
APART = {"alike": 0.00001, "scores": 0.0005}
Steps = list[list[Any]]
Case = tuple[str, str, dict[str, Any]]  # the function, the case's name, and its arguments


# Drawing. Each step has the same name in Rust.

def chance(count: int, seed: int) -> np.ndarray:
    """Numbers that look like chance and are the same in both languages, of 32 bits."""
    mixed = (np.arange(count, dtype=np.uint32) + np.uint32(seed)) * np.uint32(2654435761)
    mixed = (mixed ^ (mixed >> np.uint32(15))) * np.uint32(2246822519)
    return mixed ^ (mixed >> np.uint32(13))


@cache
def _file(name: str) -> np.ndarray:
    return pictures.read(TEMPLATES / f"{name}.png")


def _box(made: np.ndarray, x: int, y: int, width: int, height: int) -> np.ndarray:
    return made[y:y + height, x:x + width]


def _fills(made: np.ndarray, x: int, y: int, width: int, height: int, colour: Any, across: int, down: int, right: int, below: int) -> None:
    for n in range(across * down):
        _box(made, x + n % across * right, y + n // across * below, width, height)[:] = colour


def _paste(made: np.ndarray, piece: np.ndarray, x: int, y: int) -> None:
    there = _box(made, x, y, piece.shape[1], piece.shape[0])
    there[:] = (piece if piece.ndim == 3 else piece[..., None])[:there.shape[0], :there.shape[1]]


def _chance(made: np.ndarray, x: int, y: int, width: int, height: int, seed: int, low: int, span: int) -> None:
    _box(made, x, y, width, height)[:] = (low + chance(3 * width * height, seed) % span).astype(np.uint8).reshape(height, width, 3)


def _placed(made: np.ndarray, width: int, height: int, x: int, y: int, colour: Any) -> np.ndarray:
    """The picture inside a larger one of one colour."""
    larger = np.full((height, width, 3), colour, np.uint8)
    _paste(larger, made, x, y)
    return larger


CHANGES: dict[str, Callable[..., None]] = {  # those that change the picture where it is
    "fill": lambda made, x, y, width, height, colour: _box(made, x, y, width, height).__setitem__(np.s_[:], colour),
    "fills": _fills,
    "piece": lambda made, name, place, x, y: _paste(made, _box(_file(name), *place), x, y),
    "array": lambda made, x, y, piece: _paste(made, piece, x, y),
    "ring": lambda made, x, y, colour: _box(made, x, y, *world_channel.ring().shape[::-1]).__setitem__(world_channel.ring(), colour),
    "chance": _chance,
}
MAKES: dict[str, Callable[..., np.ndarray]] = {  # those that make a new one
    "ground": lambda _, width, height, colour: np.full((height, width, 3), colour, np.uint8),
    "shake": lambda made, seed, by: np.clip(made + (chance(made.size, seed) % (2 * by + 1)).astype(np.int64).reshape(made.shape) - by, 0, 255).astype(np.uint8),
    "percent": lambda made, percent: (made.astype(np.int64) * percent // 100).astype(np.uint8),
    "enlarged": lambda made, width, height: cv2.resize(made, (width, height), interpolation=cv2.INTER_LINEAR),
    "halved": lambda made: before_play.halved(made),
    "doubled": lambda made: made.repeat(2, 0).repeat(2, 1),
    "placed": lambda made, width, height, x, y, colour: _placed(made, width, height, x, y, colour),
    "framed": lambda made, rows, colour: np.vstack([np.full((rows, made.shape[1], 3), colour, np.uint8), made]),
    "cut": lambda made, x, y, width, height: _box(made, x, y, width, height).copy(),
}


def drawn(steps: Steps) -> np.ndarray:
    made = np.zeros((0, 0, 3), np.uint8)
    for name, *given in steps:
        if name in MAKES:
            made = MAKES[name](made, *given)
        else:
            CHANGES[name](made, *given)
    return made


# What each function of the book is in Python

def told(picture: Steps) -> list[Any]:
    pixels = drawn(picture)
    return [*pixels.shape[:2], hashlib.sha256(np.ascontiguousarray(pixels).tobytes()).hexdigest()[:16]]


def constant(name: str) -> list[float | str]:
    from answer_functions import _parts

    module, name = name.split(":")
    return list(_parts(getattr(MODULES[module], name)))


def alike(piece: np.ndarray, mark: np.ndarray) -> float:
    return before_play.like(piece, before_play.varying(mark))


def scores(picture: Steps) -> list[Any]:
    """Of the four marks of the book, and of those of the Cash Shop."""
    pixels, book = drawn(picture), None
    if (size := before_play.measured(pixels)) is not None:
        wide, high, scale = size
        above, book = pixels.shape[0] // scale - high, []
        for (x, y, w, h), mark in zip(before_play.PLACES[wide, high], before_play._prepared((wide, high))):
            piece = pixels[scale * (above + y):scale * (above + y + h), scale * x:scale * (x + w)]
            book.append(before_play.like(before_play.halved(piece) if scale == 2 else piece, mark))
    return [book, cash_shop.scores(pixels)]


def measured(width: int, height: int) -> list[Any]:
    pixels = np.zeros((height, width, 3), np.uint8)
    return [before_play.measured(pixels), before_play.book_known(pixels), before_play.grid_known(pixels)]


def screen(pixels: np.ndarray) -> dict[str, Any]:
    book = before_play.book_at(pixels)
    return {"book": None if book is None else list(book.shape[:2]), "seen": None if book is None else world_channel.read(book), "as_it_came": world_channel.read(pixels),
            "cash_shop": cash_shop.in_sight(pixels)}


def window(pixels: np.ndarray, browser: bool) -> dict[str, Any]:
    """What the whole analysis gives for the window "Change Channel" alone, in the form of `answers.said`."""
    areas: dict[str, ReadArea] = {}
    unread: list[UnreadPart] = []
    readings = analyse(pixels, (change_channel.EXTENSION,), areas, browser=browser, font_set="crossover", unread=unread)
    return {"scale": 1 if decided_start(pixels, None).start is None else 2, "readings": {name: {"value": one.value, "reason": one.reason} for name, one in readings.items()},
            "areas": areas, "unread": unread}


ASKED: dict[str, Callable[..., Any]] = {
    "constant": constant,
    "drawn": told,
    "alike": alike,
    "scores": scores,
    "measured": measured,
    "red": lambda pixels: world_channel.red(pixels),
    "box_over": lambda channel: world_channel.box_over(channel),
    "screen": lambda picture: screen(drawn(picture)),
    "channel_window": lambda picture, browser: window(drawn(picture), browser),
}


# Pieces that are just alike enough, or just not

NEAR = 0.0003  # so far on either side of a limit: farther than two computers are apart, and nearer than any step of the number


def _unit(piece: np.ndarray) -> np.ndarray:
    away = piece.astype(float) - piece.mean()
    return away / np.linalg.norm(away)


def _score(piece: np.ndarray, mark: np.ndarray) -> float:
    return float(np.vdot(_unit(piece), _unit(mark)))


def _bytes(mixed: np.ndarray) -> np.ndarray:
    return np.clip(128 + 40 * mixed / mixed.std(), 0, 255).round().astype(np.uint8)


def _found(make: Callable[[float], np.ndarray], tell: Callable[[np.ndarray], float], wanted: float) -> np.ndarray:
    """The piece of which `tell` says nearly `wanted`; it grows with the share, from 0 to 1."""
    low, high = 0.0, 1.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if tell(make(middle)) < wanted else (low, middle)
    assert abs(tell(make(high)) - wanted) < NEAR / 2, (tell(make(high)), wanted)
    return make(high)


def likeness(mark: np.ndarray, wanted: float) -> np.ndarray:
    """A grey piece so much like the mark: the mark mixed with chance."""
    own = _unit(mark)
    other = (chance(mark.size, 5) % 256).reshape(mark.shape).astype(float)
    other = _unit(other)
    other -= np.vdot(other, own) * own  # nothing of the mark is left in it
    other /= np.linalg.norm(other)
    return _found(lambda share: _bytes(share * own + np.sqrt(1 - share ** 2) * other), lambda piece: _score(piece, mark), wanted)


def between(mark: np.ndarray, second: np.ndarray, ahead: float) -> np.ndarray:
    """A grey piece that is like the first mark by so much more than like the second one."""
    one, other = _unit(mark), _unit(second)
    return _found(lambda share: _bytes(share * one + (1 - share) * other), lambda piece: _score(piece, mark) - _score(piece, second), ahead)


def _grey(name: str, place: tuple[int, int, int, int]) -> np.ndarray:
    return _box(_file(name), *place)[..., 0].copy()


# The pictures

PAPER, SKY, RED, BOXED = [160, 210, 250], [250, 140, 90], [20, 30, 178], [190, 215, 230]


def _in_file(places: Any) -> Iterator[tuple[int, int, int, int]]:
    """Where marks that stand side by side are in their file."""
    left = 0
    for _, _, width, height in places:
        yield left, 0, width, height
        left += width


def book(without: tuple[int, ...] = ()) -> Steps:
    """The four marks on noise, but for some."""
    places = before_play.PLACES[before_play.NORMAL]
    return [["ground", 1366, 768, [90, 90, 90]], ["chance", 0, 0, 1366, 768, 1, 0, 256],
            *(["fill", *place, [90] * 3] if n in without else ["piece", "before-play", list(at), *place[:2]] for n, (place, at) in enumerate(zip(places, _in_file(places))))]


LARGE: list[Any] = ["enlarged", 2560, 1440]


def shop(without: tuple[int, ...] = ()) -> Steps:
    places = cash_shop.PLACES
    return [["ground", 2560, 1440, [90, 90, 90]], ["chance", 300, 100, 1920, 1000, 1, 0, 200],
            *(["fill", *place, [90] * 3] if n in without else ["piece", "cash-shop", list(at), *place[:2]] for n, (place, at) in enumerate(zip(places, _in_file(places))))]


def _piece(place: tuple[int, int, int, int], corner: tuple[int, int]) -> list[Any]:
    return ["piece", "world-channel", [*corner, *place[2:]], *place[:2]]


def characters(sign: str | None = "characters") -> Steps:
    """With the sign "channels" the picture before the sign changes: the characters are there, and the scroll is gone."""
    return [*book(), ["fill", 360, 90, 720, 550, SKY], ["fill", 176, 96, 182, 62, SKY], *([] if sign is None else [_piece(world_channel.SIGN, world_channel.SIGNS[sign])])]


def _label(channel: int) -> tuple[int, int, int, int]:
    (x, y), (across, down, width, height) = world_channel.cell(channel), world_channel.LABEL
    return x + across, y + down, width, height


def _ring(channel: int, pixels: int | None = None) -> Steps:
    """The ring around a channel, or so many of its pixels, from the top on. What is left out is paper."""
    (x, y), mask = world_channel.cell(channel), world_channel.ring()
    x, y = x + world_channel.RING[0], y + world_channel.RING[1]
    steps = [["ring", x, y, RED]]
    if pixels is not None:
        row, column = (int(one[pixels]) for one in np.nonzero(mask))
        steps += [["fill", x + column, y + row, mask.shape[1] - column, 1, PAPER], ["fill", x, y + row + 1, mask.shape[1], mask.shape[0] - row - 1, PAPER]]
    return steps


THE_BOX: Steps = [["fill", *world_channel.BOX, BOXED], _piece(world_channel.CONNECTING, world_channel.CONNECTING_IN_FILE)]


def channels(ring: int | None = None, box: bool = False, world: str | None = "Windia", last: int | None = None, sign: str | None = "channels") -> Steps:
    """The channels of a world. `last` is its last channel. Without a world it is the empty scroll between two."""
    steps = [*characters(sign), ["fill", 400, 340, 580, 250, PAPER], *(_piece(*end) for end in world_channel.SCROLL)]
    if world is not None:
        steps += [_piece(world_channel.NAME, world_channel.WORLDS[world])] if world in world_channel.WORLDS else [["chance", 480, 362, 66, 20, 3, 40, 100]]
        steps += [_piece(_label(n), world_channel.label_in_file(n)) for n in range(1, (last or (10 if world == "Zenith" else 40)) + 1)]
    return steps + (_ring(ring) if ring else []) + (THE_BOX if box else [])


# The window "Change Channel", with its title's corner at AT

AT = (43, 30)
WHITE, GROUND = [255] * 3, [90] * 3
WIDE, HIGH = change_channel.ChannelPanel.areas["window"].width, change_channel.ChannelPanel.areas["window"].height


def _button(channel: int, at: tuple[int, int] = AT) -> tuple[int, int, int, int]:
    down, across = divmod(channel - 1, change_channel.IN_A_ROW)
    return (at[0] + change_channel.FIRST[0] + change_channel.STEP[0] * across, at[1] + change_channel.FIRST[1] + change_channel.STEP[1] * down, *change_channel.BUTTON)


def button(channel: int, colour: Any, at: tuple[int, int] = AT) -> Steps:
    x, y, width, height = _button(channel, at)
    return [["fill", x, y, width, height, [value * 3 // 5 for value in colour]], ["fill", x + 1, y + 1, width - 2, height - 2, list(colour)], ["fill", x + 10, y + 6, 30, 8, WHITE]]


def button_of(channel: int, colour: Any, pixels: int) -> Steps:
    """A button with so many pixels in the colour, row by row, and white below."""
    x, y, width, height = _button(channel)
    rows, more = divmod(pixels, width)
    return [["fill", x, y, width, height, WHITE], ["fill", x, y, width, rows, list(colour)], ["fill", x, y + rows, more, 1, list(colour)]]


def shown(*more: Steps, current: int = 28, clicked: int | None = None, under_mouse: int | None = None, at: tuple[int, int] = AT, size: tuple[int, int] = (640, 230)) -> Steps:
    """A picture with the window, and what is drawn over it."""
    (x, y), plain, (wide, high) = at, change_channel.PLAIN, change_channel.BUTTON
    rows, columns = change_channel.TITLE
    first, grid = _button(1, at), (change_channel.IN_A_ROW, change_channel.CHANNELS // change_channel.IN_A_ROW, *change_channel.STEP)
    bar = _file("change-channel")[-1, change_channel.NAME[2] - 1].tolist()
    steps: Steps = [["ground", *size, GROUND], ["fill", x, y, WIDE, HIGH, WHITE], ["piece", "change-channel", [0, 0, columns, rows], x, y], ["fill", x, y + rows + 6, WIDE, 31, bar],
                    ["piece", "change-channel", [0, rows, *change_channel.NAME[2:]], x + change_channel.NAME[0], y + change_channel.NAME[1]],
                    ["fills", first[0], first[1], wide, high, [value * 3 // 5 for value in plain], *grid], ["fills", first[0] + 1, first[1] + 1, wide - 2, high - 2, list(plain), *grid],
                    ["fills", first[0] + 10, first[1] + 6, 30, 8, WHITE, *grid]]
    if under_mouse:
        steps += button(under_mouse, (201, 201, 201), at)
    if clicked:
        steps += button(current, change_channel.OTHER, at)
    return [*steps, *button(clicked or current, change_channel.CURRENT, at), *(step for one in more for step in one)]


def _off(piece: np.ndarray, by: np.ndarray) -> np.ndarray:
    """The piece with each value so far off, up or down as there is room."""
    return np.where(piece > 128, piece - by, piece + by).astype(np.uint8)


# The cases

def _cases_of_numbers() -> Iterator[Case]:
    for module, names in NAMES.items():
        for name in names.split():
            yield "constant", f"{module}:{name}", {"name": f"{module}:{name}"}
    for width in (1366, 1367, 2560, 2561, 2732, 2733, 5120, 5121, 1024):
        for height in (767, 768, 769, 808, 809, 1439, 1440, 1480, 1481, 1534, 1536, 1537, 1616, 1618, 2878, 2880, 2960, 2962):
            if (height > 700 * width // 1366) and height < 1200 * width // 1366:
                yield "measured", f"{width} x {height}", {"width": width, "height": height}
    for channel in range(1, world_channel.CHANNELS + 1):
        yield "box_over", str(channel), {"channel": channel}
    reds = [[blue, green, red] for blue in (0, 99, 100) for green in (0, 99, 100) for red in (green + 69, green + 70, green + 71, 255)]
    yield "red", "at each limit", {"pixels": np.uint8([reds])}
    yield "red", "more green than red", {"pixels": np.uint8([[[0, 90, 20], [0, 99, 0], [140, 150, 225], [0, 140, 255]]])}


def _cases_of_alike() -> Iterator[Case]:
    mark = (chance(20 * 30, 7) % 256).astype(np.uint8).reshape(20, 30)
    chosen = (chance(20 * 30 * 3, 8) % 256).astype(np.uint8).reshape(20, 30, 3)
    colours = {"itself": mark[..., None].repeat(3, 2), "the opposite": 255 - mark[..., None].repeat(3, 2), "by chance": chosen, "one colour": np.full((20, 30, 3), 77, np.uint8)}
    for name, pixels in ((1, 1), (2, 2), (300, 3)):
        nearly = np.full((20, 30, 3), 77, np.uint8)
        nearly.reshape(-1, 3)[:name] = 78
        colours[f"{pixels}: {name} pixels one brighter"] = nearly
    for name, piece in colours.items():
        yield "alike", name, {"piece": piece, "mark": mark}
    small = np.uint8([[3, 9], [200, 40]])
    yield "alike", "the differences together are exactly 1", {"piece": np.uint8([[[5] * 3, [6] * 3], [[6] * 3, [5] * 3]]), "mark": small}
    yield "alike", "and less", {"piece": np.uint8([[[5] * 3, [6] * 3], [[5] * 3, [5] * 3]]), "mark": small}


def _screens() -> Iterator[tuple[str, Steps]]:
    """The book and the Cash Shop."""
    yield "the book", book()
    yield "noise", book((0, 1, 2, 3))
    yield "one colour", [["ground", 1366, 768, GROUND]]
    for number in range(4):
        yield f"without mark {number}", book((number,))
    for two in combinations(range(4), 2):
        yield f"without marks {two}", book(two)
    grey = [200, 200, 200]
    for name, more in {"faded": [["percent", 40]], "shaken": [["shake", 9, 25]], "a title bar": [["framed", 28, grey]], "the highest title bar": [["framed", 40, grey]],
                       "one row too many": [["framed", 41, grey]], "doubled": [["doubled"]], "doubled with a title bar": [["framed", 28, grey], ["doubled"]],
                       "another size": [["cut", 0, 0, 1365, 768]], "at 2560 x 1440": [LARGE], "there with a title bar": [LARGE, ["framed", 40, grey]],
                       "there doubled": [LARGE, ["doubled"]]}.items():
        yield name, book() + more
    # Each size has its own places: those of the one do not find the book of the other
    yield "the doubled book in a picture of 2560 x 1440", [*book(), ["doubled"], ["cut", 0, 96, 2560, 1440]]
    yield "the large book in a picture of 2732 x 1536", [*book(), LARGE, ["placed", 2732, 1536, 0, 96, [0, 0, 0]]]
    for number in range(4):
        yield f"at 2560 x 1440 without mark {number}", [*book((number,)), LARGE]
        yield f"at 2560 x 1440 without marks {number} and the next", [*book((number, (number + 1) % 4)), LARGE]
    for number, (place, at) in enumerate(zip(before_play.PLACES[before_play.NORMAL], _in_file(before_play.PLACES[before_play.NORMAL]))):
        for how, sign in (("just", 1), ("not quite", -1)):
            yield f"mark {number} {how} alike enough", [*book(((number + 1) % 4,)), ["array", *place[:2], likeness(_grey("before-play", at), before_play.MATCH + sign * NEAR)]]
    yield "the Cash Shop", shop()
    for name, more in {"faded": [["percent", 10]], "a title bar": [["framed", 28, grey]], "doubled": [["framed", 28, grey], ["doubled"]], "8 rows lower": [["framed", 8, grey], ["cut", 0, 0, 2560, 1440]],
                       "another size": [["cut", 0, 0, 1366, 768]]}.items():
        yield f"the Cash Shop, {name}", shop() + more
    # What is not the Cash Shop, though it has its size
    yield "2560 x 1440, noise", [["ground", 2560, 1440, GROUND], ["chance", 0, 0, 2560, 1440, 2, 0, 256]]
    yield "2560 x 1440, black", [["ground", 2560, 1440, [0, 0, 0]]]
    yield "2560 x 1440, one colour", [["ground", 2560, 1440, grey]]
    yield "the Cash Shop, 8 columns to the right", [[*step[:3], step[3] + 8, step[4]] if step[0] == "piece" else step for step in shop()]
    yield "the Cash Shop, drawn smaller inside", [*shop(), ["enlarged", 1920, 1080], ["placed", 2560, 1440, 320, 180, [0, 0, 0]]]
    for number, (place, at) in enumerate(zip(cash_shop.PLACES, _in_file(cash_shop.PLACES))):
        yield f"the Cash Shop without mark {number}", shop((number,))
        yield f"the Cash Shop without marks {number} and the next", shop((number, (number + 1) % 4))
        if number in (0, 3):
            for how, sign in (("just", 1), ("not quite", -1)):
                yield f"the Cash Shop, mark {number} {how} alike enough", [*shop((1,)), ["array", *place[:2], likeness(_grey("cash-shop", at), cash_shop.MATCH + sign * NEAR)]]


def _alike_as_a_whole(label: np.ndarray) -> np.ndarray:
    """A label that is alike enough, of which the part that its ring leaves free is not: under the ring it is the label itself, in the free part's contrast."""
    free = world_channel._beside_ring()
    part = likeness(label[free][None], world_channel.LABEL_MATCH - NEAR)[0]
    slope, start = np.polyfit(label[free].astype(float), part.astype(float), 1)
    made = np.clip(slope * label + start, 0, 255).round().astype(np.uint8)
    made[free] = part
    assert _score(made, label) > world_channel.LABEL_MATCH + NEAR
    return made


def _at_limits() -> Iterator[tuple[str, Steps]]:
    """The channels, exactly where the reader decides."""
    w = world_channel

    def piece(corner: tuple[int, int], place: tuple[int, int, int, int]) -> np.ndarray:
        return _grey("world-channel", (*corner, *place[2:]))

    signs, labels = {name: piece(corner, w.SIGN) for name, corner in w.SIGNS.items()}, {n: piece(w.label_in_file(n), w.LABEL) for n in (4, 10)}
    for how, sign in (("just", 1), ("not quite", -1)):
        yield f"a sign {how} alike enough", [*characters(), ["array", *w.SIGN[:2], likeness(signs["characters"], w.MATCH + sign * NEAR)]]
        yield f"a sign {how} ahead of the next", [*characters(), ["array", *w.SIGN[:2], between(signs["characters"], signs["channels"], w.AHEAD + sign * NEAR)]]
        yield f"a name {how} alike enough", [*channels(9), ["array", *w.NAME[:2], likeness(piece(w.WORLDS["Windia"], w.NAME), w.MATCH + sign * NEAR)]]
        yield f"the box's heading {how} alike enough", [*channels(11, box=True), ["array", *w.CONNECTING[:2], likeness(piece(w.CONNECTING_IN_FILE, w.CONNECTING), w.MATCH + sign * NEAR)]]
        for limit in (w.IN_SIGHT, w.OUT_OF_SIGHT):
            for number, (place, corner) in enumerate(w.SCROLL):
                yield f"end {number} of the scroll {how} alike by {limit}", [*characters("channels"), ["array", *place[:2], likeness(piece(corner, place), limit + sign * NEAR)]]
        yield f"a fourth label {how} alike enough", [*channels(last=4), ["array", *_label(4)[:2], likeness(labels[4], w.LABEL_MATCH + sign * NEAR)]]
        free = w._beside_ring()
        last = (255 * (np.indices(free.shape).sum(0) % 2)).astype(np.uint8)  # what the ring's soft edge covers must not count
        last[free] = likeness(labels[10][free][None], w.LABEL_MATCH + sign * NEAR)[0]
        yield f"the last channel's own label {how} alike enough beside its ring", [*channels(world="Zenith"), ["array", *_label(10)[:2], last], *_ring(10)]
    yield "the last channel's own label is alike as a whole, but not beside its ring", [*channels(world="Zenith"), *_ring(10), ["array", *_label(10)[:2], _alike_as_a_whole(labels[10])]]
    x, y, width, height = w.BESIDE
    for darker in (59, 60, 61):
        yield f"paper {darker} darker beside the name", [*channels(9), ["fill", x, y, width, height, [200] * 3], ["fill", x + 2, y, 4, height, [200 - darker] * 3]]
    for column in (x, x + width - 1):
        for row in (y, y + height - 1):
            yield f"a dot beside the name at {column}, {row}", [*channels(9), ["fill", column, row, 1, 1, [0, 0, 0]]]
    whole = int(w.ring().sum())
    for enough in (511, 512):
        yield f"{enough} pixels of a ring of {whole}", [*channels(), *_ring(9, enough)]
    for too_many in (240, 241):
        yield f"{too_many} pixels of a second ring", [*channels(27), *_ring(9, too_many)]
    yield "two rings", [*channels(9), *_ring(27)]
    red = {"just red": [99, 99, 169], "not red enough": [99, 99, 168], "too much green": [99, 100, 200], "too much blue": [100, 99, 200]}
    for name, colour in red.items():
        yield f"a ring of a colour {name}", [*channels(), ["ring", *(one + off for one, off in zip(w.cell(12), w.RING)), colour]]


def _channel_screens() -> Iterator[tuple[str, Steps]]:
    yield "no ring", channels()
    for channel in range(1, world_channel.CHANNELS + 1):
        yield f"channel {channel}", channels(channel)
        yield f"channel {channel} under the box", channels(channel, box=True)
    for ring in (1, 9, 10, 11, 40):
        yield f"Zenith, a ring around {ring}", channels(ring, world="Zenith")
    for last in (3, 4):
        yield f"{last} labels", channels(last=last)
    for last in (11, 12, 14, 15):
        yield f"channel 11 under the box, the last one is {last}", channels(11, box=True, last=last)
    yield "an unknown world", channels(world="Broa")
    yield "the empty scroll", channels(world=None)
    yield "the login", characters("login")
    yield "the characters", characters()
    yield "the sign is late", characters("channels")
    yield "no sign", characters(None)
    yield "the channels without their sign", channels(27, sign=None)
    yield "the box without its heading", [*channels(12, box=True), ["fill", *world_channel.CONNECTING, BOXED]]
    for channel in (11, 13, 14):
        yield f"channel {channel} under the box without its heading", [*channels(channel, box=True), ["fill", *world_channel.CONNECTING, BOXED]]
    for channel in (11, 12, 13, 14):
        x, _ = world_channel.cell(channel)
        yield f"channel {channel} under the box, half of the rest covered", [*channels(channel, box=True), ["fill", x + 24, 455, 52, 25, PAPER]]
    yield "the channels 6 pixels beside their places", [*channels(None, sign=None), *([*step[:3], step[3] + 6, step[4]] for step in channels()[-40:]), *_ring(27)]
    for name, more in {"faded": [["percent", 60]], "shaken": [["shake", 4, 6]], "with a title bar": [["framed", 28, [200] * 3]], "doubled": [["doubled"]]}.items():
        yield f"channel 27, {name}", channels(27) + more
        yield f"channel 13 under the box, {name}", channels(13, box=True) + more
    for name, steps in {"a ring": channels(9), "Zenith": channels(world="Zenith"), "the box": channels(27, box=True), "the empty scroll": channels(world=None),
                        "the sign is late": characters("channels"), "the characters": characters(), "the login": characters("login"), "an unknown world": channels(world="Broa")}.items():
        yield f"at 2560 x 1440, {name}", [*steps, LARGE]
    x, y, _, height = world_channel.BESIDE
    for world in world_channel.WORLDS:  # the beginning of what follows the name
        yield f"at 2560 x 1440, {world} 2", [*channels(9, world=world), ["fill", x + 2, y + 3, 5, height - 6, [40, 60, 90]], LARGE]
    yield "at 2560 x 1440, with a title bar", [*channels(27, box=True), LARGE, ["framed", 40, [200] * 3]]


def _windows() -> Iterator[tuple[str, Steps, tuple[bool, ...]]]:
    """The window "Change Channel", and whether it is read as the game's own picture, as a browser's, or as both."""
    c, own, both, sent = change_channel, (False,), (False, True), (True,)
    for channel in range(1, c.CHANNELS + 1):
        yield f"channel {channel}", shown(current=channel), own
        yield f"channel {channel} with another clicked", shown(current=channel, clicked=channel % 40 + 1, under_mouse=(channel + 5) % 40 + 1), own
    yield "one lighter button, none dark", shown(current=18, under_mouse=5), both
    yield "two dark ones", shown(button(5, c.OTHER), clicked=18), both
    yield "two blue ones", shown(button(5, c.CURRENT)), both
    yield "the dark one under a cover", shown([["fill", *_button(28), GROUND]], clicked=18), both
    yield "a cover elsewhere, and one is dark", shown([["fill", *_button(5), GROUND]], clicked=18), both
    for name, colour in {"ground": GROUND, "white": WHITE, "blue": c.CURRENT, "dark": c.OTHER, "plain": c.PLAIN}.items():
        yield f"a cover: {name}", shown([["fill", *_button(5), list(colour)]]), both
    yield "another window below", [*shown(), ["framed", 200, GROUND], ["piece", "change-channel", [0, 0, 88, 14], 20, 20]], both
    yield "no window", [["ground", 640, 230, GROUND]], both
    yield "cut off below", [*shown(), ["cut", 0, 0, 640, 196]], both
    yield "just not cut off", [*shown(), ["cut", 0, 0, 640, AT[1] + HIGH]], both
    yield "cut off at the right", [*shown(), ["cut", 0, 0, AT[0] + WIDE - 1, 230]], both
    large = [*shown(clicked=3, size=(1366, 768)), ["doubled"]]  # only a picture of a certain height is asked whether it is doubled
    yield "doubled", large, both
    yield "doubled, begins at another pixel", [*large, ["cut", 1, 1, 2731, 1535]], both
    for by in (1, 5, 8, 9):
        yield f"shaken by {by}", [*shown(clicked=3), ["shake", 3, by]], both
    x, y = AT[0] + c.NAME[0], AT[1] + c.NAME[1]
    for column in (0, c.NAME_ENDS - 1, c.NAME_ENDS, c.NAME[2] - 1):
        for row in (0, c.NAME[3] - 1):
            yield f"a dot on the name at {column}, {row}", shown([["fill", x + column, y + row, 1, 1, [255, 255, 255]]]), own
    yield "a longer name", shown([["fill", x + c.NAME_ENDS + 2, y + 4, 8, 10, WHITE]]), both
    for name, colour, near in (("plain", c.PLAIN, c.NEAR_GREY), ("blue", c.CURRENT, c.NEAR_BLUE), ("dark", c.OTHER, c.NEAR_GREY)):
        channel = {"plain": 7, "blue": 28, "dark": 28}[name]
        clicked = 18 if name == "dark" else None
        for pixels in (543, 544, 1156, 1157):
            yield f"a {name} button of {pixels} pixels", shown(button_of(channel, colour, pixels), clicked=clicked), both
        for off in (1, near, near + 1):
            yield f"a {name} button {off} off", shown(button(channel, [value + off for value in colour]), clicked=clicked), both
    # A browser's title, name and bar exactly at their limits
    file, (rows, columns) = _file("change-channel"), c.TITLE
    title, name, bar = file[:rows, :columns], file[rows:, :c.NAME_ENDS], file[rows:, c.NAME_ENDS:c.NAME[2]]

    def some(piece: np.ndarray, count: int, far: int, near: int) -> np.ndarray:
        """How far each value is off: so many of them, spread evenly, by the larger number."""
        by = np.full(piece.size, near)
        by[np.arange(count) * piece.size // max(count, 1)] = far
        return by.reshape(piece.shape)

    last = some(title, title.size, 20, 20)
    yield "the title is at its limit", shown([["array", *AT, _off(title, last)]]), sent
    last[7, 40, 1] = 19
    yield "the title is just near", shown([["array", *AT, _off(title, last)]]), sent
    by = some(name, name.size // 3, 20, 10)
    yield "the name is at its limit", shown([["array", x, y, _off(name, by)]]), sent
    by[9, 20, 1] += 1
    yield "the name is just too far", shown([["array", x, y, _off(name, by)]]), sent
    by = some(bar, 720, 6, 0)
    yield "the bar is at its limit", shown([["array", x + c.NAME_ENDS, y, _off(bar, by)]]), sent
    by[9, 8, 1] += 1
    yield "the bar is just too far", shown([["array", x + c.NAME_ENDS, y, _off(bar, by)]]), sent
    # The two bars that are looked for first, in every 16th column
    for left in range(17):
        yield f"the window at column {left}", shown(at=(left, 20), size=(600, 200)), sent
        yield f"the window at column {left}, up to the picture's edge", shown(at=(left, 20), size=(left + WIDE, 200)), sent
    (colour, near), (beside, close) = c.UNDER_TITLE, c.BESIDE_NAME
    for sign in (1, -1):
        for off in (near, near + 1):
            yield f"the row under the title {sign * off} off", shown([["fill", AT[0], AT[1] + rows - 1, columns, 1, [value + sign * off for value in colour]]]), sent
        for off in (close, close + 1):
            yield f"the bar beside the name {sign * off} off", shown([["fill", x + c.NAME_ENDS, AT[1] + rows, 90, 44, [value + sign * off for value in beside]]]), sent
    other = [value - near - 1 for value in colour]  # too far for the bar, and near enough for the title
    for covered in range(0, 88, 5):
        yield f"{covered} columns under the title have another colour", shown([["fill", AT[0], AT[1] + rows - 1, covered, 1, other]]), sent
        yield f"{covered} columns at its end have another colour", shown([["fill", AT[0] + columns - covered, AT[1] + rows - 1, covered, 1, other]]), sent
    yield "the window far to the right", shown(at=(800, 20), size=(1366, 230)), sent
    # Only one row and one column have the colour of the bar beside the name, and exactly four of the columns looked at that under the title
    under, line = AT[1] + rows, AT[1] + c.NAME[1] + c.NAME[3] // 2
    four = [["fill", AT[0], under - 1, 37, 1, other], ["fill", AT[0], under, 200, 40, GROUND]]
    for column in range(64, 177, c.APART):
        steps = shown([*four, ["fill", column, line, 1, 1, list(beside)]])
        yield f"the bar beside the name only at column {column}", steps, sent
        yield f"the bar beside the name only at column {column}, near the picture's edge", [*steps, ["cut", 0, 0, 145, 230]], sent
    for row in (line - 1, line + 1):
        yield f"the bar beside the name only at row {row}", shown([*four, ["fill", 128, row, 1, 1, list(beside)]]), sent
    for width, height in ((40, 300), (700, 20), (700, 21), (64, 60), (80, 60), (88, 14)):
        yield f"the row's colour alone, {width} x {height}", [["ground", width, height, list(colour)]], sent


def cases() -> Iterator[Case]:
    yield from _cases_of_numbers()
    yield from _cases_of_alike()
    # The drawing itself, with every step but the smooth one, in which the computers differ
    for name, steps in {"the book, doubled with a title bar": [*book(), ["framed", 28, [200] * 3], ["doubled"]], "the channels": channels(13, box=True), "a part of a ring": [*channels(), *_ring(9, 240)],
                        "the Cash Shop": [*shop(), ["percent", 40], ["shake", 4, 30], ["halved"]], "Change Channel": [*shown(clicked=3), ["cut", 5, 7, 500, 200]],
                        "placed in a larger one": [["ground", 5, 4, GROUND], ["placed", 9, 8, 3, 2, [1, 2, 3]]],
                        "an array": [["ground", 9, 6, GROUND], ["array", 4, 3, np.arange(63, dtype=np.uint8).reshape(3, 7, 3)], ["array", 1, 1, np.uint8([[1, 2], [3, 4]])]]}.items():
        yield "drawn", name, {"picture": steps}
    for name, steps in [("the book", book()), ("the book at 2560 x 1440", [*book(), LARGE]), ("the Cash Shop", shop()), ("the Cash Shop, doubled", [*shop(), ["doubled"]]), ("by chance", book((0, 1, 2, 3)))]:
        yield "scores", name, {"picture": steps}
    for name, steps in (*_screens(), *_channel_screens(), *_at_limits()):
        yield "screen", name, {"picture": steps}
    for name, steps, ways in _windows():
        for browser in ways:
            yield "channel_window", f"{name}, {'sent by a browser' if browser else 'the own picture'}", {"picture": steps, "browser": browser}


# The books

def answered(case: Case) -> str:
    function, name, arguments = case
    return line({"function": function, "case": name, "arguments": written(arguments), "answer": written(ASKED[function](**arguments))})


def lines() -> Iterator[str]:
    yield head("functions")
    with ProcessPoolExecutor(WORKERS) as workers:
        yield from workers.map(answered, cases(), chunksize=4)


def _apart(one: Any, other: Any) -> float:
    """How far the numbers of two answers are from each other at most; endless when something else differs."""
    if isinstance(one, list) and isinstance(other, list) and len(one) == len(other):
        return max(map(_apart, one, other), default=0.0)
    return abs(one - other) if isinstance(one, float) and isinstance(other, float) else 0.0 if one == other else float("inf")


def differs(text: str) -> str | None:
    """The case of this line when Python gives another answer here."""
    one = json.loads(text)
    now = written(ASKED[one["function"]](**read_back(one["arguments"])))
    if now == one["answer"] or _apart(read_back(now), read_back(one["answer"])) <= APART.get(one["function"], -1):
        return None
    return f"{one['function']}: {one['case']}"


def check(every: int = 1) -> list[str]:
    """The cases of the book, or each so many, to which Python gives another answer here."""
    with ProcessPoolExecutor(WORKERS) as workers:
        return [one for one in workers.map(differs, BOOK.read_text(encoding="utf-8").splitlines()[1::every], chunksize=4) if one is not None]


def kept_line(job: tuple[str, str]) -> str | None:
    root, name = job
    path = Path(root) / name
    pixels = pictures.read(path)
    if pixels is None:
        return None
    return line({"picture": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "screen": written(screen(pixels)), "own": written(window(pixels, False)),
                 "sent": written(window(pixels, True))})


def kept(every: int) -> None:
    """Every recorded picture, or each so many, as the game's own and as a browser's. The values are not printed."""
    folder = data.leafpeek_folder()
    names = [path.relative_to(folder).as_posix() for where in ("recordings", "browser-check") for path in sorted((folder / where).rglob("*.png"))][::every]
    found: list[str] = []
    with ProcessPoolExecutor() as workers:
        found += (one for one in workers.map(kept_line, ((str(folder), name) for name in names), chunksize=16) if one is not None)
    write(folder / "rust-books" / "before-play-kept.jsonl", [head("screens"), *found])
    told = [json.loads(one) for one in found]
    counts = {"pictures": len(told), "with the book": sum(one["screen"]["book"] is not None for one in told), "with a ring": sum(bool((one["screen"]["seen"] or {}).get("ring")) for one in told),
              "with the Cash Shop": sum(one["screen"]["cash_shop"] for one in told),
              "with the current channel": sum(one[way]["readings"]["channel_window"]["value"] is not None for one in told for way in ("own", "sent"))}
    print(", ".join(f"{what}: {count}" for what, count in counts.items()))


def sent(folder: Path) -> None:
    """Whole pictures that the tests' helpers make, each as the game draws it and as Chrome sends it from either system. No player's name is in them."""
    sys.path.insert(0, str(ROOT / "tests"))
    import cash_shop_screen
    import change_channel_screens
    import login_screens
    from chrome_like import chrome_like, windows_like

    hand = (46, 6)  # over the ring's right side, as after a click
    ways: dict[str, Callable[[np.ndarray], np.ndarray]] = {
        "own": lambda p: p, "mac": chrome_like, "windows": windows_like, "mac-doubled": lambda p: chrome_like(p.repeat(2, 0).repeat(2, 1)),
        "mac-titled": lambda p: chrome_like(np.vstack([np.full((28, p.shape[1], 3), 200, np.uint8), p]))}
    screens = {"login": login_screens.login(), "characters": login_screens.characters(), "scroll": login_screens.channels(world=None), "zenith": login_screens.channels(10, world="Zenith"),
               **{f"channel-{n}": login_screens.channels(n, hand=hand) for n in range(1, 41, 3)}, **{f"box-{n}": login_screens.channels(n, box=True) for n in (2, 3, 11, 12, 13, 14, 27)}}
    screens |= {f"large-{name}": cv2.resize(screens[name], (2560, 1440), interpolation=cv2.INTER_LINEAR) for name in ("login", "characters", "scroll", "zenith", "channel-7", "box-27")}
    screens |= {f"shop-{number}": cash_shop_screen.cash_shop_screen(number) for number in (105, 118, 131)}
    for n in range(1, 41, 3):
        made = np.full((768, 1366, 3), 90, np.uint8)
        window = change_channel_screens.window(n, None if n % 2 else n % 40 + 1)
        made[200:200 + window.shape[0], 401:401 + window.shape[1]] = window
        screens[f"window-{n}"] = made
    folder.mkdir(parents=True)
    for name, pixels in screens.items():
        for way, change in ways.items():
            pictures.write(folder / f"{name}-{way}.png", change(pixels))
    with ProcessPoolExecutor() as workers:
        found = [one for one in workers.map(kept_line, ((str(folder), path.name) for path in sorted(folder.glob("*.png")))) if one is not None]
    print(f"{write(folder / 'book.jsonl', [head('screens'), *found])} pictures")


def main() -> int:
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("what", choices=("write", "check", "kept", "sent"))
    asked.add_argument("folder", nargs="?", type=Path, help="for `sent`: a folder that is not there yet")
    asked.add_argument("--every", type=int, default=1, help="only each so many pictures of the data folder")
    given = asked.parse_args()
    if given.what == "write":
        print(f"{write(BOOK, lines())} answers, {BOOK.stat().st_size / 1e6:.2f} MB")
    elif given.what == "kept":
        kept(given.every)
    elif given.what == "sent":
        if given.folder is None:
            asked.error("sent needs a folder")
        sent(given.folder)
    else:
        apart = check()
        print(*apart, f"{len(apart)} differ", sep="\n")
        return 1 if apart else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
