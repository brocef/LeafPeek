"""Finding the game's window on Mac (design section 5.3; milestone 0 plan steps 6 and 7).

Rules, from the probe run on 2026-12-01:

- The game runs as the application "MapleStory Classic World", and **only the owning application's name** is
  used to identify it. Titles are not: a Discord window titled "Maplestory Classic World - Discord" was taken
  for the game when titles counted (found 2026-12-01), and titles are hidden anyway until Screen Recording is
  allowed.
- The application also owns thin strips (1800 × 39, 1920 × 30: one per screen, like menu bars) and an
  off-screen 500 × 500 window. Windows smaller than the game's smallest size, 800 × 600 points, are ignored and
  the largest match wins. (The limit was 400 × 300 until 2026-12-02, when the live check found that while the
  game starts the 500 × 500 window is the only one, and the recorder followed it for 16 seconds.)
  The launcher belongs to the same application, and its window is 802 × 600 with its title bar (a recording of 2026-12-02 and
  the core's log of 2026-12-16 and 2026-12-25), so that limit does not leave it out. It is left out by exactly that size: a
  game's window is a game size plus its title bar, 800 × 628 at the smallest. A launcher of another size would be taken for the game.
  The window layer is not used: the game's main window was on layer 0 in one probe and layer 26 in the next.
- The window's bounds include the macOS title bar (1366 × 796 for a 1366 × 768 game). The drawing area is found
  by matching the window's width to one of the game's sizes and taking the extra height, up to 40 points, as the
  title bar. A window whose size is not a windowed game size (full screen uses the screen's size) has none.
  Confirmed live for the windowed game at 1366 × 768 (a 1366 × 796 window; doctor and recordings, 2026-12-01
  and 02) and in full screen on the built-in screen and a Dell (recordings, 2026-12-03). While the window animates (minimising,
  restoring, opening) its width is not a game size, so frames from then keep the title bar.
- The game draws at point size, because CrossOver's high-resolution mode is off (design section 5.1).
"""

from __future__ import annotations

import threading
from collections.abc import Iterable
from typing import Any

from leafpeek.platform.base import GameWindow, Rect, Size, WindowFinder

NAME = "maplestory"
MIN_WIDTH, MIN_HEIGHT = 800, 600  # the smallest game size; no smaller window can hold the game
LAUNCHER = (802, 600)  # the launcher's whole window
MAX_TITLE_BAR = 40
# Every windowed size the game offers (from the reference project's ui_layout.py GAME_SIZES).
GAME_SIZES = ((800, 600), (1024, 768), (1280, 720), (1366, 768), (1920, 1080), (1920, 1200), (2560, 1440),
              (2560, 1600), (2732, 1536), (3840, 2160))


def _title_bar(width: float, height: float) -> float:
    for game_width, game_height in GAME_SIZES:
        if round(width) == game_width and 0 < round(height) - game_height <= MAX_TITLE_BAR:
            return round(height) - game_height
    return 0


def window_from_info(info: dict[str, Any]) -> GameWindow:
    b = info["kCGWindowBounds"]
    x, y, width, height = b["X"], b["Y"], b["Width"], b["Height"]
    bar = _title_bar(width, height)
    drawing = Size(int(round(width)), int(round(height - bar)))
    return GameWindow(
        id=int(info["kCGWindowNumber"]),
        owner=str(info.get("kCGWindowOwnerName") or ""),
        title=str(info.get("kCGWindowName") or ""),
        screen=Rect(x, y + bar, drawing.width, drawing.height),
        drawing=drawing,
        frame=Rect(x, y, width, height),
    )


def is_game(info: dict[str, Any]) -> bool:
    text = str(info.get("kCGWindowOwnerName") or "").lower()
    b = info.get("kCGWindowBounds") or {}
    width, height = b.get("Width", 0), b.get("Height", 0)
    return NAME in text and width >= MIN_WIDTH and height >= MIN_HEIGHT and (round(width), round(height)) != LAUNCHER


def choose(infos: Iterable[dict[str, Any]]) -> GameWindow | None:
    """The game's window among window-list entries, or None."""
    matches = [info for info in infos if is_game(info)]
    if not matches:
        return None
    best = max(matches, key=lambda i: i["kCGWindowBounds"]["Width"] * i["kCGWindowBounds"]["Height"])
    return window_from_info(best)


_loading = threading.Lock()


