"""Finding a small picture that the game always draws with the same pixels, wherever it is."""

from __future__ import annotations

import cv2
import numpy as np


_last: tuple[np.ndarray, np.ndarray] | None = None


def _packed(pixels: np.ndarray) -> np.ndarray:
    """One number per pixel, which compares faster than three. The last picture's are kept, since every reader searches the same picture."""
    global _last
    last = _last
    if last is not None and last[0] is pixels:
        return last[1]
    packed = cv2.cvtColor(np.ascontiguousarray(pixels), cv2.COLOR_BGR2BGRA).view(np.uint32)[..., 0]
    if not pixels.flags.writeable:  # otherwise it could change in place
        _last = pixels, packed
    return packed


class Finder:
    def __init__(self, picture: np.ndarray, only: np.ndarray | None = None) -> None:
        """`only` says which of its pixels count, when the others show what is behind it."""
        self._picture = _packed(picture)
        self._only = np.ones(self._picture.shape, bool) if only is None else only
        height, width = self._picture.shape
        # A few pixels of different colours rule out nearly every place. The rarest colours come first.
        colours, where, counts = np.unique(self._picture, return_index=True, return_counts=True)
        first = [int(where[i]) for i in np.argsort(counts, kind="stable")[:4]]
        spread = [int(n) for n in np.linspace(0, height * width - 1, 5)]
        points = [n for n in dict.fromkeys(first + spread) if self._only.flat[n]]
        # The first two differ, if any do, so that an area of one colour is ruled out at once.
        start = points[0]
        points.sort(key=lambda n: n != start and self._picture.flat[n] == self._picture.flat[start])
        self._points = [divmod(n, width) for n in points]

    def places(self, pixels: np.ndarray) -> list[tuple[int, int]]:
        """The left and top of every place where the picture appears exactly."""
        height, width = self._picture.shape
        rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
        if rows <= 0 or columns <= 0:
            return []
        packed = _packed(pixels)
        possible = np.ones((rows, columns), bool)
        for y, x in self._points[:2]:
            possible &= packed[y:y + rows, x:x + columns] == self._picture[y, x]
        tops, lefts = np.divmod(np.flatnonzero(possible), columns)
        for y, x in self._points[2:]:
            fits = packed[tops + y, lefts + x] == self._picture[y, x]
            tops, lefts = tops[fits], lefts[fits]
        return [(int(x), int(y)) for y, x in zip(tops, lefts) if (packed[y:y + height, x:x + width] == self._picture)[self._only].all()]
