"""Collecting recordings and captures for collection tasks, and reports of what LeafPeek failed to read, as the Development plugin
asks (docs/recordings.md, "Collection tasks" and "Reports").

Only `leafpeek run` with LEAFPEEK_DEVELOPMENT=1 makes a collector, and the host passes it requests only from the Development plugin
(design section 12.5). Nothing here imports from `leafpeek/devtools/`, which a packaged release leaves out."""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import stat
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from leafpeek.engine.loop import KEPT_FOR, KeptPicture
from leafpeek.frames.clips import Clips
from leafpeek.frames.recording import ABOUT_FILE, ENTRIES_FILE, RecordingWriter, read_entries
from leafpeek.host.readings_file import counted, readings_file
from leafpeek.platform.base import Frame

log = logging.getLogger("leafpeek")
TASK = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")  # a task's id: no `/`, `.` or `..`, so it cannot lead out of the tasks folder
LONGEST = 600  # seconds one task recording may last: about 3 GB, at about 300 MB a minute
MOST_AMOUNT = 50  # the most results a task may ask for
KINDS = ("capture", "record", "stop", "report", "discard")
DISCARDED = "discarded"  # in a task's results folder: the results discarded from the panel, never counted
LAST = ".last"  # in a task's results folder: the highest number a result of it has been given
EVENTS = "events.jsonl"  # in the tasks folder: one line per result, and per task reaching its amount, for agents to watch
LONGEST_TEXT = 300  # letters of a result's text kept in its line, so that a line is written whole
REPORTS = "reports"  # beside `tasks/` in the data folder: one folder per report, kept until an agent deletes it
MOST_REPORTS = 100  # reports that may wait there; about 3.5 GB at most
FRESH = KEPT_FOR  # seconds: a report needs a picture at most this old
ABOUT = re.compile(r"[a-z][a-z-]{0,19}")  # a report's kind: no `/` or `.`, so its folder's name stays in `reports/`
READER = re.compile(r"[a-z][a-z0-9_]{0,39}")
MOST_READERS = 20
READINGS = "readings.json"  # in a report's folder, beside the recording
# Seconds waited before each further try to remove a failed report's folder, or to rename `readings.json.new`: Windows Defender
# or the search indexer can hold a file that was just written for a moment. About 1.5 seconds in all, for each.
WAITS = (0.1, 0.2, 0.4, 0.8)
REPORT_WAIT = 5.0  # seconds LeafPeek's stop waits for a report being saved: both sets of waits, and time to write the picture


def _counts(folder: Path, task: str) -> bool:
    """Whether one result folder counts for the task: a recording with the notes `task <task>` and at least one picture."""
    try:
        entries = read_entries(folder)
        header = next(entries)
        return header.get("type") == "header" and header.get("notes") == f"task {task}" and any(e.get("type") == "frame" for e in entries)
    except Exception:  # not a recording, or a damaged one
        return False


def count(results: Path | None, task: str) -> int:
    """How many results of the task are in `results / task`: recordings named `<task>-<n>` with the notes `task <task>` and at
    least one picture. A folder that cannot be read is not counted, and neither is anything in `discarded/`."""
    if results is None:
        return 0
    return _count_in(results / task, task)


Stat = tuple[int, int, int, int]
Signature = tuple[Stat | None, Stat | None]
# The results that counted when last read, in this process, by (the folder counted, the task) and then by the result's name,
# each with its files' signature taken before they were read. Both the panel and the collector count a task again after every
# answer; this keeps that from reading every counted result's `recording.jsonl` each time. Only results that counted are
# kept: one that did not, or could not be read (a moment's lock, too many open files), is read again at every count, as
# before. The lock is held only to look up and to store, never while a file is read: `_count_in` runs on several threads,
# under the collector's lock and without it.
_verdicts: dict[tuple[Path, str], dict[str, Signature]] = {}
_verdicts_lock = threading.Lock()


def _stat(file: Path) -> Stat | None:
    try:
        found = os.stat(file)
    except OSError:
        return None
    # The change time catches a change of permissions on the Mac and Linux (on Windows it is the creation time, and a change
    # of permissions there is not seen until the file changes or the process starts again).
    return found.st_mtime_ns, found.st_ctime_ns, found.st_size, found.st_ino


