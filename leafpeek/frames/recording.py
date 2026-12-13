"""Writing and reading recordings (design section 14.2; milestone 0 spec, "Recording format").

A recording is a folder holding `recording.jsonl` (one JSON object per line, in time order) and `frames/`
(one lossless PNG per whole frame). The writer writes each PNG before its line and flushes every line, so a
recording cut short by a crash is valid up to its last complete line; the reader ignores an incomplete last line.
"""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any


import leafpeek
from leafpeek.frames import pictures
from leafpeek import platform
from leafpeek.platform.base import CaptureReason, Frame, GameWindow

FORMAT = 1
ENTRIES_FILE = "recording.jsonl"
FRAMES_FOLDER = "frames"
ABOUT_FILE = "about.json"  # what was said about the recording later; it replaces those parts of the header


class RecordingError(ValueError):
    pass


def _geometry(window: GameWindow) -> dict[str, Any]:
    return {
        "geometry": {"x": window.screen.x, "y": window.screen.y, "width": window.screen.width, "height": window.screen.height},
        "drawing": {"width": window.drawing.width, "height": window.drawing.height},
    }


class RecordingWriter:
    """Writes one recording. Times are seconds on a monotonic clock, counted from the header's moment.

    `clock` must be the same clock whose readings are passed as `at` and as frame times; tests pass a fake one.
    `start` is the clock reading that time 0 stands for, when that is earlier than now.
    `made`: `path` is a folder the caller has just made, empty; only `frames/` is made inside it. Without it, `path` must not exist."""

    def __init__(self, path: Path, notes: str = "", clock: Callable[[], float] = time.monotonic,
                 start: float | None = None, made: bool = False) -> None:
        self.path = Path(path)
        if made:
            if not self.path.is_dir():
                raise FileExistsError(f"the folder for this recording was not made: {self.path}")
            if any(self.path.iterdir()):
                raise FileExistsError(f"the folder for this recording is not empty: {self.path}")
            (self.path / FRAMES_FOLDER).mkdir()
        else:
            if self.path.exists():
                raise FileExistsError(f"a recording already exists at {self.path}; choose another name")
            (self.path / FRAMES_FOLDER).mkdir(parents=True)
        self._file = open(self.path / ENTRIES_FILE, "x", encoding="utf-8")
        try:
            self._clock = clock
            self._start = clock() if start is None else start
            self._frames = 0
            self._write({
                "type": "header",
                "format": FORMAT,
                "created": datetime.now().astimezone().isoformat(timespec="seconds"),
                "clock": "monotonic",
                "leafpeek": leafpeek.__version__,
                "platform": platform.system_name(),
                "os": platform.system_details(),
                "notes": notes,
            })
        except BaseException:
            # Closed before the caller removes the half-made folder: Windows cannot delete a file that is still open (G).
            self._file.close()
            raise

    @property
    def start(self) -> float:
        """The monotonic clock reading that recording time 0 stands for."""
        return self._start

    @property
    def frame_count(self) -> int:
        return self._frames

    def now(self) -> float:
        return round(self._clock() - self._start, 4)

    def _time(self, at: float | None) -> float:
        """A recording time from a monotonic clock reading, or now."""
        return self.now() if at is None else round(at - self._start, 4)

    def _write(self, entry: dict[str, Any]) -> None:
        self._file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self._file.flush()

    def frame(self, frame: Frame, took: float | None = None) -> str:
        """Saves the frame as a PNG, then its entry. `frame.time` is a monotonic clock reading; `took` is how many
        seconds the capture took, when it was timed."""
        self._frames += 1
        name = f"{FRAMES_FOLDER}/{self._frames:06d}.png"
        pictures.write(self.path / name, frame.pixels)
        self._write({"type": "frame", "t": self._time(frame.time), "window": frame.window.id,
                     **_geometry(frame.window), "format": "png", "file": name,
                     **({} if took is None else {"took": round(took, 4)})})
        return name

    def capture_failure(self, reason: CaptureReason, detail: str = "", at: float | None = None) -> None:
        self._write({"type": "capture_failure", "t": self._time(at), "reason": reason.value, "detail": detail})

    def window_found(self, window: GameWindow, at: float | None = None) -> None:
        self._write({"type": "window_found", "t": self._time(at), "window": window.id, **_geometry(window)})

    def window_lost(self, window: GameWindow, at: float | None = None) -> None:
        self._write({"type": "window_lost", "t": self._time(at), "window": window.id, **_geometry(window)})

    def note(self, text: str, at: float | None = None) -> None:
        self._write({"type": "note", "t": self._time(at), "text": text})

    def entry(self, entry: dict[str, Any], at: float | None = None) -> None:
        """Any other entry type (guided collection's `step` and `step_end`), stamped with the time."""
        self._write({"type": entry["type"], "t": self._time(at), **{k: v for k, v in entry.items() if k != "type"}})

    def close(self) -> None:
        if self._file.closed:
            return
        try:
            self._file.flush()
            os.fsync(self._file.fileno())
        finally:  # closed even when the flush fails (a full disk), so that a clean-up after the error can remove the folder
            self._file.close()

    def __enter__(self) -> RecordingWriter:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


def read_entries(path: Path) -> Iterator[dict[str, Any]]:
    """Every entry of a recording, in order. An incomplete last line is ignored; any other bad line is an error."""
    entries_file = Path(path) / ENTRIES_FILE
    if not entries_file.exists():
        raise RecordingError(f"{path} is not a recording: it has no {ENTRIES_FILE}")
    lines = entries_file.read_text(encoding="utf-8").split("\n")
    complete = len(lines) - 1  # text after the last newline is an unfinished line
    for number, line in enumerate(lines, start=1):
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as error:
            if number > complete:
                return
            raise RecordingError(f"{entries_file}: line {number} is not valid JSON ({error})") from error
        if number > complete:
            return  # parsed, but it never got its newline: the writer was stopped mid-line
        if number == 1 and entry.get("type") != "header":
            raise RecordingError(f"{entries_file}: line 1 is not a header")
        if number == 1 and entry.get("format") != FORMAT:
            raise RecordingError(f"{entries_file}: format {entry.get('format')} is not one this version reads ({FORMAT})")
        if number == 1:
            entry |= read_about(path)
        yield entry


def read_about(path: Path) -> dict[str, Any]:
    file = Path(path) / ABOUT_FILE
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
