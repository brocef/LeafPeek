"""Pictures as Chrome's screen sharing on a Mac sends them, made from exact ones, for tests.

Chrome keeps one colour for each 2 x 2 block: that of the block's left column, its two rows averaged. Each pixel then gets a colour
blended between the blocks around it, and its own brightness, in 219 steps. Measured on the owner's two shares of a normal-size
interface: no pixel of the job's and name's areas is more than 2 steps away, and about 90% are exact
(`test_browser_names.test_the_helper_sends_what_chrome_sent`). `browser_like` averages both columns of a block instead.
"""

from __future__ import annotations

import cv2
import numpy as np

from browser_like import FROM_YUV, TO_YUV


def chrome_like(bgr: np.ndarray, down: int = 0, across: int = 0) -> np.ndarray:
    """The picture Chrome would send. `down` and `across` (0 or 1) say where the blocks start: with 1, the first row or column is
    the second of its block."""
    yuv = (bgr[..., ::-1].astype(np.float64) / 255) @ TO_YUV.T
    height, width = yuv.shape[:2]
    planes = [(np.round(16 + 219 * yuv[..., 0]) - 16) / 219]
    for plane in (yuv[..., 1], yuv[..., 2]):
        padded = np.pad(128 + 224 * plane, ((down, (down + height) % 2), (across, (across + width) % 2)), mode="edge")
        left = padded[:, ::2]
        blocks = ((left[::2] + left[1::2]) / 2).round()
        rows, columns = blocks.shape
        spread = cv2.resize(blocks, (2 * columns, 2 * rows), interpolation=cv2.INTER_LINEAR)
        planes.append((spread[down:down + height, across:across + width] - 128) / 224)
    return np.ascontiguousarray(np.clip(np.round((np.stack(planes, -1) @ FROM_YUV.T) * 255), 0, 255).astype(np.uint8)[..., ::-1])


def halved(bgr: np.ndarray) -> np.ndarray:
    """A doubled picture as the core reads it: each 2 x 2 block averaged."""
    return cv2.resize(bgr, (bgr.shape[1] // 2, bgr.shape[0] // 2), interpolation=cv2.INTER_AREA)