def _signature(folder: Path) -> Signature:
    """The times, size and file number of the two files `read_entries` reads, `recording.jsonl` and `about.json`, each None
    when it cannot be looked at. A file written to, or replaced by another, has another signature."""
    return _stat(folder / ENTRIES_FILE), _stat(folder / ABOUT_FILE)


def _count_in(folder: Path, task: str) -> int:
    """How many results of the task are directly in `folder`, counted as `count` counts; 0 when it cannot be listed. A result
    that counted is read again only when its signature differs from the one kept for it, so a recount after one result was
    saved reads only that one (and any that did not count)."""
    name = re.compile(re.escape(task) + r"-[0-9]+")
    try:
        folders = [p for p in folder.iterdir() if name.fullmatch(p.name)]
    except OSError:
        return 0
    with _verdicts_lock:
        kept = _verdicts.get((folder, task), {})
    found, counted = 0, dict[str, Signature]()
    for p in folders:
        signature = _signature(p)  # before the read: a change during it gives another signature at the next count
        if (signature[0] is not None and kept.get(p.name) == signature) or _counts(p, task):
            found += 1
            if signature[0] is not None:
                counted[p.name] = signature
    with _verdicts_lock:  # only the results counted now are kept: a discarded or removed one is forgotten
        _verdicts[(folder, task)] = counted
    return found


def _numbered(folder: Path, task: str, folders_only: bool = True) -> dict[int, Path]:
    """What is directly in `folder` named `<task>-<n>` (only folders, unless not `folders_only`), by `n`; none when it cannot
    be listed."""
    pattern = re.compile(re.escape(task) + r"-([0-9]+)")
    try:
        return {int(m.group(1)): p for p in folder.iterdir() if (m := pattern.fullmatch(p.name)) and (not folders_only or p.is_dir())}
    except OSError:
        return {}


def newest(results: Path | None, task: str) -> str | None:
    """The name of the task's result with the highest number, counted or not: the one Discard Last offers. None when there is
    none. Results in `discarded/` are not looked at."""
    if results is None:
        return None
    found = _numbered(results / task, task)
    return found[max(found)].name if found else None


@dataclass(frozen=True)
class TaskFolder:
    """A folder in the data folder's `tasks/`, as `leafpeek recording task-folders` lists it."""

    name: str
    path: Path
    counted: int  # results that count, as the panel counts them
    discarded: int  # results moved into its `discarded/`
    size: int | None  # bytes deleting it would free (files with no other link); None when not asked for, or not readable
    has_task_file: bool  # a task file of its name is in the task files folder, compared without regard to case
    made_by_leafpeek: bool  # its name is a task id, as the collector makes them


def _free(folder: Path) -> int | None:
    """The bytes deleting `folder` would free: every file under it with no other link, as `cutting.listing` counts (a picture
    that `recording cut` hard-linked into a part stays). Symbolic links are not followed or counted. None on any error."""
    total = 0
    try:
        for top, _, files in os.walk(folder, onerror=_raise):
            for file in files:
                found = os.lstat(os.path.join(top, file))
                if stat.S_ISREG(found.st_mode) and found.st_nlink == 1:
                    total += found.st_size
    except OSError:
        return None
    return total


def _raise(error: OSError) -> None:
    raise error


def _task_file_names(task_files: Path) -> set[str]:
    """The names of the files directly in `task_files`, casefolded. Raises OSError when it cannot be listed."""
    return {p.name.casefold() for p in task_files.iterdir() if p.is_file()}


def _folders(results: Path) -> list[Path]:
    """The folders directly in `results`, in name order; none when it does not exist. Raises any other OSError."""
    try:
        return sorted((p for p in results.iterdir() if p.is_dir()), key=lambda p: p.name)
    except FileNotFoundError:
        return []


