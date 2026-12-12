"""The overlay's pictures on Windows, as NumPy arrays (part 3, spec decision 1). Pure: no Windows call, so it runs and is tested on
any computer.

A layered window is handed its whole picture as a bitmap with an alpha (see-through) value per pixel, in **premultiplied** colour:
each of blue, green and red already multiplied by the alpha, so that no colour value is ever above its alpha. The pictures here
are `uint8` arrays of shape (height, width, 4) in that order: blue, green, red, alpha.

Shapes are placed in pixels of the game's picture; `scale` is screen pixels per such pixel (the Mac's `_view.scale`). Text comes
from two functions the caller gives, since only Windows' GDI draws it: `measure(text, font, size) -> (width, height)` and
`coverage(text, font, size) -> uint8 array (height, width)`, how much of each pixel the letters cover (0 to 255).

When two shapes overlap, what is drawn later lies on top. Buttons follow the Mac (`MacCanvas._show_buttons`): the first in the
list lies highest, so they are painted last to first, and `TOP_FIRST` says so for the hit test.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from typing import Any

import numpy as np

from leafpeek.overlay import Box, Button, Dialog, Line, Text

Measure = Callable[[str, str, int], tuple[int, int]]
Coverage = Callable[[str, str, int], np.ndarray]

FIXED = "Consolas"  # a text's font, fixed width, as the Mac's monospaced font
PLAIN = "Segoe UI"  # a button's font, as the Mac's system font
BACKING = ("#000000", 0.65)  # behind a text without a background
BUTTON = ("#202830", 0.85)
DIALOG = ("#202830", 0.92)
BORDER = "#a0b0c0"
WHITE = "#ffffff"
MARGIN = 4  # pixels of the game's picture between a button's edge and its text, with a detail
TOP_FIRST = True  # of two overlapping buttons, the first in the list lies on top (as on the Mac)

Clip = tuple[int, int, int, int]  # left, top, right, bottom, in pixels of the bitmap; right and bottom are outside it


def _rgb(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def _within(clip: Clip, left: int, top: int, right: int, bottom: int) -> Clip | None:
    left, top, right, bottom = max(left, clip[0]), max(top, clip[1]), min(right, clip[2]), min(bottom, clip[3])
    return (left, top, right, bottom) if left < right and top < bottom else None


def _blend(target: np.ndarray, left: int, top: int, mask: np.ndarray, colour: str, alpha: float, clip: Clip) -> None:
    """Lays `colour` at `alpha` over the target where `mask` (0 to 1, its top-left at (left, top)) says, premultiplied "over".
    Only the part inside `clip` is touched. Each term is rounded on its own, so that no colour value ends above its alpha."""
    height, width = mask.shape
    area = _within(clip, left, top, left + width, top + height)
    if area is None:
        return
    x0, y0, x1, y1 = area
    region = target[y0:y1, x0:x1]
    strength = mask[y0 - top:y1 - top, x0 - left:x1 - left].astype(np.float32) * alpha
    red, green, blue = _rgb(colour)
    under = np.rint(region.astype(np.float32) * (1.0 - strength)[..., None])
    over = np.rint(np.stack([blue * strength, green * strength, red * strength, 255.0 * strength], axis=-1))
    region[...] = np.clip(under + over, 0, 255).astype(np.uint8)


def _fill(target: np.ndarray, rect: Clip, colour: str, alpha: float, clip: Clip) -> None:
    left, top, right, bottom = rect
    if right > left and bottom > top:
        _blend(target, left, top, np.ones((bottom - top, right - left), np.float32), colour, alpha, clip)


def _outline(target: np.ndarray, left: int, top: int, width: int, height: int, colour: str, clip: Clip) -> None:
    """A 1-pixel outline of a width × height rectangle: four strips that do not overlap, so that each pixel of the outline is
    laid over once, and the see-through inside is not touched (a large box's inside cost the whole drawing's time)."""
    right, bottom = left + width, top + height
    _fill(target, (left, top, right, top + 1), colour, 1.0, clip)
    if height > 1:
        _fill(target, (left, bottom - 1, right, bottom), colour, 1.0, clip)
    if height > 2:
        _fill(target, (left, top + 1, left + 1, bottom - 1), colour, 1.0, clip)
        if width > 1:
            _fill(target, (right - 1, top + 1, right, bottom - 1), colour, 1.0, clip)


def _box_rect(shape: Box, scale: float) -> Clip | None:
    left, top = round(shape.x * scale), round(shape.y * scale)
    right, bottom = round((shape.x + shape.width) * scale), round((shape.y + shape.height) * scale)
    return (left, top, right + 1, bottom + 1) if right >= left and bottom >= top else None


def _box(target: np.ndarray, shape: Box, scale: float, clip: Clip) -> None:
    """A 1-pixel outline through the rectangle's corners: as the Mac strokes a 1-point path on its edges."""
    rect = _box_rect(shape, scale)
    if rect is not None:
        _outline(target, rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1], shape.colour, clip)


