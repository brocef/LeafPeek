"""Writes Python's answers for the overlay's part of LeafPeek in Rust on Windows: rust/books/windows.jsonl.gz, packed with gzip (the form is in tools/answers.py).

    python tools/answers_windows.py          writes the book; on Windows
    python tools/answers_windows.py check    says whether Python still gives the book's answers, and writes nothing

Of a picture the book holds a checksum of its pixels. Most are drawn with made-up letters, whose width and ink are worked out from the text, so they can be
compared on any computer. What GDI measures and draws is compared only under the version of Windows that the first line names, since the fonts are its own.

Everything is drawn into pictures in memory. No window is opened, and nothing is asked about any window: what lies above the game is made up."""

from __future__ import annotations

import dataclasses
import gzip
import hashlib
import json
import platform as system_platform
import random
import sys
import types
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

from answers import BOOKS, head, line, written  # noqa: E402
from answers_shapes import drawings, shape_of  # noqa: E402
from leafpeek.devtools import canvas_sample  # noqa: E402
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, ScrollArea, Text  # noqa: E402
from leafpeek.platform.base import Rect  # noqa: E402
from leafpeek.platform.win import controls, drawing, overlay, stacking  # noqa: E402

BOOK = BOOKS / "windows.jsonl.gz"
Case = tuple[str, dict[str, Any], Any]  # the function, its arguments in the book's form, and Python's answer


# Letters that are worked out from the text, the same in Rust (`Made` in rust/dev/src/windows.rs)


