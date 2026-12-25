"""The screens before play: the login, "Select a world/channel" and "Select a character" (design section 6.3a).

The game draws the same open book on a wooden table behind all three. Four pieces of the book's edge, where no text of the game
ever stands, are its marks: the spine's top, the page's top right corner, the clasp and the spine's foot. They were cut from a
recording of 2026-12-25 and are compared in grey, so a book that fades to black is still found. In 163 stored pictures with the
book at least three marks reached 0.9; in 8,061 others the best single one reached 0.705 (work item
2026-12-25-hide-the-overlay-while-the-launcher-the-login-the-world-and-channel-or-the-character-select-screen-is-shown).
"""

from __future__ import annotations

from functools import cache

import cv2
import numpy as np

from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import pictures

# The marks' places (x, y, width, height) by the size of the game's picture. Only measured sizes: how the game draws the book at another
# one was not seen, so there it is not recognised. The marks are never searched for anywhere else.
PLACES = {(1366, 768): ((190, 48, 70, 34), (1100, 60, 85, 70), (1085, 650, 105, 95), (150, 690, 150, 60))}
MATCH = 0.9  # of the correlation: 1 is the same but for brightness and contrast, 0 is unrelated
ENOUGH = 3  # marks of the four, so that the mouse pointer or a window can cover one
TITLE_BAR = 40  # the most rows that a browser's picture of the window can have above the game


@cache
def marks() -> tuple[np.ndarray, ...]:
    """The marks in grey. Their file holds them side by side, in the order of their places."""
    together, found, left = pictures.read(TEMPLATES / "before-play.png", cv2.IMREAD_GRAYSCALE), [], 0
    for _, _, width, height in PLACES[1366, 768]:
        found.append(together[:height, left:left + width])
        left += width
    return tuple(found)


def _varying(grey: np.ndarray) -> tuple[np.ndarray, float]:
    """How each pixel differs from the mean, and the size of all these differences together."""
    away = grey.astype(np.float32)
    away -= away.mean()
    return away, float(np.sqrt(np.vdot(away, away)))


@cache
def _prepared() -> tuple[tuple[np.ndarray, float], ...]:
    return tuple(_varying(mark) for mark in marks())


def _like(piece: np.ndarray, mark: tuple[np.ndarray, float]) -> float:
    away, size = _varying(cv2.cvtColor(piece, cv2.COLOR_BGR2GRAY))
    return float(np.vdot(away, mark[0])) / (size * mark[1]) if size >= 1 else 0.0  # a piece of one colour is like nothing


def _measured(pixels: np.ndarray) -> tuple[int, int, int] | None:
    """The size among `PLACES` whose places hold for this picture, and how many pixels of it one of the game's takes; None for any other
    size. Above the game there may be a title bar. A browser sends exactly twice the size from a Retina screen."""
    height, width = pixels.shape[:2]
    for scale in (1, 2):
        if width % scale or height % scale:
            continue
        for wide, high in PLACES:
            if width // scale == wide and high <= height // scale <= high + TITLE_BAR:
                return wide, high, scale
    return None


def known_size(pixels: np.ndarray) -> bool:
    """Whether the book would be recognised in a picture of this size."""
    return _measured(pixels) is not None


def book_at(pixels: np.ndarray) -> np.ndarray | None:
    """The picture at the game's normal size when it shows the book, else None, as for all that is no colour picture of whole bytes. A title bar
    above the game stays in it, so places in it are counted from the bottom."""
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3:
        return None
    size = _measured(pixels)
    if size is None:
        return None
    wide, high, scale = size
    if scale == 2:
        pixels = cv2.resize(pixels, (pixels.shape[1] // 2, pixels.shape[0] // 2), interpolation=cv2.INTER_AREA)
    above = pixels.shape[0] - high
    found = sum(_like(pixels[above + y:above + y + h, x:x + w], mark) >= MATCH for (x, y, w, h), mark in zip(PLACES[wide, high], _prepared()))
    return pixels if found >= ENOUGH else None
