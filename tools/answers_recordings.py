"""The answer book of recordings: what Python's `leafpeek/frames/` writes to disk and reads back, so that a recording or clip of 0.3 opens in LeafPeek in another language, and
the other way round. All of it is made up.

    python tools/answers_recordings.py check     does Python still answer as the book says?
    python tools/answers_recordings.py write     write the book anew, from the cases in tools/answers_recordings_made.py

The book is `rust/books/recordings.jsonl.gz`: JSON in ASCII, a line for each case, packed with gzip. The first line is {"book": "recordings", "format": 1}. Every other line is
{"case": a name, "do": what is done, "given": with what, "answer": what Python says}. Numbers are to be compared as they are written: 2 is another answer than 2.0.

A FILE is {"text": ...} in UTF-8, {"hex": ...}, or {"folder": true} for an empty folder. A picture that Python wrote is {"picture": {"width", "height", "bgr"}}: its pixels row
by row, each as blue, green and red, in hexadecimal. The bytes of a PNG are never compared, since they depend on the packing. Pictures that are given stand as bytes.
A number in a file is the same when its value is, and when both or neither are whole numbers without a point: 1e-07 may be written 0.0000001.
A text file that Python wrote stands with "\\n" at the end of its lines. On Windows Python writes "\\r\\n" there, on a Mac "\\n": both must be read, and
`rust/books/old-recordings/` has files as Windows has them. In JSON that is written, the order of the names is Python's; the blanks between them do not matter.

{"raises": the kind of error, "words": what it says}: the words only where they are LeafPeek's own. {Python's words} stands in them for what Python or OpenCV says. An error without
words is one of Python's own that nobody planned: LeafPeek in another language may say it in its own way, but must not take the file for a good one. OSError stands for every error of the system.
{folder} is the folder of the case, with / between names. What JSON cannot hold (NaN) stands as {"json_text": the JSON as Python writes it}.

1. folder: files and what is done with them, one step after another. given: `files` (by path; the data folder is {folder}) and `steps`. answer, for each step: `said` (what it gives
   back, or raises), `files` (those that are new, others, or null for gone, since the step before; left out when none is) and `log` (level and text, the same).
   A step may have `clock` (what the monotonic clock reads from now on) and `now` (the date and time with its zone from now on). The system is "windows", "Windows-11 (AMD64)", and
   LeafPeek's version 0.3.0.
     A writer (`RecordingWriter`): open {path, notes, start, made (the folder was made for it, and is empty)}, frame {time, window, pixels, took}, capture_failure {reason, detail, time}, window_found and window_lost
       {window, time}, note {text, time}, entry {entry, time}, close. A window is {id, screen: [x, y, width, height], drawing: [width, height]}.
     entries {path}: all entries read; where an error ends it, `entries` before it and `raises`.
     replay {path, calls}: a `Replay`, and what each call gives: find, refresh, grab.
     cut {source, target, start, end, category, notes}; describe {path, category, notes}; listing: the recordings of the data folder (`bytes` as if every line that
       LeafPeek wrote ended with "\\n").
     labels {path}; save_label {path, label}; mark_checked {path, frame, who}; prefill {path, frames, display, drafted_by}.
     labelling {path, who, acts}: a `Labelling`, and after each act where it stands: go {index}, next_unchecked, save {fields: {name: {state: text}}, display}, mark_checked.
     counted_captures and counted_pictures {path}; captures and debug_pictures {path, kept, just}; leftovers {path}; at_start {captures_kept, pictures_kept}: `leafpeek/frames/keeping.py`.
     picture {path}: a picture file's pixels, or null; write_picture {path, pixels}.
     debug_picture {pixels, failed, area}: `leafpeek/frames/debug.py`, into {folder}/debug.
     recording_path {name}; chosen_data_folder {value, make}; data_folder {environment}: `leafpeek/frames/data.py`; the home folder is {folder}/home.
     What others do: put {path, file}, delete {path}, link {path, to} (a second name for the same file).
2. clips: `Clips`, whose input gives what the steps say. given: `before`, `after`, `kept` (the limit of captures), `in_play` (the times whose pictures show play, or null: nobody
   asks), `files`, `steps`. The steps: next {time, window, pixels or reason}, end (the input ends), save {what, until_closed}, capture {note}, capture_to {path, notes}, record_to
   {path, notes, longest}, stop_recording, close, and full and room: from now on no picture can be written (the error "the disk is full"), or again.
   answer, after each step, when every thread has done what it can: `said`, `saving`, `captured`, `failed`, `told` (new) and `files` (as above).
3. distinct: which of these pictures the rule "distinct" keeps. given: `threshold`, `pictures`. answer: true or false for each.
4. names: given `names`, answer: for each whether it is a counted capture's, with its time and number, and a debug picture's, with its time, microseconds and the rest.
5. form: given `fields` (name and text). answer: for each its value, or the refusal, of `labelling.parse`.
6. parts: `leafpeek/frames/parts.py`, the pictures that a browser sends as differences. given: `steps`: full {pixels}; empty; numbered {message}; take {message, places, scale}: the
   head is read and the difference added; decode {png, width, height}. Messages and PNGs in hexadecimal. answer, for each: `refused`, the reason, or what is read: `picture`
   and `rest` (hexadecimal); `head`, `strip` (hexadecimal), `pixels` for the engine, `start`, `exact`, `places`; and always `held`, the pixels that are held then, or null."""