def task_folders(results: Path, task_files: Path, sizes: bool = True) -> list[TaskFolder]:
    """Every folder directly in `results` (the data folder's `tasks/`), in name order. A folder has a task file when a file
    directly in `task_files` is named as it is, plus `.yaml`, without regard to case: the Mac's and Windows' disks ignore case,
    so a folder `A/` is where task `a`'s results are read and written. For the same reason a folder's results are counted under
    its name in lowercase, the only task id whose results the collector can write there (task ids are lowercase). Sizes are
    found only when `sizes`, since that touches every file. Raises OSError when `task_files`, or `results` when it exists,
    cannot be listed (FileNotFoundError when `task_files` does not exist; callers check it first)."""
    files = _task_file_names(task_files)
    return [TaskFolder(name=p.name, path=p, counted=_count_in(p, p.name.lower()), discarded=_folders_in(p / DISCARDED),
                       size=_free(p) if sizes else None, has_task_file=(p.name + ".yaml").casefold() in files,
                       made_by_leafpeek=TASK.fullmatch(p.name) is not None)
            for p in _folders(results)]


def without_task_file(results: Path, task_files: Path) -> list[str]:
    """The names of the folders directly in `results` with no task file, in name order, matched as `task_folders` matches.
    It only lists the two folders and opens no file in them, so the panel's start stays quick however many results there are.
    Raises OSError as `task_folders` does."""
    files = _task_file_names(task_files)
    return [p.name for p in _folders(results) if (p.name + ".yaml").casefold() not in files]


def _folders_in(folder: Path) -> int:
    try:
        return sum(1 for p in folder.iterdir() if p.is_dir())
    except OSError:
        return 0


def _cut(text: str) -> str:
    """At most `LONGEST_TEXT` letters, so that a line is written whole."""
    return text if len(text) <= LONGEST_TEXT else text[:LONGEST_TEXT - 1] + "…"


def _why(name: str, task: str, error: BaseException) -> str:
    """Why a discard's move failed, worded for its case, with no path: a Windows error's text holds both whole paths."""
    if isinstance(error, PermissionError):
        why = "something has a file in it open (a viewer, or a recording tool); close it and try again"
    elif isinstance(error, FileNotFoundError):
        why = "it is no longer there"
    elif isinstance(error, (FileExistsError, NotADirectoryError)):
        why = f"tasks/{task}/{DISCARDED} is not a folder; move it aside by hand"
    elif isinstance(error, OSError):
        why = error.strerror or type(error).__name__
        if getattr(error, "winerror", None):
            why += f" (Windows error {error.winerror})"
    else:
        why = type(error).__name__
    return _cut(f"{name} could not be moved: {why}")


