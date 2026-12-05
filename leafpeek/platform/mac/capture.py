"""Taking pictures of the game's window on Mac with ScreenCaptureKit (design section 5.3; plan step 8).

Each grab captures the one window alone, then cuts off the title bar so the frame covers the drawing area only.
The game draws at the window's size in points (CrossOver's high-resolution mode is off). On a Retina screen macOS
shows each game pixel as a block of 2 × 2 physical pixels, and the blocks can start half a point off (found
2026-12-03), so a capture at point size mixes neighbouring game pixels and is blurred. The window is therefore
captured at the screen's physical size and one pixel of each block is kept (`game_pixels`). Colours are asked for as
sRGB, since the built-in screen's own colour space gives duller numbers than a Dell's for the same picture.

ScreenCaptureKit answers through completion handlers on its own threads; `grab()` waits for the answer up to its
time limit. `close()` stops any waiting grab at once.

Before capturing, the window list says whether there is anything to capture: a window that no longer exists is
gone, one that is not on screen is minimised (or on another desktop Space; the live check tells them apart if
it matters), and one outside every screen is off screen.
"""

from __future__ import annotations

import threading
import time
from typing import Any

import numpy as np

from leafpeek.platform.base import CaptureReason, CaptureResult, Frame, FrameSource, GameWindow
from leafpeek.platform.mac import windows

Screen = tuple[float, float, float, float]  # x, y, width, height, top-left origin, in points


def reason_without_capture(info: dict[str, Any] | None, screens: list[Screen]) -> CaptureReason | None:
    """Why the window cannot be captured, judged from its window-list entry alone; None if it can be tried."""
    if info is None:
        return CaptureReason.WINDOW_GONE
    if not info.get("kCGWindowIsOnscreen"):
        return CaptureReason.MINIMIZED
    b = info["kCGWindowBounds"]
    for sx, sy, sw, sh in screens:
        if b["X"] < sx + sw and b["X"] + b["Width"] > sx and b["Y"] < sy + sh and b["Y"] + b["Height"] > sy:
            return None
    return CaptureReason.OFF_SCREEN


def _screens() -> list[tuple[Screen, int]]:
    """Every active screen, with its physical pixels per point (2 on a Retina screen)."""
    import Quartz

    error, ids, count = Quartz.CGGetActiveDisplayList(16, None, None)
    result = []
    for display in ids[:count]:
        r = Quartz.CGDisplayBounds(display)
        mode = Quartz.CGDisplayCopyDisplayMode(display)
        scale = round(Quartz.CGDisplayModeGetPixelWidth(mode) / Quartz.CGDisplayModeGetWidth(mode)) if mode else 1
        result.append(((r.origin.x, r.origin.y, r.size.width, r.size.height), scale))
    return result


def scale_at(bounds: dict[str, float], screens: list[tuple[Screen, int]]) -> int:
    """The physical pixels per point of the screen that most of the window is on.

    Not taken from ScreenCaptureKit's own description of the window: that is kept from the first capture, and still
    gave the old screen's scale after the window was dragged to another one (2026-12-03)."""
    def overlap(screen: Screen) -> float:
        x, y, w, h = screen
        across = min(bounds["X"] + bounds["Width"], x + w) - max(bounds["X"], x)
        down = min(bounds["Y"] + bounds["Height"], y + h) - max(bounds["Y"], y)
        return max(0.0, across) * max(0.0, down)

    return max(screens, key=lambda entry: overlap(entry[0]))[1]


def game_pixels(picture: np.ndarray, scale: int) -> np.ndarray:
    """The game's own pixels from a capture with `scale` physical pixels to a point (1, or 2 on a Retina screen).

    At 2, the blocks start on an even or an odd pixel, separately across and down; they start where neighbours are
    more often equal."""
    if scale != 2:
        return picture
    starts = []
    for lines in (picture[::16], picture[:, ::16].swapaxes(0, 1)):  # rows to judge across, columns to judge down
        equal = (lines[:, 1:] == lines[:, :-1]).all(axis=2)
        starts.append(int(equal[:, 1::2].mean() > equal[:, 0::2].mean()))
    across, down = starts
    return picture[down::2, across::2]


