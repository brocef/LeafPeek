"""The interface between the Windows frame source (`capture.py`) and a capture session (`wgc.py`, or a test's fake).

`capture.py` depends only on this interface, never on Windows.Graphics.Capture itself, so its logic is tested on any computer
with a fake session; `wgc.py` implements it with PyWinRT.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Protocol

import numpy as np

from leafpeek.platform.base import Size


ACCESS_DENIED = 0x80070005  # E_ACCESSDENIED: Windows refused, for example through its privacy setting for screen capture


def code_text(code: int) -> str:
    """A Windows error code as Windows writes it, for example 0x80070005, whether it was given signed or unsigned."""
    return f"0x{int(code) & 0xFFFFFFFF:08X}"


def described(error: BaseException) -> str:
    """An error's message, with its Windows error code in Windows' own form when it has one, so that a session's error
    text still says whether access was denied."""
    text = str(error) or type(error).__name__
    code = getattr(error, "winerror", None) or getattr(error, "hresult", None)
    if code is not None and code_text(code).lower() not in text.lower():
        text = f"{text} ({code_text(code)})"
    return text


class Replaced(Exception):
    """A picture was replaced by a newer one, and its buffer given back to Windows, before it could be read. The grab then
    takes the newer one."""


class Picture(Protocol):
    """One picture from a session: when it arrived (`time.monotonic()`), its size, and `read`, which calls `use(buffer,
    row_length)` with the picture's blue-green-red-alpha bytes, rows `row_length` bytes apart, and returns what `use`
    returns. The buffer is Windows' memory and is valid only during the call. `read` raises `Replaced` if the picture was
    given back before the read began."""

    arrived: float
    size: Size

    def read(self, use: Callable[[Any, int], np.ndarray]) -> np.ndarray: ...


class Session(Protocol):
    """One running capture of one window."""

    started: float  # when it started (`time.monotonic()`)
    last_arrival: float | None  # when its newest picture arrived, or None if none has
    item_closed: bool  # Windows says the window it pictures is closed
    error: str | None  # what went wrong inside the session, if anything

    def newest_after(self, since: float, timeout: float) -> Picture | None:
        """The newest picture that arrived after `since`, waiting up to `timeout` seconds for one."""

    def stop(self) -> None:
        """Stops the session and frees its frame pool; it has finished stopping when this returns."""
