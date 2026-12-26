"""Settings of the core and of each plugin: what each declares, checking values, and one file per owner that the player can
change while LeafPeek runs (the spec of the configuration item; docs/plugins.md, "Settings").

Nothing here knows about the host. The host makes one `File` for the core and one for each plugin, and asks each, once a
second, what changed.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
import time
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from leafpeek import held
from leafpeek.plugin import _move  # the host's own use of the move set_aside makes; not offered to plugins

TYPES = ("boolean", "integer", "number", "text")
KEYS = {"type", "default", "description", "minimum", "maximum", "restart", "local"}
NAME = re.compile(r"[a-z][a-z0-9_]*")
LONGEST_NAME, LONGEST_DESCRIPTION = 40, 200  # letters
MOST_GROUPS, LONGEST_GROUP = 8, 120  # groups of a plugin, which is what the overlay's settings window has room for, and letters of a group's description
LONGEST_EXCERPT = 100  # letters of a value quoted in a message
# The deepest a settings file's lists and mappings may be nested, its own top mapping counted: far deeper than any file a
# player writes, and well under what PyYAML can write back (about 330), however deep in the stack it is written. A fixed
# limit gives the same answer on every computer and in every thread, which the point where Python gives up does not.
DEEPEST = 100
YAML_WORDS = {"y", "n", "yes", "no", "on", "off", "true", "false", "null"}  # YAML reads these as true, false or nothing
YAML_KEYS = {True: "on, yes or true", False: "off, no or false", None: "null"}  # what such a word arrives as
ADDED = ("started",)  # the core gives every plugin this one
KEPT_BACK = ("shown",)  # was one of them until the overlay kept its own settings; no plugin may have it, as old files still hold the overlay's
CORE_FILE = Path(__file__).with_name("settings.yaml")
PATIENCE = 1.0  # seconds over which replacing a file is tried, while another program holds it open (Windows)
CHECKED = 1.0  # seconds between two looks at a file
HELD = "is open in another program"
JUST_CHANGED = "it was changed by another program just now"
SETTLED = 0.1  # seconds between the two looks at the end, when there is no time for more
HEADER = (
    "# Change a value and save; LeafPeek notices within 3 seconds. A value it cannot use is replaced by its default,",
    "# and LeafPeek says so. LeafPeek writes this file again when a setting is changed from the overlay or the web",
    "# page, so comments of your own are not kept. Delete the file to go back to the defaults.",
)
AUTO = "auto"  # what a file holds for an `automatic` setting that the player did not choose
NOT_DECLARED = "# Not a setting of this version; kept as it was:"
# The plugins that came turned on until 2026-12-24 and are turned off once for whoever has a file from before (`File._turned_off`).
TURNED_OFF_ONCE = ("debugger",)
STARTED_LINE = re.compile(rb"^(started[ \t]*:[ \t]*)[A-Za-z]+", re.MULTILINE)


def written(value: Any) -> str:
    """A value as the player would write it, with text in double quotes."""
    return json.dumps(value, ensure_ascii=False, default=str)


def excerpt(value: Any) -> str:
    """The start of a value as `written` writes it, at most `LONGEST_EXCERPT` letters, with "…" added when there was more:
    for a message that quotes a value read from a file. `str` and `json.dumps` write every copy of a shared list in full,
    and YAML can share lists (`l2: [*l1, *l1]`), so 30 short lines can stand for a billion letters. The writer here hands
    out its text a piece at a time and is stopped once there is enough, so the time taken does not depend on the value's
    written size. A value it cannot write gives what was written before that, with "…": one that holds itself (ValueError),
    a mapping named by something JSON cannot name an entry with, such as a date (TypeError), or one nested too deep."""
    pieces, length, whole = [], 0, True
    try:
        for piece in json.JSONEncoder(ensure_ascii=False, default=str).iterencode(value):
            pieces.append(piece)
            length += len(piece)
            if length > LONGEST_EXCERPT:
                whole = False
                break
    except (ValueError, TypeError, RecursionError):
        whole = False
    text = "".join(pieces)
    return text if whole else text[:LONGEST_EXCERPT] + "…"


def _number(value: Any) -> str:
    return str(int(value)) if isinstance(value, float) and value.is_integer() and abs(value) < 1e15 else str(value)


def _float(value: int | float) -> float | None:
    """The value as a finite float, or None. A whole number may be too large for a float (one with 400 digits, say), and
    turning it into one then fails with OverflowError, which is not a ValueError; infinity and "not a number" give None too."""
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) else None


def _too_long(value: Any) -> bool:
    """Whether the value holds, anywhere inside it, a whole number with more digits than Python will write out (4300, its
    limit on turning a whole number into text). PyYAML reads a whole number written in hexadecimal, binary, octal or base 60
    without that limit, so such a number can arrive; `str`, `json.dumps` and PyYAML's writer then all fail on it. Containers
    are walked without recursion. A dictionary, list or set is walked only once, since YAML can make a list that holds
    itself; each is remembered by its id, and kept in `seen` so that no other object can be given the same id during the
    walk. A dictionary's names and values go straight into the walk: a `(name, value)` pair from `.items()` is a new object
    that is thrown away at once, so its id is soon given to the next pair, and remembering it would skip that pair."""
    waiting, seen = [value], {}
    while waiting:
        item = waiting.pop()
        if type(item) is int:
            try:
                str(item)
            except ValueError:
                return True
        elif isinstance(item, (dict, list, set)):
            if id(item) not in seen:
                seen[id(item)] = item
                waiting.extend([*item.keys(), *item.values()] if isinstance(item, dict) else item)
        elif isinstance(item, (tuple, frozenset)):  # cannot hold itself except through one of the three above
            waiting.extend(item)
    return False


_CONTAINERS = (dict, list, set, tuple, frozenset)
_END = object()  # the end of a container's children


def _children(container: Any) -> Iterable[Any]:
    """What a container holds: a dictionary's names and its values, each as it is (never a `(name, value)` pair)."""
    return [*container.keys(), *container.values()] if isinstance(container, dict) else container