class TaskCollector:
    """Passes a task's requests to Clips, with the result's path in `folder / <task>` and the notes `task <task>`."""

    def __init__(self, clips: Clips, folder: Path) -> None:
        """`folder` is `<data folder>/tasks`, worked out once, so that a change of data folder while running cannot move results."""
        self._clips = clips
        self.folder = folder
        self.events = folder / EVENTS
        # Results are told on Clips' threads, and refusals on the plugin's reading thread: one lock covers the counts and the file.
        self._lock = threading.Lock()
        self._counted: dict[str, int] = {}  # each task's count of results when last seen, to write "complete" only once
        self._unwritten = False  # a line could not be written, and none has been since: so the warning is given once
        self.reports = folder.parent / REPORTS  # worked out once, as `folder`
        self._engine: Any = None  # the engine whose kept picture a report saves; given by the host
        self._saving: threading.Thread | None = None  # the report being saved, at most one
        self._closing = False  # LeafPeek is stopping: no report starts that nobody would wait for
        self._writing: set[tuple[str, str]] = set()  # (task, name) of each capture or recording started and not yet answered
        self._discarding: threading.Thread | None = None  # the discard being done, at most one
        # The task whose discard is between its checks and its answer: no result of it is started meanwhile (spec decision 5).
        self._discarding_task: str | None = None

    def read_from(self, engine: Any) -> None:
        """The engine whose newest picture reports save (`Engine._kept_picture`). The host calls this once."""
        self._engine = engine

    @property
    def pictures_from(self) -> str | None:
        """The computer its pictures come from, "mac" or "windows", or None when not known: what its Clips' input says."""
        return getattr(self._clips, "pictures_from", None)

    def _line(self, fields: dict[str, Any]) -> None:
        """Appends one line to the events file. Called under `_lock`. Never raises: a failure is logged once, and the recording or
        capture goes on. The file is opened only to append, one whole line per write, and closed at once, so each line is on
        disk when the plugin is answered. Within one LeafPeek program, the lock and one write per line keep every line whole, and
        keep a task's result line and its complete line together with no other line between them. Nothing is promised across
        programs: appending is not one step on Windows (CPython issue 86772), and only one LeafPeek runs on a computer. Lines end in
        CRLF on Windows, where the file is opened in text mode; readers strip line ends."""
        try:
            self.folder.mkdir(parents=True, exist_ok=True)  # a refusal may come before any result exists
            line = json.dumps({"time": datetime.now().astimezone().isoformat(timespec="seconds"), **fields}, ensure_ascii=True)
            data = (line + "\n").encode("ascii")
            fd = os.open(self.events, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
            try:
                written = os.write(fd, data)
            finally:
                os.close(fd)
            if written != len(data):
                raise OSError(f"only {written} of {len(data)} bytes were written")
        except Exception as error:
            if not self._unwritten:
                log.warning("the task events file %s could not be written: %s", self.events, error)
            self._unwritten = True
            return
        self._unwritten = False

    def _note(self, task: str, kind: str, status: str, name: str, text: str, amount: int | None,
              written: tuple[str, str] | None = None) -> None:
        """Writes a result's line, and a "complete" line after it when this result took the task's count from below its amount
        to the amount or more (docs/recordings.md, "Watching for results"). `written`, the result once it is answered, leaves
        the results being written in the same hold of the lock that writes its line, so no discard of its task can pass its
        checks between the two. Never raises."""
        try:
            with self._lock:
                if written is not None:
                    self._writing.discard(written)
                after = count(self.folder, task)
                folder = self.folder / task / name if name else None
                if len(text) > LONGEST_TEXT:
                    text = text[:LONGEST_TEXT - 1] + "…"
                self._line({"event": "result", "task": task, "kind": kind, "status": status,
                            "name": name, "folder": str(folder) if folder is not None and folder.is_dir() else "",
                            "text": text, "count": after, "amount": amount})
                if status in ("saved", "failed"):
                    if amount is not None and self._counted.get(task, after) < amount <= after:
                        self._line({"event": "complete", "task": task, "folder": str(self.folder / task), "count": after, "amount": amount})
                    self._counted[task] = after
        except Exception:
            log.exception("the result of the collection task %s could not be added to the task events file", task)

    def next_name(self, task: str) -> str:
        """`<task>-<n>`, `n` one more than the largest of the highest number kept in `.last`, the highest result there and the
        highest result in its `discarded/`, so the number of a deleted or discarded result is never used again, even the
        highest's, and a discarded one's even when `.last` is lost."""
        folder = self.folder / task
        numbers = [*_numbered(folder, task, folders_only=False), *_numbered(folder / DISCARDED, task, folders_only=False)]
        return f"{task}-{max(self._last(task), *numbers, 0) + 1}"

    def _last(self, task: str) -> int:
        """The highest number used, kept in the task's results folder; 0 when there is none, or it cannot be read."""
        try:
            return int((self.folder / task / LAST).read_text(encoding="utf-8").strip())
        except FileNotFoundError:
            return 0
        except (OSError, ValueError) as error:
            log.warning("the highest number used for the collection task %s could not be read (%s); the results there are used instead", task, error)
            return 0

    def _keep(self, task: str, name: str) -> Callable[[], None]:
        """Writes `name`'s number to `.last` before the result is started, making the task's folder if need be. Returns what
        puts things back as they were, for a refusal, which leaves nothing behind: the folder it made, or the number before."""
        folder, number = self.folder / task, name.rsplit("-", 1)[1]
        made = [f for f in (folder, self.folder) if not f.is_dir()]  # the folders it makes, the innermost first
        try:
            before = (folder / LAST).read_text(encoding="utf-8")
        except OSError:
            before = None
        folder.mkdir(parents=True, exist_ok=True)
        (folder / LAST).write_text(number + "\n", encoding="utf-8")

        def undo() -> None:
            try:
                if before is not None:
                    (folder / LAST).write_text(before, encoding="utf-8")
                else:
                    (folder / LAST).unlink(missing_ok=True)
                    for made_folder in made:
                        made_folder.rmdir()  # empty unless something else wrote there meanwhile, in which case it stays
            except OSError as error:
                log.warning("after a refused request of the collection task %s, %s could not be put back: %s", task, folder, error)

        return undo

    def end(self) -> None:
        """Ends any task recording, as when the Development plugin ends (turned off, or crashed): it alone starts them. The
        recording's `saved` or `failed` goes to the plugin's next run, if there is one by then. A report being saved is not waited
        for: it ends whole or removed on its own thread, and its line in the events file records it."""
        try:
            if self._clips.stop_recording():
                log.info("the Development plugin ended, so its task recording was stopped")
        except Exception:
            log.exception("the task recording could not be stopped when the Development plugin ended")

    def ask(self, message: Mapping[str, Any], answer: Callable[[dict[str, Any]], object]) -> None:
        """Does what `message` (a `collect`) asks, and calls `answer` with each `collected`. Never raises."""
        task, kind = message.get("task"), message.get("kind")
        name = ""
        valid = False  # the kind and task id are right, so a result is written to the events file
        amount: int | None = None  # the request's, once checked
        written: tuple[str, str] | None = None  # this request's result, while it is being written

        def tell(status: str, text: str) -> None:
            if kind == "discard":  # refused by the checks below, before its own thread
                asked = message.get("name")
                if valid:
                    self._discard_line(task, "refused", asked, text, amount)
                answer({"type": "collected", "task": task if isinstance(task, str) else "", "kind": "discard", "status": status,
                        "name": asked if isinstance(asked, str) else "", "text": text})
                return
            # A request with `written` set is valid and not `stop`, so `_note` is always called for it, and takes it out.
            if valid and kind != "stop" and status in ("saved", "failed", "refused"):
                self._note(task, kind, status, name, text, amount, written)
            answer({"type": "collected", "task": task if isinstance(task, str) else "", "kind": kind if isinstance(kind, str) else "",
                    "status": status, "name": name, "text": text})

        if kind not in KINDS:
            return tell("refused", f"kind must be one of {', '.join(KINDS)}")
        if kind == "report":  # names no task, so the checks below do not apply
            return self._save_miss(message, answer)
        # `stop` names no task: there is one task recording at most, and the Development plugin sends it when it starts, to end
        # one left by a run of it that crashed.
        if kind != "stop" and (not isinstance(task, str) or not TASK.fullmatch(task)):
            return tell("refused", "a task's id must be lowercase letters, digits and -, at most 60")
        valid = True
        asked = message.get("amount")  # the task file's, which the plugin alone reads
        if kind != "stop" and (isinstance(asked, bool) or not isinstance(asked, int) or not 1 <= asked <= MOST_AMOUNT):
            return tell("refused", f"amount must be a whole number from 1 to {MOST_AMOUNT}")
        amount = asked
        seconds = message.get("seconds")
        if kind == "record" and (isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not 1 <= seconds <= LONGEST):
            return tell("refused", f"seconds must be a number from 1 to {LONGEST}")
        if kind == "discard":
            return self._start_discard(task, message.get("name"), asked, answer)
        try:
            if kind == "stop":
                if not self._clips.stop_recording():
                    tell("refused", "nothing is being recorded")
                return  # the recording's own `saved` follows
            with self._lock:  # the count before this request's result, the first time the task is asked for since LeafPeek started
                self._counted.setdefault(task, count(self.folder, task))
            name = self.next_name(task)
            with self._lock:  # so that it cannot be discarded while it is written, and none is started while its task is discarded
                being_discarded = self._discarding_task == task
                if not being_discarded:
                    written = (task, name)
                    self._writing.add(written)
            if being_discarded:  # before `_keep`: nothing is made and `.last` is not written
                name = ""
                return tell("refused", f"a discard of {task} is being done; try again when it ends")
            path, notes = self.folder / task / name, f"task {task}"
            # The number is kept before the result is started, so that it is never used again, even if LeafPeek stops part way.
            undo = self._keep(task, name)
            if kind == "capture":
                refused = self._clips.capture_to(path, notes, tell)
            else:
                refused = self._clips.record_to(path, notes, float(seconds), tell)
            if refused:
                undo()  # a refusal leaves nothing behind
        except Exception as error:
            log.exception("the request of the collection task %s could not be done", task)
            return tell("failed", f"it could not be done: {error}")
        if refused:
            name = ""
            tell("refused", refused)

    def close(self) -> None:
        """LeafPeek is stopping: a report or a discard asked for from now on is refused, since nothing would wait for it. `Host.stop` calls
        this before it waits for a report being saved."""
        with self._lock:
            self._closing = True

    def join(self, timeout: float) -> None:
        """Waits at most `timeout` seconds in all for a report being saved and a discard being done: for LeafPeek's stop
        (`Host.stop`, with `REPORT_WAIT`) and for tests. It cannot stop them: a report still being written goes on, and ends whole
        or removed; a discard's move is one step, done or not."""
        until = time.monotonic() + timeout
        for thread in (self._saving, self._discarding):
            if thread is not None and thread.ident is not None:  # started
                thread.join(max(0.0, until - time.monotonic()))

    def _start_discard(self, task: str, asked: Any, amount: int, answer: Callable[[dict[str, Any]], object]) -> None:
        """On the plugin's reading thread, quickly: starts the discard's own thread, one at a time. The host's reading thread sleeps
        four times as long as each message took, so a move retried there would stall the plugin (spec decision 2)."""
        refused = ""
        try:
            with self._lock:
                if self._closing:  # nothing would wait for a discard started now: the move could be cut off before its line
                    refused = "LeafPeek is shutting down, so nothing can be discarded"
                elif self._discarding is not None and self._discarding.is_alive():
                    refused = "a discard is still being done"
                else:
                    self._discarding = threading.Thread(target=self._discard, args=(task, asked, amount, answer),
                                                        name="leafpeek discard", daemon=True)
                    self._discarding.start()
        except Exception as error:  # too many threads, say
            self._discarding = None
            log.error("the discard of %s could not be started: %s", asked, error)
            refused = f"the discard could not be started: {type(error).__name__}"
            status = "failed"
        else:
            status = "refused"
        if refused:
            self._discard_line(task, status, asked, refused, amount)
            self._discard_answer(answer, task, status, asked, refused)

    @staticmethod
    def _discard_answer(answer: Callable[[dict[str, Any]], object], task: str, status: str, asked: Any, text: str) -> None:
        try:  # on the discard's own thread, an error here would otherwise be lost with the thread
            answer({"type": "collected", "task": task, "kind": "discard", "status": status,
                    "name": asked if isinstance(asked, str) else "", "text": text})
        except Exception as error:
            log.warning("the answer to the discard of %s could not be passed to the Development plugin: %s", asked, error)

    def _discard(self, task: str, asked: Any, amount: int, answer: Callable[[dict[str, Any]], object]) -> None:
        """On its own thread: moves the task's newest result into `discarded/`, writes its line, then answers (docs/recordings.md,
        "Collection tasks"). Never raises."""

        def say(status: str, text: str) -> None:
            self._discard_line(task, status, asked, text, amount)
            self._discard_answer(answer, task, status, asked, text)

        try:
            folder = self.folder / task
            with self._lock:
                self._counted.setdefault(task, count(self.folder, task))
                if not isinstance(asked, str) or not re.fullmatch(re.escape(task) + r"-[0-9]+", asked):
                    refused = f"name must be a result of {task}, {task}-<number>"
                elif not (folder / asked).is_dir():
                    refused = f"{asked} is not there"
                # Before "only the newest": a result being written has its folder already, and would be named as the newest.
                elif (task, asked) in self._writing:
                    refused = f"{asked} is still being written; discard it once it is saved"
                elif any(t == task for t, _ in self._writing):
                    refused = f"a result of {task} is still being written; discard once it is saved"
                elif (last := newest(self.folder, task)) != asked:
                    refused = f"only the newest result, {last}, can be discarded"
                elif os.path.lexists(folder / DISCARDED / asked):
                    refused = f"{DISCARDED}/{asked} is already there; move one of them by hand"
                else:
                    refused = ""
                    # Until this discard answers, no capture or recording of the task is started, so no result of it can be
                    # saved during the move, and `_counted` needs no change until the move's outcome is known (spec decision 5).
                    self._discarding_task = task
            if refused:
                return say("refused", refused)
            try:
                source, target = folder / asked, folder / DISCARDED / asked
                try:
                    (folder / DISCARDED).mkdir(exist_ok=True)
                    for wait in (*WAITS, None):
                        try:
                            self._move(source, target)
                            break
                        except PermissionError:  # Windows: a file in it held open, perhaps only for a moment
                            if wait is None:
                                raise
                            time.sleep(wait)
                except Exception as error:  # `_counted` was not changed, so it stays right
                    log.warning("the result %s of the collection task %s could not be discarded", asked, task,
                                exc_info=not isinstance(error, OSError))
                    with self._lock:  # before the answer, so that a capture asked for once it comes is not refused
                        self._discarding_task = None
                    return say("failed", _why(asked, task, error))
                log.info("the result %s of the collection task %s was discarded into %s", asked, task, target)
                with self._lock:
                    self._discarding_task = None  # before the answer, as above
                    after = count(self.folder, task)
                    self._counted[task] = after
                    text = _cut(f"discarded {asked}: {after} of {amount} now")
                    self._line({"event": "discard", "task": task, "status": "discarded", "name": asked,
                                "folder": str(target) if target.is_dir() else "", "text": text, "count": after, "amount": amount})
                self._discard_answer(answer, task, "discarded", asked, text)
            finally:  # after anything unexpected too: the task can be collected for again
                with self._lock:
                    if self._discarding_task == task:
                        self._discarding_task = None
        except Exception as error:
            log.exception("the discard of %s could not be done", asked)
            say("failed", f"{asked} could not be moved: {type(error).__name__}")

    @staticmethod
    def _move(source: Path, target: Path) -> None:
        """The one place a result is moved: one step on one disk, so it is wholly moved or not at all. Tests replace it."""
        os.rename(source, target)

    def _discard_line(self, task: str, status: str, name: Any, text: str, amount: int | None) -> None:
        """Writes a refused or failed discard's line, whose `folder` is always "". Never raises."""
        try:
            with self._lock:
                self._line({"event": "discard", "task": task, "status": status, "name": name if isinstance(name, str) else "",
                            "folder": "", "text": _cut(text), "count": count(self.folder, task), "amount": amount})
        except Exception:
            log.exception("the discard of %s could not be added to the task events file", name)

    def _save_miss(self, message: Mapping[str, Any], answer: Callable[[dict[str, Any]], object]) -> None:
        """Saves a report: the engine's newest picture as a recording of one picture in `reports/<name>`, with `readings.json`
        beside it (docs/recordings.md, "Reports"). Answers at once when refused; otherwise from the report's own thread. Never
        raises."""
        about, readers = message.get("about"), message.get("readers")
        valid = isinstance(about, str) and ABOUT.fullmatch(about) is not None

        def tell(status: str, text: str, name: str = "", path: Path | None = None) -> None:
            if valid:
                self._report_line(about, status, name, path, text)
            try:  # on the report's own thread, an error here would otherwise be lost with the thread
                answer({"type": "collected", "task": "", "kind": "report", "status": status, "name": name, "text": text})
            except Exception as error:
                log.warning("the answer to the report %s could not be passed to the Development plugin: %s", name or about, error)

        if not valid:
            return tell("refused", "a report's kind must be lowercase letters and -, at most 20")
        if (not isinstance(readers, list) or len(readers) > MOST_READERS
                or not all(isinstance(r, str) and READER.fullmatch(r) for r in readers)):
            return tell("refused", f"readers must be a list of at most {MOST_READERS} reader names")
        engine = self._engine
        if engine is None:
            return tell("refused", "this LeafPeek keeps no picture for reports")
        not_started: tuple[Path, Exception] | None = None  # the folder made, and why its thread could not start
        try:
            with self._lock:  # only quick steps here: the slow writing is on the report's own thread
                if self._closing:
                    refused = "LeafPeek is shutting down, so no report can be saved"
                elif self._saving is not None and self._saving.is_alive():
                    refused = "a report is still being saved"
                elif self.reports.is_dir() and sum(1 for p in self.reports.iterdir() if p.is_dir()) >= MOST_REPORTS:
                    refused = f"{MOST_REPORTS} reports are waiting in {self.reports}; process or delete some first"
                elif (kept := engine._kept_picture()) is None:
                    age = engine._newest_picture_age()  # on the same clock as the kept picture's, so it is more than FRESH
                    refused = (f"the newest picture of the game is {age:.1f} seconds old; a report needs one from the last {FRESH:g} "
                               f"seconds" if age is not None and age > FRESH else f"there is no picture of the game from the last {FRESH:g} seconds")
                else:
                    refused = ""
                    self.reports.mkdir(parents=True, exist_ok=True)  # shared, and never removed
                    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
                    name, number = f"report-{about}-{stamp}", 1
                    while (self.reports / name).exists():
                        number += 1
                        name = f"report-{about}-{stamp}-{number}"
                    path = self.reports / name
                    try:
                        os.mkdir(path)  # its success proves the folder is this report's, so only then may it be removed
                    except FileExistsError as error:
                        refused = f"the report's folder is already there: {error}"
                    else:
                        try:  # started under the lock, so that a second request sees it alive
                            self._saving = threading.Thread(target=self._write_report, args=(path, about, list(readers), kept, tell),
                                                            name="leafpeek report", daemon=True)
                            self._saving.start()
                        except Exception as error:  # too many threads, say: the folder is this report's, and is removed below
                            self._saving = None
                            not_started = (path, error)
        except Exception as error:  # an OSError making a folder: nothing of this report was made
            log.exception("the report (%s) could not be started", about)
            return tell("failed", f"the report could not be saved: {error}")
        if not_started is not None:
            path, error = not_started
            log.error("the report %s (%s) could not be started: %s", path.name, about, error)
            self._remove(path)  # outside the lock, since it may wait
            return tell("failed", f"{path.name} could not be saved: {error}", path.name, path)
        if refused:
            tell("refused", refused)

    def _write_report(self, path: Path, about: str, readers: list[str], kept: KeptPicture,
                      tell: Callable[[str, str, str, Path | None], None]) -> None:
        """On the report's own thread: the recording, then `readings.json`. Any failure removes the folder, which this report made."""
        name = path.name
        try:
            with RecordingWriter(path, notes=f"report {about}", start=kept.time, made=True) as writer:
                writer.frame(Frame(pixels=kept.pixels, time=kept.time, window=kept.window))
            dump = readings_file(kept, about, readers)
            new = path / (READINGS + ".new")
            new.write_text(json.dumps(dump, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            for wait in (*WAITS, None):
                try:
                    new.replace(path / READINGS)
                    break
                except OSError:  # Windows can refuse while another program has the file open for a moment
                    if wait is None:
                        raise
                    time.sleep(wait)
        except Exception as error:
            log.exception("the report %s (%s) could not be saved", name, about)
            self._remove(path)
            tell("failed", f"{name} could not be saved: {error}", name, path)
            return
        log.info("the report %s (%s) was saved", name, about)
        read, unread = counted(dump)
        tell("saved", f"saved {name}: {read} values read, {unread} not read", name, path)

    @staticmethod
    def _remove(path: Path) -> None:
        """Removes a failed report's folder, tried again after each of `WAITS`; what is left is named in the log."""
        for wait in (*WAITS, None):
            try:
                shutil.rmtree(path)
                return
            except FileNotFoundError:
                return
            except OSError:
                if wait is not None:
                    time.sleep(wait)
        if path.exists():
            log.warning("the failed report's folder %s could not be removed; delete it by hand", path)

    def _report_line(self, about: str, status: str, name: str, path: Path | None, text: str) -> None:
        """Writes a report's line in the events file. Never raises."""
        try:
            with self._lock:
                if len(text) > LONGEST_TEXT:
                    text = text[:LONGEST_TEXT - 1] + "…"
                self._line({"event": "report", "about": about, "status": status, "name": name,
                            "folder": str(path) if path is not None and path.is_dir() else "", "text": text})
        except Exception:
            log.exception("the report %s could not be added to the task events file", name)
