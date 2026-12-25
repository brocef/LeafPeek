"""The overlay's pictures on Windows, as NumPy arrays (part 3, spec decision 1). Pure: no Windows call, so it runs and is tested on
any computer.

A layered window is handed its whole picture as a bitmap with an alpha (see-through) value per pixel, in **premultiplied** colour:
each of blue, green and red already multiplied by the alpha, so that no colour value is ever above its alpha. The pictures here
are `uint8` arrays of shape (height, width, 4) in that order: blue, green, red, alpha.

Shapes are placed in pixels of the game's picture; `scale` is screen pixels per such pixel (`base.canvas_scale`). This module
alone rounds them to whole screen pixels, once, as each shape is drawn. Text comes from two functions the caller gives, since only
Windows' GDI draws it: `measure(text, font, size) -> (width, height)` and `coverage(text, font, size) -> uint8 array (height,
width + 2 * overhang(size))`, how much of each pixel the letters cover (0 to 255), with room at each end for ink past the measured width. `font` is a GDI face and weight (`font_for`), `size` the font's
height in screen pixels.

Rounded surfaces, dots and rings are coverage masks: how much of each pixel the shape covers, worked out from each pixel centre's
distance to an edge or an arc's centre and smoothed over one pixel, so their radii and widths need not be whole pixels. Thicker and
dashed lines are laid in whole pixels (canvases item, spec "The Windows canvas").

When two shapes overlap, what is drawn later lies on top. Buttons follow the Mac (`MacCanvas._show_buttons`): the first in the
list lies highest, so they are painted last to first, and `TOP_FIRST` says so for the hit test.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from typing import Any

import numpy as np

from leafpeek import look
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, ScrollArea, Text

Font = tuple[str, int]  # a GDI face name and weight
Measure = Callable[[str, Font, int], tuple[int, int]]
Coverage = Callable[[str, Font, int], np.ndarray]

WEIGHTS = {"regular": 400, "medium": 500, "semibold": 600, "bold": 700}


def font_for(face: str, weight: int) -> Font:
    """The GDI face and weight for a face ("system" or "mono") at a CSS weight (spec, "Fonts by face and weight"). GDI groups a
    family as regular and bold only, so Segoe UI's semibold is a family of its own name; Consolas has no semibold, so it is bold.
    Neither has a medium face: GDI draws 500 as regular."""
    name, step = look.face(face).windows, look.weight_name(weight)
    if step == "semibold":
        return (f"{name} Semibold", 600) if face == "system" else (name, 700)
    return name, WEIGHTS[step]


SEMIBOLD_FROM = 14  # screen pixels: below this, GDI draws Segoe UI Semibold lighter than regular


def at_size(font: Font, size: int) -> Font:
    """The font GDI is asked for at `size` screen pixels. Below `SEMIBOLD_FROM`, Segoe UI Semibold's hinting draws thinner,
    more widely spaced letters than Segoe UI's regular (measured at 11 to 13 pixels: about 10% less ink), so semibold text
    there is drawn and measured in the family's bold, the nearest weight that looks heavier than regular."""
    name, weight = font
    if name.endswith(" Semibold") and size < SEMIBOLD_FROM:
        return name.removesuffix(" Semibold"), WEIGHTS["bold"]
    return font


FIXED = font_for("mono", 500)  # a text's font by default, fixed width, as the Mac's monospaced font: ("Consolas", 500)
PLAIN = font_for("system", 500)  # a button's font by default, as the Mac's system font: ("Segoe UI", 500)
# The canvas's own colours, from the shared look: a backed text's backing and a framed window on glass, a plain button on
# Understory with a Bark border and Vellum text. Nothing LeafPeek draws for plugins uses them; today's settings window does.
_GLASS, _UNDERSTORY = look.colour("glass"), look.colour("understory")
BACKING = (_GLASS.hex, _GLASS.opacity)  # behind a text without a background
BUTTON = (_UNDERSTORY.hex, _UNDERSTORY.opacity)
DIALOG = (_GLASS.hex, _GLASS.opacity)
BORDER = look.colour("bark").hex
WHITE = look.colour("vellum").hex  # a plain button's text
MARGIN = 4  # pixels of the game's picture between a button's edge and its text, with a detail
TOP_FIRST = True  # of two overlapping buttons, the first in the list lies on top (as on the Mac)

