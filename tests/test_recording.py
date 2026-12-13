"""The recording format (spec "Recording format"; design section 14.2)."""

from __future__ import annotations

import builtins
import json
import shutil
from pathlib import Path

import cv2
import numpy as np
import pytest

from conftest import make_frame, make_window
from leafpeek.frames import data, recording
from leafpeek import platform
from leafpeek.platform.base import CaptureReason


def test_the_leafpeek_folder_comes_from_the_environment_or_the_home_folder(data_folder, monkeypatch):
    assert data.recordings_folder() == data_folder / "recordings" and data.leafpeek_folder() == data_folder
    monkeypatch.delenv("LEAFPEEK_DATA")
    assert data.leafpeek_folder() == Path.home() / "LeafPeekData"


def core_yaml(folder, text):
    (folder / "settings").mkdir(parents=True)
    (folder / "settings" / "core.yaml").write_text(text, encoding="utf-8")


def test_the_data_folder_can_be_moved_by_the_core_s_setting(tmp_path, monkeypatch, fake_home):
    """Criterion 15, the function half. "~/x" below makes its folder, which must not be in the real home folder (fake_home)."""
    first, second, elsewhere = tmp_path / "first", tmp_path / "second", tmp_path / "elsewhere"
    monkeypatch.setenv("LEAFPEEK_DATA", str(first))
    (tmp_path / "a file").write_text("", encoding="utf-8")  # no folder can be made under an ordinary file, on any system
    core_yaml(first, f"data_folder: '{elsewhere}'\n")
    assert data.data_folder() == elsewhere and data.recordings_folder() == elsewhere / "recordings" and data.leafpeek_folder() == first
    monkeypatch.setenv("LEAFPEEK_DATA", str(second))  # a fresh answer, not the one kept for the first folder
    assert data.data_folder() == second
    for value in ("relative/folder", str(tmp_path / "a file" / "cannot" / "be" / "made"), 3):
        assert data.chosen_data_folder(value, second)[0] == second and data.chosen_data_folder(value, second)[1]
    assert data.chosen_data_folder("", second) == (second, "")
    assert data.chosen_data_folder("~/x", second)[0] == Path.home() / "x" == fake_home / "x"  # never the real home folder


@pytest.mark.parametrize("text", ["", "data_folder: ''\n", "data_folder: [\n", "data_folder: relative\n", "data_folder: 5\n"])
def test_without_a_usable_data_folder_everything_is_in_the_leafpeek_folder(tmp_path, monkeypatch, text):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    core_yaml(tmp_path / "data", text)
    assert data.data_folder() == tmp_path / "data"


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
    assert header["format"] == 1 and header["clock"] == "monotonic" and header["notes"] == "test"
    assert header["platform"] == platform.system_name() and header["os"] == platform.system_details()  # asked of the platform layer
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
    lines = (path / "recording.jsonl").read_text(encoding="utf-8").splitlines()
    lines[2] = lines[2][:10]
    (path / "recording.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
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
    lines = (path / "recording.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(lines[-1])["text"] == "first"
    writer.close()


def test_a_close_whose_flush_fails_still_closes_the_file(tmp_path, monkeypatch):
    """Review round 1, fix 10: so that the clean-up after the error can remove the folder (Windows cannot delete an open file)."""
    writer = recording.RecordingWriter(tmp_path / "r", notes="test")

    def fsync(descriptor):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording.os, "fsync", fsync)
    with pytest.raises(OSError):
        writer.close()
    assert writer._file.closed
    shutil.rmtree(tmp_path / "r")
    assert not (tmp_path / "r").exists()


def test_a_header_that_cannot_be_written_closes_the_file(tmp_path, monkeypatch):
    opened = []

    def spying(*args, **kwargs):
        opened.append(builtins.open(*args, **kwargs))
        return opened[-1]

    def write(self, entry):
        raise OSError("the disk is full")

    monkeypatch.setattr(recording, "open", spying, raising=False)
    monkeypatch.setattr(recording.RecordingWriter, "_write", write)
    with pytest.raises(OSError):
        recording.RecordingWriter(tmp_path / "r", notes="test")
    assert len(opened) == 1 and opened[0].closed
    shutil.rmtree(tmp_path / "r")


def test_a_writer_fills_a_folder_its_caller_made(tmp_path):
    path = tmp_path / "r"
    path.mkdir()
    with recording.RecordingWriter(path, notes="made", start=0.0, made=True) as writer:
        writer.frame(make_frame(seed=3, at=0.5))
    entries = list(recording.read_entries(path))
    assert entries[0]["notes"] == "made" and [e["type"] for e in entries[1:]] == ["frame"]


@pytest.mark.parametrize("holds_a_file", [False, True])
def test_a_made_folder_must_exist_and_be_empty(tmp_path, holds_a_file):
    path = tmp_path / "r"
    if holds_a_file:
        path.mkdir()
        (path / "theirs.txt").write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        recording.RecordingWriter(path, made=True)
    if holds_a_file:
        assert sorted(p.name for p in path.iterdir()) == ["theirs.txt"] and (path / "theirs.txt").read_text(encoding="utf-8") == "keep"
    else:
        assert not path.exists()
