"""Starting plugins, talking to them, and surviving them (design sections 12.3 to 12.5)."""

from __future__ import annotations

import json
import logging
import math
import os
import signal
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

from leafpeek.engine.state import Event
from leafpeek.host.settings import ADDED
from leafpeek.engine.subscriptions import Subscription
from leafpeek.overlay import Shape
from leafpeek.plugin import NAMES, SHAPES, Area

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


@dataclass(frozen=True)
class Manifest:
    name: str
    title: str
    command: tuple[str, ...]
    folder: Path
    events: tuple[str, ...] = ()
    on: bool = True
    settings: Any = field(default_factory=dict, compare=False)  # its `settings:` block as written, even when wrong; the host checks it

    @classmethod
    def read(cls, folder: Path) -> Manifest:
        entries = yaml.safe_load((folder / "plugin.yaml").read_text(encoding="utf-8"))
        command = tuple(sys.executable if part == "python" else str(part) for part in entries["command"])
        if not command:
            raise ValueError("its command is empty")
        # YAML 1.1 reads the key `on` as true, so `on: false` arrives as {True: False}; written in quotes it is the text "on".
        on = entries.get("on", entries.get(True, True))
        if not isinstance(on, bool):
            raise ValueError(f"its `on` must be true or false, not {on!r}")
        # Kept as written, whatever it is: the host leaves out what is wrong with it and says so, and the plugin still starts.
        block = entries.get("settings") or {}
        return cls(folder.name, str(entries["title"]), command, folder, tuple(map(str, entries.get("events", ()))), on,
                   dict(block) if isinstance(block, Mapping) else block)


def find(folders: Iterable[Path]) -> list[Manifest]:
    """The plugins in these folders. One with a wrong plugin.yaml is left out, and the log says why."""
    found: dict[str, Manifest] = {}
    for path in (p for folder in folders if folder.is_dir() for p in sorted(folder.iterdir()) if (p / "plugin.yaml").exists()):
        if path.name == CORE:
            log.error("the plugin in %s is not started: `%s` names the core's settings", path, CORE)
            continue
        try:
            found.setdefault(path.name, Manifest.read(path))
        except Exception as error:
            log.error("the plugin in %s cannot be used: %s: %s", path, type(error).__name__, error)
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
        """Raises an error for anything that could not be drawn."""
        shapes = tuple(SHAPES[s["shape"]](**{k: _sound(v) for k, v in s.items() if k != "shape"}) for s in message["shapes"])
        panel = tuple((tuple(Part(_text(p["button"], LONGEST_BUTTON), _text(p["id"])) if "button" in p else Part(_text(p["text"])) for p in row["parts"]), _colour(row["colour"]))
                      for row in message["panel"])
        parts = [part for row, _ in panel for part in row]
        letters = sum(len(p.text) for p in parts) + sum(len(getattr(s, "text", "")) for s in shapes)
        if len(shapes) + len(parts) > MOST_DRAWN or letters > MOST_LETTERS or sum(p.button is not None for p in parts) > MOST_BUTTONS:
            raise ValueError("too much to draw")
        if len(json.dumps(data := message.get("data"), allow_nan=False, ensure_ascii=False).encode()) > MOST_DATA:  # a browser cannot read NaN or half a letter
            raise ValueError("too much data")
        return cls(shapes, panel, data)

    def to_json(self) -> dict[str, Any]:
        """The message again, with nothing in it that was not checked."""
        return {"shapes": [{"shape": NAMES[type(s)], **asdict(s)} for s in self.shapes], "data": self.data,
                "panel": [{"colour": colour, "parts": [{"text": p.text} if p.button is None else {"button": p.text, "id": p.button} for p in parts]} for parts, colour in self.panel]}


def _text(value: Any, longest: int = LONGEST_TEXT) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{value!r} is not text")
    value.encode()  # UnicodeEncodeError for half a letter, which the operating system could not draw
    if len(value) > longest:
        raise ValueError(f"a text has more than {longest} letters")
    return value


def _sound(value: Any) -> Any:
    """Part of a shape. What the operating system could not draw would end the overlay for everybody."""
    if isinstance(value, str):
        return _text(value)
    if not isinstance(value, (bool, int, float)) or not math.isfinite(value) or abs(value) > FARTHEST:
        raise ValueError(f"{value!r} cannot be drawn")
    return value


def _colour(value: Any) -> str:
    SHAPES["box"](0, 0, 0, 0, value)
    return value


