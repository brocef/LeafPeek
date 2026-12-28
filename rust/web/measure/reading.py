"""Reads pictures with LeafPeek's Python for the comparison with the reader in Rust: the status bar and the NPC shop, or the panels that a book names, in the form of an
answer book, against the clock. The same file runs on the desktop and in the browser."""

from __future__ import annotations

import dataclasses
import importlib
import json
import platform
import struct
import time
from collections.abc import Callable, Mapping, Sequence
from functools import cache
from typing import Any

import cv2
import numpy as np

from leafpeek.builtin import shop, status_bar
from leafpeek.engine import analysis
from leafpeek.engine.kept import Kept

EXTENSIONS = (status_bar.EXTENSION, shop.EXTENSION)
# Those that LeafPeek comes with, in its order (`BUILT_IN_EXTENSIONS` in `leafpeek.engine.loop`)
MODULES = ("status_bar", "gain_messages", "shop", "player_shop", "inventory", "descriptions", "minimap", "change_channel")


@cache
def extensions(panels: tuple[str, ...]) -> tuple[Any, ...]:
    """The extensions with these panels, which must be all that each of them has."""
    every = [importlib.import_module(f"leafpeek.builtin.{name}").EXTENSION for name in MODULES]
    found = tuple(one for one in every if {panel.name for panel in one.panels} & set(panels))
    if sorted(panel.name for one in found for panel in one.panels) != sorted(panels):
        raise ValueError(f"no extensions have just the panels {', '.join(panels)}")
    return found


def asked_for(panels: Sequence[str] | None) -> tuple[Any, ...]:
    return EXTENSIONS if panels is None else extensions(tuple(panels))


class Steps:
    """The time that the steps of `analyse` take, in milliseconds, under the names that Rust gives them. It puts a clock around three functions of
    `leafpeek.engine.analysis`; a step that runs inside another one counts to the outer one."""

    def __init__(self) -> None:
        self.taken: dict[str, float] = {}
        self._inside = False
        for name, step in (("decided_start", lambda *_: "size"), ("_locate", lambda *_: "search"), ("_read", lambda reader, *_: reader.panel)):
            setattr(analysis, name, self._clocked(getattr(analysis, name), step))

    def _clocked(self, function: Callable, step: Callable[..., str]) -> Callable:
        def clocked(*arguments: Any) -> Any:
            if self._inside:
                return function(*arguments)
            self._inside, start = True, time.perf_counter()
            try:
                return function(*arguments)
            finally:
                self._inside, name = False, step(*arguments)
                self.taken[name] = self.taken.get(name, 0.0) + 1000 * (time.perf_counter() - start)

        return clocked


_steps = Steps()
_kept = Kept()


def written(what: Any) -> Any:
    """As an answer book has it: objects by the names of their fields, lists for tuples, and a number with a fraction by its bits."""
    if isinstance(what, np.generic):
        what = what.item()
    if isinstance(what, float):
        return {"f64": struct.pack(">d", what).hex()}
    if dataclasses.is_dataclass(what):
        return {field.name: written(getattr(what, field.name)) for field in dataclasses.fields(what)}
    if isinstance(what, Mapping):
        return {name: written(one) for name, one in what.items()}
    if isinstance(what, (list, tuple)):
        return [written(one) for one in what]
    return what


def read(pixels: np.ndarray, how: Mapping[str, Any]) -> dict[str, Any]:
    """`how` says whether a browser sent the picture, whose letters it has, whether answers are remembered, whether to forget the earlier ones
    first, and whether the answer is wanted beside the time."""
    global _kept
    if how.get("new"):
        _kept = Kept()
    areas: dict[str, analysis.ReadArea] = {}
    unread: list[analysis.UnreadPart] = []
    _steps.taken.clear()
    start = time.perf_counter()
    readings = analysis.analyse(pixels, asked_for(how.get("panels")), areas, how["browser"], how["letters"], kept=_kept if how["remember"] else None, unread=unread)
    found: dict[str, Any] = {"milliseconds": 1000 * (time.perf_counter() - start), "steps": dict(_steps.taken)}
    if how.get("answer"):
        found["answer"] = {"readings": {name: {"value": written(one.value), "reason": one.reason} for name, one in readings.items()},
                           "areas": written(areas), "unread": written(unread)}
    return found


def from_canvas(rgba: bytes, png: bytes, height: int, width: int, how: str) -> str:
    """For the worker, which hands over a canvas's bytes. With an answer it also makes sure that they are the pixels that OpenCV finds in the file."""
    asked = json.loads(how)
    start = time.perf_counter()
    pixels = cv2.cvtColor(np.frombuffer(rgba, np.uint8).reshape(height, width, 4), cv2.COLOR_RGBA2BGR)
    around = 1000 * (time.perf_counter() - start)
    if asked.get("answer") and not np.array_equal(pixels, cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)):
        raise ValueError("the canvas has other pixels than the file")
    return json.dumps({**read(pixels, asked), "around": around})


def versions() -> dict[str, str]:
    return {"Python": platform.python_version(), "NumPy": np.__version__, "OpenCV": cv2.__version__}
