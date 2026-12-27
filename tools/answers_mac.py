"""Writes Python's answers for the Mac's part of LeafPeek in Rust: rust/books/mac.jsonl (the form is in tools/answers.py).

    python tools/answers_mac.py          writes the book; on a Mac
    python tools/answers_mac.py check    says whether Python still gives the book's answers, and writes nothing

Two kinds of cases stand in it. What needs no call of the system (which window is the game's, what is done with a picture of it, a line for a terminal) can be
compared on any computer. What macOS draws and measures is compared on a Mac alone: of a drawing the book holds a checksum of its pixels, and letters
look the same only under the version of macOS that the first line names.

Everything is drawn into pictures in memory. No window is opened, no picture of the screen is taken, and nothing is asked of the player: where Python would
ask macOS about the game's window, made-up answers stand in for it."""

from __future__ import annotations

import dataclasses
import hashlib
import itertools
import json
import platform as system_platform
import sys
import types
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

from answers import BOOKS, head, line, write, written  # noqa: E402
from leafpeek import desktop, platform  # noqa: E402
from leafpeek.devtools import canvas_sample  # noqa: E402
from leafpeek.overlay import Box, Button, Dialog, Dot, Line, Picture, RoundedBox, ScrollArea, Text  # noqa: E402
from leafpeek.platform.base import GameWindow, Rect, Size, canvas_scale  # noqa: E402
from leafpeek.platform.mac import _bridge, capture, windows  # noqa: E402
from leafpeek.platform.mac.desktop import MacOpener  # noqa: E402
from leafpeek.platform.mac.permissions import MacPermissions  # noqa: E402

BOOK = BOOKS / "mac.jsonl"
OWNER = "MapleStory Classic World"
Case = tuple[str, dict[str, Any], Any]  # the function, its arguments in the book's form, and Python's answer


# Which window is the game's


def entry(number=1, x=0, y=0, width=1366, height=796, *, onscreen=None, owner=OWNER, layer=None, title=None, pid=None, alpha=None, bounds=True) -> dict[str, Any]:
    """An entry of macOS' window list, as Python's readers of it get it."""
    found = {"kCGWindowNumber": number, "kCGWindowOwnerName": owner, "kCGWindowName": title, "kCGWindowIsOnscreen": onscreen, "kCGWindowLayer": layer,
             "kCGWindowOwnerPID": pid, "kCGWindowAlpha": alpha,
             "kCGWindowBounds": {"X": float(x), "Y": float(y), "Width": float(width), "Height": float(height)} if bounds else None}
    return {key: value for key, value in found.items() if value is not None}


