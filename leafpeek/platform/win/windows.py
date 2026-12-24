"""Finding the game's window on Windows (spec decision 2; design section 5.3a).

Rules, from the Windows survey of 2026-12-12:

- The game's window has the class name `MapleStoryClass` (its title is "MapleStory"). Only the class is used to match:
  titles are not, since on Mac a Discord window titled "...Maplestory Classic World - Discord" was once taken for the game.
- A window matches when it has that class, is visible, is not minimized, and its drawing area is at least 800 x 600 (the
  game's smallest size). The largest drawing area wins.
- Nothing here asks which process owns a window, and nothing is sent to any window: every call only asks Windows about a
  window (its class, title, state and rectangles). The title is read with `InternalGetWindowText`, which reads what Windows
  keeps; the usual function for a title is not used (and is on the rules check's list), because for a window of another
  program it may send that window a message.
- The drawing area is the window's inside (`GetClientRect`) placed on the screen (`ClientToScreen`), in physical pixels
  (spec decision 3). Screen positions may be negative: a monitor left of the main one starts at a negative x.
"""

from __future__ import annotations

import ctypes
from collections.abc import Iterable
from dataclasses import dataclass, replace

from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size, WindowFinder

GAME_CLASS = "MapleStoryClass"
MIN_WIDTH, MIN_HEIGHT = 800, 600  # the smallest game size; no smaller window can hold the game


@dataclass(frozen=True)
class Seen:
    """What Windows says about one top-level window at one moment. `inside` is the drawing area on the screen, in physical
    pixels (0 x 0 while minimized); `on_monitor` whether any monitor shows any of it; `frame` the visible window as the
    Desktop Window Manager draws it (without its invisible resize border), which is what a capture pictures, or None if
    Windows did not say."""

    handle: int
    window_class: str
    title: str
    visible: bool
    minimized: bool
    cloaked: bool
    inside: Rect
    on_monitor: bool
    frame: Rect | None = None


def choose(seen: Iterable[Seen], window_class: str = GAME_CLASS) -> Seen | None:
    """The game's window among the windows seen, or None."""
    matches = [s for s in seen if s.window_class == window_class and s.visible and not s.minimized
               and s.inside.width >= MIN_WIDTH and s.inside.height >= MIN_HEIGHT]
    return max(matches, key=lambda s: s.inside.width * s.inside.height, default=None)


def reason(seen: Seen | None, window_class: str = GAME_CLASS) -> tuple[CaptureReason, str] | None:
    """Why there can be no picture of the window, checked in this order, or None if there is no reason. A handle whose class
    changed is gone: Windows reuses handles, so a handle alone does not prove it is still the game."""
    if seen is None or seen.window_class != window_class:
        return CaptureReason.WINDOW_GONE, ""
    if seen.minimized:
        return CaptureReason.MINIMIZED, ""
    if seen.cloaked:  # kept by Windows but drawn on no screen, for example on another virtual desktop
        return CaptureReason.OFF_SCREEN, "hidden by Windows"
    if not seen.on_monitor:
        return CaptureReason.OFF_SCREEN, ""
    return None


def window_from(seen: Seen) -> GameWindow:
    inside = seen.inside
    return GameWindow(id=seen.handle, owner=seen.window_class, title=seen.title, screen=inside,
                      drawing=Size(int(inside.width), int(inside.height)), frame=seen.frame)


def refreshed(window: GameWindow, seen: Seen | None, window_class: str = GAME_CLASS) -> GameWindow | None:
    """The window's current geometry, or None if it is gone. While minimized its inside measures 0 x 0, so the last known
    geometry is kept (the frame source reports `minimized`)."""
    if seen is None or seen.window_class != window_class:
        return None
    if seen.minimized:
        return replace(window, title=seen.title)
    return window_from(seen)


# What follows asks Windows; it runs only on Windows.

def _text(function, handle: int) -> str:
    buffer = ctypes.create_unicode_buffer(512)
    length = function(handle, buffer, len(buffer))
    return buffer.value[:max(length, 0)]


def window_class_of(handle: int) -> str:
    from leafpeek.platform.win import _system

    return _text(_system.user32().GetClassNameW, handle)


def look(handle: int) -> Seen | None:
    """What Windows says about one window now, or None if the handle names no window. The caller measures in physical
    pixels (`dpi.physical_pixels`)."""
    from ctypes import wintypes

    from leafpeek.platform.win import _system

    user32, dwmapi = _system.user32(), _system.dwmapi()
    if not user32.IsWindow(handle):
        return None
    cloaked = wintypes.DWORD(0)
    if dwmapi.DwmGetWindowAttribute(handle, _system.DWMWA_CLOAKED, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) != 0:
        cloaked.value = 0
    bounds = wintypes.RECT()
    found = dwmapi.DwmGetWindowAttribute(handle, _system.DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(bounds), ctypes.sizeof(bounds))
    frame = Rect(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top) if found == 0 else None
    rect, corner = wintypes.RECT(), wintypes.POINT(0, 0)
    if not user32.GetClientRect(handle, ctypes.byref(rect)) or not user32.ClientToScreen(handle, ctypes.byref(corner)):
        return None  # the window went away while it was measured: a failed measurement is never a window of size zero
    inside = Rect(corner.x, corner.y, rect.right - rect.left, rect.bottom - rect.top)
    on_screen = wintypes.RECT(corner.x, corner.y, corner.x + max(inside.width, 1), corner.y + max(inside.height, 1))
    return Seen(
        handle=handle,
        window_class=window_class_of(handle),
        title=_text(user32.InternalGetWindowText, handle),
        visible=bool(user32.IsWindowVisible(handle)),
        minimized=bool(user32.IsIconic(handle)),
        cloaked=bool(cloaked.value),
        inside=inside,
        on_monitor=bool(user32.MonitorFromRect(ctypes.byref(on_screen), _system.MONITOR_DEFAULTTONULL)),
        frame=frame,
    )


def top_level_windows() -> list[int]:
    from leafpeek.platform.win import _system

    handles: list[int] = []

    def each(handle, _):
        handles.append(handle)
        return True

    _system.user32().EnumWindows(_system.enum_windows_proc()(each), 0)
    return handles


class WinWindowFinder(WindowFinder):
    """`window_class` is the game's; the live tests give their own window's class so they need no game."""

    def __init__(self, window_class: str = GAME_CLASS) -> None:
        self.window_class = window_class

    def find_game_window(self) -> GameWindow | None:
        from leafpeek.platform.win.dpi import physical_pixels

        with physical_pixels():
            found = [look(h) for h in top_level_windows() if window_class_of(h) == self.window_class]
        best = choose([s for s in found if s is not None], self.window_class)
        return window_from(best) if best is not None else None

    def refresh(self, window: GameWindow) -> GameWindow | None:
        return refreshed(window, self.look(window.id), self.window_class)

    def look(self, handle: int) -> Seen | None:
        from leafpeek.platform.win.dpi import physical_pixels

        with physical_pixels():
            return look(handle)

    def backing_scale(self, window: GameWindow) -> float | None:
        return 1.0  # to a per-monitor-aware thread a screen unit is a physical pixel
