"""Writing a plugin (docs/plugins.md).

    from leafpeek.plugin import Button, Plugin, Row

    plugin, kills = Plugin(), []

    @plugin.on("exp_received")                 # also listed under `events` in plugin.yaml
    def gained(event):
        kills.append(event.data["amount"])

    @plugin.draw                               # several times a second
    def draw(state):
        recent = kills[-plugin.settings["kills_counted"]:]  # a setting declared in plugin.yaml
        return [Row(f"{len(kills)} kills, {sum(recent)} exp from the last ones"), Row(Button("Reset", kills.clear))]

    plugin.run()

The host starts the plugin as a program of its own. They exchange one JSON object per line, on standard input and output.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import time
import traceback
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from types import MappingProxyType
from typing import Any

from leafpeek.engine.subscriptions import RENAMED  # old event names, warned about until the 1.0 freeze
from leafpeek.host.ui_parts import LONGEST_TEXT
from leafpeek.overlay import Box, Text
from leafpeek.overlay import Line as DrawnLine  # the overlay's own line, which a plugin could yield before UI parts, and still can
from leafpeek.ui_parts import (TONES, Band, Button, Cell, Chart, Chips, Choice, Input, Label, Line, Notice, Outline, Pairs, Part,
                               Progress, Reference, Row, Section, Series, Shape, Stat, Table, TableRow, TimeRange, actions_of, with_card)

__all__ = ["TONES", "Area", "Band", "Box", "Button", "Cell", "Chart", "Chips", "Choice", "Event", "Explains", "Input", "Label", "Line", "Notice",
           "Outline", "Pairs", "Plugin", "Progress", "Reference", "Row", "Section", "Series", "Stat", "State", "Table", "TableRow",
           "Text", "TimeRange", "Unread", "Value", "When", "same_name", "set_aside"]
# The facts by which LeafPeek's own sentences tell one part from another (leafpeek/reasons.yaml), by the reader. A mark sends no others
NAMED = {"descriptions": ("box", "stat", "need"), "player_shop": ("row",)}
SHAPES = {"box": Box, "line": Line, "text": Text, "outline": Outline, "label": Label}
AGAIN_EVERY = 60.0  # seconds between two lines counting the same error again
# Set only while a host loads a plugin's file in its own Python (leafpeek/host/driven.py): `Plugin.run` hands the plugin to it.
_take: Callable[[Plugin], object] | None = None
# The overlay's own shapes that a plugin may yield, as they were before UI parts, by the name the protocol gives each
NAMES = {Box: "box", DrawnLine: "line", Text: "text"}
# The fields those shapes have in the protocol. The core's own shapes have more (a thickness, a dash, a face...), which are not
# part of it: a message holds only these, and a plugin that sets another gets an error rather than a shape drawn otherwise.
FIELDS = {"box": ("x", "y", "width", "height", "colour"), "line": ("x1", "y1", "x2", "y2", "colour"),
          "text": ("x", "y", "text", "colour", "size", "right", "background")}


@dataclass(frozen=True, init=False)
class When:
    """Shapes and parts of the panel that a display draws only while groups of the plugin are shown (True) or hidden (False):
    `When([Row("Garnet: 3")], counts=True)`. The groups are declared under `groups` in plugin.yaml. The player hides and shows them on a display, and the
    plugin is not told, so it always yields everything. Drawings that depend on several groups name them all:
    `When([label], deals=True, values=False)`."""

    items: tuple[Any, ...]
    groups: Mapping[str, bool]

    def __init__(self, items: Iterable[Any], **groups: bool) -> None:
        if not groups or not all(isinstance(shown, bool) for shown in groups.values()):
            raise TypeError("When needs at least one of the plugin's groups, each True or False: When(items, name=True)")
        object.__setattr__(self, "items", tuple(items))
        object.__setattr__(self, "groups", MappingProxyType(dict(groups)))


@dataclass(frozen=True, init=False)
class Explains:
    """A part of the panel that tells the player what does not read, such as `Explains(Row("“STR” does not read"), [one])`, with the parts of `State.unread` that it is about.
    LeafPeek then does not say it too in its own line on the overlay, while the player sees this part (docs/plugins.md, "Saying yourself what does not read").
    A reader, a part and a code stand for all parts with that code, also for what is not in `State.unread`: `("player_shop", "seller", "unread")`."""

    item: Part
    of: tuple[tuple[Any, ...], ...]  # each once: reader, part and code, and for one of `State.unread` also its facts of `NAMED`, by their names

    def __init__(self, item: Part, of: Iterable[Unread | tuple[str, str, str]]) -> None:
        if not isinstance(item, Part):
            raise TypeError(f"Explains needs a part of the panel, not {type(item).__name__}")
        object.__setattr__(self, "item", item)
        object.__setattr__(self, "of", tuple(dict.fromkeys(_marked(one) if isinstance(one, Unread) else tuple(one) for one in of)))


def _marked(one: Unread) -> tuple[Any, ...]:
    facts = tuple((name, one.facts[name]) for name in NAMED.get(one.reader, ()) if name in one.facts)
    return (one.reader, one.part, one.code, facts) if facts else (one.reader, one.part, one.code)


def shape_message(shape: Box | DrawnLine | Text | Shape) -> dict[str, Any]:
    """A shape as the protocol sends it. A text without a backing of its own leaves `background` out, so its message is as it
    was before texts could have one (a missing or null background is the usual dark one). ValueError for one of the overlay's
    own shapes with a field set that the protocol does not have (a `Box` with a `dash`): `Outline`, `Label` and `Line` with a
    tone are what a plugin draws with."""
    if isinstance(shape, Shape):
        return shape.message()
    name = NAMES[type(shape)]
    parts = asdict(shape)
    beyond = [field.name for field in fields(shape) if field.name not in FIELDS[name] and parts[field.name] != field.default]
    if beyond:
        raise ValueError(f"a plugin's {type(shape).__name__} cannot have {', '.join(beyond)}: those fields are for LeafPeek's "
                         "own drawing; use the kit's Outline, Label or Line for a thickness or a tone (docs/plugins.md, \"UI parts\")")
    parts = {key: value for key, value in parts.items() if key in FIELDS[name]}
    if parts.get("background", "") is None:
        del parts["background"]
    return {"shape": name, **parts}


@dataclass(frozen=True)
class Event:
    kind: str
    stint: int
    time: float
    sequence: int
    data: Mapping[str, Any]


@dataclass(frozen=True)
class Value:
    value: Any
    read_at: float
    visible: bool


@dataclass(frozen=True)
class Area:
    """Where a value is read in the game's picture, and why it cannot be read now, if so."""

    x: float
    y: float
    width: float
    height: float
    reason: str
    scale: int