def windows_cases() -> Iterator[Case]:
    probe = [entry(10898, 0, 0, 1800, 39), entry(10905, 1920, -1080, 1920, 30), entry(10908, 2184, -907, onscreen=True), entry(10907, 0, 669, 500, 500),
             entry(10899, 0, -1080, 1920, 30), entry(1, 0, 0, 2000, 1200, owner="Finder")]
    launcher = entry(20, 300, 200, 802, 600, onscreen=True)
    discord = entry(9056, 0, 0, 1800, 1169, owner="Discord", title="#maple-community | Maplestory Classic World - Discord")
    lists = [[], probe, probe[:2] + probe[3:], [launcher], [launcher, *probe], [launcher, entry(3, 0, 0, 800, 628)], [discord], [discord, *probe], [entry(owner="Finder")],
             [entry(7, layer=26), entry(8, 0, 669, 500, 500)], [entry(1), entry(2)], [entry(1), entry(2, 5, 5, 1920, 1108)],  # the first of equally large ones
             [entry(1, 0, 0, 1000, 900), entry(2, 0, 0, 900, 1000)], [entry(owner=None)], [entry(bounds=False)], [entry(owner="MAPLESTORY")], [entry(owner="my maplestory x", title="t")],
             [entry(owner="MapleStory İ")]]
    # The limits: the smallest size, the launcher's size with fractions, each size of the game with title bars about the largest, and full screens.
    lists += [[entry(3, 10.5, 20.25, w, h)] for w, h in itertools.product((799, 799.9, 800, 801, 801.5, 801.6, 802, 802.4, 802.5, 802.6, 803), (599.9, 600, 600.4, 600.5, 600.6, 601, 628))]
    lists += [[entry(3, -7, 3, w + across, h + bar)] for w, h in windows.GAME_SIZES for bar in (0, 0.5, 0.6, 1, 1.5, 28, 39.5, 40, 40.4, 40.5, 40.6, 41) for across in (0, 0.5, 1)]
    lists += [[entry(9, 0, 0, 1800, 1169)], [entry(9, 0, 0, 1920, 1120)], [entry(9, 0, 0, 1920, 1240)], [entry(9, 0, 0, 1920, 1241)]]
    for infos in lists:
        yield "choose", {"infos": infos}, windows.choose(infos)
    for info in (probe[2], probe[3], launcher, entry(4, 0, 0, 700.5, 400.5), entry(4, 0, 0, 701.5, 401.5, title="a title", owner=None)):
        yield "window_from_info", {"info": info}, windows.window_from_info(info)

    game = entry(5, 0, 0, onscreen=True, pid=50)
    changes = [{}, {"pid": 7}, {"pid": 50}, {"pid": None}, {"alpha": 0.0}, {"alpha": 0.01}, {"alpha": None}, {"layer": 1000}, {"layer": 1001}, {"layer": 2147483630}, {"layer": -5}]
    changes += [{"layer": layer, "x": 0, "y": 0, "width": 1366, "height": height} for layer in (23, 24, 25, 26) for height in (30, 40, 40.5, 41)]
    changes += [{"x": x, "y": 0, "width": 900, "height": 800} for x in (1357, 1358, 1358.1, 1358.5, 1359, 1366, -892, -892.5, -893)]
    changes += [{"x": 0, "y": y, "width": 900, "height": 100} for y in (787, 788, 788.1, 788.5, 789, -91, -92, -92.5)]
    changes += [{"x": 5, "y": 5, "width": 1, "height": 1}, {"x": 5, "y": 5, "width": 8, "height": 8}, {"x": 5, "y": 5, "width": 8, "height": 7.5}, {"bounds": False}]
    above = [entry(9, **{"x": 300, "y": 200, "width": 900, "height": 800, "owner": "Finder", "pid": 60, "alpha": 1.0, "layer": 0, **change}) for change in changes]
    for others in ([], *([one] for one in above), [above[1], above[2], above[4]], [above[1], above[0]]):
        yield "is_covered", {"game": game, "above": others, "own": 7}, windows.is_covered(game, others, own=7)
    nameless = entry(5, 0, 0)  # neither tells its process: Python takes both for the same one
    yield "is_covered", {"game": nameless, "above": [above[3]], "own": 7}, windows.is_covered(nameless, [above[3]], own=7)

    for screens in ([(0, 0, 1800, 1169, 2)], [(0, 0, 1800, 1169, 2), (1920, 1169, 1920, 1080, 1), (-1920, 89, 1920, 1080, 1)], []):
        for x, y in ((0, 0), (1116, 0), (1117, 0), (1118, 0), (-684, 0), (-683, 0), (0, 784), (0, 785), (0, 786), (0, -383), (0, -384), (0, -385), (2000, -900), (9000, 0)):
            window = GameWindow(1, OWNER, "", Rect(x, y, 1366, 768), Size(1366, 768))
            yield "backing_scale", {"window": window, "screens": screens}, _backing_scale(window, screens)
    for across, drawing in ((1366.0, 1366), (1000.0, 1366), (10.0, 0), (2732.0, 1366)):
        window = GameWindow(1, "", "", Rect(0, 0, across, 768), Size(drawing, 768))
        yield "canvas_scale", {"window": window}, float(canvas_scale(window))


def _backing_scale(window: GameWindow, screens: list[tuple]) -> float | None:
    """Python's answer when AppKit has these screens: x, y, width, height and the scale, y counted upwards."""
    import AppKit

    class Screen:
        def __init__(self, x, y, width, height, scale):
            self._frame, self._scale = AppKit.NSMakeRect(x, y, width, height), scale

        def frame(self):
            return self._frame

        def backingScaleFactor(self):  # noqa: N802  (AppKit's name)
            return self._scale

    with replaced(AppKit, NSScreen=types.SimpleNamespace(screens=lambda: [Screen(*one) for one in screens])):
        return windows.MacWindowFinder().backing_scale(window)


class replaced:  # noqa: N801 - read as a word in `with replaced(…)`
    """Puts others in the place of a module's names, for a while."""

    def __init__(self, module: Any, **names: Any) -> None:
        self._module, self._names = module, names

    def __enter__(self) -> None:
        self._before = {name: getattr(self._module, name) for name in self._names}
        for name, value in self._names.items():
            setattr(self._module, name, value)

    def __exit__(self, *_: object) -> None:
        for name, value in self._before.items():
            setattr(self._module, name, value)


