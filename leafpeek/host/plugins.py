"""Starting plugins, talking to them, and surviving them (design sections 12.3 to 12.5)."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass, field, fields, is_dataclass, replace
from pathlib import Path
from typing import Any

import yaml

import leafpeek
from leafpeek import platform
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.engine.state import Event
from leafpeek.helpers import Gains
from leafpeek.host import logs
from leafpeek.host.hide import Hide
from leafpeek.host.logs import LogFile
from leafpeek.host.logs import sizes as logs_of  # `logs` is also the name of Plugins' folder of logs
from leafpeek.host.settings import ADDED, Group, excerpt
from leafpeek.host.now import Telling
from leafpeek.host.settings import groups as groups_declared
from leafpeek.engine.subscriptions import RENAMED, Subscription
from leafpeek.host.ui_parts import FARTHEST, LONGEST_BUTTON, LONGEST_ID, LONGEST_TEXT, Count, Wrong, check_explains, check_grouped, check_panel, check_shape, items_in, with_texts  # noqa: F401  (named here too)
from leafpeek.plugin import Area

OWN = Path(leafpeek.__file__).resolve().parent / "plugins"  # the folder of the plugins that come with LeafPeek

log = logging.getLogger("leafpeek")
PROTOCOL = 1
SHORT_TITLE = 16  # letters of a `short_title`, the dock's name for a plugin
CORE = "core"  # the owner of the core's settings, so no plugin may have this name
MOST_WAITING = 100  # messages on their way to a plugin; more events wait in its subscription, under the rules of design section 7.6
STUCK = 10.0  # seconds for which a plugin may read nothing
MOST_CLICKS = 10  # messages on their way to a plugin, with which no more clicks are taken
LONGEST = 1_000_000  # bytes in one message from a plugin; also, roughly, how much of a plugin's output is read between two renewals
# What the host does with a plugin's output between two renewals of a run's limits (each step renews them, within MOST_SHARE).
# Reading never pauses: a plugin's newest drawing waits behind no older one. These limits are what keeps a plugin that writes
# without end from taking the interpreter from the engine (design section 12.5).
MOST_LINES = 1_000  # lines read and parsed; a plugin that writes more waits on its full pipe until the next renewal
# Drawings checked. Two, not one: a click wakes the host, and that one step passes the click and sends the state, so a plugin
# answering both writes two drawings in it; with one check the second would wait a step, and the plugin stay a step behind.
MOST_CHECKS = 2
# The share of the host's time a run's reading and checking may take: a step renews its limits only if that work since the last
# renewal took at most this share of the time since then (on the step's own clock). About a fifth of a core, as the pause after
# each line that this replaced gave, however fast the host steps and however slow the machine.
MOST_SHARE = 0.2
MOST_DATA = 200_000  # bytes of a plugin's data, as JSON
# What one drawing may hold (docs/plugins.md, "Limits"). Measured at all of them at once, worst case (every letter outside the
# basic range, every id at its longest, every number at its biggest), before they were fixed: the view is 992,352 bytes, under
# the 1 MB of LONGEST, and checking it takes about 16 ms. At the first proposal (5,000 entries, 10,000 points, 50,000 letters)
# it was 2,046,840 bytes, so those were lowered (UI parts item, implement round 1).
MOST_DRAWN = 2_000  # shapes, and also shapes and today's rows' pieces together, as before parts (a row without pieces counts as one)
MOST_PANEL = 1_500  # parts at every depth, pieces, table rows, cells, pairs, choices, series, bands, references and ranges, but not today's rows
MOST_POINTS = 4_000  # chart points, band triples and spark numbers
MOST_LETTERS = 20_000  # in every text of the drawing, ids included
MOST_IDS = 200  # what can be clicked, typed in or paged
MOST_BUTTONS = 30  # button pieces of rows: each is a window of its own on today's overlay
CRASHES, PERIOD = 5, 600.0  # a plugin that crashes this often in this many seconds is turned off
PATIENCE = 2.0  # seconds a plugin has to end
STEADY = 10.0  # seconds after which a plugin that was started again is well
LINE_BYTES = 4 * logs.LONGEST  # bytes of one line of a plugin's standard error that are kept; the rest of a longer line is read and dropped
OUTPUT_WAIT = 1.0  # seconds for which LeafPeek's line about a run's end waits for the end of that run's output
ENDED_WAIT = 5.0  # seconds for which a run that was ended is waited for, before LeafPeek goes on without it
PANELS = tuple(panel.name for extension in BUILT_IN_EXTENSIONS for panel in extension.panels)  # what a plugin's `reads` may name
ONLY_IN_RUST = frozenset({"to_sell", "dragged_item", "character_info"})  # panels of version 0.4, which LeafPeek's own plugin.yaml files name for it: not read here, and no slip
# The panels without which these events are never told. A new item is told from four of them, since a description
# is only looked at for one while the inventory or an NPC's shop is read too (leafpeek/engine/learning.py).
TOLD_FROM = {**dict.fromkeys(Gains.produces, frozenset({"gain_messages"})), "new_item": frozenset({"shop", "descriptions", "gain_messages", "inventory"})}


@dataclass(frozen=True)
class Manifest:
    name: str
    title: str
    command: tuple[str, ...]
    folder: Path
    events: tuple[str, ...] = ()
    on: bool = True
    settings: Any = field(default_factory=dict, compare=False)  # its `settings:` block as written, even when wrong; the host checks it
    # Whether it may ask the host to record or capture for a collection task. Only the host sets it, for the Development plugin found
    # in leafpeek/devtools/ (design section 12.5); `read` never does, so no plugin.yaml can claim it.
    collects: bool = field(default=False, compare=False)
    short_title: str | None = None  # the dock's chip for it, at most SHORT_TITLE letters; else its title, cut to fit
    groups: tuple[Group, ...] = ()  # of its drawings, which a display can hide
    group_problems: tuple[str, ...] = field(default=(), compare=False)  # why groups were left out, for the host to report
    # The panels whose contents it uses, with those that its events are told from. None when it does not say, or not so that LeafPeek understands it:
    # everything is then read while it is on, so that it never misses anything without a word.
    reads: frozenset[str] | None = None
    says_reads: bool = True  # False: plugin.yaml has no such line, which the core's log says at each start (`Host.start`)

    @classmethod
    def read(cls, folder: Path) -> Manifest:
        # Each value is checked for its kind before any is written out as text: YAML can make a list that holds the one
        # before it twice (`l2: [*l1, *l1]`), and `str` writes every copy in full, so 30 short lines would take minutes.
        entries = yaml.safe_load((folder / "plugin.yaml").read_text(encoding="utf-8"))
        if not isinstance(entries, Mapping):
            raise ValueError("its plugin.yaml is not a list of names and values")
        title = entries.get("title")
        if not isinstance(title, (str, int, float)):  # a number, or true or false (`title: off`), is written as text
            raise ValueError("its title must be text")
        if not _words(entries.get("command")):
            raise ValueError("its command must be a list of words")
        command = tuple(sys.executable if part == "python" else str(part) for part in entries["command"])
        if not command:
            raise ValueError("its command is empty")
        events = entries.get("events", [])
        if not _words(events):
            raise ValueError("its events must be a list of names")
        # YAML 1.1 reads the key `on` as true, so `on: false` arrives as {True: False}; written in quotes it is the text "on".
        on = entries.get("on", entries.get(True, True))
        if not isinstance(on, bool):
            raise ValueError(f"its `on` must be true or false, not {excerpt(on)}")
        # Kept as written, whatever it is: the host leaves out what is wrong with it and says so, and the plugin still starts.
        block = entries.get("settings") or {}
        short = entries.get("short_title")
        if short is not None and not (isinstance(short, str) and len(short) <= SHORT_TITLE):  # ignored: not worth the plugin
            log.warning("the plugin %s's short_title is left out: it must be text of at most %d letters", folder.name, SHORT_TITLE)
            short = None
        groups, problems = groups_declared(entries.get("groups"), folder.name)
        reads = _reads(entries, folder.name)
        if reads is not None:
            reads = reads.union(*(TOLD_FROM.get(str(kind), ()) for kind in events))
        return cls(folder.name, str(title), command, folder, tuple(map(str, events)), on,
                   dict(block) if isinstance(block, Mapping) else block, short_title=short, groups=groups, group_problems=problems, reads=reads, says_reads="reads" in entries)


def _reads(entries: Mapping[Any, Any], name: str) -> frozenset[str] | None:
    """The panels that a plugin.yaml says the plugin uses, or None where it does not. The log names a slip; of a missing line the host tells it."""
    if "reads" not in entries:
        return None
    said = entries["reads"]
    if said == "all":
        return frozenset(PANELS)
    wrong = [said] if not isinstance(said, list) else [one for one in said if not isinstance(one, str) or one not in PANELS and one not in ONLY_IN_RUST]
    if not wrong:
        return frozenset(said) - ONLY_IN_RUST
    log.warning("the plugin %s's `reads` must be `all` or a list of %s, not %s; everything is read while it is on", name, ", ".join(PANELS), excerpt(wrong[0]))
    return None


def _words(value: Any) -> bool:
    """Whether the value is a list of words: text, or numbers (or true or false), which are written as text."""
    return isinstance(value, list) and all(isinstance(part, (str, int, float)) for part in value)


def find(folders: Iterable[Path]) -> list[Manifest]:
    """The plugins in these folders. One with a wrong plugin.yaml, or one that cannot be read, is left out, and the log says why. A
    folder without a plugin.yaml is no plugin. That is learned by reading it: asking first raises on Python 3.13 when the folder
    cannot be opened, and on 3.14 hides it."""
    found: dict[str, Manifest] = {}
    for path in (p for folder in folders if folder.is_dir() for p in sorted(folder.iterdir())):
        try:
            manifest = Manifest.read(path)
        except (FileNotFoundError, NotADirectoryError):
            continue
        except Exception as error:
            log.error("the plugin in %s cannot be used: %s: %s", path, type(error).__name__, error)
            continue
        if path.name == CORE:
            log.error("the plugin in %s is not started: `%s` names the core's settings", path, CORE)
            continue
        for kind in sorted(set(manifest.events) & RENAMED.keys()):
            log.warning("the plugin in %s asks for %s, which is now called %s", path, kind, RENAMED[kind])
        found.setdefault(path.name, manifest)
    return list(found.values())


def areas_for_plugins(areas: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """The read areas with only the fields a plugin's `Area` has: the core keeps more (where doubled blocks start), which plugins need not know."""
    return {name: {f.name: getattr(area, f.name) for f in fields(Area)} for name, area in areas.items()}


