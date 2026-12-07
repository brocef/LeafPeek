"""The overlay's layout of a host's view: its own buttons, and what the plugins draw. The player can drag each group of them by its handle."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek.host.host import SIZES
from leafpeek.host.plugins import Drawing, Part
from leafpeek.overlay import Button, Shape, Text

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


def _inside(start: float, length: float, whole: float | None) -> float:
    """The start moved as little as possible to fit, if the whole is known."""
    return start if whole is None else max(0.0, min(start, whole - length))


@dataclass(frozen=True)
class Shown:
    """A plugin's part of the view."""

    name: str
    title: str
    on: bool
    problem: str
    drawing: Drawing


class Screen:
    def __init__(self, send: Callable[[Mapping[str, Any]], object], file: Path | None = None, capture: Callable[[], object] | None = None) -> None:
        """`send` passes messages to the host. `file` keeps the text's size, and where the player put things. `capture`, where the
        pictures are at hand, saves the newest one; the toolbar then has a button for it."""
        self._send, self._file, self._capture = send, file, capture
        self._plugins: list[Shown] = []
        self.hidden, self.scale = False, 1
        self.shut_down = False  # whether the player asked for it
        self._asked = -SURE  # when the button for it was clicked once
        self._picture: tuple[float | None, float | None] = (None, None)  # its width and height
        self._widest: dict[tuple, float] = {}
        self.text_size, self._saved = self._read()
        self._places: dict[str, tuple[float, float]] = {}  # of the groups that were dragged, in pixels of the game's interface, for this size of the picture
        if self.text_size != 1:
            self._send({"type": "text_size", "size": self.text_size})

    def _read(self) -> tuple[float, dict[str, dict[str, tuple[float, float]]]]:
        """The text's size, and the places for each size of the picture."""
        try:
            saved = json.loads(self._file.read_text(encoding="utf-8")) if self._file else {"text_size": 1, "places": {}}
            places = {size: {group: (float(x), float(y)) for group, (x, y) in groups.items()} for size, groups in saved["places"].items()}
            return float(saved["text_size"]) if SIZES[0] <= saved["text_size"] <= SIZES[1] else 1.0, places
        except (OSError, ValueError, TypeError, AttributeError, KeyError):  # there is none, or it is damaged
            return 1.0, {}

    def _save(self) -> None:
        if self._file:
            try:
                self._file.parent.mkdir(parents=True, exist_ok=True)
                self._file.write_text(json.dumps({"text_size": self.text_size, "places": {size: groups for size, groups in self._saved.items() if groups}}), encoding="utf-8")
            except OSError as error:
                log.warning("the overlay's text size and places could not be saved: %s", error)

    def _handle(self, group: str, x: float, y: float, height: float) -> Button:
        scale = self.scale

        def drag(dx: float, dy: float, done: bool) -> None:
            if group in self._places or dx or dy:  # a click alone moves nothing
                self._places[group] = ((x + dx) / scale, (y + dy) / scale)
            if done:
                self._save()

        return Button(x, y, HANDLE_WIDTH * scale, height, HANDLE, lambda: None, 10 * scale, drag)

    def _place(self, group: str, x: float, y: float) -> tuple[float, float]:
        """Where the player put a group, or else the given place."""
        return tuple(v * self.scale for v in self._places[group]) if group in self._places else (x, y)

    def _resize(self, factor: float) -> None:
        self.text_size = min(max(self.text_size * factor, SIZES[0]), SIZES[1])
        self._send({"type": "text_size", "size": self.text_size})  # plugins need it for text on the game
        self._save()

    def _shut_down(self) -> None:
        now = time.monotonic()
        self.shut_down, self._asked = now - self._asked < SURE, now

    def _toggle(self) -> None:
        self.hidden = not self.hidden

    def shapes(self, view: Mapping[str, Any], notice: str = "") -> list[Shape]:
        self.scale, self._picture = view["scale"], tuple(view["picture"] or (None, None))
        self._places = self._saved.setdefault("x".join(map(str, view["picture"])), {}) if view["picture"] else {}  # nothing can be moved before the first picture
        self._plugins = [Shown(p["name"], p["title"], p["on"], p["problem"], Drawing.of(p)) for p in view["plugins"]]
        found = self._toolbar("   ".join(t for t in (view["notice"], notice, *(p.problem for p in self._plugins)) if t))
        if self.hidden:
            return found
        for plugin in self._plugins:
            found += plugin.drawing.shapes
        return found + self._panels(view["status_bar"])

    def _toolbar(self, notice: str) -> list[Shape]:
        """These keep their size and place, so that + can be clicked again and again."""
        buttons = [("Show" if self.hidden else "Hide", self._toggle), ("−", lambda: self._resize(1 / 1.15)), ("+", lambda: self._resize(1.15)),
                   *((f"{p.title}: {'on' if p.on else 'off'}", lambda p=p: self._send({"type": "turn", "plugin": p.name, "on": not p.on})) for p in self._plugins),
                   *([("Capture", self._capture)] if self._capture else []),
                   ("Click again to shut down" if time.monotonic() - self._asked < SURE else "Shut down", self._shut_down)]
        s = self.scale
        widths = [(12 + 7 * len(text)) * s for text, _ in buttons]
        length = (HANDLE_WIDTH + 4) * s + sum(widths) + 4 * s * (len(widths) - 1)
        left, top = self._place(TOOLBAR, LEFT * s, TOP * s)
        left, top = _inside(left, length, self._picture[0]), _inside(top, 18 * s, self._picture[1])
        found: list[Shape] = [] if self.hidden else [self._handle(TOOLBAR, left, top, 18 * s)]
        x = left + (HANDLE_WIDTH + 4) * s
        for (text, action), width in zip(buttons[:1] if self.hidden else buttons, widths):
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
        for plugin in sorted(self._plugins, key=lambda p: not any(part.button is not None for parts, _ in p.drawing.panel for part in parts)):
            if plugin.drawing.panel:
                shapes, width = self._panel(plugin, x, None if status_bar is None else status_bar - 24 * self.scale)
                found += shapes
                x += width + 12 * self.text_size * self.scale
        return found

    def _panel(self, plugin: Shown, x: float, status_bar: float | None) -> tuple[list[Shape], float]:
        """A plugin's handle and rows, and their width. A long column goes on beside itself, above the status bar or, for a panel beside that, the picture's end."""
        unit = self.text_size * self.scale
        size = 12 * unit
        rows = [(parts, colour, (BUTTON_ROW if any(p.button is not None for p in parts) else TEXT_ROW) * unit) for parts, colour in plugin.drawing.panel]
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
