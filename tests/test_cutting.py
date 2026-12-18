"""Cutting recordings into parts, and their categories."""

from __future__ import annotations

import shutil

import cv2
import numpy as np
import pytest

from conftest import make_frame
from leafpeek import cli
from leafpeek.frames import cutting, data, labels, recording
from leafpeek.frames.recording import RecordingWriter
from leafpeek.tools.moments import level_up_text
from leafpeek.platform.base import CaptureReason, Frame
from test_status_bar import frame_with


@pytest.fixture(autouse=True)
def source(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    path = data.recording_path("long")
    with RecordingWriter(path, start=0.0) as writer:
        for i in range(40):
            writer.frame(make_frame(seed=i, at=i / 4))
        writer.note("the end", at=9.9)
    for i in (3, 21):
        labels.save(path, {**labels.new(f"frames/{i:06d}.png", {"ui_size": None, "filter": None}, "claude"), "values": {"level": i}})
    labels.mark_checked(path, "frames/000021.png", "somebody")
    return path


def cut(*more):
    return cli.main(["recording", "cut", "long", "part", "--start", "4", "--end", "6", "--category", "level-up", *more])


def test_a_part_is_whole_without_the_recording_it_came_from(source, capsys):
    before = (source / "recording.jsonl").read_bytes()
    assert cut("--notes", "41 to 42") == 0
    assert (source / "recording.jsonl").read_bytes() == before
    first = cv2.imread(str(source / "frames/000017.png"))
    shutil.rmtree(source)
    part = data.recording_path("part")
    frames = [e for e in recording.read_entries(part) if e["type"] == "frame"]
    assert [e["t"] for e in frames] == [i / 4 for i in range(9)]
    assert (cv2.imread(str(part / frames[0]["file"])) == first).all()
    found = labels.read(part)
    assert list(found) == ["frames/000021.png"] and found["frames/000021.png"]["checked_by"] == "somebody"
    assert cli.main(["recording", "info", "part"]) == 0
    shown = capsys.readouterr().out
    assert "cut from: long, 4 to 6 s" in shown and "category: level-up" in shown and "41 to 42" in shown


def test_pictures_take_no_extra_space(source):
    cut()
    assert (data.recording_path("part") / "frames/000020.png").samefile(source / "frames/000020.png")


def test_nothing_is_replaced_and_an_empty_part_is_refused(capsys):
    assert cut() == 0 and cut() == 1
    assert "already exists" in capsys.readouterr().out
    assert cli.main(["recording", "cut", "long", "late", "--start", "50", "--end", "60", "--category", "x"]) == 1
    assert not data.recording_path("late").exists()


def test_categories_are_listed_and_can_change(source, capsys):
    cut("--notes", "41 to 42")
    assert cli.main(["recording", "describe", "long", "--category", "gameplay"]) == 0
    assert len(list(recording.read_entries(source))) == 42
    cli.main(["recording", "list"])
    lines = capsys.readouterr().out.splitlines()[-2:]
    assert [line.split()[:2] for line in lines] == [["gameplay", "long"], ["level-up", "part"]]


def test_the_moments_of_a_recording(tmp_path, capsys):
    path = data.recording_path("played")
    with RecordingWriter(path, start=0.0) as writer:
        for i, name in enumerate(["level-41"] * 4 + [None] * 2 + ["level-41"] * 2 + ["level-42"] * 6):
            frame = frame_with(name or "level-41", at=i / 4)
            writer.frame(frame if name else Frame(pixels=np.zeros((768, 1366, 3), np.uint8), time=i / 4, window=frame.window))
        writer.capture_failure(CaptureReason.MINIMIZED, at=3.5)
        writer.capture_failure(CaptureReason.MINIMIZED, at=3.75)
    assert cli.main(["recording", "moments", "played"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split("s  ")[1] for line in lines[:-1]] == ["map change, or another black picture", "level-up, 41 to 42", "no pictures: minimized"]
    assert cv2.imread(lines[-1].removeprefix("overview: ")).shape == (4 * 270, 4 * 480, 3)


def test_a_level_up_with_a_level_not_known_shows_a_question_mark():
    assert level_up_text(41, 42) == "level-up, 41 to 42"
    assert level_up_text(None, None) == "level-up, ? to ?"


def test_a_recording_can_be_described_while_it_is_being_written(source):
    path = data.recording_path("running")
    with RecordingWriter(path, start=0.0) as writer:
        writer.frame(make_frame(seed=1, at=0))
        assert cli.main(["recording", "describe", "running", "--category", "shop", "--notes", "new"]) == 0
        writer.frame(make_frame(seed=2, at=1))
    header, *frames = recording.read_entries(path)
    assert len(frames) == 2 and (header["category"], header["notes"]) == ("shop", "new")


def test_an_interrupted_cut_leaves_nothing_behind(source, monkeypatch):
    def interrupted(*_):
        raise KeyboardInterrupt

    with monkeypatch.context() as patch:
        patch.setattr(labels, "save", interrupted)
        with pytest.raises(KeyboardInterrupt):
            cut()
    assert [p.name for p in data.recordings_folder().iterdir()] == ["long"]
    assert cut() == 0


def test_a_missing_picture_and_a_part_inside_the_recording_are_refused(source, capsys):
    (source / "frames/000020.png").unlink()
    assert cut() == 1 and "000020.png" in capsys.readouterr().out
    assert cli.main(["recording", "cut", "long", str(source / "part"), "--start", "0", "--end", "1", "--category", "x"]) == 1
    assert [p.name for p in data.recordings_folder().iterdir()] == ["long"]


def test_the_listed_size_is_what_deleting_frees(source):
    before = {name: size for _, name, _, _, size, _ in cutting.listing()}["long"]
    cut()
    sizes = {name: size for _, name, _, _, size, _ in cutting.listing()}
    shared = sum((data.recording_path("part") / f"frames/{i:06d}.png").stat().st_size for i in range(17, 26))
    assert sizes["long"] == before - shared and sizes["part"] < shared
