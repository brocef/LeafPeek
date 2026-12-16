"""Collection tasks: the files in the repository's tasks/ folder, how far each has got, and the Development plugin's panel
(docs/recordings.md, "Collection tasks")."""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from leafpeek.devtools.development.menu import Menu
from leafpeek.frames.recording import read_entries
from leafpeek.host.collecting import LONGEST, MOST_AMOUNT, TASK, count, newest, without_task_file
from leafpeek.plugin import Button, Row

SHOWN = 10.0  # seconds for which the last answer is shown
# How long each answer from the host is waited for, on the clock of `state.time`, before the panel gives up (spec decision 1)
CAPTURE_WAIT = 30.0  # seconds a capture's answer is waited for
START_WAIT = 30.0  # seconds from Start Recording to the host's `started`
RECORDING_MARGIN = 120.0  # at least this many seconds after a recording's longest time its `saved` is waited for
DISCARD_WAIT = 60.0  # seconds a discard's answer is waited for
NO_ANSWER = "No answer from LeafPeek"  # how each red line of giving up begins
FIELDS = {"title", "work", "kind", "platform", "amount", "seconds", "delay", "instructions"}
KINDS = ("recording", "capture")
PLATFORMS = ("mac", "windows", "any")  # which computer's pictures a task is for
ONLY = {"mac": "Mac only", "windows": "Windows only"}  # in the heading of a task for one computer
COMPUTER = {"mac": "Mac", "windows": "Windows"}  # in "Not shown: 1 task for Mac"
FROM = {"mac": "a Mac", "windows": "Windows"}  # in "No collection tasks for pictures from a Mac."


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
    platform: str = "any"  # mac, windows or any: which computer's pictures it is for

    @property
    def heading(self) -> str:
        only = f", {ONLY[self.platform]}" if self.platform in ONLY else ""
        return f"({'Recording' if self.kind == 'recording' else 'Capture'} x{self.amount}{only}) {self.title}"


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
    platform = entries.get("platform", "any")
    if platform not in PLATFORMS:  # True, 1, "Mac" and "" are none of the three
        raise wrong("platform must be mac, windows or any")
    amount = _whole(entries, "amount", 1, 1, MOST_AMOUNT, wrong)
    seconds = _whole(entries, "seconds", 120, 1, LONGEST, wrong) if kind == "recording" else 0
    delay = _whole(entries, "delay", 0, 0, 30, wrong) if kind == "capture" else 0
    return Task(path.stem, title, work, kind, amount, seconds, delay, _words(entries, "instructions", 1000, wrong),
                platform)


def load_all(folder: Path) -> tuple[list[Task], list[str]]:
    """Every task file in the folder, in name order, and what is wrong with the others."""
    loaded, problems = [], []
    for path in sorted(folder.glob("*.yaml")):
        try:
            loaded.append(load(path))
        except TaskError as error:
            problems.append(str(error))
    return loaded, problems


def pictures_from(message: Mapping[str, Any]) -> str | None:
    """The computer the game's pictures come from, as a `hello` gives it: "mac" or "windows", or None when not known."""
    value = message.get("pictures_from")
    return value if value in ("mac", "windows") else None


def steps(text: str) -> list[str]:
    """The instructions as rows, one per step: a line that begins a step ("1." or "-") begins a new row, and every other line
    break is a space. Nothing is cut: the overlay wraps each row to the card's width."""
    parts = re.split(r"\n\s*(?=\d+\.\s|-\s)", text.strip())
    return [joined for part in parts if (joined := " ".join(part.split()))]


def line(*parts: str | Button, tone: str = "neutral") -> Row:
    """A row of the panel: in a tone, and wrapped by the overlay when it is too long for one line."""
    return Row(*parts, tone=tone, wrap=True)


def about_result(path: Path) -> str:
    """What the confirmation of a discard says of a result: its pictures, and a recording's length."""
    try:
        frames, last = 0, 0.0
        for entry in read_entries(path):
            if entry.get("type") == "frame":
                frames += 1
            if entry.get("type") != "header":
                last = float(entry.get("t", last))
    except Exception:  # not a recording, or a damaged one
        return "(cannot be read)"
    if frames <= 1:
        return f"({frames} picture{'' if frames == 1 else 's'})"
    return f"({_clock(last)}, {frames} pictures)"


def _clock(seconds: float) -> str:
    seconds = max(0, int(seconds))
    return f"{seconds // 60}:{seconds % 60:02}"