def _shape(value: Any) -> str | None:
    """Why the value cannot be kept, or None: it holds lists or mappings nested more than `DEEPEST` deep, or one that holds
    itself (YAML can make both with aliases, from a short file). A container is 1 deeper than the deepest thing it holds,
    and anything else is 0 deep, so an empty list is 1 deep.

    The walk does not call itself, so that a value 60,000 deep does not stop Python: it keeps a stack of the containers on
    the way down, each with what it has still to look at. Each container it has finished is remembered by its id, with its
    depth, and is never walked again, so a value made of the same lists over and over (`l2: [*l1, *l1]`) is walked once per
    list, not once per way through it. The container itself is kept with its depth, so that no other object can be given its
    id during the walk; the containers on the way down are kept by the stack. Only containers found in the value are
    remembered, never a list or pair made during the walk, whose id would soon be given to another. A container met again
    while it is still on the way down holds itself."""
    if not isinstance(value, _CONTAINERS):
        return None
    too_deep = f"lists or mappings nested more than {DEEPEST} deep"
    finished: dict[int, tuple[Any, int]] = {}
    walking = {id(value)}
    stack: list[list[Any]] = [[value, iter(_children(value)), 0]]  # a container, what it holds, and the deepest of that so far
    while stack:
        frame = stack[-1]
        child = next(frame[1], _END)
        if child is _END:
            stack.pop()
            walking.discard(id(frame[0]))
            depth = frame[2] + 1
            finished[id(frame[0])] = (frame[0], depth)
            if stack:
                stack[-1][2] = max(stack[-1][2], depth)
            continue
        if not isinstance(child, _CONTAINERS):
            continue
        if id(child) in walking:
            return "a list or mapping that holds itself"
        if id(child) in finished:
            depth = finished[id(child)][1]
            if len(stack) + depth > DEEPEST:  # the containers on the way down, and this one's own depth below them
                return too_deep
            frame[2] = max(frame[2], depth)
            continue
        if len(stack) >= DEEPEST:  # this child would be one deeper than the limit
            return too_deep
        walking.add(id(child))
        stack.append([child, iter(_children(child)), 0])
    return None


def _digits() -> str:
    return f"a whole number of more than {sys.get_int_max_str_digits()} digits"


@dataclass(frozen=True)
class Setting:
    name: str
    type: str
    default: Any
    description: str
    minimum: float | None = None
    maximum: float | None = None
    restart: bool = False  # it applies when LeafPeek next starts; the core's settings only
    local: bool = False  # it means something only on the player's own computer, so a server leaves it out
    # The default is this host's own and another host's may differ, so the file says `auto` until the player chooses. The host sets it.
    automatic: bool = False

    def fit(self, value: Any) -> tuple[bool, Any]:
        """Whether the value may be used, and the value to use: a whole `number` such as 2 becomes 2.0."""
        if self.type == "boolean":
            return (True, value) if type(value) is bool else (False, None)
        if self.type == "text":
            return (True, value) if isinstance(value, str) else (False, None)
        if self.type == "integer":
            if type(value) is not int:  # not True, which Python counts as 1, and not 7.0
                return False, None
        elif type(value) not in (int, float) or (number := _float(value)) is None:
            return False, None
        else:
            value = number
        if self.minimum is not None and value < self.minimum or self.maximum is not None and value > self.maximum:
            return False, None
        return True, value

    def allowed(self) -> str:
        """What it takes, in words: "a whole number from 1 to 30"."""
        if self.type in ("boolean", "text"):
            return "true or false" if self.type == "boolean" else "text"
        kind = "a whole number" if self.type == "integer" else "a number"
        low, high = self.minimum, self.maximum
        if low is not None and high is not None:
            return f"{kind} from {_number(low)} to {_number(high)}"
        if low is not None:
            return f"{kind} of at least {_number(low)}"
        return kind if high is None else f"{kind} of at most {_number(high)}"

    def comment(self) -> str:
        """The line above it in its file."""
        default = AUTO if self.automatic else "empty" if self.default == "" else written(self.default)
        later = "; applies when LeafPeek next starts" if self.restart else ""
        return f"# {self.description} ({self.in_file()}; default: {default}{later})"

    def in_file(self) -> str:
        """What its file takes, in words. A display sends a value, never `auto`."""
        return f"{self.allowed()}, or {AUTO}" if self.automatic else self.allowed()