def _line_points(shape: Line, scale: float) -> tuple[np.ndarray, np.ndarray]:
    x1, y1, x2, y2 = (round(v * scale) for v in (shape.x1, shape.y1, shape.x2, shape.y2))
    steps = max(abs(x2 - x1), abs(y2 - y1))
    t = np.linspace(0.0, 1.0, steps + 1)
    return np.rint(x1 + t * (x2 - x1)).astype(int), np.rint(y1 + t * (y2 - y1)).astype(int)


def _line(target: np.ndarray, shape: Line, scale: float, clip: Clip) -> None:
    """One pixel at every step between the ends along the longer direction, ends included; no smoothing."""
    xs, ys = _line_points(shape, scale)
    left, top = int(xs.min()), int(ys.min())
    mask = np.zeros((int(ys.max()) - top + 1, int(xs.max()) - left + 1), np.float32)
    mask[ys - top, xs - left] = 1.0
    _blend(target, left, top, mask, shape.colour, 1.0, clip)


def _letters(target: np.ndarray, words: str, font: str, size: int, left: int, top: int, colour: str, coverage: Coverage,
             clip: Clip) -> None:
    if words:
        _blend(target, left, top, coverage(words, font, size).astype(np.float32) / 255.0, colour, 1.0, clip)


def _pixels(size: float, scale: float) -> int:
    """A font's height in screen pixels."""
    return max(1, round(size * scale))


def _text_rect(shape: Text, scale: float, measure: Measure) -> tuple[int, Clip]:
    """Its font's height in pixels, and the rectangle of its backing, where its letters lie too."""
    size = _pixels(shape.size, scale)
    width, height = measure(shape.text, FIXED, size)
    left, top = round(shape.x * scale) - (width if shape.right else 0), round(shape.y * scale)
    return size, (left, top, left + width, top + height)


