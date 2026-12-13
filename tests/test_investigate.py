"""The investigation scripts of milestone 0 part 2, on pictures whose scale, position and sharpening are known."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

from conftest import make_frame, make_window
from leafpeek.frames.recording import RecordingWriter

sys.path.insert(0, str(Path(__file__).parent.parent / "tools" / "investigate"))
import filter_measure  # noqa: E402
import layout_measure  # noqa: E402
import timing  # noqa: E402


def one_x_frame():
    """A made-up 1366 × 768 frame: soft random artwork, so every piece looks different."""
    noise = np.random.default_rng(7).integers(0, 256, (768, 1366, 3), dtype=np.uint8)
    return cv2.normalize(cv2.GaussianBlur(noise, (0, 0), 1.2), None, 0, 255, cv2.NORM_MINMAX)


def game_frame(one_x, width, height, scale, sharpen=False):
    """The same interface drawn on a window of another size, laid out as design section 6.2 says."""
    area = layout_measure.Layout(scale, (width - 1024 * scale) / 2, height - 768 * scale, 1, ())
    return filter_measure.draw(one_x, area, (0, 0, width, height), sharpen=sharpen).round().astype(np.uint8)


@pytest.mark.parametrize("width, height, ui_size, scale", [
    (1366, 768, "default", 1.0), (800, 600, "ideal", 1.0), (1920, 1080, "default", 1.40625), (1920, 1080, "ideal", 1.0)])
def test_the_layout_is_measured_where_the_design_predicts(width, height, ui_size, scale):
    one_x = one_x_frame()
    found = layout_measure.measure(game_frame(one_x, width, height, scale), one_x)
    want = layout_measure.predicted(width, height, ui_size)
    assert want.scale == scale
    assert found.scale == pytest.approx(want.scale, abs=0.005)
    assert (found.x, found.y) == (pytest.approx(want.x, abs=3), pytest.approx(want.y, abs=4))


def test_no_layout_without_a_status_bar():
    assert layout_measure.measure(np.zeros((768, 1366, 3), dtype=np.uint8), one_x_frame()) is None


def test_the_filter_model_matches_only_a_filtered_frame():
    one_x = one_x_frame()
    plain, filtered = (game_frame(one_x, 1920, 1080, 1.40625, sharpen) for sharpen in (False, True))
    layout = layout_measure.measure(plain, one_x)
    area = filter_measure.AREAS["LV. badge"]
    assert filter_measure.score(plain, one_x, layout, area, sharpen=False) > 0.98
    right = filter_measure.score(filtered, one_x, layout, area, sharpen=True)
    wrong = filter_measure.score(filtered, one_x, layout, area, sharpen=False)
    assert right > 0.98 and right > wrong


def test_capture_times_are_grouped_by_window_size(tmp_path):
    with RecordingWriter(tmp_path / "r") as writer:
        writer.frame(make_frame(window=make_window(32, 24)), took=0.05)
        writer.frame(make_frame(window=make_window(32, 24)))  # recorded before captures were timed
        writer.frame(make_frame(width=40, height=30, window=make_window(40, 30)), took=0.07)
    assert timing.times([tmp_path / "r"]) == {(32, 24): [0.05], (40, 30): [0.07]}


def test_discarded_steps_and_passing_sizes_are_left_out(tmp_path):
    def step(writer, attempt, discarded, frames, size=(32, 24)):
        writer.entry({"type": "step", "id": "a", "attempt": attempt, "settings": {"ui_size": "ideal"}})
        for _ in range(frames):
            writer.frame(make_frame(width=size[0], height=size[1], window=make_window(*size)))
        writer.entry({"type": "step_end", "id": "a", "attempt": attempt, "discarded": discarded, "ended": "time"})

    with RecordingWriter(tmp_path / "r") as writer:
        step(writer, 1, True, 5)
        step(writer, 2, False, 4)
        step(writer, 3, False, 2, size=(40, 30))
    found = list(layout_measure.groups(tmp_path / "r"))
    assert [(name, settings["ui_size"], size, len(frames)) for name, settings, size, frames in found] == [
        ("a", "ideal", (32, 24), 4)]


def test_font_measure_finds_the_size_a_word_was_drawn_in():
    pytest.importorskip("PIL")
    arial = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
    if not arial.exists():
        pytest.skip("needs the Mac's Arial")
    from PIL import Image, ImageDraw, ImageFont

    import font_measure

    picture = Image.new("RGB", (90, 24), (40, 40, 40))
    pen = ImageDraw.Draw(picture)
    pen.fontmode = "1"
    pen.text((5, 4), "Henesys", (255, 255, 255), font=ImageFont.truetype(str(arial), 12))
    ink = font_measure.ink_of(np.array(picture), "light")
    scores = {size: font_measure.score(ink, "Henesys", str(arial), size) for size in (11, 12, 13)}
    assert max(scores, key=scores.get) == 12 and scores[12] > 0.95
