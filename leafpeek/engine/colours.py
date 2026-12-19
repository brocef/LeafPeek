"""Near colours, for pictures that come through a browser's screen sharing: their colours are near the game's, never exact."""

from __future__ import annotations

from collections.abc import Iterable

import cv2
import numpy as np

# From this many pixels `snapped` works on 8-bit values with OpenCV, which gives the same copy several times faster on a large area
# (a shop window of 376 x 461 with 12 colours: 62 ms to 12). It costs about 7 microseconds a colour however small the area, so below
# this the way before is quicker, and is kept: measured today/new, 6 colours at 128 pixels 43/44 µs and at 256 pixels 72/48 µs,
# 12 colours at 192 pixels 80/87 µs and at 256 pixels 101/89 µs. Work item 2026-12-18-read-an-open-shop-in-a-browser-s-picture-in-less-time.
FEWEST_PIXELS = 256


def snapped(area: np.ndarray, colours: Iterable[tuple[int, int, int]], limit: int) -> np.ndarray:
    """A copy of `area` (blue, green, red) in which each pixel whose largest channel difference from its nearest colour in `colours` is
    at most `limit` takes that colour. The rest are kept, and so is a pixel equally near two of them, since it cannot be told which it is.
    Readers that compare exact colours can then read the copy as they read the game's own pixels."""
    palette = np.array(list(colours), np.int16)
    if area.ndim == 3 and area.shape[-1] == 3 and area.dtype == np.uint8 and limit < 255 and area.shape[0] * area.shape[1] >= FEWEST_PIXELS:
        return _snapped_8_bit(area, palette, limit)
    distance = np.abs(area[..., None, :].astype(np.int16) - palette).max(axis=-1)
    order = np.argsort(distance, axis=-1, kind="stable")
    nearest = np.take_along_axis(distance, order[..., :1], -1)[..., 0]
    second = np.take_along_axis(distance, order[..., 1:2], -1)[..., 0] if len(palette) > 1 else np.full(nearest.shape, np.iinfo(np.int16).max)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[order[..., 0][chosen]].astype(area.dtype)
    return result


def _snapped_8_bit(area: np.ndarray, palette: np.ndarray, limit: int) -> np.ndarray:
    """`snapped` for an 8-bit picture and a limit under 255: the same copy, worked out colour by colour. Each distance is capped at
    `limit + 1`, which changes nothing: a colour farther than the limit is never taken, and cannot tie with one within it. Of
    colours equally near, the first is kept, as the stable sort above keeps it."""
    area = np.ascontiguousarray(area)
    cap = np.uint8(limit + 1)
    nearest = np.full(area.shape[:2], cap, np.uint8)
    second = nearest.copy()
    which = np.zeros(area.shape[:2], np.uint8 if len(palette) <= 256 else np.intp)
    for number, colour in enumerate(palette.tolist()):
        difference = cv2.absdiff(area, np.full(area.shape, colour, np.uint8))
        distance = cv2.max(cv2.max(difference[..., 0], difference[..., 1]), difference[..., 2])
        np.minimum(distance, cap, out=distance)
        closer = distance < nearest
        np.minimum(second, np.where(closer, nearest, distance), out=second)
        which[closer] = number
        np.minimum(nearest, distance, out=nearest)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[which[chosen]].astype(np.uint8)
    return result


def brightness(area: np.ndarray) -> np.ndarray:
    """How bright each pixel is, from 0 to 255: BT.709, the weights a browser's video uses (blue, green, red). Brightness comes through
    a browser for every pixel, while colour is shared between neighbours."""
    area = area.astype(float)
    return 0.0722 * area[..., 0] + 0.7152 * area[..., 1] + 0.2126 * area[..., 2]


def near(area: np.ndarray, colours: Iterable[tuple[int, int, int]], limit: int) -> np.ndarray:
    """Where a pixel's largest channel difference from one of `colours` is at most `limit`."""
    palette = np.array(list(colours), np.int16)
    return (np.abs(area[..., None, :].astype(np.int16) - palette).max(axis=-1) <= limit).any(axis=-1)
