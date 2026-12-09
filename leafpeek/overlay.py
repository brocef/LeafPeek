"""Drawing on top of the game's window (design section 12.8).

A program gives `Overlay` a function that returns shapes, placed in pixels of the game's picture. The overlay follows the game's window. It lets every click and key
through to the game, except clicks on its own buttons and inside a `Dialog`, never takes the keyboard, and is not in LeafPeek's own pictures.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from leafpeek.platform import Platform
from leafpeek.platform.base import GameWindow, Size

log = logging.getLogger("leafpeek")
SEARCH = 2.0  # seconds between searches for the game window


def _check(colour: str, *numbers: float) -> None:
    """Refuses a wrong shape where it is made, since a mistake while drawing it would be harder to find."""
    if not re.fullmatch("#[0-9a-fA-F]{6}", colour):
        raise ValueError(f"a colour must look like #00ff00, not {colour!r}")
    for number in numbers:
        number + 0.0  # TypeError unless it is a number


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    width: float
    height: float
    colour: str = "#00ff00"

    def __post_init__(self) -> None:
        _check(self.colour, self.x, self.y, self.width, self.height)


@dataclass(frozen=True)
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    colour: str = "#00ff00"

    def __post_init__(self) -> None:
        _check(self.colour, self.x1, self.y1, self.x2, self.y2)


@dataclass(frozen=True)
class Text:
    """Text on a backing: dark and see-through by default, or the colour `background`, drawn solid. x and y are its top-left
    corner, or its top-right corner with `right=True`."""

    x: float
    y: float
    text: str
    colour: str = "#ffffff"
    size: float = 12
    right: bool = False
    background: str | None = None  # last, so that no call giving the others in order changes

    def __post_init__(self) -> None:
        _check(self.colour, self.x, self.y, self.size)
        if self.background is not None:
            _check(self.background)
        if not isinstance(self.text, str):
            raise TypeError(f"the text must be text, not {self.text!r}")


@dataclass(frozen=True)
class Button:
    """Calls `action` when it is clicked, on the program's main thread. The click does not reach the game, and the keyboard stays with the game.

    With `drag`, it can be dragged: that is called with how far the mouse is from where it was pressed, in pixels of the game's picture, and whether it was let go.
    With `detail`, `text` is drawn at the button's left and `detail` at its right, instead of `text` in the middle."""

    x: float
    y: float
    width: float
    height: float
    text: str
    action: Callable[[], object]
    size: float = 12
    drag: Callable[[float, float, bool], object] | None = None
    detail: str = ""  # after `drag`, so that no call giving the others in order changes

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y, self.width, self.height, self.size)
        if not isinstance(self.text, str) or not isinstance(self.detail, str):
            raise TypeError(f"the text must be text, not {self.text!r} and {self.detail!r}")

    def press(self) -> None:
        self._safely(self.action)

    def dragged(self, dx: float, dy: float, done: bool) -> None:
        if self.drag is not None:
            self._safely(self.drag, dx, dy, done)

    def _safely(self, function: Callable, *given: object) -> None:
        try:
            function(*given)
        except Exception:  # a mistake in the program must not end the overlay
            log.exception("a button of the overlay failed")  # its text is not given: a plugin's button may show text read from the game


@dataclass(frozen=True)
class Dialog:
    """A small window of LeafPeek's own overlay (the settings window), not for plugins. Its `contents` are boxes, lines, texts and
    buttons, placed in pixels of the game's picture like any other shape. The canvas draws it above every other shape, buttons
    included: its background, then its boxes, lines and texts, then its buttons. Every click and drag inside its rectangle goes to
    the overlay, never to the game or to a button beneath it; a click on its background does nothing. Like the rest of the overlay it
    never takes the keyboard. Only one is drawn at a time."""

    x: float
    y: float
    width: float
    height: float
    contents: tuple = ()

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y, self.width, self.height)
        object.__setattr__(self, "contents", tuple(self.contents))
        for shape in self.contents:
            if isinstance(shape, Dialog):
                raise ValueError("a Dialog cannot hold another Dialog")
            if not isinstance(shape, (Box, Line, Text, Button)):
                raise TypeError(f"{shape!r} is not a Box, Line, Text or Button")


Shape = Box | Line | Text | Button | Dialog


class Overlay:
    def __init__(self, draw: Callable[[], Iterable[Shape]], rate: float = 10, platform: Platform | None = None,
                 picture: Callable[[], tuple[int, int] | None] = lambda: None) -> None:
        """`picture` gives the size of the picture that shapes are placed in, when that is not the game's own, as on a screen shared with a browser."""
        if platform is None:
            from leafpeek import platform as platforms

            platform = platforms.current()
        if platform.overlay is None:
            raise RuntimeError("drawing over the game is not supported on this system yet")
        self._draw, self._interval, self._windows = draw, 1 / rate, platform.windows
        self._canvas = platform.overlay()
        self._picture = picture
        self._window: GameWindow | None = None
        self._search_at = 0.0
        self._error = ""

    def run(self, until: Callable[[], bool] = lambda: False) -> None:
        """Shows the overlay until `until()` is true, or Ctrl+C. Must be called on the program's main thread."""
        try:
            while not until():
                self.step(time.monotonic())
                self._canvas.wait(self._interval)
        except KeyboardInterrupt:
            pass
        finally:
            self._canvas.close()

    def step(self, now: float) -> None:
        if self._window is not None:
            self._window = self._windows.refresh(self._window)
        elif now >= self._search_at:
            self._window, self._search_at = self._windows.find_game_window(), now + SEARCH
        if self._window is None:
            self._canvas.hide()
        else:
            shapes, size = self._shapes(), self._picture()
            self._canvas.show(replace(self._window, drawing=Size(*size)) if size else self._window, shapes)

    def _shapes(self) -> list[Shape]:
        try:
            shapes = list(self._draw())
            if wrong := [s for s in shapes if not isinstance(s, Shape)]:
                raise TypeError(f"{wrong[0]!r} is not a Box, Line, Text, Button or Dialog")
            if sum(isinstance(s, Dialog) for s in shapes) > 1:
                raise ValueError("only one Dialog can be drawn at a time")
            self._error = ""
            return shapes
        except Exception as error:  # a mistake in the program's drawing must not end the overlay
            text = f"{type(error).__name__}: {error}"
            if text != self._error:
                log.exception("the overlay's shapes could not be made")
            self._error = text
            return [Text(8, 8, text, "#ff5050")]
