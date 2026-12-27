"""Keeping the last seconds of pictures, so that a recording can start before the moment that caused it."""

from __future__ import annotations

import logging
import math
import queue
import shutil
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from leafpeek.engine.inputs import FrameInput, Observation, Stopped
from leafpeek.frames import data, keeping
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform.base import Frame

log = logging.getLogger("leafpeek")


def _tell(told: Callable[[str, str], object], status: str, text: str) -> None:
    """Tells the one who asked for a task's result. Whatever goes wrong there must not stop a writer thread half-way."""
    try:
        told(status, text)
    except Exception:
        log.exception("the answer \"%s\" (%s) could not be passed on", text, status)


def capture_state(told: str) -> str:
    """Whether what `Clips.captured` told means that a capture is being written ("saving"), was written ("saved") or was not
    ("failed"); "" for no text. The one place that reads its words, for the overlay's notice and the web page."""
    if not told:
        return ""
    return next((state for state in ("saving", "saved") if told.startswith(f"{state} ")), "failed")


class Clips(FrameInput):
    """Another input, whose pictures can be saved after the fact: `save()` writes those of the last `before` seconds and of the next `after` seconds."""

    def __init__(self, source: FrameInput, before: float = 10, after: float = 15, kept: Callable[[], int] | None = None) -> None:
        """`kept` gives the current `screenshots_kept`, asked after each capture (default: that setting's default)."""
        self._source, self._before, self._after = source, before, after
        self.kept: Callable[[], int] = kept or (lambda: keeping.default("screenshots_kept"))
        self._lock = threading.Lock()
        # Whether the last observation is the picture taken at this time, and shows play (`StateView._in_play`). A recording that LeafPeek makes by
        # itself holds only such pictures, and the times without one, so that no login and no character's name is saved without being asked for.
        # None: it holds every picture.
        self.in_play: Callable[[float], bool] | None = None
        self._kept: deque[Observation] = deque()
        self._left_out: deque[Observation] = deque()  # those of `_kept` that do not show play, or are not known to
        self._unread: Observation | None = None  # the newest picture, while nobody has asked whether it shows play: the engine is reading it
        self._queue: queue.SimpleQueue[Observation | None] | None = None
        self._until = 0.0
        self._writer: threading.Thread | None = None
        self._capturing: list[threading.Thread] = []
        self.saving = ""  # the name of the recording being written
        self.failed = ""  # why the last one that failed could not be written
        self.captured = ("", -math.inf)  # what the last capture did, and the monotonic clock reading when it was asked for
        self._whole = False  # the recording being written takes every picture as it comes: the player asked for it
        self._task = False  # the recording being written is a collection task's (record_to), which a moment neither starts nor lengthens

    @property
    def pictures_from(self) -> str | None:
        """Its source's: these are the same pictures."""
        return self._source.pictures_from

    @property
    def usual_rate(self) -> int | None:
        """Its source's, which takes the pictures."""
        return self._source.usual_rate

    def set_rate(self, rate: float) -> None:
        self._source.set_rate(rate)

    def hurry(self, rate: float | None) -> None:
        """The kept seconds then hold more pictures: at 8 a second twice the usual number."""
        self._source.hurry(rate)

    def open(self) -> None:
        self._source.open()

    def now(self) -> float:
        """Its source's clock: these are the same pictures."""
        return self._source.now()

    def next(self, stopped: Stopped) -> Observation | None:
        self._ask()  # the engine asks for the next picture once it has read the one before
        seen = self._source.next(stopped)
        with self._lock:
            if seen is None:
                self._finish()
                return None
            self._kept.append(seen)
            if self.in_play is not None and seen.pixels is not None:
                self._unread = seen
                self._left_out.append(seen)  # until it is known to show play
            for some in (self._kept, self._left_out):
                while some and some[0].time < seen.time - self._before:
                    some.popleft()
            if self._whole or self._unread is not seen:
                self._record(seen)
        return seen

    def _ask(self) -> None:
        """Whether the newest picture shows play, once the engine has read it. Only then can it go into a recording that LeafPeek makes by itself."""
        seen, in_play = self._unread, self.in_play
        if seen is None or in_play is None:
            return
        shows = in_play(seen.time)
        with self._lock:
            if self._unread is not seen:  # asked by another thread meanwhile
                return
            self._unread = None
            if shows:
                self._left_out.pop()  # it is the last one there
            if not self._whole:
                self._record(seen if shows else None, seen.time)

    def _record(self, seen: Observation | None, time: float | None = None) -> None:
        """Hands an observation to the recording being written, if there is one, and ends it when its time is over. Without one, only the time counts."""
        if self._queue is None:
            return
        if seen is not None:
            self._queue.put(seen)
        if (seen.time if time is None else time) >= self._until:
            self._finish()

    @property
    def latest(self) -> Observation | None:
        with self._lock:
            return self._kept[-1] if self._kept else None

    @property
    def latest_in_play(self) -> Observation | None:
        """The newest picture that is known to show play, for what is saved without being asked for. Without `in_play`, the newest picture."""
        with self._lock:
            return next((seen for seen in reversed(self._kept) if seen.pixels is not None and not self._is_left_out(seen)), None)

    def _is_left_out(self, seen: Observation) -> bool:
        return any(one is seen for one in self._left_out)

    def save(self, what: str, until_closed: bool = False) -> None:
        """Starts a recording, or lengthens the one being written. Before the first picture there is nothing to save, and nothing happens. It holds
        only pictures of play (`in_play`) and the reasons why there was none for a time. With neither of them no recording is made; one that holds such
        reasons alone is. With `until_closed`, which the player asked for, it holds every picture."""
        with self._lock:
            if not self._kept or self._task:  # a task recording's pictures are in it anyway
                return
            self._until = max(self._until, math.inf if until_closed else self._kept[-1].time + self._after)
            if self._queue is not None:
                if until_closed and not self._whole:
                    self._whole = True
                    if self._unread is not None:  # it would only have come once it was read
                        self._queue.put(self._unread)
                return
            name = f"auto-{what}-{datetime.now():%Y%m%d-%H%M%S}"
            # Worked out here, on the calling thread and before anything else changes, so that a change of data folder while the
            # recording is written cannot move it.
            path = data.recording_path(name)
            self.saving, self._queue, self._whole = name, queue.SimpleQueue(), until_closed
            for seen in self._kept:
                if until_closed or not self._is_left_out(seen):
                    self._queue.put(seen)
            self._writer = threading.Thread(target=self._write, args=(path, f"saved by itself: {what}", self._queue), name="leafpeek clip")
            self._writer.start()

    def capture(self, note: str = keeping.CAPTURE_NOTE) -> None:
        """Saves the newest picture as a recording of one frame, `capture-` and the time. The name is taken at once, so that
        clicks in the same second get names of their own; the picture is written on a thread of its own. `note` says where it was
        asked for, and is one of `keeping.CAPTURE_NOTES`."""
        now = time.monotonic()
        with self._lock:
            seen = next((s for s in reversed(self._kept) if s.pixels is not None), None)
            if seen is None:
                self.captured = ("there is no picture of the game to save", now)
                return
            stem = f"capture-{datetime.now():%Y%m%d-%H%M%S}"
            name, number = stem, 1
            while data.recording_path(name).exists():
                number += 1
                name = f"{stem}-{number}"
            try:
                # Only captures with a note of keeping.CAPTURE_NOTES are counted by the screenshot limit; see there before changing one.
                writer = RecordingWriter(data.recording_path(name), notes=note, start=seen.time)
            except FileExistsError as error:  # something else made it after the check; it is not ours to remove
                self.captured = (f"{name} could not be written: {error}", now)
                return
            except OSError as error:
                shutil.rmtree(data.recording_path(name), ignore_errors=True)  # it did not exist before: nothing half-made is left
                self.captured = (f"{name} could not be written: {error}", now)
                return
            asked = self.captured = (f"saving {name}", now)

        def write() -> None:
            try:
                with writer:
                    writer.frame(Frame(pixels=seen.pixels, time=seen.time, window=seen.window))
                told = f"saved {name}"
                log.info("the capture %s was saved", name)
            except Exception as error:  # a full disk must not end the program
                log.exception("the capture %s could not be written", name)
                shutil.rmtree(writer.path, ignore_errors=True)  # so that nothing half-written looks like a recording
                told = f"{name} could not be written: {error}"
            else:  # outside the try above, so that nothing the limit raises can reach its removal of the capture just written
                try:
                    # The folder was worked out on the calling thread, under the lock, so a change of data folder cannot move it.
                    keeping.captures(writer.path.parent, keeping.current(self.kept, "screenshots_kept"), just=name)
                except Exception:
                    log.exception("the screenshot limit could not be applied after the capture %s", name)
            with self._lock:
                if self.captured is asked:  # a later capture says what it did instead, even one that reused this name
                    self.captured = (told, self.captured[1])

        thread = threading.Thread(target=write, name="leafpeek capture")
        with self._lock:  # `close` reads the list under the same lock
            self._capturing = [t for t in self._capturing if t.is_alive()] + [thread]
        thread.start()

    def capture_to(self, path: Path, notes: str, told: Callable[[str, str], object]) -> str:
        """For a collection task: saves the newest picture as a recording of one frame at `path`, with `notes`. Returns why it
        was refused, or "" when it began; the picture is written on a thread of its own, which then calls `told` with `saved`
        or `failed` and a line of text. The screenshot limit is not applied, and the overlay's `captured` does not change."""
        with self._lock:
            seen = next((s for s in reversed(self._kept) if s.pixels is not None), None)
            if seen is None:
                return "there is no picture of the game to save"
            writer = self._writer_at(path, notes, seen.time)
            if isinstance(writer, str):
                return writer
        name = path.name

        def write() -> None:
            try:
                with writer:
                    writer.frame(Frame(pixels=seen.pixels, time=seen.time, window=seen.window))
            except Exception as error:  # a full disk must not end the program
                log.exception("the capture %s could not be written", name)
                shutil.rmtree(writer.path, ignore_errors=True)  # so that nothing half-written looks like a result
                _tell(told, "failed", f"{name} could not be written: {error}")
                return
            log.info("the capture %s was saved", name)
            _tell(told, "saved", f"saved {name}")

        thread = threading.Thread(target=write, name="leafpeek capture")
        with self._lock:  # `close` reads the list under the same lock
            self._capturing = [t for t in self._capturing if t.is_alive()] + [thread]
        thread.start()
        return ""

    def record_to(self, path: Path, notes: str, longest: float, told: Callable[[str, str], object]) -> str:
        """For a collection task: records from the newest picture until `stop_recording`, or until `longest` seconds after that
        picture, at `path`, with `notes`. Returns why it was refused, or "" when it began. The writer thread calls `told` with
        `started` before anything else, then with `saved` or `failed`. While it runs a moment starts no recording of its own."""
        with self._lock:
            if not self._kept:
                return "there is no picture of the game to save"
            if self._queue is not None:
                if self._until == math.inf and not self._task:
                    return "LeafPeek is recording everything (--record); cut the part you need from that recording"
                return f"another recording is being saved ({self.saving}); try again when it ends"
            first = self._kept[-1]
            # Made here, under the lock, so that the folder exists when this returns and the next name chosen is another.
            writer = self._writer_at(path, notes, first.time)
            if isinstance(writer, str):
                return writer
            self._task, self._whole, self.saving, self._queue = True, True, path.name, queue.SimpleQueue()
            self._queue.put(first)
            self._until = first.time + longest
            self._writer = threading.Thread(target=self._write, args=(path, notes, self._queue, told, writer), name="leafpeek clip")
            self._writer.start()
        return ""

    def stop_recording(self) -> bool:
        """Ends a task recording at the next picture. Whether one was running."""
        with self._lock:
            if not self._task:
                return False
            self._until = self._kept[-1].time
            return True

    @staticmethod
    def _writer_at(path: Path, notes: str, start: float) -> RecordingWriter | str:
        try:
            return RecordingWriter(path, notes=notes, start=start)
        except FileExistsError as error:  # something else made it; it is not ours to remove
            return f"{path.name} could not be written: {error}"
        except OSError as error:
            shutil.rmtree(path, ignore_errors=True)  # it did not exist before: nothing half-made is left
            return f"{path.name} could not be written: {error}"

    def _finish(self) -> None:
        if self._queue is not None:
            self._queue.put(None)
            self._no_recording()

    def _no_recording(self) -> None:
        self._queue, self.saving, self._until, self._task, self._whole = None, "", 0.0, False, False

    def _write(self, path: Path, notes: str, waiting: queue.SimpleQueue, told: Callable[[str, str], object] | None = None,
               writer: RecordingWriter | None = None) -> None:
        """Writes what `waiting` holds until None. With `told` (a task recording) it is told `started` first, from this thread, so
        that no `failed` can reach it before; then `saved` or `failed`, and `failed` does not change what the overlay shows."""
        name = path.name
        if told is not None:
            _tell(told, "started", f"recording {name}")
        try:
            first = waiting.get()
            if first is None:  # no picture of play, and no time without a picture
                log.info("the recording %s was not made: it would have held no picture of play", name)
                return
            with writer or RecordingWriter(path, notes=notes, start=first.time) as writer:
                seen = first
                while seen is not None:
                    if seen.pixels is not None:
                        writer.frame(Frame(pixels=seen.pixels, time=seen.time, window=seen.window))
                    elif seen.reason is not None:
                        writer.capture_failure(seen.reason, at=seen.time)
                    seen = waiting.get()
            log.info("the recording %s was saved", name)
        except Exception as error:  # a full disk must not end the program
            log.exception("the recording %s could not be written", name)
            with self._lock:
                if told is None:
                    self.failed = f"{name} could not be written: {error}"
                if self._queue is waiting:  # otherwise its pictures would pile up in memory, and no moment could be recorded again
                    self._no_recording()
            if told is not None:
                # Like a moment recording's, what was written before the failure is kept, and the panel counts it when it holds a
                # picture; so the folder is named here, for whoever checks the task's results (docs/recordings.md, "Collection tasks").
                log.warning("the task recording %s failed part way; what was written before is kept in %s", name, path)
                _tell(told, "failed", f"{name} could not be written: {error}")
            return
        if told is not None:
            _tell(told, "saved", f"saved {name}: {writer.frame_count} pictures")

    def close(self) -> None:
        self._ask()
        with self._lock:
            self._finish()
        self._source.close()
        if self._writer is not None:
            self._writer.join(10)
        with self._lock:
            capturing = list(self._capturing)
        for thread in capturing:  # a picture asked for just before stopping is still saved
            thread.join(10)
