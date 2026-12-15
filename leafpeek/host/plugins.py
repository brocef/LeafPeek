"""Starting plugins, talking to them, and surviving them (design sections 12.3 to 12.5)."""

from __future__ import annotations

import contextlib
import json
import logging
import math
import os
import re
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import asdict, dataclass, field, fields, is_dataclass
from pathlib import Path
from typing import Any

import yaml

import leafpeek
from leafpeek import platform
from leafpeek.engine.state import Event
from leafpeek.host import logs
from leafpeek.host.logs import LogFile
from leafpeek.host.logs import sizes as logs_of  # `logs` is also the name of Plugins' folder of logs
from leafpeek.host.settings import ADDED, excerpt
from leafpeek.engine.subscriptions import RENAMED, Subscription
from leafpeek.overlay import Shape
from leafpeek.plugin import FIELDS, SHAPES, Area, shape_message

log = logging.getLogger("leafpeek")
PROTOCOL = 1
CORE = "core"  # the owner of the core's settings, so no plugin may have this name
MOST_WAITING = 100  # messages on their way to a plugin; more events wait in its subscription, under the rules of design section 7.6
STUCK = 10.0  # seconds for which a plugin may read nothing
MOST_CLICKS = 10  # messages on their way to a plugin, with which no more clicks are taken
LONGEST = 1_000_000  # bytes in one message from a plugin
MOST_DATA = 200_000  # bytes of a plugin's data, as JSON
MOST_DRAWN, MOST_LETTERS = 2_000, 20_000  # shapes and parts of rows, and the letters in them
MOST_BUTTONS = 30  # each is a window of its own
FARTHEST, LONGEST_TEXT, LONGEST_BUTTON = 20_000, 500, 40  # pixels, and letters
CRASHES, PERIOD = 5, 600.0  # a plugin that crashes this often in this many seconds is turned off
PATIENCE = 2.0  # seconds a plugin has to end
STEADY = 10.0  # seconds after which a plugin that was started again is well
COLOUR = re.compile("#[0-9a-fA-F]{6}")
LINE_BYTES = 4 * logs.LONGEST  # bytes of one line of a plugin's standard error that are kept; the rest of a longer line is read and dropped
OUTPUT_WAIT = 1.0  # seconds for which LeafPeek's line about a run's end waits for the end of that run's output
ENDED_WAIT = 5.0  # seconds for which a run that was ended is waited for, before LeafPeek goes on without it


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
        return cls(folder.name, str(title), command, folder, tuple(map(str, events)), on,
                   dict(block) if isinstance(block, Mapping) else block)


def _words(value: Any) -> bool:
    """Whether the value is a list of words: text, or numbers (or true or false), which are written as text."""
    return isinstance(value, list) and all(isinstance(part, (str, int, float)) for part in value)


def find(folders: Iterable[Path]) -> list[Manifest]:
    """The plugins in these folders. One with a wrong plugin.yaml is left out, and the log says why."""
    found: dict[str, Manifest] = {}
    for path in (p for folder in folders if folder.is_dir() for p in sorted(folder.iterdir()) if (p / "plugin.yaml").exists()):
        if path.name == CORE:
            log.error("the plugin in %s is not started: `%s` names the core's settings", path, CORE)
            continue
        try:
            manifest = Manifest.read(path)
        except Exception as error:
            log.error("the plugin in %s cannot be used: %s: %s", path, type(error).__name__, error)
            continue
        for kind in sorted(set(manifest.events) & RENAMED.keys()):
            log.warning("the plugin in %s asks for %s, which is now called %s", path, kind, RENAMED[kind])
        found.setdefault(path.name, manifest)
    return list(found.values())