Clip = tuple[int, int, int, int]  # left, top, right, bottom, in pixels of the bitmap; right and bottom are outside it


def half_up(value: float) -> int:
    """`value` rounded to a whole number, halves upwards. Python's `round` takes a half to the even number, so 1.5 and 2.5 would
    both become 2: then a length's rounding would depend on whether its whole part is odd or even."""
    return math.floor(value + 0.5)


def _whole(length: float, scale: float) -> int:
    """A line's width or a dash's length in whole screen pixels, at least 1."""
    return max(1, half_up(length * scale))


def runs(text: str, in_main: Sequence[bool], in_symbol: Sequence[bool]) -> list[tuple[str, bool]]:
    """The text cut into runs of letters drawn from one font: (letters, True) for those drawn from the fallback (Segoe UI Symbol),
    (letters, False) for the main font. A letter goes to the fallback only when the main font lacks it **and** the fallback has it;
    every other letter stays with the main font, where GDI's font linking still draws Korean or Chinese letters it lacks.
    `in_main` and `in_symbol` say, letter by letter, whether each font has it."""
    found: list[tuple[str, bool]] = []
    for letter, main, symbol in zip(text, in_main, in_symbol):
        fallback = not main and symbol
        if found and found[-1][1] == fallback:
            found[-1] = (found[-1][0] + letter, fallback)
        else:
            found.append((letter, fallback))
    return found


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
    strength = mask[y0 - top:y1 - top, x0 - left:x1 - left].astype(np.float32) * np.float32(alpha)
    found = region.astype(np.float32)
    found *= (np.float32(1.0) - strength)[..., None]
    np.rint(found, out=found)
    over = strength[..., None] * _bgra(colour)
    np.rint(over, out=over)
    found += over
    np.clip(found, 0, 255, out=found)
    region[...] = found.astype(np.uint8)


def _bgra(colour: str) -> np.ndarray:
    red, green, blue = _rgb(colour)
    return np.array([blue, green, red, 255], np.float32)


def _fill(target: np.ndarray, rect: Clip, colour: str, alpha: float, clip: Clip) -> None:
    """`colour` at `alpha` over a whole rectangle: the same pixels as `_blend` with a mask of ones, without the mask."""
    area = _within(clip, *rect)
    if area is None:
        return
    x0, y0, x1, y1 = area
    region = target[y0:y1, x0:x1]
    strength = np.float32(1.0) * np.float32(alpha)
    over = np.rint(strength * _bgra(colour))
    if not region.any():  # nothing beneath yet, as in most of a picture drawn whole: the colour alone, as the blend would give
        region[...] = np.clip(over, 0, 255).astype(np.uint8)
        return
    found = region.astype(np.float32)
    found *= np.float32(1.0) - strength
    np.rint(found, out=found)
    found += over
    np.clip(found, 0, 255, out=found)
    region[...] = found.astype(np.uint8)


def _outline(target: np.ndarray, left: int, top: int, width: int, height: int, colour: str, clip: Clip, alpha: float = 1.0) -> None:
    """A 1-pixel outline of a width × height rectangle: four strips that do not overlap, so that each pixel of the outline is
    laid over once, and the see-through inside is not touched (a large box's inside cost the whole drawing's time)."""
    right, bottom = left + width, top + height
    _fill(target, (left, top, right, top + 1), colour, alpha, clip)
    if height > 1:
        _fill(target, (left, bottom - 1, right, bottom), colour, alpha, clip)
    if height > 2:
        _fill(target, (left, top + 1, left + 1, bottom - 1), colour, alpha, clip)
        if width > 1:
            _fill(target, (right - 1, top + 1, right, bottom - 1), colour, alpha, clip)


