"""LeafPeek's whole host with its three plugins, driven one step at a time by worker.js. It runs the same in regular Python, which the comparison uses."""
import gc
import json
import logging
import platform
import sys
import time

import cv2
import numpy as np

from leafpeek.engine.inputs import PushInput, system_of
from leafpeek.host import early, logs
from leafpeek.host.driven import DrivenHost


class Reader:
    def __init__(self, folder: str) -> None:
        logging.basicConfig(level=logging.WARNING, handlers=[logs.ToStandardError()])  # the browser's console
        early.hold(echo=False)  # what is logged while the host is made reaches its log too
        self.frames = PushInput(most_waiting=1)
        self.host = DrivenHost(self.frames, folder, browser=True)
        self._last: np.ndarray | None = None  # the last picture, for when the shared window does not change
        self._told, self._read_ms = "", 0.0
        self._gc_ms, self._gc_began = 0.0, 0.0
        gc.callbacks.append(self._cleaning)  # how long Python cleans up its memory
        take = self.host.engine._take

        def timed(find):
            began = time.perf_counter()
            try:
                return take(find)
            finally:
                self._read_ms = (time.perf_counter() - began) * 1000

        self.host.engine._take = timed  # the time to read a picture, without the plugins
        self.host.start()
        self.host.step()

    def _cleaning(self, phase: str, info: dict) -> None:
        if phase == "start":
            self._gc_began = time.perf_counter()
        else:
            self._gc_ms += (time.perf_counter() - self._gc_began) * 1000

    def shared_from(self, browser: str) -> None:
        """What the page says about the browser, which ends with " on " and its system: the letters of the game are that system's."""
        self.frames.pictures_from = system_of(browser)

    def picture(self, rgba, width: int, height: int) -> str:
        pixels = np.frombuffer(rgba, np.uint8).reshape(height, width, 4)
        self._last = None
        try:
            self._last = self.frames.submit(cv2.cvtColor(pixels, cv2.COLOR_RGBA2BGR))
        except ValueError as error:
            return self.step(f"LeafPeek refused a picture of {width} × {height}: {error}")
        return self.step()

    def again(self) -> str:
        """The shared window did not change: its last picture still holds."""
        if self._last is not None:
            self.frames.submit(self._last, again=True)
        return self.step()

    def step(self, problem: str | None = None) -> str:
        """One step of the host. The view is given only when it changed."""
        began = time.perf_counter()
        self._read_ms = 0.0
        self.host.step()
        plugins = (time.perf_counter() - began) * 1000 - self._read_ms
        found = self.host.view()
        scale = found["scale"] if found["status_bar"] is not None else None  # of the game's interface; the view keeps the last one known
        view = json.dumps(found, allow_nan=False)
        new, self._told = view != self._told, view
        cleaned, self._gc_ms = self._gc_ms, 0.0
        return json.dumps({"ms": self._read_ms, "plugins": plugins, "gc": cleaned, "scale": scale, "problem": problem, "view": view if new else None})

    def send(self, message: str) -> str:
        """What was clicked or typed on the page, answered as `leafpeek run` answers it."""
        try:
            self.host.send(json.loads(message))
        except ValueError as error:
            return json.dumps({"taken": False, "reason": str(error)})
        return json.dumps({"taken": True})


def versions() -> str:
    return json.dumps({"python": platform.python_version(), "system": sys.platform, "numpy": np.__version__, "opencv": cv2.__version__})
