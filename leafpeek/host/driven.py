"""A host that its owner drives step by step, for a Python that starts no thread and no program, as in a browser (design section 12.5;
docs/displays.md, "Without threads"). Its plugins run in the same Python: `DrivenHost` is the host, `SamePython` one run of a plugin.

A plugin's `main.py` is the same file that runs as a program elsewhere (docs/plugins.md, "In the host's own Python")."""

from __future__ import annotations

import contextlib
import gc
import io
import json
import logging
import re
import runpy
import sys
import threading
import traceback
from collections import deque
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

import leafpeek
from leafpeek import plugin as library
from leafpeek.host import plugins as bridge
from leafpeek.engine.inputs import BROWSER_RATE, RATE, FrameInput, PushInput
from leafpeek.host.hide import Hide
from leafpeek.host.host import Host


log = logging.getLogger(__name__)
PACKAGE = Path(leafpeek.__file__).parent
PLACE = re.compile(r'  File "(.+)", line ([0-9]{1,6}), in ')  # of a traceback
# LeafPeek's own files, as a traceback names them. An error's message can hold a line that looks like a place, with whatever the plugin read as its file.
OWN = {str(path): path.relative_to(PACKAGE).as_posix() for path in PACKAGE.rglob("*.py")}
MOST_HANDED = 4000  # bytes of what a page hands a plugin, as JSON text
PLACES = 10  # the last ones, where it broke


class _Printed(io.RawIOBase):
    """What a plugin prints, as bytes: each line goes to its log. At most LINE_BYTES of a line are kept, as for a program."""

    def __init__(self, run: SamePython) -> None:
        super().__init__()
        self._run, self._line, self._cut = run, b"", False

    def writable(self) -> bool:
        return True

    def write(self, data: Any) -> int:
        first, *rest = bytes(data).split(b"\n")
        self._add(first)
        for part in rest:
            self._end_line()
            self._add(part)
        return len(data)

    def _add(self, part: bytes) -> None:
        room = bridge.LINE_BYTES - len(self._line)
        self._line, self._cut = self._line + part[:room], self._cut or len(part) > room

    def _end_line(self) -> None:
        line, cut, self._line, self._cut = self._line, self._cut, b"", False  # begun anew first: writing the line may print another
        self._run._their_line(line, cut)

    def finish(self) -> None:
        """The run is over: a line without an end is written too."""
        if self._line:
            self._end_line()


