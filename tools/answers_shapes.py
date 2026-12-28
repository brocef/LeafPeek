"""What the books of the Mac's and Windows' canvases draw (tools/answers_mac.py, tools/answers_windows.py), and how they hold a shape. It asks nothing of
any system."""

from __future__ import annotations

import dataclasses
import itertools
from collections.abc import Iterator
from typing import Any

import numpy as np

from leafpeek.devtools import canvas_sample
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, Text


def shape_of(shape: Any) -> dict[str, Any]:
    """A shape as the book holds it: its class, and its fields without the functions. Every number has a fraction, as Rust's have. `shape` is one, or a class with
    what it is given."""
    if isinstance(shape, tuple):
        kind, given = shape
        defaults = {field.name: field.default for field in dataclasses.fields(kind) if field.default is not dataclasses.MISSING}
        fields = {**defaults, **given}
    else:
        kind, fields = type(shape), {field.name: getattr(shape, field.name) for field in dataclasses.fields(shape)}

    def value(name: str, one: Any) -> Any:
        if name in ("drawn", "contents"):
            return [shape_of(inner) for inner in one]
        return one if isinstance(one, bool) or name == "weight" or not isinstance(one, int) else float(one)

    return {"shape": kind.__name__, **{name: value(name, one) for name, one in fields.items() if name not in ("action", "drag", "wheel")}}


