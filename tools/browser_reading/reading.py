"""Reads pictures with LeafPeek's engine and writes everything that was read as text. The same file runs on the desktop and in the browser, so that
the two can be compared."""

from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import platform
import time
from collections.abc import Mapping, Set
from typing import Any

import cv2
import numpy as np
import yaml

from leafpeek.builtin import descriptions, player_shop, status_bar
from leafpeek.engine.analysis import analyse
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.loop import Engine
from leafpeek.helpers import BUILT_IN
from leafpeek.host.driven import DrivenHost

STEP = 0.5  # seconds between two pictures, on a clock of its own


def written(what: Any) -> str:
    """The same text for the same thing on every computer. An array stands as its shape, kind and checksum. NumPy's whole numbers have
    another size in a browser, so a single number is written as Python's own."""
    if isinstance(what, np.ndarray):
        return f"array {what.shape} {what.dtype} {hashlib.sha256(np.ascontiguousarray(what).tobytes()).hexdigest()}"
    if isinstance(what, np.generic):
        return written(what.item())
    if dataclasses.is_dataclass(what) and not isinstance(what, type):
        return f"{type(what).__name__}({', '.join(f'{field.name}={written(getattr(what, field.name))}' for field in dataclasses.fields(what))})"
    if isinstance(what, Mapping):
        return f"{{{', '.join(sorted(f'{written(key)}: {written(value)}' for key, value in what.items()))}}}"
    if isinstance(what, Set):
        return f"set({', '.join(sorted(map(written, what)))})"
    if isinstance(what, (list, tuple)):
        return f"[{', '.join(map(written, what))}]"
    return repr(what)


class Reader:
    """One engine over pictures that follow each other."""

    def __init__(self, browser: bool, computer: str) -> None:
        """`browser`: the pictures are read by the rules for a browser's screen sharing. `computer`: "mac" or "windows", which drew the letters."""
        self._now = 100.0
        self._frames = PushInput(clock=lambda: self._now, pictures_from=computer)
        self._engine = Engine(self._frames, helpers=BUILT_IN, browser=browser, keep_last_picture=True)

    def read(self, png: bytes) -> dict[str, str]:
        """Everything of one picture, each thing under its kind and name: "value level", "reason level", "area level", "accepted level", "events", "unread"."""
        self._now += STEP
        self._frames.submit(png)
        events = self._engine.process(self._frames.poll())
        kept = self._engine._kept_picture()
        found = {"events": written(events)}
        for name, reading in kept.readings.items():
            found |= {f"value {name}": written(reading.value), f"reason {name}": written(reading.reason)}
        found |= {f"area {name}": written(area) for name, area in kept.areas.items()}
        found["unread"] = written(self._engine.state.unread())
        return found | {f"accepted {name}": written(value) for name, value in kept.values.items()}


def differences(one: Mapping[str, str], other: Mapping[str, str]) -> list[str]:
    """The names of what is not the same in both, or stands in one only."""
    return sorted(name for name in one.keys() | other.keys() if one.get(name) != other.get(name))


_reader: Reader | None = None


@functools.lru_cache(maxsize=1)  # it is timed again and again
def _pixels(png: bytes) -> np.ndarray:
    return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def seconds(png: bytes, browser: bool, computer: str, times: int) -> list[float]:
    """How long each of so many readings of the status bar, a player's shop and the item descriptions of this picture takes. No answer is kept from one to the next."""
    pixels, taken = _pixels(png), []
    for _ in range(times):
        start = time.perf_counter()
        analyse(pixels, (status_bar.EXTENSION, player_shop.EXTENSION, descriptions.EXTENSION), {}, browser=browser, font_set="windows" if computer == "windows" else "crossover")
        taken.append(time.perf_counter() - start)
    return taken


def answer(png: bytes, how: str) -> str:
    """For the worker, which hands over texts: `how` says whether a new engine begins with this picture, and which; or how often to time it."""
    global _reader
    asked = json.loads(how)
    if "times" in asked:
        return json.dumps(seconds(png, asked["browser"], asked["computer"], asked["times"]))
    if asked["new"]:
        _reader = Reader(asked["browser"], asked["computer"])
    return json.dumps(_reader.read(png))


def versions() -> dict[str, str]:
    return {"Python": platform.python_version(), "NumPy": np.__version__, "OpenCV": cv2.__version__, "PyYAML": yaml.__version__}


def plugins(folder: str) -> dict[str, str]:
    """LeafPeek's whole host runs in this folder, with every plugin turned on. Each that started, with its problem or an empty text: nothing that it needs was left out."""
    host = DrivenHost(PushInput(most_waiting=1), folder, browser=True)
    host.start()
    for plugin in host.view()["plugins"]:
        host.send({"type": "turn", "plugin": plugin["name"], "on": True})
    host.step()
    host.step()  # tells of a plugin that ended in the first one
    found = {plugin["name"]: plugin["problem"] for plugin in host.view()["plugins"] if plugin["started"]}
    host.stop()
    return found
