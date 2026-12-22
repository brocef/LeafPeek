"""A sample sheet of what the overlay's canvas can draw, with the running system's real canvas (overlay canvases item, plan step 5):

    python -m leafpeek.devtools.canvas_sample <file.png> [--scale 1.5] [--widths <file.json>]

It draws every new shape, each type step's face and weight, the marks, and a Korean and a Chinese line, over a dark and a light
ground, into a picture in memory, and saves it. It makes no window and looks for no game, so the Mac's sheet and Windows' can be
compared side by side. With `--widths`, it also writes the fixed texts' measured widths per type step: on the Mac, that file is
`tests/data/canvas-widths.json`, which tests/test_canvas_widths.py checks both systems against.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from leafpeek import look, platform
from leafpeek.frames import pictures
from leafpeek.overlay import Box, Dot, Line, Picture, RoundedBox, Text

COLUMN = 560  # each ground's width, in pixels of the game's picture
HEIGHT = 700
MARKS = "✓ ✕ ▲ ▼ ▸ ▾ − × ·"
KOREAN, CHINESE = "메이플스토리 월드 레벨 120", "枫之谷 商店 价格"
WIDTH_STEPS = ("body", "label", "chip", "title", "mono")  # criterion 8
WIDTH_TEXTS = ("LeafPeek", "Market Analyzer", "EXP 12,345,678 (45.67%)", "Meso 1,234,567,890", "Level 120 Hunter",
               "Snail Shell x 25", "Settings", "Shut down", "0123456789", "Price per unit: 1,250")


def generated() -> np.ndarray:
    """A made-up icon of 32 x 32 pixels: a ball of checks in two greens with a dark edge, on a half-clear shadow. No picture of the game."""
    down, across = np.mgrid[0:32, 0:32]
    ball, inner = (np.hypot(across - 15.5, down - 13.5) < radius for radius in (13, 11.5))
    pixels = np.zeros((32, 32, 4), np.uint8)
    pixels[np.hypot((across - 15.5) / 14, (down - 28) / 3) < 1] = (0, 0, 0, 128)
    pixels[ball] = (20, 40, 20, 255)
    pixels[inner] = np.where(((across + down) % 2 == 0)[..., None], (90, 200, 120, 255), (60, 150, 80, 255))[inner]
    return pixels


def sheet(dark: bool, left: float) -> list:
    """One ground's shapes, its top-left at (left, 0)."""
    ground, ink = (look.colour("canopy").hex, look.colour("vellum").hex) if dark else (look.colour("vellum").hex, look.colour("canopy").hex)
    bark, lantern, moss = look.colour("bark").hex, look.colour("lantern").hex, look.colour("moss").hex
    good = look.tone("good").colour.hex
    x, shapes = left + 16, [RoundedBox(left, 0, COLUMN, HEIGHT, ground)]

    def words(y, text, step="body", **given):
        found = look.step(step)
        shapes.append(Text(x + given.pop("indent", 0), y, text, given.pop("colour", ink), found.size, face=found.face,
                           weight=given.pop("weight", found.weight), backed=given.pop("backed", False), line=found.line, **given))

    words(10, "Surfaces: surface, button, chip corners; the mark", "title")
    for i, kind in enumerate(("surface", "button", "chip")):
        corners = look.corners(kind)
        shapes.append(RoundedBox(x + 150 * i, 36, 130, 50, look.colour("understory").hex, 0.9, corners.large, corners.small, bark, look.BORDER))
    mark = look.corners("mark")
    shapes += [RoundedBox(x + 460, 40, 24, 24, ground, 1, mark.large, mark.small, good, 2)]
    shapes += [Dot(x + 466 + 6 * i, 52, 3, good) for i in range(3)]
    shapes.append(RoundedBox(x, 96, 200, 30, lantern, 0.4, 10, 2))
    words(100, "a see-through surface (0.4)", indent=8)
    words(140, "Dots and rings: on, off, folded", "title")
    words(140, "A picture", "title", indent=440)
    for i, given in enumerate((dict(fill=good), dict(ring=moss, ring_width=1.5), dict(fill=good, ring=ink, ring_width=1.5))):
        shapes.append(Dot(x + 10 + 30 * i, 176, 7, **given))
        shapes.append(Dot(x + 130 + 40 * i, 176, 14, **given))
    shapes += [Picture(x + at, y, side, side, generated()) for at, y, side in ((280, 156, 20), (320, 150, 32), (370, 146, 48))]
    words(196, "Outlines and lines: 1, 2, dashed, thickness None", "title")
    shapes += [Box(x, 224, 100, 40, lantern, look.OUTLINES[0]), Box(x + 120, 224, 100, 40, lantern, look.OUTLINES[1]),
               Box(x + 240, 224, 100, 40, look.tone("remembered").colour.hex, None, 3), Box(x + 360, 224, 100, 40, ink)]
    shapes += [Line(x, 280 + 8 * i, x + 460, 280 + 8 * i, ink, thickness, dash) for i, (thickness, dash) in
               enumerate(((None, 0), (1, 0), (2, 0), (3, 0), (None, 3), (2, 4)))]
    words(336, "Type steps", "title")
    y = 360
    for step in ("caption", "small", "body", "label", "chip", "title", "figure", "mono"):
        found = look.step(step)
        words(y, f"{step}: {found.size} on {found.line}, {found.face} {found.weight} — EXP 1,234,567", step)
        y += found.line + 2
    for face in ("system", "mono"):
        for i, weight in enumerate((400, 500, 600, 700)):
            shapes.append(Text(x + 130 * i, y + 4, f"{face} {weight}", ink, 13, face=face, weight=weight, backed=False, line=18))
        y += 22
    words(y + 6, f"Marks: {MARKS}")
    words(y + 28, KOREAN)
    words(y + 50, CHINESE)
    shapes.append(Text(x, y + 74, "a backed text in its line (body)", "#ffffff", 12, face="system", weight=400, line=16))
    shapes.append(Text(x + COLUMN - 32, y + 74, "right-aligned", ink, 12, right=True, face="system", weight=600, backed=False, line=16))
    return shapes


