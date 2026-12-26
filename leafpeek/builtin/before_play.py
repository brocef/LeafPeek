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

NORMAL = (1366, 768)  # the size that the marks were cut at
# The marks' places (x, y, width, height) by the size of the game's picture. Only measured sizes: how the game draws the book at another
# one was not seen, so there it is not recognised. The marks are never searched for anywhere else. At 2560 x 1440 the game draws the same book
# 1.875 times as large; the places were measured in 69 pictures of LeafPeek's own capture on Windows, where the enlarged marks reached 0.986 or
# more, and the best single one of 4,743 other pictures 0.646.
PLACES = {NORMAL: ((190, 48, 70, 34), (1100, 60, 85, 70), (1085, 650, 105, 95), (150, 690, 150, 60)),
          (2560, 1440): ((356, 90, 131, 64), (2062, 112, 159, 131), (2034, 1219, 197, 178), (281, 1294, 281, 112))}
MATCH = 0.9  # of the correlation: 1 is the same but for brightness and contrast, 0 is unrelated
ENOUGH = 3  # marks of the four, so that the mouse pointer or a window can cover one
TITLE_BAR = 40  # the most rows that a browser's picture of the window can have above the game


@cache
def marks() -> tuple[np.ndarray, ...]:
    """The marks in grey. Their file holds them side by side, in the order of their places."""
    together, found, left = pictures.read(TEMPLATES / "before-play.png", cv2.IMREAD_GRAYSCALE), [], 0
    for _, _, width, height in PLACES[NORMAL]:
        found.append(together[:height, left:left + width])
        left += width
    return tuple(found)


def varying(grey: np.ndarray) -> tuple[np.ndarray, float]:
    """How each pixel differs from the mean, and the size of all these differences together."""
    away = grey.astype(np.float32)
    away -= away.mean()
    return away, float(np.sqrt(np.vdot(away, away)))


@cache
def _prepared(size: tuple[int, int]) -> tuple[tuple[np.ndarray, float], ...]:
    """The marks as large as the game draws them at this size, made once."""
    return tuple(varying(mark if size == NORMAL else cv2.resize(mark, (width, height), interpolation=cv2.INTER_LINEAR))
                 for (_, _, width, height), mark in zip(PLACES[size], marks()))


def like(piece: np.ndarray, mark: tuple[np.ndarray, float]) -> float:
    away, size = varying(cv2.cvtColor(piece, cv2.COLOR_BGR2GRAY))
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


def book_known(pixels: np.ndarray) -> bool:
    """Whether the book would be recognised in a picture of this size."""
    return _measured(pixels) is not None


def grid_known(pixels: np.ndarray) -> bool:
    """Whether `book_at` would give a picture of this size at 1366 x 768, for a reader whose own places on these screens are those of that size."""
    size = _measured(pixels)
    return size is not None and size[:2] == NORMAL


def at_normal(book: np.ndarray) -> np.ndarray:
    """The game's part of a picture that `book_at` gave, at 1366 x 768. The game enlarges these screens smoothly at a larger size, and smooth
    shrinking gives them back: pieces cut at the normal size were more alike than with `INTER_AREA`, in a sixth of the time."""
    wide, high, _ = _measured(book)
    game = book[-high:]
    return game if (wide, high) == NORMAL else cv2.resize(game, NORMAL, interpolation=cv2.INTER_LINEAR)


def _halved(pixels: np.ndarray) -> np.ndarray:
    return cv2.resize(pixels, (pixels.shape[1] // 2, pixels.shape[0] // 2), interpolation=cv2.INTER_AREA)


def book_at(pixels: np.ndarray) -> np.ndarray | None:
    """The picture when it shows the book, else None, as for all that is no colour picture of whole bytes.

    It is given at the size that the game drew it: one that a browser sent at twice the size is halved. So a game at 1366 x 768 gives its normal
    size, and a game at 2560 x 1440 a picture 2560 wide, in which everything stands 1.875 times as far from the corner. `grid_known` tells
    the two apart. A title bar above the game stays in it, so places in it are counted from the bottom."""
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3:
        return None
    size = _measured(pixels)
    if size is None:
        return None
    wide, high, scale = size
    above, found = pixels.shape[0] // scale - high, 0
    for (x, y, w, h), mark in zip(PLACES[wide, high], _prepared((wide, high))):
        piece = pixels[scale * (above + y):scale * (above + y + h), scale * x:scale * (x + w)]
        found += like(_halved(piece) if scale == 2 else piece, mark) >= MATCH  # only the pieces are halved, which is quicker
    if found < ENOUGH:
        return None
    return _halved(pixels) if scale == 2 else pixels
