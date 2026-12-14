"""Where the mouse pointer's hand is over a reader's window, found by its pictures (`templates/pointer-hand/`, one per form the
game draws: finger up or curled, thumb in or out, finger leaning), so that a count it partly covers is left unread.

A reader calls `hand_over` once on its window and gives each slot the part of the shape over it (`slots.count(..., hand=)`). A
hand cut by the window's edge is found by the part inside. The game sometimes draws a small picture of a mouse at the hand's
lower right, covering part of it: in the game's own pictures, where every pixel must match exactly, that hand is not found, and
the colour checks in `slots` remain for it, and for any other cover; in a browser's pictures, where a share of the pixels is
enough, it is usually found. Work item
2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-where-the-real-hand-is-white-check-counts-under-the.
"""

from __future__ import annotations

from functools import cache, lru_cache
from pathlib import Path

import cv2
import numpy as np

from leafpeek.extend import from_browser
from leafpeek.frames import pictures

FOLDER = Path(__file__).parent / "templates" / "pointer-hand"
SIZE = 32  # of each form's picture
OUT = SIZE - 1  # how far a placement's top left may lie outside the area
HAND_SEEN = 8  # the fewest of a form's own pixels (not black, not white) inside the area for a find
# In a browser's pictures (`from_browser`) colours are near, not exact. Measured on Chrome's own pictures (51, the inventory and
# shops): where the hand is, 0.992 to 1.000 of a form's pixels inside a window are within NEAR_HAND_PICTURE of its colour in each
# channel; anywhere else at most 0.500.
HAND_SHARE, NEAR_HAND_PICTURE = 0.75, 24
# A flat pale area (grey about 231 to 247) is near enough to the hand's light colours to pass HAND_SHARE with no outline at all,
# so in a browser's pictures a placement also needs this share of its black outline pixels inside the area to be near black.
# Measured on browser copies of the forms pasted over a slot: at least 0.33 where the hand is; 0.0 for the pale area's finds.
OUTLINE_SHARE = 0.25
DARK_LIMIT = 2 * NEAR_HAND_PICTURE  # a browser's outline pixels: every channel at most this (the first, rough test)
# The hand's shading colours, which `slots.HAND` does not list (blue, green, red); `closed`'s last one is its own.
HAND_SHADES = ((170, 153, 136), (119, 102, 85), (221, 204, 170), (153, 136, 102), (136, 119, 102))
BLACK, WHITE = (0, 0, 0), (255, 255, 255)


@cache
def _forms() -> tuple[list[tuple[str, np.ndarray, np.ndarray, np.ndarray, dict[tuple[int, int, int], np.ndarray]]], tuple[tuple[int, int, int], ...]]:
    """Per form: its name, where it is solid, its colours, its own pixels (solid, not black, not white), and where it has each colour; and
    the forms' own colours together."""
    forms, own_colours = [], set()
    for path in sorted(FOLDER.glob("*.png")):
        picture = pictures.read(path, cv2.IMREAD_UNCHANGED)
        solid = picture[..., 3] > 0
        colours = np.ascontiguousarray(picture[..., :3])
        own = solid & (colours != 0).any(-1) & (colours != 255).any(-1)
        by_colour = {c: (solid & (colours == c).all(-1)).astype(np.float32) for c in {tuple(v) for v in colours[solid].tolist()}}
        own_colours |= {tuple(v) for v in colours[own].tolist()}
        forms.append((path.stem, solid, colours, own, by_colour))
    return forms, tuple(sorted(own_colours))


def _padded(mask: np.ndarray) -> np.ndarray:
    """The mask, as float, with OUT pixels of nothing on every side."""
    return np.pad(mask.astype(np.float32), OUT)


@lru_cache(maxsize=32)  # window sizes are few; a size from elsewhere must not grow it without end
def _inside(height: int, width: int) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
    """Per form and placement, how many of its own pixels, of all its pixels, and of its black outline pixels fall inside an
    area of this size."""
    inside = _padded(np.ones((height, width), bool))
    forms, _ = _forms()
    own = [cv2.matchTemplate(inside, form[3].astype(np.float32), cv2.TM_CCORR) for form in forms]
    every = [cv2.matchTemplate(inside, form[1].astype(np.float32), cv2.TM_CCORR) for form in forms]
    outline = [cv2.matchTemplate(inside, form[4][BLACK], cv2.TM_CCORR) for form in forms]
    return own, every, outline


def _near(area: np.ndarray, colour: tuple[int, int, int], limit: int) -> np.ndarray:
    """Where the area's colour is within `limit` of this one in each channel."""
    low = np.clip(np.array(colour, np.int16) - limit, 0, 255).astype(np.uint8)
    high = np.clip(np.array(colour, np.int16) + limit, 0, 255).astype(np.uint8)
    return cv2.inRange(area, low, high) > 0


