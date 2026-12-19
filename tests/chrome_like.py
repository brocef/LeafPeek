"""Pictures as Chrome's screen sharing sends them, made from exact ones, for tests: from a Mac, or with `system="windows"` from Windows.

Chrome on Windows (`windows_like`), measured on 117,000 unchanging pixels of the owner's pictures of 2026-12-19 (work item
2026-12-19-player-shops-read-them-from-a-browser-s-screen-sharing-at-double-size): BT.601 in the whole numbers of the libyuv library, the
two colour values cut down and not rounded, and a block's colour the average of its four pixels. 99.2% of the pixels are within 1 of
Chrome's. Only lined-up pictures were seen from Windows. The rest of this text is about the Mac.

Chrome sends brightness for every pixel, in 219 steps, and one colour for each 2 x 2 block: that of the block's left column, its two
rows averaged (NV12, BT.709's limited range). Each pixel then gets a colour blended between the blocks around it. Compared with the
owner's shares (work item
2026-12-19-the-tests-browser-pictures-take-a-block-s-colour-from-both-columns-but-chrome-takes-it-from-the-left-one), at most 2
steps away are every pixel of the status bar's job and name at normal size (`test_browser_names.test_the_helper_sends_what_chrome_sent`),
and at least 99.99% of the pixels of an inventory's item pictures at normal size, and of inventories and shops at double size.

The blocks always begin at the corner of the picture that Chrome sends. Where the game's pixels lie against them is the start, (down,
across): (0, 0) is lined up, where each doubled pixel of the game fills one block; (1, 0) is a row off, as Chrome has sent it; (0, 1)
is a column off and (1, 1) both, which no share of a doubled interface has shown yet.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import replace
from unittest import mock

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.extend import Extension, Reading

TO_YUV = np.array([[0.2126, 0.7152, 0.0722], [-0.1146, -0.3854, 0.5], [0.5, -0.4542, -0.0458]])  # BT.709, from red-green-blue
FROM_YUV = np.linalg.inv(TO_YUV)
FROM_YUV_601 = np.linalg.inv(np.array([[0.299, 0.587, 0.114], [-0.299 / 1.772, -0.587 / 1.772, 0.5], [0.5, -0.587 / 1.402, -0.114 / 1.402]]))
STARTS = [(0, 0), (1, 0), (0, 1), (1, 1)]
LINED_UP = STARTS[0]
starts = pytest.mark.parametrize("start", STARTS, ids=["lined-up", "row-off", "column-off", "both-off"])
# For tests of the game's exact pixels and of a browser's: `browser` is False, or the start of the browser's picture (always true).
each_way = pytest.mark.parametrize("browser", [False, *STARTS], ids=["exact", "lined-up", "row-off", "column-off", "both-off"])


def chrome_like(bgr: np.ndarray, down: int = 0, across: int = 0, noise: float = 0.0, seed: int = 0) -> np.ndarray:
    """The picture Chrome would send. With `down` or `across` 1, the first row or column is the second of its block. `noise` adds up
    to so many of the 219 steps of brightness to each pixel at random: more than Chrome does, as a margin."""
    yuv = (bgr[..., ::-1].astype(np.float64) / 255) @ TO_YUV.T
    height, width = yuv.shape[:2]
    jitter = np.random.default_rng(seed).uniform(-noise, noise, (height, width)) if noise else 0
    planes = [(np.clip(np.round(16 + 219 * yuv[..., 0] + jitter), 16, 235) - 16) / 219]
    for plane in (yuv[..., 1], yuv[..., 2]):
        padded = np.pad(128 + 224 * plane, ((down, (down + height) % 2), (across, (across + width) % 2)), mode="edge")
        left = padded[:, ::2]
        blocks = ((left[::2] + left[1::2]) / 2).round()
        rows, columns = blocks.shape
        spread = cv2.resize(blocks, (2 * columns, 2 * rows), interpolation=cv2.INTER_LINEAR)
        planes.append((spread[down:down + height, across:across + width] - 128) / 224)
    return np.ascontiguousarray(np.clip(np.round((np.stack(planes, -1) @ FROM_YUV.T) * 255), 0, 255).astype(np.uint8)[..., ::-1])


def windows_like(bgr: np.ndarray, down: int = 0, across: int = 0, noise: float = 0.0, seed: int = 0) -> np.ndarray:
    """The picture Chrome on Windows would send; the arguments are those of `chrome_like`."""
    blue, green, red = (bgr[..., n].astype(np.int32) for n in range(3))
    height, width = blue.shape
    light = ((66 * red + 129 * green + 25 * blue + 0x1080) >> 8).astype(np.float64)
    if noise:
        light = np.clip(np.round(light + np.random.default_rng(seed).uniform(-noise, noise, light.shape)), 16, 235)
    padded = [np.pad(c, ((down, (down + height) % 2), (across, (across + width) % 2)), mode="edge") for c in (blue, green, red)]
    blue, green, red = ((p[::2, ::2] + p[1::2, ::2] + p[::2, 1::2] + p[1::2, 1::2] + 2) >> 2 for p in padded)
    planes = [(light - 16) / 219]
    for blocks in ((112 * blue - 74 * green - 38 * red + 0x8000) >> 8, (112 * red - 94 * green - 18 * blue + 0x8000) >> 8):
        rows, columns = blocks.shape
        spread = cv2.resize(blocks.astype(np.float64), (2 * columns, 2 * rows), interpolation=cv2.INTER_LINEAR)
        planes.append((spread[down:down + height, across:across + width] - 128) / 224)
    return np.ascontiguousarray(np.clip(np.round((np.stack(planes, -1) @ FROM_YUV_601.T) * 255), 0, 255).astype(np.uint8)[..., ::-1])


SENDERS = {"mac": chrome_like, "windows": windows_like}
systems = pytest.mark.parametrize("system", SENDERS)


def halved(bgr: np.ndarray) -> np.ndarray:
    """A doubled picture as the core reads it: each 2 x 2 block averaged."""
    return cv2.resize(bgr, (bgr.shape[1] // 2, bgr.shape[0] // 2), interpolation=cv2.INTER_AREA)


def moved(doubled: np.ndarray, down: int, across: int) -> np.ndarray:
    """The picture with its content `down` rows and `across` columns further from the corner, and an edge up to 2 pixels wide around it."""
    return np.pad(doubled, ((down, 2 - down), (across, 2 - across), (0, 0)), mode="edge")


def through_browser(pixels: np.ndarray, down: int = 0, across: int = 0, seed: int = 0, noise: float = 2.0, system: str = "mac") -> np.ndarray:
    """The game's pixels as Chrome sends a doubled interface that begins `down` rows and `across` columns from the corner of its
    picture, halved again from there as the core does. With noise, as a margin."""
    sent = SENDERS[system](moved(pixels.repeat(2, 0).repeat(2, 1), down, across), noise=noise, seed=seed)
    return halved(sent[down:down + 2 * pixels.shape[0], across:across + 2 * pixels.shape[1]])


def analysed(seen: np.ndarray, extensions: Iterable[Extension], start: tuple[int, int], font_set: str = "crossover") -> tuple[np.ndarray, dict[str, Reading], dict[str, ReadArea]]:
    """A halved picture (`through_browser`) read as the engine reads the double-size one it comes from, where it finds this start: that
    double-size picture, the readings, and the areas in it. Far quicker than sending a whole picture 1,440 pixels tall, which the engine needs to
    look for a start; `test_inventory.test_the_engine_finds_the_start_and_names_every_item_there` does that."""
    (down, across), frame, areas = start, extend.Frame, {}
    with mock.patch.object(extend, "Frame", lambda pixels, start=None: frame(pixels, start=(down, across))):
        readings = analyse(seen, extensions, areas, browser=True, font_set=font_set)
    areas = {name: replace(area, x=2 * area.x + across, y=2 * area.y + down, width=2 * area.width, height=2 * area.height, scale=2, down=down, across=across)
             for name, area in areas.items()}
    return moved(seen.repeat(2, 0).repeat(2, 1), down, across), readings, areas


def as_shown(pixels: np.ndarray, browser: bool | tuple[int, int], seed: int = 0) -> np.ndarray:
    """The pixels themselves, or as a browser sends them, for the tests that run `each_way`."""
    return through_browser(pixels, *browser, seed=seed) if browser else pixels