class Panel:
    """The Development plugin's panel: one task at a time. `send` passes a `collect` message to the host; `now` is the time of the
    newest state, on the clock of `state.time`, which the buttons use. `pictures_from` is the computer the game's pictures come
    from, "mac" or "windows": only the tasks that fit it are listed, and the others are counted. When it is None (not known),
    or any other value, every task is listed. With a results folder (the host lets it collect), the Report menu is the first row."""

    def __init__(self, folder: Path, results: Path | None, pictures_from: str | None = None) -> None:
        if pictures_from not in ("mac", "windows"):
            pictures_from = None  # any other value is treated as not known
        self.folder, self.results, self.pictures_from = folder, results, pictures_from
        self.missing = not folder.is_dir()
        self.every, self.problems = ([], []) if self.missing else load_all(folder)
        fits = lambda task: pictures_from is None or task.platform in ("any", pictures_from)  # noqa: E731
        self.tasks = [task for task in self.every if fits(task)]  # the ones listed: Previous and Next move among them
        self.hidden: dict[str, int] = {}  # how many tasks are not listed, by the computer they are for
        for task in self.every:
            if not fits(task):
                self.hidden[task.platform] = self.hidden.get(task.platform, 0) + 1
        self.counts = {t.id: count(results, t.id) for t in self.tasks}
        self.last = {t.id: newest(results, t.id) for t in self.tasks}  # each task's newest result, which Discard Last offers
        # Result folders with no task file, worked out once, when the plugin starts: they can be out of date while it runs.
        self.leftovers = 0
        if results is not None and not self.missing:
            try:
                self.leftovers = len(without_task_file(results, folder))
            except OSError:
                pass
        self.index = next((n for n, t in enumerate(self.tasks) if self.counts[t.id] < t.amount), 0)
        self.send: Callable[[dict[str, Any]], object] = lambda message: None
        self.now = 0.0
        self.due: float | None = None  # when the counted-down capture is taken
        self.recording: str | None = None  # the task being recorded, from Start Recording until its answer
        self.since: float | None = None  # when it started, once the host said so
        # The recording's result name, from its `started`: only an answer with this name ends it, since a recording given up on
        # can still be saved after the next one of the same task has started.
        self.recording_name: str | None = None
        # The names of the recordings this run of the panel gave up on after their `started`: a late answer with one of these
        # names never ends the wait of a recording started since, before or after its own `started`.
        self.given_up: set[str] = set()
        self.answer: tuple[str, str, float] | None = None  # the last answer's text, its tone, and when it came
        # Per task, when each capture not yet answered was asked for, oldest first: its result is being written.
        self.capturing: dict[str, list[float]] = {}
        self.confirming: tuple[str, str] | None = None  # the result Discard Last would discard, and what it holds
        self.discarding: str | None = None  # the result asked to be discarded, until its answer
        self.recording_until: float | None = None  # when the recording is given up: no `started`, or no `saved`, by then
        self.discard_until: float | None = None  # when the discard is given up
        self.menu = Menu(lambda message: self.send(message), lambda: self.due is not None)

    @classmethod
    def from_hello(cls, folder: Path, message: Mapping[str, Any]) -> Panel:
        """The panel for a `hello` from the host: its `tasks_folder` (none: this plugin may not collect) and its `pictures_from`."""
        results = message.get("tasks_folder")
        return cls(folder, Path(results) if isinstance(results, str) else None, pictures_from(message))

    @property
    def task(self) -> Task:
        return self.tasks[self.index]

    @property
    def busy(self) -> bool:
        """Counting down, recording, or confirming or doing a discard: the panel stays on its task."""
        return self.due is not None or self.recording is not None or self.confirming is not None or self.discarding is not None

    def rows(self, now: float) -> list[Row]:
        menu = self.menu.rows(now) if self.results is not None else []
        answer = [line(self.answer[0], tone=self.answer[1])] if self.answer is not None and now - self.answer[2] < SHOWN else []
        if self.missing:
            return [*menu, line(f"No tasks folder at {self.folder}"), *answer]
        problems = [line(text, tone="bad") for text in self.problems]
        not_shown = [line(f"Not shown: {self.hidden[p]} task{'' if self.hidden[p] == 1 else 's'} for {COMPUTER[p]}")
                     for p in ("mac", "windows") if self.hidden.get(p)]
        n = self.leftovers
        leftover = [line(f"Results with no task file: {n} folder{'' if n == 1 else 's'} in the data folder (leafpeek recording "
                         "task-folders lists them)")] if n else []
        if not self.tasks and not_shown:
            return [*menu, line(f"No collection tasks for pictures from {FROM[self.pictures_from]}."), *not_shown, *leftover, *problems,
                    *answer]
        if not self.tasks:
            return [*menu, line("No collection tasks."), *leftover, *problems, *answer]
        unknown = [line("Where the pictures come from is not known: check which computer each task is for.")] \
            if self.pictures_from is None and any(t.platform != "any" for t in self.tasks) else []
        task, done = self.task, self.counts.get(self.task.id, 0)
        moving = [Button("Previous", self.previous), Button("Next", self.next)] if len(self.tasks) > 1 and not self.busy else []
        # The task's buttons come straight after its heading, before its instructions, so that a card cut short at its foot
        # still shows them.
        return [*menu, line(f"Development: task {self.index + 1} of {len(self.tasks)}", *moving), *not_shown, *leftover, *unknown,
                *problems, line(f"{task.heading}: {done} of {task.amount}", tone="good" if done >= task.amount else "neutral"),
                *self._task_row(now), *answer, *(line(step) for step in steps(task.instructions))]

    def _task_row(self, now: float) -> list[Row]:
        """The task's buttons, or the line standing in for them; none while a report counts down or is saved."""
        task = self.task
        if self.results is None:
            return [line("LeafPeek gave this plugin no tasks folder, so it cannot collect", tone="bad")]
        if task.kind == "recording" and self.recording == task.id:
            shown = "starting the recording" if self.since is None else f"recording {_clock(now - self.since)} of {_clock(task.seconds)}"
            return [line(shown, Button("Stop Recording", self.stop))]
        if self.menu.busy:
            return []  # one countdown at a time: a report counts down or is being saved
        if self.discarding is not None:
            return [line(f"Discarding {self.discarding}…")]
        if self.confirming is not None:
            return [line(f"Discard {self.confirming[0]} {self.confirming[1]}?", Button("Yes, Discard", self.discard),
                         Button("Keep", self.keep))]
        if task.kind == "recording":
            return [line(Button("Start Recording", self.start), *self._discard_last())]
        if self.due is not None:
            return [line(f"Capture in {max(1, math.ceil(self.due - now))}", Button("Cancel", self.cancel))]
        return [line(Button("Capture", self.capture), *self._discard_last())]

    def _may_discard(self) -> bool:
        """The task shown has a result, and nothing is under way that it could be, or that a discard could disturb."""
        return (self.results is not None and bool(self.tasks) and self.last.get(self.task.id) is not None and not self.busy
                and not self.menu.busy and not self.capturing.get(self.task.id))

    def _discard_last(self) -> list[Button]:
        return [Button("Discard Last", self.ask_discard)] if self._may_discard() else []

    def ask_discard(self) -> None:
        if self._may_discard() and self.results is not None:
            name = self.last[self.task.id]
            assert name is not None
            self.confirming = (name, about_result(self.results / self.task.id / name))

    def keep(self) -> None:
        self.confirming = None

    def discard(self) -> None:
        if self.confirming is not None and self.discarding is None:
            name, self.confirming = self.confirming[0], None
            self.discarding, self.discard_until = name, self.now + DISCARD_WAIT
            self.send({"type": "collect", "kind": "discard", "task": self.task.id, "name": name, "amount": self.task.amount})

    def _recount(self, task: Any) -> None:
        if task in self.counts:
            self.counts[task] = count(self.results, task)
            self.last[task] = newest(self.results, task)

    def previous(self) -> None:
        if not self.busy and self.tasks:
            self.index = (self.index - 1) % len(self.tasks)

    def next(self) -> None:
        if not self.busy and self.tasks:
            self.index = (self.index + 1) % len(self.tasks)

    def start(self) -> None:
        if self.recording is None and self.task.kind == "recording" and not self.menu.busy:
            self.recording, self.since, self.recording_until = self.task.id, None, self.now + START_WAIT
            self.recording_name = None
            self.send({"type": "collect", "task": self.task.id, "kind": "record", "seconds": self.task.seconds, "amount": self.task.amount})

    def stop(self) -> None:
        if self.recording is not None:
            self.send({"type": "collect", "task": self.recording, "kind": "stop"})

    def capture(self) -> None:
        if self.due is not None or self.task.kind != "capture" or self.menu.busy:
            return
        if self.task.delay:
            self.due = self.now + self.task.delay  # the countdown is the plugin's own, on the clock of state.time
        else:
            self._ask_capture()

    def _ask_capture(self) -> None:
        self.capturing.setdefault(self.task.id, []).append(self.now)
        self.send({"type": "collect", "task": self.task.id, "kind": "capture", "amount": self.task.amount})

    def cancel(self) -> None:
        self.due = None

    def tick(self, now: float) -> None:
        """Takes the counted-down picture once it is due, and the counted-down report, and gives up each wait for an answer
        whose time has passed, saying so in red (spec decision 2). Called with each new state."""
        self.now = now
        report_given_up = self.menu.tick(now)
        if self.due is not None and now >= self.due:
            self.due = None
            self._ask_capture()
        for task in list(self.capturing):
            for _ in [at for at in self.capturing[task] if now >= at + CAPTURE_WAIT]:
                self.capturing[task].pop(0)  # oldest first, so the ones given up are at the front
                self.answer = (f"{NO_ANSWER} about the capture for {task} after {CAPTURE_WAIT:g} seconds; check the core's log", "bad", now)
            if not self.capturing[task]:
                del self.capturing[task]
        if self.recording is not None and self.recording_until is not None and now >= self.recording_until:
            if self.since is None:
                text = (f"{NO_ANSWER} after {START_WAIT:g} seconds: the recording may not have started; check the core's log, "
                        "then try again")
            else:
                minutes = self._margin(self.recording) / 60
                text = (f"{NO_ANSWER} about the recording for {self.recording} {minutes:g} minutes after its longest time; it may "
                        "still be being saved, so check the core's log")
                if self.recording_name:
                    self.given_up.add(self.recording_name)
            self.recording, self.since, self.recording_until, self.recording_name = None, None, None, None
            self.answer = (text, "bad", now)
        if self.discarding is not None and self.discard_until is not None and now >= self.discard_until:
            name, task = self.discarding, self.discarding.rsplit("-", 1)[0]
            self.discarding, self.discard_until = None, None
            self.answer = (f"{NO_ANSWER} about discarding {name} after {DISCARD_WAIT:g} seconds; check the core's log and "
                           f"tasks/{task}/discarded/ in the data folder", "bad", now)
        if report_given_up is not None:  # shown last, so it is the one shown if two give up at once
            self.answer = (report_given_up, "bad", now)

    def _seconds(self, task: str) -> int:
        """The longest a recording of the task lasts. It is always listed: Previous and Next are hidden while it records."""
        return next((t.seconds for t in self.tasks if t.id == task), LONGEST)

    def _margin(self, task: str) -> float:
        """How long after a recording's longest time its `saved` is waited for: pictures queue with no limit while it runs,
        so what is left to write can grow with its length (spec decision 1)."""
        return max(RECORDING_MARGIN, float(self._seconds(task)))

    def answered(self, message: Mapping[str, Any], now: float) -> None:
        """A `collected` from the host. Each answer ends only the waiting state it belongs to, matched by its kind, task and
        name: an answer can reach a later run of the plugin than the one that asked. Every answer is shown."""
        kind, status, task = message.get("kind"), message.get("status"), message.get("task")
        if kind == "report":  # counts toward no task
            if self.menu.level == "saving":
                self.menu.answered()
            self.answer = (str(message.get("text", "")), "bad" if status in ("refused", "failed") else "neutral", now)
            return
        if kind == "stop" and status == "refused":
            return  # the stop sent at start, with nothing left to end; or Stop pressed just as the recording ended by itself
        self.answer = (str(message.get("text", "")), "bad" if status in ("refused", "failed") else "neutral", now)
        if kind == "discard":  # also one that reaches a run of the plugin started since: it is shown and recounts
            if status in ("discarded", "refused", "failed") and message.get("name") == self.discarding:
                self.discarding, self.discard_until = None, None
            self._recount(task)
            return
        if kind == "capture" and status in ("saved", "failed", "refused") and isinstance(task, str) and self.capturing.get(task):
            # Answers carry no request id: the oldest capture of the task is taken as answered (spec decision 4).
            self.capturing[task].pop(0)
            if not self.capturing[task]:
                del self.capturing[task]
        if kind == "record" and status == "started":
            if task == self.recording and self.since is None:
                self.since, self.recording_name = now, message.get("name")
                self.recording_until = now + self._seconds(task) + self._margin(task)
        elif kind == "record" and task == self.recording and status in ("saved", "failed", "refused") and (
                message.get("name") == self.recording_name if self.since is not None
                else status in ("refused", "failed") and message.get("name") not in self.given_up):
            # After `started`, only this recording's own answer ends it: an earlier one given up on can be saved late, since
            # Clips starts the next recording while the earlier one is still being written. Before `started`, a refusal or a
            # failure ends it (the host can fail a request before it starts), unless it names a recording given up on.
            self.recording, self.since, self.recording_until, self.recording_name = None, None, None, None
        # A recording that failed part way keeps what was written before, and is counted when that holds a picture.
        if status in ("saved", "failed"):
            self._recount(task)