# Taking its picture


def noise(height: int, width: int, seed: int = 3) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 256, (height, width, 3), dtype=np.uint8)


def captured(game: np.ndarray, across: int, down: int) -> np.ndarray:
    """A capture at two pixels per point, the game's drawing starting `across`, `down` pixels late."""
    big = game.repeat(2, axis=0).repeat(2, axis=1)
    shifted = np.zeros_like(big)
    shifted[down:, across:] = big[:big.shape[0] - down, :big.shape[1] - across]
    return shifted


def _only_sampled_lines() -> np.ndarray:
    """Only each sixteenth row and column is asked where the blocks start. In this picture these say something else than all others."""
    one, other = captured(noise(24, 24), 1, 1), captured(noise(24, 24), 0, 0)
    one[::16], one[:, ::16] = other[::16], other[:, ::16]
    return one


def image(raw: bytes, height: int, width: int, per_row: int, bits: int, info: int) -> Any:
    """A picture of Core Graphics, in memory."""
    import Quartz

    provider = Quartz.CGDataProviderCreateWithCFData(raw)
    space = Quartz.CGColorSpaceCreateDeviceRGB() if bits == 32 else Quartz.CGColorSpaceCreateDeviceGray()
    return Quartz.CGImageCreate(width, height, 8, bits, per_row, space, info, provider, None, False, Quartz.kCGRenderingIntentDefault)


SCREENS = [(0, 0, 1800, 1169), (0, -1080, 1920, 1080), (1920, -1080, 1920, 1080)]
LITTLE, BIG = 2 << 12, 4 << 12  # the order of a pixel's bytes, as CGBitmapInfo writes it


def capture_cases() -> Iterator[Case]:
    for info in (None, entry(onscreen=True), entry(), entry(onscreen=False), entry(1, 5000, 3000, onscreen=True), entry(1, 2184, -907, onscreen=True),
                 *(entry(1, x, 100, onscreen=True) for x in (-1366, -1365.5, 1799.5, 1800)), *(entry(1, -500, y, onscreen=True) for y in (-1876, -1875, 1168, 1169))):
        for screens in (SCREENS, SCREENS[:1], []):
            yield "reason_without_capture", {"info": info, "screens": screens}, capture.reason_without_capture(info, screens)
    built_in, dell = ((0, 0, 1800, 1169), 2), ((0, -1080, 1920, 1080), 1)
    for x, y in ((256, 211), (379, -999), (300, -300), (300, -600), (300, -398), (300, -397), (300, -399), (5000, 5000)):
        bounds = {"X": float(x), "Y": float(y), "Width": 1366.0, "Height": 796.0}
        for screens in ([built_in, dell], [dell, built_in], [dell]):
            yield "scale_at", {"bounds": bounds, "screens": screens}, capture.scale_at(bounds, screens)

    pictures = [captured(noise(18, 21), *late) for late in ((0, 0), (1, 1), (1, 0), (0, 1))] + [np.zeros((12, 16, 3), np.uint8), noise(7, 5), noise(1, 1), noise(2, 1), noise(1, 2), noise(33, 34)]
    pictures.append(_only_sampled_lines())
    pictures.append(np.arange(4 * 5 * 3, dtype=np.uint8).reshape(4, 5, 3))  # no neighbours are equal
    for pixels, scale in itertools.product(pictures, (1, 2, 3)):
        yield "game_pixels", {"pixels": pixels, "scale": scale}, np.ascontiguousarray(capture.game_pixels(pixels, scale))
    for order, opacity in itertools.product((0, LITTLE, BIG), (1, 2, 3, 4, 5, 6)):
        for per_row in (12, 16):
            raw = noise(4, per_row, order + opacity).tobytes()[:3 * per_row + 12]  # the last row without what fills up the others
            yield _bgr(raw, 4, 3, per_row, 32, order | opacity)
    yield _bgr(bytes(range(12)), 4, 3, 3, 8, 0)

    def grabs(**changes: Any) -> Case:
        given = {"permitted": True, "info": entry(5, 100, 50, 800, 628, onscreen=True), "screens": [((0, 0, 1800, 1169), 1)], "shot": None, "error": None, **changes}
        answer = _grab(**given)
        if given["shot"] is not None:
            given["picture"] = opaque(given["shot"])
        return "grab", given, answer

    yield grabs(permitted=False)
    yield grabs(info=None)
    yield grabs(info=entry(5, onscreen=False))
    yield grabs(screens=[])
    yield grabs(error="something of macOS")
    yield grabs(info=entry(5, 100, 50, 40, 30, onscreen=True), shot=(30, 40))
    yield grabs(info=entry(5, 100, 50, 40, 30, onscreen=True), shot=(60, 80), screens=[((0, 0, 1800, 1169), 2)])
    yield grabs(info=entry(5, 100, 50, 40.5, 30.5, onscreen=True), shot=(30, 40))  # halves go to the even number
    yield grabs(info=entry(5, 100, 50, 41.5, 31.5, onscreen=True), shot=(32, 42))
    yield grabs(info=entry(5, 100, 50, 40, 30, onscreen=True), shot=(29, 40))
    yield grabs(info=entry(5, 100, 50, 40, 30, onscreen=True), shot=(30, 39))
    yield grabs(info=entry(5, 100, 50, 40, 30, onscreen=True), shot=(31, 41))  # larger: what is over is cut off