def declaration(setting: Setting) -> dict[str, Any]:
    """A setting's declaration as a display reads it in the view, so that it can build a form. `local` is left out: a host
    shows only the settings it takes. A limit the declaration does not have is None."""
    return {"name": setting.name, "type": setting.type, "default": setting.default, "description": setting.description,
            "minimum": setting.minimum, "maximum": setting.maximum, "restart": setting.restart}


def problem(label: str, setting: Setting, value: Any) -> str:
    """Why a value is not used, as the player is told: `settings/core.yaml: log_files_kept must be a whole number from 0 to 20,
    not 99; using 3`."""
    text = f"{label}: {setting.name} must be {setting.in_file()}, not {excerpt(value)}; using {excerpt(setting.default)}"
    if setting.type == "text" and not isinstance(value, str):  # YAML read it as something else: `no`, `1e3`, a date
        text += " (put it in quotes to make it text)"
    return text


def _named(name: Any) -> str:
    if not isinstance(name, str) or name.lower() in YAML_WORDS:
        raise ValueError("its name is a word that YAML reads as true, false or nothing")
    if not NAME.fullmatch(name) or len(name) > LONGEST_NAME:
        raise ValueError(f"a name has lowercase letters, digits and _, starts with a letter, and has at most {LONGEST_NAME} letters")
    return name


def _described(entry: Mapping[Any, Any], longest: int) -> str:
    description = entry.get("description")
    if not isinstance(description, str) or not description.strip():
        raise ValueError("it has no description")
    if "\n" in description.strip():
        raise ValueError("its description must be one line")
    if len(description.strip()) > longest:
        raise ValueError(f"its description has more than {longest} letters")
    return description.strip()


def _declaration(name: Any, entry: Any, core: bool) -> Setting:
    if name in ADDED:
        raise ValueError(f"the core gives every plugin a setting called {name}")
    if name in KEPT_BACK:
        raise ValueError(f"no plugin can have a setting called {name}: whether its drawings are shown is chosen on each display")
    _named(name)
    if not isinstance(entry, Mapping):
        raise ValueError("its declaration is not a list of names and values")
    if _too_long(dict(entry)):  # before anything below writes a part of it into a message, or a comment writes a limit
        raise ValueError(f"it holds {_digits()}")
    if reason := _shape(dict(entry)):  # the same: `json.dumps` can write neither (the declaration itself counts as one level)
        raise ValueError(f"it holds {reason}")
    if unknown := sorted(map(str, set(entry) - KEYS)):
        raise ValueError(f"no setting has {', '.join(unknown)}")
    kind = entry.get("type")
    if kind not in TYPES:
        raise ValueError(f"its type must be one of {', '.join(TYPES)}, not {excerpt(kind)}")
    if "default" not in entry:
        raise ValueError("it has no default")
    description = _described(entry, LONGEST_DESCRIPTION)
    limits = {}
    for limit in ("minimum", "maximum"):
        if limit in entry:
            value = entry[limit]
            if kind not in ("integer", "number"):
                raise ValueError(f"only a whole number or a number has a {limit}")
            if kind == "integer" and type(value) is not int:  # no float is made: any whole number may be a limit
                raise ValueError(f"its {limit} must be a whole number")
            if kind == "number" and (type(value) not in (int, float) or _float(value) is None):
                raise ValueError(f"its {limit} must be a number")
            limits[limit] = value
    if "minimum" in limits and "maximum" in limits and limits["minimum"] > limits["maximum"]:
        raise ValueError("its minimum is above its maximum")
    marks = {}
    for mark in ("restart", "local"):
        if type(entry.get(mark, False)) is not bool:
            raise ValueError(f"its {mark} must be true or false")
        marks[mark] = entry.get(mark, False)
    if marks["restart"] and not core:
        raise ValueError("only the core's settings may have restart: a plugin is given every change at once")
    setting = Setting(name, kind, None, description, limits.get("minimum"), limits.get("maximum"), **marks)
    fits, default = setting.fit(entry["default"])
    if not fits:
        raise ValueError(f"its default {excerpt(entry['default'])} is not {setting.allowed()}")
    return replace(setting, default=default)