def unread_for_plugins(unread: Iterable[Any]) -> list[dict[str, Any]]:
    """The parts that did not read (`leafpeek.engine.analysis.UnreadPart`), as a plugin's `Unread` takes them."""
    return [{"reader": one.reader, "part": one.part, "code": one.code, "facts": dict(one.facts), "place": one.place} for one in unread]


def plain(value: Any) -> Any:
    """A value as JSON can hold it."""
    if is_dataclass(value) and not isinstance(value, type):
        return plain(asdict(value))
    if isinstance(value, Mapping):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(v) for v in value]
    return value if value is None or isinstance(value, (bool, int, float, str)) else str(value)


@dataclass(frozen=True)
class Drawing:
    """A plugin's drawing as the view holds it: checked JSON, today's rows and shapes converted to the new forms
    (leafpeek.host.ui_parts). The dicts are shared with every view; nothing may change them."""

    shapes: tuple[dict[str, Any], ...] = ()  # outline, label and line
    panel: tuple[dict[str, Any], ...] = ()  # UI parts, each with a `type`
    web_panel: tuple[dict[str, Any], ...] | None = None  # parts a web page draws in place of the panel; None when the plugin sent none
    data: Any = None  # for programs and web pages
    explains: Telling = field(default_factory=dict)  # by the number of a part of the panel, what does not read and is told there, for the host's own words (leafpeek/host/now.py)
    items: frozenset[int] = frozenset()  # the IDs its tables name, gathered once here, so that no view has to look through it
    overview: tuple[dict[str, Any], ...] | None = None  # parts of the plugin's own card on a web page's Overview; None when the plugin sent none

    @classmethod
    def of(cls, message: Mapping[str, Any], groups: Iterable[Group] = ()) -> Drawing:
        """`groups` are those the plugin declares. Raises `Wrong` for anything that could not be drawn. Its text names the place by position and LeafPeek's own field names,
        never a value or an unknown key, which may be text read from the game, such as another player's name (docs/plugins.md,
        what a log may keep)."""
        if not isinstance(message, Mapping):
            raise Wrong("the drawing is not an object")
        for field_name in ("shapes", "panel"):
            if not isinstance(message.get(field_name), list):
                raise Wrong(f"the drawing's {field_name} is not a list")
        count, names = Count(), frozenset(group.name for group in groups)
        try:
            shapes = tuple(check_grouped(entry, place := (f"shape {number}",), count, names, lambda one, place=place: check_shape(one, place, count))
                           for number, entry in enumerate(message["shapes"], 1))
            panel, web_panel, overview = tuple(check_panel(message["panel"], count, groups=names)), None, None
            explains = check_explains(message["explains"], len(panel), count) if message.get("explains") is not None else {}
            if message.get("web_panel") is not None:  # counted with the panel: one drawing's limits hold all its lists
                web_panel = tuple(check_panel(message["web_panel"], count, "web panel"))
            if message.get("overview") is not None:
                overview = tuple(check_panel(message["overview"], count, "overview"))
        except RecursionError:  # nested deeper than Python's own limit, far past what a part may be
            raise Wrong("the drawing is nested too deep") from None
        for found, most, what in ((count.shapes, MOST_DRAWN, "shapes"), (count.entries, MOST_PANEL, "panel entries"),
                                  (count.points, MOST_POINTS, "chart points"), (count.letters, MOST_LETTERS, "letters"),
                                  (count.ids, MOST_IDS, "ids"), (count.row_buttons, MOST_BUTTONS, "buttons in rows"),
                                  (count.shapes + count.today, MOST_DRAWN, "shapes and pieces of today's rows together")):
            if found > most:
                raise Wrong(f"too much to draw: more than {most:,} {what}")
        try:  # a browser cannot read NaN or half a letter
            encoded = json.dumps(message.get("data"), allow_nan=False, ensure_ascii=False).encode()
        except (ValueError, TypeError, RecursionError):
            raise Wrong("its data cannot be sent as JSON") from None
        if len(encoded) > MOST_DATA:
            raise Wrong("too much data")
        return cls(shapes, panel, web_panel, message.get("data"), explains, items_in([*panel, *(web_panel or ()), *(overview or ())]), overview)

    def to_json(self) -> dict[str, Any]:
        """The drawing as the view holds it: nothing in it that was not checked, and only the new forms."""
        return {"shapes": list(self.shapes), "panel": list(self.panel),
                "web_panel": None if self.web_panel is None else list(self.web_panel),
                "overview": None if self.overview is None else list(self.overview), "data": self.data, "explains": sorted(self.explains)}



