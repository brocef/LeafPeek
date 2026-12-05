"""Choosing which recorded frames to label (milestone 0 spec, "leafpeek collect").

`distinct` keeps a frame when its bottom eighth, where the status bar sits, differs from the last kept frame's by
more than a threshold: the mean absolute difference per channel on the 0–255 scale (4 to begin with). So a
player standing still gives one sample, not hundreds of near-identical ones.
"""

from __future__ import annotations

import numpy as np

DEFAULT_THRESHOLD = 4.0


def bottom_eighth(pixels: np.ndarray) -> np.ndarray:
    height = pixels.shape[0]
    return pixels[height - max(1, height // 8):]


class All:
    def offer(self, name: str, pixels: np.ndarray) -> bool:
        return True


class Distinct:
    def __init__(self, threshold: float = DEFAULT_THRESHOLD) -> None:
        self.threshold = threshold
        self._last: np.ndarray | None = None

    def offer(self, name: str, pixels: np.ndarray) -> bool:
        part = bottom_eighth(pixels).astype(np.int16)
        if self._last is not None and self._last.shape == part.shape:
            if float(np.abs(part - self._last).mean()) <= self.threshold:
                return False
        self._last = part
        return True


def make(rule: str, threshold: float = DEFAULT_THRESHOLD) -> All | Distinct:
    return Distinct(threshold) if rule == "distinct" else All()
