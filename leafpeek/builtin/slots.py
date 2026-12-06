"""An item's picture and count, as the inventory and shops draw them (measured on `auto-session-20261204-105026`)."""

from __future__ import annotations

import hashlib
import json
from functools import cache

import numpy as np

from leafpeek.engine.colours import brightness, snapped
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import from_browser

SIZE = 32  # of a slot in the inventory
EMPTY = (213, 223, 225)
DIGITS_TOP = 21
# The digits' colour in each of their rows, as blue, green, red. Their outline is black.
FILL = np.array([(255, 255, 255)] * 4 + [(255, 255, 238), (255, 238, 221), (255, 221, 187), (255, 204, 170), (255, 204, 153)], np.uint8)
# The mouse pointer's hand, and how many pixels of its colours mean that it hides the next digit. Items have at most 14 there, and a hidden digit at least 26.
HAND, HIDES = np.array([(255, 255, 221), (238, 238, 221), (221, 221, 187), (204, 187, 153), (204, 187, 170), (204, 204, 187)], np.uint8), 20

# In a browser's pictures (`from_browser`) colours are near, not exact; measured on Chrome's pictures of a doubled interface, halved.
NEAR_EMPTY = 8  # largest channel difference from EMPTY of an empty slot's pixels: 1 there; a filled slot's differ by 225
BRIGHT, DARK = 150, 60  # a count's digits are at least 197 bright there (the darkest fill, 255/204/153, is 197), their outline at most 6
NEAR_HAND = 12  # the pointer's hand: its colours, within this
NEAR_FILL = 32  # part of a digit beside a count: each pixel this near its row's fill colour (Chrome's are at most 24 off)


@cache
def _digits() -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Each digit's inside, and its outline, which is a pixel larger on every side."""
    found = {}
    for digit, rows in json.loads((TEMPLATES / "counts.json").read_text(encoding="utf-8")).items():
        inside = np.pad(np.array([[p == "#" for p in row] for row in rows]), 1)
        around = np.roll(inside, 1, 0) | np.roll(inside, -1, 0) | np.roll(inside, 1, 1) | np.roll(inside, -1, 1)
        found[digit] = inside, around & ~inside
    return found


def is_empty(slot: np.ndarray) -> bool:
    inside = slot[2:30, 2:30]
    if from_browser():
        return bool((np.abs(inside.astype(np.int16) - EMPTY).max(axis=-1) <= NEAR_EMPTY).all())
    return bool((inside == EMPTY).all())


def _digit_at(area: np.ndarray, inside: np.ndarray, edge: np.ndarray) -> bool:
    """Whether this digit is drawn here, its outline where `edge` says. Exact colours from the game; brightness in a browser's picture."""
    if from_browser():
        light = brightness(area)
        return bool((light[edge] < DARK).all() and (light[1:-1][inside[1:-1]] > BRIGHT).all())
    return bool((area[edge] == 0).all() and (area[1:-1][inside[1:-1]] == _colours(inside)).all())


def hand_pixels(area: np.ndarray) -> int:
    """How many pixels have the colours of the pointer's hand."""
    if from_browser():
        area = snapped(area, [tuple(c) for c in HAND.tolist()], NEAR_HAND)
    return int((area[:, :, None] == HAND).all(-1).any(-1).sum())


def fingerprint(slot: np.ndarray) -> str:
    """The same for every slot with this item. It leaves out where the count, a time limit's clock and the frame of the chosen item are."""
    return hashlib.sha256(slot[2:18, 12:30].tobytes()).hexdigest()[:16]


def count(slot: np.ndarray, left: int = 0) -> int | None:
    """The number at the slot's bottom left, or None. `left` is where its outline begins."""
    text, pen = "", left
    while True:
        for digit, (inside, outline) in _digits().items():
            area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
            edge = outline.copy()
            edge[:, 0] &= bool(text)  # the frame of the chosen item covers the first digit's left edge
            if area.shape[:2] == inside.shape and _digit_at(area, inside, edge):
                text, pen = text + digit, pen + inside.shape[1]
                break
        else:
            after = slot[DIGITS_TOP - 1:DIGITS_TOP + 10, pen:pen + 8]
            hidden = hand_pixels(after) >= HIDES or _partly_hidden(slot, pen)
            return int(text) if text and not hidden else None


def _partly_hidden(slot: np.ndarray, pen: int) -> bool:
    """Whether part of another digit can be seen here: its upper or lower rows, or its left side where the last column of slots is cut off."""
    for inside, outline in _digits().values():
        area = slot[DIGITS_TOP - 1:DIGITS_TOP - 1 + inside.shape[0], pen:pen + inside.shape[1]]
        width = area.shape[1]
        if width < 5:  # no room for a digit
            continue
        inside, outline = inside[:, :width], outline[:, :width]
        if from_browser():  # each row of a digit has its own fill colour, which item art seldom has; brightness alone would match it
            fill = np.pad(FILL, ((1, 1), (0, 0))).astype(np.int16)[:area.shape[0], None]
            right = np.where(inside, (np.abs(area.astype(np.int16) - fill) <= NEAR_FILL).all(-1), np.where(outline, brightness(area) < DARK, True))
        else:
            right = np.where(inside, (area == np.pad(FILL, ((1, 1), (0, 0)))[:, None]).all(-1), np.where(outline, (area == 0).all(-1), True))
        if right[:4].all() or right[-4:].all():
            return True
    return False


def _colours(inside: np.ndarray) -> np.ndarray:
    return np.broadcast_to(FILL[:, None], (*inside[1:-1].shape, 3))[inside[1:-1]]
