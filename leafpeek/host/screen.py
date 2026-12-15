"""The overlay's layout of a host's view: its own toolbar and settings window, and what the plugins draw. The player can drag each
group of them by its handle, and the settings window by its title bar."""

from __future__ import annotations

import json
import logging
import math
import queue
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek import desktop, look
from leafpeek.host import settings_window
from leafpeek.host.host import MOST_DELAY, SIZES
from leafpeek.host.settings_window import Controls, SettingsWindow
from leafpeek.host.targets import RemoteTargets, Targets
from leafpeek.host.ui_parts import UNKNOWN_PART, read
from leafpeek.overlay import Box, Button, Line, Shape, Text
from leafpeek.plugin import set_aside

log = logging.getLogger("leafpeek")
RED = "#ff5050"
LEFT, TOP = 470, 8  # beside the minimap, in pixels of the game's interface
ROWS = 24  # in a column, where the status bar's place is not known
FEWEST = 10  # rows for which there must be room below a panel's top
LETTER = 0.62  # the width of a letter, compared with its size
TEXT_ROW, BUTTON_ROW = 15, 19  # their heights; 15 is as close as lines can be
HANDLE, HANDLE_WIDTH = "⠿", 12
SURE = 4.0  # seconds in which a second click shuts LeafPeek down
TOOLBAR = ""  # the group of the overlay's own buttons; the others have their plugin's name
WINDOW = "core"  # the settings window's group, which no plugin can have
REPORT_KEPT = 10.0  # seconds for which what opening a place reported is shown
SENT_KEPT = 1.0  # seconds for which a value the overlay sent counts until the view shows it, so that two quick clicks add up


def old_values(file: Path) -> dict[str, Any]:
    """The text size and the Capture delay that `overlay.json` kept before they became the core's settings, where they are valid,
    for the core's file when it is first made."""
    try:
        saved = json.loads(file.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):  # RecursionError: nested too deep for Python's JSON reader
        return {}
    found: dict[str, Any] = {}
    if not isinstance(saved, dict):
        return found
    size, delay = saved.get("text_size"), saved.get("capture_delay")
    if type(size) in (int, float) and SIZES[0] <= size <= SIZES[1]:  # not True, which Python counts as 1
        found["text_size"] = float(size)
    if type(delay) is int and 0 <= delay <= MOST_DELAY:
        found["capture_delay"] = delay
    return found


def _inside(start: float, length: float, whole: float | None) -> float:
    """The start moved as little as possible to fit, if the whole is known."""
    return start if whole is None else max(0.0, min(start, whole - length))


@dataclass(frozen=True)
class Part:
    """A piece of a row as today's overlay draws it: text, or a button with its id."""

    text: str
    button: str | None = None


@dataclass(frozen=True)
class Shown:
    """A plugin's part of the view."""

    name: str
    title: str
    on: bool
    problem: str
    drawing: dict[str, list[dict[str, Any]]]  # its panel and shapes as `leafpeek.host.ui_parts.read` gives them
    shown: bool = True  # its `shown` setting: whether the overlay draws its shapes and panel


def _tone_colour(tone: str) -> str:
    return look.tone(tone).colour.hex


def _rows(panel: list[dict[str, Any]]) -> list[tuple[tuple[Part, ...], str]]:
    """Today's overlay draws `row` parts as rows, in their tone's colour or the colour a converted row kept, and no marks
    (they come with the new overlay); any other part is the "Needs a newer LeafPeek" line."""
    rows = []
    for part in panel:
        if part["type"] == "row":
            pieces = tuple(Part(p["button"], p["id"]) if "button" in p else Part(p["text"]) for p in part["pieces"])
            rows.append((pieces, part["colour"] or _tone_colour(part["tone"])))
        else:
            rows.append(((Part(UNKNOWN_PART["text"]),), _tone_colour(UNKNOWN_PART["tone"])))
    return rows


