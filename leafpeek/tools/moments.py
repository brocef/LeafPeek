"""What happens in a recording, and an overview picture of it, for choosing what to keep (docs/recordings.md)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

from leafpeek.frames import pictures
from leafpeek.engine.inputs import Observation
from leafpeek.engine.loop import Engine
from leafpeek.frames import recording, replay
from leafpeek.platform.base import CaptureReason

DARK = 6  # the average brightness of the black picture between two maps
ACROSS, WIDTH = 4, 480  # the overview's pictures in a row, and their width


def moments(path: Path) -> Iterator[tuple[float, str]]:
    """Map changes, level-ups, deaths, and times without pictures."""
    engine, dark, away = Engine(helpers=["level_ups", "deaths"]), False, False
    for entry in recording.read_entries(path):
        if entry["type"] == "frame":
            pixels = replay.load_pixels(path, entry)
            seen = Observation(entry["t"], replay.window_of(entry), pixels, None)
            was, dark = dark, float(pixels.mean()) < DARK
            if dark and not was:
                yield entry["t"], "map change, or another black picture"
            away = False
        elif entry["type"] == "capture_failure":
            seen = Observation(entry["t"], None, None, CaptureReason(entry["reason"]))
            if not away:
                yield entry["t"], f"no pictures: {entry['reason']}"
            away = True
        else:
            continue
        for event in engine.process(seen):
            if event.kind == "level_up":
                yield event.time, level_up_text(event.data["old"], event.data["new"])
            elif event.kind == "died":
                yield event.time, "death"


def level_up_text(old: int | None, new: int | None) -> str:
    """How a level-up is named, with ? for a level LeafPeek counted the level-up without reading."""
    return f"level-up, {'?' if old is None else old} to {'?' if new is None else new}"


def overview(path: Path, target: Path, count: int = 16) -> None:
    """Small pictures from the whole recording, with their times. It shows other players' names, so it must stay out of the repository."""
    frames = [e for e in recording.read_entries(path) if e["type"] == "frame"]
    if not frames:
        raise recording.RecordingError(f"{path.name} has no frames")
    small_ones = []
    for i in np.linspace(0, len(frames) - 1, count).astype(int):
        small = cv2.resize(replay.load_pixels(path, frames[i]), (WIDTH, WIDTH * 9 // 16), interpolation=cv2.INTER_AREA)
        cv2.putText(small, f"{frames[i]['t']:.0f} s", (6, small.shape[0] - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        small_ones.append(small)
    small_ones += [np.zeros_like(small_ones[0])] * (-count % ACROSS)
    target.parent.mkdir(parents=True, exist_ok=True)
    pictures.write(target, np.vstack([np.hstack(small_ones[i:i + ACROSS]) for i in range(0, len(small_ones), ACROSS)]))
