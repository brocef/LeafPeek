"""What the player chose about the overlay, kept in `overlay.json` beside the settings (docs/displays.md, "The overlay's own settings"):
where things stand, which cards are folded, the text size, the wait before a capture, and which plugins and groups of drawings are shown.

Only the overlay reads and writes that file, and it writes no other. The core and the plugins do not know what is in it, but for the
text size, which `Screen` tells the host.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import secrets
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from leafpeek.host.host import SIZES
from leafpeek.plugin import set_aside

log = logging.getLogger("leafpeek")
MOST_DELAY = 30  # seconds the Capture button can wait
MOST_TAKEN_OVER = 1000  # choices for plugins and their groups, above which no more are taken over from views. What the player chooses is always kept
LONGEST_NAME = 200  # letters of a plugin's or a group's name that is taken over
AGAIN = 1.0  # seconds after which a file that could not be written is tried again
KNOWN = ("text_size", "capture_delay", "shown", "groups")  # what this version keeps under `settings`
Places = dict[str, dict[str, tuple[float, float]]]


def _size(value: Any) -> float | None:
    """A text size that may be used, or None."""
    return float(value) if type(value) in (int, float) and SIZES[0] <= value <= SIZES[1] else None  # not True, which Python counts as 1


def _delay(value: Any) -> int | None:
    return value if type(value) is int and 0 <= value <= MOST_DELAY else None


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


class OverlaySettings:
    """`text_size` and `delay` are None, and a plugin or group is missing, until the player chose or an earlier choice was taken over."""

    def __init__(self, file: Path | None, tell: Callable[[str], object]) -> None:
        """`tell` shows a problem with the file on the overlay for a while. Without a `file` nothing is kept."""
        self._file, self._tell = file, tell
        self.places: Places = {}  # of what was dragged, for each size of the picture, in pixels of the game's interface
        self.folded: set[str] = set()  # the plugins whose cards are folded, for every size of the picture
        self.text_size: float | None = None
        self.delay: int | None = None
        self.shown: dict[str, bool] = {}  # by plugin; also those that are not there now
        self.groups: dict[str, dict[str, bool]] = {}  # by plugin, then by group
        self._unknown: dict[str, Any] = {}  # what a later LeafPeek kept under `settings`, saved again as it was
        self._before: Mapping[str, Any] = {}  # what an older LeafPeek kept at the top of the file, until the first view
        self._writes = True  # False when the file could not be opened, or was damaged and could not be moved aside, so it must not be written over
        self._failed: float | None = None  # when the file could last not be written
        self._told = False  # whether the player was told so since it could last be written
        self._mark = secrets.token_hex(4)  # in the temporary file's name, so that two overlays on one folder never write the same one
        self._read()

    # the file

    def _read(self) -> None:
        """Only a missing file means that nothing was chosen yet. A file that cannot be opened is left alone and not written this run, and
        a damaged one is set aside, so that the player's choices are never written over; either is logged and shown. A wrong value
        under `folded` or `settings` costs only itself, with one log line."""
        if self._file is None:
            return
        try:
            data = self._file.read_bytes()
        except FileNotFoundError:
            return
        except OSError as error:  # there, but it cannot be opened (no permission, say): what it holds is not known
            self._writes = False
            return self._warn(f"{self._file.name} could not be opened ({error.strerror or error}); the overlay's places and settings are not saved this run")
        try:
            saved = json.loads(data.decode("utf-8"))
            self.places = {size: {group: (float(x), float(y)) for group, (x, y) in groups.items()} for size, groups in saved["places"].items()}
        # damaged: not UTF-8 or not JSON, or not the shape this writes (no "places", a place that is not two numbers), a place too
        # large for a float (OverflowError), or nesting too deep for Python's JSON reader (RecursionError)
        except (ValueError, TypeError, AttributeError, KeyError, OverflowError, RecursionError):
            pass
        else:
            return self._take(saved)
        try:
            moved = set_aside(self._file)
        except OSError as error:
            self._writes = False
            return self._warn(f"{self._file.name} could not be read or moved aside ({error.strerror or error}); the overlay's places and settings are not saved this run")
        self._warn(f"{self._file.name} could not be read; it is kept as {moved.name} and a new one is begun")

    def _take(self, saved: Mapping[str, Any]) -> None:
        folded = saved.get("folded", [])
        if isinstance(folded, list) and all(isinstance(name, str) for name in folded):
            self.folded = set(folded)  # names of plugins not loaded are kept: one turned off and on again keeps its fold
        else:
            self._wrong("folded", "a list of names")
        self._before = {name: saved[name] for name in ("text_size", "capture_delay") if name in saved}
        settings = saved.get("settings", {})
        if not isinstance(settings, dict):
            return self._wrong("settings", "a list of names and values")
        self._unknown = {name: value for name, value in settings.items() if name not in KNOWN}
        if "text_size" in settings and (size := _size(settings["text_size"])) is None:
            self._wrong("text_size", f"a number from {SIZES[0]} to {SIZES[1]}")
        elif "text_size" in settings:
            self.text_size = size
        if "capture_delay" in settings and (delay := _delay(settings["capture_delay"])) is None:
            self._wrong("capture_delay", f"a whole number from 0 to {MOST_DELAY}")
        elif "capture_delay" in settings:
            self.delay = delay
        self.shown = self._switches("shown", settings.get("shown", {}))
        groups = settings.get("groups", {})
        if not isinstance(groups, dict):
            return self._wrong("groups", "a list of plugins")
        self.groups = {plugin: found for plugin, chosen in groups.items() if (found := self._switches(f"groups of {plugin}", chosen))}

    def _switches(self, what: str, given: Any) -> dict[str, bool]:
        if not isinstance(given, dict):
            self._wrong(what, "a list of names, each true or false")
            return {}
        for name, value in given.items():
            if type(value) is not bool:
                self._wrong(f"{what}: {name}", "true or false")
        return {name: value for name, value in given.items() if type(value) is bool}

    def _wrong(self, what: str, wanted: str) -> None:
        assert self._file is not None
        log.warning("%s: %s is not %s, so it is not used; the rest is", self._file.name, what[:100], wanted)

    def _warn(self, text: str) -> None:
        assert self._file is not None
        log.warning("%s (in %s)", text, self._file.parent)
        self._tell(text)

    def save(self, now: float) -> None:
        """Through a temporary file that then replaces the old one, so that a crash never leaves half a file. One that could not be
        written is tried again by `keep_trying`; that is logged once, and told once, until the file can be written again."""
        if self._file is None or not self._writes:  # never over a file that could not be read and was not moved aside
            return
        settings = dict(zip(KNOWN, (self.text_size, self.delay, self.shown, self.groups), strict=True))
        text = json.dumps({"places": {size: groups for size, groups in self.places.items() if groups}, "folded": sorted(self.folded),
                           "settings": {**self._unknown, **{name: value for name, value in settings.items() if value not in (None, {})}}})
        temporary = self._file.with_name(f".{self._file.name}.{self._mark}.tmp")
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(text, encoding="utf-8")
            os.replace(temporary, self._file)
        except OSError as error:
            if self._failed is None:  # on Windows another program may hold the file open for a moment, so the player is told only when it fails again
                log.warning("the overlay's places and settings could not be saved: %s", error)
            elif not self._told:
                self._told = True
                self._tell(f"{self._file.name} could not be saved ({error.strerror or error}); what you choose on the overlay holds until it ends")
            self._failed = now
            with contextlib.suppress(OSError):
                temporary.unlink(missing_ok=True)
        else:
            self._failed, self._told = None, False

    def keep_trying(self, now: float) -> None:
        """At each drawing: writes the file again a second after it could not be written."""
        if self._failed is not None and now - self._failed >= AGAIN:
            self.save(now)

    # earlier choices

    def take_over(self, view: Mapping[str, Any]) -> bool:
        """Takes over what was chosen before the overlay kept its own settings, where it has no choice of its own: the view's `earlier`, which
        the host reads from the settings files; from an older host, the settings themselves; and for the text size and the delay, where
        the host has none, what an older LeafPeek kept in this file. Only for plugins that the view lists. Says whether anything was."""
        listed = {name for p in view["plugins"] if isinstance(name := p["name"], str) and len(name) <= LONGEST_NAME}
        offered = view.get("earlier")
        if isinstance(offered, Mapping):
            core, plugins = _mapping(offered.get("core")), {name: _mapping(given) for name, given in offered.items() if name != "core"}
        else:
            core, plugins = _mapping(view.get("settings")), {p["name"]: {"shown": p.get("shown")} for p in view["plugins"]}
        before, self._before = self._before, {}
        taken = False
        for given in (core, before):
            if self.text_size is None and (size := _size(given.get("text_size"))) is not None:
                self.text_size, taken = size, True
            if self.delay is None and (delay := _delay(given.get("capture_delay"))) is not None:
                self.delay, taken = delay, True
        room = MOST_TAKEN_OVER - len(self.shown) - sum(len(chosen) for chosen in self.groups.values())
        for plugin, given in plugins.items():
            if plugin not in listed:
                continue
            for name, value in given.items():
                if room <= 0:
                    return taken
                if type(value) is not bool or len(name) > LONGEST_NAME:
                    continue
                if name == "shown" and plugin not in self.shown:
                    self.shown[plugin], taken, room = value, True, room - 1
                elif name.startswith("show_") and (group := name.removeprefix("show_")) not in self.groups.get(plugin, {}):
                    self.groups.setdefault(plugin, {})[group], taken, room = value, True, room - 1
        return taken

    # the choices

    def is_shown(self, plugin: str) -> bool:
        return self.shown.get(plugin, True)

    def resized(self, factor: float) -> float:
        """The text size times `factor`, within its limits, rounded as a player would write it."""
        return round(min(max((self.text_size or 1.0) * factor, SIZES[0]), SIZES[1]), 4)