def drawn(shape: dict[str, Any]) -> Shape:
    """A shape of the view (as `read` gives it) as today's overlay draws it: an outline as a box, a label as a text, a line as a
    line, coloured from the shared look, or in the colour the plugin named. Thickness and marks come with the new canvases."""
    if shape["shape"] == "outline":
        return Box(shape["x"], shape["y"], shape["width"], shape["height"], shape["colour"] or _tone_colour(shape["tone"]))
    if shape["shape"] == "line":
        return Line(shape["x1"], shape["y1"], shape["x2"], shape["y2"], shape["colour"] or _tone_colour(shape["tone"]))
    size, anchor = shape["size"], shape["anchor"]
    y = shape["y"] if anchor.startswith("top") else shape["y"] - size * TEXT_ROW / 12  # today's texts are placed by a top corner
    if shape["style"] == "chip":
        strength = shape["strength"]
        tone = "neutral" if strength == 0 else shape["tone"]
        colours = look.tone(tone, strength if tone in look.WITH_STRENGTH and strength else 3)
        return Text(shape["x"], y, shape["text"], shape["colour"] or colours.text.hex, size, anchor.endswith("right"),
                    shape["background"] or colours.fill.hex)
    return Text(shape["x"], y, shape["text"], shape["colour"] or _tone_colour(shape["tone"]), size, anchor.endswith("right"))