def areas_for_plugins(areas: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """The read areas with only the fields a plugin's `Area` has: the core keeps more (where doubled blocks start), which plugins need not know."""
    return {name: {f.name: getattr(area, f.name) for f in fields(Area)} for name, area in areas.items()}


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
class Part:
    text: str
    button: str | None = None  # its id


@dataclass(frozen=True)
class Drawing:
    shapes: tuple[Shape, ...] = ()
    panel: tuple[tuple[tuple[Part, ...], str], ...] = ()  # rows, each with its colour
    data: Any = None  # for programs and web pages

    @classmethod
    def of(cls, message: Mapping[str, Any]) -> Drawing:
        """Raises `Wrong` for anything that could not be drawn. Its text names the fault and the kind of value, never the value, which
        may be text read from the game, such as another player's name (docs/plugins.md, what a log may keep)."""
        try:
            shapes = tuple(_shape(s) for s in message["shapes"])
            panel = tuple((tuple(Part(_text(p["button"], LONGEST_BUTTON), _text(p["id"])) if "button" in p else Part(_text(p["text"])) for p in row["parts"]), _colour(row["colour"]))
                          for row in message["panel"])
        except Wrong:
            raise
        except Exception as error:  # a part missing, or not of the protocol: its own message may quote what the plugin sent
            raise Wrong(f"its drawing is not as the protocol says ({type(error).__name__})") from None
        parts = [part for row, _ in panel for part in row]
        letters = sum(len(p.text) for p in parts) + sum(len(getattr(s, "text", "")) for s in shapes)
        if len(shapes) + len(parts) > MOST_DRAWN or letters > MOST_LETTERS or sum(p.button is not None for p in parts) > MOST_BUTTONS:
            raise Wrong("too much to draw")
        if len(json.dumps(data := message.get("data"), allow_nan=False, ensure_ascii=False).encode()) > MOST_DATA:  # a browser cannot read NaN or half a letter
            raise Wrong("too much data")
        return cls(shapes, panel, data)

    def to_json(self) -> dict[str, Any]:
        """The message again, with nothing in it that was not checked."""
        return {"shapes": [shape_message(s) for s in self.shapes], "data": self.data,
                "panel": [{"colour": colour, "parts": [{"text": p.text} if p.button is None else {"button": p.text, "id": p.button} for p in parts]} for parts, colour in self.panel]}


class Wrong(ValueError):
    """What a plugin sent that cannot be used. Its text never quotes what was sent."""


def _kind(value: Any) -> str:
    return "nothing" if value is None else f"a {type(value).__name__}"


def _shape(entry: Any) -> Any:
    kind = SHAPES.get(entry["shape"]) if isinstance(entry.get("shape"), str) else None
    if kind is None:
        raise Wrong(f"a shape is {_kind(entry.get('shape'))} that is not one of {', '.join(SHAPES)}")
    parts = {k: None if k == "background" and v is None else _sound(v) for k, v in entry.items() if k != "shape"}  # a text's null backing is the dark one
    if set(parts) - set(FIELDS[entry["shape"]]):  # a field of the core's own shapes that the protocol does not have
        raise Wrong(f"a {entry['shape']} has wrong parts (TypeError)")
    try:
        return kind(**parts)
    except (TypeError, ValueError) as error:  # a part missing, one too many, or a colour that is not a colour; its message may quote them
        raise Wrong(f"a {entry['shape']} has wrong parts ({type(error).__name__})") from None


def _text(value: Any, longest: int = LONGEST_TEXT) -> str:
    if not isinstance(value, str):
        raise Wrong(f"a text is {_kind(value)}, not text")
    try:
        value.encode()  # UnicodeEncodeError for half a letter, which the operating system could not draw
    except UnicodeEncodeError:
        raise Wrong("a text has half a letter in it") from None
    if len(value) > longest:
        raise Wrong(f"a text has more than {longest} letters")
    return value


def _sound(value: Any) -> Any:
    """Part of a shape. What the operating system could not draw would end the overlay for everybody."""
    if isinstance(value, str):
        return _text(value)
    if not isinstance(value, (bool, int, float)):
        raise Wrong(f"{_kind(value)} cannot be drawn")
    if not math.isfinite(value) or abs(value) > FARTHEST:
        raise Wrong(f"a number cannot be drawn: it must be finite and at most {FARTHEST} from 0")
    return value


def _colour(value: Any) -> str:
    if not isinstance(value, str) or not COLOUR.fullmatch(value):
        raise Wrong("a colour must look like #00ff00" + ("" if isinstance(value, str) else f", not {_kind(value)}"))
    return value


class _Process:
    """One run of a plugin's program. Reading and writing have their own threads, so a plugin that does neither holds up nobody.
    Its standard error is read by a thread of its own too, line by line, into its log (`log`), even when the log cannot be written."""

    def __init__(self, manifest: Manifest, data_folder: Path, settings: Mapping[str, Any] | None = None, log_file: logging.Handler | None = None,
                 started: Callable[[], object] = lambda: None, tasks_folder: Path | None = None,
                 on_collect: Callable[[dict[str, Any]], object] = lambda message: None, pictures_from: str | None = None) -> None:
        """`started` is called once the program runs, before anything it wrote is read. `tasks_folder`, given only to a plugin allowed
        to collect, is in its `hello`, and so is `pictures_from` with it when it is "mac" or "windows" (the computer the game's
        pictures come from); each `collect` it sends is passed to `on_collect`, on this run's reading thread."""
        self._on_collect = on_collect
        data_folder.mkdir(parents=True, exist_ok=True)
        self.drawing = Drawing()
        self._writing_since: float | None = None
        self._waiting: deque[bytes] = deque()
        self._state: bytes | None = None
        self._ending = False
        self._changed = threading.Condition()
        self._name = manifest.name
        self._log = log_file
        self.output_ended = threading.Event()  # its standard error has closed: everything it wrote is in its log
        self._quiet = False  # silenced: nothing more it writes reaches its log
        self._quiet_lock = threading.Lock()
        # In a group of its own (a process group on POSIX, a job object on Windows), so that Ctrl+C reaches only the host, which
        # then says goodbye, and every program it starts ends with it. PYTHONUTF8: a Python plugin writes UTF-8 on Windows too.
        self._unended = False  # ended, and still running ENDED_WAIT seconds later
        self._program = platform.processes().start(manifest.command, cwd=manifest.folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                                   stderr=subprocess.PIPE, env={**os.environ, "PYTHONUTF8": "1"})
        try:
            started()
            hello = {"type": "hello", "protocol": PROTOCOL, "data_folder": str(data_folder), "settings": dict(settings or {})}
            if tasks_folder is not None:
                hello["tasks_folder"] = str(tasks_folder)
                if pictures_from in ("mac", "windows"):  # left out when not known
                    hello["pictures_from"] = pictures_from
            self.send(hello)
            for work in (self._write, self._read, self._read_errors):
                threading.Thread(target=work, name=f"leafpeek plugin {manifest.name}", daemon=True).start()
        except BaseException:
            # The program is already running, and nothing else holds it yet: if a step after starting it fails (a thread the
            # system will not start, say), it is ended here, with every program in its process group, before the error is passed
            # on unchanged. Otherwise it would be left running with no way to reach it.
            self.end(0.0)
            raise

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
            self._changed.notify()

    def send_state(self, message: bytes) -> None:
        """Replaces a state that is still waiting."""
        with self._changed:
            self._state = message
            self._changed.notify()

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

    def _read(self) -> None:
        told = False
        try:
            while line := self._program.stdout.readline(LONGEST):
                if self._ending:  # what it still sends is only read so that it can finish
                    continue
                start = time.perf_counter()
                try:
                    message = json.loads(line)
                    if message["type"] == "draw":
                        self.drawing = Drawing.of(message)
                    elif message["type"] == "collect" and isinstance(message, dict):
                        self._on_collect(message)
                except Exception as error:
                    if not told:  # what it sent is never quoted: it may be text read from the game
                        log.warning("the plugin %s sent something wrong: %s", self._name, error if isinstance(error, Wrong) else type(error).__name__)
                    told = True
                time.sleep(max(0.02, 4 * (time.perf_counter() - start)))  # so that a plugin that sends without pausing does not slow the core
        except (OSError, ValueError):
            pass

    def _read_errors(self) -> None:
        """Each line of its standard error, after the time, into its log. At most LINE_BYTES of a line are kept, and the log cuts it to
        its longest line; bytes that are not UTF-8 become replacement marks. It reads on whatever happens, so the plugin never waits.
        Once the run is silenced it writes nothing more, and goes on reading until the pipe closes."""
        pipe = self._program.stderr
        try:
            while chunk := pipe.readline(LINE_BYTES):
                longer = len(chunk) == LINE_BYTES and not chunk.endswith(b"\n")
                while longer and (rest := pipe.readline(LINE_BYTES)):  # the rest of a longer line is read and dropped
                    longer = not rest.endswith(b"\n")
                text = chunk.decode("utf-8", errors="replace").rstrip("\r\n")
                with self._quiet_lock:
                    if not self._quiet and self._log is not None:
                        self._log.handle(logs.line(f"| {text}"))
        except (OSError, ValueError):
            pass
        finally:
            self.output_ended.set()
            with contextlib.suppress(OSError):
                pipe.close()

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
            self._changed.notify()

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
            self._changed.notify()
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
        return forced


class Running:
    """A plugin that can be turned on and off, and is started again after a crash. Only the player turns it on or off for good
    (the host writes `started`); a crash, or turning it off after too many, writes nothing."""

    def __init__(self, manifest: Manifest, data_folder: Path, subscribe: Callable[[Iterable[str]], Subscription],
                 settings: Callable[[], Mapping[str, Any]] = dict, log_file: logs.LogFile | None = None, collector: Any = None) -> None:
        """`settings` gives its current settings, with `started` and `shown`. `log_file` is its log, shared by every run, so that
        what each run writes and LeafPeek's own lines go through one lock. `collector` (leafpeek.host.collecting.TaskCollector) does
        what a plugin allowed to collect asks; every other plugin's requests are dropped."""
        self._collector = collector
        self._refused = False  # the core's log has said that this plugin may not collect
        self._settings = settings
        self._log = log_file
        self._said: threading.Thread | None = None  # the last thread that writes LeafPeek's lines into its log; the next waits for it
        self.manifest, self.on, self.problem = manifest, bool(settings().get("started", manifest.on)), ""
        self._subscribe = subscribe
        self._events: Subscription | None = None
        self._folder = data_folder
        self._process: _Process | None = None
        self.closed = False  # set by Plugins.close: from then on `step` touches nothing
        self._crashes: deque[float] = deque()
        self._start_at = self._started_at = 0.0

    @property
    def drawing(self) -> Drawing:
        process = self._process  # another thread may end it meanwhile
        return process.drawing if process else Drawing()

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

        self._said = threading.Thread(target=say, name=f"leafpeek log {self.manifest.name}", daemon=True)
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
        if on == self.on:
            return
        self.on, self.problem, self._start_at = on, "", 0.0
        self._crashes.clear()
        if not self.on:
            log.info("the plugin %s was turned off by the player", self.manifest.name)
            self._say("stopped (turned off by the player)")
        if not self.on and self._process:
            process = self._forget()
            process.ask_to_end()

            def end() -> None:
                self.ended(process, process.end(time.monotonic() + PATIENCE), "")
                # Nothing is said of a run turned off (above, before it ended), so it is silenced here, once its output has ended.
                process.output_ended.wait(OUTPUT_WAIT)
                process.silence()

            threading.Thread(target=end).start()  # the overlay must not wait for it

    def own_settings(self) -> dict[str, Any]:
        """Its declared settings, without the two the core adds."""
        return {name: value for name, value in self._settings().items() if name not in ADDED}

    def configure(self) -> None:
        """Passes its settings on after one changed. One that is not running gets them when it starts."""
        if self._process:
            self._process.send({"type": "settings", "settings": self.own_settings()})

    def click(self, button: str) -> None:
        if self._process and self._process.waiting < MOST_CLICKS:  # otherwise the goodbye would come too late
            self._process.send({"type": "click", "id": button})

    def _forget(self) -> _Process:
        """Every run that ends while LeafPeek runs (turned off, or crashed) is forgotten here. A task recording ends with the
        Development plugin's run, so that none goes on to its longest with no panel to stop it. (When LeafPeek stops, Clips ends
        it as it closes.)"""
        process, self._process = self._process, None
        if self._events:
            self._events.end()
        self._events = None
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
                allowed = self.manifest.collects and self._collector is not None
                self._process = _Process(self.manifest, self._folder, self.own_settings(), self._log, self._started,
                                         self._collector.folder if allowed else None, self._collect,
                                         pictures_from=getattr(self._collector, "pictures_from", None) if allowed else None)
                self._events = self._subscribe(self.manifest.events)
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
            self._process.send({"type": "event", "event": {k: plain(getattr(event, k)) for k in ("kind", "stint", "time", "sequence", "data")}})
        self._process.send_state(state)

    def _collect(self, message: dict[str, Any]) -> None:
        """A `collect` from a run of this plugin, on that run's reading thread. The answers go to the run that is current then; one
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
                 sizes: tuple[int, int] | None = None, collector: Any = None) -> None:
        """`collector` does what a plugin allowed to collect asks (Running). `subscribe` is the engine's. `settings` gives a plugin's current settings, by its name. `logs` is the folder of the plugins'
        logs, `<name>.log` each, of `sizes` (`log_file_kb` and `log_files_kept`); without it, what they write is read and dropped."""
        kb, kept = sizes or logs_of({})
        self.all = [Running(m, data_folder / m.name, subscribe, lambda name=m.name: settings(name),
                            LogFile(logs / f"{m.name}.log", kb, kept, plain=True, group=logs.parent) if logs is not None else None,
                            collector) for m in manifests]
        self._closed = False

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
            plugin.closed = True
        running = [(p, p._process) for p in self.all if p._process]
        for _, process in running:
            process.ask_to_end()
        until = time.monotonic() + PATIENCE
        for plugin, process in running:
            plugin.ended(process, process.end(until))
        for plugin in self.all:
            plugin.finish()