from __future__ import annotations

import argparse
import contextlib
import datetime
import gzip
import json
import logging
import math
import os
import queue
import re
import shutil
import sys
import tempfile
from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [one for one in (str(ROOT), str(ROOT / "tools")) if one not in sys.path]

import leafpeek  # noqa: E402
from answers_host import _where, content, refuse  # noqa: E402
from leafpeek import platform  # noqa: E402
from leafpeek.engine.analysis import ReadArea  # noqa: E402
from leafpeek.engine.inputs import FrameInput, Observation  # noqa: E402
from leafpeek.frames import clips, cutting, data, debug, keeping, labelling, labels, parts, pictures, recording, replay, sampling  # noqa: E402
from leafpeek.platform.base import CaptureReason, Frame, GameWindow, Rect, Size  # noqa: E402

BOOK = ROOT / "rust/books/recordings.jsonl.gz"
FORMAT = 1
LARGEST = 2_000_000  # bytes of the book
AT_ONCE = 6
VERSION = "0.3.0"
Case = dict[str, Any]


# --- Pictures, files and errors as the book has them ---

def pixels_of(given: Mapping[str, Any]) -> np.ndarray:
    return np.frombuffer(bytes.fromhex(given["bgr"]), np.uint8).reshape(given["height"], given["width"], -1).copy()


def as_pixels(pixels: np.ndarray | None) -> dict[str, Any] | None:
    return None if pixels is None else {"width": pixels.shape[1], "height": pixels.shape[0], "bgr": pixels.tobytes().hex()}


def _place(files: Mapping[str, Any], folder: Path) -> None:
    for name, file in files.items():
        path = folder / name
        if "folder" in file:
            path.mkdir(parents=True, exist_ok=True)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content(file))


def _files(folder: Path) -> dict[str, bytes | None]:
    """Every file, and every empty folder as None."""
    found: dict[str, bytes | None] = {}
    for path in sorted(folder.rglob("*")):
        name = path.relative_to(folder).as_posix()
        if path.is_file():
            found[name] = path.read_bytes()
        elif not any(path.iterdir()):
            found[name] = None
    return found


def _file(name: str, data: bytes | None) -> dict[str, Any]:
    if data is None:
        return {"folder": True}
    if data.startswith(b"\x89PNG"):
        read = pictures.cv2.imdecode(np.frombuffer(data, np.uint8), pictures.cv2.IMREAD_UNCHANGED)
        if read is not None:
            return {"picture": as_pixels(read)}
    try:
        return {"text": data.decode().replace("\r\n", "\n")}
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def _changed(before: Mapping[str, bytes | None], after: Mapping[str, bytes | None]) -> dict[str, Any]:
    return {name: None if name not in after else _file(name, after[name]) for name in sorted(before.keys() | after.keys())
            if name not in before or name not in after or before[name] != after[name]}