def _plain(shape: Box | Line) -> bool:
    """Today's one-pixel solid line: drawn by today's code."""
    return shape.thickness is None and not shape.dash


def _laid(xs: np.ndarray, ys: np.ndarray, shape: Box | Line, scale: float) -> tuple[int, int, np.ndarray, int]:
    """A square of the line's width at each step (its top-left `width // 2` up and to the left of the step), on for a dash's
    length of steps and off as long, counted along the steps from the first: the mask, where its top-left lies, and the width."""
    width = 1 if shape.thickness is None else _whole(shape.thickness, scale)
    if shape.dash:
        on = (np.arange(len(xs)) // _whole(shape.dash, scale)) % 2 == 0
        xs, ys = xs[on], ys[on]
    back = width // 2
    left, top = int(xs.min()) - back, int(ys.min()) - back
    mask = np.zeros((int(ys.max()) - int(ys.min()) + width, int(xs.max()) - int(xs.min()) + width), np.float32)
    for dy in range(width):
        for dx in range(width):
            mask[ys - top - back + dy, xs - left - back + dx] = 1.0
    return left, top, mask, width


def _grown(rect: Clip, shape: Box | Line, scale: float) -> Clip:
    """A rectangle of steps grown by the squares laid at them."""
    if shape.thickness is None:
        return rect
    width = _whole(shape.thickness, scale)
    back = width // 2
    return rect[0] - back, rect[1] - back, rect[2] + width - 1 - back, rect[3] + width - 1 - back


def _box_rect(shape: Box, scale: float) -> Clip | None:
    left, top = round(shape.x * scale), round(shape.y * scale)
    right, bottom = round((shape.x + shape.width) * scale), round((shape.y + shape.height) * scale)
    return (left, top, right + 1, bottom + 1) if right >= left and bottom >= top else None


def _walk(rect: Clip) -> tuple[np.ndarray, np.ndarray]:
    """The pixels of a box's outline, once each, clockwise from its top-left corner."""
    left, top, right, bottom = rect[0], rect[1], rect[2] - 1, rect[3] - 1
    if left == right or top == bottom:
        xs = np.arange(left, right + 1) if top == bottom else np.full(bottom - top + 1, left)
        ys = np.full(right - left + 1, top) if top == bottom else np.arange(top, bottom + 1)
        return xs, ys
    across, down = right - left, bottom - top
    xs = np.concatenate([np.arange(left, right), np.full(down, right), np.arange(right, left, -1), np.full(down, left)])
    ys = np.concatenate([np.full(across, top), np.arange(top, bottom), np.full(across, bottom), np.arange(bottom, top, -1)])
    return xs, ys


def _box(target: np.ndarray, shape: Box, scale: float, clip: Clip) -> None:
    """A 1-pixel outline through the rectangle's corners: as the Mac strokes a 1-point path on its edges. A thicker or dashed one
    lays its steps along that outline, clockwise from the top-left corner."""
    rect = _box_rect(shape, scale)
    if rect is None:
        return
    if _plain(shape):
        _outline(target, rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1], shape.colour, clip, shape.opacity)
        return
    left, top, mask, width = _laid(*_walk(rect), shape, scale)
    height, across = mask.shape
    upper, lower = min(width, height), max(min(width, height), height - width)
    near, far = min(width, across), max(min(width, across), across - width)
    for x0, y0, x1, y1 in ((0, 0, across, upper), (0, lower, across, height), (0, upper, near, lower), (far, upper, across, lower)):
        if x1 > x0 and y1 > y0:  # four strips along its edges: its see-through inside is not touched
            _blend(target, left + x0, top + y0, mask[y0:y1, x0:x1], shape.colour, shape.opacity, clip)


def _line_points(shape: Line, scale: float) -> tuple[np.ndarray, np.ndarray]:
    x1, y1, x2, y2 = (round(v * scale) for v in (shape.x1, shape.y1, shape.x2, shape.y2))
    steps = max(abs(x2 - x1), abs(y2 - y1))
    t = np.linspace(0.0, 1.0, steps + 1)
    return np.rint(x1 + t * (x2 - x1)).astype(int), np.rint(y1 + t * (y2 - y1)).astype(int)


