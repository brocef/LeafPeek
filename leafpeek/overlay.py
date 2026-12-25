"""Drawing on top of the game's window (design section 12.8).

A program gives `Overlay` a function that returns shapes, placed in pixels of the game's picture. The overlay follows the game's window. It lets every click and key
through to the game, except clicks on its own buttons and inside a `Dialog`, never takes the keyboard, and is not in LeafPeek's own pictures.
"""

from __future__ import annotations

import logging
import re
import time
import traceback
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek import look
from leafpeek.platform import Platform
from leafpeek.platform.base import GameWindow, canvas_scale

log = logging.getLogger("leafpeek")
SEARCH = 2.0  # seconds between searches for the game window


FACES = ("system", "mono")  # the system font (with equal-width digits) and the fixed-width one, as `leafpeek.look` names them


def _check(colour: str, *numbers: float) -> None:
    """Refuses a wrong shape where it is made, since a mistake while drawing it would be harder to find."""
    if not re.fullmatch("#[0-9a-fA-F]{6}", colour):
        raise ValueError(f"a colour must look like #00ff00, not {colour!r}")
    for number in numbers:
        number + 0.0  # TypeError unless it is a number


def _colours(*colours: str | None) -> None:
    """Colours that may be left out (None)."""
    for colour in colours:
        if colour is not None:
            _check(colour)


def _sizes(*sizes: float) -> None:
    """Numbers that may not be negative: widths, radii, dash lengths and line heights."""
    _check("#000000", *sizes)
    if any(size < 0 for size in sizes):
        raise ValueError(f"a size cannot be below 0: {sizes}")


def _opacities(*opacities: float) -> None:
    _check("#000000", *opacities)
    if any(not 0 <= opacity <= 1 for opacity in opacities):
        raise ValueError(f"an opacity is from 0 to 1: {opacities}")


def _font(face: str, weight: int) -> None:
    """A face of FACES, and a CSS weight: a whole number from 100 to 900."""
    if face not in FACES:
        raise ValueError(f"a face is one of {', '.join(FACES)}, not {face!r}")
    if isinstance(weight, bool) or not isinstance(weight, int):
        raise TypeError(f"a weight is a whole number, not {weight!r}")
    if not 100 <= weight <= 900:
        raise ValueError(f"a weight is from 100 to 900, not {weight}")


def _line_style(thickness: float | None, dash: float, opacity: float) -> None:
    if thickness is not None:
        _sizes(thickness)
    _sizes(dash)
    _opacities(opacity)


@dataclass(frozen=True)
class Box:
    """An outline. `thickness` None is one screen pixel at every scale (one point on the Mac); a number is a width in pixels of the
    game's picture. `dash` above 0 is the length of each dash and each gap, from its top-left corner clockwise; 0 is solid."""

    x: float
    y: float
    width: float
    height: float
    colour: str = "#00ff00"
    thickness: float | None = None  # these three after today's fields, so that no call giving the others in order changes
    dash: float = 0
    opacity: float = 1

    def __post_init__(self) -> None:
        _check(self.colour, self.x, self.y, self.width, self.height)
        _line_style(self.thickness, self.dash, self.opacity)


@dataclass(frozen=True)
class Line:
    x1: float
    y1: float
    x2: float
    y2: float
    colour: str = "#00ff00"
    thickness: float | None = None  # as a Box's
    dash: float = 0
    opacity: float = 1

    def __post_init__(self) -> None:
        _check(self.colour, self.x1, self.y1, self.x2, self.y2)
        _line_style(self.thickness, self.dash, self.opacity)