def _quartz():
    """Quartz, with the functions used here loaded. It loads each on first use, which fails when two threads (an engine and an overlay) do so at once."""
    with _loading:
        import Quartz

        Quartz.CGWindowListCopyWindowInfo, Quartz.CGWindowListCreateDescriptionFromArray
        Quartz.kCGWindowListOptionOnScreenAboveWindow, Quartz.kCGWindowListOptionAll, Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID
        return Quartz


def _plain(value: Any) -> Any:
    """The system's value as Python's own, which holds on to nothing of the system's."""
    return next((kind(value) for kind in (bool, int, float, str) if isinstance(value, kind)), value)


def _window_list(only: int | None = None, above: int | None = None) -> list[dict[str, Any]]:
    """The window list's entries, as plain Python values.

    macOS puts the objects it hands out in an "autorelease pool", and frees them when that pool is closed. A program that never closes one
    keeps them all: 1 to 3 KB for each call here, and 66 KB for the list of all windows, 4 to 20 times a second (measured 2026-12-25). So
    each call has a pool of its own, and nothing of the system's leaves it."""
    import objc

    with objc.autorelease_pool():
        return _entries(only, above)


def _entries(only: int | None, above: int | None) -> list[dict[str, Any]]:
    Quartz = _quartz()
    if above is not None:
        raw = Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenAboveWindow, above) or []
    elif only is None:
        options = Quartz.kCGWindowListOptionAll | Quartz.kCGWindowListExcludeDesktopElements
        raw = Quartz.CGWindowListCopyWindowInfo(options, Quartz.kCGNullWindowID) or []
    else:
        # Described by identifier, not by asking the window list for one window: that leaves out a minimised
        # window, so a minimised game looked closed and was found and lost again every pass (live check,
        # 2026-12-02). Describing it by identifier works whether or not it is on screen.
        raw = Quartz.CGWindowListCreateDescriptionFromArray([only]) or []
    result = []
    for info in raw:
        entry = {str(k): _plain(info[k]) for k in info.keys()}
        bounds = entry.get("kCGWindowBounds")
        if bounds is not None:
            entry["kCGWindowBounds"] = {str(k): float(bounds[k]) for k in bounds.keys()}
        result.append(entry)
    return result


def window_info(window_id: int) -> dict[str, Any] | None:
    """The window list's entry for one window, on screen or not, or None if it no longer exists."""
    entries = _window_list(window_id)
    return entries[0] if entries else None


def windows_above(window_id: int) -> list[dict[str, Any]]:
    return _window_list(above=window_id)


def is_covered(game: dict[str, Any], above: Iterable[dict[str, Any]], own: int) -> bool:
    """Whether another program's window, among those above the game's, lies over it. `own` is this program's process number."""
    g = game["kCGWindowBounds"]
    for info in above:
        b = info.get("kCGWindowBounds")
        if b is None or info.get("kCGWindowOwnerPID") in (own, game.get("kCGWindowOwnerPID")):
            continue
        if info.get("kCGWindowAlpha", 1) == 0 or info.get("kCGWindowLayer", 0) > 1000:  # the mouse pointer and the system's signs are above everything
            continue
        if info.get("kCGWindowLayer", 0) in (24, 25) and b["Height"] <= MAX_TITLE_BAR:  # the menu bar and its signs, which appear over full screen while another program is active
            continue
        if all(min(g[at] + g[size], b[at] + b[size]) - max(g[at], b[at]) >= 8 for at, size in (("X", "Width"), ("Y", "Height"))):
            return True
    return False


class MacWindowFinder(WindowFinder):
    def find_game_window(self) -> GameWindow | None:
        return choose(_window_list())

    def refresh(self, window: GameWindow) -> GameWindow | None:
        info = window_info(window.id)
        return window_from_info(info) if info is not None else None

    def backing_scale(self, window: GameWindow) -> float | None:
        """A pool of its own frees what macOS hands out for the screens, about 330 bytes for each call (`_window_list`); only the number leaves it."""
        import objc

        with objc.autorelease_pool():
            return self._backing_scale(window)

    def _backing_scale(self, window: GameWindow) -> float | None:
        import AppKit

        screens = AppKit.NSScreen.screens()
        if not screens:
            return None
        # AppKit counts y upwards from the bottom of the main screen; the window list counts down from its top.
        main_height = screens[0].frame().size.height
        cx = window.screen.x + window.screen.width / 2
        cy = main_height - (window.screen.y + window.screen.height / 2)
        for screen in screens:
            f = screen.frame()
            if f.origin.x <= cx < f.origin.x + f.size.width and f.origin.y <= cy < f.origin.y + f.size.height:
                return float(screen.backingScaleFactor())
        return None