class MacFrameSource(FrameSource):
    sees_through_other_windows = True  # ScreenCaptureKit captures the window alone

    def __init__(self) -> None:
        self._closed = threading.Event()
        self._sck_windows: dict[int, Any] = {}

    def _sck_window(self, window_id: int, timeout: float) -> Any | None:
        import ScreenCaptureKit as SCK

        from leafpeek.platform.mac._bridge import wait_for

        if window_id in self._sck_windows:
            return self._sck_windows[window_id]
        content, error = wait_for(
            lambda h: SCK.SCShareableContent.getShareableContentExcludingDesktopWindows_onScreenWindowsOnly_completionHandler_(
                True, False, h), timeout, self._closed)
        if content is None:
            raise RuntimeError(str(error))
        self._sck_windows = {w.windowID(): w for w in content.windows()}
        return self._sck_windows.get(window_id)

    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        import Quartz
        import ScreenCaptureKit as SCK

        from leafpeek.platform.mac._bridge import Timeout, cgimage_to_bgr, wait_for

        if self._closed.is_set():
            return CaptureResult.failed(CaptureReason.FAILED, "the frame source is closed")
        if not Quartz.CGPreflightScreenCaptureAccess():
            return CaptureResult.failed(CaptureReason.PERMISSION_MISSING, "Screen Recording is not allowed")
        info = windows.window_info(window.id)
        screens = _screens()
        reason = reason_without_capture(info, [screen for screen, _ in screens])
        if reason is not None:
            return CaptureResult.failed(reason)
        current = windows.window_from_info(info)
        bounds = info["kCGWindowBounds"]
        started = time.monotonic()
        try:
            sck_window = self._sck_window(window.id, timeout)
            if sck_window is None:
                self._sck_windows.clear()
                return CaptureResult.failed(CaptureReason.FAILED, "ScreenCaptureKit does not list the window")
            content_filter = SCK.SCContentFilter.alloc().initWithDesktopIndependentWindow_(sck_window)
            config = SCK.SCStreamConfiguration.alloc().init()
            scale = scale_at(bounds, screens)
            config.setWidth_(int(round(bounds["Width"])) * scale)
            config.setHeight_(int(round(bounds["Height"])) * scale)
            config.setColorSpaceName_(Quartz.kCGColorSpaceSRGB)
            config.setShowsCursor_(False)
            remaining = max(0.05, timeout - (time.monotonic() - started))
            image, error = wait_for(
                lambda h: SCK.SCScreenshotManager.captureImageWithFilter_configuration_completionHandler_(
                    content_filter, config, h), remaining, self._closed)
        except Timeout as error:
            return CaptureResult.failed(CaptureReason.TIMED_OUT, str(error))
        except RuntimeError as error:
            return CaptureResult.failed(CaptureReason.FAILED, str(error))
        if image is None:
            self._sck_windows.clear()
            return CaptureResult.failed(CaptureReason.FAILED, str(error))
        taken = time.monotonic()
        pixels = game_pixels(cgimage_to_bgr(image), scale)
        bar = int(round(current.screen.y - bounds["Y"]))
        pixels = pixels[bar:bar + current.drawing.height, : current.drawing.width]
        if pixels.shape[:2] != (current.drawing.height, current.drawing.width):
            return CaptureResult.failed(
                CaptureReason.FAILED,
                f"captured {pixels.shape[1]} × {pixels.shape[0]}, expected {current.drawing.width} × {current.drawing.height}")
        return CaptureResult.of(Frame(pixels=np.ascontiguousarray(pixels), time=taken, window=current))

    def close(self) -> None:
        self._closed.set()