class SamePython(bridge._Process):
    """One run of a plugin in the host's own Python: its file is loaded, and then called with each message. Nothing here waits or starts
    anything. What reads a drawing, checks it and refuses it is the same code as for a program (`_Process`)."""

    def __init__(self, manifest: bridge.Manifest, data_folder: Path, settings: Mapping[str, Any] | None = None, log_file: logging.Handler | None = None,
                 started: Callable[[], object] = lambda: None, tasks_folder: Path | None = None,
                 on_collect: Callable[[dict[str, Any]], object] = lambda message: None, pictures_from: str | None = None, hide: Hide | None = None) -> None:
        """As for a program. Nothing can be collected here, so `tasks_folder` and `pictures_from` are passed over."""
        if not (len(manifest.command) == 2 and manifest.command[0] == sys.executable and manifest.command[1].endswith(".py")):
            raise ValueError("where LeafPeek starts no programs, a plugin's command must be [python, <file>.py]")
        self._prepare(manifest, data_folder, log_file, on_collect, hide)
        self._how: str | None = None  # how it ended, once it has
        self._plugin: library.Plugin | None = None
        self._out = io.StringIO()  # the plugin's messages, in place of a program's standard output
        self._printed = _Printed(self)
        self._stream = io.TextIOWrapper(self._printed, encoding="utf-8", errors="replace", newline="\n", write_through=True)
        self._real: tuple[int, Any, Any] | None = None  # while its code runs: on which thread, and the standard output and error of before
        self._places: deque[str] = deque(maxlen=PLACES)  # in LeafPeek's own files, out of the tracebacks it printed in this call
        self._writing: set[int] = set()  # the threads that are writing a line of its output into its log
        self._level, self._handlers = logging.WARNING, []  # its own of Python's root logger, which begins as in a new program
        self._held: list[BaseException] | None = None  # a list once the host stops, for what would end that too early (`_call`)
        file = manifest.command[1]
        started()
        self._call(lambda: self._load(manifest.folder / file))
        if self._plugin is None:
            self._over(f"stopped with exit code 0, since {file} never called Plugin.run()")
        self.send({"type": "hello", "protocol": bridge.PROTOCOL, "leafpeek": leafpeek.__version__, "data_folder": str(data_folder), "settings": dict(settings or {})})

    def _load(self, file: Path) -> None:
        """Runs the plugin's file. `Plugin.run()` in it hands the plugin over and returns. A file may end with `sys.exit(plugin.run())`: a
        program comes to that exit only when the plugin is over, so here it only means that the file is loaded."""
        before, library._take = library._take, self._taken
        try:
            runpy.run_path(str(file), run_name="__main__")
        except SystemExit as error:
            if self._plugin is None or error.code not in (None, 0):
                raise
        finally:
            library._take = before

    def _taken(self, plugin: library.Plugin) -> None:
        if self._plugin is not None:
            raise RuntimeError("Plugin.run() was called a second time; one file runs one plugin")
        self._plugin, plugin._out = plugin, self._out

    def _call(self, work: Callable[[], object]) -> None:
        """Runs code of the plugin, unless it has ended. An error that would end its program ends the run, and is told in its log as Python
        tells it. What is no error of the plugin, such as Ctrl+C, is passed on; while the host stops, only once every plugin had its end."""
        if self._how is not None:
            return
        code: Any = None
        self._places.clear()
        with self._its_streams(), self._its_logging():
            try:
                work()
            except SystemExit as error:
                code = 0 if error.code is None else error.code
                if not isinstance(code, int):  # as Python does with sys.exit("why")
                    self._print(f"{code}\n")
                    code = 1
                code = int(code)  # sys.exit(True) is 1
            except Exception:
                self._print(traceback.format_exc())
                code = 1
            except BaseException as error:
                if self._held is None:
                    raise
                self._held.append(error)
        written = self._out.getvalue()
        self._out.seek(0)
        self._out.truncate()
        for line in written.split("\n")[:-1]:
            self._read_line((line.encode() + b"\n")[:bridge.LONGEST])
        if self._places:  # its own log stays in the browser's memory; a page that reports a problem can take the places out of this line, so keep its words
            log.warning("the plugin %s broke at %s", self._name, " ".join(self._places))
        if code is not None:
            self._over(f"stopped with exit code {code}")

    @contextlib.contextmanager
    def _its_streams(self) -> Iterator[None]:
        """While code of the plugin runs, what it prints goes to its log, and there is nothing for it to read."""
        before = sys.stdin, sys.stdout, sys.stderr
        self._real = threading.get_ident(), sys.stdout, sys.stderr
        sys.stdin, sys.stdout, sys.stderr = io.TextIOWrapper(io.BytesIO()), self._stream, self._stream
        try:
            yield
        finally:
            sys.stdin, sys.stdout, sys.stderr = before
            self._real = None

    @contextlib.contextmanager
    def _its_logging(self) -> Iterator[None]:
        """While the plugin's code runs, Python's root logger has the level and the handlers that this plugin gave it, and no others: one
        plugin's `logging.basicConfig()` would otherwise do nothing or take the lines of the others and of LeafPeek, and with `force=True`
        it would close the handlers of the program that drives the host."""
        root = logging.getLogger()
        level, handlers = root.level, root.handlers
        root.handlers = self._handlers
        root.setLevel(self._level)
        try:
            yield
        finally:
            self._level, self._handlers = root.level, root.handlers
            root.handlers = handlers
            root.setLevel(level)

    def _their_line(self, chunk: bytes, cut: bool) -> None:
        """The real standard error is back meanwhile, so that a log that cannot be written is told there. The line saying so can still come
        back through Python's logging, when the plugin sends that to its own output. It is dropped then: this thread holds the lock."""
        me = threading.get_ident()
        if me in self._writing:
            return
        self._writing.add(me)
        now = sys.stdout, sys.stderr
        real = self._real if self._real is not None and self._real[0] == me else None  # another thread leaves the streams alone
        try:
            if real is not None:
                _, sys.stdout, sys.stderr = real
            super()._their_line(chunk, cut)
            if (place := PLACE.match(chunk.decode("utf-8", "replace"))) and (name := OWN.get(place[1])):
                self._places.append(f"{name}:{place[2]}")
        finally:
            self._writing.discard(me)
            if real is not None:
                sys.stdout, sys.stderr = now

    def _print(self, text: str) -> None:
        """Past the plugin's own stream, which the plugin may have closed."""
        self._printed.write(text.encode("utf-8", "replace"))

    def _over(self, how: str) -> None:
        """Every end of a run comes through here, and only the first counts: all it printed is in its log, and nothing here holds the
        plugin any more. `end` then has Python free it."""
        if self._how is not None:
            return
        self._how = how
        self._printed.finish()
        self._plugin = None
        self._handlers = []
        self.output_ended.set()

    def aside(self, work: Callable[[], object], name: str | None, daemon: bool) -> None:
        """Done at once: there is nothing to wait for."""
        work()

    @property
    def running(self) -> bool:
        return self._how is None

    @property
    def stuck(self) -> bool:
        """Never: a plugin that does not return holds up the host too, which cannot tell."""
        return False

    @property
    def settled(self) -> bool:
        """Always: between two calls nothing of it goes on."""
        return True

    def how_it_ended(self) -> str:
        return self._how or "still running"

    def send(self, message: Mapping[str, Any]) -> None:
        self._receive(json.dumps(message))

    def _receive(self, message: str | bytes) -> None:
        """Through JSON, as for a program, so that the plugin gets values of its own."""
        self._call(lambda: self._plugin.receive(json.loads(message)))

    def send_state(self, message: bytes) -> None:
        """The last message of a step. The newest drawing is checked now, whatever is left of the limits, which are for output that comes by itself."""
        self._receive(message)
        self._check_once(last=True)

    def ask_to_end(self) -> None:
        """Its goodbye: it saves now."""
        self._call(lambda: self._plugin.finish())
        self._over("stopped with exit code 0")

    def end(self, until: float) -> bool:
        """Ends it if it still runs. Then what it leaves behind is freed: its names point at each other, so without this a database that it
        had open would stay locked until Python next cleans up."""
        self._over("was ended")
        gc.collect()
        return False


