"""The investigation scripts of milestone 0 part 2, on pictures whose scale, position and sharpening are known."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pytest

from conftest import make_frame, make_window
from leafpeek.frames.recording import RecordingWriter
from leafpeek.platform.base import Frame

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


def full_screen_frame(one_x, width, height, resolution, ui_size="default"):
    """The interface in full screen: the game's picture stretched to the screen's shape, with black where it does not reach."""
    area = layout_measure.predicted(width, height, ui_size, resolution)
    frame = filter_measure.draw(one_x, area, (0, 0, width, height)).round().astype(np.uint8)
    bar = round((height - resolution[1] * min(width / resolution[0], height / resolution[1])) / 2)
    frame[:bar] = frame[height - bar:] = 0
    return frame


def test_full_screen_is_predicted_from_the_resolution_and_not_from_the_screens_height():
    # m0-p2-settings-2026-12-03 and m0-p2-sizes-2026-12-03, 1366 x 768 on a screen of 1800 x 1168: 1.3175 at (225.4, 78.4), and
    # 1.0000 at (388, 322) under Ideal. The screen's own height would give 1.5208.
    default = layout_measure.predicted(1800, 1168, "default", (1366, 768))
    assert (default.scale, default.x, default.y) == (pytest.approx(1.3177, abs=1e-4), pytest.approx(225.4, abs=1), pytest.approx(78.4, abs=1))
    ideal = layout_measure.predicted(1800, 1168, "ideal", (1366, 768))
    assert (ideal.scale, ideal.x, ideal.y) == (1, 388, pytest.approx(322, abs=1))
    assert layout_measure.predicted(2560, 1440, "ideal", (1024, 768)).scale == 2  # sizes-lg-2026-12-03: the stretched height counts


def test_every_resolution_that_fits_is_named():
    one_x = one_x_frame()
    found = layout_measure.measure(full_screen_frame(one_x, 1800, 1168, (1366, 768)), one_x)
    assert layout_measure.fitting(found, 1800, 1168) == ["1366 × 768 full screen, Default: 1.3177"]
    # Too near each other to tell apart, so both are named.
    both = layout_measure.fitting(layout_measure.predicted(1920, 1080, "default"), 1920, 1080)
    assert "1920 × 1080, Default: 1.4062" in both and "1366 × 768 full screen, Default: 1.4056" in both


def test_every_layout_at_one_frame_size_is_printed(tmp_path, monkeypatch, capsys):
    one_x = one_x_frame()
    with RecordingWriter(tmp_path / "r") as writer:
        for resolution in ((1024, 768), (1366, 768)):
            pixels = full_screen_frame(one_x, 1800, 1168, resolution)
            for _ in range(4):
                writer.frame(Frame(pixels=pixels.copy(), time=time.monotonic(), window=make_window(1800, 1168)))
    monkeypatch.setattr(layout_measure, "read_frame", lambda text: one_x)
    monkeypatch.setattr(sys, "argv", ["layout_measure.py", str(tmp_path / "r"), "--one-x", "any:000001"])
    assert layout_measure.main() == 0
    lines = capsys.readouterr().out.splitlines()[1:]
    assert [("1024 × 768 full screen" in line, "1366 × 768 full screen" in line) for line in lines] == [(True, False), (False, True)]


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