def _placed(value: Any, folder: Path) -> Any:
    """The value with {folder} for the case's folder."""
    if isinstance(value, str):
        for one in sorted({str(folder), folder.as_posix(), repr(str(folder))[1:-1]}, key=len, reverse=True):
            value = value.replace(one, "{folder}")
        value = SYSTEM_S.sub("{Python's words}", value)
        return "{folder}".join([value.split("{folder}")[0], *(_slashes(one) for one in value.split("{folder}")[1:])])
    if isinstance(value, Mapping):
        return {_placed(name, folder): _placed(one, folder) for name, one in value.items()}
    return [_placed(one, folder) for one in value] if isinstance(value, (list, tuple)) else value


SYSTEM_S = re.compile(r"\[(WinError|Errno) \d+\] [^\n]*")  # each system says it in its own words


def _slashes(text: str) -> str:
    """Up to the end of the path, / in place of Windows' separator."""
    end = next((at for at, one in enumerate(text) if one in " :,;'\"\n"), len(text))
    return text[:end].replace("\\\\", "/").replace("\\", "/") + text[end:]


def raised(error: BaseException) -> dict[str, Any]:
    """An error's words are given where LeafPeek wrote them, which no error of the system has: that one has a number."""
    ours = isinstance(error, (recording.RecordingError, labelling.FormError)) or type(error) in (FileExistsError, OSError) and error.errno is None
    if not ours:
        return {"raises": "OSError" if isinstance(error, OSError) else type(error).__name__}
    words = str(error)
    if isinstance(error.__context__, json.JSONDecodeError):
        words = words.replace(str(error.__context__), "{Python's words}")
    if error.__cause__ is not None:
        words = words.replace(str(error.__cause__), "{Python's words}")
    return {"raises": type(error).__name__, "words": words}


def _held(value: Any) -> Any:
    try:
        json.dumps(value, allow_nan=False)
    except ValueError:
        return {"json_text": json.dumps(value)}
    return value


# --- What the system would say ---

class _Now(datetime.datetime):
    """The date and time that a case gives, already in its zone."""

    given: datetime.datetime

    @classmethod
    def now(cls, tz: Any = None) -> _Now:
        return cls.fromisoformat(cls.given)  # type: ignore[arg-type,return-value]

    def astimezone(self, tz: Any = None) -> _Now:
        return self


class _World:
    """The folder of a case with the clock, the date and the system that it gives."""

    def __init__(self, given: Mapping[str, Any], folder: Path) -> None:
        self.folder, self.clock, self.writer = folder, 0.0, None
        _place(given.get("files", {}), folder)
        self.seen = self.first = _files(folder)
        self.log: list[list[str]] = []
        _Now.given = "2026-12-01T20:15:30+09:00"  # type: ignore[assignment]

    def changes(self) -> dict[str, Any]:
        before, self.seen = self.seen, _files(self.folder)
        found = _changed(before, self.seen)
        return {"files": found} if found else {}

    @contextlib.contextmanager
    def given(self) -> Iterator[None]:
        handler = logging.Handler()
        handler.emit = lambda record: self.log.append([record.levelname.lower(), record.getMessage()])  # type: ignore[method-assign]
        logger, home = logging.getLogger("leafpeek"), str(self.folder / "home")
        level, passes = logger.level, logger.propagate
        with contextlib.ExitStack() as stack:
            for place, name, value in ((recording, "datetime", _Now), (debug, "datetime", _Now), (clips, "datetime", _Now), (leafpeek, "__version__", VERSION),
                                       (platform, "system_name", lambda: "windows"), (platform, "system_details", lambda: "Windows-11 (AMD64)"), (data, "_chosen", {}),
                                       (clips, "time", SimpleNamespace(monotonic=lambda: self.clock))):
                stack.enter_context(mock.patch.object(place, name, value))
            stack.enter_context(mock.patch.dict(os.environ, {"LEAFPEEK_DATA": str(self.folder), "HOME": home, "USERPROFILE": home}))
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
            logger.propagate = False
            try:
                yield
            finally:
                logger.removeHandler(handler)
                logger.setLevel(level)
                logger.propagate = passes
                if self.writer is not None:
                    self.writer.close()

    def tick(self, step: Mapping[str, Any]) -> None:
        self.clock = step.get("clock", self.clock)
        if "now" in step:
            _Now.given = step["now"]


