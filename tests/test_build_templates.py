"""`leafpeek build-templates --levels-only`: a new level digit is added from labelled frames, and nothing else changes."""

from __future__ import annotations

import argparse
import json
import shutil

import cv2
import numpy as np
import pytest
from test_status_bar import EXPECTED, frame_with

from leafpeek.builtin import status_bar as bar
from leafpeek.frames import labels
from leafpeek.tools import build_templates



@pytest.fixture
def setting(tmp_path, monkeypatch):
    """A data folder with an empty recording, and a copy of the templates whose level digits lack the "1"."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "data"))
    templates = tmp_path / "templates"
    shutil.copytree(build_templates.TEMPLATES, templates)
    levels = json.loads((templates / "level.json").read_text(encoding="utf-8"))
    one = levels.pop("1")
    (templates / "level.json").write_text(json.dumps(levels, indent=1) + "\n", encoding="utf-8")
    monkeypatch.setattr(build_templates, "TEMPLATES", templates)
    recording = tmp_path / "data/recordings/levels"
    (recording / "frames").mkdir(parents=True)
    return recording, templates, levels, one


def add(recording, pixels, level=41, checked="brian", frame="000001"):
    cv2.imwrite(str(recording / "frames" / f"{frame}.png"), pixels)
    label = labels.new(f"frames/{frame}.png", {"ui_size": None, "filter": None}, "claude")
    label["values"] = {"level": level}
    labels.save(recording, label)
    if checked:
        labels.mark_checked(recording, f"frames/{frame}.png", checked)
    return f"{recording.name}:{frame}"


def build(*frames, levels_only=True):
    return build_templates.run(argparse.Namespace(frames=list(frames), levels_only=levels_only))


def refused(capsys, *frames, levels_only=True):
    """The one line that says why, after a refusal; never a traceback."""
    assert build(*frames, levels_only=levels_only) == 1
    out, err = capsys.readouterr()
    assert not out and err.count("\n") == 1 and err.startswith("build-templates: ") and "Traceback" not in err
    return err


@pytest.mark.parametrize("doubled", [False, True])
def test_a_missing_digit_is_added_and_the_others_are_kept(setting, doubled):
    recording, templates, before, one = setting
    pixels = frame_with("level-41").pixels
    other = {name: (templates / name).read_bytes() for name in ("numbers.json", "lv.png")}
    assert build(add(recording, pixels.repeat(2, 0).repeat(2, 1) if doubled else pixels)) == 0
    after = json.loads((templates / "level.json").read_text(encoding="utf-8"))
    assert after == {**before, "1": one} and list(after) == sorted(after)
    assert all((templates / name).read_bytes() == content for name, content in other.items())  # nothing else is rebuilt


def test_a_digit_unlike_the_stored_one_is_refused_and_nothing_is_written(setting, capsys):
    recording, templates, before, _ = setting
    levels = dict(before)
    levels["4"] = [row.replace(".", "#", 1) for row in levels["4"]]  # a stored "4" that the picture's does not match
    (templates / "level.json").write_text(json.dumps(levels, indent=1) + "\n", encoding="utf-8")
    written = (templates / "level.json").read_bytes()
    assert "differs" in refused(capsys, add(recording, frame_with("level-41").pixels))
    assert (templates / "level.json").read_bytes() == written


def test_an_unchecked_label_is_refused(setting, capsys):
    recording, templates, _, _ = setting
    written = (templates / "level.json").read_bytes()
    assert "checked" in refused(capsys, add(recording, frame_with("level-41").pixels, checked=None))
    assert (templates / "level.json").read_bytes() == written


def test_a_large_frame_whose_badge_is_not_an_exact_double_is_refused(setting, capsys):
    recording, templates, _, _ = setting
    pixels = frame_with("level-41").pixels.repeat(2, 0).repeat(2, 1)
    noisy = pixels.astype(np.int16) + np.random.default_rng(1).integers(-2, 3, pixels.shape)
    written = (templates / "level.json").read_bytes()
    assert "exact" in refused(capsys, add(recording, np.clip(noisy, 0, 255).astype(np.uint8)))
    assert (templates / "level.json").read_bytes() == written


def test_a_label_whose_level_does_not_fit_the_badge_is_refused(setting, capsys):
    recording, _, _, _ = setting
    assert "tiles" in refused(capsys, add(recording, frame_with("level-41").pixels, level=7))


@pytest.mark.parametrize("name", ["levels", "levels:", ":000001", "levels-000001"])
def test_a_frame_not_named_recording_colon_frame_is_explained(setting, capsys, name):
    assert "RECORDING:FRAME" in refused(capsys, name)


def test_a_missing_frame_is_named(setting, capsys):
    recording, _, _, _ = setting
    name = add(recording, frame_with("level-41").pixels)
    (recording / "frames/000001.png").unlink()  # labelled, but its picture is gone
    assert "no such frame" in refused(capsys, name)


def test_a_label_with_an_empty_level_is_refused_as_having_none(setting, capsys):
    recording, _, _, _ = setting
    assert "no label with the level" in refused(capsys, add(recording, frame_with("level-41").pixels, level=None))


def test_the_full_build_refuses_in_one_line_and_writes_nothing(setting, capsys):
    recording, templates, _, _ = setting
    before = {path.relative_to(templates).as_posix(): path.read_bytes() for path in templates.rglob("*") if path.is_file()}
    cv2.imwrite(str(recording / "frames/000002.png"), frame_with("level-41").pixels)
    assert "no label" in refused(capsys, "levels:000002", levels_only=False)
    assert {path.relative_to(templates).as_posix(): path.read_bytes() for path in templates.rglob("*") if path.is_file()} == before


def test_a_tall_frame_at_normal_size_is_used_as_it_is(setting):
    recording, templates, before, one = setting
    pixels = frame_with("level-41").pixels
    tall = np.vstack([np.zeros((1440 - pixels.shape[0] + 100, pixels.shape[1], 3), np.uint8), pixels])  # a large display, not doubled
    assert tall.shape[0] >= 1440
    assert build(add(recording, tall)) == 0
    assert json.loads((templates / "level.json").read_text(encoding="utf-8")) == {**before, "1": one}


def test_a_doubled_frame_is_halved_because_no_bar_shows_at_its_own_size(setting):
    recording, templates, before, one = setting
    doubled = frame_with("level-41").pixels.repeat(2, 0).repeat(2, 1)
    assert not isinstance(bar.StatusBar().locate(doubled), build_templates.PanelPlace)
    assert build(add(recording, doubled)) == 0
    assert json.loads((templates / "level.json").read_text(encoding="utf-8")) == {**before, "1": one}



def full(recording, frame, **changes):
    """A frame of the level-41 status bar with its true values labelled and checked, for the full build."""
    cv2.imwrite(str(recording / "frames" / f"{frame}.png"), frame_with("level-41").pixels)
    label = labels.new(f"frames/{frame}.png", {"ui_size": None, "filter": None}, "claude")
    label["values"] = {**EXPECTED["level-41"], **changes}
    labels.save(recording, label)
    labels.mark_checked(recording, f"frames/{frame}.png", "brian")
    return f"{recording.name}:{frame}"


@pytest.mark.parametrize("value", ["level", "hp"])
def test_the_full_build_refuses_a_label_without_a_value_it_needs(setting, capsys, value):
    recording, templates, _, _ = setting
    before = {path.relative_to(templates).as_posix(): path.read_bytes() for path in templates.rglob("*") if path.is_file()}
    assert f"no {value}" in refused(capsys, full(recording, "000001", **{value: None}), levels_only=False)
    assert {path.relative_to(templates).as_posix(): path.read_bytes() for path in templates.rglob("*") if path.is_file()} == before


def test_the_full_build_writes_no_label_picture_when_a_later_frame_is_refused(setting, capsys):
    recording, templates, _, _ = setting
    before = {path.relative_to(templates).as_posix(): path.stat().st_mtime_ns for path in templates.rglob("*") if path.is_file()}  # the pictures would be written the same
    assert "no hp" in refused(capsys, full(recording, "000001"), full(recording, "000002", hp=None), levels_only=False)
    assert {path.relative_to(templates).as_posix(): path.stat().st_mtime_ns for path in templates.rglob("*") if path.is_file()} == before


def test_the_full_build_refuses_a_level_whose_digits_do_not_match_the_badge(setting, capsys):
    recording, _, _, _ = setting
    assert "tiles" in refused(capsys, full(recording, "000001", level=7), levels_only=False)  # the badge shows 41


def test_the_full_build_refuses_a_level_digit_that_differs_between_frames(setting, capsys, monkeypatch):
    recording, _, _, _ = setting
    calls, real = [], build_templates._rows

    def rows(tile):  # the second frame's "4" comes out unlike the first frame's
        calls.append(tile)
        return ["#"] if len(calls) == 3 else real(tile)

    monkeypatch.setattr(build_templates, "_rows", rows)
    assert "level digit '4' differs" in refused(capsys, full(recording, "000001"), full(recording, "000002"), levels_only=False)
    assert len(calls) == 3


def test_the_full_build_refuses_a_label_of_another_exp_format(setting, capsys):
    recording, _, _, _ = setting
    assert "exp_format" in refused(capsys, full(recording, "000001", exp_format="percent_only"), levels_only=False)


def test_the_full_build_refuses_no_frames(setting, capsys):
    assert "no frames" in refused(capsys, levels_only=False)


def test_the_full_build_keeps_the_stored_level_digits(setting):
    recording, templates, before, one = setting
    assert build(full(recording, "000001"), levels_only=False) == 0
    after = json.loads((templates / "level.json").read_text(encoding="utf-8"))
    assert after == {**before, "1": one}  # the frame shows 4 and 1; 0, 2, 3, 5 and the rest are kept


def test_the_full_build_refuses_a_digit_unlike_the_stored_one(setting, capsys):
    recording, templates, before, _ = setting
    levels = {**before, "4": [row.replace(".", "#", 1) for row in before["4"]]}
    (templates / "level.json").write_text(json.dumps(levels, indent=1) + "\n", encoding="utf-8")
    assert "differs from the one stored" in refused(capsys, full(recording, "000001"), levels_only=False)


def test_the_full_build_takes_an_empty_exp_format_as_number_and_percent(setting):
    recording, _, _, _ = setting
    assert build(full(recording, "000001", exp_format=None), levels_only=False) == 0
