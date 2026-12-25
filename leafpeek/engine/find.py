"""Finding a small picture that the game always draws with the same pixels, wherever it is."""

from __future__ import annotations

from functools import lru_cache

import cv2
import numpy as np


# The picture searched exactly last, and its pixels as one number each (`_packed`). This and `_fits` stay as long as the program runs, outside
# the 10 MB of an engine's memory (`leafpeek.engine.kept`), and each holds one picture at most: here 7 bytes for each of its pixels, the
# picture's own 3 among them, and 4 in `_fits`. At 1280 x 720 that is 6.5 and 3.7 MB, and 2.8 less when both hold the same picture.
_last: tuple[np.ndarray, np.ndarray] | None = None
ROUGH = 40  # `Finder.near`: how far each of the few first pixels may be off, in every channel; then the whole picture decides
MOST = 2000  # `Finder.near`: places left after those pixels, beyond which the picture is taken to have nothing to find
# `Finder.near`: places left after the first pixel, beyond which the next one is also tested over the whole picture with OpenCV
# before the places are listed. One more test over a 1280 x 720 picture costs about 0.3 ms; testing a pixel place by place costs
# about as much at a few thousand places. The minimap's button leaves about 28,000 places in a browser's picture, the shops' coins
# about 4,800 (work item 2026-12-21-find-the-panels-faster-in-browser-pictures-look-near-where-each-was-last-and-search-for-the-description).
MANY = 8000
# `Finder.places`: places left after the first pixel, up to which the second is tested place by place and not over the whole picture. Most first
# pixels, the rarest colour of what is looked for, leave none.
FEW = 1000
# `Finder.near`: the rows and columns apart of the pixels summed first, for every place at once. A place whose sum over them alone
# already reaches the limit cannot be near, as the other pixels only add to it. On the inventory's title it leaves about 10 places
# of 300 to sum in full.
SAMPLE = (3, 4)
CHUNK = 256  # places whose pixels are copied at once, to sum them: about 2 MB for the inventory's title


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


Colours = tuple[tuple[int, int, int], tuple[int, int, int]]  # the least and the most a pixel may have in blue, green and red
WHOLE = 100_000  # a picture of fewer pixels is tested directly by `fitting`
# The colours looked for last, at most eight, and for the last picture which of them each pixel fits: one bit for each, in their order.
# What they hold is told at `_last`.
_looked_for: tuple[Colours, ...] = ()
_fits: tuple[np.ndarray, tuple[Colours, ...], np.ndarray] | None = None


def fitting(pixels: np.ndarray, colours: Colours, piece: tuple[slice, slice] = np.s_[:, :]) -> np.ndarray:
    """Which pixels of this piece of the picture fit these colours, as `cv2.inRange` tells: 255 where they do and 0 elsewhere.

    Every picture is searched for the same few colours, by several readers. One look-up for each channel tells for all of them at once which
    pixels fit: in a browser, at 1280 x 720, 4 ranges take 3.7 ms and 8 take 5.5, where `cv2.inRange` takes 1.5 for each (one range alone
    takes 2.2). So the colours looked for last are kept, and a picture that cannot change is looked up once, when it is first asked about.
    Colours that were not known by then are tested directly, and are in the look-up of the next picture. Any order of asking gives the same
    answers."""
    global _looked_for, _fits
    if pixels.flags.writeable or pixels.shape[0] * pixels.shape[1] < WHOLE:
        return cv2.inRange(np.ascontiguousarray(pixels[piece]), *colours)
    known, last = _looked_for, _fits
    if colours not in known:
        known = _looked_for = (*known, colours)[-8:]
    if last is None or last[0] is not pixels:
        bits = None
        for channel, plane in enumerate(cv2.split(pixels)):
            one = cv2.LUT(plane, _bits_by_value(known, channel))
            bits = one if bits is None else cv2.bitwise_and(bits, one)
        last = _fits = pixels, known, bits
    elif colours not in last[1]:
        return cv2.inRange(np.ascontiguousarray(pixels[piece]), *colours)
    return cv2.compare(cv2.bitwise_and(np.ascontiguousarray(last[2][piece]), 1 << last[1].index(colours)), 0, cv2.CMP_NE)


