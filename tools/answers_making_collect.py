"""The cases of tools/answers_making.py about `collect`. Such a case has `collect` in place of `command`; its guide is guide.yaml among its `files`. `name` and `set` are the
command's; `size` is the window's, `present` whether it is there at first. `later` lists what happens: [seconds from the beginning, one of {"type": a line},
{"size": [width, height]}, {"present": yes or no} and {"stop": true}, which is Ctrl+C]. `script` names why the first grabs give no picture; null is one with a picture. The clock
moves only when the command waits. Of a recording's first line only the notes are in the answer, since the rest is about the computer."""

from __future__ import annotations

import io
import json
import queue
import sys
from collections.abc import Iterator, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT)]

import numpy as np  # noqa: E402
from leafpeek.platform import Platform  # noqa: E402
from leafpeek.platform.base import CaptureReason, CaptureResult, Frame, FrameSource, GameWindow, Permissions, Rect, Size, WindowFinder  # noqa: E402
from leafpeek.tools import collect  # noqa: E402

BEGAN = 1000.0
ALIKE = 4  # grabs in a row that give the same picture
LIMIT = 600  # seconds of the clock after which a case is taken to wait for something that never comes


class Game(WindowFinder, FrameSource, Permissions):
    def __init__(self, case: Mapping[str, Any]) -> None:
        self.now, self.grabs = BEGAN, 0
        self.later, self.script = list(case["later"]), list(case["script"])
        self.size, self.present = tuple(case["size"]), case["present"]
        self.typed: queue.Queue[str] = queue.Queue()

    def wait(self, seconds: float) -> None:
        self.now += max(0.0, seconds)
        if self.now - BEGAN > LIMIT:
            raise RuntimeError("the case waits for something that never comes")
        stop = False
        while self.later and self.now - BEGAN >= self.later[0][0]:
            what = self.later.pop(0)[1]
            if "type" in what:
                self.typed.put(what["type"])
            self.size = tuple(what.get("size", self.size))
            self.present = what.get("present", self.present)
            stop = stop or "stop" in what
        if stop:
            raise KeyboardInterrupt

    def window(self) -> GameWindow:
        return GameWindow(id=7, owner="wine", title="MapleStory", screen=Rect(100, 50, *self.size), drawing=Size(*self.size))

    def find_game_window(self) -> GameWindow | None:
        return self.window() if self.present else None

    def refresh(self, window: GameWindow) -> GameWindow | None:
        return self.find_game_window()

    def grab(self, window: GameWindow, timeout: float) -> CaptureResult:
        self.grabs += 1
        reason = self.script.pop(0) if self.script else None
        if reason:
            return CaptureResult.failed(CaptureReason(reason), "made")
        width, height = self.size
        rows, columns, channels = np.ogrid[:height, :width, :3]
        pixels = ((self.grabs // ALIKE * 31 + rows * 7 + columns * 13 + channels * 5) % 256).astype(np.uint8)
        return CaptureResult.of(Frame(pixels=pixels, time=self.now, window=self.window()))

    def missing(self) -> str | None:
        return None


def played(case: Mapping[str, Any], folder: Path) -> tuple[int, str, str]:
    game, out = Game(case), io.StringIO()
    with mock.patch.object(collect, "datetime") as day:
        day.now.return_value = datetime(2027, 1, 15, 8)
        code = collect.collect(Platform(windows=game, frames=game, permissions=game), folder / "guide.yaml", case["name"], case["set"], game.typed, lambda: game.now, game.wait, out)
    return code, out.getvalue(), ""


def step(name: str, **other: Any) -> dict[str, Any]:
    return {"id": name, "instructions": f"Do {name}.", "window": {"width": 40, "height": 30}, "settings": {"ui_size": "ideal", "filter": True}, "duration": 3, "rate": 4, "sample": "distinct",
            **other}


def cases() -> Iterator[dict[str, Any]]:
    first, second = step("first"), step("second", settings={"ui_size": "default", "filter": False}, duration=2)
    two = [first, second]

    def case(name: str, steps: list[dict[str, Any]], *later: tuple[float, Any], guide: Any = None, files: dict[str, Any] | None = None, **other: Any) -> dict[str, Any]:
        text = guide if isinstance(guide, str) else json.dumps({"purpose": "test", "set": "building", "steps": steps, **(guide or {})})
        happens = [[at, {"type": what} if isinstance(what, str) else what] for at, what in later]
        return {"case": f"collect, {name}", "collect": True, "name": "c1", "set": None, "size": [40, 30], "present": True, "script": [], "later": happens, **other,
                "files": {"guide.yaml": {"text": text}, "data": {"folder": True}, **(files or {})}}

    listed = lambda text: {"data/collection.yaml": {"text": text}}  # noqa: E731
    all_of_it = ((1, ""), (6, ""))
    yield case("a whole guide", two, *all_of_it)
    yield case("a window of another size at first, and a step again", two, (5, {"size": [40, 30]}), (6, ""), (7, "r"), (8, ""), (13, ""), size=[32, 24])
    yield case("a window that comes later", two, (2, {"present": True}), (3, ""), (8, ""), present=False)
    yield case("a window that goes and comes", [step("first", duration=6)], (1, ""), (3, {"present": False}), (4.6, {"present": True}))
    yield case("a window that changes its size", [step("first", duration=6)], (1, ""), (3, {"size": [44, 34]}))
    yield case("a step that is skipped before it starts", two, (1, "s"), (2, ""))
    yield case("every step skipped", two, (1, "s"), (2, "S"))
    yield case("a step that is skipped while it records", two, (1, ""), (2, "s"), (3, ""))
    yield case("a step that ends early", two, (1, ""), (2, ""), (3, ""))
    yield case("other words end a step as well", two, (1, "go"), (2, "stop it"), (3, "  R  "), (4, " S "))
    yield case("a step three times", two, (1, ""), (2, "r"), (3, ""), (4, " R"), (5, ""), (9, "s"))
    yield case("typed too early", [first], (0, ""), (0, "s"), (1, "s"), (2, ""), size=[32, 24], later=[[0, {"type": ""}], [0.2, {"type": "s"}], [1, {"size": [40, 30]}], [2, {"type": ""}]])
    for at in (0.3, 2, 4.5, 6, 7.2):
        yield case(f"stopped after {at} s", two, *all_of_it, (at, {"stop": True}), later=sorted([[1, {"type": ""}], [6, {"type": ""}], [at, {"stop": True}]], key=lambda one: one[0]))
    yield case("stopped without a window", two, (3, {"stop": True}), present=False)
    yield case("captures that fail", two, (1, "s"), (2, ""), script=["minimized", "minimized"])
    yield case("captures that fail, and then stopped", two, (1, ""), (3, {"stop": True}), script=[None, "minimized", "failed"])
    yield case("captures that fail at last", [first], (1, ""), script=[None] * 11 + ["failed"] * 4)
    yield case("every picture", [step("first", sample="all")], (1, ""))
    yield case("a low threshold", [first], (1, ""), guide={"threshold": 0})
    yield case("a high threshold", [first], (1, ""), guide={"threshold": 200})
    for own in ({}, {"window": None}, {"full_screen": True}, {"settings": {"ui_size": "default", "filter": None}}, {"duration": 2.5, "rate": 0.5}, {"duration": 0.1, "rate": 10}, {"duration": 12.25, "rate": 3.3},
                {"duration": 0.00001234}, {"duration": 1234567}, {"duration": 999999.6}, {"duration": 99999.96}, {"duration": 1234.5678}, {"duration": 1e+16}, {"rate": 9.9999999}, {"rate": 11}, {"rate": 0}, {"duration": 0}, {"sample": "some"}, {"settings": {}}, {"window": {"width": 0, "height": 5}}, {"instructions": ""}, {"id": ""}):
        yield case(f"a step with {json.dumps(own)}", [{key: value for key, value in step("first", **own).items() if value is not None}], (1, ""), (30, {"stop": True}))
    yield case("two steps of one name", [first, first], *all_of_it)
    yield case("a guide that is no YAML", [], guide="steps: [")
    yield case("an empty guide", [], guide="")
    yield case("a guide without steps", [])
    yield {**case("no guide", two), "files": {"data": {"folder": True}}}
    yield case("a set of its own", two, *all_of_it, set="checking")
    yield case("no set", two, *all_of_it, set="none")
    yield case("a guide with no set", two, *all_of_it, guide={"set": "none"})
    yield case("a guide with a set that is not known", two, guide={"set": "other"})
    for name, text in (("empty", ""), ("listed there", "building:\n- c1\n- c0\n"), ("listed in the other", "building:\n- c0\nchecking:\n- c1\n- c2\n- c1\n"), ("with other sets", "zebra: [c1]\nant: {a: 1}\nchecking: []\n"),
                       ("numbers", "checking: [1, 2.5, yes, null, 2026-01-02]\n"), ("with long names", f"checking: [{'long name ' * 12}, 'yes', '12', 'a: b']\n")):
        yield case(f"a collection that is {name}", [first], (1, ""), files=listed(text))
    yield case("a recording of that name is there", two, files={"data/recordings/c1/recording.jsonl": {"text": "{}\n"}})
    yield {**case("no name given", [first], (1, "")), "name": None}
