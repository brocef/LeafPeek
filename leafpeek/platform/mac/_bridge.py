"""Small helpers for calling Apple's frameworks from Python.

ScreenCaptureKit reports results through completion handlers that run on one of its own threads. `wait_for`
turns such a call into an ordinary blocking call with a time limit.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

import numpy as np
import Quartz


class Timeout(Exception):
    pass


def wait_for(start: Callable[[Callable[..., None]], None], timeout: float,
             cancel: threading.Event | None = None) -> tuple[Any, ...]:
    """Calls `start(handler)` and waits for the handler to be called; returns the handler's arguments.

    Raises Timeout when no answer comes within `timeout` seconds, or as soon as `cancel` is set.
    """
    done = threading.Event()
    result: list[tuple[Any, ...]] = []

    def handler(*args: Any) -> None:
        result.append(args)
        done.set()

    start(handler)
    deadline = time.monotonic() + timeout
    while not done.wait(0.02):
        if cancel is not None and cancel.is_set():
            raise Timeout("cancelled: the frame source was closed")
        if time.monotonic() >= deadline:
            raise Timeout(f"no answer within {timeout} s")
    return result[0]


def cgimage_to_bgr(image: Any) -> np.ndarray:
    """A CGImage as a blue-green-red numpy array (copies the pixels)."""
    width, height = Quartz.CGImageGetWidth(image), Quartz.CGImageGetHeight(image)
    bytes_per_row = Quartz.CGImageGetBytesPerRow(image)
    provider = Quartz.CGImageGetDataProvider(image)
    data = bytes(Quartz.CGDataProviderCopyData(provider))
    # The last row may be stored without its padding, so the buffer can be shorter than height × bytes per row.
    padded = np.zeros(height * bytes_per_row, dtype=np.uint8)
    padded[: len(data)] = np.frombuffer(data, dtype=np.uint8)[: height * bytes_per_row]
    raw = padded.reshape(height, bytes_per_row)
    bits = Quartz.CGImageGetBitsPerPixel(image)
    if bits != 32:
        raise ValueError(f"unexpected pixel format: {bits} bits per pixel")
    pixels = raw[:, : width * 4].reshape(height, width, 4)
    info = Quartz.CGImageGetBitmapInfo(image)
    byte_order = info & Quartz.kCGBitmapByteOrderMask
    if byte_order == Quartz.kCGBitmapByteOrder32Little:
        return np.ascontiguousarray(pixels[:, :, :3])  # stored blue, green, red, alpha
    return np.ascontiguousarray(pixels[:, :, [3, 2, 1]] if (info & Quartz.kCGBitmapAlphaInfoMask) in (
        Quartz.kCGImageAlphaPremultipliedFirst, Quartz.kCGImageAlphaFirst, Quartz.kCGImageAlphaNoneSkipFirst
    ) else pixels[:, :, [2, 1, 0]])