@lru_cache(maxsize=64)
def _bits_by_value(known: tuple[Colours, ...], channel: int) -> np.ndarray:
    """For each value of this channel, the bits of the colours that allow it."""
    value = np.arange(256)
    return sum(((low[channel] <= value) & (value <= high[channel])).astype(np.uint8) << n for n, (low, high) in enumerate(known)).astype(np.uint8)


def _listed(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The rows and columns where a mask (of 0 and 255, or a boolean one seen as bytes) is not 0, as `np.nonzero` gives them: row by
    row, left to right. OpenCV's listing is several times faster on a large mask (the large-frames item), but gives (x, y) points,
    None for an empty mask, and another integer type."""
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
        self._colours: dict[int | tuple[int, int, int], list[Colours]] = {}  # `_rough_colours`, by how far off

    def places(self, pixels: np.ndarray) -> list[tuple[int, int]]:
        """The left and top of every place where the picture appears exactly."""
        height, width = self._picture.shape
        rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
        if rows <= 0 or columns <= 0:
            return []
        packed = _packed(pixels)
        # The first pixel over the whole picture with OpenCV, and the second too while many places are left, on the packed pixels read as
        # signed numbers: the same bits are equal either way. Listed row by row, left to right, as NumPy lists them.
        signed, possible, tested = packed.view(np.int32), None, 0
        for y, x in self._points[:2]:
            if tested and cv2.countNonZero(possible) <= FEW:
                break
            fits = cv2.compare(signed[y:y + rows, x:x + columns], int(self._picture[y, x].view(np.int32)), cv2.CMP_EQ)
            possible, tested = fits if possible is None else cv2.bitwise_and(possible, fits), tested + 1
        tops, lefts = _listed(possible)
        for y, x in self._points[tested:]:
            fits = packed[tops + y, lefts + x] == self._picture[y, x]
            tops, lefts = tops[fits], lefts[fits]
        return [(int(x), int(y)) for y, x in zip(tops, lefts) if (packed[y:y + height, x:x + width] == self._picture)[self._only].all()]

    def near(self, pixels: np.ndarray, limit: float, rough: int | tuple[int, int, int] = ROUGH) -> list[tuple[int, int]]:
        """The left and top of the one place where the picture appears nearly, for a browser's pictures, whose colours are near the
        game's but never exact; or no place. Near means a mean squared difference per value under `limit`. The same few pixels that
        `places` checks first, each allowed to be up to `rough` off in every channel (or so much in blue, green and red), rule out
        nearly every place quickly; the rest are scored in full."""
        return self._near(pixels, limit, rough) or []

    def places_or_near(self, pixels: np.ndarray, limit: float, rough: int | tuple[int, int, int] = ROUGH) -> list[tuple[int, int]]:
        """`places`, and where it finds none, `near`. A place where the picture appears exactly is near too, with a score of 0, so the exact
        search is left out when the near one finds nothing, as for a window that is closed."""
        near = self._near(pixels, limit, rough)
        return near if near == [] and limit > 0 else self.places(pixels) or near or []  # under a limit of 0 not even an exact place is near

    def _near(self, pixels: np.ndarray, limit: float, rough: int | tuple[int, int, int]) -> list[tuple[int, int]] | None:
        """`near`; None when it gave up since too many places were left (`MOST`)."""
        height, width = self._bgr.shape[:2]
        rows, columns = pixels.shape[0] - height + 1, pixels.shape[1] - width + 1
        if rows <= 0 or columns <= 0:
            return []
        pixels = np.ascontiguousarray(pixels)
        tops, lefts = self._by_first_pixels(pixels, rows, columns, rough)
        flat = pixels.reshape(-1, 3)
        for (y, x), colours in zip(self._points, self._rough_colours(rough)):
            if not len(tops):
                return []
            there = flat.take((tops + y) * pixels.shape[1] + lefts + x, axis=0)[:, None]
            fits = cv2.inRange(there, *colours)[:, 0] > 0
            tops, lefts = tops[fits], lefts[fits]
        if len(tops) > MOST:  # a picture full of its colours: nothing in it can be told apart
            return None
        # Each place's score is its sum of squared differences, a whole number, over the number of values that count. A sample of
        # the pixels first (`SAMPLE`): its sum is at most the whole sum, so a place whose sample already scores at or over the limit
        # would score so in full too. Whole numbers are exact in any order, so the sums, and the scores, are those of one place at a time.
        count = self._only.sum() * 3
        template, only = self._bgr.astype(np.int32), self._only[..., None]
        kept = _sums(pixels, template, only, tops, lefts, SAMPLE) / count < limit
        tops, lefts = tops[kept], lefts[kept]
        scores = [float(total) / count for total in _sums(pixels, template, only, tops, lefts).tolist()]
        near = [(score, int(x), int(y)) for score, y, x in zip(scores, tops, lefts) if score < limit]
        return [min(near)[1:]] if near else []

    def _rough_colours(self, rough: int | tuple[int, int, int]) -> list[Colours]:
        """For each of `_points`, the colours at most `rough` off."""
        if rough not in self._colours:
            found = (self._bgr[y, x].astype(int) + np.array([[-1], [1]]) * rough for y, x in self._points)
            self._colours[rough] = [tuple(map(tuple, np.clip(one, 0, 255).tolist())) for one in found]
        return self._colours[rough]

    def _by_first_pixels(self, pixels: np.ndarray, rows: int, columns: int, rough: int | tuple[int, int, int]) -> tuple[np.ndarray, np.ndarray]:
        """The places left after testing the first of `_points` over the whole picture."""
        possible = None
        # One pixel rules out nearly every place, unless it is grey, black or white, as much of the game is; then a second one too.
        # While many places are left, the next pixel is tested over the whole picture too (`MANY`). Every pixel is tested at every
        # place listed all the same, so the places left are the same whatever the order of the tests.
        first = 1 if len(set(self._bgr[self._points[0]].tolist())) > 1 else 2
        for n, ((y, x), colours) in enumerate(zip(self._points, self._rough_colours(rough))):
            if n >= first and cv2.countNonZero(possible) <= MANY:
                break
            fits = fitting(pixels, colours, np.s_[y:y + rows, x:x + columns])
            possible = fits if possible is None else cv2.bitwise_and(possible, fits)
        return _listed(possible)


def _sums(pixels: np.ndarray, template: np.ndarray, only: np.ndarray, tops: np.ndarray, lefts: np.ndarray,
          every: tuple[int, int] = (1, 1)) -> np.ndarray:
    """Each place's sum of squared differences from the template (rows, columns, colour, as 32-bit whole numbers), over the pixels
    that count (`only`, with a last axis of 1), or over those of every so many rows and columns. The places' pixels are taken by their
    numbers, row by row, and not through a view of every window of the picture: that view takes no memory, but in name it is over 2 GB on
    a large picture, which NumPy refuses where memory is counted in 32 bits, as in a browser's WebAssembly."""
    step = np.s_[::every[0], ::every[1]]
    across = pixels.shape[1]
    within = (np.arange(template.shape[0])[:, None] * across + np.arange(template.shape[1]))[step]  # from a place's first pixel to each of its others
    template, only, firsts, pixels = template[step], only[step], tops * across + lefts, pixels.reshape(-1, 3)
    sums = np.zeros(len(tops), np.int64)
    for start in range(0, len(tops), CHUNK):
        patches = pixels.take(firsts[start:start + CHUNK, None, None] + within, axis=0).astype(np.int32)
        sums[start:start + CHUNK] = (((patches - template) ** 2) * only).sum(axis=(1, 2, 3), dtype=np.int64)
    return sums