def opaque(size: tuple[int, int]) -> np.ndarray:
    """The picture that the made-up macOS gives: blue, green, red and an opacity of 255."""
    return np.dstack([noise(*size), np.full(size, 255, np.uint8)])


def _bgr(raw: bytes, height: int, width: int, per_row: int, bits: int, arranged: int) -> Case:
    try:
        answer: Any = _bridge.cgimage_to_bgr(image(raw, height, width, per_row, bits, arranged))
    except ValueError as error:
        answer = {"error": str(error)}
    given = {"bytes": np.frombuffer(raw, np.uint8), "height": height, "width": width, "bytes_per_row": per_row, "bits_per_pixel": bits, "arranged": arranged}
    return "cgimage_to_bgr", given, answer


def _grab(permitted: bool, info: dict | None, screens: list, shot: tuple[int, int] | None, error: str | None) -> dict[str, Any]:
    """`MacFrameSource.grab` with a made-up macOS. `shot` is the height and width of the picture that it gives, made by `noise`. The answer also tells how
    large a picture was asked for."""
    import Quartz

    asked: list[int] = []

    class Settings:
        def __getattr__(self, name: str) -> Callable[[Any], None]:
            return lambda value: asked.append(value) if name in ("setWidth_", "setHeight_") else None

    def answered(_start: object, _timeout: float, _cancel: object = None) -> tuple[Any, Any]:
        if shot is None:
            return None, error
        return image(opaque(shot).tobytes(), *shot, 4 * shot[1], 32, LITTLE | 2), None

    kit = types.SimpleNamespace(SCContentFilter=types.SimpleNamespace(alloc=lambda: types.SimpleNamespace(initWithDesktopIndependentWindow_=lambda window: window)),
                                SCStreamConfiguration=types.SimpleNamespace(alloc=lambda: types.SimpleNamespace(init=Settings)))
    source = capture.MacFrameSource()
    source._sck_windows = {5: "the window"}  # noqa: SLF001 - so that ScreenCaptureKit is not asked for its list
    before = sys.modules.get("ScreenCaptureKit")
    sys.modules["ScreenCaptureKit"] = kit
    try:
        with replaced(Quartz, CGPreflightScreenCaptureAccess=lambda: permitted), replaced(windows, window_info=lambda number: info), \
                replaced(capture, _screens=lambda: screens), replaced(_bridge, wait_for=answered):
            found = source.grab(GameWindow(5, "", "", Rect(0, 0, 1, 1), Size(1, 1)), 1.0)
    finally:
        if before is None:
            del sys.modules["ScreenCaptureKit"]
        else:
            sys.modules["ScreenCaptureKit"] = before
    frame = found.frame
    return {"reason": None if found.reason is None else found.reason.value, "detail": found.detail, "asked": asked,
            "pixels": None if frame is None else frame.pixels, "window": None if frame is None else frame.window}


# The rest that needs no call of the system


