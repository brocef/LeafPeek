"""Plays one small story with the LeafPeek that the import path gives, and prints the files that it wrote, as JSON: for `rust/books/old-recordings/`. That LeafPeek may
be an old one, so only what every version from 0.1.0 on has is used here.

    git archive v0.1.0 leafpeek | tar -x -C <empty folder>
    python tools/answers_recordings_old.py <that folder> > rust/books/old-recordings/0.1.0.json

The time, the time zone and the system are given, so the same version always writes the same but for the bytes of its pictures."""

from __future__ import annotations

import contextlib
import datetime
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest import mock


class Now(datetime.datetime):
    given = None

    @classmethod
    def now(cls, tz=None):
        return cls.given

    def astimezone(self, tz=None):
        return self


Now.given = Now(2026, 12, 1, 20, 15, 30, 250, tzinfo=datetime.timezone(datetime.timedelta(hours=9)))


def pixels(shade: int):
    import numpy as np

    found = np.full((6, 8, 3), (shade, 40, 200 - shade), np.uint8)
    found[2:4, 1:5] = (10, shade, 250)
    return found


def story(root: Path) -> None:
    from leafpeek.engine.inputs import Observation
    from leafpeek.frames import cutting, debug, keeping, labels, recording
    from leafpeek.platform.base import CaptureReason, Frame, GameWindow, Rect, Size

    window = GameWindow(7, "MapleStory", "Made-up window", Rect(10.5, 20, 8, 6), Size(8, 6))
    all_of_it = root / "recordings" / "made-up-evening"
    with recording.RecordingWriter(all_of_it, notes="an evening — made up", clock=lambda: 109.0, start=100.0) as writer:
        writer.window_found(window, at=100.0)
        writer.entry({"type": "step", "id": "stand", "settings": {"ui_size": "default", "filter": None}}, at=100.1)
        for number in range(4):
            writer.frame(Frame(pixels=pixels(30 * number), time=100.25 + number, window=window), took=0.01234 if number else None)
        writer.capture_failure(CaptureReason.WINDOW_GONE, "it was closed", at=104.5)
        writer.window_lost(window, at=104.5)
        writer.entry({"type": "step_end", "id": "stand"}, at=104.75)
        writer.note("done")
    display = {"ui_size": "default", "filter": None}
    labels.prefill(all_of_it, ["frames/000001.png", "frames/000002.png"], display, "draft")
    labels.save(all_of_it, labels.new("frames/000002.png", display, "draft") | {"values": {"level": 31, "exp_percent": 12.5, "character_name": "Hero A"}, "covered": ["job"]})
    labels.mark_checked(all_of_it, "frames/000002.png", "a person")
    cutting.cut(all_of_it, root / "recordings" / "made-up-part", 1.0, 3.5, "checking", "two pictures")
    cutting.describe(all_of_it, "building", "all of it")
    with recording.RecordingWriter(root / "recordings" / "capture-20261201-201530", notes=keeping.CAPTURE_NOTE, clock=lambda: 50.0) as writer:
        writer.frame(Frame(pixels=pixels(99), time=50.0, window=window))
    debug.save(Observation(1.0, window, pixels(77), None), {"level": "no text"}, root / "debug")


def main() -> int:
    sys.path.insert(0, sys.argv[1])
    from leafpeek import platform
    from leafpeek.frames import debug, recording

    assert Path(platform.__file__).is_relative_to(Path(sys.argv[1]).resolve()), "another LeafPeek was imported"
    with tempfile.TemporaryDirectory() as folder, contextlib.ExitStack() as given:
        for place, name, value in ((recording, "datetime", Now), (debug, "datetime", Now), (platform, "system_name", lambda: "windows"),
                                   (platform, "system_details", lambda: "Windows-11 (AMD64)")):
            given.enter_context(mock.patch.object(place, name, value))
        story(Path(folder))
        files = {}
        for path in sorted(Path(folder).rglob("*")):
            if path.is_file():
                name = path.relative_to(folder).as_posix()
                files[name] = {"hex": path.read_bytes().hex()} if name.endswith(".png") else {"text": path.read_bytes().decode()}
    sys.stdout.write(json.dumps(files, indent=1, ensure_ascii=True).replace(os.linesep, "\n") + "\n")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")
    raise SystemExit(main())
