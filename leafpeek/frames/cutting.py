"""Cutting recordings into parts worth keeping, and saying what each is for.

A part uses the same picture files as the recording it was cut from (as a second name for each, a "hard link"), so it takes no extra space and stays whole when
the other recording is deleted.
"""

from __future__ import annotations

import json
import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from leafpeek.frames import data, labels, recording


def _files(entry: dict[str, Any]) -> list[str]:
    return [entry["file"]] if "file" in entry else [c["file"] for c in entry.get("crops", [])]


def _link(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)
    except OSError:  # on another disk
        shutil.copy2(source, target)


def cut(source: Path, target: Path, start: float, end: float, category: str, notes: str) -> int:
    """Makes a recording of the seconds from `start` to `end` of another one. Returns its number of frames."""
    header, *body = recording.read_entries(source)
    kept = [e for e in body if start <= e["t"] <= end]
    frames = [e for e in kept if e["type"] == "frame"]
    if not frames:
        raise recording.RecordingError(f"{source.name} has no frames between {start} and {end} seconds")
    if target.exists():
        raise FileExistsError(f"a recording already exists at {target}; choose another name")
    if source.resolve() in target.resolve().parents:
        raise recording.RecordingError("a part cannot be inside the recording it is cut from: it would be deleted with it")
    wanted = {f for e in frames for f in _files(e)}
    if missing := sorted(f for f in wanted if not (source / f).exists()):
        raise recording.RecordingError(f"{source.name} has lost {len(missing)} pictures of this part, such as {missing[0]}")
    header |= {"category": category, "notes": notes, "cut_from": {"recording": source.name, "start": start, "end": end}}
    building = target.with_name(f".{target.name}.unfinished")  # so that a part under its own name is always whole
    shutil.rmtree(building, ignore_errors=True)
    building.mkdir(parents=True)
    try:
        for name in wanted:
            _link(source / name, building / name)
        lines = (json.dumps(e, ensure_ascii=False) + "\n" for e in [header, *({**e, "t": round(e["t"] - start, 4)} for e in kept)])
        (building / recording.ENTRIES_FILE).write_text("".join(lines), encoding="utf-8")
        for frame, label in (labels.read(source) if (source / labels.FILE).exists() else {}).items():
            if frame in wanted:
                labels.save(building, label)
                if label.get("checked_by"):
                    labels.mark_checked(building, frame, label["checked_by"])
        building.rename(target)
    except BaseException:  # also Ctrl+C
        shutil.rmtree(building, ignore_errors=True)
        raise
    return len(frames)


def describe(path: Path, category: str, notes: str | None = None) -> None:
    """Changes what a recording is for. The recording itself is not touched, since it may still be being written."""
    next(recording.read_entries(path))  # an error unless it is a recording
    about = recording.read_about(path) | {"category": category} | ({} if notes is None else {"notes": notes})
    new = path / (recording.ABOUT_FILE + ".new")
    new.write_text(json.dumps(about, ensure_ascii=False), encoding="utf-8")
    new.replace(path / recording.ABOUT_FILE)


def listing() -> Iterator[tuple[str, str, float, int, int, str]]:
    """Each recording's category, name, seconds, frames, bytes and notes, by category. The bytes are what deleting it alone would free."""
    found = []
    for path in data.recordings_folder().iterdir():
        if path.name.startswith("."):  # an unfinished part
            continue
        try:
            header, *body = recording.read_entries(path)
        except (recording.RecordingError, ValueError):
            continue
        size = sum(f.stat().st_size for f in path.rglob("*") if f.is_file() and f.stat().st_nlink == 1)
        found.append((header.get("category", ""), path.name, body[-1]["t"] if body else 0.0, sum(e["type"] == "frame" for e in body), size, header.get("notes", "")))
    yield from sorted(found)