def words_cases() -> Iterator[Case]:
    for kind in desktop.KINDS:
        for where in ("/a/b c/it's $HOME", "https://example.com/a?b=c"):
            words: list[list[str]] = []
            MacOpener().open(kind, where, words.append)
            yield "open_command", {"kind": kind, "where": where}, words[0]
    lines = [["leafpeek", "run"], ["a b", "it's", "", "~/x", "a=b", "100%", "x@y:1,2", "é", "$HOME", "\"q\"", "a\nb", "-", "--", "---x", "--ok-1_x", "-1", "x.y"],
             ["C:\\Program Files\\x.exe", "‘curly’", "‚low‛", "'"]]
    for words, variables, system in itertools.product(lines, ({}, {"LEAFPEEK_DATA": "/a b/c"}, {"A": "1", "B_2": "it's"}), ("Darwin", "Windows", "Linux")):
        yield "command_line", {"words": words, "variables": list(variables.items()), "system": system}, platform.command_line(words, system, **variables)
    yield from _permission_cases()

    pixels = np.random.default_rng(5).integers(0, 256, (32, 32, 4), dtype=np.uint8)
    odd = np.random.default_rng(6).integers(0, 256, (3, 5, 4), dtype=np.uint8)
    clear = odd.copy()
    clear[..., 3] = [[0, 1, 127, 128, 255]] * 3
    for picture, sizes in ((pixels, ((32, 32), (20, 20), (64, 64), (25, 30), (1, 1), (33, 31))), (odd, ((5, 3), (1, 1), (10, 6), (7, 4), (2, 3))), (clear, ((5, 3), (10, 6), (3, 2)))):
        for columns, rows in sizes:
            yield "picture_at", {"pixels": picture, "columns": columns, "rows": rows}, Picture(0, 0, 1, 1, picture).at(columns, rows)
    for text in ("#00ff00", "#ABCDEF", "#abcde", "#abcdeff", "abcdef0", "#abcdeg", "", "#", "#+12345", "#ａbcdef", " #abcdef", "#abcdef\n"):
        yield "colour", {"text": text}, _accepted(lambda: Text(0, 0, "", text))  # noqa: B023 - called at once
    for kind, given in ((Box, dict(x=1, y=2, width=3, height=4)), (Line, dict(x1=1, y1=2, x2=3, y2=4)), (Text, dict(x=1, y=2, text="a")), (RoundedBox, dict(x=1, y=2, width=3, height=4)),
                        (Dot, dict(x=1, y=2, diameter=3)), (Picture, dict(x=1, y=2, width=3, height=4, pixels=odd)), (Button, dict(x=1, y=2, width=3, height=4, text="a", action=None)),
                        (Dialog, dict(x=1, y=2, width=3, height=4))):
        yield "defaults", {"shape": shape_of((kind, given))}, True  # what a shape has when nothing else is given
    for make in refused():
        yield "check", {"shape": shape_of(make)}, _accepted(lambda: make[0](**make[1]))  # noqa: B023 - called at once


def _permission_cases() -> Iterator[Case]:
    import Quartz

    from leafpeek.platform.mac import permissions

    for terminal in ("iTerm.app", "Apple_Terminal", "vscode", "WarpTerminal", "ghostty", ""):
        with replaced(Quartz, CGPreflightScreenCaptureAccess=lambda: False), \
                replaced(permissions, os=types.SimpleNamespace(environ={"TERM_PROGRAM": terminal}, path=types.SimpleNamespace(basename=lambda _: "leafpeek"))):
            yield "permission", {"terminal": terminal, "program": "leafpeek"}, MacPermissions().missing()


def _accepted(make: Callable[[], object]) -> bool:
    try:
        make()
    except (ValueError, TypeError):
        return False
    return True


def refused() -> list[tuple[type, dict[str, Any]]]:
    """Shapes at the limits of what Python takes, as their class and what it is given."""
    nan, below = float("nan"), -0.001
    box, across, dot = {"x": 0, "y": 0, "width": 5, "height": 5}, {"x1": 0, "y1": 0, "x2": 5, "y2": 5}, {"x": 0, "y": 0, "diameter": 5}
    words, icon = {"x": 0, "y": 0, "text": "a"}, {**box, "pixels": np.zeros((2, 2, 4), np.uint8)}
    found = [(Box, box | {"width": below}), (Box, box | {"thickness": 0}), (Box, box | {"thickness": below}), (Box, box | {"dash": below}), (Box, box | {"opacity": 1.001}),
             (Box, box | {"opacity": below}), (Box, box | {"opacity": nan}), (Box, box | {"opacity": 0}), (Box, box | {"opacity": 0.02}), (Box, box | {"dash": nan}), (Line, across), (Line, across | {"dash": below}), (Line, across | {"thickness": below}),
             (Line, across | {"opacity": 2}), (Text, words), (Text, words | {"weight": 99}), (Text, words | {"weight": 100}), (Text, words | {"weight": 900}), (Text, words | {"weight": 901}),
             (Text, words | {"line": below}), (Text, words | {"size": below}), (Text, words | {"opacity": 1.5}), (RoundedBox, box), (RoundedBox, box | {"border_opacity": 1.1}), (Dot, dot),
             (Dot, dot | {"diameter": below}), (Dot, dot | {"ring_width": below}), (Dot, dot | {"opacity": below}), (Picture, icon), (Picture, icon | {"width": below}),
             (Picture, icon | {"height": below}), (Picture, icon | {"opacity": 7}), (Picture, icon | {"pixels": np.zeros((0, 2, 4), np.uint8)}), (Picture, icon | {"pixels": np.zeros((2, 0, 4), np.uint8)})]
    found += [(RoundedBox, box | {name: below}) for name in ("width", "height", "large", "small", "border_width", "opacity")]
    button = {**box, "text": "a", "action": None}
    found += [(Button, button), (Button, button | {"weight": 99}), (Button, button | {"width": below}), (Button, button | {"drawn": (Dot(**dot),)}), (Button, button | {"drawn": (Button(**button),)})]
    area, small = ScrollArea(**box, wheel=lambda steps: None), Dialog(**box)
    return found + [(Dialog, box | {"contents": (Button(**button), Dot(**dot))}), (Dialog, box | {"contents": (small,)}), (Dialog, box | {"contents": (area,)}), (ScrollArea, box | {"wheel": None})]


