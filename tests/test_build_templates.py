"""`leafpeek build-templates --levels-only`: a new level digit is added from labelled frames, and nothing else changes."""

import argparse
import json
import shutil

import cv2
import numpy as np
import pytest
from test_status_bar import frame_with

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


def build(*frames):
    return build_templates.run(argparse.Namespace(frames=list(frames), levels_only=True))


@pytest.mark.parametrize("doubled", [False, True])
def test_a_missing_digit_is_added_and_the_others_are_kept(setting, doubled):
    recording, templates, before, one = setting
    pixels = frame_with("level-41").pixels
    other = {name: (templates / name).read_bytes() for name in ("numbers.json", "lv.png")}
    assert build(add(recording, pixels.repeat(2, 0).repeat(2, 1) if doubled else pixels)) == 0
    after = json.loads((templates / "level.json").read_text(encoding="utf-8"))
    assert after == {**before, "1": one} and list(after) == sorted(after)
    assert all((templates / name).read_bytes() == content for name, content in other.items())  # nothing else is rebuilt


def test_a_digit_unlike_the_stored_one_is_refused_and_nothing_is_written(setting):
    recording, templates, before, _ = setting
    levels = dict(before)
    levels["4"] = [row.replace(".", "#", 1) for row in levels["4"]]  # a stored "4" that the picture's does not match
    (templates / "level.json").write_text(json.dumps(levels, indent=1) + "\n", encoding="utf-8")
    written = (templates / "level.json").read_bytes()
    with pytest.raises(ValueError, match="differs"):
        build(add(recording, frame_with("level-41").pixels))
    assert (templates / "level.json").read_bytes() == written


def test_an_unchecked_label_is_refused(setting):
    recording, templates, _, _ = setting
    written = (templates / "level.json").read_bytes()
    with pytest.raises(ValueError, match="checked"):
        build(add(recording, frame_with("level-41").pixels, checked=None))
    assert (templates / "level.json").read_bytes() == written


def test_a_large_frame_whose_badge_is_not_an_exact_double_is_refused(setting):
    recording, templates, _, _ = setting
    pixels = frame_with("level-41").pixels.repeat(2, 0).repeat(2, 1)
    noisy = pixels.astype(np.int16) + np.random.default_rng(1).integers(-2, 3, pixels.shape)
    written = (templates / "level.json").read_bytes()
    with pytest.raises(ValueError, match="exact"):
        build(add(recording, np.clip(noisy, 0, 255).astype(np.uint8)))
    assert (templates / "level.json").read_bytes() == written


def test_a_label_whose_level_does_not_fit_the_badge_is_refused(setting):
    recording, _, _, _ = setting
    with pytest.raises(ValueError, match="tiles"):
        build(add(recording, frame_with("level-41").pixels, level=7))
