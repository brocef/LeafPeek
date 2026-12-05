"""Labels: what a person (or Claude) says a recorded frame shows (milestone 0 spec, "Recording format").

`labels.jsonl` sits in the recording's folder, one line per labelled frame. Saving one label re-reads the file,
replaces only that frame's line and writes through a temporary file and a rename, so a draft another process
wrote meanwhile is kept. `checked_by` is set only by `mark_checked`. Labels never guess: a value that is visible
but not certain is left out of `values` and named in `uncertain`.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

FILE = "labels.jsonl"
VALUE_NAMES = ("level", "exp", "exp_percent", "exp_format", "hp", "hp_max", "mp", "mp_max", "character_name", "job")


def new(frame: str, display: dict[str, Any], drafted_by: str) -> dict[str, Any]:
    return {"frame": frame, "display": dict(display), "values": {}, "covered": [], "uncertain": [], "blurred": [],
            "drafted_by": drafted_by, "checked_by": None}


def read(recording: Path) -> dict[str, dict[str, Any]]:
    """Every label, by frame file, in file order. A later line for the same frame wins."""
    path = Path(recording) / FILE
    if not path.exists():
        return {}
    found: dict[str, dict[str, Any]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            label = json.loads(line)
            found[label["frame"]] = label
    return found


def _write(recording: Path, found: dict[str, dict[str, Any]]) -> None:
    path = Path(recording) / FILE
    temporary = path.with_suffix(".jsonl.tmp")
    with open(temporary, "w", encoding="utf-8") as file:
        for label in found.values():
            file.write(json.dumps(label, ensure_ascii=False) + "\n")
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, path)


def save(recording: Path, label: dict[str, Any]) -> None:
    """Saves one frame's label, keeping every other line as it is now on disk. Never changes `checked_by`."""
    found = read(recording)
    previous = found.get(label["frame"])
    label = dict(label)
    label["checked_by"] = previous["checked_by"] if previous else None
    found[label["frame"]] = label
    _write(recording, found)


def mark_checked(recording: Path, frame: str, who: str) -> None:
    found = read(recording)
    found[frame]["checked_by"] = who
    _write(recording, found)


def prefill(recording: Path, frames: Iterable[str], display: dict[str, Any], drafted_by: str) -> int:
    """Adds a label holding only the display settings for each frame that has none; returns how many it added."""
    found = read(recording)
    added = 0
    for frame in frames:
        if frame not in found:
            found[frame] = new(frame, display, drafted_by)
            added += 1
    if added:
        _write(recording, found)
    return added
