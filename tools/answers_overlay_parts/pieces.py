"""Which pieces of the panels lie in plain view (leafpeek/host/plain_view.py), in the drawn pictures of tests/test_plain_view.py with invented names. Each case has one small picture, and
lists of rectangles of one colour: each list is laid over the picture on its own, and has its own answer."""

from __future__ import annotations

import base64
import random
import zlib
from collections.abc import Iterator
from typing import Any

import numpy as np
import test_plain_view as drawn

from leafpeek import extend
from leafpeek.host import plain_view

from .hiding import Case

Change = list[Any]  # x, y, width, height and the colour


def _pieces(picture: dict[str, Any], panel: str, x: int, y: int, letters: str, changes: list[list[Change]]) -> list[Any]:
    whole = np.frombuffer(zlib.decompress(base64.b64decode(picture["zlib"])), np.uint8).reshape(picture["shape"])
    found = []
    with extend._reading_as(True, letters):
        for change in changes:
            pixels = whole.copy()
            for left, top, width, height, colour in change:
                pixels[top:top + height, left:left + width] = colour
            found.append([[int(value) for value in part] for part in plain_view.pieces(pixels, panel, extend.PanelPlace(x, y))])
    return found


ASKED = {"pieces": _pieces}

# ---------------------------------------------------------------------------------------------------------------------------- the cases

COLOURS = [plain_view.slots.FRAME, plain_view.slots.EMPTY, *plain_view.SLOT_LINE, *plain_view.CHOSEN, *plain_view.CHOSEN_LIGHT, *plain_view.CHOSEN_DARK, *plain_view.TAB_COLOURS, *plain_view.BOX_LINE,
           *plain_view.BOX_CORNER, plain_view.SOLD_GAP, plain_view.DIVIDER_COLOUR, plain_view.shop.PLAIN, *plain_view.shop.SELECTED, *plain_view.player_shop.SOLD, *plain_view.BEHIND, (0, 0, 0), (255, 255, 255), (51, 51, 51)]


def _picture(panel: str, system: str, size: str, over: tuple[str, int, int] | None = None) -> tuple[dict[str, Any], Any, np.ndarray]:
    pixels, place, _ = drawn.panel(panel)
    if over is not None:
        pixels = drawn.laid(pixels, drawn.OVER[over[0]](0), *over[1:])
    _, whole = drawn.seen(pixels, panel, place, system, size)
    packed = base64.b64encode(zlib.compress(np.ascontiguousarray(whole).tobytes(), 9)).decode()
    return {"zlib": packed, "shape": list(whole.shape), "kind": "u1"}, place, whole


def _change(chance: random.Random, whole: np.ndarray, parts: list[Any]) -> list[Change]:
    """One to three rectangles, most of them at an edge of a piece, in a colour near one that belongs there."""
    made = []
    for _ in range(chance.choice([1, 1, 1, 2, 3])):
        if parts and chance.random() < 0.9:
            left, top, width, height = chance.choice(parts)
            x, y = chance.choice([left, left + width - 1, left + chance.randrange(width)]) + chance.randrange(-4, 5), chance.choice([top, top + height - 1, top + chance.randrange(height)]) + chance.randrange(-4, 5)
        else:
            x, y = chance.randrange(whole.shape[1]), chance.randrange(whole.shape[0])
        x, y = min(max(x, 0), whole.shape[1] - 1), min(max(y, 0), whole.shape[0] - 1)
        base = whole[y, x].tolist() if chance.random() < 0.6 else list(chance.choice(COLOURS))
        off = chance.choice([0, 3, 6, 12, 24, 45, 95])
        if chance.random() < 0.5:
            add = [chance.randint(-off, off)] * 3
        else:
            add = [chance.randint(-off, off) for _ in range(3)]
        wide, high = chance.choice([(1, 1), (2, 1), (1, 3), (4, 1), (5, 1), (1, 4), (1, 5), (3, 3), (38, 1), (1, 36), (12, 11), (60, 13), (200, 2), (2, 200)])
        made.append([x, y, wide, high, [min(max(value + more, 0), 255) for value, more in zip(base, add, strict=True)]])
    return made


def _case(chance: random.Random, panel: str, system: str, size: str, over: tuple[str, int, int] | None, count: int) -> Case:
    picture, place, whole = _picture(panel, system, size, over)
    parts = _pieces(picture, panel, place.x, place.y, "crossover", [[]])[0]
    changes = [[], *(_change(chance, whole, parts) for _ in range(count))]
    return "pieces", f"{panel}, {system}, {size}, {over}", {"picture": picture, "panel": panel, "x": place.x, "y": place.y, "letters": "crossover", "changes": changes}


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    for _ in range(count):
        over = (chance.choice([*drawn.OVER]), chance.randrange(-100, 500), chance.randrange(-100, 400)) if chance.random() < 0.5 else None
        function, name, arguments = _case(chance, chance.choice([*drawn.PIECES]), chance.choice([*drawn.SENDERS]), chance.choice(["normal", "double"]), over, 40)
        move = chance.random()
        if move < 0.15:  # the panel is not quite where it was found, or partly outside the picture
            arguments["x"] += chance.choice([-1, 1, -130, 300])
            arguments["y"] += chance.choice([0, 1, -100, 200])
        if chance.random() < 0.2:
            arguments["letters"] = "windows"
        yield function, name, arguments


def cases() -> Iterator[Case]:
    chance = random.Random(8)
    for number, panel in enumerate(drawn.PIECES):
        yield _case(chance, panel, [*drawn.SENDERS][number % len(drawn.SENDERS)], "normal", None, 300 if panel == "status_bar" else 200)
