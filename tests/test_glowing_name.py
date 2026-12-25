"""A description's name that the glow of the item's own picture reaches (work item
2026-12-22-descriptions-a-name-does-not-read-where-the-item-s-tall-picture-reaches-up-beside-it-as-with-crescent): a real one, and drawn ones
with a glow over their last rows. A wrong name is worse than none."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from chrome_like import LINED_UP, SENDERS, analysed, through_browser
from leafpeek import extend
from leafpeek.builtin import descriptions as d
from leafpeek.engine.analysis import analyse
from leafpeek.frames import pictures
from test_descriptions import picture

CROP = Path(__file__).parent / "fixtures" / "glowing-name" / "dark-seraphim.png"
GLOW = (200, 90, 105)  # the glow's own colour in these made pictures: it takes less of the blue than of the rest, as the real one


def real():
    pixels = np.full((400, 640, 3), 70, np.uint8)
    crop = pictures.read(str(CROP))
    pixels[100:100 + crop.shape[0], 200:200 + crop.shape[1]] = crop
    return pixels


def glowing(name, colour, part, rows=slice(8, 10), across=slice(0, 60)):
    """A drawn name with a glow over some of its rows that takes this part of what is there."""
    pixels = picture((name, colour))
    under = pixels[200:200 + d.NAME_HEIGHT, 300:300 + d.WIDTH][rows, across]
    under[:] = np.round((1 - part) * under + part * np.array(GLOW))
    return pixels


def read(pixels, letters="crossover"):
    readings = analyse(pixels, [d.EXTENSION], font_set=letters)
    names = [(one.name, one.improved, one.gender) for one in readings["descriptions"].value or ()]
    return names, [(part.part, part.code) for part in readings["equipment_numbers"].unread if part.part == "name"]


def test_the_name_under_the_glow_of_its_own_picture_is_read():
    found = analyse(real(), [d.EXTENSION])
    assert [(one.name, one.improved, one.gender) for one in found["descriptions"].value or ()] == [("Dark Seraphim", 0, None)]
    assert [one.name for one in found["equipment_numbers"].value] == ["Dark Seraphim"]


@pytest.mark.parametrize("system", SENDERS)
def test_it_is_read_from_a_browser_s_picture_too(system):
    """In exact colours it does not read there either: the glow takes the letters 9 to 11 off in brightness, and 9 is the limit."""
    found = analysed(through_browser(real(), *LINED_UP, seed=3, noise=1.0, system=system), [d.EXTENSION], LINED_UP, "crossover")[1]
    assert [one.name for one in found["descriptions"].value or ()] == ["Dark Seraphim"]


@pytest.mark.parametrize("system", SENDERS)
def test_an_orange_name_under_a_glow_is_read_from_a_browser_s_picture(system):
    pixels = glowing("Dark Avenger (F) (+12)", d.ORANGE, 0.1)[100:400, 200:700]
    found = analysed(through_browser(pixels, *LINED_UP, seed=3, noise=1.0, system=system), [d.EXTENSION], LINED_UP, "crossover")[1]
    assert [(one.name, one.improved) for one in found["descriptions"].value or ()] == [("Dark Avenger", 12)]


@pytest.mark.parametrize("name, colour, expected", [
    ("Iron Ore", d.WHITE, ("Iron Ore", 0, None)),
    ("Red Sauna Robe (F)", d.WHITE, ("Red Sauna Robe", 0, "F")),
    ("Dark Avenger (F) (+12)", d.ORANGE, ("Dark Avenger", 12, "F")),
])
@pytest.mark.parametrize("part", [0.04, 0.1])
def test_a_drawn_name_under_a_glow_is_read(name, colour, expected, part):
    assert read(glowing(name, colour, part)) == ([expected], [])


def test_it_is_read_with_the_windows_letters_too():
    token = extend._FONT_SET.set("windows")
    try:
        pixels = glowing("Dark Avenger (F)", d.WHITE, 0.04)
    finally:
        extend._FONT_SET.reset(token)
    assert read(pixels, "windows") == ([("Dark Avenger", 0, "F")], [])


def test_only_a_name_of_the_tables_is_taken_under_a_glow():
    """In exact white the Mac's letters give any text, as a new item may be missing in the tables; a second look gives none."""
    assert read(picture(("Iron Oro", d.WHITE))) == ([("Iron Oro", 0, None)], [])
    assert read(glowing("Iron Oro", d.WHITE, 0.04)) == ([], [("name", "letters_unread")])


def test_a_strong_glow_leaves_the_name_unread():
    assert read(glowing("Iron Ore", d.WHITE, 0.3)) == ([], [("name", "letters_unread")])


def test_a_name_of_the_tables_read_in_exact_white_is_not_looked_at_again():
    """Nearly white pixels beside a name that reads: with them it would not read."""
    pixels = picture(("Iron Ore", d.WHITE))
    pixels[200, 309:360][~(pixels[200, 309:360] == 255).all(-1)] = 250
    assert read(pixels) == ([("Iron Ore", 0, None)], [])


def test_the_letters_soft_edges_are_not_taken_for_ink():
    """The nearest edge pixel in every name recorded was 50 off its colour."""
    pixels = glowing("Iron Ore", d.WHITE, 0.04)
    line = pixels[200:200 + d.NAME_HEIGHT, 309:360]
    ink = d._is(line, d.WHITE) | (line.min(-1) > 230)
    beside = np.zeros_like(ink)
    beside[:, 1:] = ink[:, :-1]
    line[beside & ~ink] = 255 - 50
    assert read(pixels) == ([("Iron Ore", 0, None)], [])


def test_a_letter_that_a_glow_makes_another_gives_the_name_of_the_tables():
    """A "j" whose tail alone lies under the glow has the exact ink of an "i" left."""
    pixels = glowing("SF Ninja Mask", d.WHITE, 0.04, rows=slice(10, 13), across=slice(0, 100))
    line = pixels[200:200 + d.NAME_HEIGHT, 300:]
    assert d._name_in(line)[0] == "SF Ninia Mask"
    assert read(pixels) == ([("SF Ninja Mask", 0, None)], [])