# What macOS draws


def shape_of(shape: Any) -> dict[str, Any]:
    """A shape as the book holds it: its class, and its fields without the functions. Every number has a fraction, as Rust's have. `shape` is one, or a class with
    what it is given."""
    if isinstance(shape, tuple):
        kind, given = shape
        defaults = {field.name: field.default for field in dataclasses.fields(kind) if field.default is not dataclasses.MISSING}
        fields = {**defaults, **given}
    else:
        kind, fields = type(shape), {field.name: getattr(shape, field.name) for field in dataclasses.fields(shape)}

    def value(name: str, one: Any) -> Any:
        if name in ("drawn", "contents"):
            return [shape_of(inner) for inner in one]
        return one if isinstance(one, bool) or name == "weight" or not isinstance(one, int) else float(one)

    return {"shape": kind.__name__, **{name: value(name, one) for name, one in fields.items() if name not in ("action", "drag", "wheel")}}


def in_memory(kind: str, content: Any, width: int, height: int, scale: float, per_point: int) -> np.ndarray:
    """What one of the overlay's views draws, as `sample_picture` has it for the drawing: blue, green, red and opacity."""
    import AppKit

    from leafpeek.platform.mac import overlay

    if kind == "shapes" and per_point == 1:
        return overlay.sample_picture(content, (width, height), scale)
    view = {"shapes": overlay.OverlayView, "button": overlay.ButtonView, "dialog": overlay.DialogView}[kind].alloc().initWithFrame_(((0, 0), (width, height)))
    setattr(view, kind, content)
    view.scale = scale
    columns, rows = width * per_point, height * per_point
    bitmap = AppKit.NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, columns, rows, 8, 4, True, False, AppKit.NSDeviceRGBColorSpace, 0, 0)
    bitmap.setSize_((width, height))
    view.cacheDisplayInRect_toBitmapImageRep_(view.bounds(), bitmap)
    found = np.frombuffer(bytes(bitmap.bitmapData()), np.uint8).reshape(rows, bitmap.bytesPerRow())[:, :columns * 4]
    return found.reshape(rows, columns, 4)[..., [2, 1, 0, 3]].copy()


