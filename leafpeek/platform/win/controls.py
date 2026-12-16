"""What the Windows overlay's controls window does with the mouse (part 3, spec decision 2), as pure functions: which shape a
click is on, what a mouse message means, and a drag. No Windows call, so it is tested on any computer.

The controls window holds every button, the settings window and every scroll area in one full-size layered window, see-through
everywhere else, so a click on a button, inside the settings window or inside a scroll area reaches it and every other click
reaches the game. Points are in the
window's own pixels, which are screen pixels: the window lies on the game's drawing area.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from leafpeek.overlay import Button, Dialog, ScrollArea
from leafpeek.platform.win import drawing

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN, WM_LBUTTONUP, WM_LBUTTONDBLCLK = 0x0201, 0x0202, 0x0203
WM_RBUTTONDOWN, WM_RBUTTONUP, WM_RBUTTONDBLCLK = 0x0204, 0x0205, 0x0206
WM_MBUTTONDOWN, WM_MBUTTONUP, WM_MBUTTONDBLCLK = 0x0207, 0x0208, 0x0209
WM_MOUSEWHEEL = 0x020A
WM_XBUTTONDOWN, WM_XBUTTONUP, WM_XBUTTONDBLCLK = 0x020B, 0x020C, 0x020D
WM_MOUSEHWHEEL = 0x020E
WM_CAPTURECHANGED = 0x0215
MK_LBUTTON = 0x0001
WHEEL_DELTA = 120  # one notch of a wheel

# Taken and dropped, as the Mac's dialog drops them: nothing a player does with them reaches the game through our window.
DROPPED = {WM_LBUTTONDBLCLK, WM_RBUTTONDOWN, WM_RBUTTONUP, WM_RBUTTONDBLCLK, WM_MBUTTONDOWN, WM_MBUTTONUP, WM_MBUTTONDBLCLK,
           WM_MOUSEWHEEL, WM_XBUTTONDOWN, WM_XBUTTONUP, WM_XBUTTONDBLCLK, WM_MOUSEHWHEEL}


def _inside(shape: Button | Dialog | ScrollArea, x: float, y: float, scale: float) -> bool:
    left, top, right, bottom = drawing.rect_of(shape, scale)  # the very pixels `drawing` paints for it
    return left <= x < right and top <= y < bottom


def _top_down(buttons: list[Button]) -> list[Button]:
    """Buttons from the one on top down: the reverse of the order they are painted in."""
    return list(reversed(drawing.painted(buttons)))


def hit(shapes: Iterable[Any], x: float, y: float, scale: float) -> Button | Dialog | ScrollArea | None:
    """The shape a click at (x, y) is on, searched from the top as `drawing.controls` paints them: the dialog's buttons, the
    dialog's rectangle (which takes the click and does nothing), then the other buttons, then a scroll area (which takes the
    click and does nothing too). None: the click is the game's."""
    shapes = list(shapes)
    dialog = next((s for s in shapes if isinstance(s, Dialog)), None)
    if dialog is not None and _inside(dialog, x, y, scale):
        found = next((b for b in _top_down([s for s in dialog.contents if isinstance(s, Button)]) if _inside(b, x, y, scale)), None)
        return found or dialog
    found = next((b for b in _top_down([s for s in shapes if isinstance(s, Button)]) if _inside(b, x, y, scale)), None)
    return found or _area_at(shapes, x, y, scale)


def _area_at(shapes: list[Any], x: float, y: float, scale: float) -> ScrollArea | None:
    return next((s for s in reversed(shapes) if isinstance(s, ScrollArea) and _inside(s, x, y, scale)), None)


def wheel_at(shapes: Iterable[Any], x: float, y: float, scale: float) -> ScrollArea | None:
    """The scroll area a wheel turn at (x, y) is for, its buttons included; None where the dialog covers the point or no scroll
    area is there."""
    shapes = list(shapes)
    dialog = next((s for s in shapes if isinstance(s, Dialog)), None)
    if dialog is not None and _inside(dialog, x, y, scale):
        return None
    return _area_at(shapes, x, y, scale)


def wheel_steps(wparam: int) -> float:
    """The steps a `WM_MOUSEWHEEL` turned, from the signed high word of its wparam: positive toward the player, which shows
    later lines, as on the Mac. A notch is 1; a fine-grained wheel gives parts of one."""
    delta = (int(wparam) >> 16) & 0xFFFF
    delta = delta - 0x10000 if delta & 0x8000 else delta
    return -delta / WHEEL_DELTA


def action(message: int, key_flags: int, drag_active: bool) -> str | None:
    """What the window procedure does with a mouse message: "press", "move", "release", "end" (a drag ends as if let go at the
    last position), "drop" (taken, nothing done), or None (not a mouse message for it: Windows' default handling).

    A move whose key flags lack the left button during a drag ends it: the button was let go where we did not hear it. A lost
    capture during a drag ends it too."""
    if message == WM_LBUTTONDOWN:
        return "press"
    if message == WM_MOUSEMOVE:
        if not drag_active:
            return None
        return "move" if key_flags & MK_LBUTTON else "end"
    if message == WM_LBUTTONUP:
        return "release" if drag_active else "drop"
    if message == WM_CAPTURECHANGED:
        return "end" if drag_active else None
    if message in DROPPED:
        return "drop"
    return None


class Drag:
    """A button held down: from the press until it is let go, or the drag ends otherwise (a lost capture, `hide()`, `close()`).
    Positions are on the screen, in screen pixels, so a handle that moves the window's contents under the pointer still gets
    the pointer's real movement; the button is told it in pixels of the game's picture."""

    def __init__(self) -> None:
        self.button: Button | None = None
        self._start = (0, 0)
        self._last = (0.0, 0.0)
        self.moved = False  # a move was handled since the canvas last cleared it (the wait's early return)

    @property
    def active(self) -> bool:
        """Whether a drag is under way, and so whether the controls window has the drag floor."""
        return self.button is not None

    def press(self, button: Button, screen_x: int, screen_y: int) -> None:
        self.end()
        self.button, self._start, self._last, self.moved = button, (screen_x, screen_y), (0.0, 0.0), False
        button.press()

    def move(self, screen_x: int, screen_y: int, scale: float) -> None:
        if self.button is not None:
            self._last = ((screen_x - self._start[0]) / scale, (screen_y - self._start[1]) / scale)
            self.moved = True
            self.button.dragged(*self._last, False)

    def release(self, screen_x: int, screen_y: int, scale: float) -> None:
        if self.button is not None:
            self._last = ((screen_x - self._start[0]) / scale, (screen_y - self._start[1]) / scale)
            self.end()

    def end(self) -> None:
        """Ends it as if let go at the last position. Nothing when no drag is under way."""
        button, self.button = self.button, None
        if button is not None:
            button.dragged(*self._last, True)
