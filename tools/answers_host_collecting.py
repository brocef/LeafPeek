"""The collector's part of the host's book (`tools/answers_host_loop.py`): what the Development plugin asks for one after the other, with a stand-in for
what records, and what is answered, logged and written each time (leafpeek/host/collecting.py)."""

from __future__ import annotations

import contextlib
import errno
import json
import logging
import os
import random
import re
import shutil
import tempfile
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from leafpeek.host import collecting

ROOT = "/data"  # what the book calls the folder in which all lies
BEGAN = datetime(2026, 12, 8, 14, 3, 12, tzinfo=timezone(timedelta(hours=-5)))
FAULTS = {"denied": errno.EACCES, "gone": errno.ENOENT, "exists": errno.EEXIST, "no folder": errno.ENOTDIR}
HEADER = {"type": "header", "format": 1}


def recording(notes: str, frames: int = 1) -> str:
    return "".join(json.dumps(one) + "\n" for one in ({**HEADER, "notes": notes}, *({"type": "frame"} for _ in range(frames))))


class Lines(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.lines: list[list[str]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append([record.levelname, record.getMessage()])


class Clips:
    """Does what the step says: `refuse`, `raise`, or begins, and then makes the result's folder with this many pictures (`frames`)."""

    pictures_from = "mac"

    def __init__(self) -> None:
        self.told: list[Any] = []
        self.step: dict[str, Any] = {}
        self.asked: list[Any] = []

    def _begin(self, path: Path, notes: str, told: Any) -> str:
        if "raise" in self.step:
            raise RuntimeError(self.step["raise"])
        if "refuse" in self.step:
            return self.step["refuse"]
        path.mkdir()
        (path / "recording.jsonl").write_text(recording(notes, self.step.get("frames", 1)), encoding="utf-8")
        self.told.append(told)
        if "at_once" in self.step:
            told(*self.step["at_once"])
        return ""

    def capture_to(self, path: Path, notes: str, told: Any) -> str:
        self.asked.append(["capture", str(path), notes])
        return self._begin(path, notes, told)

    def record_to(self, path: Path, notes: str, longest: float, told: Any) -> str:
        self.asked.append(["record", str(path), notes, longest])
        return self._begin(path, notes, told)

    def stop_recording(self) -> bool:
        self.asked.append(["stop"])
        if "raise" in self.step:
            raise RuntimeError(self.step["raise"])
        return self.step.get("stopped", False)


class Writer:
    """In place of the real one, which writes a picture: a recording of one picture, or an error."""

    broken = ""

    def __init__(self, path: Path, notes: str, start: float, made: bool) -> None:
        self.path, self.notes = path, notes

    def __enter__(self) -> Writer:
        (self.path / "recording.jsonl").write_text(recording(self.notes), encoding="utf-8")
        if Writer.broken:
            raise OSError(Writer.broken)
        return self

    def __exit__(self, *_: object) -> None:
        pass

    def frame(self, frame: Any) -> None:
        pass


def ended(collector: collecting.TaskCollector) -> None:
    for thread in (collector._saving, collector._discarding):
        if thread is not None and thread.ident is not None:
            thread.join(20)
            assert not thread.is_alive()


def run(steps: list[dict[str, Any]]) -> list[Any]:
    # A short path: a line of the events file is cut at 300 letters, and two paths of the usual folder alone are nearly as long
    top = Path(tempfile.mkdtemp(prefix="", dir="/tmp" if os.name == "posix" else None)).resolve()
    faults: list[str] = []
    waits: list[float] = []
    clock = [BEGAN]

    def fail(source: Path, target: Path) -> None:
        if faults and (fault := faults.pop(0)):
            raise OSError(FAULTS[fault], os.strerror(FAULTS[fault]), str(source), None, str(target))

    def move(source: Path, target: Path) -> None:
        fail(source, target)
        os.rename(source, target)

    class Folder(type(top)):  # the folders of reports: `replace` of a file in them can fail
        def replace(self, target: Any) -> Any:
            fail(self, target)
            return super().replace(target)

    now = SimpleNamespace(now=lambda: SimpleNamespace(astimezone=lambda: clock[0], strftime=clock[0].strftime))
    kept = SimpleNamespace(time=1.0, window=None, pixels=None)
    engine = SimpleNamespace(kept=None, age=None)
    engine._kept_picture = lambda: engine.kept
    engine._newest_picture_age = lambda: engine.age
    handler, clips, answers = Lines(), Clips(), []
    logger = logging.getLogger("leafpeek")
    before = {name: getattr(collecting, name) for name in ("datetime", "Frame", "RecordingWriter", "readings_file", "counted", "time")}
    collecting.datetime, collecting.Frame, collecting.RecordingWriter = now, SimpleNamespace, Writer
    collecting.readings_file = lambda kept, about, readers, plugins: {"about": about, "readers": readers, "plugins": plugins}
    collecting.counted = lambda dump: (3, len(dump["readers"]))
    collecting.time = SimpleNamespace(sleep=waits.append, monotonic=before["time"].monotonic)
    level, propagates = logger.level, logger.propagate
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    outcome = []
    try:
        collector = collecting.TaskCollector(clips, Folder(top / "tasks"))
        collector._move = move
        written = 0
        for step in steps:
            clips.step = step
            faults[:] = step.get("faults", [])
            Writer.broken = step.get("broken", "")
            clock[0] += timedelta(seconds=step.get("later", 0))
            if "make" in step:
                for name, content in step["make"].items():
                    path = top / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.mkdir(exist_ok=True) if content is None else path.write_bytes(content.encode())
            if "remove" in step:
                path = top / step["remove"]
                shutil.rmtree(path) if path.is_dir() else path.unlink()
            if "engine" in step:
                engine.kept, engine.age = kept if step["engine"]["kept"] else None, step["engine"]["age"]
                collector.read_from(engine)
            if "plugins" in step:
                collector.hear(lambda said=step["plugins"]: said)
            if "tell" in step:
                number, status, text = step["tell"]
                clips.told[number](status, text)
            if step.get("close"):
                collector.close()
            if step.get("end"):
                collector.end()
            if "ask" in step:
                collector.ask(step["ask"], answers.append)
            ended(collector)
            events = top / "tasks" / "events.jsonl"
            lines = events.read_text(encoding="ascii").splitlines() if events.is_file() else []
            files = sorted(str(path.relative_to(top)) for path in top.rglob("*"))
            small = {str(path.relative_to(top)): path.read_text(encoding="utf-8", errors="replace") for path in sorted(top.rglob("*")) if path.name in (".last", "readings.json") and path.is_file()}
            outcome.append({"answers": list(answers), "log": list(handler.lines), "asked": list(clips.asked), "events": lines[written:], "waits": list(waits),
                            "files": files, "small": small})
            written = len(lines)
            for one in (answers, handler.lines, clips.asked, waits):
                one.clear()
    finally:
        logger.removeHandler(handler)
        logger.setLevel(level)
        logger.propagate = propagates
        for name, value in before.items():
            setattr(collecting, name, value)
        shutil.rmtree(top, ignore_errors=True)
    # The numbers of errors differ from system to system, and in a browser
    text = json.dumps(outcome).replace(json.dumps(str(top))[1:-1], ROOT)
    return json.loads(re.sub(r"\[Errno \d+\]", "[Errno]", text))


def ask(**message: Any) -> dict[str, Any]:
    return {"ask": {"type": "collect", **message}}


def capture(task: Any = "t", amount: Any = 2, **step: Any) -> dict[str, Any]:
    return {**ask(kind="capture", task=task, amount=amount), **step}


def record(seconds: Any = 60, task: Any = "t", amount: Any = 2, **step: Any) -> dict[str, Any]:
    return {**ask(kind="record", task=task, amount=amount, seconds=seconds), **step}


def discard(name: Any = "t-1", task: Any = "t", amount: Any = 2, **step: Any) -> dict[str, Any]:
    return {**ask(kind="discard", task=task, amount=amount, name=name), **step}


def report(about: Any = "level", readers: Any = ("level_badge",), **step: Any) -> dict[str, Any]:
    return {**ask(kind="report", about=about, readers=list(readers) if isinstance(readers, tuple) else readers), **step}


def results(*names: str, notes: str | None = None, frames: int = 1) -> dict[str, Any]:
    return {f"tasks/{name.split('-')[0]}/{name}/recording.jsonl": recording(notes or f"task {name.split('-')[0]}", frames) for name in names}


def saved(number: int, name: str = "t-1") -> dict[str, Any]:
    return {"tell": [number, "saved", f"saved {name}"]}


WITH_PICTURE = {"engine": {"kept": True, "age": 0.1}}
HALF = "\ud83d"
SEQUENCES: dict[str, list[dict[str, Any]]] = {
    "a picture is saved": [capture(), saved(0), capture(), saved(1, "t-2"), capture(), saved(2, "t-3")],
    "saved at once": [capture(at_once=["saved", "saved t-1"]), capture(amount=1, at_once=["failed", "the disk is full"])],
    "a recording": [record(), {"tell": [0, "started", "recording"]}, record(30.5), {**ask(kind="stop", task="t"), "stopped": True}, saved(0), ask(kind="stop"), ask(kind="stop", task=7),
                    ask(kind="stop", task=HALF)],
    "a recording that breaks": [{**ask(kind="stop", task="t"), "raise": "broken"}, {**ask(kind="stop"), "raise": "broken"}, {"end": True, "raise": "broken"}, {"end": True, "stopped": True}, {"end": True}],
    "refused by the clips": [capture(refuse="there is no picture of the game to save"), {"make": results("t-1")}, capture(refuse="no"), record(refuse="no"), capture(), saved(0, "t-2"), capture(refuse="no")],
    "clips that break": [capture(**{"raise": "broken"}), record(**{"raise": "broken – ü"}), capture()],
    "a failed one": [capture(frames=0), {"tell": [0, "failed", "the disk is full"]}, capture(), {"tell": [1, "failed", "y" * 301]}, {"tell": [1, "failed", "y" * 300]}],
    "task ids": [capture(task=task) for task in ("../x", "a/b", ".x", "X", "", "a" * 61, "a" * 60, 7, None, "-a", "0", "a-", "ä", "a\n", HALF)],
    "kinds": [ask(kind=kind, task="t", amount=1) for kind in ("delete", "", None, 7, "Capture", HALF, ["capture"])] + [{"ask": {"type": "collect"}}],
    "amounts": [capture(amount=amount) for amount in (0, 51, True, "2", None, 1.0, -1, 50, 10**30)] + [discard(amount=0), discard(amount=None, name=None), ask(kind="capture", task="t")],
    "seconds": [record(seconds) for seconds in (0, 601, True, "60", None, 0.99, 600.1, 600, 1, 1.5, float("nan"), float("inf"), 10**30)],
    "numbers": [{"make": {**results("t-1", "t-4"), "tasks/t/.t-9": None, "tasks/t/t-x": None, "tasks/t/t-7": "", "tasks/u/u-007/x": ""}}, capture(), capture(task="u"),
                {"make": {"tasks/t/discarded/t-20": None}}, capture(), {"make": {"tasks/t/.last": "30\n"}}, capture()],
    "the highest number": [{"make": {"tasks/t/.last": text}, "ask": {"kind": "capture", "task": "t", "amount": 1}, "refuse": "no"}
                           for text in ("", "x", " 12 \r\n", "1_000", "1__0", "+5", "-5", "7.0", "0x10", "é", "'", "9" * 30)] + [{"remove": "tasks/t/.last"}, {"make": {"tasks/t/.last": None}}, capture()],
    "damaged results": [{"make": {**results("t-1"), **results("t-2", notes="task u"), **results("t-3", frames=0), "tasks/t/t-4/x": "", "tasks/t/t-5/recording.jsonl": "{",
                                  "tasks/t/t-6/recording.jsonl": recording("task t")[:-1], "tasks/t/t-7/recording.jsonl": "\n" + recording("task t").replace("\"format\": 1", "\"format\": 9"),
                                  "tasks/t/t-8/recording.jsonl": recording("task t").replace("\"format\": 1", "\"format\": 9"),
                                  **results("t-9", notes="x"), "tasks/t/t-9/about.json": '{"notes": "task t"}', **results("t-10"), "tasks/t/t-10/about.json": "[]", **results("t-11"),
                                  "tasks/t/t-11/about.json": '{"notes": null}', "tasks/t/t-12/recording.jsonl": recording("task t").replace("\n", "\r\n"),
                                  "tasks/t/t-13/recording.jsonl": json.dumps({**HEADER, "notes": "task t"}) + "\n[1]\n{\"type\": \"frame\"}\n",
                                  "tasks/t/t-14/recording.jsonl": recording("task t") + "not JSON\n", "tasks/t/t-15/recording.jsonl": "", "tasks/t/t-16/recording.jsonl": "[]\n"}}, capture(amount=9)],
    "complete again": [{"make": results("t-1")}, capture(), saved(0, "t-2"), discard("t-2"), capture(), saved(1, "t-3")],
    "complete only once": [{"make": results("t-1", "t-2")}, capture(), saved(0, "t-3"), capture(amount=4), saved(1, "t-4")],
    "no events file": [{"make": {"tasks/events.jsonl": None}}, capture(), saved(0), saved(0), {"remove": "tasks/events.jsonl"}, saved(0), {"remove": "tasks/events.jsonl"},
                       {"make": {"tasks/events.jsonl": None}}, saved(0)],
    "no tasks folder": [{"make": {"tasks": "a file"}}, capture(), discard(), {"remove": "tasks"}, capture()],
    "a task that is a file": [{"make": {"tasks/t": "a file"}}, capture(), record(), discard()],
    "events that are there": [{"make": {"tasks/events.jsonl": "{}\n"}}, capture(refuse="no"), {"later": 86400, **capture(refuse="no")}],
    "a discard": [{"make": results("t-1", "t-2")}, discard("t-2"), discard("t-1", later=61), discard("t-1"), capture(), saved(0, "t-3"), discard("t-3")],
    "discards refused": [{"make": {**results("t-1", "t-2", "t-10"), "tasks/t/t-11": "a file"}}, *(discard(name) for name in ("t-1", "t-2", "t-11", "t-12", "u-1", "", None, 7, "t-", "t-1\n", "../t-1", HALF, "t-" + HALF)),
                         {"make": {"tasks/t/discarded/t-10": None}}, discard("t-10"), {"close": True}, discard("t-10")],
    "a discard while one is written": [capture(), discard("t-1"), {"make": results("t-2")}, discard("t-2"), capture(task="u"), saved(0), discard("t-2"), discard("u-1", task="u")],
    "discards that fail": [{"make": results("t-1")}, *(discard(faults=faults) for faults in (["denied"] * 5, ["gone"], ["no folder"], ["exists"], ["denied", "denied", "gone"])),
                           {"remove": "tasks/t/discarded"}, {"make": {"tasks/t/discarded": "x"}}, discard(), {"remove": "tasks/t/discarded"}, discard(faults=["denied"] * 4), capture()],
    "a discard into a file": [{"make": {**results("t-1"), "tasks/t/discarded": "x"}}, discard(), {"remove": "tasks/t/discarded"}, discard()],
    "odd numbers and names": [{"make": {"tasks/t/.last": "++5", "tasks/t/other/recording.jsonl": recording("task t"), **results("t-1")}}, capture(amount=3), saved(0, "t-2")],
    "just too old": [{"engine": {"kept": False, "age": 2.05}}, report()],
    "reports": [report(), {"engine": {"kept": False, "age": None}}, report(), {"engine": {"kept": False, "age": 2.0}}, report(), {"engine": {"kept": False, "age": 2.25}}, report(),
                {"engine": {"kept": False, "age": 63.35}}, report(), WITH_PICTURE, report(), report(), report("hover", ("player_shop", "descriptions"), later=1), report("level", ())],
    "what plugins say": [WITH_PICTURE, {"plugins": {"market_analyzer": {"at": 0.5, "reason": "row_above"}}}, report(), report("a-", ("a", "a_1", "z" * 40), broken="the disk is full")],
    "reports refused": [WITH_PICTURE, *(report(about) for about in ("Level", "", "level\n", "a" * 21, "a" * 20, 7, None, "-a", "a1", HALF)),
                        *(report(readers=readers) for readers in ("level_badge", ["r"] * 21, ["r"] * 20, ["Level_badge"], [None], ["z" * 41], ["1a"], ["a-b"], None, [], [HALF])), {"close": True}, report()],
    "a hundred reports": [WITH_PICTURE, {"make": {f"reports/{number}": None for number in range(99)}}, report(), report(), {"remove": "reports/7"}, {"make": {"reports/x": ""}}, report()],
    "reports that fail": [WITH_PICTURE, report(faults=["denied"]), report(faults=["denied"] * 5), report(faults=["exists", "gone", "no folder", "denied"]), {"remove": "reports"}, {"make": {"reports": "a file"}}, report()],
}


def cases() -> Iterator[tuple[str, str, dict[str, Any]]]:
    for name, steps in SEQUENCES.items():
        yield "collecting", name, {"steps": steps}


def random_cases(count: int, seed: int = 2) -> Iterator[tuple[str, str, dict[str, Any]]]:
    """Requests in any order, of two tasks."""
    chance = random.Random(seed)
    for number in range(count):
        steps, begun = [WITH_PICTURE], 0
        for _ in range(chance.randrange(3, 14)):
            task = chance.choice("tu")
            name = f"{task}-{chance.randrange(1, 5)}"
            kind = chance.randrange(8)
            how = chance.choice([{}, {}, {}, {"refuse": "no"}, {"raise": "broken"}, {"at_once": ["saved", "saved it"]}, {"frames": 0}])
            if kind < 3:
                steps.append({**(capture(task, chance.randrange(1, 4)) if kind else record(5, task, chance.randrange(1, 4))), **how})
            elif kind < 5:
                steps.append(discard(name, task, faults=chance.choice([[], [], ["denied"], ["denied"] * 5, ["gone"]])))
            elif kind == 5 and begun:
                steps.append({"tell": [chance.randrange(begun), chance.choice(["saved", "failed", "started"]), "so it went"]})
            elif kind == 6:
                steps.append(report(chance.choice(["level", "hover"]), later=chance.randrange(2), faults=chance.choice([[], ["denied"]])))
            else:
                steps.append({"make": results(name)})
            # Only what truly begins can be told of later, which the run itself finds out
            with contextlib.suppress(Exception):
                begun = begun_in(steps)
        yield "collecting", f"random {number}", {"steps": steps}


def begun_in(steps: list[dict[str, Any]]) -> int:
    return sum(bool(one["answers"] is not None and any(asked[0] != "stop" for asked in one["asked"]) and "refuse" not in step and "raise" not in step)
               for step, one in zip(steps, run(steps), strict=True))
