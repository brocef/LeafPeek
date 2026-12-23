"""Plugins in the host's own Python, for a Python that starts no thread and no program, as in a browser (design section 12.5).

A plugin's `main.py` is the same file that runs as a program elsewhere (docs/plugins.md, "In the host's own Python")."""

from __future__ import annotations

import contextlib
import gc
import io
import json
import logging
import runpy
import sys
import traceback
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import Any

import leafpeek
from leafpeek import plugin as library
from leafpeek.host import plugins as bridge
from leafpeek.host.hide import Hide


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
        file = manifest.command[1]
        started()
        self._call(lambda: self._load(manifest.folder / file))
        if self._plugin is None:
            self._over(f"stopped with exit code 0, since {file} never called Plugin.run()")
        self.send({"type": "hello", "protocol": bridge.PROTOCOL, "leafpeek": leafpeek.__version__, "data_folder": str(data_folder), "settings": dict(settings or {})})

    def _load(self, file: Path) -> None:
        """Runs the plugin's file. `Plugin.run()` in it hands the plugin over and returns."""
        before, library._take = library._take, self._taken
        try:
            runpy.run_path(str(file), run_name="__main__")
        finally:
            library._take = before

    def _taken(self, plugin: library.Plugin) -> None:
        if self._plugin is not None:
            raise RuntimeError("Plugin.run() was called a second time; one file runs one plugin")
        self._plugin, plugin._out = plugin, self._out

    def _call(self, work: Callable[[], object]) -> None:
        """Runs code of the plugin, unless it has ended. An error that would end its program ends the run, and is told in its log as Python
        tells it."""
        if self._how is not None:
            return
        code: Any = None
        with self._its_streams():
            try:
                work()
            except SystemExit as error:
                code = 0 if error.code is None else error.code
                if not isinstance(code, int):  # as Python does with sys.exit("why")
                    self._print(f"{code}\n")
                    code = 1
            except Exception:
                self._print(traceback.format_exc())
                code = 1
        if code is not None:
            self._over(f"stopped with exit code {code}")

    @contextlib.contextmanager
    def _its_streams(self) -> Iterator[None]:
        """While code of the plugin runs, what it prints goes to its log, and there is nothing for it to read."""
        before = sys.stdin, sys.stdout, sys.stderr
        sys.stdin, sys.stdout, sys.stderr = io.TextIOWrapper(io.BytesIO()), self._stream, self._stream
        try:
            yield
        finally:
            sys.stdin, sys.stdout, sys.stderr = before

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

    def how_it_ended(self) -> str:
        return self._how or "still running"

    def send(self, message: Mapping[str, Any]) -> None:
        self._receive(json.dumps(message))

    def _receive(self, message: str | bytes) -> None:
        """Through JSON, as for a program, so that the plugin gets values of its own."""
        self._call(lambda: self._plugin.receive(json.loads(message)))

    def send_state(self, message: bytes) -> None:
        self._receive(message)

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
