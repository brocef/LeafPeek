"""One case more of the host's book (`tools/answers_host_loop.py`): a report of a drawn picture that an engine read, with nothing stood in for: what is answered, and what lies in the report's folder
(leafpeek/host/collecting.py, readings_file.py and leafpeek/frames/recording.py together)."""

from __future__ import annotations

import json
import shutil
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import cv2
import numpy as np

import leafpeek
from answers_host_evenings import made_picture
from leafpeek.engine.loop import Engine
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.host.collecting import TaskCollector
from leafpeek.platform.base import GameWindow, Rect, Size

CHANGES = ("created", "platform", "os")  # of a recording's header, and the first of the readings


def report(pictures: list[list[Any]], about: str, readers: list[str]) -> Any:
    """The pictures are as in `made_picture`, one a second."""
    top = Path(tempfile.mkdtemp()).resolve()
    clock, answers = [1000.0], []
    try:
        engine = Engine(PushInput(clock=lambda: clock[0]), keep_last_picture=True)
        for size, grey, bar, times in pictures:
            clock[0] += 1
            width, height = size[0] * times, size[1] * times
            pixels = cv2.cvtColor(np.frombuffer(made_picture(size, grey, bar, times), np.uint8).reshape(height, width, 4), cv2.COLOR_RGBA2BGR)
            engine.process(Observation(clock[0], GameWindow(id=7, owner="game", title="game", screen=Rect(10, 20, width, height), drawing=Size(width, height)), pixels, None))
        collector = TaskCollector(None, top / "tasks")
        collector.read_from(engine)
        collector.ask({"type": "collect", "kind": "report", "about": about, "readers": readers}, answers.append)
        collector.join(30)
        [folder] = (top / "reports").iterdir()
        header, *entries = [json.loads(line) for line in (folder / "recording.jsonl").read_text(encoding="utf-8").splitlines()]
        readings = (folder / "readings.json").read_text(encoding="utf-8")
        saved = cv2.imread(str(folder / "frames" / "000001.png"))
        found = {"answers": answers, "files": sorted(str(path.relative_to(folder)) for path in folder.rglob("*")), "header": {name: "" if name in CHANGES else value for name, value in header.items()}, "entries": entries,
                 "readings": readings.replace(json.loads(readings)["created"], ""), "same picture": bool(np.array_equal(saved, pixels))}
        return json.loads(json.dumps(found).replace(folder.name, "FOLDER").replace(leafpeek.__version__, "VERSION"))
    finally:
        shutil.rmtree(top, ignore_errors=True)


def cases() -> Iterator[tuple[str, str, dict[str, Any]]]:
    one, next_one = [[1024, 768], 90, "level-40", 1], [[1024, 768], 90, "level-41", 1]
    yield "report", "a status bar", {"pictures": [one, one], "about": "unread", "readers": ["level", "exp"]}
    yield "report", "a new level", {"pictures": [one, one, next_one], "about": "a-b", "readers": []}
    yield "report", "twice as large", {"pictures": [[[1024, 768], 90, "level-40", 2]] * 2, "about": "unread", "readers": []}
    yield "report", "nothing to read", {"pictures": [[[64, 48], 0, None, 1]], "about": "unread", "readers": []}