class Screen:
    def __init__(self, send: Callable[[Mapping[str, Any]], object], file: Path | None = None, capture: Callable[[], object] | None = None, *,
                 targets: Targets | None = None, opener: Callable[[desktop.Target, Callable[[str], object]], object] | None = None) -> None:
        """`send` passes messages to the host. `file` keeps where the player put things. `capture`, where the pictures are at hand,
        saves the newest one; the settings window then has a button for it. The text size and the Capture delay are the core's
        settings, read from each view, and changed with `setting` messages. `targets` says what the window's Configure, Open logs,
        View screenshots and Report issue open (by default what is safe with the core elsewhere: no paths), and whether Shut down
        shuts LeafPeek down or closes only this overlay; `opener` opens them (`leafpeek.desktop.open`)."""
        self._send, self._file, self._capture = send, file, capture
        self._targets = targets if targets is not None else RemoteTargets()
        self._opener = opener if opener is not None else desktop.open
        self._window = SettingsWindow()
        self._reports: queue.SimpleQueue[str] = queue.SimpleQueue()  # what opening a place reported, from any thread
        self._report, self._report_until = "", 0.0
        self._toolbar_at = (LEFT, TOP)  # where the toolbar was last drawn, in pixels of the picture
        self._plugins: list[Shown] = []
        self.hidden, self.scale = False, 1
        self.shut_down = False  # whether the player asked for it
        self._asked = -SURE  # when the button for it was clicked once
        self._picture: tuple[float | None, float | None] = (None, None)  # its width and height
        self._widest: dict[tuple, float] = {}
        self._writes = True  # False when overlay.json could not be opened, or was damaged and could not be moved aside, so it must not be written over
        self._saved = self._read()
        self._settings: Mapping[str, Any] = {}  # the core's, from the last view
        self._sent: dict[str, tuple[Any, float]] = {}  # values sent that the view may not show yet, and when
        self._due: float | None = None  # when a delayed capture is taken
        self._places: dict[str, tuple[float, float]] = {}  # of the groups that were dragged, in pixels of the game's interface, for this size of the picture

    def _read(self) -> dict[str, dict[str, tuple[float, float]]]:
        """The places for each size of the picture. Only a missing file means there are none yet. A file that cannot be opened
        is left alone and not written this run, and a damaged one is set aside, so that the player's places are never written
        over; either is logged and shown."""
        if not self._file:
            return {}
        try:
            data = self._file.read_bytes()
        except FileNotFoundError:  # there is none yet
            return {}
        except OSError as error:  # there, but it cannot be opened (no permission, say): what it holds is not known
            self._writes = False
            return self._tell(f"{self._file.name} could not be opened ({error.strerror or error}); the overlay's places are not saved this run")
        try:
            saved = json.loads(data.decode("utf-8"))
            return {size: {group: (float(x), float(y)) for group, (x, y) in groups.items()} for size, groups in saved["places"].items()}
        # damaged: not UTF-8 or not JSON, or not the shape this writes (no "places", a place that is not two numbers), a place too
        # large for a float (OverflowError), or nesting too deep for Python's JSON reader (RecursionError)
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError, RecursionError):
            pass
        try:
            moved = set_aside(self._file)
        except OSError as error:
            self._writes = False
            return self._tell(f"{self._file.name} could not be read or moved aside ({error.strerror or error}); the overlay's places are not saved this run")
        return self._tell(f"{self._file.name} could not be read; it is kept as {moved.name} and a new one is begun")

    def _tell(self, text: str) -> dict[str, dict[str, tuple[float, float]]]:
        """Logs what happened to the file of places, and shows it on the overlay for a while; there are no places."""
        log.warning("%s (in %s)", text, self._file.parent)
        self._reports.put(text)
        return {}

    def _save(self) -> None:
        """The places, and the text size and delay too, which an older LeafPeek on the same folder still reads from here."""
        if self._file and self._writes:  # never over a file that could not be read and was not moved aside
            try:
                self._file.parent.mkdir(parents=True, exist_ok=True)
                self._file.write_text(json.dumps({"text_size": self.text_size, "capture_delay": self.delay,
                                                       "places": {size: groups for size, groups in self._saved.items() if groups}}), encoding="utf-8")
            except OSError as error:
                log.warning("the overlay's places could not be saved: %s", error)

    def _value(self, name: str, usual: Any) -> Any:
        """A core setting as the view shows it, or the value last sent for it while the view does not show that yet."""
        viewed = self._settings.get(name, usual)
        if name in self._sent:
            value, at = self._sent[name]
            if viewed != value and time.monotonic() - at < SENT_KEPT:
                return value
            del self._sent[name]
        return viewed

    @property
    def text_size(self) -> float:
        return self._value("text_size", 1.0)

    @property
    def delay(self) -> int:
        """The Capture button's, in seconds."""
        return self._value("capture_delay", 0)

    def _set(self, name: str, value: Any) -> None:
        self._sent[name] = (value, time.monotonic())
        self._send({"type": "setting", "owner": "core", "name": name, "value": value})
        self._save()

    def _dragged(self, group: str, x: float, y: float) -> Callable[[float, float, bool], None]:
        """What moves a group drawn at (x, y), and saves its place when it is let go."""
        scale = self.scale

        def drag(dx: float, dy: float, done: bool) -> None:
            if group in self._places or dx or dy:  # a click alone moves nothing
                self._places[group] = ((x + dx) / scale, (y + dy) / scale)
            if done:
                self._save()

        return drag

    def _handle(self, group: str, x: float, y: float, height: float) -> Button:
        return Button(x, y, HANDLE_WIDTH * self.scale, height, HANDLE, lambda: None, 10 * self.scale, self._dragged(group, x, y))

    def _place(self, group: str, x: float, y: float) -> tuple[float, float]:
        """Where the player put a group, or else the given place."""
        return tuple(v * self.scale for v in self._places[group]) if group in self._places else (x, y)

    def _resize(self, factor: float) -> None:
        self._set("text_size", min(max(self.text_size * factor, SIZES[0]), SIZES[1]))

    def _shut_down(self) -> None:
        now = time.monotonic()
        self.shut_down, self._asked = now - self._asked < SURE, now

    def _press_capture(self) -> None:
        """At once, or after the delay, so that the mouse can be put on something first; a second click cancels it. A delayed
        capture closes the settings window, so that the game is uncovered; the countdown goes on in the toolbar."""
        if self._due is not None:
            self._due = None
        elif self.delay:
            self._due = time.monotonic() + self.delay
            self._window.close()
        else:
            self._capture()

    def _set_delay(self, change: int | None) -> None:
        """Changes the delay by a second, or sets it back to none."""
        self._set("capture_delay", 0 if change is None else min(max(self.delay + change, 0), MOST_DELAY))

    def _counting(self) -> str:
        """Takes the delayed capture when it is due, and says how long is left until then."""
        if self._due is None:
            return ""
        left = self._due - time.monotonic()
        if left <= 0:
            self._due = None
            self._capture()
            return ""
        return f"Capture in {math.ceil(left)}"

    def _toggle(self) -> None:
        """The toolbar's Hide and Show: every drawing hidden, or shown again. Hiding closes the settings window."""
        self.hidden = not self.hidden
        if self.hidden:
            self._window.close()

    def _hide_all(self) -> None:
        self.hidden = True
        self._window.close()

    def _settings_button(self) -> None:
        """Opens or closes the settings window. While everything is hidden it shows everything again, and opens the window."""
        if self.hidden:
            self.hidden = False
            if not self._window.open:
                self._window.toggle()
        else:
            self._window.toggle()

    def _open(self, what: str, owner: str) -> None:
        """A button of the settings window that opens a place, or says where the thing is."""
        target = self._targets.where(what, owner)
        if isinstance(target, str):
            self._reports.put(target)
        else:
            self._opener(target, self._reports.put)

    def _plugin_setting(self, owner: str, name: str, value: Any) -> None:
        self._send({"type": "setting", "owner": owner, "name": name, "value": value})

    def _take_reports(self) -> str:
        """Empties the queue of reports, on the main thread, and gives the newest one while it is shown."""
        now = time.monotonic()
        while True:
            try:
                self._report, self._report_until = self._reports.get_nowait(), now + REPORT_KEPT
            except queue.Empty:
                break
        return self._report if now < self._report_until else ""

    def shapes(self, view: Mapping[str, Any], notice: str = "") -> list[Shape]:
        self.scale, self._picture = view["scale"], tuple(view["picture"] or (None, None))
        self._places = self._saved.setdefault("x".join(map(str, view["picture"])), {}) if view["picture"] else {}  # nothing can be moved before the first picture
        self._settings = view.get("settings") or {}  # an older host sends none
        self._plugins = [Shown(p["name"], p["title"], p["on"], p["problem"], read(p), p.get("shown", True)) for p in view["plugins"]]
        report = self._take_reports()  # also while hidden, so that reports never pile up
        in_window = self._window.open and not self.hidden
        found = self._toolbar("   ".join(t for t in (self._counting(), view["notice"], notice, "" if in_window else report, *(p.problem for p in self._plugins)) if t))
        if self.hidden:
            return found
        for plugin in self._plugins:
            if plugin.shown:
                found += [drawn(shape) for shape in plugin.drawing["shapes"]]
        found += self._panels(view["status_bar"])
        if self._window.open:  # last, so that it is drawn above everything else
            found.append(self._dialog(report))
        return found

    def _dialog(self, report: str) -> Shape:
        """The settings window, where the player left it for this size of the picture, or just below the toolbar's left end; always
        inside the picture, its top-left corner first when the picture is smaller."""
        s, capture = self.scale, self._capture is not None
        width, height = settings_window.WIDTH * s, settings_window.height(capture) * s
        left, top = self._place(WINDOW, self._toolbar_at[0], self._toolbar_at[1] + 22 * s)
        left, top = _inside(left, width, self._picture[0]), _inside(top, height, self._picture[1])
        asked = time.monotonic() - self._asked < SURE
        if self._targets.local:
            shut_down = "Click again to shut down" if asked else "Shut down"
        else:
            shut_down = "Click again to close" if asked else "Close overlay"
        controls = Controls(text_size=self.text_size, delay=self.delay, capture=capture, capture_text="Cancel capture" if self._due is not None else "Capture",
                            shut_down_text=shut_down, notice=report, drag=self._dragged(WINDOW, left, top), setting=self._plugin_setting, open=self._open,
                            resize=self._resize, press_capture=self._press_capture, set_delay=self._set_delay, hide_all=self._hide_all,
                            shut_down=self._shut_down)
        return self._window.dialog(left, top, s, self._plugins, controls)

    def _toolbar(self, notice: str) -> list[Shape]:
        """The handle, Settings and Hide, which keep their size and place, and the notices beside them."""
        buttons = [("Settings", self._settings_button), ("Show" if self.hidden else "Hide", self._toggle)]
        s = self.scale
        widths = [(12 + 7 * len(text)) * s for text, _ in buttons]
        length = (HANDLE_WIDTH + 4) * s + sum(widths) + 4 * s * (len(widths) - 1)
        left, top = self._place(TOOLBAR, LEFT * s, TOP * s)
        left, top = _inside(left, length, self._picture[0]), _inside(top, 18 * s, self._picture[1])
        self._toolbar_at = (left, top)
        found: list[Shape] = [self._handle(TOOLBAR, left, top, 18 * s)]
        x = left + (HANDLE_WIDTH + 4) * s
        for (text, action), width in zip(buttons, widths):
            found.append(Button(x, top, width, 18 * s, text, action, 11 * s))
            x += width + 4 * s
        if notice:  # beside the buttons, so that the panels stay where they are
            fits = self._picture[0] is None or left < self._picture[0] - x  # on the side with more room
            found.append(Text(x if fits else left - 4 * s, top, notice, RED, 11 * s, right=not fits))
        return found

    def _panels(self, status_bar: float | None) -> list[Shape]:
        """The plugins' rows. Each plugin has a place of its own, beside the one before unless it was dragged."""
        found: list[Shape] = []
        x = LEFT * self.scale
        # Panels with buttons come first, so that a panel that grows does not move them.
        for plugin in sorted(self._plugins, key=lambda p: not any("button" in piece for part in p.drawing["panel"] if part["type"] == "row"
                                                                    for piece in part["pieces"])):
            if plugin.drawing["panel"] and plugin.shown:
                shapes, width = self._panel(plugin, x, None if status_bar is None else status_bar - 24 * self.scale)
                found += shapes
                x += width + 12 * self.text_size * self.scale
        return found

    def _panel(self, plugin: Shown, x: float, status_bar: float | None) -> tuple[list[Shape], float]:
        """A plugin's handle and rows, and their width. A long column goes on beside itself, above the status bar or, for a panel beside that, the picture's end."""
        unit = self.text_size * self.scale
        size = 12 * unit
        rows = [(parts, colour, (BUTTON_ROW if any(p.button is not None for p in parts) else TEXT_ROW) * unit) for parts, colour in _rows(plugin.drawing["panel"])]
        least = sum(height for *_, height in rows[:FEWEST])
        left, top = self._place(plugin.name, x, (TOP + 24) * self.scale)
        top = _inside(top, least, self._picture[1])
        if status_bar is not None and top + least <= status_bar:
            end = status_bar
        else:
            end = self._picture[1] or top + max(least, ROWS * TEXT_ROW * unit)
        columns: list[list] = [[]]
        y = top
        for parts, colour, height in rows:
            if columns[-1] and y + height > end:
                columns.append([])
                y = top
            columns[-1].append((y, parts, colour, height))
            y += height
        widths = []
        for number, column in enumerate(columns):
            key = (plugin.name, number, size)
            self._widest[key] = max(self._widest.get(key, 0.0), *(sum(self._width(p, size) + size / 2 for p in parts) for _, parts, *_ in column))
            widths.append(self._widest[key])  # it never shrinks, so that the buttons beside it do not move about
        handle = (HANDLE_WIDTH + 4) * self.scale
        whole = handle + sum(widths) + size * (len(widths) - 1)
        left = _inside(left, whole, self._picture[0])
        found: list[Shape] = [self._handle(plugin.name, left, top, rows[0][2] * 0.9)]
        for number, column in enumerate(columns):
            for y, parts, colour, height in column:
                at = left + handle + sum(widths[:number]) + size * number
                for part in parts:
                    width = self._width(part, size)
                    if part.button is None:
                        found.append(Text(at, y, part.text, colour, size))
                    else:
                        found.append(Button(at, y, width, height * 0.9, part.text, lambda b=part.button: self._send({"type": "click", "plugin": plugin.name, "id": b}), size * 0.9))
                    at += width + size / 2
        return found, whole

    @staticmethod
    def _width(part: Part, size: float) -> float:
        return len(part.text) * LETTER * size + (size if part.button is not None else 0.0)