def hand_over(area: np.ndarray) -> np.ndarray | None:
    """Where the pointer's hand is over this area (blue, green, red), as a true/false mask of its size, or None when it is not:
    the form placed where `finds` found it (in a browser's pictures, only the best-fitting of placements that overlap), widened by a pixel all round in a browser's pictures, for the blur."""
    found = finds(area)
    if not found:
        return None
    height, width = area.shape[:2]
    solid = {form[0]: form[1] for form in _forms()[0]}
    mask = np.zeros((height, width), bool)
    for name, top, left in found:
        (y0, y1), (x0, x1) = _overlap(top, height), _overlap(left, width)
        mask[y0:y1, x0:x1] |= solid[name][y0 - top:y1 - top, x0 - left:x1 - left]
    if from_browser():
        mask = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    return mask


def finds(area: np.ndarray) -> list[tuple[str, int, int]]:
    """Each placement of a form that fits this area: the form's name, and its top and left in the area (up to 31 pixels outside).

    A placement fits when at least HAND_SEEN of its own pixels fall inside the area and, in the game's pictures, every pixel of
    it inside the area has exactly its colour; in a browser's pictures, HAND_SHARE of them are within NEAR_HAND_PICTURE of it,
    OUTLINE_SHARE of its black outline pixels are near black, and of placements whose 32 by 32 boxes overlap only the one with
    the largest share is kept (another form fits the blurred hand nearly as well a few pixels away, and its outline would
    reach past the hand). Two stages: one correlation per form of where the area has the forms' own colours gives the
    candidates; each candidate is then compared in full."""
    area = np.ascontiguousarray(area)
    height, width = area.shape[:2]
    forms, own_colours = _forms()
    browser = from_browser()
    limit = NEAR_HAND_PICTURE if browser else 0
    own = np.logical_or.reduce([_near(area, c, limit) for c in own_colours])
    if int(own.sum()) < HAND_SEEN:
        return []
    own_inside, every_inside, outline_inside = _inside(height, width)
    found: list[tuple[str, int, int]] = []
    shared: list[tuple[float, str, int, int]] = []  # a browser's placements, with their share
    if browser:
        palette = sorted({c for form in forms for c in form[4]})
        near = {c: _padded(_near(area, c, limit)) for c in palette}
        rough = (_padded((area <= DARK_LIMIT).all(-1)), _padded((area >= 255 - limit).all(-1)), _padded(own))
    else:
        exact = _padded(own)
    for (name, solid, colours, mine, by_colour), own_in, every_in, outline_in in zip(forms, own_inside, every_inside, outline_inside):
        if browser:
            black, white = by_colour.get(BLACK), by_colour.get(WHITE)
            parts = [cv2.matchTemplate(mask, part, cv2.TM_CCORR) for mask, part in zip(rough, (black, white, mine.astype(np.float32)))
                     if part is not None]
            got, own_got = sum(parts), parts[-1]
            candidates = (got >= HAND_SHARE * every_in - 0.5) & (own_got >= HAND_SHARE * own_in - 0.5) & (own_got >= HAND_SEEN - 0.5)
        else:
            got = cv2.matchTemplate(exact, mine.astype(np.float32), cv2.TM_CCORR)
            candidates = (got >= own_in - 0.5) & (own_in >= HAND_SEEN - 0.5)
        ys, xs = np.nonzero(candidates)
        if not len(ys):
            continue
        if browser:  # the share of the form's pixels near their colour, worked out only round the candidates
            top, bottom, left, right = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            hits = np.zeros((bottom - top, right - left), np.float32)
            for colour, where in by_colour.items():
                these = cv2.matchTemplate(np.ascontiguousarray(near[colour][top:bottom + OUT, left:right + OUT]), where, cv2.TM_CCORR)
                hits += these
                if colour == BLACK:
                    outline = these
            shared += [(float(hits[y - top, x - left] / every_in[y, x]), name, int(y) - OUT, int(x) - OUT) for y, x in zip(ys, xs)
                       if hits[y - top, x - left] >= HAND_SHARE * every_in[y, x] - 0.5
                       and outline[y - top, x - left] >= OUTLINE_SHARE * outline_in[y, x] - 0.5]
            continue
        for y, x in zip(ys, xs):  # the game's pictures: every pixel inside the area exactly the form's
            (y0, y1), (x0, x1) = _overlap(y - OUT, height), _overlap(x - OUT, width)
            part = solid[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT]
            if (area[y0:y1, x0:x1][part] == colours[y0 - y + OUT:y1 - y + OUT, x0 - x + OUT:x1 - x + OUT][part]).all():
                found.append((name, int(y) - OUT, int(x) - OUT))
    for share, name, top, left in sorted(shared, key=lambda placement: (-placement[0], placement[1:])):
        if all(abs(top - other[1]) >= SIZE or abs(left - other[2]) >= SIZE for other in found):
            found.append((name, top, left))
    return found


def _overlap(start: int, length: int) -> tuple[int, int]:
    """The part of a form's 32 pixels, from `start`, that lies within 0 to `length`."""
    return max(start, 0), min(start + SIZE, length)