def measure(text: str, font: drawing.Font, size: int) -> tuple[int, int]:
    name, weight = drawing.at_size(font, size)
    return sum((ord(letter) * 7 + weight // 100 + len(name)) % size + 1 for letter in text), size + size // 4


def coverage(text: str, font: drawing.Font, size: int) -> np.ndarray:
    width, height = measure(text, font, size)
    columns, rows = np.arange(width + 2 * drawing.overhang(size)), np.arange(height)
    return ((columns[None, :] * 37 + rows[:, None] * 11 + len(text) * 5 + size) % 256).astype(np.uint8)


def checksum(picture: np.ndarray) -> str:
    return hashlib.sha256(picture.tobytes()).hexdigest()


def painted(kind: str, shapes: list, size: tuple[int, int], scale: float, letters: tuple, **where: Any) -> np.ndarray:
    if kind == "drawing":
        return drawing.picture(shapes, size, scale, *letters, **where)
    return drawing.controls(shapes, size, scale, *letters, overlay.DRAG_FLOOR if kind == "dragging" else 0, **where)


def some_shapes(random_: random.Random, icon: np.ndarray, number: int) -> list:
    """Shapes of every kind that draws, some of them partly or wholly beyond the picture's edges."""
    def at(low: float, high: float) -> float:
        return random_.choice((round, lambda value: round(value * 4) / 4, float))(random_.uniform(low, high))

    def colour() -> str:
        return f"#{random_.randrange(1 << 24):06x}"

    def opacity() -> float:
        return random_.choice((1, 1, 0.5, random_.random(), 0))

    def one() -> Any:
        x, y, width, height = at(-20, 130), at(-20, 90), at(0, 90), at(0, 60)
        stroke = {"thickness": random_.choice((None, None, 1, 2, at(0, 5))), "dash": random_.choice((0, 0, 3, at(0, 7))), "opacity": opacity()}
        return random_.choice((
            lambda: Box(x, y, width, height, colour(), **stroke),
            lambda: Line(x, y, at(-20, 130), at(-20, 90), colour(), **stroke),
            lambda: Text(x, y, random_.choice(("", "a", "Meso 1,234", "✓ 枫 é")), colour(), random_.choice((10, 12, 13.5, 20)), random_.random() < 0.3, random_.choice((None, colour())),
                         face=random_.choice(("system", "mono")), weight=random_.choice((100, 400, 500, 600, 650, 700, 900)), backed=random_.random() < 0.6,
                         line=random_.choice((0, 0, at(0, 30))), opacity=opacity()),
            lambda: RoundedBox(x, y, width, height, random_.choice((None, colour(), colour())), opacity(), at(0, 40), at(0, 20), random_.choice((None, colour())), at(0, 6), opacity()),
            lambda: Dot(x, y, at(0, 40), random_.choice((None, colour())), opacity(), random_.choice((None, colour())), at(0, 6)),
            lambda: Picture(x, y, width, height, icon, opacity())))()

    return [one() for _ in range(number)]


def nothing(*_: object) -> None:
    pass


def with_buttons(random_: random.Random, icon: np.ndarray) -> list:
    """Buttons, scroll areas and a dialog that lie over each other."""
    def button(x: float, y: float) -> Button:
        drawn = tuple(dataclasses.replace(shape, **{"x": x + shape.x / 3, "y": y + shape.y / 3}) for shape in some_shapes(random_, icon, 3) if not isinstance(shape, Line))
        return Button(x, y, random_.uniform(5, 60), random_.uniform(5, 25), random_.choice(("", "Stop", "A longer text")), nothing, random_.choice((10, 12, 15)),
                      detail=random_.choice(("", "", "on")), face=random_.choice(("system", "mono")), weight=random_.choice((500, 600, 700)), drawn=drawn if random_.random() < 0.5 else ())

    def place() -> tuple[float, float]:
        return round(random_.uniform(-10, 110) * 2) / 2, round(random_.uniform(-10, 80) * 2) / 2

    shapes: list = [button(*place()) for _ in range(random_.randrange(5))]
    shapes += [ScrollArea(*place(), random_.uniform(10, 70), random_.uniform(10, 50), nothing) for _ in range(random_.randrange(3))]
    if random_.random() < 0.6:
        contents = (*some_shapes(random_, icon, 3), *(button(*place()) for _ in range(3)))
        shapes.append(Dialog(*place(), random_.uniform(20, 90), random_.uniform(20, 60), contents, random_.random() < 0.6))
    random_.shuffle(shapes)
    return shapes


def in_place(random_: random.Random, shape: Any, icon: np.ndarray) -> Any:
    """The same shape but for one field, which it has from another one of its kind."""
    while True:
        others = [*some_shapes(random_, icon, 6), *with_buttons(random_, icon)]
        for one in (one for one in others if type(one) is type(shape)):
            name = random_.choice([field.name for field in dataclasses.fields(one)])
            changed = dataclasses.replace(shape, **{name: getattr(one, name)})
            if overlay._look(changed) != overlay._look(shape):
                return changed


SCALES = (1.0, 1.5, 2.0, 1.3177083333333333, 0.75)


def picture_cases() -> Iterator[Case]:
    made = (measure, coverage)

    def drawn(kind: str, shapes: list, size: tuple[int, int], scale: float, letters: str) -> Case:
        if letters == "gdi":
            text = overlay._memory_text()
            try:
                answer = checksum(painted(kind, shapes, size, scale, (text.measure, text.coverage)))
            finally:
                text.close()
        else:
            answer = checksum(painted(kind, shapes, size, scale, made))
        return "drawn", {"kind": kind, "shapes": [shape_of(one) for one in shapes], "size": list(size), "scale": scale, "letters": letters}, answer

    for kind, content, width, height, scale, per_point in drawings():  # those of the Mac's book
        if kind == "sheet":
            yield drawn("drawing", canvas_sample.shapes(), (width, height), scale, "made")
            yield drawn("drawing", canvas_sample.shapes(), (width, height), scale, "gdi")
        elif kind == "shapes":
            yield drawn("drawing", content, (width, height), scale, "made")
            if any(isinstance(shape, Text) for shape in content):
                yield drawn("drawing", content, (width, height), scale, "gdi")
        elif content is not None and per_point == 1:
            for given in ("controls", "dragging"):
                yield drawn(given, [content], (round(420 * scale), round(280 * scale)), scale, "made")
            yield drawn("controls", [content], (round(420 * scale), round(280 * scale)), scale, "gdi")

    # Outlines of a single row or column, whose sides lie on each other: each pixel once, and the dashes counted along it once
    for scale in SCALES:
        flat = [Box(4 + 25 * place, 5 + 12 * row, *sides, "#40c080", thickness=1, dash=dash, opacity=0.5)
                for row, sides in enumerate(((0, 9), (1, 9), (14, 0), (14, 1), (1, 1), (2, 9))) for place, dash in enumerate((0, 1, 2, 3.5))]
        yield drawn("drawing", flat, (round(120 * scale), round(80 * scale)), scale, "made")

    icon = np.random.default_rng(8).integers(0, 256, (12, 9, 4), dtype=np.uint8)
    for seed in range(240):
        random_ = random.Random(f"picture {seed}")
        scale = SCALES[seed % len(SCALES)]
        size = (round(120 * scale), round(80 * scale))
        kind = ("drawing", "controls", "dragging")[seed % 3]
        shapes = some_shapes(random_, icon, 8) if kind == "drawing" else with_buttons(random_, icon)
        yield drawn(kind, shapes, size, scale, "made")
        # A second drawing into the first one's picture: only what changed is painted
        after = [shape for shape in shapes if random_.random() < 0.8]
        if random_.random() < 0.7:
            after.insert(random_.randrange(len(after) + 1), (some_shapes(random_, icon, 1) if kind == "drawing" else [Button(30.5, 20, 40, 15, "New", nothing)])[0])
        changed, rects = drawing.compare(shapes, drawing.rects(shapes, scale, measure), after, scale, measure, lambda one, other: overlay._look(one) == overlay._look(other))
        found = painted(kind, shapes, size, scale, made)
        if changed is not None:
            painted(kind, after, size, scale, made, into=found, area=changed)
        given = {"kind": kind, "before": [shape_of(one) for one in shapes], "after": [shape_of(one) for one in after], "size": list(size), "scale": scale}
        yield "again", given, {"changed": changed, "rects": rects, "picture": checksum(found)}

    other = np.random.default_rng(9).integers(0, 256, (12, 9, 4), dtype=np.uint8)
    for seed in range(300):
        # One shape stays in its place in the list and looks otherwise: a button's text or weight, a dialog's frame or contents, a picture's pixels
        random_ = random.Random(f"in place {seed}")
        scale, kind = SCALES[seed % len(SCALES)], ("drawing", "controls")[seed % 2]
        size = (round(120 * scale), round(80 * scale))
        shapes = some_shapes(random_, icon, 6) if kind == "drawing" else with_buttons(random_, icon)
        if not shapes:
            continue
        place = random_.randrange(len(shapes))
        after = [*shapes[:place], in_place(random_, shapes[place], other), *shapes[place + 1:]]
        changed, rects = drawing.compare(shapes, drawing.rects(shapes, scale, measure), after, scale, measure, lambda one, other: overlay._look(one) == overlay._look(other))
        found = painted(kind, shapes, size, scale, made)
        if changed is not None:
            painted(kind, after, size, scale, made, into=found, area=changed)
        given = {"kind": kind, "before": [shape_of(one) for one in shapes], "after": [shape_of(one) for one in after], "size": list(size), "scale": scale}
        yield "again", given, {"changed": changed, "rects": rects, "picture": checksum(found)}

    texts = (*canvas_sample.WIDTH_TEXTS, canvas_sample.MARKS, canvas_sample.KOREAN, canvas_sample.CHINESE, "", " ", "a ", "a\nbc", "👍", "✓ 枫 é")
    for text in texts:
        asked = [(text, face, weight, size) for face in ("system", "mono") for weight in (400, 500, 650, 700) for size in (10.0, 12.0, 13.5, 14.0, 24.0)]
        yield "text_widths", {"texts": asked}, overlay.text_widths(asked)


def mouse_cases() -> Iterator[Case]:
    words = {"press": "Press", "move": "Move", "release": "Release", "end": "End", "drop": "Nothing", None: "Nothing"}
    for message in (*range(0x0200, 0x0210), 0x0214, 0x0215, 0x0216):
        for keys, active in ((0, False), (0, True), (1, False), (1, True), (0x780001, True), (0x780002, True)):
            answer = "Turn" if message == controls.WM_MOUSEWHEEL else words[controls.action(message, keys & 0xFFFF, active)]
            yield "meaning", {"message": message, "keys": keys, "dragging": active}, answer
    for word in (0, 0x00780000, 0xFF880000, 0x003C0004, 0x7FFF0000, 0x80000000, 0xFFFF0001):
        yield "steps", {"word": word}, controls.wheel_steps(word)
    icon = np.zeros((2, 2, 4), np.uint8)
    for seed in range(60):
        random_ = random.Random(f"mouse {seed}")
        shapes, scale = with_buttons(random_, icon), SCALES[seed % len(SCALES)]
        points = [[random_.randrange(-5, round(130 * scale)), random_.randrange(-5, round(90 * scale))] for _ in range(60)]
        edges = [drawing.rect_of(shape, scale) for shape in shapes]
        points += [[x, y] for left, top, right, bottom in edges for x in (left - 1, left, right - 1, right) for y in (top - 1, top, bottom - 1, bottom)]
        shown = [shape_of(shape) for shape in shapes]

        def on(x: int, y: int) -> list | None:
            hit = controls.hit(shapes, x, y, scale)
            return [hit.x, hit.y, hit.text] if isinstance(hit, Button) else None

        def turned(x: int, y: int) -> list | None:
            area = controls.wheel_at(shapes, x, y, scale)
            return None if area is None else [area.x, area.y]

        yield "buttons_at", {"shapes": shown, "points": points, "scale": scale}, [on(*point) for point in points]
        yield "scrolls_at", {"shapes": shown, "points": points, "scale": scale}, [turned(*point) for point in points]


def stacking_cases() -> Iterator[Case]:
    """What the canvas does with its two windows, 1 (the drawing) and 2 (the controls), over the game, 100, when these windows lie above it."""
    game = Rect(100, 50, 800, 600)

    def did(above: list[stacking.Above], topmost: bool) -> list:
        canvas, done = overlay.WinCanvas.__new__(overlay.WinCanvas), []
        order = [100, *(window.handle for window in above)]
        by_handle = {window.handle: window for window in above}
        user = types.SimpleNamespace(GetWindow=lambda handle, _: order[order.index(handle) + 1] if handle != order[-1] else 0, IsWindow=lambda _: True)
        canvas._sys = types.SimpleNamespace(user=user, last_error=lambda: 0)
        canvas._own, canvas._told_walk = {1, 2}, False
        canvas._drawing, canvas._controls = types.SimpleNamespace(handle=1), types.SimpleNamespace(handle=2)
        canvas._read = by_handle.__getitem__
        canvas._topmost = lambda handle: topmost if handle == 100 else handle in by_handle and by_handle[handle].topmost
        canvas._act = lambda verb, target, after, *_: done.append([verb, target, after]) or True
        canvas._stack(100, game)
        return done

    names = {(): "Stay", (-1, -1): "Topmost"}
    for seed in range(4000):
        random_ = random.Random(f"stack {seed}")
        rects = (None, Rect(0, 0, 2000, 1000), Rect(100, 50, 800, 600), Rect(0, 0, 107, 900), Rect(0, 0, 108, 58), Rect(0, 0, 900, 57), Rect(892, 642, 50, 50), Rect(893, 60, 50, 50))
        few = random_.choice((0.0, 0.1, 0.3))
        above = [stacking.Above(handle, visible=random_.random() > few, minimized=random_.random() < few, cloaked=random_.random() < few, click_through=random_.random() < few,
                                topmost=random_.random() < 0.4, rect=random_.choice(rects), overlay=random_.random() < 0.25) for handle in range(3, 3 + random_.randrange(4))]
        above = [window if window.visible else stacking.Above(window.handle, visible=False) for window in above]  # of a hidden one nothing more is read
        ours_topmost = random_.random() < 0.5
        # Before they are first shown they are hidden, and count all the same
        ours = [stacking.Above(handle, visible=seed % 8 > 0, topmost=ours_topmost if random_.random() < 0.9 else not ours_topmost) for handle in ((1, 2) if random_.random() < 0.8 else (2, 1))]
        if random_.random() < 0.5:
            where = random_.choice((0, 0, random_.randrange(len(above) + 1)))
            above[where:where] = ours
        else:
            for window in ours:
                above.insert(random_.randrange(len(above) + 1), window)
        topmost = random_.random() < 0.3
        done = did(above, topmost)
        after = tuple(one[2] for one in done)
        if after in names:
            answer: Any = names[after]
        else:
            other = done[0][2]
            assert done[0][1] == 2 and done[-1] == ["place", 1, 2] and done[1:-1] in ([], [["place", 2, -2]])
            answer = {"BeneathThenOrdinary" if len(done) == 3 else "Beneath": other}
        yield "moved", {"above": [{**dataclasses.asdict(window), "own": window.handle in (1, 2)} for window in above], "game": dataclasses.asdict(game), "topmost": topmost}, answer

    chains = [[1], [1, 2, 3], [1, 2, 3, 2], [1, 1], list(range(1, 1001)), list(range(1, 1002)), list(range(1, 1003)), list(range(1, 1500))]
    for chain in chains:
        for there in (True, False):
            following = dict(zip(chain, chain[1:]))
            found, complete = stacking.walk(1, lambda handle: following.get(handle, 0), lambda _: there)
            yield "walk", {"chain": chain, "there": there}, found if complete else None


def lines() -> Iterator[str]:
    first = json.loads(head("functions"))
    yield line({**first, "windows": system_platform.version()})
    numbers: dict[str, int] = {}
    for cases in (picture_cases(), mouse_cases(), stacking_cases()):
        for function, arguments, answer in cases:
            numbers[function] = numbers.get(function, 0) + 1
            yield line({"function": function, "case": numbers[function], "arguments": written(arguments), "answer": written(answer)})


def main() -> int:
    if sys.platform != "win32":
        print("The book of Windows is written on Windows.")
        return 1
    if sys.argv[1:] == ["check"]:
        old, new = gzip.decompress(BOOK.read_bytes()).decode().splitlines(keepends=True)[1:], list(lines())[1:]
        differ = abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new))
        print(f"{BOOK.name}: {len(old)} answers, {differ} differ")
        return int(differ > 0)
    found = list(lines())
    BOOK.write_bytes(gzip.compress("".join(found).encode(), 9, mtime=0))
    print(f"{BOOK.name}: {len(found) - 1} answers, {BOOK.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
