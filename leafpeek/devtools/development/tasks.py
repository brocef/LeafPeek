"""Collection tasks: the files in the repository's tasks/ folder, how far each has got, and the Development plugin's panel
(docs/recordings.md, "Collection tasks")."""

from __future__ import annotations

import math
import re
import textwrap
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from leafpeek.frames.recording import read_entries
from leafpeek.host.collecting import TASK, LONGEST
from leafpeek.plugin import Button, Row

GREEN, RED, USUAL = "#60d060", "#ff5050", "#ffe060"
SHOWN = 10.0  # seconds for which the last answer is shown
FIELDS = {"title", "work", "kind", "amount", "seconds", "delay", "instructions"}
KINDS = ("recording", "capture")


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    work: str  # the full reference of the TCW work item it is for
    kind: str  # recording or capture
    amount: int  # how many results finish it
    seconds: int  # the longest one recording lasts; 0 for a capture
    delay: int  # seconds counted down before each picture; 0 for a recording
    instructions: str

    @property
    def heading(self) -> str:
        return f"({'Recording' if self.kind == 'recording' else 'Capture'} x{self.amount}) {self.title}"


class TaskError(ValueError):
    """What is wrong with a task file, starting with the file's name."""


def _whole(entries: Mapping[str, Any], name: str, default: int, lowest: int, highest: int, wrong: Callable[[str], TaskError]) -> int:
    value = entries.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int) or not lowest <= value <= highest:
        raise wrong(f"{name} must be a whole number from {lowest} to {highest}")
    return value


def _words(entries: Mapping[str, Any], name: str, longest: int, wrong: Callable[[str], TaskError]) -> str:
    value = entries.get(name)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > longest:
        raise wrong(f"{name} must be text of 1 to {longest} letters")
    return value.strip()


def load(path: Path) -> Task:
    """One task file. TaskError says what is wrong, naming the file and the field."""
    wrong = lambda why: TaskError(f"tasks/{path.name}: {why}")  # noqa: E731
    if not TASK.fullmatch(path.stem):
        raise wrong("its name must be lowercase letters, digits and -, at most 60, then .yaml")
    try:
        entries = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as error:
        raise wrong(f"it cannot be read: {type(error).__name__}") from None
    if not isinstance(entries, Mapping):
        raise wrong("it must be a list of names and values")
    for name in sorted(map(str, entries)):
        if name not in FIELDS:
            raise wrong(f"{name} is not a field of a task (the fields are {', '.join(sorted(FIELDS))})")
    title = _words(entries, "title", 60, wrong)
    work = entries.get("work")
    if not isinstance(work, str) or not work.startswith("leafpeek.work/") or len(work) <= len("leafpeek.work/"):
        raise wrong("work must be the full reference of a work item, leafpeek.work/...")
    kind = entries.get("kind")
    if kind not in KINDS:
        raise wrong("kind must be recording or capture")
    if kind == "capture" and "seconds" in entries:
        raise wrong("seconds is only for a recording")
    if kind == "recording" and "delay" in entries:
        raise wrong("delay is only for a capture")
    amount = _whole(entries, "amount", 1, 1, 50, wrong)
    seconds = _whole(entries, "seconds", 120, 1, LONGEST, wrong) if kind == "recording" else 0
    delay = _whole(entries, "delay", 0, 0, 30, wrong) if kind == "capture" else 0
    return Task(path.stem, title, work, kind, amount, seconds, delay, _words(entries, "instructions", 1000, wrong))


def load_all(folder: Path) -> tuple[list[Task], list[str]]:
    """Every task file in the folder, in name order, and what is wrong with the others."""
    loaded, problems = [], []
    for path in sorted(folder.glob("*.yaml")):
        try:
            loaded.append(load(path))
        except TaskError as error:
            problems.append(str(error))
    return loaded, problems


def count(results: Path | None, task: str) -> int:
    """How many results of the task are in `results / task`: recordings named `<task>-<n>` with the notes `task <task>` and at
    least one picture. A folder that cannot be read is not counted."""
    if results is None:
        return 0
    name = re.compile(re.escape(task) + r"-[0-9]+")
    try:
        folders = [p for p in (results / task).iterdir() if name.fullmatch(p.name)]
    except OSError:
        return 0
    found = 0
    for folder in folders:
        try:
            entries = read_entries(folder)
            header = next(entries)
            if header.get("type") == "header" and header.get("notes") == f"task {task}" and any(e.get("type") == "frame" for e in entries):
                found += 1
        except Exception:  # not a recording, or a damaged one
            continue
    return found


def wrap(text: str, width: int = 70, most: int = 15) -> list[str]:
    """Rows of at most `width` letters, broken between words, at most `most` of them."""
    return textwrap.wrap(" ".join(text.split()), width)[:most]