def drawings() -> Iterator[tuple[str, Any, int, int, float, int]]:
    """What is drawn: the view, what it shows, its width and height in points, the scale, and the pixels of a point."""
    def nothing(*_: object) -> None:
        pass

    icon = np.random.default_rng(8).integers(0, 256, (32, 32, 4), dtype=np.uint8)
    icon[1], icon[2, :, 3], icon[3:20, :, 3] = 0, 128, 255
    red, blue = "#c03020", "#2050f0"
    alone: list[Any] = [
        Box(5, 6, 30, 20), Box(5.25, 6.5, 30.3, 20.7, red, opacity=0.4), Box(5, 6, 0, 0), Box(-5, -5, 100, 20),
        *(Box(5, 6, 30, 20, blue, thickness, dash) for thickness, dash in ((1, 0), (2, 0), (1.5, 0), (3, 0), (0, 0), (0.4, 0), (1.49, 0), (2.49, 0), (0.98, 0), (None, 3), (2, 4), (1.5, 2.5))),
        Line(3, 4, 40, 4), Line(3, 4, 40, 30, red, opacity=0.5), *(Line(3, 10, 45, 10, red, thickness, dash) for thickness, dash in ((1, 0), (2, 0), (2.5, 0), (None, 3), (3, 2), (0, 3))),
        Line(3, 4, 40, 30, blue, 2, 5, 0.7), Line(9, 9, 9, 9, blue, 2),
        RoundedBox(4, 5, 40, 20, red), RoundedBox(4, 5, 40, 20, red, 0.4, 10, 2), RoundedBox(4, 5, 40, 20, red, 1, 10, 2, "#ffffff", 1), RoundedBox(4, 5, 40, 20, None, 1, 10, 2, "#ffffff", 1.5, 0.6),
        RoundedBox(4, 5, 40, 20, red, 1, 100, 100, blue, 2), RoundedBox(4, 5, 40, 20, red, 1, 6, 0, blue, 50), RoundedBox(4, 5, 40, 20, red, 0, 6, 0, blue, 0), RoundedBox(4, 5, 40, 20, red, 1, 1, 1, blue, 4),
        RoundedBox(4, 5, 0, 20, red), RoundedBox(4, 5, 40, 0, red), *(RoundedBox(4, 5, 40, 20, **{"fill": red, "border": blue, "large": 4, "small": 2, **few}) for few in ({"opacity": 0.02}, {"border_width": 0.02}, {"border_opacity": 0.02}, {"large": 0.02}, {"small": 0.52})),
        RoundedBox(4, 5, 0.03, 20, red), RoundedBox(4, 5, 40, 0.03, red), RoundedBox(4.3, 5.7, 20.2, 11.1, red, 0.9, 3.3, 1.1, blue, 0.7, 0.9), RoundedBox(4, 5, 40, 20, red, 1, 3, 3, blue, 1, 0),
        Dot(20, 20, 7, red), Dot(20, 20, 7, None, 1, "#ffffff", 1.5), Dot(20.5, 20.25, 7.5, "#000000", 0.6, "#ffffff", 1.5), Dot(20, 20, 0, red), Dot(20, 20, 7, red, 0), Dot(20, 20, 7), Dot(20, 20, 6, red, 1, blue, 9),
        Dot(20, 20, 6, red, 1, blue, 0),
        Dot(20, 20, 7, red, 0.02), Dot(20, 20, 0.06, red), Dot(20, 20, 6, red, 1, blue, 0.02), Picture(4, 5, 32, 32, icon, 0.02), Picture(4.49, 5.49, 20, 20, icon), Picture(4.33, 5.33, 20.16, 20.16, icon),
        Picture(4, 5, 32, 32, icon), Picture(4, 5, 20, 20, icon), Picture(4.4, 5.6, 20, 20, icon, 0.4), Picture(5, 5, 0.2, 10, icon), Picture(5, 5, 0, 10, icon), Picture(5, 5, 9, 9, icon, 0), Picture(40, 30, 32, 32, icon),
        Text(4, 4, "0%", "#000000", 20, background="#ffffff"), Text(4, 4, "0%", "#000000", 20), Text(4, 4, "Ag 12,345"), Text(50, 4, "right", red, 12, True), Text(4, 4, ""),
        Text(4, 4, "ab", red, 14, opacity=0.5), Text(4, 4, "ab", red, 14, opacity=0.5, background="#ffffff"), Text(4, 4, "ab", red, 14, line=20), Text(4, 4, "ab", red, 14, line=20, background="#ffffff", opacity=0.8),
        Text(50, 4, "ab", red, 14, True, line=9), Text(4, 4, "ab", red, 10, line=40), Text(4, 4, "ab", red, 10, line=36, backed=False), Text(4, 4, "ab", red, 14, line=0.02), Text(4, 4, "ab", red, 14, backed=False), Text(4, 4, "메이플 枫 ✓▲", red, 13, face="system"), Text(4, 4, "a\nb", red, 10), Text(4, 4, "👍 é", red, 13),
        *(Text(4.5, 4.25, "Wx 1,0", red, 13, face=face, weight=weight, backed=False, line=18) for face in ("system", "mono") for weight in (100, 499, 500, 599, 600, 650, 699, 700, 900)),
        Text(4, 4, "medium", red, 13, face="mono", weight=500, line=0, opacity=0.999), Text(4, 4, "tiny", red, 0.5),
    ]
    for shape, scale in itertools.product(alone, (1.0, 1.5)):
        yield "shapes", [shape], 64, 48, scale, 1
    for shape in alone[::3]:
        yield "shapes", [shape], 64, 48, 1.3177083333333333, 2  # as a browser's picture, on a Retina screen
    ground = RoundedBox(0, 0, 64, 48, "#f4f0e0")
    yield "shapes", [ground, Picture(4, 5, 32, 32, icon), Picture(20, 10, 32, 32, icon, 0.4), Text(4, 30, "over", red)], 64, 48, 1.0, 1
    yield "shapes", [], 8, 8, 1.0, 1
    for scale in (1.0, 1.5, 2.0):
        yield "sheet", None, round(2 * canvas_sample.COLUMN * scale), round(canvas_sample.HEIGHT * scale), scale, 1

    given = {"x": 300, "y": 200, "width": 60, "height": 20, "action": nothing}
    drawn = (RoundedBox(300, 200, 60, 20, "#405060", 1, 10, 10), Dot(350, 210, 7, "#40ff80"), Picture(310, 204, 16, 16, icon), Text(302, 202, "ab", backed=False))
    buttons = [Button(**given, text="Stop"), Button(**given, text="Stop", detail="on"), Button(**given, text="", detail="on"), Button(**given, text="A longer text than fits", size=15),
               Button(**given, text="Ab", face="mono", weight=700), Button(**given, text="Stop", drawn=drawn), Button(**given, text="", drawn=(RoundedBox(300, 200, 60, 20),)), None]
    for button, (scale, per_point) in itertools.product(buttons, ((1.0, 1), (1.5, 1), (1.0, 2))):
        yield "button", button, round(60 * scale), round(20 * scale), scale, per_point
    tall = {**given, "height": 60}
    for button in (Button(**tall, text="Stop"), Button(**tall, text="Stop", detail="on")):
        yield "button", button, 60, 60, 1.0, 1
    contents = (Button(**given, text="not drawn here"), Text(305, 230, "Plugins", "#ffffff", 12), Dot(350, 230, 9, "#40ff80"), Box(310, 210, 30, 10), Line(300, 200, 400, 260))
    for framed, (scale, per_point) in itertools.product((True, False), ((1.0, 1), (1.5, 1), (1.0, 2))):
        yield "dialog", Dialog(300, 200, 100, 60, contents, framed), round(100 * scale), round(60 * scale), scale, per_point