@dataclass(frozen=True)
class Unread:
    """One part that LeafPeek could not read in the newest picture. `part`, `code` and the words in `facts` are fixed words that the reader declares,
    never text read from the game."""

    reader: str  # as in `State.areas`, such as "descriptions"
    part: str  # such as "stat"
    code: str  # why, such as "value_unread"
    facts: Mapping[str, int | str]  # such as {"line": 4, "stat": "Knockback Chance"}
    place: tuple[float, float, float, float] | None  # x, y, width and height in the game's picture, as an area's

    @classmethod
    def of(cls, message: Mapping[str, Any]) -> Unread:
        """From the host's message; what a newer host says besides is left out."""
        place = message.get("place")
        return cls(message["reader"], message["part"], message["code"], MappingProxyType(dict(message.get("facts") or {})), None if place is None else tuple(place))


@dataclass(frozen=True)
class State:
    time: float  # on the same clock as `event.time`
    values: Mapping[str, Value]
    areas: Mapping[str, Area]
    scale: int = 1  # how many pixels of the picture one pixel of the game's interface takes
    text_size: float = 1.0  # the player's choice, for text placed on the game; the host applies it to rows itself
    # When the newest picture was taken, on the clock of `Value.read_at`: a value is current when its `read_at` is at or after it, as it
    # was then accepted from that picture (`visible` says only that it was read). None when no picture arrives, or from an older host.
    picture_time: float | None = None
    # When the newest picture was taken that was not the last one sent again, as a browser's share does while the game stands still. Use
    # `looked_at` for when a value was last read in such a picture. None before the first picture, or from an older host.
    new_picture_time: float | None = None
    # The parts that did not read in the newest picture, as far as their readers say so (docs/plugins.md, "Parts that do not read"). Empty when all
    # reads, when no picture arrives, and from an older host.
    unread: tuple[Unread, ...] = ()

    def looked_at(self, name: str) -> float:
        """When this value was last read in a new look at the game: its `read_at`, or the newest new picture's time when that is earlier,
        as it is while a browser's share sends its last picture again. For a plugin that believes a reading only when two pictures agree."""
        read_at = self.values[name].read_at
        return read_at if self.new_picture_time is None else min(read_at, self.new_picture_time)


