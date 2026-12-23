"""The settings window on the overlay: its layout and its own state (open or closed, the chosen plugin, the first row shown).

It decides only where things are and what they say; `Screen` gives it what to show and the functions its buttons call
(`Controls`), and decides what happens. Every size is in pixels of the game's interface, multiplied by the view's scale and never by
the text size, so that a button stays under the mouse while the text size changes. Its height never changes while LeafPeek runs.
"""

from __future__ import annotations

import textwrap
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from leafpeek.overlay import Button, Dialog, Line, Shape, Text

WIDTH, ROW, LETTERS, PAD, SEPARATOR = 300, 20, 11, 4, 8  # the letters' size; PAD is inside each row, from its left edge
LETTER = 0.62  # a letter's width, compared with its size, as the screen counts it; nothing measures real fonts
LIST_ROWS, PROBLEM_ROWS, NOTICE_ROWS = 5, 3, 3
TITLE = "LeafPeek settings"
RED, LABEL, BORDER = "#ff5050", "#c0d0e0", "#a0b0c0"
NO_PLUGINS = "No plugins are running."
FITS = int((WIDTH - 2 * PAD) / (LETTER * LETTERS))  # letters in a row of text


def _nothing(*_: Any) -> None:
    pass


@dataclass(frozen=True)
class Controls:
    """What the window shows that is not its own, and what its buttons call: `setting(owner, name, value)` for a plugin's `started`
    or `shown`; `open(what, owner)` for "configure", "logs", "screenshots", "report" or "page"; `resize(factor)`; `set_delay(change)`, with
    None for back to 0; `drag(dx, dy, done)` for the title bar. `capture` says whether Capture and View screenshots are drawn,
    `page` whether Open web UI is."""

    text_size: float = 1.0
    delay: int = 0
    capture: bool = False
    page: bool = False
    capture_text: str = "Capture"
    shut_down_text: str = "Shut down"
    notice: str = ""
    drag: Callable[[float, float, bool], object] | None = None
    setting: Callable[[str, str, Any], object] = _nothing
    open: Callable[[str, str], object] = _nothing
    resize: Callable[[float], object] = _nothing
    press_capture: Callable[[], object] = _nothing
    set_delay: Callable[[int | None], object] = _nothing
    hide_all: Callable[[], object] = _nothing
    shut_down: Callable[[], object] = _nothing


def height(capture: bool) -> int:
    """In pixels of the interface: the title bar, `Plugins`, the list, the problem, two rows of plugin buttons, the separator,
    `LeafPeek`, the text size, Capture (only with pictures at hand), three rows of buttons and the notice."""
    return (1 + 1 + LIST_ROWS + PROBLEM_ROWS + 2) * ROW + SEPARATOR + (1 + 1 + int(capture) + 3 + NOTICE_ROWS) * ROW


def cut(text: str, letters: int) -> str:
    """The text, or its start ending in … when it is longer."""
    return text if len(text) <= letters else text[:max(letters - 1, 0)] + "…"


def wrap(text: str, rows: int, letters: int = FITS) -> list[str]:
    """Wrapped by words into at most `rows` rows, the last ending in … when some is left out."""
    lines = textwrap.wrap(" ".join(text.split()), letters, break_long_words=True, break_on_hyphens=False)
    if len(lines) <= rows:
        return lines
    return [*lines[:rows - 1], lines[rows - 1][:letters - 1] + "…"]


def state(plugin: Any, letters: int) -> str:
    """What a plugin's row says at its right, in at most `letters` letters."""
    if plugin.on:
        return "on" if getattr(plugin, "shown", True) else "on, hidden"
    return cut(f"off: {plugin.problem}", max(letters, 4)) if plugin.problem else "off"


def _wide(*texts: str) -> float:
    """A button's width, for the longest text it can have, so that it never changes size between two clicks."""
    return 12 + 7 * max(len(t) for t in texts)