def _line(target: np.ndarray, shape: Line, scale: float, clip: Clip) -> None:
    """One pixel at every step between the ends along the longer direction, ends included; no smoothing. A thicker or dashed one
    lays a square at each step, or at the steps of each dash."""
    xs, ys = _line_points(shape, scale)
    if not _plain(shape):
        _blend(target, *_laid(xs, ys, shape, scale)[:3], shape.colour, shape.opacity, clip)
        return
    left, top = int(xs.min()), int(ys.min())
    mask = np.zeros((int(ys.max()) - top + 1, int(xs.max()) - left + 1), np.float32)
    mask[ys - top, xs - left] = 1.0
    _blend(target, left, top, mask, shape.colour, shape.opacity, clip)


# Rounded surfaces and dots

CORNER_PIXELS_KEPT = 1_000_000  # corner masks kept, by radius and inset, up to this many pixels; cleared when over, as surfaces are
_corners: dict[tuple[float, float], tuple[np.ndarray, np.ndarray] | None] = {}
_corner_pixels = 0


def _corner(radius: float, inset: float) -> tuple[np.ndarray, np.ndarray] | None:
    """A top-left corner of `radius` screen pixels, of the shape inset by `inset` (whose corner has the same centre, and the
    radius less the inset): which pixels of the corner's square lie nearer its centre than the square's far edges (their
    centres both left of and above the centre), and how much of each the shape covers there. None: no rounding left. Kept by
    pixel count, not by number, since one large radius is as many pixels as thousands of small ones."""
    global _corner_pixels
    key = (radius, inset)
    if key in _corners:
        return _corners[key]
    found = None
    if radius - inset > 0:
        size = math.ceil(radius)
        centres = np.arange(size, dtype=np.float32) + 0.5
        where = (centres[None, :] < radius) & (centres[:, None] < radius)
        distance = np.hypot(radius - centres[None, :], radius - centres[:, None])
        found = where, np.clip(radius - inset - distance + 0.5, 0.0, 1.0).astype(np.float32)
        for mask in found:
            mask.flags.writeable = False
    pixels = 1 if found is None else max(1, found[0].size)  # at least 1, so that no corner can be kept without limit
    if _corner_pixels + pixels > CORNER_PIXELS_KEPT:
        _corners.clear()
        _corner_pixels = 0
    if pixels <= CORNER_PIXELS_KEPT:
        _corners[key] = found
        _corner_pixels += pixels
    return found


SURFACE_PIXELS_KEPT = 1_000_000  # surface masks kept, by size, radii, inset and part, up to this many pixels; cleared when over
_surfaces: dict[tuple, np.ndarray] = {}
_surface_pixels = 0


def _surface(width: int, height: int, radii: tuple[float, float, float, float], inset: float,
             part: Clip | None = None) -> np.ndarray:
    """`_masked`'s mask, kept so that an unchanged surface is not worked out again at every redraw: a large surface's parts
    are its corner squares and edge strips, so few pixels are kept for it. The mask is read-only; `_blend` only reads it."""
    global _surface_pixels
    key = (width, height, radii, inset, part)
    found = _surfaces.get(key)
    if found is None:
        found = _masked(width, height, radii, inset, part)
        found.flags.writeable = False
        if _surface_pixels + found.size > SURFACE_PIXELS_KEPT:
            _surfaces.clear()
            _surface_pixels = 0
        if found.size <= SURFACE_PIXELS_KEPT:
            _surfaces[key] = found
            _surface_pixels += found.size
    return found