def declarations(block: Any, owner: str, core: bool = False) -> tuple[list[Setting], list[str]]:
    """The settings an owner declares, in the order declared, and why any were left out (naming the owner and the setting)."""
    if not block:
        return [], []
    if not isinstance(block, Mapping):
        return [], [f"{owner}: its settings are left out: they are not a list of names, each with its declaration"]
    found, problems = [], []
    for name, entry in block.items():
        if _too_long(name):  # the message below would have to write the name
            problems.append(f"{owner}: a setting is left out: its name is {_digits()}")
            continue
        try:
            found.append(_declaration(name, entry, core))
        except (ValueError, TypeError) as error:  # TypeError: parts Python cannot compare or write, such as dates as names
            problems.append(f"{owner}: the setting {YAML_KEYS.get(name, name) if not isinstance(name, str) else name} is left out: {error}")
    return found, problems


@dataclass(frozen=True)
class Group:
    """Drawings of a plugin that a display can hide together (docs/plugins.md, "Groups of drawings"). `shown`: whether a display that was not
    told otherwise shows them."""

    name: str
    description: str
    shown: bool = True


def groups(block: Any, owner: str) -> tuple[tuple[Group, ...], tuple[str, ...]]:
    """The groups that a plugin's `groups:` declares, in the order declared, and why any were left out, as `declarations` does for settings."""
    if not block:
        return (), ()
    if not isinstance(block, Mapping):
        return (), (f"{owner}: its groups are left out: they are not a list of names, each with its declaration",)
    found, problems = [], []
    for name, entry in block.items():
        if _too_long(name):
            problems.append(f"{owner}: a group is left out: its name is {_digits()}")
            continue
        try:
            _named(name)
            if not isinstance(entry, Mapping):
                raise ValueError("its declaration is not a list of names and values")
            if set(entry) - {"description", "shown"}:
                raise ValueError("a group has only a description and shown")
            description = _described(entry, LONGEST_GROUP)
            if type(entry.get("shown", True)) is not bool:
                raise ValueError("its shown must be true or false")
            if len(found) == MOST_GROUPS:
                raise ValueError(f"a plugin has at most {MOST_GROUPS}")
            found.append(Group(name, description, entry.get("shown", True)))
        except (ValueError, TypeError) as error:
            problems.append(f"{owner}: the group {YAML_KEYS.get(name, name) if not isinstance(name, str) else name} is left out: {error}")
    return tuple(found), tuple(problems)


def core_declarations() -> tuple[list[Setting], list[str]]:
    return declarations(yaml.safe_load(CORE_FILE.read_text(encoding="utf-8")), "core", core=True)


def core_setting(name: str) -> Setting:
    """One of the core's declared settings, so that its limits are written in settings.yaml only."""
    return next(s for s in core_declarations()[0] if s.name == name)


def for_plugin(on: bool, declared: Iterable[Setting]) -> list[Setting]:
    """A plugin's settings, after the one every plugin has. `on` is its manifest's."""
    return [Setting("started", "boolean", on, "Whether LeafPeek starts this plugin."), *declared]


def _short(value: Any, setting: Setting | None = None) -> Any:
    """A number LeafPeek worked out, as the player would write it: 0.7934999999999999 becomes 0.7935, but 0.004 stays 0.004.
    Twelve significant digits keep any number a player or a declaration would write. When the short form would fail the
    setting's own checks (a minimum of 0.1 + 0.2, say), the number is written in full."""
    if not isinstance(value, float) or not math.isfinite(value) or value.is_integer():
        return value
    short = float(f"{value:.12g}")
    return short if setting is None or setting.fit(short)[0] else value


def _line(name: Any, value: Any, setting: Setting | None = None, shorten: bool = False) -> str:
    """One `name: value` line. The value is shortened only when `shorten` says so; otherwise it is written as it is."""
    if shorten:
        value = _short(value, setting)
    return yaml.safe_dump({name: value}, allow_unicode=True, default_flow_style=False, sort_keys=False, width=1_000_000).rstrip("\n")


