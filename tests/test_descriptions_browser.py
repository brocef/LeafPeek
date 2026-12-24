"""Item descriptions read from a browser's pictures at double size (work item
2026-12-19-item-descriptions-read-them-from-a-browser-s-screen-sharing-at-double-size): real pieces of LeafPeek's own Windows captures,
over a ground that shows through, sent as Chrome sends them from Windows and from a Mac. A wrong number is worse than none."""

from __future__ import annotations

import dataclasses
import json
import sys
from functools import cache
from itertools import product
from pathlib import Path
from unittest import mock

import cv2
import numpy as np
import pytest

import fakes
from chrome_like import LINED_UP, SENDERS, STARTS, analysed, through_browser, windows_like
from leafpeek import extend
from leafpeek.builtin import descriptions as d, status_bar
from leafpeek.engine import colours, samples
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data, pictures
from conftest import owner_data_folder
from test_status_bar import frame_with
from test_windows_bold12 import BOXES, CROPS
from test_descriptions import equipment, picture

WAYS = list(product(SENDERS, STARTS))
ways = pytest.mark.parametrize("system, start", WAYS, ids=[f"{system}-{down}{across}" for system, (down, across) in WAYS])
SIZE, AT = (420, 620), (110, 30)  # the made picture's height and width, and where the box's name begins in it
TINT = np.array((58, 14, 12))  # what the box adds to 0.3 of the ground behind it
# With these, every ink of a description is there: white, orange marks, both greys, red requirements, stats raised and lowered.
PIECES = ("Dark Pilfer", "Green Napoleon", "Iron Knuckle", "Blue China Pants (M)")
IMPROVED = "Gold Arbion (+2)"


@pytest.fixture(autouse=True)
def windows_letters():
    with extend._reading_as(False, "windows"):
        yield


