"""The core and the plugins for one player, with any number of displays, or none (design section 12.5, docs/displays.md)."""

from __future__ import annotations

import logging
import queue
import threading
import time
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import leafpeek.plugins
from leafpeek.engine.inputs import FrameInput
from leafpeek.engine.loop import Engine
from leafpeek.helpers import BUILT_IN
from leafpeek.host import plugins as bridge

log = logging.getLogger("leafpeek")
INTERVAL = 0.1  # seconds between two messages with the state to the plugins
SIZES = (0.6, 2.5)  # the smallest and largest text, compared with the usual size
PANEL = Path(__file__).with_name("web") / "panel.html"


class Host:
    """`view()` and `send()` can be called from any thread."""

    def __init__(self, frames: FrameInput, folder: str | Path, plugins: Iterable[str | Path] = (), browser: bool = False) -> None:
        """Everything it writes is in `folder`. `plugins` are folders with more plugins. `browser` says that the pictures come through a
        browser's screen sharing."""
        self.folder = Path(folder).expanduser().absolute()  # a plugin runs in a folder of its own
        manifests = bridge.find([Path(leafpeek.plugins.__file__).parent, *(Path(p).expanduser().absolute() for p in plugins)])
        self.engine = Engine(frames=frames, helpers=BUILT_IN, learn=self.folder / "items", browser=browser)
        self._plugins = bridge.Plugins(manifests, self.folder / "plugin-data", self.engine.subscribe)
        self._by_name = {p.manifest.name: p for p in self._plugins.all}
        self._events = self.engine.subscribe(("problem", "capture_resumed"))
        self._notice, self._text_size, self._scale = "", 1.0, 1
        self._messages: queue.SimpleQueue[Mapping[str, Any]] = queue.SimpleQueue()
        self._changed, self._stopped = threading.Event(), threading.Event()
        self._thread = threading.Thread(target=self._run, name="leafpeek host", daemon=True)

    def start(self) -> None:
        self.engine.start()
        self._thread.start()

    def stop(self) -> None:
        """Plugins have 2 seconds to save."""
        self._stopped.set()
        self._changed.set()
        if self._thread.is_alive():
            self._thread.join()
        self._plugins.close()
        self.engine.stop()

    def view(self) -> dict[str, Any]:
        """What every display shows now, as JSON can hold it. Places are in pixels of the picture."""
        areas = self.engine.state.areas()
        return {"picture": self.engine.state.picture, "scale": self._scale, "status_bar": areas["exp_text"].y if "exp_text" in areas else None, "notice": self._notice,
                "plugins": [{"name": p.manifest.name, "title": p.manifest.title, "on": p.on, "problem": p.problem, **p.drawing.to_json()} for p in self._plugins.all]}

    def send(self, message: Mapping[str, Any]) -> None:
        """What somebody did at a display: `click` with `plugin` and `id`, `turn` with `plugin` and `on`, or `text_size` with `size`. ValueError for anything else."""
        kind = message.get("type") if isinstance(message, Mapping) else None
        if kind in ("click", "turn") and not (isinstance(message.get("plugin"), str) and message["plugin"] in self._by_name):
            raise ValueError(f"there is no plugin {message.get('plugin')!r}")
        size = message.get("size") if kind == "text_size" else None
        if not (kind == "click" and isinstance(message.get("id"), str) and len(message["id"]) <= bridge.LONGEST_TEXT or kind == "turn" and isinstance(message.get("on"), bool)
                or kind == "text_size" and isinstance(size, (int, float)) and 0 < size < 1000):
            raise ValueError(f"a display cannot send {message!r}")
        self._messages.put(dict(message))
        self._changed.set()

    def page(self, plugin: str) -> Path:
        """The HTML file that shows a plugin: its own, or the one for every plugin."""
        own = self._by_name[plugin].manifest.folder / "web" / "index.html"
        return own if own.exists() else PANEL

    def _run(self) -> None:
        while not self._stopped.is_set():
            try:
                self._step(time.monotonic())
            except Exception:  # nothing may end the host
                log.exception("the host failed")
            self._changed.wait(INTERVAL)
            self._changed.clear()

    def _step(self, now: float) -> None:
        while not self._messages.empty():
            message = self._messages.get()
            if message["type"] == "click":
                self._by_name[message["plugin"]].click(message["id"])
            elif message["type"] == "turn":
                self._by_name[message["plugin"]].turn(message["on"])
            else:
                self._text_size = min(max(message["size"], SIZES[0]), SIZES[1])
        for event in self._events.poll():
            self._notice = event.data["text"] if event.kind == "problem" else ""
        areas = self.engine.state.areas()
        self._scale = max((area.scale for area in areas.values()), default=self._scale)  # without a status bar, the last one known
        self._plugins.step(now, {"time": now, "values": self.engine.state.snapshot(), "areas": bridge.areas_for_plugins(areas), "scale": self._scale, "text_size": self._text_size})
