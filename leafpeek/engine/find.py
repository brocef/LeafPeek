"""Finding a small picture that the game always draws with the same pixels, wherever it is."""

from __future__ import annotations

import cv2
import numpy as np


_last: tuple[np.ndarray, np.ndarray] | None = None
ROUGH = 40  # `Finder.near`: how far each of the few first pixels may be off, in every channel; then the whole picture decides
MOST = 2000  # `Finder.near`: places left after those pixels, beyond which the picture is taken to have nothing to find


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


def _listed(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The rows and columns where a mask of 0 and 255 is not 0, as `np.nonzero` gives them: row by row, left to right. OpenCV's
    listing is several times faster on a large mask (the large-frames item), but gives (x, y) points, None for an empty mask, and
    another integer type."""
    points = cv2.findNonZero(np.ascontiguousarray(mask))
    if points is None:
        return np.zeros(0, np.intp), np.zeros(0, np.intp)
    points = points.reshape(-1, 2)
    return points[:, 1].astype(np.intp), points[:, 0].astype(np.intp)


class Finder:
    def __init__(self, picture: np.ndarray, only: np.ndarray | None = None) -> None:
        """`only` says which of its pixels count, when the others show what is behind it."""
        self._picture = _packed(picture)
        self._bgr = np.ascontiguousarray(picture)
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

    def near(self, pixels: np.ndarray, limit: float, rough: int | tuple[int, int, int] = ROUGH) -> list[tuple[int, int]]:
        """The left and top of the one place where the picture appears nearly, for a browser's pictures, whose colours are near the
        game's but never exact; or no place. Near means a mean squared difference per value under `limit`. The same few pixels that
        `places` checks first, each allowed to be up to `rough` off in every channel (or so much in blue, green and red), rule out
        nearly every place quickly; the rest are scored in full."""
        height, width = self._bgr.shape[:2]
        rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
        if rows <= 0 or columns <= 0:
            return []
        pixels = np.ascontiguousarray(pixels)
        possible = None
        # One pixel rules out nearly every place, unless it is grey, black or white, as much of the game is; then a second one too.
        for y, x in self._points[:1 if len(set(self._bgr[self._points[0]].tolist())) > 1 else 2]:
            colour = self._bgr[y, x].astype(int)
            fits = cv2.inRange(pixels[y:y + rows, x:x + columns], np.clip(colour - rough, 0, 255), np.clip(colour + rough, 0, 255))
            possible = fits if possible is None else possible & fits
        tops, lefts = _listed(possible)
        for y, x in self._points:
            fits = (np.abs(pixels[tops + y, lefts + x].astype(np.int16) - self._bgr[y, x]) <= rough).all(axis=-1)
            tops, lefts = tops[fits], lefts[fits]
        if len(tops) > MOST:  # a picture full of its colours: nothing in it can be told apart
            return []
        only = self._only[..., None]
        scores = [float((((pixels[y:y + height, x:x + width].astype(np.int32) - self._bgr) ** 2) * only).sum()) / (self._only.sum() * 3)
                  for y, x in zip(tops, lefts)]
        near = [(score, int(x), int(y)) for score, y, x in zip(scores, tops, lefts) if score < limit]
        return [min(near)[1:]] if near else []