def _text(target: np.ndarray, shape: Text, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    """Its backing of the text's measured size, then the letters in its colour; its top-left, or with `right` its top-right,
    at (x, y)."""
    size, (left, top, right, bottom) = _text_rect(shape, scale, measure)
    width, height = right - left, bottom - top
    backing, alpha = (shape.background, 1.0) if shape.background else BACKING
    _fill(target, (left, top, left + width, top + height), backing, alpha, clip)
    _letters(target, shape.text, FIXED, size, left, top, shape.colour, coverage, clip)


def rect_of(shape: Button | Dialog, scale: float) -> Clip:
    return (round(shape.x * scale), round(shape.y * scale), round((shape.x + shape.width) * scale),
            round((shape.y + shape.height) * scale))


def _panel(target: np.ndarray, rect: Clip, background: tuple[str, float], clip: Clip) -> None:
    """A background with a 1-pixel border inside its edges, as the Mac's `NSRectFill` and `NSFrameRect`."""
    _fill(target, rect, *background, clip)
    left, top, right, bottom = rect
    if right > left and bottom > top:
        _outline(target, left, top, right - left, bottom - top, BORDER, clip)


def _button(target: np.ndarray, shape: Button, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    """Its background and border, then its text in white: in the middle, or at its left with its detail at its right. The text
    is cut to the button."""
    rect = rect_of(shape, scale)
    _panel(target, rect, BUTTON, clip)
    inside = _within(clip, *rect)
    if inside is None:
        return
    left, top, right, bottom = rect
    size = _pixels(shape.size, scale)
    width, height = measure(shape.text, PLAIN, size)
    y = top + round((bottom - top - height) / 2)
    if not shape.detail:
        _letters(target, shape.text, PLAIN, size, left + round((right - left - width) / 2), y, WHITE, coverage, inside)
        return
    margin = round(MARGIN * scale)
    _letters(target, shape.text, PLAIN, size, left + margin, y, WHITE, coverage, inside)
    width, height = measure(shape.detail, PLAIN, size)
    _letters(target, shape.detail, PLAIN, size, right - margin - width, top + round((bottom - top - height) / 2), WHITE, coverage,
             inside)


def _drawn(target: np.ndarray, shape: Any, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    if isinstance(shape, Box):
        _box(target, shape, scale, clip)
    elif isinstance(shape, Line):
        _line(target, shape, scale, clip)
    elif isinstance(shape, Text):
        _text(target, shape, scale, measure, coverage, clip)


def _empty(size: tuple[int, int], into: np.ndarray | None = None, area: Clip | None = None) -> tuple[np.ndarray, Clip]:
    """The bitmap to draw on, and where: a new see-through one, or `into` with `area` (all of it, without one) made see-through
    again, to be drawn again inside `area` only."""
    width, height = size
    whole = (0, 0, width, height)
    if into is None:
        return np.zeros((height, width, 4), np.uint8), whole
    clip = _within(whole, *(area or whole)) or (0, 0, 0, 0)
    into[clip[1]:clip[3], clip[0]:clip[2]] = 0
    return into, clip


def bounds(shape: Any, scale: float, measure: Measure) -> Clip | None:
    """The rectangle outside which a shape changes no pixel, in pixels of the bitmap; None if it draws nothing. A dialog's
    contents are cut to its rectangle, and a button's text to the button."""
    if isinstance(shape, (Button, Dialog)):
        return rect_of(shape, scale)
    if isinstance(shape, Box):
        return _box_rect(shape, scale)
    if isinstance(shape, Line):
        xs, ys = _line_points(shape, scale)
        return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    if isinstance(shape, Text):
        return _text_rect(shape, scale, measure)[1]
    return None


def compare(old: Sequence[Any], kept: Sequence[Clip | None], new: Sequence[Any], scale: float, measure: Measure,
            same: Callable[[Any, Any], bool]) -> tuple[Clip | None, list[Clip | None]]:
    """The smallest rectangle holding every shape that differs between two drawings of one window, old and new, compared place
    by place in the list (`same` says whether two shapes look alike); None if none differs. Outside it, each pixel has the same
    shapes over it in the same order in both drawings, so it is unchanged; inside it, the picture must be drawn again.

    An old shape's area is `kept`, the rectangle it was painted in (`bounds` when it was drawn), never measured again: a text
    measured again could come out another size. Also returns each new shape's rectangle, to be kept in turn: an unchanged
    shape keeps its old one, so only changed shapes are measured."""
    found: list[Clip] = []
    rects: list[Clip | None] = []
    for index in range(max(len(old), len(new))):
        before, after = old[index] if index < len(old) else None, new[index] if index < len(new) else None
        was = kept[index] if index < len(kept) else None
        if before is not None and after is not None and same(before, after):
            rects.append(was)
            continue
        now = bounds(after, scale, measure) if after is not None else None
        if after is not None:
            rects.append(now)
        for rect in (was if before is not None else None, now):
            if rect is not None and rect[0] < rect[2] and rect[1] < rect[3]:
                found.append(rect)
    if not found:
        return None, rects
    return (min(r[0] for r in found), min(r[1] for r in found), max(r[2] for r in found), max(r[3] for r in found)), rects


def rects(shapes: Sequence[Any], scale: float, measure: Measure) -> list[Clip | None]:
    """Each shape's rectangle as painted now (`bounds`), to be kept for the next `compare`."""
    return [bounds(shape, scale, measure) for shape in shapes]


def changed(old: Sequence[Any], new: Sequence[Any], scale: float, measure: Measure,
            same: Callable[[Any, Any], bool]) -> Clip | None:
    """`compare` with the old shapes' rectangles measured now."""
    return compare(old, rects(old, scale, measure), new, scale, measure, same)[0]


def painted(buttons: Sequence[Button]) -> list[Button]:
    """Buttons in the order they are painted, the one on top last."""
    return list(reversed(buttons)) if TOP_FIRST else list(buttons)


def picture(shapes: Iterable[Any], size: tuple[int, int], scale: float, measure: Measure, coverage: Coverage,
            into: np.ndarray | None = None, area: Clip | None = None) -> np.ndarray:
    """The drawing window's picture, `size` (width, height) in screen pixels: its boxes, lines and texts in order. Buttons and
    the dialog are the controls window's (`controls`). Given `into`, the last picture, it is drawn again there inside `area`
    only, and the rest is kept: the same pixels as drawing it whole, when nothing changed outside `area` (`changed`)."""
    target, clip = _empty(size, into, area)
    for shape in shapes:
        _drawn(target, shape, scale, measure, coverage, clip)
    return target


def controls(shapes: Iterable[Any], size: tuple[int, int], scale: float, measure: Measure, coverage: Coverage,
             floor: int = 0, into: np.ndarray | None = None, area: Clip | None = None) -> np.ndarray:
    """The controls window's picture: every button outside a dialog, then the dialog (its background and border, then its boxes,
    lines and texts where they are, then its buttons), all cut to the dialog's rectangle. Every other pixel is see-through, so
    clicks there reach the game. With `floor` above 0 (a drag under way, spec decision 2), every pixel whose alpha is below it is
    black at that alpha, so that Windows sends this window the mouse wherever it goes. `into` and `area` as for `picture`."""
    target, clip = _empty(size, into, area)
    shapes = list(shapes)
    for button in painted([s for s in shapes if isinstance(s, Button)]):
        _button(target, button, scale, measure, coverage, clip)
    dialog = next((s for s in shapes if isinstance(s, Dialog)), None)
    if dialog is not None:
        inside = _within(clip, *rect_of(dialog, scale))
        if inside is not None:
            _panel(target, rect_of(dialog, scale), DIALOG, clip)
            for shape in dialog.contents:
                _drawn(target, shape, scale, measure, coverage, inside)
            for button in painted([s for s in dialog.contents if isinstance(s, Button)]):
                _button(target, button, scale, measure, coverage, inside)
    if floor > 0:
        region = target[clip[1]:clip[3], clip[0]:clip[2]]
        region[region[..., 3] < floor] = (0, 0, 0, floor)
    return target
