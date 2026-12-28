"""Which pieces of the panels lie in plain view (leafpeek/host/plain_view.py), in the drawn pictures of tests/test_plain_view.py with invented names. Each case has one small picture, and
lists of rectangles of one colour: each list is laid over the picture on its own, and has its own answer."""

from __future__ import annotations

import base64
import bisect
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


def _dressed(chance: random.Random, pixels: np.ndarray, place: Any, panel: str) -> np.ndarray:
    """What the drawn panels do not have of themselves: chosen slots, a row chosen in the shop, the thin line in a row, and one more slot or row where the panel has none."""
    pixels = pixels.copy()
    inventory, shop, player_shop = drawn.inventory, drawn.shop, drawn.player_shop
    if panel == "inventory":
        (across, down), size = inventory.PITCH, drawn.slots.SIZE
        x, y = place.x + inventory.FIRST[0], place.y + inventory.FIRST[1]
        for to_x, to_y in ((x + inventory.COLUMNS * across, y + down), (x + across, y + inventory.ROWS * down)):
            part = pixels[y + down - 6:y + down + size + 6, x + across - 6:x + across + size + 6].copy()
            pixels[to_y - 6:to_y + size + 6, to_x - 6:to_x + size + 6] = part
        for number in chance.sample(range(inventory.ROWS * inventory.COLUMNS), 4):
            drawn.choose(pixels, x + number % inventory.COLUMNS * across, y + number // inventory.COLUMNS * down)
    elif panel in ("shop", "player_shop"):
        for x, y in [player_shop.ROW_PLACE[:2]] if panel == "player_shop" else shop.PICTURE.values():
            left, top = place.x + x, place.y + y
            high, wide = plain_view.ROW_HIGH, plain_view.TEXT_WIDE
            for number in range(shop.ROWS):
                box = pixels[top + number * shop.PITCH:, left + plain_view.TEXT_LEFT:][:high, :wide]
                ground = (np.abs(box.astype(int) - shop.PLAIN).max(axis=-1) <= 2)
                what = chance.randrange(4)
                if what == 0 and ground.mean() > 0.5:
                    box[~ground] = chance.choice([drawn.WHITE, (shop.INK,) * 3])
                    box[ground] = chance.choice(shop.SELECTED)
                elif what == 1 and ground.mean() > 0.5:
                    box[plain_view.DIVIDER + chance.choice([-1, 0, 1, 1, 2]), 2:-2] = plain_view.DIVIDER_COLOUR
            over = pixels[top + shop.PITCH - 3:top + 2 * shop.PITCH - 3, left - 4:left + plain_view.TEXT_LEFT + wide + 6].copy()
            under = pixels[top + shop.ROWS * shop.PITCH - 3:][:shop.PITCH, left - 4:left - 4 + over.shape[1]]
            under[:] = over[:under.shape[0]]
    return pixels


def _picture(panel: str, system: str, size: str, over: tuple[str, int, int] | None = None, dressed: random.Random | None = None) -> tuple[dict[str, Any], Any, np.ndarray]:
    pixels, place, (left, top, width, height) = drawn.panel(panel)
    if dressed is not None:
        pixels = _dressed(dressed, pixels, place, panel)
        if panel == "player_shop" and dressed.random() < 0.3:  # the picture ends where a piece ends
            pixels = pixels[:, :(left + width + 1) // 2 * 2]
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


LIMITS = [5.0, 5.0, 5.0, 8.0, plain_view.LIGHT]
CHANNELS = [plain_view.GAP_CHANNEL, plain_view.CHANNEL, 90, 160]
WEIGHTS = np.array([0.114, 0.587, 0.299])


def _close_to_a_limit(chance: random.Random, base: list[int]) -> list[int]:
    """A colour that is only just near this one, or only just not: by its brightness, or by its channel farthest off while its brightness is nearly the same."""
    off = np.array([[chance.randint(-9, 9) for _ in range(3)] for _ in range(60)])
    if chance.random() < 0.5:
        limit = chance.choice(LIMITS)
        best = min(off, key=lambda one: abs(abs(float(one @ WEIGHTS)) - limit))
    else:
        most = chance.choice(CHANNELS) + chance.choice([0, 0, 1, 1, -1])
        blue = most * chance.choice([-1, 1])
        best = min(([blue, green, red] for green in range(-40, 41) for red in (-most // 2, most // 2, round((-blue * 0.114 - green * 0.587) / 0.299))),
                   key=lambda one: abs(float(np.array(one) @ WEIGHTS)) + (1000 if max(map(abs, one)) != most else 0) + chance.random())
    return [min(max(int(value + more), 0), 255) for value, more in zip(base, best, strict=True)]


def _at_each_piece(chance: random.Random, whole: np.ndarray, parts: list[Any]) -> list[Change]:
    """One rectangle at each piece, each with an answer of its own: a short or a whole run along one of its lines, inside it, at its edge or in the gap beside it."""
    made = []
    for left, top, width, height in parts:
        if chance.random() < 0.5 and (height == 16 or width > 190):  # a dot of ink in a box with a number, or at the left end of a row's text
            ink = _close_to_a_limit(chance, [chance.choice([0, plain_view.shop.INK])] * 3)
            x = left + chance.randrange(width) if height == 16 else left + 1 + plain_view.TEXT_LEFT + chance.randrange(4)
            made.append([x, top + chance.randrange(height), 1, chance.choice([1, 1, 3]), ink])
            continue
        across = chance.random() < 0.5
        long, deep = (width, height) if across else (height, width)
        out = chance.choice([*range(-5, 8)])
        line = out if chance.random() < 0.5 else deep - 1 - out
        if chance.random() < 0.25:
            line = chance.randrange(deep)
        run = chance.choice([1, 1, 1, 2, 3, *range(2, plain_view.BREAK + 3), plain_view.BREAK, plain_view.BREAK + 1, long])
        start = chance.choice([-1, 0, 1, 2, 3, long - run - 3, long - run - 2, long - run - 1, long - run, chance.randrange(max(long, 1)), chance.randrange(max(long, 1))])
        thick = chance.choice([1, 1, 1, 2, 5])
        x, y = (left + start, top + line) if across else (left + line, top + start)
        x, y = min(max(x, 0), whole.shape[1] - 1), min(max(y, 0), whole.shape[0] - 1)
        roll = chance.random()
        base = whole[y, x].tolist() if roll < 0.6 else [int(value) for value in chance.choice(COLOURS)]
        colour = base if roll > 0.85 else _close_to_a_limit(chance, base) if roll > 0.1 else [min(value + 12, 255) for value in base]
        made.append([x, y, run if across else thick, thick if across else run, colour])
    return made


def _case(chance: random.Random, panel: str, system: str, size: str, over: tuple[str, int, int] | None, count: int, dressed: bool = False) -> Case:
    picture, place, whole = _picture(panel, system, size, over, chance if dressed else None)
    parts = _pieces(picture, panel, place.x, place.y, "crossover", [[]])[0]
    changes = [[], *(_change(chance, whole, parts) if number % 3 else _at_each_piece(chance, whole, parts) for number in range(count))]
    return "pieces", f"{panel}, {system}, {size}, {over}{', dressed' if dressed else ''}", {"picture": picture, "panel": panel, "x": place.x, "y": place.y, "letters": "crossover", "changes": changes}


def _at_the_edge(chance: random.Random, panel: str) -> Iterator[Case]:
    """The smallest picture in which a slot or a row is still found, and one that ends a pixel sooner: on the right, and below."""
    _, place, whole = _picture(panel, "windows", "normal")

    def shown(picture: np.ndarray) -> list[tuple[int, int, int, int]]:
        with extend._reading_as(True, "crossover"):
            return plain_view.pieces(picture, panel, place)

    part = chance.choice([one for one in shown(whole) if one[2:] == (34, 34) or one[2] > 190])
    for name, ends in (("right", lambda more: np.ascontiguousarray(whole[:, :part[0] + part[2] + more])), ("below", lambda more: np.ascontiguousarray(whole[:part[1] + part[3] + more]))):
        least = bisect.bisect_left(range(max(whole.shape)), True, key=lambda more, ends=ends: part in shown(ends(more)))
        for more in (least - 1, least):
            picture = ends(more)
            packed = base64.b64encode(zlib.compress(picture.tobytes(), 9)).decode()
            yield "pieces", f"{panel}, cut on the {name}, {more}", {"picture": {"zlib": packed, "shape": list(picture.shape), "kind": "u1"}, "panel": panel, "x": place.x, "y": place.y, "letters": "crossover", "changes": [[]]}


def random_cases(chance: random.Random, count: int) -> Iterator[Case]:
    for _ in range(count):
        over = (chance.choice([*drawn.OVER]), chance.randrange(-100, 500), chance.randrange(-100, 400)) if chance.random() < 0.5 else None
        function, name, arguments = _case(chance, chance.choice([*drawn.PIECES]), chance.choice([*drawn.SENDERS]), chance.choice(["normal", "double"]), over, 40, chance.random() < 0.6)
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
        yield _case(chance, panel, [*drawn.SENDERS][number % len(drawn.SENDERS)], "normal", None, 500)
        if panel != "status_bar":
            yield _case(chance, panel, "windows", "double", None, 700, True)
            yield from _at_the_edge(chance, panel)