def same_name(name: str | None, folded: str | None) -> bool | None:
    """Whether two names are the same once every capital I in each is written as a lowercase l, since the status bar's
    font gives the two letters the same pixels. `folded` is usually `character_name_folded`; `name` another name read with
    the letters told apart, such as a player shop's seller. None when either is missing or empty."""
    if not name or not folded:
        return None
    return name.replace("I", "l") == folded.replace("I", "l")


def _move(source: Path, target: Path) -> None:
    """Gives a file a new name without ever replacing a file: `os.link` fails when the new name is taken. If the old name
    cannot be removed, the new one is removed again; if that fails too, the error raised is the first one's kind, and its
    text says the file is under both names."""
    try:
        link = os.link
    except AttributeError:  # Python in a browser has none
        _move_without_link(source, target)
        return
    link(source, target)
    try:
        os.unlink(source)
    except OSError as first:
        try:
            os.unlink(target)  # the file is still at `source`, so only the second name goes
        except OSError as second:
            raise OSError(first.errno, f"{first.strerror or first}; {target.name} could not be removed again "
                                       f"({second.strerror or second}), so the file is also there") from first
        raise


def _move_without_link(source: Path, target: Path) -> None:
    """The same where Python has no `os.link`, and so no other program shares the files: an empty file takes the new name, which fails
    when the name is taken, and the file is then renamed over it. If that fails, the empty file is removed and the error raised.
    Not when it is stopped from outside, as by Ctrl+C: the file may have its new name by then, and must not be removed."""
    made = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.close(made)
        os.replace(source, target)
    except OSError:
        with contextlib.suppress(OSError):  # the rename's own error is the one to know
            os.unlink(target)
        raise


def set_aside(path: Path, companions: Iterable[str] = ()) -> Path:
    """Moves a damaged file of the plugin's own out of the way, to keep it for a person to look at: to `<name>-damaged<ending>`
    beside it, or `<name>-damaged-2<ending>`, and so on, the first name that is free. Returns where it went.

    `companions` are endings of files that belong with it, such as "-journal" for an SQLite database: each that exists is
    moved to the new name with the same ending, and a name counts as free only when it is free with every ending. If a
    companion cannot be moved, what was moved is moved back and the error is raised, its text saying where each file is
    if moving back failed too. It never deletes or replaces a file: each move makes the new name first (which fails when
    the name is taken, so another program making it meanwhile only means the next number is tried) and then takes the old
    name away. Raises OSError when a move fails, its text saying so when a file was left under two names, including on a disk that cannot give a file two names (FAT, say)."""
    path, endings = Path(path), tuple(companions)
    number = 1
    while True:
        new = path.with_name(f"{path.stem}-damaged{'' if number == 1 else f'-{number}'}{path.suffix}")
        number += 1
        if new.exists() or any(Path(f"{new}{ending}").exists() for ending in endings):
            continue
        try:
            _move(path, new)
        except FileExistsError:
            continue
        break
    moved = [(path, new)]
    for ending in endings:
        source, target = Path(f"{path}{ending}"), Path(f"{new}{ending}")
        if not source.exists():
            continue
        try:
            _move(source, target)
        except OSError as error:
            stuck = []
            for back_to, there in reversed(moved):
                try:
                    _move(there, back_to)
                except OSError as failed:
                    stuck.append(f"{back_to.name} is now {there.name} and could not be moved back ({failed.strerror or failed})")
            if stuck:
                raise OSError(f"{source.name} could not be moved ({error.strerror or error}); " + "; ".join(stuck)) from error
            raise
        moved.append((source, target))
    return new