def _clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02}"


class Panel:
    """The Development plugin's panel: one task at a time. `send` passes a `collect` message to the host; `now` is the time of the
    newest state, on the clock of `state.time`, which the buttons use."""

    def __init__(self, folder: Path, results: Path | None) -> None:
        self.folder, self.results = folder, results
        self.missing = not folder.is_dir()
        self.tasks, self.problems = ([], []) if self.missing else load_all(folder)
        self.counts = {t.id: count(results, t.id) for t in self.tasks}
        self.index = next((n for n, t in enumerate(self.tasks) if self.counts[t.id] < t.amount), 0)
        self.send: Callable[[dict[str, Any]], object] = lambda message: None
        self.now = 0.0
        self.due: float | None = None  # when the counted-down capture is taken
        self.recording: str | None = None  # the task being recorded, from Start Recording until its answer
        self.since: float | None = None  # when it started, once the host said so
        self.answer: tuple[str, str, float] | None = None  # the last answer's text, its colour, and when it came

    @property
    def task(self) -> Task:
        return self.tasks[self.index]

    @property
    def busy(self) -> bool:
        """Counting down or recording: the panel stays on its task."""
        return self.due is not None or self.recording is not None

    def rows(self, now: float) -> list[Row]:
        if self.missing:
            return [Row(f"No tasks folder at {self.folder}")]
        problems = [Row(text, colour=RED) for text in self.problems]
        if not self.tasks:
            return [Row("No collection tasks."), *problems]
        task, done = self.task, self.counts.get(self.task.id, 0)
        moving = [Button("Previous", self.previous), Button("Next", self.next)] if len(self.tasks) > 1 and not self.busy else []
        rows = [Row(f"Development: task {self.index + 1} of {len(self.tasks)}", *moving), *problems,
                Row(f"{task.heading}: {done} of {task.amount}", colour=GREEN if done >= task.amount else USUAL),
                *(Row(line) for line in wrap(task.instructions))]
        if self.results is None:
            rows.append(Row("LeafPeek gave this plugin no tasks folder, so it cannot collect", colour=RED))
        elif task.kind == "recording" and self.recording == task.id:
            shown = "starting the recording" if self.since is None else f"recording {_clock(now - self.since)} of {_clock(task.seconds)}"
            rows.append(Row(shown, Button("Stop Recording", self.stop)))
        elif task.kind == "recording":
            rows.append(Row(Button("Start Recording", self.start)))
        elif self.due is not None:
            rows.append(Row(f"Capture in {max(1, math.ceil(self.due - now))}", Button("Cancel", self.cancel)))
        else:
            rows.append(Row(Button("Capture", self.capture)))
        if self.answer is not None and now - self.answer[2] < SHOWN:
            rows.append(Row(self.answer[0], colour=self.answer[1]))
        return rows

    def previous(self) -> None:
        if not self.busy and self.tasks:
            self.index = (self.index - 1) % len(self.tasks)

    def next(self) -> None:
        if not self.busy and self.tasks:
            self.index = (self.index + 1) % len(self.tasks)

    def start(self) -> None:
        if self.recording is None and self.task.kind == "recording":
            self.recording, self.since = self.task.id, None
            self.send({"type": "collect", "task": self.task.id, "kind": "record", "seconds": self.task.seconds})

    def stop(self) -> None:
        if self.recording is not None:
            self.send({"type": "collect", "task": self.recording, "kind": "stop"})

    def capture(self) -> None:
        if self.due is not None or self.task.kind != "capture":
            return
        if self.task.delay:
            self.due = self.now + self.task.delay  # the countdown is the plugin's own, on the clock of state.time
        else:
            self.send({"type": "collect", "task": self.task.id, "kind": "capture"})

    def cancel(self) -> None:
        self.due = None

    def tick(self, now: float) -> None:
        """Takes the counted-down picture once it is due. Called with each new state."""
        self.now = now
        if self.due is not None and now >= self.due:
            self.due = None
            self.send({"type": "collect", "task": self.task.id, "kind": "capture"})

    def answered(self, message: Mapping[str, Any], now: float) -> None:
        """A `collected` from the host."""
        kind, status, task = message.get("kind"), message.get("status"), message.get("task")
        if kind == "stop" and status == "refused":
            return  # the stop sent at start, with nothing left to end; or Stop pressed just as the recording ended by itself
        self.answer = (str(message.get("text", "")), RED if status in ("refused", "failed") else USUAL, now)
        if kind == "record" and status == "started":
            self.since = now
        elif kind == "record":
            self.recording, self.since = None, None
        # A recording that failed part way keeps what was written before, and is counted when that holds a picture.
        if status in ("saved", "failed") and task in self.counts:
            self.counts[task] = count(self.results, task)
