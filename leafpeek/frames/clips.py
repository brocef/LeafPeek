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


class Clips(FrameInput):
    """Another input, whose pictures can be saved after the fact: `save()` writes those of the last `before` seconds and of the next `after` seconds."""

    def __init__(self, source: FrameInput, before: float = 10, after: float = 15, kept: Callable[[], int] | None = None) -> None:
        """`kept` gives the current `screenshots_kept`, asked after each capture (default: that setting's default)."""
        self._source, self._before, self._after = source, before, after
        self.kept: Callable[[], int] = kept or (lambda: keeping.default("screenshots_kept"))
        self._lock = threading.Lock()
        self._kept: deque[Observation] = deque()
        self._queue: queue.SimpleQueue[Observation | None] | None = None
        self._until = 0.0
        self._writer: threading.Thread | None = None
        self._capturing: list[threading.Thread] = []
        self.saving = ""  # the name of the recording being written
        self.failed = ""  # why the last one that failed could not be written
        self.captured = ("", -math.inf)  # what the last capture did, and the monotonic clock reading when it was asked for

    def open(self) -> None:
        self._source.open()

    def next(self, stopped: Stopped) -> Observation | None:
        seen = self._source.next(stopped)
        with self._lock:
            if seen is None:
                self._finish()
                return None
            self._kept.append(seen)
            while self._kept[0].time < seen.time - self._before:
                self._kept.popleft()
            if self._queue is not None:
                self._queue.put(seen)
                if seen.time >= self._until:
                    self._finish()
        return seen

    @property
    def latest(self) -> Observation | None:
        with self._lock:
            return self._kept[-1] if self._kept else None

    def save(self, what: str, until_closed: bool = False) -> None:
        """Starts a recording, or lengthens the one being written. Before the first picture there is nothing to save, and nothing happens."""
        with self._lock:
            if not self._kept:
                return
            self._until = max(self._until, math.inf if until_closed else self._kept[-1].time + self._after)
            if self._queue is not None:
                return
            name = f"auto-{what}-{datetime.now():%Y%m%d-%H%M%S}"
            # Worked out here, on the calling thread and before anything else changes, so that a change of data folder while the
            # recording is written cannot move it.
            path = data.recording_path(name)
            self.saving, self._queue = name, queue.SimpleQueue()
            for seen in self._kept:
                self._queue.put(seen)
            self._writer = threading.Thread(target=self._write, args=(path, what, self._queue), name="leafpeek clip")
            self._writer.start()

    def capture(self) -> None:
        """Saves the newest picture as a recording of one frame, `capture-` and the time. The name is taken at once, so that
        clicks in the same second get names of their own; the picture is written on a thread of its own."""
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
                # keeping.CAPTURE_NOTE: only captures with these notes are counted by the screenshot limit; see there before changing it.
                writer = RecordingWriter(data.recording_path(name), notes=keeping.CAPTURE_NOTE, start=seen.time)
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
        self._capturing = [t for t in self._capturing if t.is_alive()] + [thread]
        thread.start()

    def _finish(self) -> None:
        if self._queue is not None:
            self._queue.put(None)
            self._queue, self.saving, self._until = None, "", 0.0

    def _write(self, path: Path, what: str, waiting: queue.SimpleQueue) -> None:
        name = path.name
        try:
            first = waiting.get()
            with RecordingWriter(path, notes=f"saved by itself: {what}", start=first.time) as writer:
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
                self.failed = f"{name} could not be written: {error}"
                if self._queue is waiting:  # otherwise its pictures would pile up in memory
                    self._queue, self.saving, self._until = None, "", 0.0

    def close(self) -> None:
        with self._lock:
            self._finish()
        self._source.close()
        if self._writer is not None:
            self._writer.join(10)
        for thread in self._capturing:  # a picture asked for just before stopping is still saved
            thread.join(10)