def render(title: str, settings: list[Setting], values: Mapping[str, Any], extras: Mapping[Any, Any], shorten: Collection[str] = ()) -> str:
    """The whole file: a comment above each setting, and names that are not declared kept at the end. Only the numbers of the
    settings named in `shorten` are shortened; every other value, and every name that is not declared, is written exactly as
    it was read."""
    lines = [f"# Settings of {title}. LeafPeek made this file with the defaults.", *HEADER]
    for number, setting in enumerate(settings):
        if number == 0 or settings[number - 1].name in ADDED and setting.name not in ADDED:
            lines.append("")
        lines += [setting.comment(), _line(setting.name, values[setting.name], setting, setting.name in shorten)]
    if extras:
        lines += ["", NOT_DECLARED]
        # One call for all of them: each call numbers the anchors of lists shared within it from &id001 again, so names
        # written one call each could be given the same anchor twice, and the file could not be read back.
        try:
            lines.append(yaml.safe_dump(dict(extras), allow_unicode=True, default_flow_style=False, sort_keys=False,
                                        width=1_000_000).rstrip("\n"))
        except yaml.YAMLError:  # nothing that safe_load gave can fail, but a file must still be written
            for name, value in extras.items():
                try:
                    lines.append(_line(name, value))
                except yaml.YAMLError:
                    continue
    return "\n".join(lines) + "\n"


