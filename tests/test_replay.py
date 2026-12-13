"""The replay source and `leafpeek recording info`."""

from __future__ import annotations

import json

import numpy as np

from conftest import make_frame, make_window
from leafpeek import cli
from leafpeek.frames import recording
from leafpeek.frames.replay import Replay
from leafpeek.platform.base import CaptureReason


def write_sample(path):
    window = make_window()
    with recording.RecordingWriter(path, notes="sample") as writer:
        writer.window_found(window)
        writer.frame(make_frame(seed=1, window=window))
        writer.note("open the inventory")
        writer.capture_failure(CaptureReason.MINIMIZED)
        writer.capture_failure(CaptureReason.MINIMIZED)
        writer.frame(make_frame(seed=2, window=window))
        writer.window_lost(window)
    return path


def test_replay_returns_every_entry_in_the_recorded_order(tmp_path):
    path = write_sample(tmp_path / "rec")
    assert list(Replay(path).entries()) == list(recording.read_entries(path))


def test_replay_works_as_a_window_finder_and_frame_source(tmp_path):
    path = write_sample(tmp_path / "rec")
    replay = Replay(path)
    window = replay.find_game_window()
    assert window.id == 7 and window.drawing.width == 32
    results = [replay.grab(window, timeout=1.0) for _ in range(3)]
    assert np.array_equal(results[0].frame.pixels, make_frame(seed=1).pixels)
    assert results[0].frame.window.screen.x == 100
    assert results[1].reason is CaptureReason.MINIMIZED
    assert results[2].reason is CaptureReason.MINIMIZED
    assert replay.grab(window, timeout=1.0).frame is not None
    assert replay.refresh(window) is None  # the window was lost after the last frame
    assert replay.grab(window, timeout=1.0).reason is CaptureReason.WINDOW_GONE


def test_replay_accepts_frames_stored_as_crops(tmp_path):
    path = write_sample(tmp_path / "rec")
    lines = (path / "recording.jsonl").read_text(encoding="utf-8").splitlines()
    entry = json.loads(lines[2])
    crop = make_frame(seed=3, width=4, height=2).pixels
    import cv2
    cv2.imwrite(str(path / "frames" / "crop.png"), crop)
    del entry["file"]
    entry["crops"] = [{"x": 5, "y": 6, "file": "frames/crop.png"}]
    lines[2] = json.dumps(entry)
    (path / "recording.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    replay = Replay(path)
    frame = replay.grab(replay.find_game_window(), timeout=1.0).frame
    assert np.array_equal(frame.pixels[6:8, 5:9], crop)
    assert frame.pixels[0, 0].tolist() == [0, 0, 0]


def test_recording_info_summarises_a_recording(tmp_path, capsys):
    path = write_sample(tmp_path / "rec")
    assert cli.main(["recording", "info", str(path)]) == 0
    out = capsys.readouterr().out
    assert "frames: 2" in out
    assert "capture failures: 2 (minimized: 2)" in out
    assert "drawing sizes: 32 × 24" in out
    assert "open the inventory" in out
    assert "gaps: 1" in out


def test_info_shows_each_attempt_of_a_redone_step_and_counts_labelled_frames_once(tmp_path):
    # Review round 1, finding 2: step ends were matched by step id alone, so a discarded attempt showed as kept.
    from leafpeek.tools import info

    path = tmp_path / "rec"
    with recording.RecordingWriter(path) as writer:
        writer.entry({"type": "step", "id": "first", "attempt": 1}, at=writer.start + 1)
        writer.entry({"type": "step_end", "id": "first", "attempt": 1, "discarded": True, "ended": "redo"}, at=writer.start + 2)
        writer.entry({"type": "step", "id": "first", "attempt": 2}, at=writer.start + 3)
        writer.entry({"type": "step_end", "id": "first", "attempt": 2, "discarded": False, "ended": "time"}, at=writer.start + 4)
    line = '{"frame": "frames/000001.png", "checked_by": null}\n'
    (path / "labels.jsonl").write_text(line + line.replace("null", '"owner"'), encoding="utf-8")  # a later line for the same frame wins
    lines = info.summarise(path)
    assert "       1.0 s  first (discarded)" in lines and "       3.0 s  first" in lines
    assert "labelled frames: 1 (1 checked)" in lines