def _window(given: Mapping[str, Any] | None) -> GameWindow | None:
    return None if given is None else GameWindow(given["id"], "MapleStory", "Made-up window", Rect(*given["screen"]), Size(*given["drawing"]))


def _told_window(window: GameWindow | None) -> Any:
    if window is None:
        return None
    at = window.screen
    return {"id": window.id, "screen": [at.x, at.y, at.width, at.height], "drawing": [window.drawing.width, window.drawing.height]}


# --- 1. Folders ---

class _Steps(_World):
    """Each step of a `folder` is the method of its name."""

    def at(self, name: str) -> Path:
        return self.folder / name if name else self.folder

    def open(self, path: str, notes: str = "", start: float | None = None, made: bool = False) -> Any:
        self.writer = recording.RecordingWriter(self.at(path), notes, lambda: self.clock, start, made)
        return {"start": self.writer.start}

    def frame(self, time: float, window: Any, pixels: Any, took: float | None = None) -> Any:
        return self.writer.frame(Frame(pixels=pixels_of(pixels), time=time, window=_window(window)), took)

    def capture_failure(self, reason: str, detail: str = "", time: float | None = None) -> Any:
        self.writer.capture_failure(CaptureReason(reason), detail, time)

    def window_found(self, window: Any, time: float | None = None) -> Any:
        self.writer.window_found(_window(window), time)

    def window_lost(self, window: Any, time: float | None = None) -> Any:
        self.writer.window_lost(_window(window), time)

    def note(self, text: str, time: float | None = None) -> Any:
        self.writer.note(text, time)

    def entry(self, entry: Any, time: float | None = None) -> Any:
        self.writer.entry(entry, time)

    def close(self) -> Any:
        self.writer.close()

    def entries(self, path: str) -> Any:
        found: list[Any] = []
        try:
            for entry in recording.read_entries(self.at(path)):
                found.append(_held(entry))
        except Exception as error:
            return {"entries": found, **raised(error)}
        return {"entries": found}

    def replay(self, path: str, calls: list[str]) -> Any:
        played, window, found = replay.Replay(self.at(path)), GameWindow(1, "", "", Rect(0, 0, 1, 1), Size(1, 1)), []
        for call in calls:
            try:
                if call == "grab":
                    got = played.grab(window, 1.0)
                    found.append({"reason": got.reason.value, "detail": got.detail} if got.frame is None else
                                 {"time": got.frame.time, "window": _told_window(got.frame.window), "pixels": as_pixels(got.frame.pixels)})
                else:
                    now = played.find_game_window() if call == "find" else played.refresh(window)
                    window = now or window
                    found.append(_told_window(now))
            except Exception as error:
                found.append(raised(error))
        return found

    def cut(self, source: str, target: str, start: float, end: float, category: str, notes: str) -> Any:
        return cutting.cut(self.at(source), self.at(target), start, end, category, notes)

    def describe(self, path: str, category: str, notes: str | None = None) -> Any:
        cutting.describe(self.at(path), category, notes)

    def listing(self) -> Any:
        found = [dict(zip(("category", "name", "seconds", "frames", "bytes", "notes"), one)) for one in cutting.listing()]
        for one in found if os.linesep == "\r\n" else ():  # what Python wrote itself has ends of lines that are a byte longer on Windows
            start = f"recordings/{one['name']}/"
            one["bytes"] -= sum(data.count(b"\r\n") for name, data in _files(self.folder).items()
                                if name.startswith(start) and name.endswith(".jsonl") and data is not None and data != self.first.get(name))
        return found

    def labels(self, path: str) -> Any:
        return [[frame, _held(label)] for frame, label in labels.read(self.at(path)).items()]

    def save_label(self, path: str, label: Any) -> Any:
        labels.save(self.at(path), label)

    def mark_checked(self, path: str, frame: str, who: str) -> Any:
        labels.mark_checked(self.at(path), frame, who)

    def prefill(self, path: str, frames: list[str], display: Any, drafted_by: str) -> Any:
        return labels.prefill(self.at(path), frames, display, drafted_by)

    def labelling(self, path: str, who: str, acts: list[Any]) -> Any:
        form, found = labelling.Labelling(self.at(path), who), []
        for act in [{"act": "open"}, *acts]:
            said: dict[str, Any] = {}
            try:
                match act["act"]:
                    case "go":
                        form.go(act["index"])
                    case "next_unchecked":
                        said["found"] = form.next_unchecked()
                    case "mark_checked":
                        form.mark_checked()
                    case "save":
                        form.save({name: labelling.Field(*one) for name, given in act["fields"].items() for one in given.items()}, act.get("display"))
            except Exception as error:
                said |= raised(error)
            fields = {name: {one.state: one.text} for name, one in labelling.fields_of(form.label).items() if one.state != "unset"}
            found.append(said | {"index": form.index, "name": form.name, "fields": fields, "display": form.display(), "counts": list(form.counts())})
        return {"notes": form.notes, "acts": found}

    def counted_captures(self, path: str) -> Any:
        return keeping.counted_captures(self.at(path))

    def counted_pictures(self, path: str) -> Any:
        return keeping.counted_pictures(self.at(path))

    def captures(self, path: str, kept: int, just: str | None = None) -> Any:
        return keeping.captures(self.at(path), kept, just)

    def debug_pictures(self, path: str, kept: int, just: str | None = None) -> Any:
        return keeping.debug_pictures(self.at(path), kept, just)

    def leftovers(self, path: str) -> Any:
        keeping.leftovers(self.at(path))

    def at_start(self, captures_kept: int, pictures_kept: int) -> Any:
        keeping.at_start(self.folder, captures_kept, pictures_kept)

    def picture(self, path: str) -> Any:
        return as_pixels(pictures.read(self.at(path)))

    def write_picture(self, path: str, pixels: Any) -> Any:
        pictures.write(self.at(path), pixels_of(pixels))

    def debug_picture(self, pixels: Any, failed: Any, area: list[int] | None = None) -> Any:
        seen = Observation(1.0, None, pixels_of(pixels), None)
        where = self.at("debug")
        return str(debug.save(seen, failed, where) if area is None else debug.save_area(seen, ReadArea(*area, reason=""), failed, where))

    def recording_path(self, name: str) -> Any:
        return data.recording_path(self.meant(name)).as_posix()

    def chosen_data_folder(self, value: Any, make: bool = True) -> Any:
        found, why = data.chosen_data_folder(self.meant(value), self.folder, make)
        return [str(found), re.sub(r"(?<= cannot be made \().*(?=\); using )", "{Python's words}", why)]

    def data_folder(self, make: bool = True, environment: str | None = "{folder}") -> Any:
        with mock.patch.dict(os.environ):
            os.environ.pop("LEAFPEEK_DATA")
            if environment is not None:
                os.environ["LEAFPEEK_DATA"] = self.meant(environment)
            data._chosen.clear()
            return [str(data.leafpeek_folder()), str(data.data_folder(make)), *([str(data.recordings_folder())] if make else [])]

    def meant(self, value: Any) -> Any:
        return value.replace("{folder}", str(self.folder)) if isinstance(value, str) else value

    def put(self, path: str, file: Any) -> Any:
        _place({path: file}, self.folder)

    def delete(self, path: str) -> Any:
        shutil.rmtree(self.at(path)) if self.at(path).is_dir() else self.at(path).unlink()

    def link(self, path: str, to: str) -> Any:
        self.at(path).parent.mkdir(parents=True, exist_ok=True)
        os.link(self.at(to), self.at(path))