@dataclass(frozen=True)
class Text:
    """Text on a backing: dark and see-through by default, or the colour `background`, drawn solid. x and y are its top-left
    corner, or its top-right corner with `right=True`.

    `face` is "system" or "mono" (the fixed-width font, today's) and `weight` a CSS weight (`leafpeek.look.weight_name` names it).
    With `backed` False it has no backing, for text on a surface. A `line` above 0 is the height of its line: its letters (ascent
    and descent) are centred in it, and a backing fills it. `opacity` multiplies its colours' own."""

    x: float
    y: float
    text: str
    colour: str = "#ffffff"
    size: float = 12
    right: bool = False
    background: str | None = None  # after today's others, so that no call giving them in order changes
    face: str = "mono"
    weight: int = 500
    backed: bool = True
    line: float = 0
    opacity: float = 1

    def __post_init__(self) -> None:
        _check(self.colour, self.x, self.y, self.size)
        if self.background is not None:
            _check(self.background)
        if not isinstance(self.text, str):
            raise TypeError(f"the text must be text, not {self.text!r}")
        _font(self.face, self.weight)
        _sizes(self.line)
        _opacities(self.opacity)


@dataclass(frozen=True)
class RoundedBox:
    """One surface: filled with `fill`, then its border drawn over the fill, inside its edge. It covers exactly `width` x `height`
    pixels of the game's picture. `large` is the radius of the top-left and bottom-right corners, `small` of the other two, each
    cut to half the shorter side. `opacity` and `border_opacity` multiply the colours'."""

    x: float
    y: float
    width: float
    height: float
    fill: str | None = None
    opacity: float = 1
    large: float = 0
    small: float = 0
    border: str | None = None
    border_width: float = 1
    border_opacity: float = 1

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y)
        _sizes(self.width, self.height, self.large, self.small, self.border_width)
        _colours(self.fill, self.border)
        _opacities(self.opacity, self.border_opacity)


@dataclass(frozen=True)
class Dot:
    """A filled circle round (x, y), a ring, or a ring round a fill. The ring lies inside the dot's edge."""

    x: float
    y: float
    diameter: float
    fill: str | None = None
    opacity: float = 1
    ring: str | None = None
    ring_width: float = 1

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y)
        _sizes(self.diameter, self.ring_width)
        _colours(self.fill, self.ring)
        _opacities(self.opacity)


@dataclass(frozen=True, eq=False)  # its own ==, since NumPy compares pixels one by one
class Picture:
    """A small picture of LeafPeek's own (an item's icon), not for plugins, which only name an item. `pixels` are rows of blue,
    green, red and opacity (`uint8`), not to be changed afterwards. It fills exactly `width` x `height` pixels of the game's picture.

    A canvas lays what `at` gives for the size in its own screen pixels, so that the Mac and Windows show the same picture."""

    x: float
    y: float
    width: float
    height: float
    pixels: Any
    opacity: float = 1

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y)
        _sizes(self.width, self.height)
        _opacities(self.opacity)
        shape = getattr(self.pixels, "shape", ())
        if len(shape) != 3 or shape[2] != 4 or 0 in shape or str(self.pixels.dtype) != "uint8":
            raise ValueError("a picture's pixels are rows of blue, green, red and opacity, each from 0 to 255")

    def _place(self) -> tuple:
        return self.x, self.y, self.width, self.height, self.opacity, self.pixels.shape

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Picture):
            return NotImplemented
        return self._place() == other._place() and (self.pixels is other.pixels or bool((self.pixels == other.pixels).all()))

    def __hash__(self) -> int:
        return hash(self._place())

    def at(self, columns: int, rows: int) -> Any:
        """The picture as `rows` x `columns` pixels, each colour multiplied by its opacity, as both systems' windows want them.

        Each new pixel is the average of the part of the picture it covers. So a pixel enlarged keeps its sharp edges, with a blend only
        where an edge falls inside a new pixel, and none is lost when the picture is made smaller."""
        import numpy as np  # here: a plugin's program loads this file too, and draws no pictures

        def shares(old: int, new: int) -> Any:
            """How much of each new pixel (a row) each old one (a column) fills."""
            edges, cells = np.arange(new + 1) * (old / new), np.arange(old)
            covered = np.minimum(edges[1:, None], cells + 1) - np.maximum(edges[:-1, None], cells)
            return np.clip(covered, 0, None) * (new / old)

        pixels = self.pixels.astype(float)
        pixels[..., :3] *= pixels[..., 3:] / 255
        down, across = shares(pixels.shape[0], rows), shares(pixels.shape[1], columns)
        found = (down @ pixels.transpose(2, 0, 1) @ across.T).transpose(1, 2, 0)
        found = np.floor(np.minimum(found, found[..., 3:]) + 0.5 + 1e-6)  # no colour above its opacity; 1e-6: a sum a hair below a half
        return np.clip(found, 0, 255).astype(np.uint8)