class Plugin:
    def __init__(self) -> None:
        self.data_folder = Path()  # for the plugin's own files; known when the plugin runs
        self.settings: Mapping[str, Any] = MappingProxyType({})  # its declared settings, as the player set them; known before on_start
        self._settings: list[Callable[[Mapping[str, Any]], object]] = []
        self._functions: dict[str, list[Callable[[Event], object]]] = {}
        self._start: list[Callable[[], object]] = []
        self._end: list[Callable[[], object]] = []
        self._draw: Callable[[State], Iterable] = lambda state: []
        self._web_panel: Callable[[State], Iterable] | None = None
        self._overview: Callable[[State], Iterable] | None = None
        self._data: Callable[[], Any] = lambda: None
        self._state: State | None = None
        self._actions: dict[str, dict[str, Callable | None]] = {"click": {}, "input": {}, "page": {}}
        self.leafpeek_version: str | None = None  # LeafPeek's version, from `hello`; None from an older host
        self._clicked: Callable[[str], object] = lambda id: None
        self._handed: Callable[[Any], object] = lambda data: None
        self._out = sys.stdout
        self._errors = _Errors()
        self._web_errors = _Errors()  # of its own, so that a draw function and a web panel that both fail are each printed once, not in turn at every drawing
        self._card_errors = _Errors()
        self._finished = False

    def on(self, kind: str) -> Callable:
        if kind in RENAMED:  # the host never sends an event by its old name, so say so in the plugin's log
            print(f"plugin.on asks for {kind}, which is now called {RENAMED[kind]}", file=sys.stderr, flush=True)
        return lambda function: self._functions.setdefault(kind, []).append(function) or function

    def on_start(self, function: Callable[[], object]) -> Callable:
        self._start.append(function)
        return function

    def on_end(self, function: Callable[[], object]) -> Callable:
        """Called when the plugin is turned off or the host ends, for saving. There are 2 seconds for it."""
        self._end.append(function)
        return function

    def draw(self, function: Callable[[State], Iterable]) -> Callable:
        self._draw = function
        return function

    def web_panel(self, function: Callable[[State], Iterable]) -> Callable:
        """What the function returns, UI parts alone, is what web pages draw for the plugin in place of its panel; the overlay goes on
        drawing the panel. It is asked right after the draw function, with the same state. Clicks, typing and paging work in it as in the
        panel, and no id may be in both."""
        self._web_panel = function
        return function

    def overview(self, function: Callable[[State], Iterable]) -> Callable:
        """What the function returns, UI parts alone, is what web pages draw on the plugin's card on their Overview, in place of the first parts
        of its panel. It is asked last, with the same state, and not after an error in the draw function, which the card then shows. An id
        may be in it and in the panel or the web panel, if its function is the same there."""
        self._overview = function
        return function

    def data(self, function: Callable[[], Any]) -> Callable:
        """What the function returns, as JSON can hold it, is there for programs and web pages that show the plugin."""
        self._data = function
        return function

    def on_settings(self, function: Callable[[Mapping[str, Any]], object]) -> Callable:
        """Called with the new settings after the player changed one, once `plugin.settings` holds them. A plugin that reads
        `plugin.settings` where it uses a value needs none."""
        self._settings.append(function)
        return function

    def on_click(self, function: Callable[[str], object]) -> Callable:
        """Called with the id of a click that is not one of the panel's buttons, such as one a plugin's own web page sends
        (`search Opal`). A button with that text always wins."""
        self._clicked = function
        return function

    def on_handed(self, function: Callable[[Any], object]) -> Callable:
        """Called with what the page that runs LeafPeek hands the plugin to show (docs/plugins.md, "What a page hands a plugin"): any value that JSON can hold, so look at everything
        in it before using it. It comes from outside the game and may be of other people: keep it in memory alone, and let no error quote it, since errors go into the plugin's log."""
        self._handed = function
        return function

    def run(self) -> None:
        """Answers the host until it says goodbye. In a host's own Python it only hands the plugin over and returns: the host then calls
        `receive` and `finish`."""
        if _take is not None:
            _take(self)
            return
        self._out, sys.stdout = sys.stdout, sys.stderr  # a print must not get between the messages
        for line in sys.stdin:
            message = json.loads(line)
            if message["type"] == "goodbye":
                break
            self.receive(message)
        self.finish()  # also when the host has crashed, which closes the input

    def finish(self) -> None:
        """The plugin's end: its `on_end` functions, then the errors still counted. A second call does nothing."""
        if self._finished:
            return
        self._finished = True
        for function in self._end:
            self._safely(function)
        self._errors.flush()
        self._web_errors.flush()
        self._card_errors.flush()

    def receive(self, message: Mapping[str, Any]) -> None:
        """Any message of a type it does not know is ignored, so that a newer host can send more."""
        kind = message["type"]
        if kind == "hello":
            self.data_folder = Path(message["data_folder"])
            self.settings = MappingProxyType(dict(message.get("settings", {})))  # an older host sends none
            self.leafpeek_version = message.get("leafpeek")
            for function in self._start:
                self._safely(function)
        elif kind == "event":
            event = Event(**message["event"])
            for function in self._functions.get(event.kind, []):
                self._safely(function, event)
        elif kind == "click":
            if (action := self._actions["click"].get(message["id"])) is not None:
                self._safely(action)
            else:  # the button may be gone by now, or the id is the plugin's page's own, or a table row's without an action
                self._safely(self._clicked, message["id"])
            self._send_drawing()
        elif kind in ("input", "page"):  # what was typed in an `Input`, or the page of a `Table` a display asked for
            if (action := self._actions[kind].get(message["id"])) is not None:
                self._safely(action, message["text" if kind == "input" else "offset"])
            self._send_drawing()
        elif kind == "handed":
            self._safely(self._handed, message["data"])
            self._send_drawing()
        elif kind == "settings":
            self.settings = MappingProxyType(dict(message["settings"]))
            for function in self._settings:
                self._safely(function, self.settings)
        elif kind == "state":
            self._state = State(message["time"], {n: Value(**v) for n, v in message["values"].items()}, {n: Area(**a) for n, a in message["areas"].items()},
                                message["scale"], message["text_size"], message.get("picture_time"), message.get("new_picture_time"),
                                tuple(map(Unread.of, message.get("unread") or ())))
            self._send_drawing()

    def _safely(self, function: Callable, *given: object) -> None:
        try:
            function(*given)
        except Exception:
            self._errors.print()

    def _send_drawing(self) -> None:
        if self._state is not None:
            print(json.dumps(self.drawing(self._state)), file=self._out, flush=True)

    def drawing(self, state: State) -> dict[str, Any]:
        """The message with everything the plugin shows now."""
        shapes, panel, explains, items, actions, data, failed = [], [], [], [], {"click": {}, "input": {}, "page": {}}, None, None
        try:
            data = self._data()
            grouped = [(one, item.groups) if isinstance(item, When) else (one, None)
                       for item in self._draw(state) for one in (item.items if isinstance(item, When) else (item,))]
            items = [item.item if isinstance(item, Explains) else item for item, _ in grouped]
            actions = actions_of(items)
            for item, groups in grouped:
                when = {} if groups is None else {"when": dict(groups)}
                if isinstance(item, Explains):
                    if item.of:
                        explains.append({"at": len(panel), "of": [[*one[:3], *map(dict, one[3:])] for one in item.of]})
                    item = item.item
                if isinstance(item, Part):
                    panel.append(item.message() | when)
                elif isinstance(item, (Box, DrawnLine, Text, Shape)):
                    shapes.append(shape_message(item) | when)
                else:
                    raise TypeError(f"{type(item).__name__} is neither a part of the panel nor a shape")
        except Exception as error:  # shown, since the plugin's log is easily missed
            self._errors.print()
            failed = _error_row(error)
            shapes, panel, explains, items, actions = [], [failed], [], [], {"click": {}, "input": {}, "page": {}}
        web = {}
        if self._web_panel is not None:
            try:
                parts = list(self._web_panel(state))
                for part in parts:
                    if not isinstance(part, Part):
                        raise TypeError(f"{type(part).__name__} is not a part of the web panel")
                both = actions_of([*items, *parts])  # an id in both panels raises here, and the panel keeps its own
                web, actions = {"web_panel": [part.message() for part in parts]}, both
            except Exception as error:
                self._web_errors.print()
                web = {"web_panel": [_error_row(error)]}
        card = {}
        if self._overview is not None and failed is not None:  # a card is made from what the drawing kept, so it would show old figures as if they were current
            card = {"overview": [failed]}
        elif self._overview is not None:
            try:
                parts = list(self._overview(state))
                for part in parts:
                    if not isinstance(part, Part):
                        raise TypeError(f"{type(part).__name__} is not a part of the card on the Overview")
                all_three = with_card(actions, parts)
                card, actions = {"overview": [part.message() for part in parts]}, all_three
            except Exception as error:
                self._card_errors.print()
                card = {"overview": [_error_row(error)]}
        self._actions = actions
        said = {"explains": explains} if explains else {}  # beside the panel and not in its parts, since an older host refuses a part with a field that it does not know
        return {"type": "draw", "shapes": shapes, "panel": panel, **said, **web, **card, "data": data}


