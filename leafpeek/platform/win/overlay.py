"""The see-through windows over the game on Windows (part 3; design section 12.8). Use it on the main thread only.

Two full-size layered windows lie on the game's drawing area: the **drawing** window (boxes, lines and texts), which lets every
click through (`WS_EX_TRANSPARENT`), and above it the **controls** window (every button and the settings window), which is
see-through (alpha 0) everywhere else, so Windows' hit test sends a click there to the game. Neither is ever activated: they
are made with `WS_EX_NOACTIVATE`, shown with `SW_SHOWNOACTIVATE`, placed with `SWP_NOACTIVATE`, and a click answers
`MA_NOACTIVATE`, so the game keeps the keyboard. Windows' own capture of the game's window does not include them.

The game's window is only ever asked about (its state, and the windows above it). Every call that makes or changes a window
goes through `WinCanvas._act`, which refuses a window this canvas did not make, the game's handle (the last one seen) in any
argument, a parent other than none, and an "insert after" other than its own windows, topmost, not topmost, or the window found
above the game in the same drawing (tests/test_win_act_only.py keeps it the only way). `ReleaseCapture`,
`PeekMessageW`, `DispatchMessageW` and `PostQuitMessage` act only on this thread's own capture and message queue. Nothing is
ever sent to the game.
"""

from __future__ import annotations

import ctypes
import logging
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from leafpeek.overlay import DRAWING, Button, Dialog, ScrollArea
from leafpeek.platform.base import Canvas, GameWindow, Rect, canvas_scale
from leafpeek.platform.win import controls as mouse
from leafpeek.platform.win import drawing, stacking

log = logging.getLogger("leafpeek")

CLASS = "LeafPeekOverlay"  # never to be changed: by it one LeafPeek's overlay knows another's, of any version (`_read`)
SMOOTH = 0.03  # seconds between two pictures of the overlay while something is dragged, as on the Mac
CONTROLS = (Button, Dialog, ScrollArea)  # the shapes the controls window paints and takes the mouse for
DRAG_FLOOR = 1  # the smallest alpha that still makes Windows send this window the mouse (plan step 1: 1 of 255)

WS_POPUP = 0x80000000
WS_EX_LAYERED, WS_EX_TRANSPARENT, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TOPMOST = 0x00080000, 0x20, 0x08000000, 0x80, 0x8
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE, SWP_NOOWNERZORDER = 0x0001, 0x0002, 0x0010, 0x0200
PLACE = SWP_NOACTIVATE | SWP_NOMOVE | SWP_NOSIZE | SWP_NOOWNERZORDER
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
STEP = 0.05  # the longest single wait for a message, so that Python runs a stop request's handler soon (base.StopRequests)
GW_HWNDPREV = 3
GWL_EXSTYLE = -20
ULW_ALPHA = 2
AC_SRC_OVER, AC_SRC_ALPHA = 0, 1
IDC_ARROW = 32512
WM_MOUSEACTIVATE, MA_NOACTIVATE = 0x0021, 3
WM_DPICHANGED = 0x02E0
WM_QUIT = 0x0012
PM_REMOVE = 0x0001
QS_ALLINPUT = 0x04FF
DEFAULT_CHARSET, ANTIALIASED_QUALITY, TRANSPARENT = 1, 4, 1
GGI_MARK_NONEXISTING_GLYPHS, MISSING, GDI_ERROR = 1, 0xFFFF, 0xFFFFFFFF
SYMBOL = ("Segoe UI Symbol", 400)  # where marks the main font lacks are drawn from; it has a regular face only


def _number(value: Any) -> int | None:
    """A handle as a plain number, whatever ctypes gave (an int, None, or a c_void_p)."""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    inner = getattr(value, "value", None)
    return inner if isinstance(inner, int) else None