class _Process:
    """One run of a plugin's program. Reading and writing have their own threads, so a plugin that does neither holds up nobody.
    Its standard error is read by a thread of its own too, line by line, into its log (`log`), even when the log cannot be written.

    What it writes is read as it arrives, with no pause, and checked on a thread of its own. A `draw` waits in a box of one place
    until the checking thread takes it; a newer one replaces it unchecked (`dropped`), so the newest drawing never waits behind
    older ones. Between two of the host's steps (`stepped`) the reader reads at most MOST_LINES lines (or stops once it has read
    LONGEST bytes, which one whole line may take to just under twice that; the dropped rest of a line that is too long counts too)
    and the checker checks at most MOST_CHECKS drawings, and a step renews those limits only within MOST_SHARE of the host's
    time. Every thread waits on the one condition `_changed`, each for its own test, and every change wakes all of them."""

    def __init__(self, manifest: Manifest, data_folder: Path, settings: Mapping[str, Any] | None = None, log_file: logging.Handler | None = None,
                 started: Callable[[], object] = lambda: None, tasks_folder: Path | None = None,
                 on_collect: Callable[[dict[str, Any]], object] = lambda message: None, pictures_from: str | None = None, hide: Hide | None = None) -> None:
        """`started` is called once the program runs, before anything it wrote is read. `tasks_folder`, given only to a plugin allowed
        to collect, is in its `hello`, and so is `pictures_from` with it when it is "mac" or "windows" (the computer the game's
        pictures come from); each `collect` it sends is passed to `on_collect`, on this run's reading thread, with no lock of the
        run held. `hide` writes the folders LeafPeek knows by name in the texts of the panel, the web panel and the overview, as in the plugin's log."""
        self._prepare(manifest, data_folder, log_file, on_collect, hide)
        # In a group of its own (a process group on POSIX, a job object on Windows), so that Ctrl+C reaches only the host, which
        # then says goodbye, and every program it starts ends with it. PYTHONUTF8: a Python plugin writes UTF-8 on Windows too.
        self._unended = False  # ended, and still running ENDED_WAIT seconds later
        self._program = platform.processes().start(manifest.command, cwd=manifest.folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                   stderr=subprocess.PIPE, env={**os.environ, "PYTHONUTF8": "1"})
        try:
            started()
            hello = {"type": "hello", "protocol": PROTOCOL, "leafpeek": leafpeek.__version__, "data_folder": str(data_folder),
                     "settings": dict(settings or {})}
            if tasks_folder is not None:
                hello["tasks_folder"] = str(tasks_folder)
                if pictures_from in ("mac", "windows"):  # left out when not known
                    hello["pictures_from"] = pictures_from
            self.send(hello)
            for work in (self._write, self._read, self._check, self._read_errors):
                threading.Thread(target=work, name=f"leafpeek plugin {manifest.name}", daemon=True).start()
        except BaseException:
            # The program is already running, and nothing else holds it yet: if a step after starting it fails (a thread the
            # system will not start, say), it is ended here, with every program in its process group, before the error is passed
            # on unchanged. Otherwise it would be left running with no way to reach it.
            self.end(0.0)
            raise

    def _prepare(self, manifest: Manifest, data_folder: Path, log_file: logging.Handler | None,
                 on_collect: Callable[[dict[str, Any]], object], hide: Hide | None) -> None:
        """What a run needs before anything of the plugin runs."""
        self._on_collect = on_collect
        data_folder.mkdir(parents=True, exist_ok=True)
        self._fresh_state()
        self._hide = hide
        self._writing_since: float | None = None
        self._waiting: deque[bytes] = deque()
        self._state: bytes | None = None
        self._name, self._title, self._groups = manifest.name, manifest.title, manifest.groups
        self._log = log_file
        self.output_ended = threading.Event()  # its standard error has closed: everything it wrote is in its log
        self._quiet = False  # silenced: nothing more it writes reaches its log
        self._quiet_lock = threading.Lock()

    def aside(self, work: Callable[[], object], name: str | None, daemon: bool) -> threading.Thread | None:
        """Does work that has to wait for this run, so that the host's step does not wait. The thread that does it; None when it is done
        already. Python waits for a thread that is no `daemon` before it exits."""
        thread = threading.Thread(target=work, name=name, daemon=daemon)
        thread.start()
        return thread

    def _fresh_state(self) -> None:
        """What the reading and checking threads share, as a run starts. Everything below is read and written under `_changed`."""
        self._changed = threading.Condition()
        self._ending = False
        self._hide: Hide | None = None
        self._groups: tuple[Group, ...] = ()
        self.drawing = Drawing()
        self.refused = ""  # why its last drawing was refused, until one is accepted (shown as its problem when it has no other)
        self._box: dict[str, Any] | None = None  # the newest `draw` not checked yet
        self.checks_left = self.lines_left = self.bytes_left = 0  # until the first renewal
        self.renewals = 0  # steps that renewed the limits, over the run
        self.lines_read = 0  # over the run
        self.dropped = 0  # drawings replaced in the box before they were checked, over the run
        self.work = 0.0  # seconds spent parsing, handling `collect` and checking since the last renewal
        self._renewed_at: float | None = None  # the step's `now` at the last renewal
        self._reading_done = False  # its output has ended
        self._reader_held = False  # the reader waits for a renewal
        self._checking = False  # the checker has taken a drawing and is checking it

    @property
    def settled(self) -> bool:
        """Whether nothing more happens to its output until the next renewal: the reader waits for one (or its output has ended),
        and the checker has nothing it may check."""
        with self._changed:
            return ((self._reader_held or self._reading_done) and not self._checking
                    and not (self._box is not None and self.checks_left > 0))

    def stepped(self, now: float) -> None:
        """The host has stepped, at `now` on its clock: renews the limits on reading and checking, unless the work since the last
        renewal took more than MOST_SHARE of the time since then; a later step renews them then. It never waits."""
        with self._changed:
            if self._renewed_at is not None and self.work > MOST_SHARE * (now - self._renewed_at):
                return
            self.checks_left, self.lines_left, self.bytes_left = MOST_CHECKS, MOST_LINES, LONGEST
            self.work, self._renewed_at, self._reader_held = 0.0, now, False
            self.renewals += 1
            self._changed.notify_all()

    @property
    def running(self) -> bool:
        """Asked without reaping it (collecting its exit code), so that `end` can still end its group."""
        return self._program.running()

    @property
    def stuck(self) -> bool:
        since = self._writing_since
        return since is not None and time.monotonic() - since > STUCK

    @property
    def waiting(self) -> int:
        return len(self._waiting)

    def send(self, message: Mapping[str, Any]) -> None:
        with self._changed:
            self._waiting.append(json.dumps(message).encode() + b"\n")
            self._changed.notify_all()

    def send_state(self, message: bytes) -> None:
        """Replaces a state that is still waiting."""
        with self._changed:
            self._state = message
            self._changed.notify_all()

    def _write(self) -> None:
        try:
            while True:
                with self._changed:
                    self._changed.wait_for(lambda: self._waiting or self._state or self._ending)
                    if self._waiting:
                        message = self._waiting.popleft()
                    elif self._state and not self._ending:
                        message, self._state = self._state, None
                    else:
                        break
                self._writing_since = time.monotonic()
                self._program.stdin.write(message)
                self._program.stdin.flush()
                self._writing_since = None
            self._program.stdin.close()
        except (OSError, ValueError):  # it has ended
            try:
                self._program.stdin.close()
            except OSError:
                pass

    def _room(self) -> bool:
        return self.lines_left > 0 and self.bytes_left > 0

    def _read(self) -> None:
        """Reads each line as it arrives, within the limits of the last renewal; past them it waits for the next, and the plugin
        on its full pipe. Once the run is ending, what it still writes is read and dropped, so that it can read its goodbye."""
        output = self._program.stdout
        try:
            while True:
                with self._changed:
                    if not self._ending and not self._room():
                        self._reader_held = True
                        self._changed.notify_all()  # for a test that waits for the run to settle
                        self._changed.wait_for(lambda: self._ending or self._room())
                        self._reader_held = False
                line = output.readline(LONGEST)
                if not line:
                    break
                if self._ending:
                    continue
                spent, dropped = 0.0, 0
                if len(line) == LONGEST and not line.endswith(b"\n"):
                    # The rest of a line that is too long is read and dropped. That reading is work like any other, and its
                    # bytes count against the limit, so that a plugin writing a huge line each step stays within MOST_SHARE.
                    start = time.perf_counter()
                    while rest := output.readline(LONGEST):
                        dropped += len(rest)
                        if rest.endswith(b"\n"):
                            break
                    spent = time.perf_counter() - start
                self._read_line(line, spent, dropped)
        except (OSError, ValueError):
            pass
        finally:
            with self._changed:
                self._reading_done = True
                self._changed.notify_all()

    def _read_line(self, line: bytes, dropping: float = 0.0, dropped: int = 0) -> None:
        """One line from the plugin (cut at LONGEST bytes). A `draw` goes in the box, replacing one not checked yet; a `collect`
        is handled at once; a line that is too long or not readable is refused at once and leaves the box alone; a message of a
        type the host does not know is ignored (a later plugin may send more). Parsing and handling run with the lock released.
        `dropping` is the time `_read` spent reading the rest of a line that is too long, and `dropped` the bytes it read and
        dropped; both count like the line's own."""
        start = time.perf_counter()
        why, message = "", None
        if len(line) == LONGEST and not line.endswith(b"\n"):
            why = "the drawing was too long"
        else:
            try:
                message = json.loads(line)
            except (ValueError, RecursionError):  # not JSON, or not UTF-8 (UnicodeDecodeError is a ValueError)
                message = None
            if not isinstance(message, dict) or not isinstance(message.get("type"), str):
                why = "the drawing was not readable"
        if not why and message["type"] == "collect":
            try:
                self._on_collect(message)
            except Exception as error:  # what it sent is never quoted: it may be text read from the game
                log.warning("the plugin %s sent a collect that could not be handled: %s", self._name, type(error).__name__)
        spent = time.perf_counter() - start
        with self._changed:
            self.work += spent + dropping
            self.lines_read += 1
            self.lines_left -= 1
            self.bytes_left -= len(line) + dropped
            if not why and message["type"] == "draw":
                empty = self._box is None
                self.dropped += not empty
                self._box = message
                if empty:  # only then: a flood wakes the others once a check, not once a line
                    self._changed.notify_all()
        if why:
            self._refuse(why)

    def _check(self) -> None:
        """Checks the drawing in the box whenever there is one and a check is left. Once the output has ended, a drawing still
        in the box is checked even with no check left (no renewal may come for a run whose program has ended). It stops when
        the run ends."""
        while True:
            with self._changed:
                self._changed.wait_for(lambda: self._ending or self._reading_done or (self._box is not None and self.checks_left > 0))
                if self._ending:
                    return
                last = self._reading_done and not (self._box is not None and self.checks_left > 0)
            self._check_once(last)
            if last:
                return

    def _check_once(self, last: bool = False) -> bool:
        """Takes the drawing in the box, if there is one and a check is left (or `last`), and checks it with the lock released.
        Whether there was one."""
        with self._changed:
            if self._box is None or (self.checks_left <= 0 and not last):
                return False
            message, self._box = self._box, None
            self.checks_left = max(0, self.checks_left - 1)
            self._checking = True
        start, drawing, why = time.perf_counter(), None, ""
        try:
            drawing = Drawing.of(message, self._groups)
            if (hide := self._hide) is not None:  # an error that the plugin library shows there can name a file
                cleaned = lambda parts: with_texts(parts, lambda text: hide(text, theirs=True))  # noqa: E731
                drawing = replace(drawing, panel=cleaned(drawing.panel), web_panel=cleaned(drawing.web_panel), overview=cleaned(drawing.overview))
        except Wrong as error:
            why = str(error)
        except Exception as error:  # a fault of the check itself: its message may quote what was sent
            log.exception("the drawing of the plugin %s could not be checked", self._name)
            why = f"the drawing could not be checked ({type(error).__name__})"
        with self._changed:
            self.work += time.perf_counter() - start
            if drawing is not None:
                self.drawing, self.refused = drawing, ""
            news = self._refusal(why) if why else ""  # recorded before the check ends, so that a settled run shows it
            self._checking = False
            self._changed.notify_all()  # for a test that waits for the run to settle
        if news:
            log.warning("the plugin %s: %s", self._name, news)
        return True

    def _refuse(self, why: str) -> None:
        """Keeps the last good drawing, and says why this one was refused: in the plugin's problem, and in the core's log once
        each time it goes from an accepted drawing (or its start) to a refused one. `why` never quotes what the plugin sent."""
        with self._changed:
            news = self._refusal(why)
        if news:
            log.warning("the plugin %s: %s", self._name, news)

    def _refusal(self, why: str) -> str:
        """Records the refusal, with the lock held. The text to log, if the last drawing was not refused already; or nothing."""
        text = f"{self._title}'s drawing was refused: {why} (LeafPeek {leafpeek.__version__})"
        said, self.refused = bool(self.refused), text
        return "" if said else text

    def _read_errors(self) -> None:
        """Each line of its standard error, after the time, into its log. At most LINE_BYTES of a line are kept, and the log cuts it to
        its longest line; bytes that are not UTF-8 become replacement marks. It reads on whatever happens, so the plugin never waits.
        Once the run is silenced it writes nothing more, and goes on reading until the pipe closes."""
        pipe = self._program.stderr
        try:
            while chunk := pipe.readline(LINE_BYTES):
                longer = cut = len(chunk) == LINE_BYTES and not chunk.endswith(b"\n")
                while longer and (rest := pipe.readline(LINE_BYTES)):  # the rest of a longer line is read and dropped
                    longer = not rest.endswith(b"\n")
                self._their_line(chunk, cut)
        except (OSError, ValueError):
            pass
        finally:
            self.output_ended.set()
            with contextlib.suppress(OSError):
                pipe.close()

    def _their_line(self, chunk: bytes, cut: bool) -> None:
        """One line that the plugin wrote, into its log. `cut`: it was longer, and this is its start."""
        text = chunk.decode("utf-8", errors="replace").rstrip("\r\n")
        with self._quiet_lock:
            if not self._quiet and self._log is not None:
                self._log.handle(logs.line(f"| {text}", theirs=True, cut=cut))

    def silence(self) -> None:
        """From now on nothing this run writes reaches its log. What it writes is still read, so no program waits on a full pipe."""
        with self._quiet_lock:
            self._quiet = True

    def how_it_ended(self) -> str:
        """For its log. Called only after `end`, which reaped it, or found it could not be ended."""
        code = self._program.returncode
        if code is None and self._unended:
            return f"could not be ended: still running {ENDED_WAIT:g} seconds after it was ended"
        return f"ended by signal {-code}" if code is not None and code < 0 else f"stopped with exit code {code}"

    def ask_to_end(self) -> None:
        self.send({"type": "goodbye"})
        with self._changed:
            self._ending = True
            self._changed.notify_all()

    def end(self, until: float) -> bool:
        """Waits for it to end, and ends it at the given time. Whether it had to be ended.

        Every run, however it ends (turned off, crashed, hung, too slow, a failing step, shut down, failing to finish starting), ends
        here: its writer is woken so that it closes the program's standard input and ends; once the program has ended, or been ended,
        every program still in its group (its process group; on Windows, its job object) is ended, before the program is reaped,
        for at most ENDED_WAIT seconds: a program the system could not end is left, with a warning, and the host goes on. One
        run's `running` and `end` are only ever called from one thread at a time (the host's step; the thread `Running.turn` starts
        after `_forget`; or `Plugins.close`, once the host's thread has stopped or the host has stopped waiting for it, after
        STOP_WAIT: a step still going on then returns at once from `Plugins.step` and `Running.step`, which check `closed`, so it
        neither starts nor ends a run; or `__init__`, when it fails to finish starting the run, before anything else has it), so
        nothing reaps it between the two."""
        with self._changed:
            self._ending = True  # a goodbye already waiting is still written first
            self._changed.notify_all()
        while self.running and (now := time.monotonic()) < until:
            time.sleep(min(0.02, until - now))
        forced = self.running
        if not self._program.end_all():
            log.warning("the plugin %s had already been collected by something else, or the system refused to end its programs, so the "
                        "programs it started may not have been ended", self._name)
        if self._program.wait(ENDED_WAIT) is None and not self._unended:
            self._unended = True
            log.warning("the plugin %s could not be ended: it was still running %g seconds after it was ended; LeafPeek goes on without it",
                        self._name, ENDED_WAIT)
        if self.dropped:
            log.debug("the plugin %s wrote %d drawings that a newer one replaced before they were checked", self._name, self.dropped)
        return forced