def ground(seed, size=SIZE, colourful=1.0):
    """Scenery in patches of 6 x 6 pixels, from black to white. At full colour it is far more colourful than any of the game's."""
    rough = np.random.default_rng(seed).integers(0, 256, (size[0] // 6 + 1, size[1] // 6 + 1, 3)).astype(float)
    rough = (colourful * rough + (1 - colourful) * rough.mean(-1, keepdims=True)).astype(np.uint8)
    return rough.repeat(6, 0).repeat(6, 1)[:size[0], :size[1]].copy()


def piece(shows):
    """The ink of a committed description, from its name's top and its white line's left, black elsewhere."""
    part = pictures.read(str(BOXES / next(c for c in CROPS if c["shows"] == shows)["file"]))
    x, y = sorted(d._dot().places(np.pad(part, ((8, 8), (8, 8), (0, 0)))))[0]
    return part[y - 8 - d.DOT_AT[1]:, x - 8 - d.DOT_AT[0]:]


def smoothed(box, ink):
    """The bold white values' edges, which the game draws half see-through: in brightness they are near the blue of a raised stat."""
    white = (ink == d.WHITE).all(-1)
    white[:d.NAME_HEIGHT] = False
    white[:, :8] = False
    white[(white.sum(1) == d.WIDTH - 8)] = False  # the line has no such edge
    beside = np.zeros_like(white)
    beside[:, 1:] |= white[:, :-1]
    beside[:, :-1] |= white[:, 1:]
    beside &= ~ink.any(-1)
    box[beside] = np.round(0.665 * 255 + 0.335 * box[beside])


def put(pixels, ink, at=AT):
    """A description of this ink on the picture, over what is there."""
    (x, y), (height, width) = at, ink.shape[:2]
    top, left = max(y - 6, 0), max(x - 5, 0)
    box = pixels[top:y + height + 6, left:x + max(width, d.WIDTH) + 5]
    box[:] = np.clip(0.3 * box + TINT, 0, 255)
    inside = pixels[y:y + height, x:x + width]
    ink = ink[:inside.shape[0], :inside.shape[1]]
    smoothed(inside, ink)
    inside[ink.any(-1)] = ink[ink.any(-1)]
    return pixels


@cache
def scene(shows, seed=1):
    pixels = put(ground(seed, colourful=0.5), piece(shows))
    pixels.flags.writeable = False
    return pixels


def own(pixels, letters="windows"):
    return analyse(pixels.copy(), [d.EXTENSION], font_set=letters)


def shared(pixels, system="windows", start=LINED_UP, seed=3, letters="windows"):
    """What is read of the picture as this system's Chrome sends it."""
    return analysed(through_browser(pixels, *start, seed=seed, noise=1.0, system=system), [d.EXTENSION], start, letters)[1]


def parts(readings):
    """Each description's parts, by what they are; None for one not read."""
    found = readings["equipment_numbers"].value or ()
    return [{"name": n.name and (n.name, n.improved, n.gender), "numbers": n.stats and (n.stats, n.enhancements), "type": n.type,
             "place": n.place[:2], "at_edge": n.at_edge} for n in found]


# --- whole descriptions -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("shows", PIECES)
def test_lined_up_a_description_reads_as_in_the_own_capture(shows):
    true = own(scene(shows))
    assert true["descriptions"].value[0].equipment is not None
    for system in SENDERS:
        seen = shared(scene(shows), system)
        assert seen["descriptions"] == true["descriptions"], system
        assert seen["equipment_numbers"] == true["equipment_numbers"], system


@ways
def test_at_every_start_each_part_is_the_own_capture_s_or_is_not_given(system, start):
    for seed, shows in enumerate(PIECES):
        pixels = scene(shows, seed)
        (true,), (seen,) = parts(own(pixels)), parts(shared(pixels, system, start, seed))
        assert seen["name"] == true["name"] and seen["place"] == true["place"], shows
        assert all(seen[k] in (None, true[k]) for k in ("numbers", "type")), shows


def test_a_name_with_its_number_is_read_where_the_letters_are_known():
    """With the Mac's letters, which have every digit: an N of two digits, beside a clean item."""
    with extend._reading_as(False, "crossover"):
        pixels = picture(("Dark Avenger (F) (+12)", d.ORANGE), ("Iron Ore", d.WHITE))[150:350, 250:850]
    pixels[190 - 150:300 - 150, 290 - 250:780 - 250][pixels[40:150, 40:530].max(-1) < 120] = (90, 45, 45)
    for system, start in WAYS:
        found = shared(pixels, system, start, letters="crossover")["descriptions"].value
        assert [(f.name, f.improved, f.gender) for f in found] == [("Dark Avenger", 12, "F"), ("Iron Ore", 0, None)], (system, start)


@ways
def test_an_improved_piece_reads_with_its_n(system, start):
    pixels = scene(IMPROVED)
    (true,), (seen,) = parts(own(pixels)), parts(shared(pixels, system, start))
    assert true["name"] == ("Gold Arbion", 2, None)
    assert seen["name"] == true["name"]
    assert all(seen[k] in (None, true[k]) for k in ("numbers", "type"))


def test_at_normal_size_nothing_is_read():
    """There the start is not known. Colours of neighbours run into each other more than at double size, and were never measured."""
    seen = through_browser(scene("Iron Knuckle"), noise=1.0, system="windows")
    readings = analyse(seen, [d.EXTENSION], browser=True, font_set="windows")
    assert [readings[name].reason for name in ("descriptions", "equipment_numbers")] == ["unreadable", "unreadable"]


# --- the pointer's hand ------------------------------------------------------------------------------------------------------------


def test_a_hand_over_the_ends_of_numbers_never_makes_another_number():
    """A number could be read short there. Each place is tried in one of the ways, in turn."""
    rng, ways_, read = np.random.default_rng(11), iter(WAYS * 20), 0
    for shows in PIECES:
        pixels, ink = scene(shows), piece(shows)
        (true,) = parts(own(pixels))
        line, tops = d._stat_tops(ink)
        for top in tops:
            end = int(np.flatnonzero(d._is(ink[top:top + 11, 8:d.WIDTH], d.WHITE).any(0))[-1]) + 8
            colours, where = fakes.hand(list(fakes.HAND_FORMS)[rng.integers(len(fakes.HAND_FORMS))])
            rows, columns = np.nonzero(where)
            left = AT[0] + end - int(rng.integers(0, 8)) - int(columns.min())
            covered = fakes.pasted(pixels, colours, where, AT[1] + top - int(rng.integers(rows.min(), rows.max())) + 5, left)
            system, start = next(ways_)
            found = parts(shared(covered, system, start))
            assert all(f[k] in (None, true[k]) for f in found for k in ("name", "numbers", "type")), (shows, top, system, start)
            read += bool(found)
    assert read > 10  # the box itself is found, so something was tried


@pytest.mark.parametrize("form", sorted(fakes.HAND_FORMS))
def test_a_hand_over_the_end_of_an_improved_name_never_changes_it(form):
    """The right name and N, or nothing: never another N, and never a clean piece. The places are tried in all the ways, in turn."""
    pixels, ink, ways_ = scene(IMPROVED), piece(IMPROVED), iter(WAYS * 20)
    end = AT[0] + int(np.flatnonzero(ink[:d.NAME_HEIGHT, d.NAME:d.WIDTH].any((0, 2)))[-1]) + d.NAME
    colours, where = fakes.hand(form)
    read = {True: 0, False: 0}
    for left, top in product(range(end - 36, end + 3, 6), (-18, -8, 2)):
        system, start = next(ways_)
        seen = shared(fakes.pasted(pixels, colours, where, AT[1] + top, left), system, start)
        told = [(f.name, f.improved, f.gender) for f in (*(seen["equipment_numbers"].value or ()), *(seen["descriptions"].value or ())) if f.name is not None]
        assert set(told) <= {("Gold Arbion", 2, None)}, (left - end, top, system, start)
        read[bool(told)] += 1
    assert read[True] and read[False]  # at some places the hand covers the ink, at others not


@ways
def test_a_description_whose_dot_the_hand_covers_is_covered(system, start):
    colours, where = fakes.hand()
    pixels = fakes.pasted(scene("Iron Knuckle"), colours, where, AT[1] - 12, AT[0] - 10)
    assert own(pixels)["descriptions"].reason == "covered"
    assert shared(pixels, system, start)["descriptions"].reason == "covered"


@ways
def test_a_worn_item_is_never_read_for_a_box_beside_it_whose_dot_is_covered(system, start):
    size = (420, 700)
    for lower in (0, 40):  # level with it, or the hovered box moved up by the game
        pixels = put(put(ground(5, size), piece("Iron Knuckle"), (70, 30)), piece("Dark Pilfer"), (70 + d.BESIDE, 30 + lower))
        assert len(parts(shared(pixels, system, start))) == 2
        colours, where = fakes.hand()
        pixels = fakes.pasted(pixels, colours, where, 18, 60)
        assert own(pixels)["descriptions"].reason == shared(pixels, system, start)["descriptions"].reason == "covered"


@ways
def test_a_worn_item_is_not_read_when_the_box_beside_it_shows_only_its_line(system, start):
    """The hand hides its dot and the last picture row its first mark, so only the white line says that it is there."""
    ink = piece("Iron Knuckle").copy()
    line, tops = d._stat_tops(ink)
    ink[:d.NAME_HEIGHT] = 0
    ink[tops[0]:] = 0
    pixels = put(put(ground(5, (420, 700)), ink, (70, 30)), piece("Dark Pilfer"), (70 + d.BESIDE, 30))
    assert own(pixels)["descriptions"].reason == shared(pixels, system, start)["descriptions"].reason == "no_dot"


@ways
def test_a_name_on_two_lines_has_no_dot_and_is_not_said_to_be_covered(system, start):
    ink = piece("Iron Knuckle").copy()
    ink[:d.NAME_HEIGHT] = 0
    pixels = put(ground(2), ink)
    assert own(pixels)["descriptions"].reason == shared(pixels, system, start)["descriptions"].reason == "no_dot"


# --- pictures without a description --------------------------------------------------------------------------------------------------


def button(pixels, y, x):
    """A round light-blue button, such as one in the game's scenery that resembled the dot."""
    cv2.circle(pixels, (x, y), 5, (225, 190, 120), -1)
    cv2.circle(pixels, (x, y), 2, d.DOT, -1)


@ways
def test_pictures_without_a_description_are_not_open(system, start):
    chat = ground(6)
    chat[100:260, 40:40 + 400] = 255  # a white window, and one exactly as wide as a description's line
    chat[300:360, 40:40 + d.WIDTH] = 255
    buttons = ground(7)
    for n in range(8):
        button(buttons, 40 + 40 * n, 60 + 50 * n)
    sky = np.full((*SIZE, 3), d.DOT, np.uint8)
    for n, pixels in enumerate((ground(4), chat, buttons, sky)):
        assert shared(pixels, system, start)["descriptions"].reason == "not_open", n


def test_even_areas_are_ruled_out_before_anything_is_looked_at_closely(monkeypatch):
    """A sky of the dot's colour, and a white window: what is compared exactly stays a small part of the picture."""
    looked = []
    light_off = colours.light_off
    monkeypatch.setattr(colours, "light_off", lambda area, *rest: looked.append(area.size) or light_off(area, *rest))
    sky, window = np.full((*SIZE, 3), d.DOT, np.uint8), np.full((*SIZE, 3), (90, 45, 45), np.uint8)
    window[40:380, 20:600] = 255
    for pixels in (sky, window):
        looked.clear()
        assert d._near_dots(pixels) == [] and d._near_line_boxes(pixels) == []
        assert sum(looked) < pixels.size / 50


def test_a_picture_with_more_places_than_a_game_s_is_not_read():
    pixels = np.full((720, 1280, 3), (90, 45, 45), np.uint8)
    for n in range(d.MOST_PLACES + 1):
        equipment(pixels, 1000 if n % 2 else 20, 30 + 8 * (n // 2), jobs=None)
    seen = through_browser(pixels, noise=0, system="windows")
    assert own(pixels)["descriptions"].reason == shared(pixels)["descriptions"].reason == "gave_up", seen.shape


# --- the edge ------------------------------------------------------------------------------------------------------------------------


@ways
def test_a_box_at_the_picture_s_edge_is_told_as_in_the_own_capture(system, start):
    """Once with the box's colour at the very end of its range, some of which a browser sends beyond it, and once before scenery whose
    colour is not far outside that range, which must not count as the box."""
    ink = piece("Iron Knuckle")
    height, width = ink.shape[0], d.WIDTH
    for seed, ((right, below), scenery) in enumerate(product(((40, 40), (1, 40), (40, 1), (12, 12)), ((255, 255, 255), (150, 112, 110)))):
        pixels = put(np.full((AT[1] + height + 6 + below, AT[0] + width + 5 + right, 3), scenery, np.uint8), ink)
        if scenery[0] == 255:
            pixels[(pixels == np.array((134, 90, 88))).all(-1)] = [high for _, high in d.TINTED]
        (true,), (seen,) = parts(own(pixels)), parts(shared(pixels, system, start, seed))
        assert true["at_edge"] == (1 in (right, below)) and seen["at_edge"] == true["at_edge"], (right, below)


SCENERY = (150, 112, 110)  # near the box's colours, but outside them


def edge_box(right, below, equipment=True):
    """A box as wide as the game draws it (230 for equipment, 282 for another item), so far from the picture's right and bottom edges, and its height."""
    ink = piece("Iron Knuckle")[:, :225]
    if not equipment:  # the same name over lines of text
        name, ink = ink[:d.NAME_HEIGHT], np.zeros((96, 277, 3), np.uint8)
        ink[:d.NAME_HEIGHT, :225] = name
        strokes = np.arange(8, 262) % 6 < 3
        for top in range(23, 96, 16):  # the last line ends 6 rows above the box's end
            ink[top:top + 9, 8:262][:, strokes] = d.WHITE
    height, width = ink.shape[:2]
    pixels = put(np.full((AT[1] + height + 6 + below, AT[0] + width + 5 + right, 3), SCENERY, np.uint8), ink)
    last, end = AT[1] + height + 4, AT[0] + width + 3  # the border: the last row and column but one show what is behind the box
    pixels[last, AT[0] - 5:end + 2] = pixels[AT[1] - 6:last + 2, end] = SCENERY
    return pixels, height


def under_hand(pixels, top, left, form="open"):
    """With the hand's picture `top` rows below the name's top and `left` columns right of the box's left."""
    return fakes.pasted(pixels, *fakes.hand(form), AT[1] + top, AT[0] + left)


def without_stats(pixels):
    """The box of `edge_box` with its last line gone, so that its stats do not read."""
    _, tops = d._stat_tops(piece("Iron Knuckle"))
    pixels[AT[1] + tops[-1]:AT[1] + tops[-1] + d.HEIGHT, AT[0] + 8:AT[0] + 222] = (100, 45, 45)
    return pixels


def told(pixels, way):
    (found,) = parts(own(pixels) if way is None else shared(pixels, *way))
    return found


each = pytest.mark.parametrize("way", [None, *WAYS], ids=["own", *(f"{system}-{down}{across}" for system, (down, across) in WAYS)])


@each
def test_a_hand_beside_the_name_never_makes_a_box_at_the_right_edge_free(way):
    """The name's top row is cut short there. With the stats read, the box's known width alone reaches the limit only up to 2 columns from the edge."""
    for right in (1, 3, 8):
        pixels, _ = edge_box(right, 40)
        found = told(under_hand(pixels, -14, 212), way)
        assert found["name"] and found["at_edge"], right
        assert found["numbers"] or way and way[1] != LINED_UP, right  # off the blocks, the stats beside a hand are not always read
        pixels, _ = edge_box(right, 40, equipment=False)
        for left in (130, 200, 262):
            found = told(under_hand(pixels, -10, left), way)
            assert found["name"] and found["at_edge"], (right, left)


@each
def test_a_free_box_under_a_hand_stays_free(way):
    for equipment, places in ((True, ((-14, 212), (100, 212), (100, -10))), (False, ((-10, 130), (-10, 262), (70, 262), (70, -10)))):
        pixels, _ = edge_box(12, 12, equipment)
        for top, left in places:
            found = told(under_hand(pixels, top, left), way)
            assert found["name"] and not found["at_edge"], (equipment, top, left)


@each
def test_scenery_in_the_box_s_colour_beside_its_foot_does_not_lengthen_it(way):
    """Such scenery counts only where it is as tall as the box."""
    pixels, height = edge_box(40, 40, equipment=False)
    pixels[AT[1] + height - 8:AT[1] + height + 6, AT[0] + 282:] = (100, 45, 45)
    assert not told(pixels, way)["at_edge"]


@pytest.mark.parametrize("way", [None, *(way for way in WAYS if not way[1][1])])
def test_tall_scenery_in_the_box_s_colour_does_not_lengthen_equipment(way):
    """As in a real picture shared from Windows, where it began below the name and reached the picture's edge. With the stats read the width is known.
    A column off the blocks, a Mac's picture does not give these stats."""
    pixels, _ = edge_box(40, 40)
    pixels[AT[1] + 16:, AT[0] + 230:] = (100, 45, 45)
    for shown in (pixels, under_hand(pixels, -14, 212)):  # also with the name's row cut short, so that no row shows where the box ends
        found = told(shown, way)
        assert found["numbers"] and not found["at_edge"]


@each
def test_scenery_beside_a_hand_over_the_left_margin_does_not_make_a_box_at_the_bottom_free(way):
    """The hand makes the box look shorter at its left than it is, so the row taken for its foot lies higher, between two lines and beside the scenery."""
    pixels, _ = edge_box(40, 1, equipment=False)
    pixels[AT[1] + 16:AT[1] + 80, AT[0] + 282:AT[0] + 296] = (100, 45, 45)
    found = told(under_hand(pixels, 68, -12), way)
    assert found["name"] and found["at_edge"]


@each
def test_a_box_whose_margins_do_not_show_how_low_it_goes_is_at_the_edge(way):
    """As in a real piece: a light line behind the box breaks all its margins a little below the name, and a hand covers the name's row."""
    for right, below in ((1, 40), (40, 1)):
        pixels, _ = edge_box(right, below, equipment=False)
        for columns in (slice(AT[0], AT[0] + 8), slice(AT[0] + 222, AT[0] + 230), slice(AT[0] + 274, AT[0] + 282)):
            pixels[AT[1] + 22:AT[1] + 26, columns] = (190, 190, 190)
        found = told(under_hand(pixels, -10, 130), way)
        assert found["name"] and found["at_edge"], (right, below)


def taller(ink, rows):
    """A piece of equipment with its second stat line repeated, so that at most this many rows show."""
    _, tops = d._stat_tops(ink)
    return np.vstack([ink[:tops[-1]], *[ink[tops[1]:tops[1] + d.PITCH]] * ((rows - len(ink)) // d.PITCH), ink[tops[-1]:]])


BOX_COLOUR = (100, 45, 45)
AREA = d.DescriptionPanel.areas["window"]


# A column off the blocks, a Mac's picture does not give these stats
stats_read = pytest.mark.parametrize("way", [None, *(way for way in WAYS if not way[1][1])], ids=["own", *(f"{system}-{down}{across}" for system, (down, across) in WAYS if not across)])


@stats_read
def test_a_tall_box_is_at_the_bottom_edge_only_where_the_picture_ends(way):
    """Its end lies within the last 8 rows of the reader's area, which is full in both pictures: one goes on below, the other ends there too."""
    ink = taller(piece("Iron Knuckle")[:, :225], AREA.height - 6)
    ends = len(ink) + 6
    assert AREA.height - d.EDGE <= ends <= AREA.height
    for below, at_edge in ((40, False), (AREA.height - ends, True)):
        pixels = put(np.full((AT[1] + ends + below, AT[0] + 270, 3), SCENERY, np.uint8), ink)
        found = told(pixels, way)
        assert found["numbers"] and found["at_edge"] == at_edge, below


@stats_read
def test_scenery_beside_the_name_as_far_as_the_picture_goes_may_be_the_box(way):
    """Also with the stats read, whose boxes were never seen wider than 230: a free box taken for one at the edge only loses a verdict."""
    pixels, _ = edge_box(40, 40)
    pixels[AT[1] - 6:AT[1] + 20, AT[0] + 230:] = BOX_COLOUR
    found = told(pixels, way)
    assert found["numbers"] and found["at_edge"]


@stats_read
def test_scenery_below_a_box_that_passes_the_reader_s_area_is_not_the_picture_s_edge(way):
    pixels, height = edge_box(40, 400)
    pixels[AT[1] + height:AT[1] + AREA.height + 30, AT[0] - 5:AT[0] + 8] = BOX_COLOUR
    assert not told(pixels, way)["at_edge"]
    pixels[AT[1] + height:, AT[0] - 5:AT[0] + 8] = BOX_COLOUR  # as far as the picture goes, it may be the box
    assert told(pixels, way)["at_edge"]


@each
def test_a_box_whose_foot_is_lost_in_scenery_is_at_the_edge(way):
    """Its width is not read, a hand lies over the name's row, and below its left margin the box's colour goes on: a little, or past the reader's area."""
    cut = 230 - int(fakes.hand("open")[1][10 - 2].argmax())  # here the name's row ends where that of a box of equipment does
    for right, rows in product((1, 8), (28, AREA.height)):
        pixels, height = edge_box(right, 500, equipment=False)
        pixels[AT[1] + height:AT[1] + height + rows, AT[0] - 5:AT[0] + 8] = BOX_COLOUR
        for left in (130, 200, cut, 262):
            found = told(under_hand(pixels, -10, left), way)
            assert found["name"] and found["at_edge"], (right, rows, left)


@each
def test_equipment_whose_stats_are_not_read_is_as_wide_as_its_foot_shows(way):
    """A hand lies over the name's row. The box ends 20 columns from the picture's edge, so a box of the other width would not fit."""
    pixels, _ = edge_box(20, 40)
    found = told(under_hand(without_stats(pixels), -14, 212), way)
    assert found["name"] and not found["numbers"] and not found["at_edge"]


@each
@pytest.mark.parametrize("kind", ["equipment", "equipment without its stats", "other item"])
def test_scenery_beside_the_name_does_not_hide_the_right_margin(way, kind):
    """The box looks wider than it is, and a hand covers its left margin: its right margin, where boxes end, still shows how low it goes."""
    for below, at_edge in ((1, True), (40, False)):
        equipment = kind != "other item"
        pixels, height = edge_box(80, below, equipment)
        if kind == "equipment without its stats":
            without_stats(pixels)
        pixels[AT[1] - 6:AT[1] + 20, AT[0] + (230 if equipment else 282):][:, :20] = BOX_COLOUR
        for above in (40, 46, 52):  # the row above the hand is free of text, or is not
            found = told(under_hand(pixels, height - above, -22), way)
            assert found["name"] and found["at_edge"] == at_edge, (below, above)


@stats_read
def test_both_values_say_the_same_when_the_word_after_type_is_not_read(way):
    """The stats read, so the box's width is known, though `descriptions` gives no stats."""
    ink = piece("Iron Knuckle")[:, :225].copy()
    _, tops = d._stat_tops(ink)
    word = ink[tops[0]:tops[0] + d.HEIGHT]
    word[4:7][(word[4:7] == d.WHITE).all(-1)] = 0
    for right, at_edge in ((40, False), (1, True)):
        pixels, _ = edge_box(right, 40)
        pixels = put(np.full(pixels.shape, SCENERY, np.uint8), ink)
        pixels[AT[1] + 16:, AT[0] + 230:] = BOX_COLOUR  # tall, so that it counts where the width is not known
        seen = own(pixels) if way is None else shared(pixels, *way)
        (one,), (numbers,) = seen["descriptions"].value, seen["equipment_numbers"].value
        assert one.equipment is None and numbers.stats and numbers.type is None
        assert (one.at_edge, numbers.at_edge) == (at_edge, at_edge), right


# --- the worn item's box beside it ----------------------------------------------------------------------------------------------------


def pair(right, below=120, higher=0, worn=True):
    """Two boxes as the game draws them, the worn item's `d.BESIDE` columns to the right and `higher` rows above, over even ground. The worn item's box ends
    `right` columns from the picture's right edge and `below` rows from its bottom. Also where the first name begins."""
    (x, y), hovered, other = (40, 60), piece("Iron Knuckle")[:, :225], piece("Dark Pilfer")[:, :225]
    top = y - higher
    pixels = put(np.full((top + len(other) + 6 + below, x + d.BESIDE + 225 + 5 + right, 3), SCENERY, np.uint8), hovered, (x, y))
    return put(pixels, other, (x + d.BESIDE, top)) if worn else pixels


def edges(pixels, way):
    return [n["at_edge"] for n in parts(own(pixels) if way is None else shared(pixels, *way))]


@each
def test_a_box_beside_a_worn_item_s_at_the_right_edge_is_not_trusted_for_its_place(way):
    """The game moves both to the left. The names stand level, or one is `OWNER` rows lower, below a line with the maker's name."""
    for higher in (0, d.OWNER, -d.OWNER):
        assert edges(pair(1, higher=higher), way) == [True, True], higher
        assert edges(pair(40, higher=higher), way) == [False, False], higher


@each
def test_scenery_beside_a_worn_item_s_box_is_not_the_picture_s_edge(way):
    """The worn item's box ends 12 columns before the reader's area does. Scenery in the box's colour fills them, and the picture goes on."""
    for columns in (4, 20):
        pixels = pair(300)
        pixels[:, pixels.shape[1] - 300:][:, :columns] = BOX_COLOUR
        assert edges(pixels, way) == [False, False], columns
    assert edges(pair(AREA.width - d.BESIDE - 230), way) == [False, False]  # the picture ends where the area does
    assert edges(pair(d.EDGE), way) == [True, True]


@each
def test_a_box_beside_a_worn_item_s_at_the_bottom_is_not_trusted_for_its_place(way):
    """Not seen in the game yet: the worn item's box is the lower one, and the hovered one ends well above the picture's bottom."""
    shown = len(piece("Iron Knuckle"))
    lower = max(0, shown - len(piece("Dark Pilfer"))) + 24
    pixels = pair(40, below=1, higher=-lower)
    assert len(pixels) - (60 + shown + 6) > d.EDGE
    assert edges(pixels, way) == [True, True]


def test_both_values_say_it_and_nothing_else_of_them_changes():
    near, far = own(pair(1)), own(pair(40))
    for name in ("descriptions", "equipment_numbers"):
        assert [one.at_edge for one in near[name].value] == [True, True]
        assert tuple(dataclasses.replace(one, at_edge=False) for one in near[name].value) == far[name].value


def test_the_worn_item_s_own_place_says_only_what_its_own_box_shows():
    """The first box at the bottom does not change what is said of the second."""
    pixels = pair(40, higher=60)
    pixels = pixels[:60 + len(piece("Iron Knuckle")) + 7]
    assert len(pixels) - (len(piece("Dark Pilfer")) + 6) > d.EDGE
    assert edges(pixels, None) == [True, False]


@each
def test_a_worn_item_s_box_whose_dot_is_not_seen_is_not_trusted(way):
    """Its white line alone says that it is there: the hand lies over its dot, and the first stat's mark is hidden too, so the search for boxes does not find it."""
    pixels = pair(40)
    x, y = 40 + d.BESIDE, 60
    line, tops = d._stat_tops(piece("Dark Pilfer"))
    pixels[y:y + d.NAME_HEIGHT, x:x + 225] = SCENERY
    pixels[y + tops[0]:y + tops[0] + d.HEIGHT, x:x + 8] = SCENERY
    assert edges(pixels, way) == [True]
    pixels[y + line, x:x + 225] = SCENERY
    assert edges(pixels, way) == [False]


@each
def test_something_white_where_the_worn_item_s_box_would_stand_is_no_box(way):
    """A window as white as the line that begins a few columns before that place, or ends a few after the line would."""
    x = 40 + d.BESIDE
    for begins, ends in ((x - 10, x + d.WIDTH), (x, x + d.WIDTH + 10)):
        pixels = pair(40, worn=False)
        pixels[60 + 140:60 + 180, begins:ends] = 255
        assert edges(pixels, way) == [False], (begins, ends)
    pixels = pair(40, worn=False)
    pixels[60 + 140, x:x + d.WIDTH] = 255
    assert edges(pixels, way) == [True]  # exactly as wide, it may be one


@each
def test_a_worn_item_s_box_that_the_picture_cuts_is_not_trusted(way):
    """The game was never seen to draw one. With 4 of its columns in the picture its dot does not show, and its white line reaches the picture's edge."""
    cut = 40 + d.BESIDE + 4
    assert edges(pair(40)[:, :cut], way) == [True]
    assert edges(pair(40, worn=False)[:, :cut], way) == [False]
    assert edges(pair(40)[:, :cut + 60], way)[0]


# --- long names before something white ------------------------------------------------------------------------------------------------

SCROLLS = ("Overall Armor LUK Scroll: Intermediate", "Gloves Crit. Rate Scroll: Intermediate")  # with the Windows letters the first ends right against the border
PAST = {"windows": ("Shoes Evasion Scroll: Intermediate", "Gloves Crit. Rate Scroll: Greater"), "crossover": ("Earring Evasion Scroll: Intermediate", "Shoes Speed Scroll: Intermediate")}


def long_name(shown, width, behind=255, at=AT, pixels=None, colour=d.WHITE):
    """A box of this width with this name, before an even ground, with the border as the game draws it: the box's colour, one pixel of what is
    behind, and the box's colour again."""
    pixels = np.full((200, 620, 3), behind, np.uint8) if pixels is None else pixels
    x, y = at
    box = pixels[y - 9:y + 110, x - 6:x + width]
    ground = box.copy()
    box[:] = np.clip(0.3 * ground + TINT, 0, 255)
    for line in (np.s_[1], np.s_[-2], np.s_[:, 1], np.s_[:, -2]):
        box[line] = ground[line]
    box[[0, -1]], box[:, [0, -1]] = box[2, 2], box[2, 2]
    pixels[y + d.DOT_AT[1]:y + d.DOT_AT[1] + 5, x + d.DOT_AT[0]:x + d.DOT_AT[0] + 5][d.DOT_SHAPE] = d.DOT
    ink = d._bold(14).draw(shown, width - 2 - d.NAME, start=2)
    pixels[y:y + d.NAME_HEIGHT, x + d.NAME:x + width - 2][ink] = colour
    return pixels


def names(readings):
    return [(n.name, n.improved, n.gender) for n in readings["equipment_numbers"].value or ()]


@each
def test_a_long_name_before_a_white_window_is_read(way):
    """The border's see-through column is white there, like the letters, and stands close behind the name."""
    for shown, width, *true in (*((name, 282, name, 0, None) for name in SCROLLS), ("Pink Celebration Hanbok Dress", 230, "Pink Celebration Hanbok Dress", 0, None),
                                ("Dark Master Sergeant Kilt (M)", 230, "Dark Master Sergeant Kilt", 0, "M")):
        pixels = long_name(shown, width)
        assert names(own(pixels) if way is None else shared(pixels, *way)) == [tuple(true)], shown


def test_a_long_name_before_a_white_window_is_read_with_the_mac_s_letters():
    """There any text is taken for a name, so nothing but the letters may be in the line."""
    with extend._reading_as(False, "crossover"):
        for shown, width in ((SCROLLS[0], 282), ("Earmuffs and Pom Pom Beanie", 230), ("Return Scroll to Forgotten Hollow", 282)):
            assert names(own(long_name(shown, width), "crossover")) == [(shown, 0, None)]


def test_a_letter_where_the_narrower_box_would_end_does_not_end_the_name():
    """In the wider box, names go on past the place of the narrower one's border. This one has a letter there and an empty column after it."""
    for letters in ("windows", "crossover"):
        with extend._reading_as(False, letters):
            for behind in (255, 40):
                for shown in PAST[letters]:
                    pixels = long_name(shown, 282, behind)
                    ink = d._is(pixels[AT[1]:AT[1] + d.NAME_HEIGHT, AT[0]:], d.WHITE)
                    assert ink[:, 228].any() and not ink[:, 229].any()
                    assert names(own(pixels, letters)) == [(shown, 0, None)]


def test_something_white_and_wide_over_a_long_name_does_not_end_it():
    """Only a single column is the border. What is left of the name before a wider cover is a shorter text, and the Mac's letters would give it."""
    with extend._reading_as(False, "crossover"):
        pixels = long_name("Shoes Speed Scroll: Intermediate", 282, 40)
        filled = d._is(pixels[AT[1]:AT[1] + d.NAME_HEIGHT, AT[0]:AT[0] + 228], d.WHITE).any(0)
        gap = int(np.flatnonzero(~filled)[-1])  # between two letters, so that only whole ones are left before the cover
        assert 228 - gap < d.GAP
        pixels[AT[1] - 4:AT[1] + 20, AT[0] + gap:AT[0] + 260] = 0
        pixels[AT[1] - 3:AT[1] + 19, AT[0] + 228:AT[0] + 259] = 255
        assert names(own(pixels, "crossover")) == [(None, None, None)]


@pytest.mark.parametrize("form", sorted(fakes.HAND_FORMS))
def test_a_hand_over_the_end_of_a_long_name_never_shortens_it(form):
    """The whole name or nothing, before a white window and without one: never another tier of the scroll, and never a piece without its gender.
    With the Mac's letters, where any text is taken for a name."""
    read, ways_ = {True: 0, False: 0}, iter(WAYS * 20)
    with extend._reading_as(False, "crossover"):
        for shown, width, *true in ((SCROLLS[0], 282, SCROLLS[0], 0, None), ("Orihalcon Master Sergeant (M)", 230, "Orihalcon Master Sergeant", 0, "M")):
            for behind in (255, 40):
                pixels = long_name(shown, width, behind)
                for left, top in ((-40, -8), (-34, 2), (-20, 2), (-6, -14), (-3, -2), (4, -24)):
                    covered = fakes.pasted(pixels, *fakes.hand(form), AT[1] + top, AT[0] + width + left)
                    for seen in (own(covered, "crossover"), shared(covered, *next(ways_), letters="crossover")):
                        (found,) = names(seen)
                        assert found in (tuple(true), (None, None, None)), (shown, behind, left, top)
                        read[found[0] is not None] += 1
    assert read[True] and read[False]


@each
def test_two_boxes_side_by_side_before_white_keep_their_names(way):
    """The second box's border and name begin a few columns after the first one's."""
    first = "Pink Celebration Hanbok Dress"
    pixels = long_name("Dark Master Sergeant Kilt (M)", 230, at=(AT[0] + d.BESIDE, AT[1]), pixels=long_name(first, 230))
    assert names(own(pixels) if way is None else shared(pixels, *way)) == [(first, 0, None), ("Dark Master Sergeant Kilt", 0, "M")]


def test_the_line_kept_for_learning_letters_has_no_border_in_it():
    for shown, width in ((SCROLLS[0], 282), ("Pink Celebration Hanbok Dress", 230)):
        line = d._first_line(long_name(shown, width)[AT[1]:, AT[0]:], d.WHITE, d.NAME_HEIGHT)
        drawn = d._bold(14).draw(shown, 271, start=2)
        assert np.array_equal(line, drawn[:, :int(np.flatnonzero(drawn.any(0))[-1]) + 1])


# --- the limits, each a step inside and a step outside -------------------------------------------------------------------------------

# The pixels below were found by looking for a colour whose distance from the ink is the one named, in brightness by Windows' weights.


def pixel(colour, light, channel):
    """A pixel `light` from the colour in brightness, by Windows' weights, and about `channel` from it in blue, and no farther in the others."""
    blue, green, red = colour
    sign = -1 if blue > 127 else 1
    rest = (light - 0.114 * sign * channel) / (0.587 + 0.299)
    return np.array([[[blue + sign * channel, green + rest, red + rest]]], np.float32)


INSIDE = [  # the ink, how far off in brightness it may be, and in colour
    (d.N_WHITE, 9, 60), (d.N_CREAM, 4, 55), (d.N_ORANGE, 3, 170), (d.N_MORE, 3, 55), (d.N_GREY, 3, 38), (d.N_CAN, 3, 140), (d.N_CANNOT, 3, 38),
    (d.N_DOT, 4, 110), (d.N_LINE, 14, 60), (d.N_ANY_CAN, 3, 170), (d.N_ANY_CANNOT, 3, 85),
]


@pytest.mark.parametrize("ink, light, channel", INSIDE, ids=[str(n) for n in range(len(INSIDE))])
def test_an_ink_s_limits_in_brightness_and_in_colour(ink, light, channel):
    free = ink._replace(redder=False)  # that rule has its own test

    def taken(off, far):
        area = pixel(ink.colour, off, far)
        return bool((colours.light_off(area, ink.colour, colours.LIGHT) <= free.light + 1e-3).all() and (np.abs(area - ink.colour).max() <= free.channel + 1e-3))

    assert taken(-light + 0.2, 10) and not taken(-light - 0.5, 10)
    assert taken(0, channel) and not taken(0, channel + 1)


def test_in_inks_gives_each_pixel_the_nearest_ink_it_fits():
    white, red = colours.Ink((255, 255, 255), 9, 60), colours.Ink((0, 0, 255), 3, 120, redder=True)
    area = np.array([[(255, 255, 255), (250, 250, 250), (240, 240, 240), (255, 255, 190), (40, 0, 240), (100, 20, 176), (130, 60, 88)]], np.uint8)
    seen = colours.in_inks(area, (white, red), colours.LIGHT)[0]
    pink = colours.NO_COLOUR
    assert [tuple(p) for p in seen.tolist()] == [white.colour, white.colour, pink, pink, red.colour, red.colour, pink]
    both = colours.in_inks(np.full((1, 1, 3), 250, np.uint8), (colours.Ink((240, 250, 250), 20, 60), white), colours.LIGHT)
    assert tuple(both[0, 0].tolist()) == white.colour  # 5 away, where the other ink is 10 away
    # By a Mac's weights this pixel has red's brightness, by Windows' it has not
    mac = np.array([[(0, 20, 190)]], np.uint8)
    assert [tuple(colours.in_inks(mac, (red,), weights)[0, 0].tolist()) == red.colour for weights in (colours.LIGHT, colours.LIGHT_MAC, None)] == [False, True, True]


def test_a_red_or_orange_ink_is_never_bluer_than_red():
    """The box is always bluer than red, and in a picture off the blocks some of it has red's brightness and is near enough in colour."""
    bluish = np.array([[(170, 40, 111)]], np.uint8)
    free = colours.Ink((0, 0, 255), 3, 170)
    assert [tuple(colours.in_inks(bluish, (ink,), colours.LIGHT)[0, 0].tolist()) == ink.colour for ink in (free, free._replace(redder=True))] == [True, False]
    ink, box = piece("Green Napoleon"), scene("Green Napoleon")[AT[1]:, AT[0]:].copy()
    line, tops = d._stat_tops(ink)
    changed = next(top for top in tops if d._is(ink[top:top + d.HEIGHT], d.MORE).any())
    spots = [((line - 95, 160), (170, 40, 111)), ((changed + 5, 215), (165, 60, 105)), ((line - 13, 52), (138, 144, 120))]  # beside a requirement, a change, a job
    for (y, x), colour in spots:
        assert not ink[y, x].any()
        box[y, x] = colour
    seen = d._in_exact_colours(box, 2)
    assert [tuple(seen[at].tolist()) for at, _ in spots] == [colours.NO_COLOUR] * 3


def test_red_ink_may_be_farther_off_in_colour_the_farther_the_picture_is_off_the_blocks():
    assert d.RED_CHANNEL == (105, 142, 170) and d.RED_LIGHT == 3


def dotted(colour=d.DOT, beside=(40, 40, 40), n_beside=12, margin=(100, 45, 45), rows=84):
    """An even picture with one dot: its colour, how many of the 12 pixels beside it have another brightness, and the box's left margin."""
    pixels = np.full((200, 200, 3), 20, np.uint8)
    pixels[50:55, 60:65][d.DOT_SHAPE] = colour
    at = np.argwhere(~d.DOT_SHAPE)
    for k, (y, x) in enumerate(at.tolist()):
        pixels[50 + y, 60 + x] = beside if k < n_beside else (140, 180, 180)
    pixels[56:56 + rows, 57:59] = margin
    return pixels


@pytest.mark.parametrize("told, change", [
    (True, {}),
    (True, {"colour": (251, 201, 82)}), (False, {"colour": (245, 197, 78)}),  # 3.1 and 7.4 from its brightness
    (True, {"colour": (150, 207, 118)}), (False, {"colour": (143, 209, 112)}),  # 105 and 112 from its colour
    (True, {"colour": (190, 193, 133)}), (False, {"colour": (190, 170, 170)}),  # bluer than red by 57 and by 20
    (True, {"n_beside": 9}), (False, {"n_beside": 8}),
    (True, {"beside": (155, 155, 155)}), (False, {"beside": (170, 182, 182)}),  # 19 and 1 from its brightness
    (True, {"rows": 27}), (False, {"rows": 24}),  # 27 and 24 of the 84 rows of margin
    (False, {"margin": (30, 120, 120)}),
])
def test_what_is_taken_for_a_dot(told, change):
    pixels = dotted(**change)
    assert d._near_dots(pixels) == ([(60, 50)] if told else [])


def test_blue_and_red_count_only_after_the_bracket():
    """The half see-through edges of a bold white value have the brightness of a raised stat's blue."""
    ink = piece("Iron Knuckle")
    edges = d._in_exact_colours(scene("Iron Knuckle")[AT[1]:, AT[0]:], 0)
    assert not d._is(edges[:ink.shape[0]], d.MORE).any()
    raised = d._in_exact_colours(scene("Green Napoleon")[AT[1]:, AT[0]:], 0)
    assert d._is(raised, d.MORE).sum() == d._is(piece("Green Napoleon"), d.MORE).sum() > 0


def test_the_sender_is_told_by_the_jobs_row():
    ink = piece("Iron Knuckle")
    line, _ = d._stat_tops(ink)
    for system, start in WAYS:
        seen = through_browser(scene("Iron Knuckle"), *start, noise=1.0, system=system)[AT[1]:, AT[0]:]
        assert d._sender(seen[line - 16:line - 9, :d.WIDTH]) is {"windows": colours.LIGHT, "mac": colours.LIGHT_MAC}[system] or \
            np.array_equal(d._sender(seen[line - 16:line - 9, :d.WIDTH]), {"windows": colours.LIGHT, "mac": colours.LIGHT_MAC}[system]), (system, start)
    assert d._sender(np.zeros((7, d.WIDTH, 3), np.uint8)) is None


def test_a_pixel_s_whole_number_of_brightness_is_the_same_alone_and_in_a_picture():
    """The search for a description works brightness out for a few chosen pixels, and must get what the whole picture gives. Here for pixels
    that are nearest to the middle between two whole numbers, where the last bit would decide."""
    pixels = np.random.default_rng(6).integers(0, 256, (400_000, 3), np.uint8)
    for weights in colours.SENDERS:
        middle = np.abs(pixels.astype(float) @ weights.astype(float) % 1 - 0.5)
        near = pixels[np.argsort(middle)[:3000]]
        whole = d._light(near.reshape(50, 60, 3)).reshape(-1, 2)
        assert np.array_equal(whole, np.concatenate([d._light(one[None, None])[0] for one in near]))
        assert np.array_equal(whole, d._light(near[:, None])[:, 0])


# --- own capture, and what is learned ------------------------------------------------------------------------------------------------


def test_own_capture_never_enters_the_rules_for_a_browser(monkeypatch):
    def never(*_, **__):
        raise AssertionError("a rule for a browser's pictures")

    for name in ("_light", "_may_have_dots", "_near_dots", "_near_line_boxes", "_in_exact_colours", "_sender"):
        monkeypatch.setattr(d, name, never)
    for name in ("in_inks", "light_off"):
        monkeypatch.setattr(colours, name, never)
    monkeypatch.setattr(d, "NEAR_TINT", 200)  # the edge rule is shared, and must not be wider here
    expected = {c["shows"]: c["expected"] for c in CROPS}
    for shows in PIECES:
        (found,) = own(scene(shows))["descriptions"].value
        assert (found.equipment.enhancements, found.at_edge) == (expected[shows]["enhancements"], False)
    assert shared(scene("Iron Knuckle"))["descriptions"].value is None  # there they are entered, and the engine reports the failure


def test_a_browser_s_description_gives_no_sample_of_letters():
    """Criterion 7: its ink is put into exact colours to be read, but is no exact ink."""
    pixels, areas = scene("Nakamaki").copy(), {}
    readings = dict(analyse(pixels, [d.EXTENSION], areas, font_set="windows"))
    with extend._reading_as(False, "windows"):
        line = d._equipment(piece("Nakamaki"))
    readings["descriptions"] = extend.Reading.none("unreadable")
    with mock.patch.object(d, "_equipment", lambda box: None):  # as with a word whose letters are missing
        assert line is not None and samples.ValueSamples._lines(pixels, readings, areas, "windows")
        browser = {name: dataclasses.replace(area, browser=True) for name, area in areas.items()}
        assert samples.ValueSamples._lines(pixels, readings, browser, "windows") == []


# --- the command for the Windows computer's pairs ------------------------------------------------------------------------------------


@pytest.mark.parametrize("wrong", [False, True])
def test_the_command_compares_descriptions_with_own_captures(tmp_path, monkeypatch, capsys, wrong):
    """Two pairs: one alike or, on purpose, with one other digit in the capture, and one whose box moved between the two pictures."""
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "tools"))
    import measure_browser_descriptions as tool
    base = frame_with("level-41").pixels

    def whole(shows, at):
        return put(base.copy(), piece(shows), at)

    share, capture = whole("Iron Knuckle", (300, 200)), whole("Iron Knuckle", (300, 200))
    if wrong:  # the capture's slots, 5, are covered with those of another piece, 7
        a, b = piece("Iron Knuckle"), piece("Dark Pilfer")
        top, other = d._stat_tops(a)[1][-1], d._stat_tops(b)[1][-1]
        row = capture[200 + top:200 + top + d.HEIGHT, 300 + 8:300 + d.WIDTH]
        row[:] = (70, 30, 30)
        ink = b[other:other + d.HEIGHT, 8:d.WIDTH]
        row[ink.any(-1)] = ink[ink.any(-1)]
    for n, (mine, true) in enumerate(((share, capture), (whole("Dark Pilfer", (300, 200)), whole("Dark Pilfer", (320, 200)))), 1):
        cv2.imwrite(str(tmp_path / f"{n}-share.png"), windows_like(mine.repeat(2, 0).repeat(2, 1)))
        cv2.imwrite(str(tmp_path / f"{n}-exact.png"), true.repeat(2, 0).repeat(2, 1))
    (tmp_path / "pictures.jsonl").write_text('{"file": "1-share.png", "time": 12.5}\n', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["tool", str(tmp_path), "--against", str(tmp_path), "--names", "*-share.png", "--replace", "share", "exact", "--out", str(tmp_path / "out.jsonl")])
    assert tool.main() == int(wrong)
    lines, said = [json.loads(line) for line in (tmp_path / "out.jsonl").read_text(encoding="utf-8").splitlines()], capsys.readouterr().out
    (one,) = lines[0]["descriptions"]
    assert (lines[0]["time"], one["place"], one["name"], one["slots"], one["requirements"]) == (12.5, [300, 200], ["Iron Knuckle", 0, None], 5, [40, 70, 30, 0, 0, 0])
    assert ("1-share.png: slots 5, where the capture has 7" in said) is wrong and ("nothing wrong" in said) is not wrong
    assert "2-share.png: one at [300, 200] only in the browser's picture" in said and "one at [320, 200] only in the capture" in said


def test_the_command_does_not_pass_when_nothing_was_compared(tmp_path, monkeypatch, capsys):
    """Pictures in which no description is read have nothing wrong, but show nothing either."""
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "tools"))
    import measure_browser_descriptions as tool
    for name in ("1-share.png", "1-exact.png"):
        cv2.imwrite(str(tmp_path / name), frame_with("level-41").pixels.repeat(2, 0).repeat(2, 1))
    monkeypatch.setattr(sys, "argv", ["tool", str(tmp_path), "--against", str(tmp_path), "--names", "*-share.png", "--replace", "share", "exact"])
    assert tool.main() == 1 and "no description was compared" in capsys.readouterr().out


def test_the_command_refuses_the_leafpeek_of_another_folder(tmp_path, monkeypatch):
    """In a Git worktree the main tree's Python finds the main tree's LeafPeek, whose readings say nothing about the worktree's."""
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "tools"))
    import measure_browser_descriptions as tool
    monkeypatch.setattr(tool.leafpeek, "__file__", str(tmp_path / "leafpeek" / "__init__.py"))
    monkeypatch.setattr(sys, "argv", ["tool", str(tmp_path)])
    with pytest.raises(SystemExit, match="PYTHONPATH"):
        tool.main()


# --- the owner's pictures from Chrome on Windows -------------------------------------------------------------------------------------

SAMPLE = json.loads((Path(__file__).parent / "data" / "descriptions-from-chrome.json").read_text(encoding="utf-8"))
SHARES = owner_data_folder(data.leafpeek_folder()) / "browser-check"


@pytest.mark.owner_data
@pytest.mark.parametrize("name", SAMPLE)
def test_chrome_s_own_pictures_of_descriptions(name):
    """Criterion 1, on a sample: each description as checked by eye. The whole folder is read by `tools/measure_browser_descriptions.py`."""
    if not (SHARES / name).exists():
        pytest.skip("needs the owner's pictures of descriptions from Chrome on Windows")
    readings = analyse(cv2.imread(str(SHARES / name)), [status_bar.EXTENSION, d.EXTENSION], browser=True, font_set="windows")
    found = [[n.name and [n.name, n.improved, n.gender], n.type, n.stats and [[s.name, s.total, s.added] for s in n.stats], n.enhancements]
             for n in readings["equipment_numbers"].value or ()]
    assert {"reason": readings["descriptions"].reason, "found": found} == SAMPLE[name]
