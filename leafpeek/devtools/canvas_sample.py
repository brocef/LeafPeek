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
import sys
from pathlib import Path

import numpy as np

from leafpeek import look
from leafpeek.overlay import Box, Dot, Line, RoundedBox, Text

COLUMN = 560  # each ground's width, in pixels of the game's picture
HEIGHT = 700
MARKS = "✓ ✕ ▲ ▼ ▸ ▾ − × ·"
KOREAN, CHINESE = "메이플스토리 월드 레벨 120", "枫之谷 商店 价格"
WIDTH_STEPS = ("body", "label", "chip", "title", "mono")  # criterion 8
WIDTH_TEXTS = ("LeafPeek", "Market Analyzer", "EXP 12,345,678 (45.67%)", "Meso 1,234,567,890", "Level 120 Hunter",
               "Snail Shell x 25", "Settings", "Shut down", "0123456789", "Price per unit: 1,250")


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
    for i, given in enumerate((dict(fill=good), dict(ring=moss, ring_width=1.5), dict(fill=good, ring=ink, ring_width=1.5))):
        shapes.append(Dot(x + 10 + 30 * i, 176, 7, **given))
        shapes.append(Dot(x + 130 + 40 * i, 176, 14, **given))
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


def picture(scale: float) -> np.ndarray:
    """The sheet as (height, width, 4) blue, green, red, alpha, drawn by this system's canvas."""
    width, height = round(2 * COLUMN * scale), round(HEIGHT * scale)
    if sys.platform == "darwin":
        return _mac(width, height, scale)
    if sys.platform == "win32":
        return _windows(width, height, scale)
    raise SystemExit("the sample sheet needs the Mac's or Windows' canvas")


def _mac(width: int, height: int, scale: float) -> np.ndarray:
    import AppKit

    from leafpeek.platform.mac.overlay import OverlayView

    view = OverlayView.alloc().initWithFrame_(((0, 0), (width, height)))
    view.shapes, view.scale = tuple(shapes()), scale
    bitmap = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, width, height, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)  # the view is flipped: rows come out top to bottom
    rows = np.frombuffer(bytes(bitmap.bitmapData()), np.uint8).reshape(height, bitmap.bytesPerRow())[:, :width * 4]
    return rows.reshape(height, width, 4)[..., [2, 1, 0, 3]].copy()


def _windows(width: int, height: int, scale: float) -> np.ndarray:
    from leafpeek.platform.win import _own_windows, drawing
    from leafpeek.platform.win.overlay import GdiText

    text = GdiText(_own_windows.gdi32(), _own_windows.structures())  # a drawing context in memory: no window
    try:
        return drawing.picture(shapes(), (width, height), scale, text.measure, text.coverage)
    finally:
        text.close()


def widths() -> dict:
    """Each fixed text's width per type step, in pixels of the game's picture at scale 1, as this system's canvas measures it."""
    if sys.platform == "darwin":
        from leafpeek.platform.mac import overlay

        def measure(words: str, face: str, weight: int, size: float) -> float:
            return overlay.measure(words, face, weight, size)
    elif sys.platform == "win32":
        from leafpeek.platform.win import _own_windows, drawing
        from leafpeek.platform.win.overlay import GdiText

        text = GdiText(_own_windows.gdi32(), _own_windows.structures())

        def measure(words: str, face: str, weight: int, size: float) -> float:
            return float(text.measure(words, drawing.font_for(face, weight), drawing.font_pixels(size, 1.0))[0])
    else:
        raise SystemExit("measuring needs the Mac's or Windows' canvas")
    steps = {}
    for name in WIDTH_STEPS:
        step = look.step(name)
        steps[name] = {"size": step.size, "face": step.face, "weight": step.weight,
                       "widths": {words: round(measure(words, step.face, step.weight, step.size), 2) for words in WIDTH_TEXTS}}
    return {"measured on": sys.platform, "steps": steps}


def save(pixels: np.ndarray, path: Path) -> None:
    import cv2

    if not cv2.imwrite(str(path), pixels):
        raise SystemExit(f"could not write {path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m leafpeek.devtools.canvas_sample", description=__doc__.splitlines()[0])
    parser.add_argument("picture", type=Path, help="where to save the sheet (.png)")
    parser.add_argument("--scale", type=float, default=1.0, help="screen pixels per pixel of the game's picture")
    parser.add_argument("--widths", type=Path, help="also write the fixed texts' widths per type step to this .json file")
    given = parser.parse_args(argv)
    save(picture(given.scale), given.picture)
    if given.widths is not None:
        given.widths.write_text(json.dumps(widths(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