class Running:
    """A plugin that can be turned on and off, and is started again after a crash. Only the player turns it on or off for good
    (the host writes `started`); a crash, or turning it off after too many, writes nothing.

    Its subscription to events is made here when it is on, so before the engine can read a picture: the first picture's events wait
    for its program, however late that starts. Every later start subscribes just before its program is started. The subscription ends
    when the plugin is turned off, at every crash, also when no program ever ran, and when LeafPeek stops (design section 7.6)."""

    def __init__(self, manifest: Manifest, data_folder: Path, subscribe: Callable[[Iterable[str]], Subscription],
                 settings: Callable[[], Mapping[str, Any]] = dict, log_file: logs.LogFile | None = None, collector: Any = None,
                 hide: Hide | None = None, held: bool = False, run: type[_Process] | None = None) -> None:
        """While `held`, it is off and stays off, whatever its settings say, until `release`. `hide` cleans the text of a `problem` event, which a plugin may show to a player who is not at this computer, and the texts of its panel and web panel. `settings` gives its current settings, with `started` and `shown`. `log_file` is its log, shared by every run, so that
        what each run writes and LeafPeek's own lines go through one lock. `collector` (leafpeek.host.collecting.TaskCollector) does
        what a plugin allowed to collect asks; every other plugin's requests are dropped. `run` is the kind of run it is started as; None
        is a program of its own."""
        self._collector, self._hide, self._run = collector, hide, run
        self._refused = False  # the core's log has said that this plugin may not collect
        self._settings = settings
        self._log = log_file
        self._said: threading.Thread | None = None  # the last thread that writes LeafPeek's lines into its log; the next waits for it
        self._held = held
        self.manifest, self.on, self.problem = manifest, not held and self._wanted(manifest), ""
        self._subscribe = subscribe
        self._events: Subscription | None = subscribe(manifest.events) if self.on else None
        self._folder = data_folder
        self._process: _Process | None = None
        self.closed = False  # set by `close`: from then on `step` touches nothing
        self._crashes: deque[float] = deque()
        self._start_at = self._started_at = 0.0

    def _wanted(self, manifest: Manifest) -> bool:
        """Whether its settings say that it is on."""
        return bool(self._settings().get("started", manifest.on))

    def release(self) -> None:
        """Holds it no longer: it is on if its settings say so now, and subscribed at once, before any program is started."""
        if self._held:
            self._held = False
            self.on = self._wanted(self.manifest)
            if self.on:
                self._events = self._subscribe(self.manifest.events)

    @property
    def drawing(self) -> Drawing:
        process = self._process  # another thread may end it meanwhile
        return process.drawing if process else Drawing()

    @property
    def refused(self) -> str:
        """Why the running plugin's last drawing was refused, or nothing. A new run starts with nothing."""
        process = self._process
        return process.refused if process else ""

    @property
    def shown_problem(self) -> str:
        """What the view shows as its problem: a crash's, when there is one, or else why its drawing was refused."""
        return self.problem or self.refused

    @property
    def log_path(self) -> Path | None:
        return self._log.path if self._log is not None else None

    def _say(self, *lines: str, after: _Process | None = None) -> None:
        """LeafPeek's own lines in its log, in order. With `after`, they wait until that run's output has ended, for at most
        OUTPUT_WAIT seconds, on a thread of their own, so that the host's step never waits for them; that run is then silenced
        before they are written, so they are the last lines of that run."""
        if self._log is None:
            return
        handler, previous = self._log, self._said
        if after is None and (previous is None or not previous.is_alive()):
            for text in lines:
                handler.handle(logs.line(f"LeafPeek: {text}"))
            return
        until = time.monotonic() + OUTPUT_WAIT

        def say() -> None:
            if previous is not None:
                previous.join(OUTPUT_WAIT + 1)  # it waits at most OUTPUT_WAIT for output; longer only if writing the log is stuck
            if after is not None:
                after.output_ended.wait(max(0.0, until - time.monotonic()))
                after.silence()
            for text in lines:
                handler.handle(logs.line(f"LeafPeek: {text}"))

        name = f"leafpeek log {self.manifest.name}"
        if after is not None:
            self._said = after.aside(say, name, daemon=True)
        else:
            self._said = threading.Thread(target=say, name=name, daemon=True)
            self._said.start()

    def ended(self, process: _Process, forced: bool, why: str = "ended (shut down)") -> None:
        """Says in both logs how a run that was asked to end ended."""
        if forced:
            log.warning("the plugin %s was ended forcibly: it did not end within %g seconds (its log is %s)", self.manifest.name, PATIENCE, logs.shown(self.log_path or ""))
            self._say(f"ended forcibly; it did not end within {PATIENCE:g} seconds", after=process)
        elif why:
            log.info("the plugin %s %s", self.manifest.name, why)
            self._say(why, after=process)

    def finish(self) -> None:
        """Waits a little for LeafPeek's last lines, and closes its log."""
        said = self._said
        if said is not None:
            said.join(OUTPUT_WAIT + 1)
        if self._log is not None:
            self._log.close()

    def turn(self, on: bool) -> None:
        if on == self.on or self._held:
            return
        self.on, self.problem, self._start_at = on, "", 0.0
        self._crashes.clear()
        if not self.on:
            log.info("the plugin %s was turned off by the player", self.manifest.name)
            self._say("stopped (turned off by the player)")
            self._unsubscribe()  # also when its program never ran
        if not self.on and self._process:
            process = self._forget()
            process.ask_to_end()

            def end() -> None:
                self.ended(process, process.end(time.monotonic() + PATIENCE), "")
                # Nothing is said of a run turned off (above, before it ended), so it is silenced here, once its output has ended.
                process.output_ended.wait(OUTPUT_WAIT)
                process.silence()

            # The overlay must not wait for it; Python does before it exits, so that a plugin turned off just before is ended too.
            process.aside(end, None, daemon=False)

    def own_settings(self) -> dict[str, Any]:
        """Its declared settings, without the one the core adds."""
        return {name: value for name, value in self._settings().items() if name not in ADDED}

    def configure(self) -> None:
        """Passes its settings on after one changed. One that is not running gets them when it starts."""
        if self._process:
            self._process.send({"type": "settings", "settings": self.own_settings()})

    def click(self, button: str) -> None:
        self._pass({"type": "click", "id": button})

    def input(self, id: str, text: str) -> None:
        """What a player typed in one of its `input` parts."""
        self._pass({"type": "input", "id": id, "text": text})

    def page(self, id: str, offset: int) -> None:
        """A display asks for the page of a paged table that starts at `offset`."""
        self._pass({"type": "page", "id": id, "offset": offset})

    def hand(self, data: Any) -> bool:
        """What a page hands the plugin to show. Says whether it runs; one that does not never gets it."""
        self._pass({"type": "handed", "data": data})
        return self._process is not None

    def _pass(self, message: dict[str, Any]) -> None:
        process = self._process  # another thread may end it meanwhile
        if process and process.waiting < MOST_CLICKS:  # otherwise the goodbye would come too late
            process.send(message)

    def _unsubscribe(self) -> None:
        if self._events is not None:
            self._events.end()
        self._events = None

    def close(self) -> None:
        """From now on `step` touches nothing, and no more events wait for it. The subscription is only ended, not forgotten, since a
        step that the host stopped waiting for may still be using it."""
        self.closed = True
        events = self._events
        if events is not None:
            events.end()

    def _forget(self) -> _Process:
        """Every run that ends while LeafPeek runs (turned off, or crashed) is forgotten here. A task recording ends with the
        Development plugin's run, so that none goes on to its longest with no panel to stop it. (When LeafPeek stops, Clips ends
        it as it closes.)"""
        process, self._process = self._process, None
        self._unsubscribe()
        if self.manifest.collects and self._collector is not None:
            self._collector.end()
        return process

    def step(self, now: float, state: bytes) -> None:
        if self.closed or not self.on:  # closed: the host stopped waiting for a step still going on (host.STOP_WAIT)
            return
        if self._process and (self._process.stuck or not self._process.running):
            if self._process.stuck:
                self.crashed(now, "hangs", f"read nothing for {STUCK:g} seconds, so it was ended")
            else:
                self.crashed(now, "stopped", self._process.how_it_ended)  # read once it has been reaped
        if self._process is None:
            if not self.on or now < self._start_at:
                return
            try:
                if self._events is None:  # before its program is started, so that what comes meanwhile waits for it
                    self._events = self._subscribe(self.manifest.events)
                allowed = self.manifest.collects and self._collector is not None
                self._process = (self._run or _Process)(
                    self.manifest, self._folder, self.own_settings(), self._log, self._started, self._collector.folder if allowed else None, self._collect,
                    pictures_from=getattr(self._collector, "pictures_from", None) if allowed else None, hide=self._hide)
                self._started_at = now
            except Exception as error:  # whatever is wrong with its command must not end the host
                self.crashed(now, f"could not start: {error}")
                return
        if self.problem and now - self._started_at > STEADY:
            self.problem = ""
        for event in () if self._process.waiting > MOST_WAITING else self._events.poll():
            if event.kind == "subscription_closed":
                self.crashed(now, "is too slow for its events", "was too slow for its events")
                return
            message = {k: plain(getattr(event, k)) for k in ("kind", "stint", "time", "sequence", "data")}
            if self._hide is not None and event.kind in ("problem", "problem_ended"):
                message["data"]["text"] = self._hide(message["data"]["text"])  # an error of the engine, with paths of this computer
            self._process.send({"type": "event", "event": message})
        self._process.stepped(now)
        self._process.send_state(state)

    def _collect(self, message: dict[str, Any]) -> None:
        """A `collect` from a run of this plugin, on that run's reading thread, with no lock of the run held. The answers go to the run that is current then; one
        that has ended meanwhile gets nothing."""
        if self.manifest.collects and self._collector is not None:
            self._collector.ask(message, self._answer)
        elif not self._refused:
            self._refused = True
            log.warning("the plugin %s asked to collect pictures, which only the Development plugin may do", self.manifest.name)

    def _answer(self, reply: dict[str, Any]) -> None:
        process = self._process  # another thread may end it meanwhile
        if process is not None:
            process.send(reply)

    def _started(self) -> None:
        log.info("the plugin %s started", self.manifest.name)
        self._say(f"started (LeafPeek {leafpeek.__version__}, protocol {PROTOCOL})")

    def crashed(self, now: float, why: str, told: str | Callable[[], str] | None = None) -> None:
        """`why` is what the player is shown after its title; `told`, what its log says, when that is not the same. `told` may be a
        function, called after the run was ended and reaped (its exit code is known only then)."""
        process = self._forget() if self._process else None
        self._unsubscribe()  # also when its program could not be started: the next try subscribes anew
        if process is not None:
            process.end(0.0)
        if callable(told):
            told = told()
        self._crashes.append(now)
        while self._crashes[0] < now - PERIOD:
            self._crashes.popleft()
        wait = 2 ** (len(self._crashes) - 1)
        self._start_at = now + wait
        self.problem = f"{self.manifest.title} {why}"
        then = f"starting it again in {wait} seconds"
        if len(self._crashes) >= CRASHES:
            self.on, self.problem = False, f"{self.problem}, and was turned off"
            then = f"turned off after {CRASHES} crashes in {PERIOD / 60:g} minutes"
        # Written once the run's output has ended (at most a second), on another thread: never on the host's step.
        self._say(f"crashed: {told or why}", then, after=process)
        log.warning("the plugin %s crashed: %s; %s (its log is %s)", self.manifest.name, told or why, then, logs.shown(self.log_path or ""))


