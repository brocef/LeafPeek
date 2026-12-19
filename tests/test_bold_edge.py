"""Real geometry for `descriptions.name_line`: crops of four frames of a Mac recording (tests/fixtures/bold_edge/crops.json),
each pasted into a black frame of the interface's size and read with the crossover set. Two boxes the game pushed against
the right edge (529, 721), one pushed up against the bottom with the pointer over its left margin (624), and a description
that lags the row under the mouse by one frame (129, then 130)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from leafpeek.builtin import descriptions as d, inventory, player_shop, shop
from leafpeek.engine import samples
from leafpeek.engine.analysis import analyse
from leafpeek.extend import Reading
from leafpeek.frames import pictures
from leafpeek.tools import description_font as df

CROPS = Path(__file__).parent / "fixtures" / "bold_edge"
ABOUT = json.loads((CROPS / "crops.json").read_text(encoding="utf-8"))
EXTENSIONS = [d.EXTENSION, player_shop.EXTENSION, shop.EXTENSION, inventory.EXTENSION]


def frame(number: int) -> np.ndarray:
    pixels = np.zeros((720, 1280, 3), np.uint8)
    for crop in ABOUT["crops"]:
        if crop["frame"] == number:
            x, y, w, h = crop["x"], crop["y"], crop["width"], crop["height"]
            pixels[y:y + h, x:x + w] = pictures.read(str(CROPS / crop["file"]))
    return pixels


def read(pixels: np.ndarray):
    areas = {}
    readings = analyse(pixels, EXTENSIONS, areas=areas, font_set="crossover")
    return readings, areas


@pytest.mark.parametrize("number", [529, 721, 624])
def test_a_box_the_game_pushed_against_the_edge_gives_no_line(number):
    """529 and 721 are pushed against the right edge, 624 up against the bottom (the pointer lies over its left margin); in 721
    and 624 the point taken as the mouse's is over another item's row or slot."""
    pixels = frame(number)
    assert d.why_no_line(pixels, *read(pixels), "crossover") == "the box is at the frame's edge"


def test_a_box_away_from_the_edges_gives_its_own_item(monkeypatch):
    """The mouse is 19 rows into the last row, so the point `OWNER` rows higher, where it would be if the box had a line naming
    the item's owner, is on the row above: the pairing depends on that line and is not taken. Without that second point (an
    `OWNER` of 0), the box gives its own item."""
    pixels = frame(129)
    assert d.why_no_line(pixels, *read(pixels), "crossover") == d.ROW_DEPENDS_ON_OWNER
    monkeypatch.setattr(d, "OWNER", 0)
    assert d.why_no_line(pixels, *read(pixels), "crossover")[1] == "Pure Water"


def test_the_frame_after_shows_the_last_row_s_description_and_counts_for_nothing(tmp_path, monkeypatch):
    """In 130 the shop scrolled: the row under the mouse says Unagi, but the description still shows Pure Water. Without the
    owner's line's second point (an `OWNER` of 0, as in the test above), so that the two frames' lag is what is tested."""
    monkeypatch.setattr(d, "OWNER", 0)
    pixels = frame(130)
    assert d.why_no_line(pixels, *read(pixels), "crossover")[1] == "Unagi"  # what one frame alone would take
    folder = tmp_path / "frames"
    folder.mkdir()
    for i, number in enumerate((129, 130), 1):
        pictures.write(folder / f"{i:06d}.png", frame(number))
    said = []
    assert df.lines_of_frames(sorted(folder.glob("*.png")), "auto", "crossover", said) == []
    assert [outcome for _, outcome in said] == ["not in the frame before too"] * 2


def test_no_sample_is_kept_of_the_lagging_frame(tmp_path, monkeypatch):
    monkeypatch.setattr(samples, "FONT_SET", "crossover")  # these are Mac frames; the rule is the same on every set
    monkeypatch.setattr(d, "OWNER", 0)  # so that the lag, not the owner's line, is what keeps no sample
    kept = samples.Samples(tmp_path / "samples")
    for number in (129, 130):
        pixels = frame(number)
        readings, areas = read(pixels)
        readings["descriptions"] = Reading.none("unreadable")
        assert kept.keep(pixels, readings, areas, "crossover") is False
    kept.wait()
    assert not list((tmp_path / "samples").glob("**/*.json"))


@pytest.mark.parametrize("number, at_edge", [(529, True), (721, True), (624, True), (129, False), (130, False)])
def test_the_reader_s_at_edge_agrees_with_the_name_line_s_edge_guard(number, at_edge):
    """The scrolled-item price item, plan step 7: the reader marks a description `at_edge` from its own area, which has no row
    above the name, and agrees with `_name_line`'s guard, which measures on the whole picture."""
    pixels = frame(number)
    readings, areas = read(pixels)
    assert [found.at_edge for found in readings["descriptions"].value] == [at_edge]
    assert (d.why_no_line(pixels, readings, areas, "crossover") == "the box is at the frame's edge") == at_edge


def test_the_reader_measures_the_left_margin_inside_its_own_area():
    """The reader's area begins at the box's own left (the dot 3 columns in), so the margin columns `_name_line` uses on the
    whole picture, 6 and 4 left of the dot, are outside it; the reader measures the left margin 3 and 2 left of the dot,
    which on these frames is the box's tint from top to bottom. Here a box reaches the area's bottom with its right margin
    covered (as by the pointer) a little below the name: only the left margin shows how low it goes (review)."""
    tint = (100, 40, 40)  # blue, green and red within `TINTED`
    area = np.zeros((120, 300, 3), np.uint8)
    area[:116, :230] = tint
    area[30:, 222:230] = 0  # the right margin covered from row 30 down
    assert d._box_touches_edge(area, d.DOT_AT[0], d.DOT_AT[1], after=200)
    area[60:116, :8] = 0  # and the left margin too: the box looks to end at row 60, away from the bottom
    assert not d._box_touches_edge(area, d.DOT_AT[0], d.DOT_AT[1], after=200)