def drawings() -> Iterator[tuple[str, Any, int, int, float, int]]:
    """What is drawn: the view, what it shows, its width and height in points, the scale, and the pixels of a point."""
    def nothing(*_: object) -> None:
        pass

    icon = np.random.default_rng(8).integers(0, 256, (32, 32, 4), dtype=np.uint8)
    icon[1], icon[2, :, 3], icon[3:20, :, 3] = 0, 128, 255
    red, blue = "#c03020", "#2050f0"
    alone: list[Any] = [
        Box(5, 6, 30, 20), Box(5.25, 6.5, 30.3, 20.7, red, opacity=0.4), Box(5, 6, 0, 0), Box(-5, -5, 100, 20),
        *(Box(5, 6, 30, 20, blue, thickness, dash) for thickness, dash in ((1, 0), (2, 0), (1.5, 0), (3, 0), (0, 0), (0.4, 0), (1.49, 0), (2.49, 0), (0.98, 0), (None, 3), (2, 4), (1.5, 2.5))),
        Line(3, 4, 40, 4), Line(3, 4, 40, 30, red, opacity=0.5), *(Line(3, 10, 45, 10, red, thickness, dash) for thickness, dash in ((1, 0), (2, 0), (2.5, 0), (None, 3), (3, 2), (0, 3))),
        Line(3, 4, 40, 30, blue, 2, 5, 0.7), Line(9, 9, 9, 9, blue, 2),
        RoundedBox(4, 5, 40, 20, red), RoundedBox(4, 5, 40, 20, red, 0.4, 10, 2), RoundedBox(4, 5, 40, 20, red, 1, 10, 2, "#ffffff", 1), RoundedBox(4, 5, 40, 20, None, 1, 10, 2, "#ffffff", 1.5, 0.6),
        RoundedBox(4, 5, 40, 20, red, 1, 100, 100, blue, 2), RoundedBox(4, 5, 40, 20, red, 1, 6, 0, blue, 50), RoundedBox(4, 5, 40, 20, red, 0, 6, 0, blue, 0), RoundedBox(4, 5, 40, 20, red, 1, 1, 1, blue, 4),
        RoundedBox(4, 5, 0, 20, red), RoundedBox(4, 5, 40, 0, red), *(RoundedBox(4, 5, 40, 20, **{"fill": red, "border": blue, "large": 4, "small": 2, **few}) for few in ({"opacity": 0.02}, {"border_width": 0.02}, {"border_opacity": 0.02}, {"large": 0.02}, {"small": 0.52})),
        RoundedBox(4, 5, 0.03, 20, red), RoundedBox(4, 5, 40, 0.03, red), RoundedBox(4.3, 5.7, 20.2, 11.1, red, 0.9, 3.3, 1.1, blue, 0.7, 0.9), RoundedBox(4, 5, 40, 20, red, 1, 3, 3, blue, 1, 0),
        Dot(20, 20, 7, red), Dot(20, 20, 7, None, 1, "#ffffff", 1.5), Dot(20.5, 20.25, 7.5, "#000000", 0.6, "#ffffff", 1.5), Dot(20, 20, 0, red), Dot(20, 20, 7, red, 0), Dot(20, 20, 7), Dot(20, 20, 6, red, 1, blue, 9),
        Dot(20, 20, 6, red, 1, blue, 0),
        Dot(20, 20, 7, red, 0.02), Dot(20, 20, 0.06, red), Dot(20, 20, 6, red, 1, blue, 0.02), Picture(4, 5, 32, 32, icon, 0.02), Picture(4.49, 5.49, 20, 20, icon), Picture(4.33, 5.33, 20.16, 20.16, icon),
        Picture(4, 5, 32, 32, icon), Picture(4, 5, 20, 20, icon), Picture(4.4, 5.6, 20, 20, icon, 0.4), Picture(5, 5, 0.2, 10, icon), Picture(5, 5, 0, 10, icon), Picture(5, 5, 9, 9, icon, 0), Picture(40, 30, 32, 32, icon),
        Text(4, 4, "0%", "#000000", 20, background="#ffffff"), Text(4, 4, "0%", "#000000", 20), Text(4, 4, "Ag 12,345"), Text(50, 4, "right", red, 12, True), Text(4, 4, ""),
        Text(4, 4, "ab", red, 14, opacity=0.5), Text(4, 4, "ab", red, 14, opacity=0.5, background="#ffffff"), Text(4, 4, "ab", red, 14, line=20), Text(4, 4, "ab", red, 14, line=20, background="#ffffff", opacity=0.8),
        Text(50, 4, "ab", red, 14, True, line=9), Text(4, 4, "ab", red, 10, line=40), Text(4, 4, "ab", red, 10, line=36, backed=False), Text(4, 4, "ab", red, 14, line=0.02), Text(4, 4, "ab", red, 14, backed=False), Text(4, 4, "메이플 枫 ✓▲", red, 13, face="system"), Text(4, 4, "a\nb", red, 10), Text(4, 4, "👍 é", red, 13),
        *(Text(4.5, 4.25, "Wx 1,0", red, 13, face=face, weight=weight, backed=False, line=18) for face in ("system", "mono") for weight in (100, 499, 500, 599, 600, 650, 699, 700, 900)),
        Text(4, 4, "medium", red, 13, face="mono", weight=500, line=0, opacity=0.999), Text(4, 4, "tiny", red, 0.5),
    ]
    for shape, scale in itertools.product(alone, (1.0, 1.5)):
        yield "shapes", [shape], 64, 48, scale, 1
    for shape in alone[::3]:
        yield "shapes", [shape], 64, 48, 1.3177083333333333, 2  # as a browser's picture, on a Retina screen
    ground = RoundedBox(0, 0, 64, 48, "#f4f0e0")
    yield "shapes", [ground, Picture(4, 5, 32, 32, icon), Picture(20, 10, 32, 32, icon, 0.4), Text(4, 30, "over", red)], 64, 48, 1.0, 1
    yield "shapes", [], 8, 8, 1.0, 1
    for scale in (1.0, 1.5, 2.0):
        yield "sheet", None, round(2 * canvas_sample.COLUMN * scale), round(canvas_sample.HEIGHT * scale), scale, 1

    given = {"x": 300, "y": 200, "width": 60, "height": 20, "action": nothing}
    drawn = (RoundedBox(300, 200, 60, 20, "#405060", 1, 10, 10), Dot(350, 210, 7, "#40ff80"), Picture(310, 204, 16, 16, icon), Text(302, 202, "ab", backed=False))
    buttons = [Button(**given, text="Stop"), Button(**given, text="Stop", detail="on"), Button(**given, text="", detail="on"), Button(**given, text="A longer text than fits", size=15),
               Button(**given, text="Ab", face="mono", weight=700), Button(**given, text="Stop", drawn=drawn), Button(**given, text="", drawn=(RoundedBox(300, 200, 60, 20),)), None]
    for button, (scale, per_point) in itertools.product(buttons, ((1.0, 1), (1.5, 1), (1.0, 2))):
        yield "button", button, round(60 * scale), round(20 * scale), scale, per_point
    tall = {**given, "height": 60}
    for button in (Button(**tall, text="Stop"), Button(**tall, text="Stop", detail="on")):
        yield "button", button, 60, 60, 1.0, 1
    contents = (Button(**given, text="not drawn here"), Text(305, 230, "Plugins", "#ffffff", 12), Dot(350, 230, 9, "#40ff80"), Box(310, 210, 30, 10), Line(300, 200, 400, 260))
    for framed, (scale, per_point) in itertools.product((True, False), ((1.0, 1), (1.5, 1), (1.0, 2))):
        yield "dialog", Dialog(300, 200, 100, 60, contents, framed), round(100 * scale), round(60 * scale), scale, per_point