class SettingsWindow:
    def __init__(self) -> None:
        self.open = False
        self.chosen: str | None = None  # the chosen plugin's name; the first while none is chosen
        self.first = 0  # the first plugin the list shows
        self._count = 0  # plugins at the last drawing, for scrolling
        self._show_chosen = False  # scroll the list to the chosen plugin at the next drawing

    def toggle(self) -> None:
        if self.open:
            self.close()
        else:
            self.open, self.chosen, self.first = True, None, 0

    def close(self) -> None:
        self.open = False

    def choose(self, name: str) -> None:
        self.chosen = name

    def open_at(self, name: str) -> None:
        """Opens the window, or keeps it open, with the plugin `name` chosen and in the list's view (the dock's chip for a plugin
        that is off or has a problem)."""
        if not self.open:
            self.toggle()
        self.choose(name)
        self._show_chosen = True

    def scroll(self, by: int) -> None:
        """By rows, never past either end."""
        self.first = min(max(self.first + by, 0), max(self._count - LIST_ROWS, 0))

    def dialog(self, left: float, top: float, scale: float, plugins: Sequence[Any], controls: Controls) -> Dialog:
        """The window with its top-left corner at (left, top) in pixels of the picture. `plugins` have `name`, `title`, `on`,
        `problem` and `shown`."""
        s = scale
        self._count = len(plugins)
        self.first = min(self.first, max(len(plugins) - LIST_ROWS, 0))
        names = [p.name for p in plugins]
        if self.chosen not in names:
            self.chosen = names[0] if names else None
        elif self._show_chosen and not self.first <= names.index(self.chosen) < self.first + LIST_ROWS:
            self.first = min(names.index(self.chosen), max(len(plugins) - LIST_ROWS, 0))
        self._show_chosen = False
        chosen = next((p for p in plugins if p.name == self.chosen), None)
        found: list[Shape] = []

        def y(row: float) -> float:
            return top + row * ROW * s

        def text(row: float, words: str, colour: str = "#ffffff", x: float = PAD) -> None:
            found.append(Text(left + x * s, y(row) + (ROW - LETTERS) / 2 * s - s, words, colour, LETTERS * s))

        def buttons(row: float, *given: tuple[str, Callable[[], object], float]) -> None:
            x = PAD
            for words, action, width in given:
                found.append(Button(left + x * s, y(row) + s, width * s, (ROW - 2) * s, words, action, LETTERS * s))
                x += width + 4

        found.append(Button(left, top, (WIDTH - ROW) * s, ROW * s, TITLE, _nothing, LETTERS * s, controls.drag))
        found.append(Button(left + (WIDTH - ROW) * s, top, ROW * s, ROW * s, "✕", self.close, LETTERS * s))
        text(1, "Plugins", LABEL)
        scrolling = len(plugins) > LIST_ROWS
        row_width = WIDTH - 2 * PAD - (ROW if scrolling else 0)
        if not plugins:
            text(2, NO_PLUGINS)
        for number, plugin in enumerate(plugins[self.first:self.first + LIST_ROWS]):
            title = ("▸ " if plugin is chosen else "") + plugin.title
            room = int((row_width - 2 * PAD) / (LETTER * LETTERS)) - len(title) - 2
            found.append(Button(left + PAD * s, y(2 + number) + s, row_width * s, (ROW - 2) * s, title, lambda p=plugin.name: self.choose(p),
                                LETTERS * s, detail=state(plugin, room)))
        if scrolling:
            at = left + (WIDTH - PAD - ROW + 2) * s
            found.append(Button(at, y(2) + s, (ROW - 2) * s, (ROW - 2) * s, "▴", lambda: self.scroll(-1), LETTERS * s))
            found.append(Button(at, y(1 + LIST_ROWS) + s, (ROW - 2) * s, (ROW - 2) * s, "▾", lambda: self.scroll(1), LETTERS * s))
        problem_row = 2 + LIST_ROWS
        if chosen is not None:
            for number, line in enumerate(wrap(f"{chosen.title}: {chosen.problem}" if chosen.problem else "", PROBLEM_ROWS)):
                text(problem_row + number, line, RED)
            name, shown = chosen.name, getattr(chosen, "shown", True)
            buttons(problem_row + PROBLEM_ROWS,
                    ("Configure", lambda: controls.open("configure", name), _wide("Configure")),
                    ("Stop" if chosen.on else "Start", lambda: controls.setting(name, "started", not chosen.on), _wide("Start", "Stop")),
                    ("Hide" if shown else "Show", lambda: controls.setting(name, "shown", not shown), _wide("Hide", "Show")))
            buttons(problem_row + PROBLEM_ROWS + 1,
                    ("Open logs", lambda: controls.open("logs", name), _wide("Open logs")),
                    ("Report issue", lambda: controls.open("report", name), _wide("Report issue")))
        line_y = y(problem_row + PROBLEM_ROWS + 2) + SEPARATOR / 2 * s
        found.append(Line(left + PAD * s, line_y, left + (WIDTH - PAD) * s, line_y, BORDER))
        row = problem_row + PROBLEM_ROWS + 2 + SEPARATOR / ROW
        text(row, "LeafPeek", LABEL)
        if controls.page:  # at the right end of a line that is otherwise free, so that no other button has another place without it
            wide = _wide("Open web UI")
            found.append(Button(left + (WIDTH - PAD - wide) * s, y(row) + s, wide * s, (ROW - 2) * s, "Open web UI", lambda: controls.open("page", "core"),
                                LETTERS * s))
        text(row + 1, "Text size")
        found.append(Button(left + 84 * s, y(row + 1) + s, 24 * s, (ROW - 2) * s, "−", lambda: controls.resize(1 / 1.15), LETTERS * s))
        text(row + 1, f"{round(controls.text_size * 100)}%", x=114)
        found.append(Button(left + 154 * s, y(row + 1) + s, 24 * s, (ROW - 2) * s, "+", lambda: controls.resize(1.15), LETTERS * s))
        row += 2
        if controls.capture:
            buttons(row, (controls.capture_text, controls.press_capture, _wide("Capture", "Cancel capture")),
                    ("▾", lambda: controls.set_delay(-1), _wide("▾")), (f"{controls.delay} s", lambda: controls.set_delay(None), _wide("30 s")),
                    ("▴", lambda: controls.set_delay(1), _wide("▴")))
            row += 1
        buttons(row, *([("View screenshots", lambda: controls.open("screenshots", "core"), _wide("View screenshots"))] if controls.capture else []),
                ("Configure", lambda: controls.open("configure", "core"), _wide("Configure")),
                ("Open logs", lambda: controls.open("logs", "core"), _wide("Open logs")))
        buttons(row + 1, ("Report issue", lambda: controls.open("report", "core"), _wide("Report issue")),
                ("Hide all drawings", controls.hide_all, _wide("Hide all drawings")))
        buttons(row + 2, (controls.shut_down_text, controls.shut_down, _wide(controls.shut_down_text, "Click again to shut down", "Close overlay")))
        for number, line in enumerate(wrap(controls.notice, NOTICE_ROWS)):
            text(row + 3 + number, line, RED)
        return Dialog(left, top, WIDTH * s, height(controls.capture) * s, found)