def _folder(given: Mapping[str, Any], folder: Path) -> Any:
    world, answer = _Steps(given, folder), []
    with world.given():
        for step in given["steps"]:
            world.tick(step)
            words = {name: value for name, value in step.items() if name not in ("do", "clock", "now")}
            try:
                said = getattr(world, step["do"])(**words)
            except Exception as error:
                said = raised(error)
            log, world.log = world.log, []
            answer.append({"said": _held(said), **world.changes(), **({"log": log} if log else {})})
    return answer


# --- 2. Clips ---

class _Queue(queue.Queue):
    """A queue that knows when its reader has done all that it was given: when it asks for more."""

    def __init__(self) -> None:
        super().__init__()
        self.given = self.asked = 0

    def put(self, item: Any, *words: Any) -> None:  # type: ignore[override]
        self.given += 1
        super().put(item)

    def get(self, *words: Any) -> Any:  # type: ignore[override]
        self.asked += 1
        return super().get()

    @property
    def idle(self) -> bool:
        return self.asked > self.given


class _Given(FrameInput):
    """An input that gives what a step puts there."""

    def __init__(self) -> None:
        self.coming: Observation | None = None

    def next(self, stopped: Any) -> Observation | None:
        return self.coming


def _settled(watched: clips.Clips, queues: list[_Queue]) -> None:
    """Waits until no writer has anything left to do."""
    for thread in list(watched._capturing):
        thread.join()
    while (writer := watched._writer) is not None and writer.is_alive() and not queues[-1].idle:
        writer.join(0.002)
    if writer is not None and watched._queue is None:
        writer.join()