def drawing_cases() -> Iterator[Case]:
    from leafpeek.platform.mac import overlay

    for kind, content, width, height, scale, per_point in drawings():
        if kind == "sheet":  # everything that the canvas can draw, in one large picture
            kind, content = "shapes", canvas_sample.shapes()
        found = in_memory(kind, content, width, height, scale, per_point)
        shown = [shape_of(one) for one in content] if kind == "shapes" else None if content is None else shape_of(content)
        yield "drawn", {"kind": kind, "content": shown, "width": width, "height": height, "scale": scale, "per_point": per_point}, hashlib.sha256(found.tobytes()).hexdigest()
    texts = (*canvas_sample.WIDTH_TEXTS, canvas_sample.MARKS, canvas_sample.KOREAN, canvas_sample.CHINESE, "", " ", "a ", "a\nbc", "👍")
    for text in texts:
        asked = [(text, face, weight, size) for face in ("system", "mono") for weight in (400, 500, 650, 700) for size in (12.0, 13.5, 24.0)]
        yield "text_widths", {"texts": asked}, overlay.text_widths(asked)


def lines() -> Iterator[str]:
    first = json.loads(head("functions"))
    yield line({**first, "macos": system_platform.mac_ver()[0]})
    numbers: dict[str, int] = {}
    for function, arguments, answer in itertools.chain(windows_cases(), capture_cases(), words_cases(), drawing_cases()):
        numbers[function] = numbers.get(function, 0) + 1
        yield line({"function": function, "case": numbers[function], "arguments": written(arguments), "answer": written(answer)})


def main() -> int:
    if sys.platform != "darwin":
        print("The book of the Mac is written on a Mac.")
        return 1
    if sys.argv[1:] == ["check"]:
        old, new = BOOK.read_text(encoding="utf-8").splitlines(keepends=True)[1:], list(lines())[1:]
        differ = abs(len(old) - len(new)) + sum(one != other for one, other in zip(old, new))
        print(f"{BOOK.name}: {len(old)} answers, {differ} differ")
        return int(differ > 0)
    print(f"{BOOK.name}: {write(BOOK, lines())} answers, {BOOK.stat().st_size / 1e6:.2f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