def _signed(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def _look(shape: Any) -> Any:
    """What a shape looks like, without its actions: a button's action is often a new function at every drawing, and must not
    make it look changed."""
    if isinstance(shape, Button):
        return ("button", shape.x, shape.y, shape.width, shape.height, shape.text, shape.size, shape.detail, shape.face, shape.weight,
                shape.drawn)
    if isinstance(shape, Dialog):
        return ("dialog", shape.x, shape.y, shape.width, shape.height, tuple(_look(s) for s in shape.contents), shape.framed)
    if isinstance(shape, ScrollArea):
        return ("scroll", shape.x, shape.y, shape.width, shape.height)
    return shape


@dataclass
class System:
    """What the canvas calls: Windows' libraries and part 1's questions, or fakes in tests."""

    own: Any  # _own_windows.own_windows()
    gdi: Any  # _own_windows.gdi32()
    kernel: Any  # _own_windows.kernel32()
    user: Any  # _system.user32(): questions only
    dwm: Any  # _system.dwmapi()
    look: Callable[[int], Any]  # windows.look
    physical: Callable[[], Any]  # dpi.physical_pixels
    procedure_type: Callable[[Callable], Any]  # _own_windows.window_procedure()
    structures: Any  # _own_windows.structures()
    canvases: dict[int, WinCanvas] = field(default_factory=dict)  # the canvas each of our windows belongs to
    route: Any = None  # the one window procedure of the class, kept so that it is not collected while Windows holds it
    users: int = 0  # canvases using the class; it is unregistered when the last closes
    registered: bool = False  # the class is registered; stays so, with `route`, if Windows refused to unregister it
    last_error: Callable[[], int] = lambda: 0  # the calling thread's last Windows error: ctypes.get_last_error, only on Windows


_windows_system: System | None = None


def windows_system() -> System:
    global _windows_system
    if _windows_system is None:
        from leafpeek.platform.win import _own_windows, _system, dpi, windows

        _windows_system = System(own=_own_windows.own_windows(), gdi=_own_windows.gdi32(), kernel=_own_windows.kernel32(),
                                 user=_system.user32(), dwm=_system.dwmapi(), look=windows.look, physical=dpi.physical_pixels,
                                 procedure_type=_own_windows.window_procedure(), structures=_own_windows.structures(),
                                 last_error=ctypes.get_last_error)
    return _windows_system


class Surface:
    """A bitmap in memory that GDI and NumPy share (a DIB section), selected into a drawing context of its own."""

    def __init__(self, gdi: Any, structures: Any, width: int, height: int) -> None:
        self._gdi, self.width, self.height = gdi, width, height
        header = structures[2](biSize=ctypes.sizeof(structures[2]), biWidth=width, biHeight=-height, biPlanes=1, biBitCount=32,
                               biCompression=0)  # top-down, blue-green-red-alpha
        bits = ctypes.c_void_p()
        self.dc = gdi.CreateCompatibleDC(None)
        self.bitmap = gdi.CreateDIBSection(self.dc, ctypes.byref(header), 0, ctypes.byref(bits), None, 0)
        if not self.dc or not self.bitmap or not bits.value:
            if self.bitmap:
                gdi.DeleteObject(self.bitmap)
            if self.dc:
                gdi.DeleteDC(self.dc)
            raise OSError(f"Windows refused a bitmap of {width} x {height}")
        self._old = None
        try:
            self._old = gdi.SelectObject(self.dc, self.bitmap)
            if not self._old:
                raise OSError("Windows refused to select the overlay's bitmap")
            self.pixels = np.ctypeslib.as_array(ctypes.cast(bits.value, ctypes.POINTER(ctypes.c_ubyte)), shape=(height, width, 4))
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self._old:
            self._gdi.SelectObject(self.dc, self._old)
        self._gdi.DeleteObject(self.bitmap)
        self._gdi.DeleteDC(self.dc)
        self.pixels = None


class GdiText:
    """Text from GDI for `drawing`: its size, and how much of each pixel its letters cover. Drawn white on black with greyscale
    smoothing (not ClearType, whose coloured fringes look wrong on a see-through window); the coverage of a pixel is the largest
    of its blue, green and red. A font is a GDI face and weight (`drawing.font_for`); fonts are made once per face, weight and
    size, and kept until `close()`.

    A letter the font itself lacks, and Segoe UI Symbol has, is measured and drawn from Segoe UI Symbol, on the same baseline:
    the look's marks, in case GDI's font linking does not reach them. Every other letter stays with the font, where `TextOutW`'s
    font linking draws it (Korean and Chinese letters among them), since `GetGlyphIndicesW` looks only at the font itself."""

    KEPT = 2000  # coverages and layouts kept, so that an unchanged text is not drawn or measured again at every redraw

    def __init__(self, gdi: Any, structures: Any) -> None:
        self._gdi, self._structures = gdi, structures
        self._dc = gdi.CreateCompatibleDC(None)
        if not self._dc:
            raise OSError("Windows refused a drawing context for text")
        self._fonts: dict[tuple[str, int, int], Any] = {}
        self._kept: dict[tuple[str, str, int, int], np.ndarray] = {}
        # (width, height, and each run's letters, font and top-left; no runs when the font draws it all at (0, 0), as always before)
        self._layouts: dict[tuple[str, str, int, int], tuple[int, int, tuple]] = {}
        self._first_font = None

    def _font(self, face: str, weight: int, size: int) -> Any:
        face, weight = drawing.at_size((face, weight), size)
        font = self._fonts.get((face, weight, size))
        if font is None:
            font = self._gdi.CreateFontW(-size, 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET, 0, 0, ANTIALIASED_QUALITY, 0, face)
            if not font:
                raise OSError(f"Windows refused the font {face} at weight {weight} and {size} pixels")
            self._fonts[(face, weight, size)] = font
        return font

    def _use(self, font: tuple[str, int], size: int) -> None:
        previous = self._gdi.SelectObject(self._dc, self._font(*font, size))
        if self._first_font is None:
            self._first_font = previous

    @staticmethod
    def _units(text: str) -> int:
        return len(text.encode("utf-16-le")) // 2  # GDI counts UTF-16 units, so a letter outside the BMP counts twice

    def _extent(self, text: str) -> tuple[int, int]:
        from ctypes import wintypes

        extent = wintypes.SIZE()
        self._gdi.GetTextExtentPoint32W(self._dc, text, self._units(text), ctypes.byref(extent))
        return int(extent.cx), int(extent.cy)

    def _has(self, text: str, unknown: bool) -> list[bool]:
        """Letter by letter, whether the selected font itself has it (a letter outside the BMP: both its halves). Where GDI cannot
        say, every letter is `unknown`."""
        count = self._units(text)
        indices = (ctypes.c_ushort * count)()
        if self._gdi.GetGlyphIndicesW(self._dc, text, count, indices, GGI_MARK_NONEXISTING_GLYPHS) == GDI_ERROR:
            return [unknown] * len(text)
        found, unit = [], 0
        for letter in text:
            width = 2 if ord(letter) > 0xFFFF else 1
            found.append(all(indices[unit + i] != MISSING for i in range(width)))
            unit += width
        return found

    def _ascent_descent(self) -> tuple[int, int]:
        from leafpeek.platform.win._own_windows import TEXTMETRICW

        metrics = TEXTMETRICW()
        self._gdi.GetTextMetricsW(self._dc, ctypes.byref(metrics))
        return int(metrics.tmAscent), int(metrics.tmDescent)

    def runs(self, text: str, font: tuple[str, int], size: int) -> list[tuple[str, tuple[str, int]]]:
        """The text cut into runs, each with the font it is drawn from (`drawing.runs`)."""
        if not text:
            return []
        self._use(font, size)
        in_main = self._has(text, unknown=True)  # not known: left with the font, as before
        if all(in_main):
            return [(text, font)]
        self._use(SYMBOL, size)
        # not known: the fallback is taken to lack them, so they stay with the main font rather than move to a font not known to have them
        return [(letters, SYMBOL if fallback else font) for letters, fallback in drawing.runs(text, in_main, self._has(text, unknown=False))]

    def _layout(self, text: str, font: tuple[str, int], size: int) -> tuple[int, int, tuple]:
        key = (text, *font, size)
        found = self._layouts.get(key)
        if found is not None:
            return found
        pieces = self.runs(text, font, size)
        if len(pieces) <= 1 and (not pieces or pieces[0][1] == font):
            self._use(font, size)
            found = (*self._extent(text), ())
        else:
            measured = []
            for letters, used in pieces:
                self._use(used, size)
                measured.append((letters, used, self._extent(letters)[0], *self._ascent_descent()))
            baseline, below = max(m[3] for m in measured), max(m[4] for m in measured)
            placed, x = [], 0
            for letters, used, width, ascent, _ in measured:
                placed.append((letters, used, x, baseline - ascent))
                x += width
            found = (x, baseline + below, tuple(placed))
        if len(self._layouts) >= self.KEPT:
            self._layouts.clear()
        self._layouts[key] = found
        return found

    def measure(self, text: str, font: tuple[str, int], size: int) -> tuple[int, int]:
        width, height, _ = self._layout(text, font, size)
        return width, height

    def coverage(self, text: str, font: tuple[str, int], size: int) -> np.ndarray:
        """With `drawing.overhang(size)` columns more than the measured width at each end, for ink that reaches past it."""
        key = (text, *font, size)
        if key in self._kept:
            return self._kept[key]
        width, height, placed = self._layout(text, font, size)
        if width <= 0 or height <= 0:
            return np.zeros((max(height, 0), max(width, 0)), np.uint8)
        margin = drawing.overhang(size)
        surface = Surface(self._gdi, self._structures, width + 2 * margin, height)
        try:
            surface.pixels[...] = 0
            self._gdi.SetTextColor(surface.dc, 0x00FFFFFF)
            self._gdi.SetBkMode(surface.dc, TRANSPARENT)
            for letters, used, x, y in placed or ((text, font, 0, 0),):
                self._gdi.SelectObject(surface.dc, self._font(*used, size))
                self._gdi.TextOutW(surface.dc, margin + x, y, letters, self._units(letters))
            found = surface.pixels[..., :3].max(axis=2).copy()
        finally:
            surface.close()
        if len(self._kept) >= self.KEPT:
            self._kept.clear()
        self._kept[key] = found
        return found

    def close(self) -> None:
        if self._dc is None:
            return
        if self._first_font is not None:
            self._gdi.SelectObject(self._dc, self._first_font)
        for font in self._fonts.values():
            self._gdi.DeleteObject(font)
        self._fonts.clear()
        self._kept.clear()
        self._layouts.clear()
        self._gdi.DeleteDC(self._dc)
        self._dc = None


def _memory_text() -> GdiText:
    from leafpeek.platform.win import _own_windows

    return GdiText(_own_windows.gdi32(), _own_windows.structures())  # a drawing context in memory: no window


def text_widths(texts) -> list[float]:
    """Each (text, face, weight, size)'s width as GDI measures it at one screen pixel per pixel of the game's picture."""
    text = _memory_text()
    try:
        return [float(text.measure(words, drawing.font_for(face, weight), drawing.font_pixels(size, 1.0))[0])
                for words, face, weight, size in texts]
    finally:
        text.close()


def sample_picture(shapes, size: tuple[int, int], scale: float) -> np.ndarray:
    """The shapes drawn by `drawing.picture` with GDI's text, in memory, no window."""
    text = _memory_text()
    try:
        return drawing.picture(list(shapes), size, scale, text.measure, text.coverage)
    finally:
        text.close()


class _Layer:
    """One of the two windows, with its bitmap and what it last showed."""

    def __init__(self, handle: int) -> None:
        self.handle = handle
        self.surface: Surface | None = None
        self.shown: Any = None  # what its picture was drawn from; None: draw it all again
        self.drawn: tuple = ()  # the shapes it was drawn from, to find what changed
        self.rects: list = []  # the rectangle each of them was painted in (drawing.compare)


def _route(system: System) -> Callable[[int, int, int, int], int]:
    """The class's window procedure. Nothing raised may cross back through Windows: an error is logged, and Ctrl+C or an exit
    is kept for the canvas's wait() to raise again."""

    def route(window, message, wparam, lparam):
        canvas = None
        try:
            canvas = system.canvases.get(_number(window) or 0)
            if canvas is None:
                return system.own.DefWindowProcW(window, message, wparam, lparam)
            return canvas._procedure(window, message, wparam, lparam)
        except Exception:
            _quietly(log.exception, "the overlay's window procedure failed")
            return 0
        except BaseException as error:
            if canvas is not None:
                canvas._raised = error
            return 0

    return route


def _quietly(write: Callable[..., None], *arguments: Any) -> None:
    """Logs, but lets no error of the logging itself escape: called where an error would cross back through Windows."""
    try:
        write(*arguments)
    except Exception:
        pass


class WinCanvas(Canvas):
    KEPT = 2000  # measures kept, by text, size in screen pixels, face and weight

    def __init__(self, system: System | None = None) -> None:
        self._sys = system or windows_system()
        self._own: set[int] = set()
        self._game: int | None = None  # the game's handle while a drawing runs, refused in every call that changes a window
        self._reference: int | None = None  # the window above the game found in this drawing: the one allowed "insert after"
        self._told_walk = False  # a walk cut short was logged: said once per canvas
        self._drag = mouse.Drag()
        self._raised: BaseException | None = None  # Ctrl+C or another exit that arrived inside the window procedure
        self._shapes: tuple = ()
        self._scale = 1.0
        self._area: Rect | None = None
        self._visible = False
        self._closed = False
        self._measures: dict[tuple[str, int, str, int], int] = {}
        self._instance = self._sys.kernel.GetModuleHandleW(None)
        self._register()
        try:
            self.text = GdiText(self._sys.gdi, self._sys.structures)
            with self._sys.physical():  # windows made now keep this scaling mode: every size and place in physical pixels
                self._drawing = _Layer(self._make(WS_EX_TRANSPARENT))
                self._controls = _Layer(self._make(0))
        except BaseException:
            self.close()
            raise

    # The window class and the windows

    def _register(self) -> None:
        system = self._sys
        if not system.registered:
            route = system.procedure_type(_route(system))
            window_class = system.structures[0]
            kind = window_class(cbSize=ctypes.sizeof(window_class), lpfnWndProc=route, hInstance=self._instance,
                                hCursor=system.own.LoadCursorW(None, ctypes.c_void_p(IDC_ARROW)), lpszClassName=CLASS)
            if not system.own.RegisterClassExW(ctypes.byref(kind)):
                raise OSError(f"Windows refused the overlay's window class (error {self._sys.last_error()})")
            system.route, system.registered = route, True
        system.users += 1
        self._registered = True

    def _make(self, extra: int) -> int:
        handle = _number(self._act("create", None, WS_EX_LAYERED | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | extra, CLASS,
                                   "LeafPeek overlay", WS_POPUP, 0, 0, 1, 1, None, None, self._instance, None))
        if not handle:
            raise OSError(f"Windows refused the overlay's window (error {self._sys.last_error()})")
        self._own.add(handle)
        self._sys.canvases[handle] = self
        return handle

    def _act(self, verb: str, target: int | None, *arguments: Any) -> Any:
        """The one way a window is made or changed: "create" (CreateWindowExW, with no target: the arguments after it), "place"
        (SetWindowPos), "show" (ShowWindow), "update" (UpdateLayeredWindowIndirect), "destroy" (DestroyWindow) or "capture"
        (SetCapture). Raises ValueError for a window this canvas did not make, for the game's handle (the last one a drawing
        was given, kept after it) in any argument, for "create", for a parent window, and, for "place", for an "insert after"
        that is not one of ours, topmost, not topmost, or the window found above the game in this drawing."""
        own = self._sys.own
        calls = {"create": own.CreateWindowExW, "place": own.SetWindowPos, "show": own.ShowWindow,
                 "update": own.UpdateLayeredWindowIndirect, "destroy": own.DestroyWindow, "capture": own.SetCapture}
        if verb not in calls:
            raise ValueError(f"no such change: {verb!r}")
        if self._game is not None and any(_number(a) == self._game for a in (target, *arguments)):
            raise ValueError("the game's window is never given to a call that changes a window")
        if verb == "create":
            if target is not None or arguments[8] is not None:
                raise ValueError("the overlay makes only windows of its own, with no parent")
            return calls[verb](*arguments)
        if _number(target) not in self._own:
            raise ValueError("the overlay changes only its own windows")
        if verb == "place":
            after = _number(arguments[0])
            if after not in self._own and after not in (HWND_TOPMOST, HWND_NOTOPMOST) and (after is None or after != self._reference):
                raise ValueError("a window is placed only after one of ours, topmost, not topmost, or the window above the game")
        return calls[verb](target, *arguments)

    # Drawing

    def show(self, window: GameWindow, shapes: Iterable[Any]) -> None:
        if self._closed:
            return
        from leafpeek.platform.win import windows

        shapes = tuple(shapes)
        with self._sys.physical():
            if windows.reason(self._sys.look(window.id), window.owner) is not None:
                self.hide()
                return
            self._game = window.id
            try:
                area = window.screen
                self._area, self._shapes = area, shapes
                self._scale = canvas_scale(window)
                self._redraw(self._drawing, area, tuple(s for s in shapes if isinstance(s, DRAWING)), drawing.picture)
                self._redraw(self._controls, area, tuple(s for s in shapes if isinstance(s, CONTROLS)), self._controls_picture)
                self._stack(window.id, area)
                if not self._visible:
                    self._act("show", self._drawing.handle, SW_SHOWNOACTIVATE)
                    self._act("show", self._controls.handle, SW_SHOWNOACTIVATE)
                    self._visible = True
            finally:
                self._reference = None  # the game's handle is kept: refused at every later call too

    def measure(self, text: str, size: float, face: str, weight: int, scale: float) -> float:
        """GDI's width of the text in the font drawn at `size × scale` screen pixels (rounded, as drawn), over `scale`. The width
        is kept in screen pixels, so a kept one serves every scale that rounds to the same font."""
        pixels = drawing.font_pixels(size, scale)
        key = (text, pixels, face, weight)
        width = self._measures.get(key)
        if width is None:
            if len(self._measures) >= self.KEPT:
                self._measures.clear()
            width = self.text.measure(text, drawing.font_for(face, weight), pixels)[0]
            self._measures[key] = width
        return width / scale

    def pointer(self) -> tuple[float, float] | None:
        """The mouse pointer's place on the screen in physical pixels, as the game's window is measured, from GetCursorPos: a
        question that sends nothing and never moves the pointer. None when Windows does not answer."""
        from ctypes import wintypes

        point = wintypes.POINT()
        with self._sys.physical():
            if not self._sys.user.GetCursorPos(ctypes.byref(point)):
                return None
        return float(point.x), float(point.y)

    def _controls_picture(self, shapes, size, scale, measure, coverage, into=None, area=None):
        return drawing.controls(shapes, size, scale, measure, coverage, DRAG_FLOOR if self._drag.active else 0, into, area)

    def _redraw(self, layer: _Layer, area: Rect, shapes: tuple, paint: Callable) -> None:
        """Draws again only the part of the window's picture whose shapes changed (`drawing.changed`), into the bitmap kept from
        the last drawing, and hands Windows that part. The whole picture is drawn when the bitmap is new, or the scale or the
        drag floor changed; a window that only moved is handed to Windows again without drawing."""
        width, height = max(1, int(area.width)), max(1, int(area.height))
        floor = layer is self._controls and self._drag.active
        place = (int(area.x), int(area.y), width, height)
        key = (tuple(_look(s) for s in shapes), place, self._scale, floor)
        last, layer.shown = layer.shown, None  # until this drawing is handed to Windows: should it fail, all is drawn next time
        if key == last:
            layer.shown = key
            return
        if layer.surface is None or (layer.surface.width, layer.surface.height) != (width, height):
            if layer.surface is not None:
                layer.surface.close()
                layer.surface = None
            layer.surface = Surface(self._sys.gdi, self._sys.structures, width, height)
            last = None
        if last is None or last[2:] != key[2:]:
            dirty: drawing.Clip | None = (0, 0, width, height)
            rects = drawing.rects(shapes, self._scale, self.text.measure)
        else:
            dirty, rects = drawing.compare(layer.drawn, layer.rects, shapes, self._scale, self.text.measure,
                                           lambda a, b: _look(a) == _look(b))
        if dirty is not None:
            dirty = (max(0, dirty[0]), max(0, dirty[1]), min(width, dirty[2]), min(height, dirty[3]))
            if dirty[0] >= dirty[2] or dirty[1] >= dirty[3]:
                dirty = None  # only outside the window
        if dirty is not None:
            paint(shapes, (width, height), self._scale, self.text.measure, self.text.coverage, into=layer.surface.pixels, area=dirty)
        moved = last is None or last[1] != place
        if dirty is not None or moved:
            self._update(layer, place, None if moved else dirty)
        layer.shown, layer.drawn, layer.rects = key, shapes, rects

    def _update(self, layer: _Layer, place: tuple[int, int, int, int], dirty: drawing.Clip | None) -> None:
        """Hands Windows the bitmap at `place`: all of it, or with `dirty` only that part (`prcDirty`)."""
        from ctypes import wintypes

        from leafpeek.platform.win._own_windows import UPDATELAYEREDWINDOWINFO

        x, y, width, height = place
        position, size, source = wintypes.POINT(x, y), wintypes.SIZE(width, height), wintypes.POINT(0, 0)
        blend = self._sys.structures[1](AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        changed = wintypes.RECT(*dirty) if dirty is not None else None
        info = UPDATELAYEREDWINDOWINFO(cbSize=ctypes.sizeof(UPDATELAYEREDWINDOWINFO), hdcDst=None, pptDst=ctypes.pointer(position),
                                       psize=ctypes.pointer(size), hdcSrc=layer.surface.dc, pptSrc=ctypes.pointer(source), crKey=0,
                                       pblend=ctypes.pointer(blend), dwFlags=ULW_ALPHA,
                                       prcDirty=ctypes.pointer(changed) if changed is not None else None)
        if not self._act("update", layer.handle, ctypes.byref(info)):
            raise OSError(f"Windows refused the overlay's picture (error {self._sys.last_error()})")

    def _redraw_controls(self) -> None:
        """At once, outside a drawing: the drag floor goes on at a press and off when the drag ends."""
        if self._area is None or not self._visible:
            self._controls.shown = None
            return
        with self._sys.physical():
            self._redraw(self._controls, self._area, tuple(s for s in self._shapes if isinstance(s, CONTROLS)),
                         self._controls_picture)

    # Stacking (spec decision 3)

    def _read(self, handle: int) -> stacking.Above:
        """A window above the game, from questions only. Of a hidden one nothing more is read: it covers nothing, and ours are never
        placed beneath it (`stacking.reference`)."""
        from ctypes import wintypes

        user, dwm = self._sys.user, self._sys.dwm
        if not user.IsWindowVisible(handle):
            return stacking.Above(handle, visible=False)
        name = ctypes.create_unicode_buffer(len(CLASS) + 2)  # room for one letter more, so that a longer name is another
        user.GetClassNameW(handle, name, len(name))
        style = user.GetWindowLongPtrW(handle, GWL_EXSTYLE) or 0
        cloaked = wintypes.DWORD(0)
        if dwm.DwmGetWindowAttribute(handle, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked)) != 0:  # DWMWA_CLOAKED
            cloaked.value = 0
        bounds = wintypes.RECT()
        found = dwm.DwmGetWindowAttribute(handle, 9, ctypes.byref(bounds), ctypes.sizeof(bounds))  # DWMWA_EXTENDED_FRAME_BOUNDS
        rect = Rect(bounds.left, bounds.top, bounds.right - bounds.left, bounds.bottom - bounds.top) if found == 0 else None
        return stacking.Above(handle, visible=True, minimized=bool(user.IsIconic(handle)), cloaked=bool(cloaked.value),
                              click_through=bool(style & WS_EX_TRANSPARENT), topmost=bool(style & WS_EX_TOPMOST), rect=rect, overlay=name.value == CLASS)

    def _topmost(self, handle: int) -> bool:
        return bool((self._sys.user.GetWindowLongPtrW(handle, GWL_EXSTYLE) or 0) & WS_EX_TOPMOST)

    def _stack(self, game: int, area: Rect) -> None:
        user = self._sys.user
        above, complete = stacking.walk(game, lambda handle: _number(user.GetWindow(handle, GW_HWNDPREV)) or 0,
                                        lambda handle: bool(user.IsWindow(handle)))
        if not complete:  # what lies beyond is unknown: the placement before it is kept, and the next drawing walks again
            if not self._told_walk:
                self._told_walk = True
                log.info("the windows above the game could not all be read (a window gone meanwhile, or more than %d); the "
                         "overlay stays where it was until they can (said once)", stacking.LONGEST)
            return
        records = [self._read(handle) for handle in above if handle not in self._own]
        placed = stacking.placement(stacking.covered(area, records, self._own), stacking.reference(records, self._own, game),
                                    self._topmost(game))
        drawing_window, controls_window = self._drawing.handle, self._controls.handle
        others = {record.handle for record in records if record.overlay}
        if isinstance(placed, stacking.Topmost):
            # Beside another LeafPeek's overlay, only when it is needed: else each would place itself above the other at every drawing.
            if others and [handle for handle in above if handle in self._own and self._topmost(handle)] == [drawing_window, controls_window]:
                return
            self._act("place", drawing_window, HWND_TOPMOST, 0, 0, 0, 0, PLACE)
            self._act("place", controls_window, HWND_TOPMOST, 0, 0, 0, 0, PLACE)  # the last placed lies highest
            return
        hidden = {record.handle for record in records if not record.visible}
        shown = [handle for handle in above if handle not in hidden and handle not in others]
        if stacking.in_place(shown, drawing_window, controls_window, self._topmost(controls_window), placed):
            return
        # Directly beneath R, and topmost or not as R is: a topmost window of ours placed beneath an ordinary one becomes
        # ordinary (measured, implement round 3), so nothing is needed first.
        self._reference = placed.handle
        if not self._act("place", controls_window, placed.handle, 0, 0, 0, 0, PLACE):
            # R may have gone since the walk. Nothing more is moved: the next drawing finds ours out of place and places them
            # again.
            log.debug("the overlay could not be placed (error %s); placed again at the next drawing", self._sys.last_error())
            return
        if isinstance(placed, stacking.NotTopmost):
            # R is topmost, so beneath it ours became topmost too. Not topmost puts them at the top of the windows that are
            # not, still beneath R: above the game even once a click raised it there. (HWND_NOTOPMOST does nothing to a
            # window that is already not topmost, and HWND_TOP, measured on Windows 11, does not move one of a program that
            # is not in the foreground: so neither alone brings ours back above a game that rose above them.)
            self._act("place", controls_window, HWND_NOTOPMOST, 0, 0, 0, 0, PLACE)
        self._act("place", drawing_window, controls_window, 0, 0, 0, 0, PLACE)
    # The mouse (spec decision 2)

    def _procedure(self, window, message, wparam, lparam):
        try:
            if message == WM_MOUSEACTIVATE:
                return MA_NOACTIVATE  # never activated by a click, and the click is kept
            if message == WM_DPICHANGED:
                return 0  # every drawing places the windows from the game's rectangle in physical pixels
            if _number(window) == self._controls_handle():
                if message == mouse.WM_MOUSEWHEEL:
                    self._wheel(int(wparam or 0), int(lparam or 0))
                    return 0  # taken either way, as before: it never reaches the game through our window
                what = mouse.action(message, int(wparam or 0) & 0xFFFF, self._drag.active)
                if what is not None:
                    self._mouse(what, int(lparam or 0))
                    return 0
            return self._sys.own.DefWindowProcW(window, message, wparam, lparam)
        except Exception:  # a button's text is not given: it may be read from the game
            _quietly(log.exception, "the overlay's window procedure failed")
            return 0
        except BaseException as error:  # Ctrl+C or an exit: raised again by wait(), since nothing may cross back through Windows
            self._raised = error
            return 0

    def _wheel(self, wparam: int, lparam: int) -> None:
        """A wheel turn Windows gave the controls window: to the scroll area under the pointer, if any. The message carries the
        pointer in screen pixels; the window lies on the game's drawing area, so its own point is that less the area's corner."""
        if self._area is None:
            return
        x, y = _signed(lparam) - int(self._area.x), _signed(lparam >> 16) - int(self._area.y)
        area = mouse.wheel_at(self._shapes, x, y, self._scale)
        if area is not None:
            area.turned(mouse.wheel_steps(wparam))

    def _controls_handle(self) -> int | None:
        layer = getattr(self, "_controls", None)
        return layer.handle if layer is not None else None

    def _pointer(self) -> tuple[int, int]:
        position = int(self._sys.own.GetMessagePos())
        return _signed(position), _signed(position >> 16)

    def _mouse(self, what: str, lparam: int) -> None:
        if what == "press":
            shape = mouse.hit(self._shapes, _signed(lparam), _signed(lparam >> 16), self._scale)
            if isinstance(shape, Button):
                self._drag.press(shape, *self._pointer())
                self._redraw_controls()  # the drag floor: the whole game area takes the mouse until the drag ends
                self._act("capture", self._controls.handle)
        elif what == "move":
            self._drag.move(*self._pointer(), self._scale)
        elif what == "release":
            self._drag.release(*self._pointer(), self._scale)
            self._sys.own.ReleaseCapture()
            self._redraw_controls()
        elif what == "end":
            self._end_drag()

    def _end_drag(self) -> None:
        if self._drag.active:
            self._drag.end()
            self._sys.own.ReleaseCapture()
            self._redraw_controls()

    # The rest of the contract

    def hide(self) -> None:
        if self._closed:
            return
        self._end_drag()
        if self._visible:
            self._act("show", self._drawing.handle, SW_HIDE)
            self._act("show", self._controls.handle, SW_HIDE)
            self._visible = False

    def wait(self, seconds: float) -> None:
        """Hands Windows' messages for our windows to their window procedure until the time is up; returns early once a drag
        move has been handled and SMOOTH seconds have passed, so a dragged dock or card follows the mouse. Each wait in Windows lasts
        at most STEP, so that Python runs a stop request's handler soon, and messages arriving without end cannot hold it past
        the time."""
        from ctypes import wintypes

        own = self._sys.own
        start = time.monotonic()
        end = start + seconds
        message = wintypes.MSG()
        while (left := end - time.monotonic()) > 0:
            own.MsgWaitForMultipleObjects(0, None, False, max(0, int(min(left, STEP) * 1000)), QS_ALLINPUT)
            while time.monotonic() < end and own.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_REMOVE):
                if message.message == WM_QUIT:  # not ours to take: put back for whoever runs the thread's own loop
                    own.PostQuitMessage(int(message.wParam))
                    return
                own.TranslateMessage(ctypes.byref(message))
                own.DispatchMessageW(ctypes.byref(message))
                self._raise_kept()
            self._raise_kept()
            if self._drag.moved and time.monotonic() - start > SMOOTH:
                self._drag.moved = False
                return

    def _raise_kept(self) -> None:
        if self._raised is not None:
            error, self._raised = self._raised, None
            raise error

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._drag.active:
            self._drag.end()
            self._sys.own.ReleaseCapture()
        for layer in (getattr(self, "_drawing", None), getattr(self, "_controls", None)):
            if layer is None:
                continue
            if layer.handle in self._own:
                if not self._act("destroy", layer.handle):
                    log.warning("Windows refused to close an overlay window (error %s)", self._sys.last_error())
                self._sys.canvases.pop(layer.handle, None)
            if layer.surface is not None:
                layer.surface.close()
                layer.surface = None
        self._own.clear()
        text = getattr(self, "text", None)
        if text is not None:
            text.close()
        if getattr(self, "_registered", False):
            self._registered = False
            self._sys.users -= 1
            if self._sys.users == 0:
                if self._sys.own.UnregisterClassW(CLASS, self._instance):
                    self._sys.route, self._sys.registered = None, False
                else:  # a window of the class may still call its procedure: both are kept, and used by the next canvas
                    log.warning("Windows refused to unregister the overlay's window class (error %s)", self._sys.last_error())