def _clips(given: Mapping[str, Any], folder: Path) -> Any:
    world, source, answer, told, queues = _World(given, folder), _Given(), [], [], []
    watched = clips.Clips(source, given["before"], given["after"], lambda: given["kept"])
    in_play = given["in_play"]
    if in_play is not None:
        watched.in_play = lambda time: time in in_play
    real, room = pictures.write, [True]

    def write(path: Any, pixels: np.ndarray) -> None:
        if not room[0]:
            raise OSError("the disk is full")
        real(path, pixels)

    def new_queue() -> _Queue:
        queues.append(_Queue())
        return queues[-1]

    def tell(status: str, text: str) -> None:
        told.append([status, text])

    with world.given(), mock.patch.object(clips.queue, "SimpleQueue", new_queue), mock.patch.object(pictures, "write", write):
        for step in given["steps"]:
            world.tick(step)
            said: Any = None
            match step["do"]:
                case "next":
                    pixels = pixels_of(step["pixels"]) if "pixels" in step else None
                    reason = CaptureReason(step["reason"]) if "reason" in step else None
                    source.coming = Observation(step["time"], _window(step.get("window")), pixels, reason)
                    watched.next(None)  # type: ignore[arg-type]
                case "end":
                    source.coming = None
                    watched.next(None)  # type: ignore[arg-type]
                case "save":
                    watched.save(step["what"], step.get("until_closed", False))
                case "capture":
                    watched.capture(step.get("note", keeping.CAPTURE_NOTE))
                case "capture_to":
                    said = watched.capture_to(folder / step["path"], step["notes"], tell)
                case "record_to":
                    said = watched.record_to(folder / step["path"], step["notes"], step["longest"], tell)
                case "stop_recording":
                    said = watched.stop_recording()
                case "close":
                    watched.close()
                case "full" | "room":
                    room[0] = step["do"] == "room"
            _settled(watched, queues)
            new, told[:] = list(told), []
            words, asked = watched.captured
            answer.append({"said": said, "saving": watched.saving, "captured": [words, None if asked == -math.inf else asked], "state": clips.capture_state(words),
                           "failed": watched.failed, "told": new, **world.changes()})
        watched.close()
        _settled(watched, queues)
    return answer


# --- 3 to 6 ---

def _distinct(given: Mapping[str, Any], folder: Path) -> Any:
    rule = sampling.make("distinct", given["threshold"])
    return [rule.offer("", pixels_of(one)) for one in given["pictures"]]


def _names(given: Mapping[str, Any], folder: Path) -> Any:
    def told(key: Any) -> Any:
        return None if key is None else [key[0].isoformat(), *key[1:]]

    return [{"capture": told(keeping._capture_key(name)), "picture": told(keeping.picture_key(name))} for name in given["names"]]


def _form(given: Mapping[str, Any], folder: Path) -> Any:
    found = []
    for name, text in given["fields"]:
        try:
            found.append({"value": _held(labelling.parse(name, text))})
        except labelling.FormError as error:
            found.append(raised(error))
    return found


