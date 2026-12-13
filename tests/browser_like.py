"""Pictures like those a browser's screen sharing sends, made from exact ones, for tests.

Chrome on a Mac sends NV12 in BT.709's limited range: brightness for every pixel in 219 steps, colour once per 2 x 2 block.
Its pictures also differ from the game's by a step or two from pixel to pixel, which `noise` stands for. The same model as
`tools/measure_tolerant_reading.py`, with that noise added.
"""

from __future__ import annotations

import cv2
import numpy as np

TO_YUV = np.array([[0.2126, 0.7152, 0.0722], [-0.1146, -0.3854, 0.5], [0.5, -0.4542, -0.0458]])  # BT.709, from red-green-blue
FROM_YUV = np.linalg.inv(TO_YUV)


def browser_like(bgr: np.ndarray, down: int = 0, across: int = 0, noise: float = 1.0, seed: int = 0, smooth: bool = False) -> np.ndarray:
    """Colour averaged over 2 x 2 blocks that start `down` and `across` pixels in; brightness rounded to 219 steps, with
    up to `noise` steps added at random. With `smooth`, each pixel's colour is interpolated between the blocks around it
    rather than taken from its own block, as Chrome's pictures show: there a colour spreads into the pixels beside it, which
    on a doubled interface is the only change big enough to matter."""
    yuv = (bgr[..., ::-1].astype(np.float64) / 255) @ TO_YUV.T
    height, width = yuv.shape[:2]
    jitter = np.random.default_rng(seed).uniform(-noise, noise, (height, width))
    y = np.clip(np.round(16 + 219 * yuv[..., 0] + jitter), 16, 235)
    colour = []
    for plane in (yuv[..., 1], yuv[..., 2]):
        padded = np.pad(128 + 224 * plane, ((down, (down + height) % 2), (across, (across + width) % 2)), mode="edge")
        blocks = padded.reshape(padded.shape[0] // 2, 2, padded.shape[1] // 2, 2).mean(axis=(1, 3)).round()
        if smooth:  # block centres sit between the pixels of each block; interpolate linearly between them
            rows, columns = blocks.shape
            spread = cv2.resize(blocks, (2 * columns, 2 * rows), interpolation=cv2.INTER_LINEAR)
            colour.append(spread[down:down + height, across:across + width])
        else:
            colour.append(np.repeat(np.repeat(blocks, 2, 0), 2, 1)[down:down + height, across:across + width])
    yuv = np.stack([(y - 16) / 219, (colour[0] - 128) / 224, (colour[1] - 128) / 224], -1)
    return np.clip(np.round((yuv @ FROM_YUV.T) * 255), 0, 255).astype(np.uint8)[..., ::-1]