DRAWING = (Box, Line, Text, RoundedBox, Dot, Picture)  # the shapes a button may be drawn from, and the drawing window draws


@dataclass(frozen=True)
class Button:
    """Calls `action` when it is clicked, on the program's main thread. The click does not reach the game, and the keyboard stays with the game.

    With `drag`, it can be dragged: that is called with how far the mouse is from where it was pressed, in pixels of the game's picture, and whether it was let go.
    With `detail`, `text` is drawn at the button's left and `detail` at its right, instead of `text` in the middle. Its text is in
    `face` at `weight`, as a `Text`'s.

    With `drawn`, the canvas draws those shapes (placed in pixels of the game's picture, like any other), cut to the button's
    rectangle, in place of its own background, border and text: a switch or a chip is one button with its own drawing. The button
    takes the mouse in its whole rectangle all the same."""

    x: float
    y: float
    width: float
    height: float
    text: str
    action: Callable[[], object]
    size: float = 12
    drag: Callable[[float, float, bool], object] | None = None
    detail: str = ""  # after `drag`, so that no call giving the others in order changes
    face: str = "system"
    weight: int = 500
    drawn: tuple = ()

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y, self.width, self.height, self.size)
        if not isinstance(self.text, str) or not isinstance(self.detail, str):
            raise TypeError(f"the text must be text, not {self.text!r} and {self.detail!r}")
        _font(self.face, self.weight)
        object.__setattr__(self, "drawn", tuple(self.drawn))
        for shape in self.drawn:
            if not isinstance(shape, DRAWING):
                raise TypeError(f"{shape!r} is not a Box, Line, Text, RoundedBox, Dot or Picture")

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
    """A small window of LeafPeek's own overlay (the settings window), not for plugins. Its `contents` are boxes, lines, texts,
    rounded boxes, dots and buttons, placed in pixels of the game's picture like any other shape. The canvas draws it above every
    other shape, buttons included: its background (none when not `framed`: its contents draw it), then its other shapes, then its
    buttons. Every click and drag inside its rectangle goes to
    the overlay, never to the game or to a button beneath it; a click on its background does nothing. Like the rest of the overlay it
    never takes the keyboard. Only one is drawn at a time."""

    x: float
    y: float
    width: float
    height: float
    contents: tuple = ()
    framed: bool = True

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y, self.width, self.height)
        object.__setattr__(self, "contents", tuple(self.contents))
        for shape in self.contents:
            if isinstance(shape, Dialog):
                raise ValueError("a Dialog cannot hold another Dialog")
            if not isinstance(shape, (*DRAWING, Button)):
                raise TypeError(f"{shape!r} is not a Box, Line, Text, RoundedBox, Dot, Picture or Button")


@dataclass(frozen=True)
class ScrollArea:
    """A rectangle of LeafPeek's own overlay (a card whose lines scroll), not for plugins. Every click and drag inside it that is
    not on a button goes to the overlay and does nothing, never to the game; buttons inside it are above it and work as
    elsewhere. A wheel turn the system gives the overlay inside it calls `wheel` with the number of steps turned, positive for
    later lines, fractional for a trackpad's small steps. It draws nothing itself."""

    x: float
    y: float
    width: float
    height: float
    wheel: Callable[[float], object]

    def __post_init__(self) -> None:
        _check("#000000", self.x, self.y, self.width, self.height)

    def turned(self, steps: float) -> None:
        try:
            self.wheel(steps)
        except Exception:  # a mistake in the program must not end the overlay
            log.exception("a scroll area of the overlay failed")


Shape = Box | Line | Text | Button | Dialog | RoundedBox | Dot | Picture | ScrollArea