def _error_row(error: Exception) -> dict[str, Any]:
    """An error in the place of what could not be drawn. The host refuses a drawing whole for a text that is too long or has half a letter in it (a lone surrogate, as in the name of
    a file that is not valid text), so a long one is cut, and "?" stands for half a letter; the log has all of it. A path that the cut goes through is left out, since the host could
    not tell which folder half of one names, and would not hide it."""
    text = f"{type(error).__name__}: {error}".encode("utf-8", "replace").decode("utf-8")
    if len(text) > LONGEST_TEXT:
        text = re.sub(r"\S*[\\/]\S*\Z", "", text[:LONGEST_TEXT - 1]) + "…"
    return {"parts": [{"text": text}], "colour": "#ff5050"}


class _Errors:
    """Prints the traceback of an error on standard error, which the host puts in the plugin's log. The same traceback again only adds
    to a count, which is printed at most once a minute, before a different one, and at the end."""

    def __init__(self) -> None:
        self._last, self._again, self._said_at = "", 0, 0.0

    def print(self) -> None:
        text, now = traceback.format_exc(), time.monotonic()
        if text == self._last:
            self._again += 1
            if now - self._said_at >= AGAIN_EVERY:
                self.flush()
            return
        self.flush()
        # Half a letter, as in a badly encoded file name, stands there as \udce9: not every standard error takes it as it is, and an error in here would cost the whole drawing
        print(text.encode("utf-8", "backslashreplace").decode("utf-8"), end="", file=sys.stderr, flush=True)
        self._last, self._said_at = text, now

    def flush(self) -> None:
        if self._again:
            print(f"the same error again, {self._again} times", file=sys.stderr, flush=True)
            self._again, self._said_at = 0, time.monotonic()