def shapes() -> list:
    return sheet(True, 0) + sheet(False, COLUMN)


def _canvas():
    found = platform.drawing_in_memory()
    if found is None:
        raise SystemExit("the sample sheet needs the Mac's or Windows' canvas")
    return found


def picture(scale: float) -> np.ndarray:
    """The sheet as (height, width, 4) blue, green, red, alpha, drawn by this system's canvas."""
    return _canvas().sample_picture(shapes(), (round(2 * COLUMN * scale), round(HEIGHT * scale)), scale)


def widths() -> dict:
    """Each fixed text's width per type step, in pixels of the game's picture at scale 1, as this system's canvas measures it."""
    asked = [(words, look.step(name).face, look.step(name).weight, look.step(name).size) for name in WIDTH_STEPS for words in WIDTH_TEXTS]
    found = iter(_canvas().text_widths(asked))
    steps = {}
    for name in WIDTH_STEPS:
        step = look.step(name)
        steps[name] = {"size": step.size, "face": step.face, "weight": step.weight,
                       "widths": {words: round(next(found), 2) for words in WIDTH_TEXTS}}
    return {"measured on": platform.system_name(), "steps": steps}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m leafpeek.devtools.canvas_sample", description=__doc__.splitlines()[0])
    parser.add_argument("picture", type=Path, help="where to save the sheet (.png)")
    parser.add_argument("--scale", type=float, default=1.0, help="screen pixels per pixel of the game's picture")
    parser.add_argument("--widths", type=Path, help="also write the fixed texts' widths per type step to this .json file")
    given = parser.parse_args(argv)
    pictures.write(given.picture, picture(given.scale))
    if given.widths is not None:
        given.widths.write_text(json.dumps(widths(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