class Overlay:
    def __init__(self, draw: Callable[[], Iterable[Shape]], rate: float = 10, platform: Platform | None = None,
                 place: Callable[[GameWindow, float | None], GameWindow] | None = None, log_words: bool = True) -> None:
        """`place` is for shapes that are placed in another picture than the game's own, as one that a browser shares. Before each drawing it gets
        the game's window and how many pixels its screen has for one unit of the window's places (None when that is not known), and gives the
        window with that picture's place (`screen`) and size (`drawing`). `log_words`: whether the log gets what an error in the drawing says, which can
        hold what was to be drawn; else it gets the error's kind and where it was."""
        if platform is None:
            from leafpeek import platform as platforms

            platform = platforms.current()
        if platform.overlay is None:
            raise RuntimeError("drawing over the game is not supported on this system yet")
        self._draw, self._interval, self._windows = draw, 1 / rate, platform.windows
        self._canvas = platform.overlay()
        self._place, self._log_words = place, log_words
        self._window: GameWindow | None = None
        self._shown: GameWindow | None = None  # as last drawn, with the picture's place and size when those are not the game's own
        self._search_at = 0.0
        self._error = ""
        self._scale = 1.0  # the canvas's screen units per pixel of the game's picture, at the last drawing; 1 before any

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
            self._shown = None
            self._canvas.hide()
        else:
            wrong = None
            try:
                shown = self._window if self._place is None else self._place(self._window, self._windows.backing_scale(self._window))
                scale = canvas_scale(shown)
            except Exception as error:  # a mistake in what is to be placed is shown on the game's own window, as one in the drawing is
                shown, wrong = self._window, self._told(error)
                scale = canvas_scale(shown)
            self._shown, self._scale = shown, scale  # before the shapes are made, so that a measure inside them has this drawing's scale
            self._canvas.show(shown, self._shapes() if wrong is None else wrong)

    def measure(self, text: str, size: float, *, face: str, weight: int) -> float:
        """The width the canvas draws `text` at, in pixels of the game's picture, at the scale of the drawing under way (or the last
        one; 1 before a game window was found). `size` is in pixels of the game's picture too. `face` and `weight` have no
        defaults, so that a measure is never of another font than the one drawn."""
        return self._canvas.measure(text, size, face, weight, self._scale)

    def pointer(self) -> tuple[float, float] | None:
        """Where the mouse pointer is, in pixels of the game's picture as last drawn, or None with no game window or when the canvas
        does not know. It is read on this computer only, and only read: the pointer is never moved and nothing is sent."""
        point, shown = self._canvas.pointer(), self._shown
        if point is None or shown is None:
            return None
        scale = canvas_scale(shown)
        return (point[0] - shown.screen.x) / scale, (point[1] - shown.screen.y) / scale

    def _shapes(self) -> list[Shape]:
        try:
            shapes = list(self._draw())
            if wrong := [s for s in shapes if not isinstance(s, Shape)]:
                raise TypeError(f"{wrong[0]!r} is not a Box, Line, Text, Button, Dialog, RoundedBox, Dot, Picture or ScrollArea")
            if sum(isinstance(s, Dialog) for s in shapes) > 1:
                raise ValueError("only one Dialog can be drawn at a time")
            self._error = ""
            return shapes
        except Exception as error:  # a mistake in the program's drawing must not end the overlay
            return self._told(error)

    def _told(self, error: Exception) -> list[Shape]:
        """The error as the only shape. Called while it is handled; logged once, until another one comes or a drawing goes well."""
        text = f"{type(error).__name__}: {error}"
        where = ", ".join(f"{Path(at.filename).name}:{at.lineno}" for at in traceback.extract_tb(error.__traceback__, limit=-5))
        logged = text if self._log_words else f"{type(error).__name__} at {where}"
        if logged != self._error:
            if self._log_words:
                log.exception("the overlay's shapes could not be made")
            else:
                log.error("the overlay's shapes could not be made: %s", logged)
        self._error = logged
        return [Text(8, 8, text, look.tone("bad").colour.hex)]
