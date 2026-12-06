"""Near colours, for pictures that come through a browser's screen sharing: their colours are near the game's, never exact."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np


def snapped(area: np.ndarray, colours: Iterable[tuple[int, int, int]], limit: int) -> np.ndarray:
    """A copy of `area` (blue, green, red) in which each pixel whose largest channel difference from its nearest colour in `colours` is
    at most `limit` takes that colour. The rest are kept, and so is a pixel equally near two of them, since it cannot be told which it is.
    Readers that compare exact colours can then read the copy as they read the game's own pixels."""
    palette = np.array(list(colours), np.int16)
    distance = np.abs(area[..., None, :].astype(np.int16) - palette).max(axis=-1)
    order = np.argsort(distance, axis=-1, kind="stable")
    nearest = np.take_along_axis(distance, order[..., :1], -1)[..., 0]
    second = np.take_along_axis(distance, order[..., 1:2], -1)[..., 0] if len(palette) > 1 else np.full(nearest.shape, np.iinfo(np.int16).max)
    chosen = (nearest <= limit) & (nearest < second)
    result = area.copy()
    result[chosen] = palette[order[..., 0][chosen]].astype(area.dtype)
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