def _masked(width: int, height: int, radii: tuple[float, float, float, float], inset: float,
            part: Clip | None = None) -> np.ndarray:
    """How much of each pixel of a width × height rectangle a rounded rectangle covers: the rectangle inset by `inset` on every
    side, its corners (top-left, top-right, bottom-right, bottom-left) rounded with `radii`, less the inset. Straight edges cover
    exactly the part of a pixel inside them; corners by each pixel centre's distance to the arc. Only `part` of it (left, top,
    right, bottom within the rectangle), or all of it."""
    x0, y0, x1, y1 = part or (0, 0, width, height)
    columns, rows = np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32)
    across = np.clip(np.minimum(columns + 1, width - inset) - np.maximum(columns, inset), 0.0, 1.0)
    down = np.clip(np.minimum(rows + 1, height - inset) - np.maximum(rows, inset), 0.0, 1.0)
    mask = np.outer(down, across).astype(np.float32)
    for corner, radius in enumerate(radii):
        found = _corner(radius, inset)
        if found is None:
            continue
        where, values = found
        size = where.shape[0]
        flip = (slice(None, None, -1) if corner in (2, 3) else slice(None), slice(None, None, -1) if corner in (1, 2) else slice(None))
        where, values = where[flip], values[flip]
        top = height - size if corner in (2, 3) else 0  # the corner's square within the rectangle
        left = width - size if corner in (1, 2) else 0
        a0, b0, a1, b1 = max(left, x0), max(top, y0), min(left + size, x1), min(top + size, y1)
        if a0 >= a1 or b0 >= b1:
            continue
        region = mask[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
        inside = where[b0 - top:b1 - top, a0 - left:a1 - left]
        region[inside] = values[b0 - top:b1 - top, a0 - left:a1 - left][inside]
    return mask


def _rounded_rect(shape: RoundedBox | Picture, scale: float) -> Clip | None:
    """The pixels a surface or a picture covers: from `round(x × scale)` up to, not including, `round((x + width) × scale)`, and the same down."""
    left, top = round(shape.x * scale), round(shape.y * scale)
    right, bottom = round((shape.x + shape.width) * scale), round((shape.y + shape.height) * scale)
    return (left, top, right, bottom) if right > left and bottom > top else None


def _rounded(target: np.ndarray, shape: RoundedBox, scale: float, clip: Clip) -> None:
    """Its fill, then its border over the fill, inside its edge. Radii and the border's width are not rounded.

    Only the four corner squares need the masks: elsewhere the fill covers every pixel wholly, and the border only a strip along
    each edge as wide as the border. So a large surface is drawn as its corners, its edge strips and a plain middle, which gives
    the same pixels as the whole masks (a small one is drawn with them)."""
    rect = _rounded_rect(shape, scale)
    if rect is None:
        return
    left, top, right, bottom = rect
    width, height = right - left, bottom - top
    most = min(width, height) / 2
    large, small = min(shape.large * scale, most), min(shape.small * scale, most)
    radii = (large, small, large, small)
    bordered = shape.border is not None and shape.border_width > 0 and shape.border_opacity > 0
    inset = min(shape.border_width * scale, most) if bordered else 0.0
    corner = max(math.ceil(large), math.ceil(small), math.ceil(inset))

    def ring(part: Clip | None = None) -> np.ndarray:
        return np.maximum(_surface(width, height, radii, 0.0, part) - _surface(width, height, radii, inset, part), 0.0)

    if 2 * corner + 2 > min(width, height):  # small: the whole masks
        if shape.fill is not None and shape.opacity > 0:
            _blend(target, left, top, _surface(width, height, radii, 0.0), shape.fill, shape.opacity, clip)
        if bordered:
            _blend(target, left, top, ring(), shape.border, shape.border_opacity, clip)
        return
    corners = [(x0, y0, x0 + corner, y0 + corner) for x0, y0 in ((0, 0), (width - corner, 0), (width - corner, height - corner),
                                                                    (0, height - corner))]
    if shape.fill is not None and shape.opacity > 0:
        for part in corners:
            _blend(target, left + part[0], top + part[1], _surface(width, height, radii, 0.0, part), shape.fill, shape.opacity, clip)
        for x0, y0, x1, y1 in ((corner, 0, width - corner, corner), (0, corner, width, height - corner),
                               (corner, height - corner, width - corner, height)):
            _fill(target, (left + x0, top + y0, left + x1, top + y1), shape.fill, shape.opacity, clip)
    if not bordered:
        return
    edge = math.ceil(inset)  # at most `corner`, so the strips and the corners do not overlap
    for part in (*corners, (corner, 0, width - corner, edge), (corner, height - edge, width - corner, height),
                 (0, corner, edge, height - corner), (width - edge, corner, width, height - corner)):
        if part[2] > part[0] and part[3] > part[1]:
            _blend(target, left + part[0], top + part[1], ring(part), shape.border, shape.border_opacity, clip)


def _dot_centre(shape: Dot, scale: float) -> tuple[float, float, float]:
    """Its centre and radius in screen pixels, not rounded, as the Mac draws it."""
    return shape.x * scale, shape.y * scale, shape.diameter * scale / 2


def _dot_rect(shape: Dot, scale: float) -> Clip | None:
    x, y, radius = _dot_centre(shape, scale)
    if radius <= 0:
        return None
    return math.floor(x - radius - 1), math.floor(y - radius - 1), math.ceil(x + radius + 1), math.ceil(y + radius + 1)


def _dot(target: np.ndarray, shape: Dot, scale: float, clip: Clip) -> None:
    """Its fill over the whole circle, then its ring, inside its edge, over the fill."""
    rect = _dot_rect(shape, scale)
    if rect is None or shape.opacity <= 0:
        return
    x, y, radius = _dot_centre(shape, scale)
    left, top, right, bottom = rect
    across = np.arange(left, right, dtype=np.float32) + 0.5 - x
    down = np.arange(top, bottom, dtype=np.float32) + 0.5 - y
    distance = np.hypot(across[None, :], down[:, None])
    disc = np.clip(radius - distance + 0.5, 0.0, 1.0)
    if shape.fill is not None:
        _blend(target, left, top, disc, shape.fill, shape.opacity, clip)
    if shape.ring is not None and shape.ring_width > 0:
        inside = np.clip(radius - min(shape.ring_width * scale, radius) - distance + 0.5, 0.0, 1.0)
        _blend(target, left, top, np.maximum(disc - inside, 0.0), shape.ring, shape.opacity, clip)


def _icon(target: np.ndarray, shape: Picture, scale: float, clip: Clip) -> None:
    """Lays its pixels, made for its size on the screen, over the target. Each term is rounded on its own, as in `_blend`."""
    rect = _rounded_rect(shape, scale)
    area = _within(clip, *rect) if rect is not None else None
    if area is None:
        return
    left, top, right, bottom = rect
    x0, y0, x1, y1 = area
    over = shape.at(right - left, bottom - top)[y0 - top:y1 - top, x0 - left:x1 - left] * np.float32(shape.opacity)
    region = target[y0:y1, x0:x1]
    region[...] = np.clip(np.rint(region * (1 - over[..., 3:] / 255)) + np.rint(over), 0, 255).astype(np.uint8)


def overhang(size: int) -> int:
    """The columns at each end of a text's coverage beyond its measured width. GDI's width is where the next letter would begin: a
    letter's ink may reach past it, as the "t" does at 10 pixels, or begin before its place, as the "j" does. More than any Latin
    letter of the look's faces needs (measured from 9 to 80 pixels, 2026-12-24)."""
    return 2 + size // 6


def _letters(target: np.ndarray, words: str, font: Font, size: int, left: int, top: int, colour: str, coverage: Coverage,
             clip: Clip, alpha: float = 1.0) -> None:
    if words:
        _blend(target, left - overhang(size), top, coverage(words, font, size).astype(np.float32) / 255.0, colour, alpha, clip)


def font_pixels(size: float, scale: float) -> int:
    """A font's height in screen pixels: a text's `size` and its measure's."""
    return max(1, round(size * scale))


def _text_rect(shape: Text, scale: float, measure: Measure) -> tuple[int, Clip, int]:
    """Its font's height in pixels, the rectangle of its backing (its line, with `line`), and the top of its letters. Without a
    `line` the letters fill the backing; with one, their measured height (GDI's ascent plus descent) is centred in it."""
    size = font_pixels(shape.size, scale)
    width, height = measure(shape.text, font_for(shape.face, shape.weight), size)
    left, top = round(shape.x * scale) - (width if shape.right else 0), round(shape.y * scale)
    if shape.line <= 0:
        return size, (left, top, left + width, top + height), top
    line = round((shape.y + shape.line) * scale) - top
    return size, (left, top, left + width, top + line), top + round((line - height) / 2)


def _text_bounds(shape: Text, scale: float, measure: Measure) -> Clip:
    """Its backing's rectangle and its letters' together: their ink may reach past its sides (`overhang`), and with a `line` lower than the letters past it too."""
    size, (left, top, right, bottom), letters = _text_rect(shape, scale, measure)
    if shape.text:
        left, right = left - overhang(size), right + overhang(size)
    if shape.line <= 0:
        return left, top, right, bottom
    height = measure(shape.text, font_for(shape.face, shape.weight), size)[1]
    return left, min(top, letters), right, max(bottom, letters + height)


def _text(target: np.ndarray, shape: Text, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    """Its backing of the text's measured size (or its line), unless it is not `backed`, then the letters in its colour; its
    top-left, or with `right` its top-right, at (x, y)."""
    size, rect, letters = _text_rect(shape, scale, measure)
    if shape.backed:
        backing, alpha = (shape.background, 1.0) if shape.background else BACKING
        _fill(target, rect, backing, alpha * shape.opacity, clip)
    _letters(target, shape.text, font_for(shape.face, shape.weight), size, rect[0], letters, shape.colour, coverage, clip,
             shape.opacity)


def rect_of(shape: Button | Dialog | ScrollArea, scale: float) -> Clip:
    return (round(shape.x * scale), round(shape.y * scale), round((shape.x + shape.width) * scale),
            round((shape.y + shape.height) * scale))


def _panel(target: np.ndarray, rect: Clip, background: tuple[str, float], clip: Clip) -> None:
    """A background with a 1-pixel border inside its edges, as the Mac's `NSRectFill` and `NSFrameRect`."""
    _fill(target, rect, *background, clip)
    left, top, right, bottom = rect
    if right > left and bottom > top:
        _outline(target, left, top, right - left, bottom - top, BORDER, clip)


def _floor(target: np.ndarray, area: Clip | None) -> None:
    """Every pixel of `area` that is fully see-through becomes black at alpha 1 of 255: invisible, but Windows then sends the
    controls window the mouse there, so a button or dialog takes clicks in its whole rectangle, its rounded corners and the gaps
    in its drawing included. A replacement of empty pixels only, never a blend over drawn ones."""
    if area is not None:
        region = target[area[1]:area[3], area[0]:area[2]]
        region[region[..., 3] == 0] = (0, 0, 0, 1)


def _button(target: np.ndarray, shape: Button, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    """Its background and border, then its text in white: in the middle, or at its left with its detail at its right. The text
    is cut to the button. With `drawn`, those shapes, cut to the button, in place of all three. Then the alpha-1 floor."""
    rect = rect_of(shape, scale)
    inside = _within(clip, *rect)
    if shape.drawn:
        if inside is not None:
            for drawn in shape.drawn:
                _drawn(target, drawn, scale, measure, coverage, inside)
        _floor(target, inside)
        return
    _panel(target, rect, BUTTON, clip)
    if inside is None:
        return
    left, top, right, bottom = rect
    size, font = font_pixels(shape.size, scale), font_for(shape.face, shape.weight)
    width, height = measure(shape.text, font, size)
    y = top + round((bottom - top - height) / 2)
    if not shape.detail:
        _letters(target, shape.text, font, size, left + round((right - left - width) / 2), y, WHITE, coverage, inside)
    else:
        margin = round(MARGIN * scale)
        _letters(target, shape.text, font, size, left + margin, y, WHITE, coverage, inside)
        width, height = measure(shape.detail, font, size)
        _letters(target, shape.detail, font, size, right - margin - width, top + round((bottom - top - height) / 2), WHITE,
                 coverage, inside)
    _floor(target, inside)


def _drawn(target: np.ndarray, shape: Any, scale: float, measure: Measure, coverage: Coverage, clip: Clip) -> None:
    if isinstance(shape, Box):
        _box(target, shape, scale, clip)
    elif isinstance(shape, Line):
        _line(target, shape, scale, clip)
    elif isinstance(shape, Text):
        _text(target, shape, scale, measure, coverage, clip)
    elif isinstance(shape, RoundedBox):
        _rounded(target, shape, scale, clip)
    elif isinstance(shape, Dot):
        _dot(target, shape, scale, clip)
    elif isinstance(shape, Picture):
        _icon(target, shape, scale, clip)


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
    if isinstance(shape, (Button, Dialog, ScrollArea)):
        return rect_of(shape, scale)
    if isinstance(shape, Box):
        rect = _box_rect(shape, scale)
        return _grown(rect, shape, scale) if rect is not None else None
    if isinstance(shape, Line):
        xs, ys = _line_points(shape, scale)
        return _grown((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1), shape, scale)
    if isinstance(shape, Text):
        return _text_bounds(shape, scale, measure)
    if isinstance(shape, (RoundedBox, Picture)):
        return _rounded_rect(shape, scale)
    if isinstance(shape, Dot):
        return _dot_rect(shape, scale)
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
    """The drawing window's picture, `size` (width, height) in screen pixels: its boxes, lines, texts, surfaces, dots and pictures in order. Buttons and
    the dialog are the controls window's (`controls`). Given `into`, the last picture, it is drawn again there inside `area`
    only, and the rest is kept: the same pixels as drawing it whole, when nothing changed outside `area` (`changed`)."""
    target, clip = _empty(size, into, area)
    for shape in shapes:
        _drawn(target, shape, scale, measure, coverage, clip)
    return target


def controls(shapes: Iterable[Any], size: tuple[int, int], scale: float, measure: Measure, coverage: Coverage,
             floor: int = 0, into: np.ndarray | None = None, area: Clip | None = None) -> np.ndarray:
    """The controls window's picture: every button outside a dialog, then the dialog (its background and border unless it is not
    `framed`, then its other shapes where they are, then its buttons), all cut to the dialog's rectangle. Every pixel of a button,
    the dialog or a scroll area is at least alpha 1 (`_floor`, for a scroll area after everything else is painted, so that the
    buttons in it are painted as without it); every other pixel is see-through, so clicks there reach the game. With `floor` above 0 (a drag under way, spec decision 2), every pixel whose alpha is below it is
    black at that alpha, so that Windows sends this window the mouse wherever it goes. `into` and `area` as for `picture`."""
    target, clip = _empty(size, into, area)
    shapes = list(shapes)
    for button in painted([s for s in shapes if isinstance(s, Button)]):
        _button(target, button, scale, measure, coverage, clip)
    dialog = next((s for s in shapes if isinstance(s, Dialog)), None)
    if dialog is not None:
        inside = _within(clip, *rect_of(dialog, scale))
        if inside is not None:
            if dialog.framed:
                _panel(target, rect_of(dialog, scale), DIALOG, clip)
            for shape in dialog.contents:
                _drawn(target, shape, scale, measure, coverage, inside)
            for button in painted([s for s in dialog.contents if isinstance(s, Button)]):
                _button(target, button, scale, measure, coverage, inside)
            _floor(target, inside)
    for area in (s for s in shapes if isinstance(s, ScrollArea)):
        _floor(target, _within(clip, *rect_of(area, scale)))
    if floor > 0:
        region = target[clip[1]:clip[3], clip[0]:clip[2]]
        region[region[..., 3] < floor] = (0, 0, 0, floor)
    return target