class DrivenHost(Host):
    """A host whose owner does the stepping: `start`, `step` as often as wanted, `stop`, from one thread. Between two calls nothing of it runs.
    `send`, `view` and the input's `submit` stay as they are, and may come from any thread.

    The owner trusts the plugins as its own code, and one that never returns holds it up. While no picture comes, it steps at least once
    a second, or notices, ages and the restart of a crashed plugin come late.

    The owner also takes the pictures, so the pace is its own to keep: at most `pictures_per_second` of `core_settings`, which the view's
    `settings` have too, looked at again before each picture."""

    _runs_as = SamePython
    _pause = staticmethod(lambda seconds: None)

    @staticmethod
    def _usual_rate(frames: FrameInput, browser: bool) -> int | None:
        return BROWSER_RATE if browser else RATE

    def __init__(self, frames: PushInput, folder: str | Path, plugins: Iterable[str | Path] = (), browser: bool = False, **more: Any) -> None:
        """As `Host`, without `icons`, `collector` and `development`, which start threads (ValueError). `frames` is a `PushInput`: the others
        wait for their pictures (TypeError). `PushInput(most_waiting=1)` always gives a step the newest picture."""
        for name in ("icons", "collector", "development"):
            if more.get(name) is not None:
                raise ValueError(f"a host without threads takes no {name}, which would start one")
        if not isinstance(frames, PushInput):
            raise TypeError(f"a host without threads takes its pictures from a PushInput, not {type(frames).__name__}, which waits for them")
        self._pictures, self._stage = frames, "made"  # then "started", then "stopped"
        super().__init__(frames, folder, plugins, browser, **more)

    def start(self) -> None:
        """Opens the core's log and the input. No picture is read and no plugin started before the first step. RuntimeError a second time."""
        if self._stage != "made":
            raise RuntimeError("a host runs only once; make a new one")
        self._stage = "started"
        super().start()

    def _begin_running(self) -> None:
        self._pictures.open()

    def step(self, look: bool = True) -> None:
        """Reads the next waiting picture, if there is one (with `look=False` it does not look for one, nor for whether they stopped), then handles what displays sent, looks at the settings files, passes on the
        engine's news, and gives each plugin its events and the state. `view()` then has everything new. An error is logged, and the next
        step is tried. RuntimeError when the host is not running."""
        if self._stage != "started":
            raise RuntimeError("the host is not running: call start() first, once" if self._stage == "made" else "the host has stopped")
        if look:
            self.engine._take(self._pictures.poll)
        self._one_step()

    def hand(self, plugin: str, data: str) -> bool:
        """Hands a plugin something to show that the owner has from elsewhere, as JSON text of at most MOST_HANDED bytes. The plugin gets it at once (`Plugin.on_handed`), and it lies in
        memory alone: LeafPeek writes it into no log and no file. False, and the plugin gets nothing, when it is larger or no JSON, or when no plugin of this name runs."""
        found = self._by_name.get(plugin)
        if found is None or self._stage != "started" or len(data) > MOST_HANDED or len(data.encode("utf-8", "replace")) > MOST_HANDED:
            return False
        try:
            value = json.loads(data)
        except (ValueError, RecursionError):
            return False
        return found.hand(value)

    def stop(self) -> None:
        """Handles what displays sent before it, lets each plugin save, and closes the logs. A second call does nothing. A Ctrl+C in a
        plugin's code is raised at the end, when all of that is done."""
        if self._stage == "stopped":
            return
        self._stage, held = "stopped", []
        for run in filter(None, (plugin._process for plugin in self._plugins.all)):
            run._held = held
        super().stop()
        if held:
            raise held[0]