def parse(data: bytes) -> tuple[dict | None, str]:
    """A file's names and values, or None and why it cannot be read. Notepad's mark at the start and either line end are read."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, "it is not UTF-8 text"
    try:
        found = yaml.safe_load(text)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        where = f" on line {mark.line + 1}" if mark is not None else ""
        return None, f"it is not YAML{where} ({getattr(error, 'problem', None) or error})"
    # PyYAML builds dates and whole numbers with Python calls that raise ValueError, which is not a YAMLError: an impossible
    # date such as 2024-02-30, or a whole number of more than 4300 digits written in decimal. That last is given the same
    # plain words as the same number written another way, below, rather than Python's own.
    except ValueError as error:
        return None, f"it has a value that cannot be read ({_digits() if 'integer string conversion' in str(error) else error})"
    # PyYAML reads by calling itself once or more for each level of nesting, so lists nested a few hundred deep stop it.
    except RecursionError:
        return None, f"it has a value that cannot be read (lists or mappings nested more than {DEEPEST} deep)"
    if _too_long(found):  # a whole number PyYAML read past Python's limit (hexadecimal, say): nothing could write it back
        return None, f"it has a value that cannot be read ({_digits()})"
    if reason := _shape(found):  # read, but too deep for PyYAML to write back, or holding itself, which `json.dumps` cannot write
        return None, f"it has a value that cannot be read ({reason})"
    if found is None:
        return {}, ""
    if not isinstance(found, dict):
        return None, "it is not a list of names and values"
    return found, ""


def read_values(path: Path) -> dict:
    """A file's names and values without any checks or reports, or nothing when it is missing, damaged or not allowed to be read. `StillHeld` when
    another program keeps it open: what the player chose is then not known, and going on without it could keep their data in another folder."""
    try:
        data = held.read(path)
        if data == b"":  # a program that saves empties the file first
            time.sleep(SETTLED)
            data = held.read(path)
        found, _ = parse(data)
    except held.StillHeld as error:
        raise held.StillHeld(path, "your settings, such as where your data is kept") from error
    except OSError:
        return {}
    return found or {}


_NOTHING = object()  # no change waiting to be taken in


class File:
    """One owner's settings file. `values` always holds a valid value for every setting, and `unsaved` names those that could not be
    written: the file did not hold them after the last write, which failed. Each change is answered with the values that changed
    and the problems to report.

    While another program holds the file open (leafpeek/held.py), it is neither moved nor written, since what it holds is not known. A change from a
    display that cannot be written, for this or any other reason, holds meanwhile and is named in `unsaved`. `check` tries again each second, and
    `finish` at the end."""

    def __init__(self, path: Path, label: str, title: str, settings: Iterable[Setting],
                 replace: Callable[[Path, Path], object] = os.replace, sleep: Callable[[float], object] = time.sleep,
                 *, turned_off_once: bool = False) -> None:
        """`label` names the file to the player (`settings/core.yaml`). `turned_off_once` is for a plugin of `TURNED_OFF_ONCE`."""
        self.path, self.label, self.title = Path(path), label, title
        self.settings = list(settings)
        self.by_name = {s.name: s for s in self.settings}
        self.values: dict[str, Any] = {s.name: s.default for s in self.settings}
        self.unsaved: frozenset[str] = frozenset()  # replaced whole, so that any thread may read it
        self._automatic = self._every_automatic()  # the settings whose value is this host's own, as nobody chose one
        self._extras: dict[Any, Any] = {}
        self._worked_out: set[str] = set()  # settings whose value came from a display, so is shortened when written
        self._known: bytes | None = None  # what was last taken in or written; None while there is no file
        self._seen: Any = _NOTHING  # what the last look found, when that differs from `_known`
        self._broken = False  # whether the file holds what cannot be read, and must be kept as a copy before it is written
        self.held_back = False  # whether another program has held the file since the start, so that it was never read
        self._waiting: dict[str, Any] = {}  # changes from a display that are not written yet
        self._why = ""  # what keeps them from being written, to go on after the file's name
        self._checked = -math.inf
        self._replace, self._sleep = replace, sleep
        self._turned_off_once = turned_off_once and not self.by_name["started"].default  # with a manifest that has it on at first, `default: true` is no sign of an old file

    @property
    def undeclared(self) -> Mapping[Any, Any]:
        """What the file holds under names that are no setting of this version."""
        return self._extras

    @property
    def waits(self) -> bool:
        """Whether a change from a display is not written yet."""
        return bool(self._waiting)

    def open(self, tries: int = held.TRIES, sleep: Callable[[float], object] | None = None) -> list[str]:
        """At start: makes a missing file, or reads it and adds what it lacks. When another program holds the file, `held_back` is true: the defaults
        hold until it can be read, and a plugin is off, since the player may have turned it off. `sleep` is for the pauses here, if not the file's own."""
        try:
            data, error = self._read(tries, sleep)
            if data == b"":  # a program that saves empties the file first
                (sleep or self._sleep)(SETTLED)
                data, error = self._read(tries, sleep)
        except held.StillHeld:
            self.held_back, stays = True, ""
            if "started" in self.values:
                self.values["started"], stays = False, f", and {self.title} stays off"
            self._why = HELD
            return [f"{self.label} {HELD}; until LeafPeek can read it, the defaults are used{stays}"]
        return self._open(data, error)

    def _open(self, data: bytes | None, error: str = "") -> list[str]:
        """Uses what the file holds at the start, or once it is free. Nothing is written while changes wait: `_catch_up` writes once for all, with
        one try, and until then nothing may look saved."""
        self.held_back = False
        self.values, self._automatic, self._worked_out = {s.name: s.default for s in self.settings}, self._every_automatic(), set()
        if error:
            return [f"{self.label} cannot be read ({error}); using the defaults"]
        if data is None:
            return [] if self._waiting else self._save()
        self._known = data
        found, why = parse(data)
        if found is None:
            self._broken = True
            return [f"{self.label} cannot be read: {why}; using the defaults"]
        mended = self._turned_off(data) if self._turned_off_once else None
        if mended is not None and found.get("started") is True:
            found = {**found, "started": False}
        problems, missing = self._take(found)
        if self._waiting:
            return problems
        if missing or mended is not None and parse(mended)[0] != found:  # the second: `started` is written in a way that `STARTED_LINE` does not know
            return problems + self._save()
        return problems + (self._write(mended) if mended is not None else [])

    def _turned_off(self, data: bytes) -> bytes | None:
        """A file from before the plugin was off at first, with `started: false` and every other line as it is; None for any other file.
        LeafPeek itself wrote `started: true` at the first start, so the value does not say whether the player chose it. But the comment
        above it names the default of its time. The new comment takes its place, also where the plugin was off already, so that the file is
        never taken for an old one again: whoever turns the plugin on afterwards, by a button or in the file, keeps it on."""
        renewed = self._new_comment(data)
        return STARTED_LINE.sub(rb"\1false", renewed) if renewed != data else None

    def _new_comment(self, data: bytes) -> bytes:
        """The file with the comment above `started` that names today's default."""
        old, new = (replace(self.by_name["started"], default=default).comment().encode("utf-8") for default in (True, False))
        return data.replace(old, new)

    def check(self, now: float) -> tuple[dict[str, Any], list[str]]:
        """While running, at most once a second: takes in a change once the file is the same at two looks in a row, so that an
        editor's half-written save is never read."""
        if now - self._checked < CHECKED:
            return {}, []
        self._checked = now
        try:
            data, error = self._read()
        except held.StillHeld as still:
            data, error = None, str(still)
        if error:
            self._seen = _NOTHING
            return {}, []
        before = dict(self.values)
        if data == self._known and not self.held_back:
            self._seen = _NOTHING
            return {}, self._catch_up(data) if self._waiting else []
        if self._seen is _NOTHING or data != self._seen:
            self._seen = data
            return {}, []
        self._seen = _NOTHING
        if self.held_back or self._waiting:
            problems = self._catch_up(data)
        elif data is None:  # deleted: back to the defaults, but a plugin stays started or not as the player chose
            self.values = {s.name: s.default for s in self.settings} | ({"started": before["started"]} if "started" in before else {})
            self._extras, self._broken, self._worked_out, self._automatic = {}, False, set(), self._every_automatic()
            problems = self._save()
        else:
            self._known = data
            found, why = parse(data)
            if found is None:
                self._broken = True
                return {}, [f"{self.label} cannot be read: {why}; keeping the values it had"]
            self._broken = False
            problems, _ = self._take(found)
            if self._turned_off_once and (renewed := self._new_comment(data)) != data:  # saved out of an editor that still held the old file: `started` is the player's word now
                problems = problems + self._write(renewed)
        return self._changes(before), problems

    def set(self, name: str, value: Any) -> tuple[dict[str, Any], list[str]]:
        """A change from a display, of a value already checked. A change the player made in the file meanwhile is taken in first. Once the file is known
        to be held, a further change is left to `check`, which knows when the file is whole again."""
        before = dict(self.values)
        waits = self.held_back or bool(self._waiting) and self._why == HELD
        self._waiting[name] = value  # first, so that no reading of the file makes it look saved
        if not waits:
            try:
                data, error = self._read(held.TRIES)
                if data == b"" != self._known:  # a program that saves empties the file first
                    waits, self._why = True, "is empty just now"
            except held.StillHeld:
                waits, self._why = True, HELD
        if waits:
            self.unsaved |= {name}
            self._put(name, value)
            return self._changes(before), [f"{self.label} {self._why}, so the change is not saved yet; LeafPeek saves it once it can"]
        problems = ([] if error else self._overruled(data)) + self._refresh(data, error)
        problems += self._put_and_save()
        return self._changes(before), problems

    def _catch_up(self, data: bytes | None, tries: int = 1, sleep: Callable[[float], object] | None = None) -> list[str]:
        """Takes in what the file holds, puts the displays' changes on top and writes them. While they cannot be written they go on waiting,
        and only what is new in the file itself is told: that they are not saved yet was said before."""
        if self.held_back:
            problems = self._open(data)
        else:
            problems = self._overruled(data)
        if self._waiting:
            found = self._refresh(data, "")  # which sets a damaged file aside
            if not self._broken:  # or else it could not be moved, which is tried again
                problems = problems + found
            self._put_and_save(tries, sleep)
        return problems

    def _put_and_save(self, tries: int = 3, sleep: Callable[[float], object] | None = None) -> list[str]:
        for name, value in self._waiting.items():  # after the player's edit, which empties `_worked_out`
            self._put(name, value)
        problems = self._save(tries, sleep)
        if not self.unsaved:
            self._waiting = {}
        return problems

    def _overruled(self, data: bytes | None) -> list[str]:
        """The player is told when a setting was changed both in the file and by a display: the display's value is the one that counts."""
        if data is None or data == self._known:
            return []
        old, new = parse(self._known or b"")[0] or {}, parse(data)[0] or {}
        return [f"{self.label}: {name} was also changed in the file, to {excerpt(new[name])}; {excerpt(value)}, chosen on the page or the overlay, is used"
                for name, value in self._waiting.items() if name in new and new[name] != old.get(name) and new[name] != value]

    def finish(self, sleep: Callable[[float], object] | None = None, settle: Callable[[], object] | None = None) -> list[str]:
        """At the end: writes the changes that still wait, if the file is free now, and says which are not saved, and why. `sleep` is for the pauses
        between tries, and `settle` waits between the two looks, if not the file's own."""
        if not self._waiting:
            return []
        try:
            data, error = self._read(held.TRIES, sleep)
            if error:
                self._why = f"cannot be read ({error})"
            else:
                if settle is None:
                    self._sleep(SETTLED)
                else:
                    settle()
                if self._read() == (data, ""):  # the same at two looks, as in `check`
                    self._catch_up(data, 3, sleep)
                else:
                    self._why = "was just being changed by another program"
        except held.StillHeld:
            self._why = HELD
        return [f"{self.label} {self._why}; not saved: {', '.join(self._waiting)}"] if self._waiting else []

    def _put(self, name: str, value: Any) -> None:
        self.values[name] = value
        self._worked_out.add(name)
        self._automatic.discard(name)

    def _every_automatic(self) -> set[str]:
        return {s.name for s in self.settings if s.automatic}

    def _changes(self, before: Mapping[str, Any]) -> dict[str, Any]:
        return {name: value for name, value in self.values.items() if name not in before or before[name] != value or type(before[name]) is not type(value)}

    def _take(self, found: Mapping[Any, Any]) -> tuple[list[str], bool]:
        """Uses a file's values: the default for one that does not fit or is missing. Says whether any was missing."""
        values, problems, missing, automatic = {}, [], False, self._every_automatic()
        for setting in self.settings:
            if setting.name not in found:
                values[setting.name], missing = setting.default, True
                continue
            if setting.automatic and found[setting.name] == AUTO:
                values[setting.name] = setting.default
                continue
            fits, value = setting.fit(found[setting.name])
            values[setting.name] = value if fits else setting.default
            if fits:
                automatic.discard(setting.name)
            else:
                problems.append(problem(self.label, setting, found[setting.name]))
        self._automatic = automatic
        self.values, self._extras, self._worked_out = values, {k: v for k, v in found.items() if k not in self.by_name}, set()
        self.unsaved = frozenset(self._waiting)  # every other value comes from the file now, or is the default of one it lacks
        return problems, missing

    def _read(self, tries: int = 1, sleep: Callable[[float], object] | None = None) -> tuple[bytes | None, str]:
        """What the file holds, None for a missing one, and why it cannot be read. `StillHeld` when another program has it open."""
        try:
            return held.read(self.path, tries, sleep or self._sleep), ""
        except FileNotFoundError:
            return None, ""
        except held.StillHeld:
            raise
        except OSError as error:
            return None, str(error)

    def _refresh(self, data: bytes | None, error: str) -> list[str]:
        """Before a write: takes in the player's edit, or keeps a file that cannot be read as a copy beside it. A file that is
        there but cannot be opened (no permission to read it, say) counts as damaged too: what it holds is not known, so it is
        never written over. The copy is made by giving the file a new name first, so a file already at that name is never
        replaced, even one made at the same moment."""
        self._seen = _NOTHING
        if error:
            self._broken = True
        elif data is None:
            self._broken = False  # nothing is left to keep a copy of
            return []
        elif data != self._known or self._broken:  # `_broken` may be of an earlier look, which could not read the file at all
            changed, self._known = data != self._known, data
            found, _ = parse(data)
            self._broken = found is None
            if found is not None:
                return self._take(found)[0] if changed else []
        if not self._broken:
            return []
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        number = 1
        while True:
            copy = self.path.with_name(f"{self.path.stem}.broken-{stamp}{'' if number == 1 else f'-{number}'}.yaml")
            number += 1
            if copy.exists():
                continue
            try:
                _move(self.path, copy)  # never replaces a file: a name another program makes meanwhile means the next number
            except FileExistsError:
                continue
            except OSError as error:
                self._why = f"cannot be read, and could not be kept as {copy.name} ({error})"
                return [f"{self.label} {self._why}; it was not written"]
            break
        self._broken = False
        return []

    def _save(self, tries: int = 3, sleep: Callable[[float], object] | None = None) -> list[str]:
        if self._broken:  # nothing the player wrote is thrown away: only _refresh may move it aside
            self.unsaved = frozenset(self.values)
            return []
        values = self.values | dict.fromkeys(self._automatic, AUTO)
        return self._write(render(self.title, self.settings, values, self._extras, shorten=self._worked_out).encode("utf-8"), tries, sleep)

    def _write(self, data: bytes, tries: int = 3, sleep: Callable[[float], object] | None = None) -> list[str]:
        """Through a temporary file that then replaces the old one, so that a crash never leaves half a file. The file is looked at again just before
        each try: what another program has saved since it was last taken in is left there, for `check` to take in."""
        temporary = self.path.with_name(f".{self.path.name}.tmp")
        error: OSError | str | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_bytes(data)
        except OSError as failed:
            error = failed
        else:
            for attempt in range(tries):  # on Windows another program may hold the file open for a moment
                try:
                    there, error = self._read()
                    if error or there not in (self._known, None):
                        error = error or JUST_CHANGED
                        break
                    self._replace(temporary, self.path)
                    self._known, self._seen = data, _NOTHING
                    self.unsaved = frozenset()
                    return []
                except OSError as failed:
                    error = "it " + HELD if isinstance(failed, held.StillHeld) else failed
                    if attempt < tries - 1:
                        (sleep or self._sleep)(PATIENCE / 2)
            try:
                temporary.unlink()
            except OSError:
                pass
        self.unsaved = self._lacking(data)
        self._why = f"could not be saved ({error})"
        holds = ", and LeafPeek tries again" if self._waiting else " until it is read again" if error is JUST_CHANGED else " until LeafPeek ends"
        return [f"{self.label} {self._why}; its values hold{holds}"]

    def _lacking(self, data: bytes) -> frozenset[str]:
        """The settings whose value in `data`, which could not be written, is not the one in the file as it is now."""
        try:
            now = self._read()[0]
        except held.StillHeld:
            now = None
        wanted, there = parse(data)[0] or {}, parse(now or b"")[0] or {}
        return frozenset(name for name, setting in self.by_name.items()
                         if name not in there or not (name in self._automatic and there[name] == AUTO)
                         and setting.fit(there[name]) != (True, wanted.get(name)))