class Plugins:
    def __init__(self, manifests: Iterable[Manifest], data_folder: Path, subscribe: Callable[[Iterable[str]], Any],
                 settings: Callable[[str], Mapping[str, Any]] = lambda name: {}, *, logs: Path | None = None,
                 sizes: tuple[int, int] | None = None, collector: Any = None, hide: Hide | None = None, held: bool = False,
                 run: type[_Process] | None = None) -> None:
        """While `held`, no plugin runs, until `release`. `hide` cleans the logs, the `problem` events and the panels (Running). `collector` does what a plugin allowed to collect asks (Running). `subscribe` is the engine's. `settings` gives a plugin's current settings, by its name. `logs` is the folder of the plugins'
        logs, `<name>.log` each, of `sizes` (`log_file_kb` and `log_files_kept`); without it, what they write is read and dropped.
        `run` is the kind of run they are started as (Running)."""
        kb, kept = sizes or logs_of({})
        self.all = [Running(m, data_folder / m.name, subscribe, lambda name=m.name: settings(name),
                            LogFile(logs / f"{m.name}.log", kb, kept, plain=True, group=logs.parent, hide=hide) if logs is not None else None,
                            collector, hide, held, run) for m in manifests]
        self._closed = False

    def release(self) -> None:
        """Holds the plugins no longer. Every one is let go before a step starts the first program, which takes time, so none misses
        an event meanwhile."""
        for plugin in self.all:
            try:
                plugin.release()
            except Exception:  # one plugin never holds up the others
                log.exception("the plugin %s could not be let go", plugin.manifest.name)

    def needed(self) -> frozenset[str] | None:
        """The panels that the plugins that are on use, or None for all, while one of them does not say. One that crashed and waits to be started again is
        on, and keeps its panels."""
        said = [plugin.manifest.reads for plugin in self.all if plugin.on]
        return None if None in said else frozenset().union(*said)

    def reports(self) -> dict[str, Any]:
        """What each of LeafPeek's own plugins that is on says for a report of development mode: the `report` in its drawing's `data`, by its name. No other plugin is asked,
        since a report is shown to agents."""
        found = {plugin.manifest.name: plugin.drawing.data for plugin in self.all if plugin.on and plugin.manifest.folder.resolve().parent == OWN}
        return {name: data["report"] for name, data in found.items() if isinstance(data, Mapping) and data.get("report") is not None}

    def silent(self) -> list[str]:
        """The plugins that are on and do not say what they use, by their names."""
        return [plugin.manifest.name for plugin in self.all if plugin.on and plugin.manifest.reads is None]

    def step(self, now: float, state: Mapping[str, Any]) -> None:
        """Passes on what is new. Called several times a second."""
        if self._closed:  # a step the host stopped waiting for (host.STOP_WAIT), going on after `close`: it touches nothing
            return
        message = json.dumps({"type": "state", **plain(state)}).encode() + b"\n"
        for plugin in self.all:
            if self._closed:
                return
            try:
                plugin.step(now, message)
            except Exception as error:
                if plugin.closed:
                    return
                log.exception("the plugin %s failed", plugin.manifest.name)
                plugin.crashed(now, f"failed: {error}")

    def close(self) -> None:
        """Asks every plugin to end, gives them PATIENCE seconds together, and says in each log how it ended."""
        if self._closed:
            return
        self._closed = True
        for plugin in self.all:  # first, so that a step still going on starts and ends nothing from here on
            plugin.close()
        running = [(p, p._process) for p in self.all if p._process]
        for _, process in running:
            process.ask_to_end()
        until = time.monotonic() + PATIENCE
        for plugin, process in running:
            plugin.ended(process, process.end(until))
        for plugin in self.all:
            plugin.finish()
