"""The recording format (spec "Recording format"; design section 14.2)."""

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from conftest import make_frame, make_window
from leafpeek.frames import data, recording
from leafpeek.platform.base import CaptureReason


def test_the_data_folder_comes_from_the_environment_or_the_home_folder(data_folder, monkeypatch):
    assert data.recordings_folder() == data_folder / "recordings"
    monkeypatch.delenv("LEAFPEEK_DATA")
    assert data.data_folder() == Path.home() / "LeafPeekData"


def write_sample(path):
    with recording.RecordingWriter(path, notes="test") as writer:
        window = make_window()
        writer.window_found(window)
        writer.frame(make_frame(seed=1, window=window))
        writer.note("stand still")
        writer.capture_failure(CaptureReason.MINIMIZED, "minimised by the player")
        writer.frame(make_frame(seed=2, window=window))
        writer.window_lost(window)
    return path


def test_entries_come_back_in_order_with_their_fields(tmp_path):
    path = write_sample(tmp_path / "rec")
    entries = list(recording.read_entries(path))
    assert [e["type"] for e in entries] == [
        "header", "window_found", "frame", "note", "capture_failure", "frame", "window_lost",
    ]
    header = entries[0]
    assert header["format"] == 1 and header["clock"] == "monotonic" and header["platform"] and header["notes"] == "test"
    times = [e["t"] for e in entries[1:]]
    assert times == sorted(times) and times[0] >= 0
    frame = entries[2]
    assert frame["file"] == "frames/000001.png" and frame["format"] == "png"
    assert frame["drawing"] == {"width": 32, "height": 24}
    assert frame["geometry"] == {"x": 100, "y": 50, "width": 32, "height": 24}
    assert entries[4]["reason"] == "minimized" and entries[4]["detail"] == "minimised by the player"


def test_png_pixels_equal_the_frame_exactly(tmp_path):
    path = write_sample(tmp_path / "rec")
    saved = cv2.imread(str(path / "frames" / "000002.png"), cv2.IMREAD_UNCHANGED)
    assert np.array_equal(saved, make_frame(seed=2).pixels)


def test_a_cut_off_last_line_is_ignored(tmp_path):
    path = write_sample(tmp_path / "rec")
    with open(path / "recording.jsonl", "a", encoding="utf-8") as file:
        file.write('{"type": "frame", "t": 9.0, "fil')
    assert [e["type"] for e in recording.read_entries(path)][-1] == "window_lost"


def test_a_broken_line_before_the_end_is_an_error(tmp_path):
    path = write_sample(tmp_path / "rec")
    lines = (path / "recording.jsonl").read_text().splitlines()
    lines[2] = lines[2][:10]
    (path / "recording.jsonl").write_text("\n".join(lines) + "\n")
    with pytest.raises(recording.RecordingError, match="line 3"):
        list(recording.read_entries(path))


def test_an_existing_recording_is_never_overwritten(tmp_path):
    path = write_sample(tmp_path / "rec")
    with pytest.raises(FileExistsError):
        recording.RecordingWriter(path)


def test_every_line_is_written_before_the_writer_closes(tmp_path):
    path = tmp_path / "rec"
    writer = recording.RecordingWriter(path)
    writer.note("first")
    lines = (path / "recording.jsonl").read_text().splitlines()
    assert json.loads(lines[-1])["text"] == "first"
    writer.close()