def _parts(given: Mapping[str, Any], folder: Path) -> Any:
    held, answer = parts.Held(), []
    for step in given["steps"]:
        said: dict[str, Any] = {}
        try:
            match step["do"]:
                case "full":
                    held.full(pixels_of(step["pixels"]))
                case "empty":
                    held.empty()
                case "numbered":
                    picture, rest = parts.numbered(bytes.fromhex(step["message"]))
                    said = {"picture": picture, "rest": rest.hex()}
                case "decode":
                    said = {"pixels": as_pixels(parts.pixels_of(bytes.fromhex(step["png"]), step["width"], step["height"]))}
                case "take":
                    head, png, strip = parts.Head.read(bytes.fromhex(step["message"]))
                    said = {"head": {name: getattr(head, name) for name in head.__dataclass_fields__}, "strip": strip.hex()}
                    places = None if step["places"] is None else {name: tuple(place) for name, place in step["places"].items()}
                    shown, how = held.take(head, png, places, step["scale"])
                    said |= {"pixels": as_pixels(shown), "start": how.start, "exact": how.exact, "places": how.places}
        except parts.Refused as error:
            said["refused"] = str(error)
        answer.append(said | {"held": as_pixels(held.pixels)})
    return answer


ANSWERS = {"folder": _folder, "clips": _clips, "distinct": _distinct, "names": _names, "form": _form, "parts": _parts}


# --- The book ---

def answered(case: Mapping[str, Any]) -> Case:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as made:
        folder = Path(made).resolve()
        answer = ANSWERS[case["do"]](case["given"], folder)
        return {"case": case["case"], "do": case["do"], "given": case["given"], "answer": json.loads(json.dumps(_placed(answer, folder), allow_nan=False))}


def read(path: Path = BOOK) -> list[Case]:
    with gzip.open(path, "rt", encoding="ascii") as file:
        head, *cases = map(json.loads, file)
    assert head == {"book": "recordings", "format": FORMAT}
    return cases


def _line(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def _inside(value: Any) -> Iterator[Any]:
    """What the JSON says that stands as text in the value, as in the files: a name could be there too."""
    if isinstance(value, str) and value.lstrip().startswith(("{", "[")):
        for line in (value, *value.splitlines()):
            with contextlib.suppress(ValueError, RecursionError):
                yield json.loads(line)
    elif isinstance(value, (Mapping, list)):
        for one in value.values() if isinstance(value, Mapping) else value:
            yield from _inside(one)


def look(case: Case) -> None:
    """`refuse` for the case and for what stands inside its files."""
    refuse(case | {"inside": list(_inside(case))})


def write(cases: Iterable[Mapping[str, Any]], path: Path = BOOK) -> None:
    """Nothing is written when a case holds a name that is not known as made up, a folder of this computer or an address of a home network."""
    found = [answered(case) for case in cases]
    if len({case["case"] for case in found}) != len(found):
        raise ValueError("two cases have one name. Nothing was written")
    for case in found:
        look(case)
    lines = [_line(one) + "\n" for one in ({"book": "recordings", "format": FORMAT}, *found)]
    packed = gzip.compress("".join(lines).encode("ascii"), 9, mtime=0)
    if len(packed) > LARGEST:
        raise ValueError(f"the book would have {len(packed):,} bytes, more than {LARGEST:,}. Nothing was written")
    path.write_bytes(packed)


def differences(cases: Iterable[Mapping[str, Any]]) -> Iterator[str]:
    """The cases that Python answers otherwise than the book, each with the first place that differs."""
    for case in cases:
        now = answered(case)["answer"]
        if _line(now) != _line(case["answer"]):
            yield f"{case['case']}: {_where(case['answer'], now)}"


def _part(part: int) -> tuple[int, list[str]]:
    cases = read()[part::AT_ONCE]
    return len(cases), list(differences(cases))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("check", "write"))
    if parser.parse_args().do == "check":
        with ProcessPoolExecutor(AT_ONCE) as pool:
            found = list(pool.map(_part, range(AT_ONCE)))
        told = [one for _, lines in found for one in lines]
        print(*told, f"recordings: {sum(count for count, _ in found)} cases, {len(told)} differ", sep="\n")
        return bool(told)
    import answers_recordings_made as made

    cases = list(made.cases())
    write(cases)
    print(f"recordings: {len(cases)} cases, {BOOK.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