class _Process:
    """One run of a plugin's program. Reading and writing have their own threads, so a plugin that does neither holds up nobody."""

    def __init__(self, manifest: Manifest, data_folder: Path, settings: Mapping[str, Any] | None = None) -> None:
        data_folder.mkdir(parents=True, exist_ok=True)
        self.drawing = Drawing()
        self._writing_since: float | None = None
        self._waiting: deque[bytes] = deque()
        self._state: bytes | None = None
        self._ending = False
        self._changed = threading.Condition()
        self._name = manifest.name
        with open(data_folder / "log.txt", "ab") as errors:
            # In a session of its own, so that Ctrl+C reaches only the host, which then says goodbye.
            self._program = subprocess.Popen(manifest.command, cwd=manifest.folder, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors, start_new_session=True)
        self.send({"type": "hello", "protocol": PROTOCOL, "data_folder": str(data_folder), "settings": dict(settings or {})})
        for work in (self._write, self._read):
            threading.Thread(target=work, name=f"leafpeek plugin {manifest.name}", daemon=True).start()

    @property
    def running(self) -> bool:
        return self._program.poll() is None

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
                except Exception as error:
                    if not told:
                        log.warning("the plugin %s sent something wrong: %s: %s", self._name, type(error).__name__, error)
                    told = True
                time.sleep(max(0.02, 4 * (time.perf_counter() - start)))  # so that a plugin that sends without pausing does not slow the core
        except (OSError, ValueError):
            pass

    def ask_to_end(self) -> None:
        self.send({"type": "goodbye"})
        with self._changed:
            self._ending = True
            self._changed.notify()

    def end(self, until: float) -> None:
        """Waits for it to end, and ends it at the given time."""
        try:
            self._program.wait(max(0.0, until - time.monotonic()))
        except subprocess.TimeoutExpired:
            log.warning("the plugin %s did not end by itself", self._name)
            try:
                os.killpg(self._program.pid, signal.SIGKILL)  # with any programs it started
            except (ProcessLookupError, PermissionError):  # it ended just now; Mac says the second
                pass
            self._program.wait()


class Running:
    """A plugin that can be turned on and off, and is started again after a crash. Only the player turns it on or off for good
    (the host writes `started`); a crash, or turning it off after too many, writes nothing."""

    def __init__(self, manifest: Manifest, data_folder: Path, subscribe: Callable[[Iterable[str]], Subscription],
                 settings: Callable[[], Mapping[str, Any]] = dict) -> None:
        """`settings` gives its current settings, with `started` and `shown`."""
        self._settings = settings
        self.manifest, self.on, self.problem = manifest, bool(settings().get("started", manifest.on)), ""
        self._subscribe = subscribe
        self._events: Subscription | None = None
        self._folder = data_folder
        self._process: _Process | None = None
        self._crashes: deque[float] = deque()
        self._start_at = self._started_at = 0.0

    @property
    def drawing(self) -> Drawing:
        process = self._process  # another thread may end it meanwhile
        return process.drawing if process else Drawing()

    def turn(self, on: bool) -> None:
        if on == self.on:
            return
        self.on, self.problem, self._start_at = on, "", 0.0
        self._crashes.clear()
        if not self.on and self._process:
            process = self._forget()
            process.ask_to_end()
            threading.Thread(target=process.end, args=(time.monotonic() + PATIENCE,)).start()  # the overlay must not wait for it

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
        process, self._process = self._process, None
        if self._events:
            self._events.end()
        self._events = None
        return process

    def step(self, now: float, state: bytes) -> None:
        if not self.on:
            return
        if self._process and (self._process.stuck or not self._process.running):
            self.crashed(now, "hangs" if self._process.stuck else "stopped")
        if self._process is None:
            if not self.on or now < self._start_at:
                return
            try:
                self._process = _Process(self.manifest, self._folder, self.own_settings())
                self._events = self._subscribe(self.manifest.events)
                self._started_at = now
            except Exception as error:  # whatever is wrong with its command must not end the host
                self.crashed(now, f"could not start: {error}")
                return
        if self.problem and now - self._started_at > STEADY:
            self.problem = ""
        for event in () if self._process.waiting > MOST_WAITING else self._events.poll():
            if event.kind == "subscription_closed":
                self.crashed(now, "is too slow for its events")
                return
            self._process.send({"type": "event", "event": {k: plain(getattr(event, k)) for k in ("kind", "session", "time", "sequence", "data")}})
        self._process.send_state(state)

    def crashed(self, now: float, why: str) -> None:
        if self._process:
            self._forget().end(0.0)
        self._crashes.append(now)
        while self._crashes[0] < now - PERIOD:
            self._crashes.popleft()
        self._start_at = now + 2 ** (len(self._crashes) - 1)
        self.problem = f"{self.manifest.title} {why}"
        if len(self._crashes) >= CRASHES:
            self.on, self.problem = False, f"{self.problem}, and was turned off"
        log.warning("%s (its log is %s)", self.problem, self._folder / "log.txt")


class Plugins:
    def __init__(self, manifests: Iterable[Manifest], data_folder: Path, subscribe: Callable[[Iterable[str]], Any],
                 settings: Callable[[str], Mapping[str, Any]] = lambda name: {}) -> None:
        """`subscribe` is the engine's. `settings` gives a plugin's current settings, by its name."""
        self.all = [Running(m, data_folder / m.name, subscribe, lambda name=m.name: settings(name)) for m in manifests]

    def step(self, now: float, state: Mapping[str, Any]) -> None:
        """Passes on what is new. Called several times a second."""
        message = json.dumps({"type": "state", **plain(state)}).encode() + b"\n"
        for plugin in self.all:
            try:
                plugin.step(now, message)
            except Exception as error:
                log.exception("the plugin %s failed", plugin.manifest.name)
                plugin.crashed(now, f"failed: {error}")

    def close(self) -> None:
        processes = [p._process for p in self.all if p._process]
        for process in processes:
            process.ask_to_end()
        until = time.monotonic() + PATIENCE
        for process in processes:
            process.end(until)
