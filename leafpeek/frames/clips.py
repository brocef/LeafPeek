"""Keeping the last seconds of pictures, so that a recording can start before the moment that caused it."""

from __future__ import annotations

import logging
import math
import queue
import threading
from collections import deque
from datetime import datetime

from leafpeek.engine.inputs import FrameInput, Observation, Stopped
from leafpeek.frames import data
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform.base import Frame

log = logging.getLogger("leafpeek")


class Clips(FrameInput):
    """Another input, whose pictures can be saved after the fact: `save()` writes those of the last `before` seconds and of the next `after` seconds."""

    def __init__(self, source: FrameInput, before: float = 10, after: float = 15) -> None:
        self._source, self._before, self._after = source, before, after
        self._lock = threading.Lock()
        self._kept: deque[Observation] = deque()
        self._queue: queue.SimpleQueue[Observation | None] | None = None
        self._until = 0.0
        self._writer: threading.Thread | None = None
        self.saving = ""  # the name of the recording being written
        self.failed = ""  # why the last one that failed could not be written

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
            self.saving = f"auto-{what}-{datetime.now():%Y%m%d-%H%M%S}"
            self._queue = queue.SimpleQueue()
            for seen in self._kept:
                self._queue.put(seen)
            self._writer = threading.Thread(target=self._write, args=(self.saving, what, self._queue), name="leafpeek clip")
            self._writer.start()

    def _finish(self) -> None:
        if self._queue is not None:
            self._queue.put(None)
            self._queue, self.saving, self._until = None, "", 0.0

    def _write(self, name: str, what: str, waiting: queue.SimpleQueue) -> None:
        try:
            first = waiting.get()
            with RecordingWriter(data.recording_path(name), notes=f"saved by itself: {what}", start=first.time) as writer:
                seen = first
                while seen is not None:
                    if seen.pixels is not None:
                        writer.frame(Frame(pixels=seen.pixels, time=seen.time, window=seen.window))
                    elif seen.reason is not None:
                        writer.capture_failure(seen.reason, at=seen.time)
                    seen = waiting.get()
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
