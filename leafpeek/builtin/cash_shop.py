"""The Cash Shop's own screen, at 2560 x 1440 (design section 7.4).

It has no status bar, and no other world can be entered from it. Four pieces of it are its marks: the headings "Preview", "Cash Inventory" and
"Item Inventory", and the tab "CART". They were cut from a recording of 2026-12-26, and each is compared in grey with its own place only. The corner of the
book there is none of them, since the screens before play show a book too. At 1366 x 768 nobody needs to know the screen, and at no other size was it seen."""

from __future__ import annotations

from functools import cache

import cv2
import numpy as np

from leafpeek.builtin.before_play import halved, like, measured, varying
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import pictures

SIZE = (2560, 1440)
NAMES = ("Preview", "Cash Inventory", "Item Inventory", "CART")
PLACES = ((340, 112, 130, 46), (340, 758, 250, 52), (340, 1040, 250, 50), (2040, 155, 165, 70))  # left, top, width, height
MATCH = 0.8  # of the correlation: 0.889 or more in every form in which a browser's picture can come, and 0.412 at most in 7,763 other pictures
ENOUGH = 3  # marks of the four, so that the mouse pointer, or a cart that is open, can take one away


@cache
def _marks() -> tuple[tuple[np.ndarray, float], ...]:
    """The marks, which stand side by side in their file, in the order of their places."""
    together, found, left = pictures.read(TEMPLATES / "cash-shop.png", cv2.IMREAD_GRAYSCALE), [], 0
    for _, _, width, height in PLACES:
        found.append(varying(together[:height, left:left + width]))
        left += width
    return tuple(found)


def scores(pixels: np.ndarray) -> list[float] | None:
    """How alike each mark's place is to the mark. None for a picture of another size, or one that is not in colour and whole bytes."""
    if pixels.dtype != np.uint8 or pixels.ndim != 3 or pixels.shape[2] != 3 or (size := measured(pixels)) is None or size[:2] != SIZE:
        return None
    scale, found = size[2], []
    above = pixels.shape[0] // scale - SIZE[1]  # a browser's title bar
    for (x, y, width, height), mark in zip(PLACES, _marks()):
        piece = pixels[scale * (above + y):scale * (above + y + height), scale * x:scale * (x + width)]
        found.append(like(halved(piece) if scale == 2 else piece, mark))
    return found


def in_sight(pixels: np.ndarray) -> bool:
    """Whether the picture shows the Cash Shop."""
    found = scores(pixels)
    return found is not None and sum(score >= MATCH for score in found) >= ENOUGH
