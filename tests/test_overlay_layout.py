"""The new overlay layout: the pure layout module (plan step 3), with a fake measure and a clock the test moves."""

from __future__ import annotations

import json
import random
import re
import sys
import xml.etree.ElementTree as ElementTree
from dataclasses import replace
from pathlib import Path

import pytest

from leafpeek import look
from leafpeek.host import overlay_layout as layout
from leafpeek.host.overlay_layout import (Card, CardBox, Cards, DockItem, KeepOut, Layout, Notice, Rect, Sizes, Steady, card_height,
                                          card_shapes, dock_shapes, dock_size, game_shapes, keep_out, make_card, mark_shapes,
                                          notice_block, notice_shapes)
from leafpeek.host.ui_parts import check_panel, read_part, read_shape
from leafpeek.overlay import Box, Button, Dot, Line, RoundedBox, Text
from test_win_overlay_logic import made  # noqa: F401  (the Windows canvas on fake GDI, a fixture)

PICTURE = (1366, 768)


def measure(text, size, *, face, weight):
    """Exact: every letter 0.6 of the size."""
    assert face in ("system", "mono") and isinstance(weight, int)
    return len(text) * 0.6 * size


def flat(shapes):
    for shape in shapes:
        yield shape
        if isinstance(shape, Button):
            yield from flat(shape.drawn)


def texts(shapes):
    return [s.text for s in flat(shapes) if isinstance(s, Text)]


def click(id):
    return lambda: id


def card(parts, sizes=None, name="one", title="One"):
    sizes = sizes or Sizes(1, 1)
    converted = [p if p.get("type") == "mystery" else check_panel([p])[0] for p in parts]  # today's rows as the host converts them
    return make_card(name, title, [read_part(p) for p in converted], Cards(sizes, measure, 1_000_000), click)


def drawn(made, sizes=None, cap=layout.MOST_LINES, folded=False, more_open=False, budget=30, at=(8, 142)):
    sizes = sizes or Sizes(1, 1)
    height = card_height(made, sizes, cap, folded, more_open)
    return card_shapes(made, sizes, measure, Rect(*at, made.width, height), cap, folded, more_open, budget, lambda: None, lambda: None, None)


def rows(count, letters=20):
    return [{"parts": [{"text": f"{i:02}" + "x" * (letters - 2)}], "colour": "#ffe060"} for i in range(count)]


# ---------------------------------------------------------------------------------------------------------------- the mark


def test_the_mark_s_numbers_are_those_of_mark_svg():
    """Criterion 8: the leaf's radii (large and small, from the path), its border, and the circles' centres, radii and colours."""
    svg = ElementTree.fromstring(look.text("mark.svg"))
    space = {"s": "http://www.w3.org/2000/svg"}
    path = svg.find("s:path", space)
    corners, points, at = [], [], (0.0, 0.0)
    for command, numbers in re.findall(r"([MHVCZ])([^MHVCZ]*)", path.get("d")):
        values = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", numbers)]
        if command == "M":
            at = (values[0], values[1])
        elif command == "H":
            at = (values[0], at[1])
        elif command == "V":
            at = (at[0], values[0])
        elif command == "C":
            end = (values[4], values[5])
            corners.append((abs(end[0] - at[0]), abs(end[1] - at[1])))
            at = end
        points.append(at)
    top_right, bottom_right = corners[0], corners[1]  # the path runs clockwise from the top edge
    assert top_right[0] == top_right[1] and bottom_right[0] == bottom_right[1]  # each as far down as across
    assert (layout.MARK.small, layout.MARK.large) == (top_right[0], bottom_right[0]) == (2.5, 14.5)
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    assert layout.MARK.leaf == (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
    assert float(path.get("stroke-width")) == layout.MARK.stroke
    assert path.get("fill") == look.colour(layout.MARK.fill).hex and path.get("stroke") == look.tone(layout.MARK.border).colour.hex
    circles = [(float(c.get("cx")), float(c.get("cy")), float(c.get("r")), c.get("fill")) for c in svg.findall("s:circle", space)]
    assert circles == [(x, y, r, look.colour(name).hex) for x, y, r, name in layout.MARK.circles]


def test_the_mark_is_drawn_from_a_rounded_box_and_three_dots_in_its_square():
    shapes = mark_shapes(10, 20, 32)
    assert [type(s) for s in shapes] == [RoundedBox, Dot, Dot, Dot]
    leaf = shapes[0]
    assert (leaf.x, leaf.y, leaf.width, leaf.height, leaf.border_width) == (11, 21, 30, 30, 2)  # the stroke centred on the path
    assert (shapes[1].x, shapes[1].y, shapes[1].diameter) == (26, 36, 15)


# ---------------------------------------------------------------------------------------------------------------- keep-out


def test_the_status_bar_s_band_and_every_area_grown_by_4_with_the_minimap_cut_at_its_edge():
    sizes = Sizes(2, 1)
    areas = {"minimap": [Rect(0, 0, 1120, 132)], "inventory": [Rect(650, 110, 174, 276)], "descriptions": [Rect(10, 10, 960, 760)]}
    keep = keep_out({"status_bar": 700}, sizes, (2732, 1536), areas, 344)
    band = next(k for k in keep if k.name == "status_bar")
    assert band.rect == Rect(0, 700 - 48, 2732, 1536 - 652) and not band.dims
    assert next(k for k in keep if k.name == "minimap").rect == Rect(-8, -8, 344 + 16, 132 + 16)
    assert next(k for k in keep if k.name == "inventory").rect == Rect(642, 102, 190, 292)
    assert [k.name for k in keep if k.dims] == ["descriptions"]
    unfound = keep_out({"status_bar": None}, Sizes(1, 1), PICTURE, {}, None)
    assert unfound[0].rect.y == 768 - 55


def test_the_view_s_areas_are_read_leniently():
    assert layout.view_areas({}) == {}
    assert layout.view_areas({"areas": {"a": [1, 2, 3, 4], "b": [1, 2], "c": "x", "d": [1, True, 3, 4]}}) == {"a": Rect(1, 2, 3, 4)}


# ------------------------------------------------------------------------------------------------------------------ steady


def test_an_area_counts_after_half_a_second_and_is_held_for_three_after_it_goes():
    """Criterion 2: not before 0.5 s; an area present for one view moves nothing; gone, held 3 s and not more."""
    steady, area = Steady(), Rect(0, 150, 300, 200)
    assert steady.update({"inventory": area}, None, 0.0)[0] == {}
    assert steady.update({"inventory": area}, None, 0.49)[0] == {}
    assert steady.update({"inventory": area}, None, 0.5)[0] == {"inventory": [area]}
    assert steady.update({}, None, 1.0)[0] == {"inventory": [area]}  # first missed here
    assert steady.update({}, None, 3.99)[0] == {"inventory": [area]}
    assert steady.update({}, None, 4.0)[0] == {}
    once = Steady()
    once.update({"shop": area}, None, 10.0)
    assert once.update({}, None, 10.1)[0] == {} and once.update({}, None, 20)[0] == {}


def test_a_moved_window_is_a_new_area_and_the_old_one_is_held():
    """Criterion 2: moved 100 u, both are kept clear until the old one's 3 s have passed; moved 2 u, nothing waits again."""
    steady, old = Steady(), Rect(0, 150, 300, 200)
    steady.update({"inventory": old}, None, 0.0)
    steady.update({"inventory": old}, None, 1.0)
    new = Rect(100, 150, 300, 200)
    assert steady.update({"inventory": new}, None, 1.25)[0] == {"inventory": [old]}
    assert steady.update({"inventory": new}, None, 1.75)[0] == {"inventory": [old, new]}
    assert steady.update({"inventory": new}, None, 4.125)[0] == {"inventory": [old, new]}
    assert steady.update({"inventory": new}, None, 4.25)[0] == {"inventory": [new]}
    nudged = Rect(102, 148, 300, 200)
    assert steady.update({"inventory": nudged}, None, 4.375)[0] == {"inventory": [new]}


def test_a_drag_leaves_held_only_where_the_window_paused():
    """Final check: the inventory moved 300 u over ten pictures without a pause keeps clear only its start and its end."""
    steady, start = Steady(), Rect(0, 150, 300, 200)
    steady.update({"inventory": start}, None, 0.0)
    steady.update({"inventory": start}, None, 1.0)
    for step in range(1, 11):
        steady.update({"inventory": Rect(30 * step, 150, 300, 200)}, None, 1.0 + 0.1 * step)
    end = Rect(300, 150, 300, 200)
    steady.update({"inventory": end}, None, 2.6)
    assert steady.update({"inventory": end}, None, 2.6)[0] == {"inventory": [start, end]}


def test_the_minimap_s_edge_is_held_with_its_area():
    """Final check: the edge missing for one picture keeps the last one; the dock does not jump."""
    steady, minimap = Steady(), Rect(0, 0, 560, 66)
    steady.update({"minimap": minimap}, 172, 0.0)
    assert steady.update({"minimap": minimap}, 172, 1.0)[1] == 172
    assert steady.update({"minimap": minimap}, None, 1.1)[1] == 172
    assert steady.update({}, None, 2.0)[1] == 172  # the area held, its edge with it
    assert steady.update({}, None, 4.99)[1] == 172
    assert steady.update({}, None, 5.0)[1] is None


def test_a_size_grows_at_once_and_shrinks_after_three_seconds():
    """Criterion 6's logic: a card whose content narrows keeps its width for 3 s, then shrinks."""
    held = layout.Held()
    assert held.keep("a", 200, 0) == 200 and held.keep("a", 300, 1) == 300
    assert held.keep("a", 250, 2) == 300 and held.see("a", 250, 4.99) == 300 and held.keep("a", 250, 4.99) == 300
    assert held.keep("a", 250, 5.0) == 250


# ---------------------------------------------------------------------------------------------------------------- the parts


# Where the minimap ends below (work item 2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture)
MINIMAP_AREA = Rect(0, 2, 560, 66)


def _picture_of(held, bottom, now, right=172, area=MINIMAP_AREA, scale=1, picture=(1366, 768)):
    """The lower edge `held` gives for a minimap that ends at `bottom`, or None."""
    rect = held.update(area, right, bottom, Sizes(scale, 1), picture, now)
    return None if rect is None else rect.bottom


def test_the_minimap_s_picture_reaches_from_its_area_s_corner_to_its_two_edges():
    held = layout.MinimapPicture()
    assert held.update(MINIMAP_AREA, 172, 226, Sizes(1, 1), (1366, 768), 0.0) == Rect(0, 2, 172, 224)
    for area, right, bottom in ((None, 172, 226), (MINIMAP_AREA, None, 226), (MINIMAP_AREA, 172, None)):
        assert layout.MinimapPicture().update(area, right, bottom, Sizes(1, 1), (1366, 768), 0.0) is None


def test_the_minimap_s_picture_grows_at_once_and_shrinks_after_sixty_seconds_without_a_taller_one():
    held = layout.MinimapPicture()
    assert _picture_of(held, 150, 0.0) == 150 and _picture_of(held, 226, 0.1) == 226
    assert _picture_of(held, 150, 1.0) == 226 and _picture_of(held, 150, 60.9) == 226
    assert _picture_of(held, 226, 60.95) == 226  # the taller one again: the 60 seconds start again
    assert _picture_of(held, 150, 61.0) == 226 and _picture_of(held, 150, 120.9) == 226 and _picture_of(held, 150, 121.0) == 150


def test_the_minimap_s_picture_is_held_as_wide_in_the_same_way():
    held = layout.MinimapPicture()

    def right(edge, now):
        return held.update(MINIMAP_AREA, edge, 226, Sizes(1, 1), (1366, 768), now).right

    assert [right(172, 0.0), right(300, 0.1), right(172, 1.0), right(172, 60.9), right(172, 61.0)] == [172, 300, 300, 300, 172]


@pytest.mark.parametrize("bottom", [20, 130, None])
def test_the_minimap_s_picture_is_dropped_three_seconds_after_it_last_reached_the_column(bottom):
    held = layout.MinimapPicture()
    assert _picture_of(held, 226, 0.0) == 226 and _picture_of(held, bottom, 0.1) == 226 and _picture_of(held, bottom, 2.9) == 226
    assert _picture_of(held, bottom, 3.0) is None
    assert _picture_of(held, 150, 3.1) == 150  # nothing is left of the 226


def test_a_change_of_map_moves_nothing():
    """The screen is black for about a second, and the minimap is not found."""
    held = layout.MinimapPicture()
    assert _picture_of(held, 226, 0.0) == 226
    assert [_picture_of(held, None, t / 10, right=None, area=None) for t in range(1, 12)] == [226] * 11
    assert _picture_of(held, 226, 1.2) == 226


def test_another_picture_size_or_scale_drops_the_minimap_s_picture_at_once():
    for change in ({"picture": (1280, 720)}, {"scale": 2}):
        held = layout.MinimapPicture()
        assert _picture_of(held, 452, 0.0) == 452
        assert _picture_of(held, None, 0.1, **change) is None
        held = layout.MinimapPicture()
        assert _picture_of(held, 452, 0.0) == 452
        assert _picture_of(held, 300, 0.1, **change) == 300


def test_a_minimap_moved_down_and_back_leaves_no_edge_held():
    """Its edges are places in the picture, so those of the old place say nothing at the new one."""
    held = layout.MinimapPicture()
    assert _picture_of(held, 226, 0.0) == 226
    assert _picture_of(held, 526, 5.0, area=Rect(0, 302, 560, 66)) == 526
    assert _picture_of(held, 226, 6.0) == 226


@pytest.mark.parametrize("area", [Rect(0, 3, 560, 66), Rect(0, 4, 560, 66), Rect(90, 2, 560, 66)])
def test_a_change_of_map_is_not_a_move(area):
    """The area's top can differ by a row from picture to picture, and its left with the width of a very wide minimap."""
    held = layout.MinimapPicture()
    assert _picture_of(held, 226, 0.0) == 226
    assert _picture_of(held, None, 0.5, right=None, area=None) == 226
    assert _picture_of(held, 150, 1.0, area=area) == 226 and _picture_of(held, 150, 60.9, area=area) == 226


def test_every_part_is_drawn_as_the_spec_s_table_says():
    """Criterion 9, part by part: marks before toned values and rows, none on converted rows; old rows in the mono face."""
    made = card([
        {"type": "row", "pieces": [{"text": "found"}], "tone": "good"},
        {"parts": [{"text": "an old row"}], "colour": "#ff5050"},
        {"type": "pairs", "pairs": [{"label": "Price", "value": {"price": 1_380_000, "tone": "bad", "mark": "up"}}]},
        {"type": "stat", "label": "EXP/h", "value": {"number": 12345, "unit": "/h"}},
        {"type": "stat", "label": "Left", "value": {"number": 3, "tone": "warning"}},
        {"type": "progress", "label": "Level", "fraction": 0.25, "text": "25%"},
        {"type": "notice", "text": "a plugin's own news", "tone": "info"},
        {"type": "notice", "text": "careful", "tone": "warning"},
        {"type": "section", "title": "More", "parts": [{"type": "row", "pieces": [{"text": "inside"}]}]},
        {"type": "section", "title": "Folded", "folded": True, "parts": [{"type": "row", "pieces": [{"text": "hidden"}]}]},
        {"type": "chart", "series": []},
        {"type": "chips", "choices": [{"id": "a", "text": "Chip A"}]},
        {"type": "input", "id": "q", "button": "Search"},
        {"type": "mystery"},
    ])
    shapes, _ = drawn(made, cap=100)
    found = texts(shapes)
    assert "✓" in found and "found" in found and "an old row" in found and "✕" not in found  # converted rows carry no mark
    assert "▲ 1.38M" in found and "Price" in found
    assert "EXP/h" in found and "12,345" in found and "/h" in found and "! 3" in found
    assert "Level" in found and "25%" in found
    assert "a plugin's own news" in found and "i" not in found  # a plugin's info notice has no mark
    assert "!" in found and "careful" in found
    assert "More" in found and "inside" in found and "Folded" in found and "hidden" not in found
    assert "Open the web page for the chart" in found
    assert "Chip A" not in found and "Search" not in found
    assert "Needs a newer LeafPeek" in found and "?" in found
    old = next(s for s in flat(shapes) if isinstance(s, Text) and s.text == "an old row")
    assert old.face == "mono" and old.colour == look.tone("bad").colour.hex and not old.backed
    assert all(not s.backed for s in flat(shapes) if isinstance(s, Text))
    stat_line = next(line for line in made.lines if line.units == 2)  # two stats share one line
    assert sum(line.units for line in made.lines if line.units == 2) == 2


def test_a_table_shows_eight_rows_and_counts_the_rest():
    """Criterion 9: 20 rows show 8 and "12 more rows"; a paged table with total 8 and 8 rows shows no more rows."""
    table = {"type": "table", "title": "Listings", "columns": ["Item", "Price"],
             "rows": [{"cells": [f"item {i}", {"price": 1000 * i}]} for i in range(20)]}
    found = texts(drawn(card([table]), cap=100)[0])
    assert "Listings" in found and "Item" in found and "item 7" in found and "item 8" not in found and "12 more rows" in found
    paged = {**table, "rows": table["rows"][:8], "id": "t", "total": 8, "offset": 0}
    assert not any("more rows" in t for t in texts(drawn(card([paged]), cap=100)[0]))
    many = {**table, "rows": table["rows"][:8], "id": "t", "total": 50, "offset": 0}
    assert "42 more rows" in texts(drawn(card([many]), cap=100)[0])


def toned_texts(part, sizes=None):
    """Each text of a card with this one part, below its title bar, with its colour, in the order drawn."""
    shapes = [shape for line in card([part], sizes).lines for shape in line.draw(0, 0, 340, 30)[0]]
    return [(s.text, s.colour) for s in flat(shapes) if isinstance(s, Text)]


TONED = [tone for tone in look.TONES if tone != "neutral"]


@pytest.mark.parametrize("tone", TONED)
def test_a_stat_s_figure_is_drawn_in_its_tone_with_its_mark(tone):
    """The web page's rule (`inPartTone`): the stat's tone and mark, unless the value has a tone of its own."""
    colour, mark = look.tone(tone).colour.hex, look.tone(tone).mark
    stat = {"type": "stat", "label": "Kills", "value": {"number": 312, "unit": "today"}, "tone": tone}
    assert toned_texts(stat) == [("Kills", layout.LICHEN), (f"{mark} 312" if mark else "312", colour), ("today", layout.MOSS)]
    own = "bad" if tone != "bad" else "good"
    assert toned_texts({**stat, "value": {"number": 312, "tone": own}})[1] == \
        (f"{look.tone(own).mark} 312", look.tone(own).colour.hex)
    assert toned_texts({**stat, "value": {"number": 312, "mark": "up"}})[1] == ("▲ 312", colour)  # a mark the value names stays
    assert toned_texts({**stat, "value": {"number": 312, "mark": "none"}})[1] == ("312", colour)


@pytest.mark.parametrize("tone", TONED)
def test_a_progress_bar_s_mark_label_and_filled_part_are_drawn_in_its_tone(tone):
    colour, mark = look.tone(tone).colour.hex, look.tone(tone).mark
    part = {"type": "progress", "label": "Potions", "fraction": 0.4, "text": "40%", "tone": tone}
    assert toned_texts(part) == [(f"{mark} Potions" if mark else "Potions", colour), ("40%", layout.LICHEN)]
    track, filled = [s for s in card([part]).lines[0].draw(0, 0, 200, 30)[0] if isinstance(s, RoundedBox)]
    assert track.fill == layout.BARK and (filled.fill, filled.width) == (colour, 80)


@pytest.mark.parametrize("more", [{}, {"id": "r"}], ids=["plain", "clickable"])
@pytest.mark.parametrize("tone", TONED)
def test_a_table_row_s_mark_is_drawn_once_before_its_first_cell_and_its_cells_in_its_tone(tone, more):
    """A cell with a tone of its own keeps it, and the row beside it has no tone."""
    colour, mark = look.tone(tone).colour.hex, look.tone(tone).mark
    own = "bad" if tone != "bad" else "good"
    part = {"type": "table", "columns": ["", "", ""], "rows": [
        {"cells": ["Steel Ore", {"price": 1300}, {"text": "own", "tone": own}], "tone": tone, **more},
        {"cells": ["Opal Ore", "x", "y"], **more}]}
    assert toned_texts(part) == [
        *([(mark, colour)] if mark else []), ("Steel Ore", colour), ("1.30K", colour), (f"{look.tone(own).mark} own", look.tone(own).colour.hex),
        ("Opal Ore", layout.VELLUM), ("x", layout.VELLUM), ("y", layout.VELLUM)]


def test_a_toned_clickable_row_is_one_button_as_wide_as_the_card_s_lines_with_its_mark_inside():
    part = {"type": "table", "columns": ["", ""], "rows": [{"cells": ["Steel Ore", "5"], "tone": "bad", "id": "r"}]}
    shapes, used = card([part]).lines[0].draw(10, 50, 200, 30)
    button, = shapes
    assert used == 1 and isinstance(button, Button) and (button.x, button.y, button.width) == (10, 50, 200)
    assert button.height >= Sizes(1, 1).hit and button.action() == "r"
    first = button.drawn[0]
    assert first.text == "✕" and first.x == 10 and first.y >= button.y and first.y + first.line <= button.y + button.height


@pytest.mark.parametrize("tone", [{}, {"tone": "neutral"}], ids=["no tone", "neutral"])
def test_a_stat_a_progress_bar_and_a_table_row_with_no_tone_are_drawn_as_before_they_had_tones(tone):
    """The texts, colours and places written down from the overlay as it was before these three tones were drawn."""
    parts = [{"type": "stat", "label": "Kills", "value": {"number": 312, "unit": "today"}, **tone},
             {"type": "stat", "label": "Deaths", "value": {"number": 2, "tone": "bad"}, **tone},
             {"type": "progress", "label": "Potions", "fraction": 0.4, "text": "40%", **tone},
             {"type": "table", "columns": ["Item", "Price"], "rows": [
                 {"cells": ["Opal Ore", {"price": 5200}], **tone}, {"cells": ["Steel Ore", {"price": 1300, "tone": "good"}], "id": "r", **tone}]}]
    made = card(parts)
    found = [[(s.text, s.colour, round(s.x, 3), round(s.y, 3)) if isinstance(s, Text) else (s.fill, round(s.x, 3), round(s.width, 3))
              for s in flat(line.draw(0, 0, 200, 30)[0]) if isinstance(s, (Text, RoundedBox))] for line in made.lines]
    vellum, lichen, moss, good, bad = layout.VELLUM, layout.LICHEN, layout.MOSS, look.tone("good").colour.hex, look.tone("bad").colour.hex
    assert found == [
        [("Kills", lichen, 0, 0), ("312", vellum, 0, 14), ("today", moss, 38.4, 14), ("Deaths", lichen, 106, 0), ("✕ 2", bad, 106, 14)],
        [("Potions", vellum, 0, 0), ("40%", lichen, 182, 0), (layout.BARK, 0, 200), (layout.LANTERN, 0, 80)],
        [("Item", lichen, 0, 0), ("Price", lichen, 76.8, 0)],
        [("Opal Ore", vellum, 0, 0), ("5.20K", vellum, 76.8, 0)],
        [("Steel Ore", vellum, 0, 0), ("✓ 1.30K", good, 76.8, 0)]]
    assert [(line.units, round(line.height, 3), round(line.width, 3)) for line in made.lines] == \
        [(2, 36, 116.4), (1, 20, 72), (1, 14, 127.2), (1, 16, 127.2), (1, 20, 127.2)]


SIGNS = {case["tone"]: case["sign"]
         for case in json.loads((Path(__file__).parent / "ui_parts" / "tones.json").read_text(encoding="utf-8"))["cases"]}


def test_a_whole_part_s_sign_is_that_of_the_shared_cases():
    """Whole parts' tones, criterion 1; the web library's tones.test.tsx reads the same file."""
    assert {tone: layout.sign_of(tone) for tone in look.TONES} == SIGNS


PAIRS = {"type": "pairs", "pairs": [{"label": "Mesos", "value": {"price": 744000}}, {"label": "Map", "value": {"text": "Henesys", "mark": "up"}},
                                    {"label": "Level", "value": {"text": "up", "tone": "good"}}, {"label": "Deaths", "value": {"text": "2", "tone": "bad"}}]}
INSIDE = [{"type": "row", "pieces": [{"text": "White Potion"}]}, {"type": "pairs", "pairs": [{"label": "Left", "value": "12"}]}]
SECTION = {"type": "section", "title": "Potions", "parts": INSIDE}
TABLE = {"type": "table", "columns": ["Item", "Price"], "rows": [{"cells": ["Opal Ore", "5"]}, {"cells": ["Steel Ore", "6"], "tone": "bad"}]}
CHART = {"type": "chart", "title": "Prices", "series": []}
ROWS = [("Opal Ore", layout.VELLUM), ("5", layout.VELLUM), ("✕", look.tone("bad").colour.hex), ("Steel Ore", look.tone("bad").colour.hex),
        ("6", look.tone("bad").colour.hex)]  # the table's rows, which keep their own tones
GOOD, BAD = look.tone("good").colour.hex, look.tone("bad").colour.hex
WRITTEN = [
    [("Mesos", layout.LICHEN, 0, 0), ("744K", layout.VELLUM, 171.2, 0)],
    [("Map", layout.LICHEN, 0, 0), ("▲ Henesys", layout.VELLUM, 135.2, 0)],
    [("Level", layout.LICHEN, 0, 0), ("✓ up", GOOD, 171.2, 0)],
    [("Deaths", layout.LICHEN, 0, 0), ("✕ 2", BAD, 178.4, 0)],
    [("Potions", layout.VELLUM, 0, 0)],
    [("White Potion", layout.VELLUM, 0, 0)],
    [("Left", layout.LICHEN, 0, 0), ("12", layout.VELLUM, 185.6, 0)],
    [("Listed now", layout.VELLUM, 0, 0)],
    [("Item", layout.LICHEN, 0, 0), ("Price", layout.LICHEN, 90, 0)],
    [("Opal Ore", layout.VELLUM, 0, 0), ("5", layout.VELLUM, 90, 0)],
    [("✕", BAD, 0, 0), ("Steel Ore", BAD, 13.2, 0), ("6", BAD, 90, 0)],
    [("Item", layout.LICHEN, 0, 0), ("Price", layout.LICHEN, 90, 0)],
    [("Opal Ore", layout.VELLUM, 0, 0), ("5", layout.VELLUM, 90, 0)],
    [("✕", BAD, 0, 0), ("Steel Ore", BAD, 13.2, 0), ("6", BAD, 90, 0)],
    [("Opal Ore", layout.VELLUM, 0, 0), ("5", layout.VELLUM, 90, 0)],
    [("✕", BAD, 0, 0), ("Steel Ore", BAD, 13.2, 0), ("6", BAD, 90, 0)],
    [("Open the web page for the chart", layout.LICHEN, 0, 0)]]
# each line: how many it counts as, its height, its width, whether a part starts with it
WRITTEN_LINES = [
    (1, 16, 76.8, True), (1, 16, 98.4, False), (1, 16, 76.8, False), (1, 16, 76.8, False), (1, 16, 50.4, True),
    (1, 16, 86.4, True), (1, 16, 55.2, True), (1, 16, 72, True), (1, 14, 120, False), (1, 16, 120, False),
    (1, 16, 120, False), (1, 14, 120, True), (1, 16, 120, False), (1, 16, 120, False), (1, 16, 97.2, True),
    (1, 16, 97.2, False), (1, 14, 186, True)]


@pytest.mark.parametrize("tone", TONED)
def test_toned_pairs_show_the_sign_once_and_their_values_in_the_tone(tone):
    """Criteria 5 and 7: labels keep their colour; a value with a tone of its own keeps it, with its mark."""
    colour = look.tone(tone).colour.hex
    assert toned_texts({**PAIRS, "tone": tone}) == [
        (SIGNS[tone], colour), ("Mesos", layout.LICHEN), ("744K", colour), ("Map", layout.LICHEN), ("▲ Henesys", colour),
        ("Level", layout.LICHEN), ("✓ up", look.tone("good").colour.hex), ("Deaths", layout.LICHEN), ("✕ 2", look.tone("bad").colour.hex)]


@pytest.mark.parametrize("tone", TONED)
def test_a_toned_section_table_and_chart_show_the_sign_before_their_heading_and_colour_it_alone(tone):
    """Criteria 5 and 7: what is inside is drawn as it is in a part with no tone."""
    colour = look.tone(tone).colour.hex
    sign, toned = (SIGNS[tone], colour), {"tone": tone}
    assert toned_texts({**SECTION, **toned}) == [sign, ("Potions", colour), *toned_texts(SECTION)[1:]]
    assert toned_texts({**SECTION, "folded": True, **toned}) == [sign, ("Potions", colour)]
    assert toned_texts({**TABLE, "title": "Listed now", **toned}) == \
        [sign, ("Listed now", colour), ("Item", layout.LICHEN), ("Price", layout.LICHEN), *ROWS]
    assert toned_texts({**TABLE, **toned}) == [sign, ("Item", colour), ("Price", colour), *ROWS]
    assert [found for found in toned_texts({**TABLE, "columns": ["", ""], **toned}) if found[0]] == [sign, *ROWS]  # a line for the sign
    assert toned_texts({**CHART, **toned}) == [sign, ("Open the web page for the chart", colour)]


def test_the_sign_of_a_table_with_too_many_columns_to_stand_beside_them_has_a_line_of_its_own():
    """With letters this wide, twelve columns cut to "…" just fit the card, and the word before the first would push the last out."""
    broad = lambda text, size, *, face, weight: len(text) * size  # noqa: E731
    part = read_part({"type": "table", "columns": ["Item"] * 12, "rows": [{"cells": ["words"] * 12}], "tone": "remembered"})
    made = make_card("one", "", [part], Cards(Sizes(1, 1), broad, 1_000_000), click)
    sign, titles, row = [line.draw(0, 0, 340, 30)[0] for line in made.lines]
    assert texts(sign) == ["remembered"] and len(titles) == len(row) == 12
    assert {s.colour for s in [*sign, *titles]} == {look.tone("remembered").colour.hex}
    assert max(s.x + broad(s.text, s.size, face=s.face, weight=s.weight) for s in [*titles, *row]) <= 340 + 1e-6
    assert [line.starts for line in made.lines] == [True, False, False]


@pytest.mark.parametrize("tone", [{}, {"tone": "neutral"}], ids=["no tone", "neutral"])
def test_whole_parts_with_no_tone_are_drawn_as_before_they_had_tones(tone):
    """Criterion 8: the texts, colours and places written down from the overlay as it was before whole parts' tones were drawn."""
    made = card([{**part, **tone} for part in (PAIRS, SECTION, {**TABLE, "title": "Listed now"}, TABLE, {**TABLE, "columns": ["", ""]}, CHART)])
    found = [[(s.text, s.colour, round(s.x, 3), round(s.y, 3)) for s in flat(line.draw(0, 0, 200, 30)[0]) if isinstance(s, Text)]
             for line in made.lines]
    assert found == WRITTEN
    assert [(line.units, round(line.height, 3), round(line.width, 3), line.starts) for line in made.lines] == WRITTEN_LINES


def test_a_long_card_shows_fourteen_lines_and_n_more_which_unfolds():
    """Criterion 9: a 30-line card shows 14 lines and "16 more ▾", which unfolds; "Fewer ▴" folds them back."""
    made = card(rows(30))
    shown = texts(drawn(made)[0])
    assert "13" + "x" * 18 in shown and "14" + "x" * 18 not in shown and "16 more ▾" in shown
    opened = texts(drawn(made, cap=30, more_open=True)[0])  # placement gives an open card the lines that fit below it
    assert "29" + "x" * 18 in opened and "Fewer ▴" in opened


def test_a_card_s_cap_shrinks_to_its_column_but_not_below_four_lines():
    """Criterion 9: in a column with room for 6 lines, the 30-line card shows 6; with room for 2, it is not cut below 4 lines but
    starts a new column, where it shows what fits there."""
    sizes = Sizes(1, 1)
    made = card(rows(30))
    box = CardBox("one", made.width, lambda cap: card_height(made, sizes, cap, False), made.units)
    line = sizes.font("mono").line
    room_for = lambda n: card_height(made, sizes, n, False)  # noqa: E731
    end = 563  # the column ends at the band's top (713) less the chat allowance
    for lines, expected_cap, column in ((6, 6, 0), (2, 14, 1)):
        # something across the first column's width only, so that the card starts lower there and the next column is free
        above = KeepOut(Rect(0, 0, made.width, end - room_for(lines) - 0.5 - 8 - 4), "a plugin's reader")
        keep = [KeepOut(Rect(0, 713, PICTURE[0], 55), "status_bar"), above]
        placed = Layout().place(PICTURE, keep, sizes, (100, 26), None, None, None, [box], None, 0).cards["one"]
        assert placed.cap == expected_cap and (placed.rect.x == 8) == (column == 0), (lines, placed)
    assert line > 0


def test_the_30_plugin_buttons_are_shared_in_card_order():
    """Criterion 10: two cards of 25 buttons each: the first draws 25 Buttons, the second 5 and the rest as text in the same
    places. The title bar and "N more" are drawn whatever the count."""
    def buttons_card(name):
        return card([{"type": "row", "pieces": [{"button": f"B{i}", "id": f"{name}{i}"}]} for i in range(25)], name=name, title=name)

    first, second = buttons_card("a"), buttons_card("b")
    shapes, used = drawn(first, cap=100, budget=30)
    assert used == 25 and sum(isinstance(s, Button) and s.text.startswith("B") for s in shapes) == 25
    shapes, used = drawn(second, cap=100, budget=30 - 25)
    plugin_buttons = [s for s in shapes if isinstance(s, Button) and s.text.startswith("B")]
    assert used == 5 and len(plugin_buttons) == 5
    as_text = [s for s in shapes if isinstance(s, Text) and s.text.startswith("B")]
    assert len(as_text) == 20 and any(isinstance(s, Button) and s.text == "b" for s in shapes)  # the title bar still a button
    folded, used = drawn(first, folded=True, budget=30)
    assert used == 0
    shapes, used = drawn(second, cap=100, budget=30)
    assert used == 25
    capped, used = drawn(second, budget=0)
    assert used == 0 and any(isinstance(s, Button) and "more" in s.text for s in capped)


def widths_hold(measure):
    """Criteria 6 and 13 with a given measure: at text sizes 0.6 to 2.5, every button is at least the measure of its text plus its
    padding, at least 20 u by 20 u, and every text lies inside its button and its card; a 200-letter title is cut with "…"."""
    for scale in (1, 2):
        for text_size in (0.6, 1, 1.5, 2.5):
            sizes = Sizes(scale, text_size)
            parts = [{"type": "row", "pieces": [{"button": "Go", "id": "go"}, {"text": "and more"}]},
                     {"type": "table", "columns": ["A"], "rows": [{"cells": ["a row"], "id": "r"}]}, *rows(20)]
            converted = [check_panel([p])[0] for p in parts]
            made = make_card("one", "x" * 200, [read_part(p) for p in converted], Cards(sizes, measure, 1_000_000), click)
            height = card_height(made, sizes, layout.MOST_LINES, False)
            card_drawn, _ = card_shapes(made, sizes, measure, Rect(8, 142, made.width, height), layout.MOST_LINES, False, False, 30,
                                        lambda: None, lambda: None, None)
            items = [DockItem("grip"), DockItem("chip", "Tracker", dot="on"), DockItem("divider"), DockItem("button", "Settings"),
                     DockItem("button", "Hide")]
            shapes = card_drawn + dock_shapes(items, sizes, measure, 200, 6)
            for button in (s for s in shapes if isinstance(s, Button)):
                assert button.width >= sizes.hit - 1e-9 and button.height >= sizes.hit - 1e-9, button
                for text in (s for s in button.drawn if isinstance(s, Text)):
                    w = measure(text.text, text.size, face=text.face, weight=text.weight)
                    assert button.x - 1e-6 <= text.x and text.x + w <= button.x + button.width + 1e-6, (scale, text_size, text.text, button)
            surface = card_drawn[0]
            assert isinstance(surface, RoundedBox) and surface.width <= sizes.card_most + 1e-9
            for text in (s for s in flat(card_drawn) if isinstance(s, Text)):
                w = measure(text.text, text.size, face=text.face, weight=text.weight)
                assert surface.x <= text.x and text.x + w <= surface.x + surface.width + 1e-6, (text_size, text.text)
            title = next(s for s in shapes if isinstance(s, Button) and s.text == "x" * 200)
            label = sizes.font("label")
            if measure("x" * 200, label.size, face=label.face, weight=label.weight) > sizes.card_most:  # wider than any card
                assert any(t.text.endswith("…") for t in title.drawn if isinstance(t, Text))


def toned_parts_keep_their_columns(measure):
    """At text sizes 0.6 to 2.5: parts that just fit with no tone keep every text in its column and in the card with each tone,
    whose mark is still drawn."""
    for text_size in (0.6, 1, 1.5, 2.5):
        sizes = Sizes(1, text_size)
        cards = Cards(sizes, measure, 1_000_000)
        inner, gap = cards.inner, sizes.column_gap
        filling = lambda font, room: layout.break_word(measure, "m" * 300, font, room)[0]  # noqa: E731
        count = layout.width(measure, "5", cards.body)
        name, title = filling(cards.body, inner - gap - count), filling(cards.caption, inner - gap - count)
        small = filling(cards.body, (inner - 11 * gap) / 12)
        half = (inner - gap) / 2 - gap / 2 - layout.width(measure, "/h", cards.caption)
        big = {"type": "stat", "label": "Kills", "value": {"text": filling(cards.figure, half), "unit": "/h"}}
        even = {"type": "stat", "label": "Kills", "value": {"text": filling(cards.figure, half * 0.7), "unit": "/h"}}
        tables = [(["", ""], [name, "5"]), (["", ""], ["5", name]), (["", title], ["5", "x"]), ([title, ""], ["x", "5"]),
                  ([""] * 12, [small] * 12)]
        for tone in look.TONES:
            toned = {"tone": tone}
            cases = [[{**even, **toned}, even], [even, {**even, **toned}], [{**big, **toned}, {**big, **toned}],
                     [{"type": "progress", "label": "Potions and everything else that is left " * 3, "fraction": 0.4, "text": "40%", **toned}],
                     *([{"type": "table", "columns": titles, "rows": [{"cells": cells, **toned, **more}]}]
                       for titles, cells in tables for more in ({}, {"id": "r"}))]
            for number, parts in enumerate(cases):
                made = make_card("one", "One", [read_part(p) for p in check_panel(parts)], cards, click)
                room = made.width - 2 * sizes.card_side
                found = [s for line in made.lines for s in flat(line.draw(0, 0, room, 30)[0]) if isinstance(s, Text)]
                assert any(s.text.startswith(look.tone(tone).mark or "") for s in found), (text_size, tone, number)
                if number < 2:  # the card has room to grow for the mark, so nothing is cut
                    assert [s.text for s in found].count("/h") == 2 and not any("…" in s.text for s in found), (text_size, tone, number)
                if 4 <= number < 12:  # the long text gives way to the mark, never the short one beside it
                    assert {s.text for s in found} & {"5", f"{look.tone(tone).mark} 5"}, (text_size, tone, number)
                for line in made.lines:
                    by_line = {}
                    for s in flat(line.draw(0, 0, room, 30)[0]):
                        if isinstance(s, Text):
                            by_line.setdefault((s.y, s.line), []).append((s.x, s.x + measure(s.text, s.size, face=s.face, weight=s.weight), s.text))
                    for beside in by_line.values():
                        ends = [x for x, _, _ in sorted(beside)][1:] + [room]
                        assert all(right <= end + 1e-6 for (_, right, _), end in zip(sorted(beside), ends)), (text_size, tone, number, beside, room)


def toned_whole_parts_stay_in_their_card(measure):
    """Whole parts' tones, criterion 9: at text sizes 0.6 to 2.5, with short and long titles, labels, values and column titles, every
    text of a toned part ends before the next one and inside the card, and the sign is drawn whole."""
    one = [{"cells": ["x", "5"]}]
    parts = [{"type": "pairs", "pairs": [{"label": label, "value": value}]} for label in ("Map", LONG) for value in ("5", LONG, cell_button("Reset"))]
    for title in ("Potions", LONG):
        parts += [{"type": "section", "title": title, "parts": []}, {"type": "table", "title": title, "columns": ["A", "B"], "rows": one},
                  {"type": "table", "columns": [title, "B"], "rows": one}, {"type": "table", "columns": ["A", title], "rows": one},
                  {"type": "table", "columns": [title] * 12, "rows": [{"cells": ["words"] * 12, "tone": "bad"}]}]
    parts += [{"type": "table", "columns": ["", ""], "rows": one}, {"type": "chart", "series": []}]
    for text_size in (0.6, 1, 1.5, 2.5):
        sizes = Sizes(1, text_size)
        for tone in TONED:
            for part in parts:
                made = make_card("one", "", [read_part({**part, "tone": tone})], Cards(sizes, measure, 1_000_000), click)
                room = made.width - 2 * sizes.card_side
                lines = [line.draw(0, 0, room, 30)[0] for line in made.lines]
                assert texts(lines[0])[0] == SIGNS[tone], (text_size, tone, part)
                for shapes in lines:
                    ends = 0.0
                    for s in shapes:
                        wide = s.width if isinstance(s, Button) else measure(s.text, s.size, face=s.face, weight=s.weight) if s.text else 0
                        assert ends - 1e-6 <= s.x and s.x + wide <= room + 1e-6, (text_size, tone, part, s, ends, room)
                        ends = s.x + wide


def table_lines(measure, sizes, columns, rows, budget=30):
    """A table read as a plugin's is, laid out in a card of its own: the room inside the card, and each line's shapes drawn from
    x = 0 with `budget` buttons left for each line."""
    part = read_part({"type": "table", "columns": columns, "rows": rows})
    made = make_card("one", "", [part], Cards(sizes, measure, 1_000_000), click)
    room = made.width - 2 * sizes.card_side
    return room, [line.draw(0, 0, room, budget)[0] for line in made.lines]


def cell_button(text, id="b"):
    return {"button": {"text": text, "id": id}}


LONG = "a very long name that goes on and on and on and on and on and on and on for ever"


def tables_stay_in_their_card(measure):
    """Many made-up tables at text sizes 0.6 to 2.5: every text and button is inside the card and ends before the next one starts,
    and no cell with something to say is left empty."""
    values = ["", "5", "Steel Ore", LONG, "m" * 90, {"price": 1300}, {"text": "own", "tone": "good"}, {"text": "sold out", "chip": True},
              {"text": LONG, "chip": True, "tone": "bad"}, cell_button("x"), cell_button("Reset"), cell_button("w" * 40)]
    pick = random.Random(5)
    for number in range(600):
        sizes = Sizes(pick.choice((1, 2)), pick.choice((0.6, 1, 1.5, 2.5)))
        count = pick.choice((1, 2, 3, 4, 6, 9, 12))
        columns = [pick.choice(("", "", "Item", LONG)) for _ in range(count)]
        table = [{"cells": [pick.choice(values) for _ in range(pick.choice((count, count, pick.randint(0, count))))],
                  "tone": pick.choice(("neutral", *look.TONES)), **pick.choice(({}, {"id": "r"}))} for _ in range(3)]
        room, lines = table_lines(measure, sizes, columns, table, budget=pick.choice((30, 30, 0)))
        for shapes in lines:
            if len(shapes) == 1 and isinstance(shapes[0], Button) and shapes[0].action() == "r":
                shapes = shapes[0].drawn  # a clickable row
            ends = 0.0
            for s in shapes:
                if isinstance(s, RoundedBox):  # a chip's: its text comes next, inside it
                    assert ends - 1e-6 <= s.x and s.x + s.width <= room + 1e-6, (number, s, room)
                    continue
                if isinstance(s, Button):
                    left, right = s.x, s.x + s.width
                    inner, = (t for t in s.drawn if isinstance(t, Text))
                    assert left - 1e-6 <= inner.x and \
                        inner.x + measure(inner.text, inner.size, face=inner.face, weight=inner.weight) <= right + 1e-6, (number, s)
                else:
                    left, right = s.x, s.x + (measure(s.text, s.size, face=s.face, weight=s.weight) if s.text else 0)
                assert ends - 1e-6 <= left and right <= room + 1e-6, (number, ends, s, room)
                ends = right
        drawn_rows = lines[-3:]
        for row, shapes in zip(table, drawn_rows):
            said = [c for c in row["cells"] if c != ""]
            assert len([t for t in texts(shapes) if t]) >= len(said), (number, row)


def test_a_table_wider_than_its_card_cuts_its_widest_columns_and_keeps_every_column_inside():
    room, lines = table_lines(measure, Sizes(1, 1), ["Item", "Seller", "Price"], [{"cells": [LONG, LONG, "5"]}])
    titles, (item, seller, price) = lines
    assert room == pytest.approx(340) and [t.text for t in titles] == ["Item", "Seller", "Price"]
    assert item.text == seller.text and item.text.endswith("…") and LONG.startswith(item.text[:-1])  # as wide as each other
    assert price.text == "5" and [t.x for t in titles] == [item.x, seller.x, price.x]


def test_a_table_of_twelve_wide_columns_shows_the_start_of_each():
    _, (titles, row) = table_lines(measure, Sizes(1, 1), [LONG] * 12, [{"cells": ["words"] * 12}])
    assert len(titles) == len(row) == 12 and all(t.text.endswith("…") for t in [*titles, *row])
    assert row[-1].x < 340 and {t.text for t in row} == {"w…"}


@pytest.mark.parametrize("text_size", [0.6, 1, 1.5, 2.5])
@pytest.mark.parametrize("cells", [["Ore", cell_button("Reset")], [LONG, cell_button("Reset"), LONG], [cell_button("Reset"), cell_button("x"), LONG],
                                   [*[LONG] * 5, cell_button("Reset")]])
@pytest.mark.parametrize("tone", ["neutral", "bad"])
def test_a_button_in_a_table_s_cell_is_drawn_whole_and_the_texts_beside_it_give_up_the_room(cells, tone, text_size):
    sizes = Sizes(1, text_size)
    _, lines = table_lines(measure, sizes, [""] * len(cells), [{"cells": cells, "tone": tone}])
    buttons = [s for s in lines[0] if isinstance(s, Button)]
    assert [b.text for b in buttons] == [c["button"]["text"] for c in cells if isinstance(c, dict)]
    for button in buttons:
        assert button.width >= max(measure(button.text, button.size, face=button.face, weight=button.weight) + sizes.chip_pad, sizes.hit) - 1e-6


@pytest.mark.parametrize("text_size", [0.6, 1, 1.5, 2.5])
@pytest.mark.parametrize("budget", [30, 1])
def test_buttons_in_neighbouring_table_rows_do_not_overlap(text_size, budget):
    """A button is at least as high as the least size to click, which can be more than a line of text."""
    sizes = Sizes(1, text_size)
    table = {"type": "table", "columns": ["", ""], "rows": [{"cells": ["Ore", cell_button("Reset")]}] * 3 + [{"cells": ["Ore", "5"]}]}
    y, ends = 0.0, 0.0
    lines = card([table, {"type": "row", "pieces": [{"button": "Go", "id": "go"}]}], sizes).lines
    for line in lines:
        for button in (s for s in line.draw(0, y, 340, budget)[0] if isinstance(s, Button)):
            assert button.y >= ends - 1e-6 and button.y >= y - 1e-6
            ends = button.y + button.height
            assert ends <= y + line.height + 1e-6
        y += line.height
    assert lines[3].height == sizes.font("body").line  # a row with no button is as high as before


def row_line(pieces, sizes, measure=measure):
    """A row, read as a plugin's, in a card of its own: the room inside the card, and its shapes drawn from x = 0."""
    made = make_card("one", "", [read_part({"type": "row", "pieces": pieces})], Cards(sizes, measure, 1_000_000), click)
    room = made.width - 2 * sizes.card_side
    return room, made.lines[0].draw(0, 0, room, 30)[0]


def ends_of(shape, measure=measure):
    return shape.x, shape.x + (shape.width if isinstance(shape, Button) else measure(shape.text, shape.size, face=shape.face, weight=shape.weight))


def rows_stay_in_their_card(measure):
    """Many made-up rows at text sizes 0.6 to 2.5: every piece is inside the card and ends before the next one starts, a button that is
    drawn is never narrower than the least size to click, and pieces are missing only where a "…" says so."""
    pick = random.Random(7)
    for number in range(600):
        sizes = Sizes(pick.choice((1, 2)), pick.choice((0.6, 1, 1.5, 2.5)))
        some = [{"text": "5"}, {"text": "Steel Ore"}, {"text": LONG}, {"button": "x", "id": "b"}, {"button": "Reset", "id": "b"}, {"button": "w" * 40, "id": "b"}]
        pieces = [pick.choice(some) for _ in range(pick.choice((1, 2, 3, 5, 9, 30)))]
        room, shapes = row_line(pieces, sizes, measure)
        ends = 0.0
        for shape in shapes:
            left, right = ends_of(shape, measure)
            assert ends - 1e-6 <= left and right <= room + 1e-6, (number, shape, room)
            assert not isinstance(shape, Button) or shape.width >= sizes.hit - 1e-6
            ends = right
        said = [s.text for s in shapes]
        assert len(said) == len(pieces) or any(text.endswith("…") for text in said), number
        given, left = [p["button"] for p in pieces if "button" in p], [s.text for s in shapes if isinstance(s, Button)]
        body, gap = sizes.font("body"), sizes.column_gap / 2
        wide = lambda text: measure(text, body.size, face=body.face, weight=body.weight)  # noqa: E731
        whole = sum(max(wide(p["button"]) + sizes.chip_pad, sizes.hit) if "button" in p else wide(p["text"]) for p in pieces) + gap * (len(pieces) - 1)
        if whole <= room + 1e-9:  # a card is as wide as its widest row, so a row that fits often fits exactly
            assert said == [p.get("button", p.get("text")) for p in pieces], number
        needed = sum(max(wide(text) + sizes.chip_pad, sizes.hit) + gap for text in given) + (wide("…") if len(given) < len(pieces) else -gap)
        if needed <= room:  # the buttons, and one "…" for the texts
            assert left == given, number
        else:  # they are left out only at the end, where the sign is, and only the first is ever cut
            assert left[1:] == given[1:len(left)] and (len(left) == len(given) or said[-1].endswith("…")), number
        signs = [isinstance(s, Text) and s.text.endswith("…") for s in shapes]
        assert not any(a and b for a, b in zip(signs, signs[1:])), number


def test_a_row_wider_than_its_card_keeps_every_piece_inside_and_its_buttons_whole():
    text, reset = row_line([{"text": LONG}, {"button": "Reset", "id": "r"}], Sizes(1, 1))[1]
    assert text.text.endswith("…") and LONG.startswith(text.text[:-1]) and (reset.text, reset.action()) == ("Reset", "r")
    only, = row_line([{"text": LONG}, {"text": "5"}], Sizes(1, 1))[1]  # its "…" stands for what comes after it, as in a line of text
    assert only.text.endswith("…") and LONG.startswith(only.text[:-1])


def test_a_row_with_too_many_pieces_shows_the_first_ones_and_one_sign_for_the_rest():
    _, shapes = row_line([{"text": f"word{number:02}"} for number in range(20)], Sizes(1, 1))
    assert [s.text for s in shapes] == ["word00", "word01", "word02", "word03", "word04", "word05", "word…"]
    _, shapes = row_line([{"button": f"b{number:02}", "id": "b"} for number in range(20)], Sizes(1, 1))
    assert [s.text for s in shapes] == ["b00", "b01", "b02", "b03", "b04", "b05", "b06", "…"]
    assert all(isinstance(s, Button) for s in shapes[:-1]) and isinstance(shapes[-1], Text)


def letters(kind, count):
    return {"button": "b" * count, "id": "b"} if kind == "b" else {"text": "t" * count}


@pytest.mark.parametrize("given, said", [
    ("b12 t18 b12 b12 t20", ["b" * 12, "t…", "b" * 12, "b" * 12]),  # one "…" is enough for both texts
    ("t60 b42", ["t…", "b" * 42]),  # nearly as wide as the card, and still whole beside a text
    ("t4 b24 t24 b24", ["tttt", "b" * 24, "t" * 12 + "…"]),  # the text's own "…" also stands for the button after it
    ("t47 t0", ["t" * 47]),  # an empty text asks for no gap
    ("t4 b60 b5", ["…", "b" * 40 + "…", "…"]),  # a first button wider than the card is cut, not left out
])
def test_what_a_row_too_wide_for_its_card_shows(given, said):
    """Letters 7.2 wide, a room of 340, 16 for a button's sides and 6 between two pieces."""
    room, shapes = row_line([letters(one[0], int(one[1:])) for one in given.split()], Sizes(1, 1))
    assert room == pytest.approx(340) and [s.text for s in shapes if s.text] == said


def test_a_whole_text_that_ends_in_three_dots_does_not_stand_for_a_button_left_out():
    _, shapes = row_line([{"button": "Reset", "id": "r"}, {"text": "Loading…"}, {"button": "w" * 40, "id": "b"}], Sizes(1, 1))
    assert [s.text for s in shapes] == ["Reset", "Loading…", "…"]


@pytest.mark.parametrize("columns", [8, 10])
def test_a_short_button_in_a_narrow_column_keeps_its_letter(columns):
    """It is as wide as the least size to click, or as its column: more than its letter and its sides need."""
    _, lines = table_lines(measure, Sizes(1, 0.6), [""] * columns, [{"cells": [cell_button("x")] * columns}])
    assert [s.text for s in lines[0]] == ["x"] * columns


def test_a_row_whose_last_text_is_cut_is_drawn_as_it_was():
    first, last = row_line([{"text": "Steel Ore"}, {"text": LONG}], Sizes(1, 1))[1]
    assert first.text == "Steel Ore" and last.x == pytest.approx(9 * 7.2 + Sizes(1, 1).column_gap / 2)
    assert last.text == layout.cut(measure, LONG, Sizes(1, 1).font("body"), 340 - last.x)


@pytest.mark.parametrize("text_size", [0.6, 1, 1.5, 2.5])
@pytest.mark.parametrize("label", ["Map", LONG])
@pytest.mark.parametrize("value", [LONG, cell_button("w" * 40), {"text": LONG, "chip": True}], ids=["text", "button", "chip"])
def test_a_value_wider_than_the_card_leaves_room_for_its_label_s_sign(label, value, text_size):
    """In pairs with no tone, as in toned ones."""
    sizes = Sizes(1, text_size)
    made = card([{"type": "pairs", "pairs": [{"label": label, "value": value}]}], sizes)
    room = made.width - 2 * sizes.card_side
    first, *rest = made.lines[0].draw(0, 0, room, 30)[0]
    assert first.text and ends_of(first)[1] <= rest[0].x + 1e-6
    assert all(s.x + (measure(s.text, s.size, face=s.face, weight=s.weight) if isinstance(s, Text) else s.width) <= room + 1e-6 for s in rest)


def test_a_clickable_row_s_button_is_plain_text_and_asks_for_no_more_room_than_its_text():
    _, lines = table_lines(measure, Sizes(1, 1), ["", ""], [{"cells": [cell_button("Reset"), "5"], "id": "r"}])
    (row,), body = lines[0], Sizes(1, 1).font("body")
    assert row.action() == "r" and [t.text for t in row.drawn] == ["Reset", "5"]
    assert row.drawn[1].x == pytest.approx(5 * 0.6 * body.size + Sizes(1, 1).column_gap)


def test_buttons_are_never_narrower_than_their_text_and_at_least_20_by_20():
    """Criteria 6 and 13, with the fake measure."""
    widths_hold(measure)
    toned_parts_keep_their_columns(measure)
    tables_stay_in_their_card(measure)
    toned_whole_parts_stay_in_their_card(measure)
    rows_stay_in_their_card(measure)


@pytest.mark.skipif(sys.platform != "darwin", reason="the Mac canvas's measure needs AppKit")
def test_the_widths_hold_with_the_mac_canvas_s_measure():
    """Criterion 6 with AppKit's own widths."""
    from leafpeek.platform.mac.overlay import measure as appkit
    widths_hold(lambda text, size, *, face, weight: appkit(text, face, weight, size))
    toned_parts_keep_their_columns(lambda text, size, *, face, weight: appkit(text, face, weight, size))
    tables_stay_in_their_card(lambda text, size, *, face, weight: appkit(text, face, weight, size))
    toned_whole_parts_stay_in_their_card(lambda text, size, *, face, weight: appkit(text, face, weight, size))
    rows_stay_in_their_card(lambda text, size, *, face, weight: appkit(text, face, weight, size))


@pytest.fixture
def real_windows_canvas():
    """The Windows canvas with real GDI, for its measure; closed after the test."""
    from leafpeek.platform.win.overlay import WinCanvas
    canvas = WinCanvas()
    yield canvas
    canvas.close()


@pytest.mark.skipif(sys.platform != "win32", reason="the Windows canvas's real measure needs GDI")
def test_the_widths_hold_with_the_windows_canvas_s_real_measure(real_windows_canvas):
    """Criterion 6 with real GDI's widths (the twin of the Mac's test above)."""
    widths_hold(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, 1.0))
    toned_parts_keep_their_columns(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, 1.0))
    tables_stay_in_their_card(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, 1.0))
    toned_whole_parts_stay_in_their_card(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, 1.0))
    rows_stay_in_their_card(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, 1.0))


def test_the_widths_hold_with_the_windows_canvas_s_measure_on_fake_gdi(made):
    """Criterion 6 with the Windows canvas's measure, on the fake GDI of tests/test_win_overlay_logic.py (real GDI waits for the
    owner's Windows check)."""
    widths_hold(lambda text, size, *, face, weight: made.measure(text, size, face, weight, 1.0))
    toned_parts_keep_their_columns(lambda text, size, *, face, weight: made.measure(text, size, face, weight, 1.0))
    tables_stay_in_their_card(lambda text, size, *, face, weight: made.measure(text, size, face, weight, 1.0))
    toned_whole_parts_stay_in_their_card(lambda text, size, *, face, weight: made.measure(text, size, face, weight, 1.0))
    rows_stay_in_their_card(lambda text, size, *, face, weight: made.measure(text, size, face, weight, 1.0))


def test_a_card_is_one_surface():
    """Criterion 4's logic: exactly one RoundedBox with the surface corners, and no backed text."""
    shapes, _ = drawn(card(rows(5)))
    surfaces = [s for s in shapes if isinstance(s, RoundedBox) and (s.large, s.small) == (10, 2)]
    assert len(surfaces) == 1 and surfaces[0].fill == look.colour("glass").hex and surfaces[0].border == look.colour("bark").hex
    assert not any(s.backed for s in flat(shapes) if isinstance(s, Text))


# ------------------------------------------------------------------------------------------------------------------ notices


def test_notices_are_ordered_three_shown_and_the_rest_counted():
    """Criterion 7's logic: bad, warning, info; three shown and "2 more in Settings"; each with its stripe and mark."""
    sizes = Sizes(1, 1)
    notices = [Notice("info one", "info"), Notice("warning one", "warning"), Notice("a plugin failed", "bad"),
               Notice("info two", "info", left=9.2), Notice("warning two", "warning")]
    block = notice_block(notices, sizes, measure)
    assert [n.text for n, _ in block.notices] == ["a plugin failed", "warning one", "warning two"] and block.more == 2
    opened = []
    shapes = notice_shapes(block, sizes, measure, 100, 40, lambda: opened.append(True))
    found = texts(shapes)
    assert found[:2] == ["✕", "a plugin failed"] and "!" in found and "i" not in found
    more = next(s for s in shapes if isinstance(s, Button))
    assert more.text == "2 more in Settings"
    more.press()
    assert opened == [True]
    stripes = [s for s in shapes if isinstance(s, RoundedBox) and s.width == sizes.stripe]
    assert [s.fill for s in stripes] == [look.tone(t).colour.hex for t in ("bad", "warning", "warning")]
    own = notice_shapes(notice_block([Notice("opened", "info", left=9.2)], sizes, measure), sizes, measure, 0, 0, lambda: None)
    assert texts(own) == ["i", "opened", "10 s"]
    host_info = notice_shapes(notice_block([Notice("next start", "info")], sizes, measure), sizes, measure, 0, 0, lambda: None)
    assert texts(host_info) == ["i", "next start"]


def test_a_long_notice_wraps_to_three_lines_at_word_breaks():
    sizes = Sizes(1, 1)
    block = notice_block([Notice(" ".join(["word"] * 200), "warning")], sizes, measure)
    lines = block.notices[0][1]
    assert len(lines) == 3 and lines[-1].endswith("…") and all(not line.startswith(" ") for line in lines)
    assert block.width <= sizes.notice_most


# --------------------------------------------------------------------------------------------------------------------- dock


def test_the_dock_s_chips_have_their_dots():
    sizes = Sizes(1, 1)
    items = [DockItem("grip"), DockItem("chip", "Bad", dot="bad"), DockItem("chip", "Off", dot="off"),
             DockItem("chip", "Folded", dot="folded"), DockItem("chip", "On", dot="on")]
    shapes = dock_shapes(items, sizes, measure, 0, 0)
    dots = {b.text: next(s for s in b.drawn if isinstance(s, Dot)) for b in shapes if isinstance(b, Button) and b.text}
    assert dots["Bad"].fill == look.tone("bad").colour.hex and dots["On"].fill == look.tone("good").colour.hex
    assert dots["Off"].fill is None and dots["Off"].ring == look.colour("moss").hex
    assert dots["Folded"].fill == look.colour("lichen").hex
    assert dock_size(items, sizes, measure)[1] == sizes.item + 2 * sizes.dock_pad


def test_a_label_is_no_larger_than_the_picture():
    def size(given, picture):
        label = {"shape": "label", "x": 0, "y": 0, "text": "+5", "tone": "good", "size": given}
        return next(s.size for s in game_shapes([label], Sizes(1, 1), picture, measure) if isinstance(s, Text))

    assert size(40, (1366, 768)) == 40 and size(1e9, (1366, 768)) == 768
    assert size(40, None) == 40 and size(1e9, None) < 1000  # before the first picture


def test_a_chip_s_title_is_its_short_title_or_its_title_cut():
    sizes = Sizes(1, 1)
    assert layout.chip_label(sizes, measure, "Tracker", "Progression Tracker") == "Tracker"
    cut = layout.chip_label(sizes, measure, None, "Progression Tracker")
    assert cut.endswith("…") and measure(cut, sizes.font("label").size, face="system", weight=600) <= sizes.chip_title


# ------------------------------------------------------------------------------------------------------------------ placement


def _box(name, height, width=200, units=5, dragged=None):
    return CardBox(name, width, lambda cap: height, units, dragged=dragged)


def _band(top):
    return KeepOut(Rect(0, top, PICTURE[0], PICTURE[1] - top), "status_bar")


def test_the_dock_sits_beside_the_minimap_or_at_182_and_moves_past_what_it_meets():
    """Criterion 8: x is minimap_right + 10 u when given, else 182 u; it moves right past a keep-out."""
    sizes = Sizes(1, 1)
    assert Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, 172, None, [], None, 0).dock.rect.x == 182
    assert Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, None, None, [], None, 0).dock.rect.x == 182
    assert Layout().place(PICTURE, [_band(713)], Sizes(2, 1), (300, 52), None, 400, None, [], None, 0).dock.rect.x == 420
    met = [_band(713), KeepOut(Rect(250, 0, 100, 50), "shop")]
    placed = Layout().place(PICTURE, met, sizes, (300, 26), None, 172, None, [], None, 0).dock
    assert placed.rect.x == 354 and not placed.dimmed
    full = [_band(713), KeepOut(Rect(250, 0, 1200, 50), "shop")]
    placed = Layout().place(PICTURE, full, sizes, (300, 26), None, 172, None, [], None, 0).dock
    assert placed.rect.x == 182 and placed.dimmed


def test_cards_avoid_the_keep_out_areas_and_one_another_and_start_new_columns():
    sizes = Sizes(1, 1)
    keep = [_band(713), KeepOut(Rect(0, 200, 300, 100), "inventory")]
    cards = [_box("a", 100), _box("b", 100), _box("c", 200)]
    placed = Layout().place(PICTURE, keep, sizes, (300, 26), None, 172, None, cards, None, 0)
    a, b, c = (placed.cards[n].rect for n in "abc")
    # c does not fit below b above the column's end (563), so it starts the next column, below the inventory it meets there
    assert a == Rect(8, 308, 200, 100) and b.y == a.bottom + 8 and c == Rect(8 + 200 + 8, 308, 200, 200)
    assert not any(r.meets(k.rect) for r in (a, b, c) for k in keep)


def test_notices_go_under_the_dock_and_keep_clear_of_the_settings_window():
    sizes = Sizes(1, 1)
    placed = Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, 172, (250, 60), [], None, 0)
    assert placed.notices.rect == Rect(182, 6 + 26 + 4, 250, 60)
    window = Rect(182, 30, 300, 400)
    placed = Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, 172, (250, 60), [], window, 0)
    assert not placed.notices.rect.meets(window) and not placed.notices.dimmed
    everywhere = Rect(0, 30, PICTURE[0], 700)
    placed = Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, 172, (250, 60), [], everywhere, 0)
    assert placed.notices.rect == Rect(182, 36, 250, 60) and placed.notices.dimmed


def test_dragged_items_stay_where_they_were_put_and_are_dimmed_over_a_keep_out():
    sizes = Sizes(1, 1)
    keep = [_band(713), KeepOut(Rect(0, 0, 100, 100), "descriptions", dims=True)]
    placed = Layout().place(PICTURE, keep, sizes, (300, 26), None, 172, None,
                            [_box("a", 100, dragged=(500, 700)), _box("b", 100, dragged=(2000, 300)), _box("c", 50)], None, 0)
    assert placed.cards["a"].rect.y == 668 and placed.cards["a"].dimmed  # moved inside the picture, over the band
    assert placed.cards["b"].rect.x == PICTURE[0] - 200 and not placed.cards["b"].dimmed
    met = Layout().place(PICTURE, [_band(713), KeepOut(Rect(0, 140, 100, 100), "descriptions", dims=True)], sizes, (300, 26), None, 172,
                         None, [_box("c", 50)], None, 0).cards["c"]
    assert met.rect.x == 8 and met.rect.y == 142 and met.dimmed  # the description dims a card, never moves it


def _below(bottom, scale=1, cards=None, minimap_right=172, held_right=None, **more):
    """The cards, the dock and the notices with a minimap at the top left, `minimap_right` wide, that ends at `bottom`, both in
    interface pixels. `held_right` is the width still held of a wider one."""
    sizes, picture = Sizes(scale, 1), (PICTURE[0] * scale, PICTURE[1] * scale)
    minimap = Rect(0, 0, (held_right or minimap_right) * scale, bottom * scale)
    keep = keep_out({}, sizes, picture, {"minimap": [Rect(0, 0, 560 * scale, 66 * scale)]}, minimap_right * scale, minimap)
    cards = [_box("a", 100 * scale, 200 * scale)] if cards is None else cards
    given = {"dock_dragged": None, "notices": None, **more}
    return Layout().place(picture, keep, sizes, (300 * scale, 26 * scale), given["dock_dragged"], minimap_right * scale, given["notices"],
                          cards, None, 0)


@pytest.mark.parametrize("scale", [1, 2])
@pytest.mark.parametrize("bottom, top", [(20, 142), (130, 142), (142, 154), (226, 238)])
def test_the_first_column_starts_12_below_a_minimap_that_reaches_it(bottom, top, scale):
    placed = _below(bottom, scale).cards["a"]
    assert (placed.rect.x, placed.rect.y) == (8 * scale, top * scale) and not placed.dimmed


def test_a_second_column_starts_below_the_minimap_only_when_it_crosses_it():
    cards = [_box("a", 300), _box("b", 300)]  # b does not fit below a
    beside = _below(226, cards=cards).cards["b"].rect  # its column begins at 216
    under = _below(226, cards=cards, minimap_right=260).cards["b"].rect
    assert (beside.x, beside.y) == (216, 142) and (under.x, under.y) == (216, 238)


def test_a_card_dragged_onto_the_map_s_picture_is_not_dimmed_but_one_over_the_title_is():
    placed = _below(226, cards=[_box("picture", 100, dragged=(20, 80)), _box("title", 100, dragged=(20, 40))]).cards
    assert placed["picture"].rect == Rect(20, 80, 200, 100) and not placed["picture"].dimmed and placed["title"].dimmed


def test_the_dock_stays_beside_the_minimap_s_edge_now_while_a_wider_one_is_held():
    """The cards keep clear of the wider one for a minute; the dock and the notices follow the edge at once, as they always did."""
    placed = _below(226, held_right=400, notices=(250, 60))
    assert placed.dock.rect.x == 182 and not placed.dock.dimmed and placed.notices.rect == Rect(182, 36, 250, 60)
    under = _below(226, notices=(250, 60), dock_dragged=(0, 90)).notices.rect  # they follow the dragged dock, but never over the minimap
    assert not under.meets(Rect(0, 0, 172, 226))


def clear_of_everything(placed, keep):
    """Every card drawn at full strength meets no keep-out area that moves things, and no other item."""
    items = [placed.dock.rect, *([placed.notices.rect] if placed.notices else []), *(p.rect for p in placed.cards.values())]
    for name, card_placed in placed.cards.items():
        if card_placed.dimmed:
            continue
        rect = card_placed.rect
        assert not [k for k in keep if not k.dims and rect.meets(k.rect)], (name, rect)
        assert not [other for other in items if other is not rect and rect.meets(other)], (name, rect)


def test_a_wide_card_never_takes_a_column_too_narrow_for_it_at_the_picture_s_right_edge():
    """Review finding 1: columns 360, 300 and 180 wide in a 1024 x 768 picture, then a 360-wide card. The third column starts at
    684, so the card would pass the picture's right edge there and be slid left onto the second column. It must not be placed
    there at full strength."""
    sizes = Sizes(1, 1)
    keep = [_band(713)]
    cards = [_box("a", 400, 360), _box("b", 400, 300), _box("c", 100, 180), _box("d", 300, 360)]
    placed = Layout().place((1024, 768), keep, sizes, (300, 26), None, 172, None, cards, None, 0)
    assert [placed.cards[n].rect.x for n in "abc"] == [8, 376, 684]
    d = placed.cards["d"]
    assert d.rect.right <= 1024 and d.folded and not d.dimmed  # no free place open: folded to its title bar, which finds one
    clear_of_everything(placed, keep)
    # the forced column hold and a column kept from an earlier picture are refused the same way
    room = Layout()
    assert room._fit(layout._Column(684), _box("d", 100, 360), 360, sizes, [keep[0].rect], lambda column, w: 713, (1024, 768), 0) is None


def test_a_card_pushed_by_a_neighbour_changes_column_at_most_once_in_three_seconds():
    """Criterion 2: a card whose content grows and shrinks every view, pushing the next card between columns, does not move it
    back and forth. The column hold makes a card wait until 3 s after its last move before it goes back to an earlier column,
    but lets it move on at once when it no longer fits; here the neighbour's held height stays tall after the first move, so
    the card never fits back and moves at most once in 3 s."""
    sizes = Sizes(1, 1)
    keep = [_band(713)]  # the column runs from 142 to 713 - 150 = 563
    room = Layout()
    moves, last = [], None
    for step in range(60):  # 6 seconds at 10 views a second
        now = step * 0.1
        tall = 300 if step % 2 else 100
        placed = room.place(PICTURE, keep, sizes, (300, 26), None, 172, None,
                            [CardBox("a", 200, lambda cap, t=tall: t, 5), _box("b", 200)], None, now)
        x = placed.cards["b"].rect.x
        if last is not None and x != last:
            moves.append(now)
        last = x
    assert len(moves) <= 3 and all(later - earlier >= 3 - 1e-9 for earlier, later in zip(moves, moves[1:]))


def test_a_card_held_in_its_column_moves_back_after_three_seconds_and_away_again_at_once_when_it_no_longer_fits():
    """Review finding 4: the neighbour shrinks for more than 3 seconds, then grows. The card goes back only once it has fitted in
    the first column for 3 s (after the neighbour's held height has itself shrunk, 3 s after it did); taking the natural
    column at once would move it back at 4.0 instead. When the neighbour grows again at 8 s, the card no longer fits in the
    first column before its end, so it moves away at once (the mid-column line cap item's code review round 1: the column hold
    never keeps a card past its column's end; it used to keep it there, past the end, until 10.0)."""
    sizes = Sizes(1, 1)
    keep = [_band(713)]  # the first column runs from 142 to 563
    room = Layout()
    moves, last = [], None
    for step in range(0, 121):  # 12 seconds at 10 views a second
        now = step / 10
        tall = 100 if 1.0 <= now < 8.0 else 300  # short from 1 s to 8 s
        placed = room.place(PICTURE, keep, sizes, (300, 26), None, 172, None,
                            [CardBox("a", 200, lambda cap, t=tall: t, 5), _box("b", 200)], None, now)
        b = placed.cards["b"]
        if last is not None and b.rect.x != last:
            moves.append((now, b.rect.x))
        last = b.rect.x
        assert not b.dimmed and (b.rect.x != 8 or b.rect.bottom <= 563), (now, b)
    assert moves == [(pytest.approx(7.0), 8), (pytest.approx(8.0), 216)], moves


def test_an_open_n_more_shows_the_lines_that_fit_below_where_the_card_is():
    """Review finding 3: a 40-row card at 1280 x 720. "N more" opens it where it was clicked, and its lines stop above the status
    bar's band; it never covers the band or the minimap's title."""
    from test_host import plugin
    screen, now = screen_for([plugin("Forty", [[(f"row {i:02}",)] for i in range(40)])], status_bar=689)
    screen.view.update(areas={"minimap": [0, 0, 560, 66]}, minimap_right=MINIMAP_RIGHT)
    window = (1280, 720)
    screen.now(picture=window)
    now[0] = 1.0
    shapes = screen.now(picture=window)
    closed = rect_of(card_surfaces(shapes)["Forty"])
    more = next(s for s in shapes if isinstance(s, Button) and s.text.endswith("more ▾"))
    more.press()
    now[0] = 1.1
    shapes = screen.now(picture=window)
    opened = rect_of(card_surfaces(shapes)["Forty"])
    words = [s.text for s in deep(shapes) if isinstance(s, Text)]
    assert (opened.x, opened.y) == (closed.x, closed.y) and opened.height > closed.height
    assert opened.bottom <= 689 - 24 and not overlaps(opened, Rect(0, 0, MINIMAP_RIGHT, 66).grown(4))
    assert "Fewer ▴" in words and "row 39" not in words  # the rest do not fit there
    assert faintness(shapes, "Forty") == {1}


NARROW = (300, 768)  # one column of 200 wide cards: the next would start at 216 and pass the picture's right edge


def _fourteen(name="b"):
    """A card of 14 lines, 30 + 20 per line shown: 110 tall at 4 lines, 310 at 14."""
    return CardBox(name, 200, lambda cap: 30 + 20 * cap, 14)


def _run(room, times, keep_at, cards_at=lambda now: [_fourteen()], name="b"):
    """Places the cards at each time, with the keep-out areas `keep_at(now)`, and gives each change of the card's state as (time,
    folded, dimmed, cap)."""
    changes, last = [], None
    for now in times:
        placed = room.place(NARROW, keep_at(now), Sizes(1, 1), (60, 26), None, None, None, cards_at(now), None, now).cards[name]
        state = (placed.folded, placed.dimmed, placed.cap)
        if state != last:
            changes.append((pytest.approx(now), *state))
            last = state
    return changes


def _tenths(until):
    return [step / 10 for step in range(int(until * 10) + 1)]


def test_a_card_whose_room_shrinks_at_the_column_s_end_gets_shorter_in_place():
    """Card "a" above card "b" grows from 60 to 250 at 1 s. "b" (14 lines, 310 tall) no longer fits at the height it had, but
    its 4 lines do, below "a" and before the column's end at 563: it shows the 6 lines that fit at once, drawn 150 tall (not
    its held 310, past the column's end), and stays open. Review round 2 of the layout item had it fold for 3 s first; the mid-
    column line cap item's code review round 1 made the column's end follow the same rule as the room above an area. Its held
    height is cut back to the room's end (163 from 400 to 563) until it shrinks to the 150 it needs, 3 s later (code review
    round 2)."""
    def cards(now):
        return [CardBox("a", 200, lambda cap, t=250 if now >= 1 else 60: t, 5), _fourteen()]

    changes = _run(Layout(), _tenths(6), lambda now: [_band(713)], cards)
    assert changes == [(0.0, False, False, 14), (1.0, False, False, 6)], changes
    room = Layout()
    drawn = {now: room.place(NARROW, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, cards(now), None, now).cards["b"].rect
             for now in _tenths(6)}
    assert drawn[0.5] == Rect(8, 210, 200, 310)
    assert {rect for now, rect in drawn.items() if 1 <= now < 4} == {Rect(8, 400, 200, 163)}, drawn  # its held 310 never drawn
    assert {rect for now, rect in drawn.items() if now >= 4} == {Rect(8, 400, 200, 150)}, drawn


def test_a_card_cut_back_at_the_column_s_end_keeps_a_steady_height_while_its_lines_change():
    """Code review round 2 of the mid-column line cap item: as above, but the lines of "b" are 20 or 26 tall on alternate
    pictures. Cut back to its height now, it was drawn 150 and 160 by turns for 3 s; cut back to the room's end, it stays 163
    until its held height shrinks at 4 s."""
    def cards(now):
        line = 26 if round(now * 10) % 2 else 20
        return [CardBox("a", 200, lambda cap, t=250 if now >= 1 else 60: t, 5),
                CardBox("b", 200, lambda cap, line=line: 30 + line * cap, 14)]

    room = Layout()
    drawn = {now: room.place(NARROW, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, cards(now), None, now).cards["b"].rect
             for now in _tenths(6)}
    assert {rect for now, rect in drawn.items() if 1 <= now < 4} == {Rect(8, 400, 200, 163)}, drawn
    assert all(rect.bottom <= 563 + 1e-6 for now, rect in drawn.items() if now >= 1), drawn


def test_an_open_n_more_card_keeps_its_held_height_past_the_column_s_end():
    """Code review round 2 of the mid-column line cap item: a card of 28 lines with "N more" open, alone in the column, shows
    its lines down to the band, past the column's end at 563. One of its lines wraps on every other picture. Its held height
    must not be cut back at the column's end, or it follows its height now on every picture: over 4 s it changes height once."""
    room, heights = Layout(), []
    for step in range(41):
        now = step / 10
        wrap = 16 if step % 2 else 0
        shut = lambda cap, wrap=wrap: 30 + 16 * min(cap, 28) + (wrap if cap >= 2 else 0) + (20 if cap < 28 else 0)
        shown = lambda cap, wrap=wrap: 30 + 16 * min(cap, 28) + (wrap if cap >= 2 else 0) + 20
        card = CardBox("c", 200, shut, 28, more_open=True, open_height=shown)
        placed = room.place(NARROW, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [card], None, now).cards["c"]
        assert placed.opened and placed.rect.bottom > 563, (now, placed)
        heights.append(placed.rect.height)
    assert sum(1 for earlier, later in zip(heights, heights[1:]) if later != earlier) <= 1, heights


def _blocked(*spans, bottom=480):
    """The band, and an area across the column from 142 down to `bottom` during each (start, end) span of time."""
    return lambda now: [_band(713), *[KeepOut(Rect(0, 142, NARROW[0], bottom - 142), "inventory") for start, end in spans
                                      if start <= now < end]]


def test_a_card_folded_for_room_unfolds_three_seconds_after_the_room_comes_back():
    """Below an area reaching to 480 the column (to 563) has no room for "b" at 4 lines (488 + 110), only for its title bar. The
    area goes at 2 s; "b" stays folded until 5 s, not unfolding at 2 s."""
    changes = _run(Layout(), _tenths(8), _blocked((1, 2)))
    assert changes == [(0.0, False, False, 14), (1.0, True, False, 14), (5.0, False, False, 14)], changes


def test_the_three_second_wait_starts_again_when_the_room_is_lost_during_it():
    """The area is back from 3.5 s to 4 s, while "b" waits to unfold: it unfolds 3 s after 4 s, not at 5 s."""
    changes = _run(Layout(), _tenths(10), _blocked((1, 2), (3.5, 4)))
    assert changes == [(0.0, False, False, 14), (1.0, True, False, 14), (7.0, False, False, 14)], changes


def test_a_card_whose_title_bar_has_no_place_is_folded_and_dimmed_and_waits_three_seconds_too():
    """An area down past the band leaves not even the title bar a free place: "b" is drawn folded and dimmed. The area goes at
    2 s: "b" is then drawn folded at full strength, and unfolds at 5 s."""
    changes = _run(Layout(), _tenths(8), _blocked((1, 2), bottom=760))
    assert changes == [(0.0, False, False, 14), (1.0, True, True, 14), (2.0, True, False, 14), (5.0, False, False, 14)], changes


def test_fewer_is_drawn_only_when_an_open_n_more_has_something_to_fold():
    """Review round 2, finding 3: "N more" opened on a card that then has no more lines than it shows closed is placed closed,
    with no "Fewer" button and no room taken for one. A card with more lines than its cap is opened."""
    sizes = Sizes(1, 1)
    short = CardBox("short", 200, lambda cap: 30 + 20 * min(cap, 5), 5, more_open=True, open_height=lambda cap: 30 + 20 * min(cap, 5) + 20)
    long = CardBox("long", 200, lambda cap: 30 + 20 * min(cap, 20), 20, more_open=True, open_height=lambda cap: 30 + 20 * min(cap, 20) + 20)
    placed = Layout().place(PICTURE, [_band(713)], sizes, (300, 26), None, 172, None, [short, long], None, 0).cards
    assert not placed["short"].opened and placed["short"].rect.height == 130 and placed["short"].cap == 5
    assert placed["long"].opened and placed["long"].cap > 14


def _rows_card(name, units, **more):
    """A card of `units` lines, 30 + 20 per line shown, with 20 more for its "N more" button when lines are hidden; open, its
    "Fewer" button takes those 20."""
    return CardBox(name, 200, lambda cap: 30 + 20 * min(cap, units) + (20 if units > cap else 0), units,
                   open_height=lambda cap: 30 + 20 * min(cap, units) + 20, **more)


def test_an_open_n_more_keeps_its_height_while_its_lines_go_back_and_forth_across_its_cap():
    """Review round 3, finding 1: "N more" open on a card whose rows go 12, 16, 12, 16 with each picture. At 16 it is drawn open
    (370 tall); at 12 it shows all its rows closed. Its height is held at 370, not 370, 270, 370... with each picture, and drops
    to 270 only once it has stayed at 12 rows for 3 s."""
    room = Layout()

    def height(now, units):
        placed = room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None,
                            [_rows_card("b", units, more_open=True)], None, now).cards["b"]
        return placed.rect.height, placed.opened

    seen = [height(step / 10, 16 if step % 2 else 12) for step in range(1, 40)]
    assert seen[0] == (370, True) and {h for h, _ in seen} == {370}, seen
    assert {opened for _, opened in seen} == {True, False}  # "Fewer" only while there is something to fold
    assert height(4.0, 12) == (370, False) and height(6.9, 12) == (370, False) and height(7.0, 12) == (270, False)


def test_a_held_open_height_never_carries_a_card_closed_again_onto_what_lies_below():
    """Review round 3, finding 1: the held height is cut whenever it would reach onto an area below, not only while the card is
    drawn open. "N more" open at 16 rows (370 tall); its rows drop to 12 (270 tall) as an area appears from 422. The column-hold
    item: it is cut back to 8 u above the area (272), as at the column's end, rather than to its height now, so that its drawn
    height does not follow its lines while its held height lasts."""
    room, sizes = Layout(), Sizes(1, 1)
    room.place(NARROW, [_band(713)], sizes, (60, 26), None, None, None, [_rows_card("b", 16, more_open=True)], None, 0)
    area = KeepOut(Rect(0, 422, NARROW[0], 760 - 422), "inventory")
    placed = room.place(NARROW, [_band(713), area], sizes, (60, 26), None, None, None, [_rows_card("b", 12, more_open=True)],
                        None, 0.1).cards["b"]
    assert not placed.rect.meets(area.rect) and placed.rect.height == 422 - 8 - 142 and not placed.dimmed, placed


def test_a_card_the_player_folded_unfolds_at_the_lines_that_fit_when_its_room_shrank_meanwhile():
    """Review round 3, finding 2: the player folds "b" (14 lines, 310 tall) at 0.5 s; card "a" above it grows from 60 to 250 at
    1 s; the player unfolds "b" at 2 s. It opens at once at the 6 lines that fit, as a fresh layout places it, rather than
    being folded for want of room for 3 s because the height it had before the player folded it was still held."""
    def cards(now):
        folded = 0.5 <= now < 2.0
        return [CardBox("a", 200, lambda cap, t=250 if now >= 1 else 60: t, 5),
                CardBox("b", 200, lambda cap: 24 if folded else 30 + 20 * cap, 14, folded=folded)]

    changes = _run(Layout(), _tenths(6), lambda now: [_band(713)], cards)
    assert changes == [(0.0, False, False, 14), (2.0, False, False, 6)], changes


def test_the_dimmed_card_with_no_place_at_all_shows_fewer_when_its_n_more_is_open():
    """Review round 3, finding 3: a card the player unfolded anyway, with "N more" open and no place at all, is drawn dimmed at
    4 lines like the rest, with "Fewer" (not "N more", which would only close what is open) and with no height held from
    before the room went."""
    room, sizes = Layout(), Sizes(1, 1)
    card = _rows_card("b", 20, more_open=True, unfold=True)
    assert room.place(NARROW, [_band(713)], sizes, (60, 26), None, None, None, [card], None, 0).cards["b"].rect.height > 300
    placed = room.place(NARROW, _blocked((1, 2), bottom=760)(1), sizes, (60, 26), None, None, None, [card], None, 1).cards["b"]
    assert placed.dimmed and placed.opened and placed.cap == 4 and placed.rect.height == 130, placed


def test_a_dragged_card_with_n_more_open_and_nothing_hidden_is_placed_closed():
    """Review round 3, finding 4: a dragged card with "N more" open whose 10 lines all show closed is drawn closed, with no
    "Fewer" and no room taken for one; with 20 lines it is drawn open."""
    sizes = Sizes(1, 1)
    short = _rows_card("short", 10, more_open=True, dragged=(400, 200))
    long = _rows_card("long", 20, more_open=True, dragged=(700, 150))
    placed = Layout().place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [short, long], None, 0).cards
    assert not placed["short"].opened and placed["short"].rect.height == 230, placed["short"]
    assert placed["long"].opened and placed["long"].cap > 14, placed["long"]


def _opened_then_shrunk(now):
    """Card "a" (60 tall, 300 from 8 s) above card "b" (20 lines, 330 tall closed). The player opens "N more" on "b" at 1 s; its
    lines drop to 4 at 3 s."""
    return [CardBox("a", 200, lambda cap, t=300 if now >= 8 else 60: t, 5),
            _rows_card("b", 20 if now < 3 else 4, more_open=now >= 1)]


def _placed_b(room, picture, now):
    return room.place(picture, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, _opened_then_shrunk(now), None, now).cards["b"]


def test_a_height_held_from_before_n_more_was_opened_no_longer_counts_once_it_is_open():
    """Review round 4, finding 1: with "N more" open, the closed height "b" had before it was opened (330) was still held,
    with no time limit, and judged where it fits. When "a" grows at 8 s, "b" then went to the second column and stayed there.
    It stays in the first column under "a", open, at 4 lines, where a fresh layout places it."""
    room = Layout()
    placed = {now: _placed_b(room, PICTURE, now) for now in _tenths(30)}
    fresh = _placed_b(Layout(), PICTURE, 8.0).rect
    assert fresh == Rect(8, 450, 200, 110)
    assert {p.rect for now, p in placed.items() if now >= 8} == {fresh} and not any(p.folded for p in placed.values())


def test_a_card_with_n_more_open_is_never_folded_for_room_by_a_height_from_before_it_was_opened():
    """Review round 4, finding 1, in one column: "b" was folded for want of room from 8 s to 11 s, by the closed height it
    had before "N more" was opened. It is never folded."""
    room = Layout()
    placed = {now: _placed_b(room, NARROW, now) for now in _tenths(15)}
    assert not any(p.folded for p in placed.values()), [now for now, p in placed.items() if p.folded]
    assert {p.rect for now, p in placed.items() if now >= 8} == {Rect(8, 450, 200, 110)}


def test_reopening_n_more_shows_its_open_height_now_not_one_from_before_it_was_closed():
    """Review round 4, finding 2: "N more" open at 20 lines (450 tall) is closed at 1 s; at 12 s, with 16 lines, it is opened
    again. It is drawn 370 tall at once, not 450 for 3 s."""
    room = Layout()

    def placed(now, units, more_open):
        return room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None,
                          [_rows_card("b", units, more_open=more_open)], None, now).cards["b"]

    assert placed(0, 20, True).rect.height == 450 and placed(1, 20, False).rect.height == 330
    reopened = placed(12, 16, True)
    assert reopened.opened and reopened.rect.height == 370, reopened


def test_a_dragged_card_unfolded_shows_its_height_now_not_one_from_before_it_was_folded():
    """Review round 4, finding 3: a dragged card of 14 lines (310 tall) is folded by the player at 0.5 s; its lines drop to 4
    meanwhile, and it is unfolded at 1 s. It is drawn 110 tall at once, not 310 for 3 s."""
    room = Layout()

    def placed(now, units, folded):
        card = CardBox("b", 200, lambda cap: 24 if folded else 30 + 20 * min(cap, units), units, folded=folded, dragged=(400, 100))
        return room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [card], None, now).cards["b"]

    assert placed(0, 14, False).rect.height == 310 and placed(0.5, 4, True).rect.height == 24
    assert placed(1, 4, False).rect.height == 110


# The mid-column line cap item: a card takes the room above something in the middle of its column, at fewer lines.

TALL = (300, 1000)  # one column running from 142 to 950 - 150 = 800


def _area(top, bottom, name="inventory", width=NARROW[0]):
    return KeepOut(Rect(0, top, width, bottom - top), name)


def _tall_band():
    return KeepOut(Rect(0, 950, TALL[0], TALL[1] - 950), "status_bar")


def _fresh(picture, keep, cards, name="b"):
    return Layout().place(picture, keep, Sizes(1, 1), (60, 26), None, None, None, cards, None, 0).cards[name]


def test_a_card_takes_the_room_above_an_area_in_the_middle_of_its_column_at_fewer_lines():
    """Criterion 1, the reviewer's example: 180 u are free from 142 to the area at 330, enough for 7 lines. The card is placed
    there, rather than folded for want of room below the area."""
    placed = _fresh(NARROW, [_band(713), _area(330, 713)], [_fourteen()])
    assert placed.rect == Rect(8, 142, 200, 170) and placed.cap == 7 and not placed.folded and not placed.dimmed, placed


def test_a_card_is_placed_above_an_area_at_fewer_lines_rather_than_below_it_at_more():
    """Criterion 2: below the area there is room for all 14 lines, but the room above comes first going down the column."""
    placed = _fresh(TALL, [_tall_band(), _area(330, 340)], [_fourteen()])
    assert (placed.rect.y, placed.cap) == (142, 7) and not placed.folded, placed


def test_a_card_goes_below_an_area_when_the_room_above_is_too_small_for_its_fewest_lines():
    """Criterion 3, the rule's other side: 90 u above the area, less than the 110 of 4 lines, so the card goes below it. A card
    of 2 lines (70 tall) fits above."""
    keep = [_band(713), _area(240, 260)]
    placed = _fresh(NARROW, keep, [_fourteen()])
    assert (placed.rect.y, placed.cap) == (268, 13) and not placed.folded, placed
    short = _fresh(NARROW, keep, [CardBox("b", 200, lambda cap: 30 + 20 * min(cap, 2), 2)])
    assert (short.rect.y, short.rect.height) == (142, 70), short


def test_an_area_opening_over_the_middle_of_the_column_shortens_the_card_in_place():
    """Criterion 4: an area from 330 down to the band is there from 1 s to 5 s. The card keeps its top and shows 7 lines, drawn
    not at the height held from before the area came (310) but cut back to the room's end, 8 u above the area (180), until its
    held height shrinks to the 170 its 7 lines need, 3 s later (the column-hold item: before, it was drawn at its height now at
    once, so its drawn height followed its lines with each picture); it grows back when the area goes."""
    room, changes, last = Layout(), [], None
    for now in _tenths(8):
        keep = [_band(713), *([_area(330, 713)] if 1 <= now < 5 else [])]
        placed = room.place(NARROW, keep, Sizes(1, 1), (60, 26), None, None, None, [_fourteen()], None, now).cards["b"]
        assert placed.rect.y == 142 and not placed.folded and not placed.dimmed, (now, placed)
        assert not any(placed.rect.meets(k.rect) for k in keep), (now, placed)
        if (placed.cap, placed.rect.height) != last:
            changes.append((pytest.approx(now), placed.cap, placed.rect.height))
            last = (placed.cap, placed.rect.height)
    assert changes == [(0.0, 14, 310), (1.0, 7, 180), (4.0, 7, 170), (5.0, 14, 310)], changes


def test_a_card_whose_first_lines_change_height_does_not_hop_above_and_below_an_area():
    """Criterion 5: 120 u of room above an area from 270 to 290. The card's 4-line height is 110 (it fits), then 130 (it does
    not) at the odd tenths until 1.9 s. It goes below at once, and comes back above only 3 s after its 4-line height last
    dropped (at 2.0 s), not with each picture."""
    def cards(now):
        step = round(now * 10)
        grown = 20 if 1 <= step <= 19 and step % 2 else 0
        return [CardBox("b", 200, lambda cap, g=grown: 30 + 20 * cap + g, 14)]

    room, moves, last = Layout(), [], None
    for now in _tenths(7):
        placed = room.place(NARROW, [_band(713), _area(270, 290)], Sizes(1, 1), (60, 26), None, None, None, cards(now), None, now).cards["b"]
        if placed.rect.y != last:
            moves.append((pytest.approx(now), placed.rect.y, placed.cap))
            last = placed.rect.y
    assert moves[0] == (0.0, 142, 4) and [m[:2] for m in moves] == [(0.0, 142), (0.1, 298), (5.0, 142)], moves
    assert moves[2][2] == 4


def test_cards_keep_their_order_around_an_area_in_the_middle_of_the_column():
    """Criterion 6: the first card takes the room above the area; the second goes below it, after the first."""
    keep = [_tall_band(), _area(330, 340)]
    placed = Layout().place(TALL, keep, Sizes(1, 1), (60, 26), None, None, None, [_fourteen("a"), _fourteen("b")], None, 0).cards
    assert (placed["a"].rect.y, placed["a"].cap) == (142, 7), placed["a"]
    assert (placed["b"].rect.y, placed["b"].cap) == (348, 14), placed["b"]


def test_a_card_takes_the_room_above_a_dragged_card_too():
    """Criterion 7: a card the player dragged to (8, 330) counts like an area."""
    dragged = _box("a", 100, dragged=(8, 330))
    placed = Layout().place(NARROW, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [dragged, _fourteen()], None, 0).cards["b"]
    assert (placed.rect.y, placed.cap) == (142, 7) and not placed.folded, placed


def test_an_open_n_more_above_an_area_shows_the_same_lines_as_when_closed():
    """Criterion 8: "N more" open on a 30-line card above the area at 330 opens down to the area's top, which gains less than a
    line: it is drawn open ("Fewer") with the same 7 lines and 170 u as when closed."""
    def thirty(more_open):
        return CardBox("b", 200, lambda cap: 30 + 20 * min(cap, 30), 30, more_open=more_open, open_height=lambda cap: 30 + 20 * min(cap, 30))

    keep = [_band(713), _area(330, 713)]
    closed, opened = _fresh(NARROW, keep, [thirty(False)]), _fresh(NARROW, keep, [thirty(True)])
    assert not closed.opened and (closed.rect.y, closed.cap, closed.rect.height) == (142, 7, 170), closed
    assert opened.opened and (opened.rect.y, opened.cap, opened.rect.height) == (142, 7, 170) and opened.rect.bottom <= 330, opened


def test_a_card_the_player_unfolds_is_judged_above_an_area_by_its_lines_now():
    """Criterion 9: the card's 4-line height is 130 at 0 s, too tall for the 120 u above the area, so it is below it. The player
    folds it at 0.5 s; its 4-line height drops to 110 at 1 s; the player unfolds it at 1.2 s. It goes above the area at once,
    not 3 s later by the 4-line height held from before it was folded."""
    def cards(now):
        folded = 0.5 <= now < 1.2
        grown = 20 if now < 1 else 0
        return [CardBox("b", 200, lambda cap: 24 if folded else 30 + 20 * cap + grown, 14, folded=folded)]

    room = Layout()
    seen = {}
    for now in _tenths(1.2):
        seen[now] = room.place(NARROW, [_band(713), _area(270, 290)], Sizes(1, 1), (60, 26), None, None, None, cards(now), None, now).cards["b"]
    assert seen[0].rect.y == 298, seen[0]
    assert (seen[1.2].rect.y, seen[1.2].cap, seen[1.2].folded) == (142, 4, False), seen[1.2]


@pytest.mark.parametrize("order", [1, -1])
def test_a_card_moves_past_the_thing_it_can_leave_soonest_whatever_order_they_are_listed_in(order):
    """Criterion 10: a card of 30 + 30 u a line meets areas at 200-210 and 550-560 at once. It moves below the one that ends
    highest, to y 218 with 10 lines, rather than below the lower one, which left no room and folded it."""
    card = CardBox("b", 200, lambda cap: 30 + 30 * cap, 14)
    keep = [_band(713), *[_area(200, 210, "a"), _area(550, 560, "b")][::order]]
    placed = _fresh(NARROW, keep, [card])
    assert (placed.rect.y, placed.cap) == (218, 10) and not placed.folded, placed



def test_a_card_ends_8_u_above_what_it_meets_in_the_middle_of_its_column():
    """Code review round 1, finding 3: the room above an area at 316 ends at 308, so the card shows 6 lines (ends at 292), not
    the 7 (ends at 312) that would fit with no gap."""
    placed = _fresh(NARROW, [_band(713), _area(316, 713)], [_fourteen()])
    assert placed.rect == Rect(8, 142, 200, 150) and placed.cap == 6 and not placed.folded, placed


def test_the_column_hold_never_keeps_a_card_past_its_column_s_end():
    """Code review round 1, finding 2: card "b" (14 lines) under card "a" (198 tall) in a 600 x 768 picture. At 0.5 s an area
    opens in the first column (360 to 495) and a shop in the second (from x 300, 382 down to the band). "b" no longer fits in
    the first column before its end (563), so it moves once, at 0.5 s, to the room above the shop in the second column. The
    hold used to keep it in the first column, drawn past the column's end into the chat box allowance, and move it at 3.0 s."""
    picture = (600, 768)
    band = KeepOut(Rect(0, 713, 600, 55), "status_bar")
    areas = [KeepOut(Rect(0, 360, 180, 135), "inventory"), KeepOut(Rect(300, 382, 300, 331), "shop")]
    room, moves, last = Layout(), [], None
    for now in _tenths(6):
        keep = [band, *(areas if now >= 0.5 else [])]
        cards = [CardBox("a", 200, lambda cap: 198, 5), _fourteen()]
        b = room.place(picture, keep, Sizes(1, 1), (60, 26), None, None, None, cards, None, now).cards["b"]
        assert b.rect.bottom <= 563 and not b.folded and not b.dimmed, (now, b)  # both columns end at 563, over the chat box
        assert not any(b.rect.meets(k.rect) for k in keep), (now, b)
        if last is not None and (b.rect.x, b.rect.y) != last:
            moves.append((now, b.rect.x, b.rect.y))
        last = (b.rect.x, b.rect.y)
    assert moves == [(pytest.approx(0.5), 216, 142)], moves


# The column-hold item: a place below the picture, a natural place not recorded, a column whose x moved with the searches
# before it, and a title bar folded for want of room with no column hold.

WIDE = (600, 768)  # two columns of 200 wide cards, at 8 and 216, both over the chat box: they end at 563


def _wide_band():
    return KeepOut(Rect(0, 713, WIDE[0], WIDE[1] - 713), "status_bar")


def _moves(room, picture, times, keep_at, cards_at, name):
    """Places the cards at each time and gives the card's places as (time, x, y) each time it moves, with every placing."""
    moves, seen, last = [], [], None
    for now in times:
        placed = room.place(picture, keep_at(now), Sizes(1, 1), (60, 26), None, None, None, cards_at(now), None, now).cards[name]
        seen.append((now, placed))
        if (placed.rect.x, placed.rect.y) != last:
            moves.append((pytest.approx(now), placed.rect.x, placed.rect.y))
            last = (placed.rect.x, placed.rect.y)
    return moves, seen


def test_a_card_is_never_placed_below_the_picture_when_its_column_s_top_is_pushed_past_the_band():
    """Defect 1: an area from 100 down to 710 covers the first column's top, so the column's top walks down past it and past
    the band, to 776. A title bar (the player folded the card) fitted there, below the picture, and was lifted back over the
    band and the area, dimmed. It goes to the second column, 8 u right of the area, at full strength, on every picture."""
    keep = [_wide_band(), KeepOut(Rect(0, 100, 250, 610), "inventory")]
    folded = CardBox("b", 200, lambda cap: 24, 5, folded=True)
    moves, seen = _moves(Layout(), WIDE, _tenths(2), lambda now: keep, lambda now: [folded], "b")
    assert moves == [(0.0, 258, 142)], moves
    assert all(not placed.dimmed and placed.rect.bottom <= 713 for now, placed in seen), seen


def test_a_card_moved_at_once_because_its_held_column_no_longer_fits_stays_there():
    """Defect 2: "b" starts in the second column (an area holds it out of the first until 1 s). From 1 s it waits there to go
    back. At 2 s a shop covers the second column for one picture: it no longer fits there, so it takes its natural place in
    the first column at once. That move must be recorded: it used to stay recorded in the second column, so at 2.1 s, the shop
    gone, the hold put it back there for 2 s (until 4 s), a jump back one picture after the move."""
    def keep_at(now):
        return [_wide_band(), *([KeepOut(Rect(0, 300, 200, 100), "inventory")] if now < 1 else []),
                *([KeepOut(Rect(216, 142, 200, 400), "shop")] if round(now * 10) == 20 else [])]

    moves, seen = _moves(Layout(), WIDE, _tenths(6), keep_at, lambda now: [_box("b", 300, units=3)], "b")
    assert moves == [(0.0, 216, 142), (2.0, 8, 142)], moves
    assert not any(placed.dimmed or placed.folded for now, placed in seen), seen


def test_a_column_s_x_does_not_depend_on_a_search_that_found_no_room():
    """Defect 3: "b" is folded for want of room, and its own lines change height with each picture: 600 tall, it fits nowhere
    and its search makes every column, the third from the second while that is still empty, so 8 u right of an area there
    (478); 300 tall, it fits open in the second column and makes no third. "c" then fills the second column and "d" takes the
    third, which was drawn at 478 and 424 by turns, with no change of its column index for the hold to count. It stays at 424,
    8 u right of "c"."""
    picture = (900, 768)
    keep = [KeepOut(Rect(0, 713, 900, 55), "status_bar"), KeepOut(Rect(300, 600, 170, 100), "shop")]

    def cards(now):
        tall = 600 if round(now * 10) % 2 == 0 else 300
        return [_box("a", 300, units=3), _box("b", tall, units=3), _box("c", 380, units=3), _box("d", 380, units=3)]

    room = Layout()
    moves, seen = _moves(room, picture, _tenths(2), lambda now: keep, cards, "d")
    assert moves == [(0.0, 424, 142)], moves
    assert all(placed.folded for placed in (room.place(picture, keep, Sizes(1, 1), (60, 26), None, None, None, cards(now), None,
                                                       now).cards["b"] for now in (2.1, 2.2))), "b is folded for want of room"


def test_a_title_bar_folded_for_want_of_room_is_held_in_its_column():
    """The new defect (the mid-column line cap item's code review round 2): "b" is too tall to fit open anywhere and is folded
    for want of room. Until 2 s, room for its title bar in the first column comes and goes with each picture (an area just
    below "a", reaching past the column's end at 563, so that the title bar cannot start below it before that end). With no
    column hold, its title bar went to the first column and back to the second with each picture. It now keeps the second
    column, where it went first, and goes back only once the first has had room for 3 s."""
    def keep_at(now):
        flicker = round(now * 10) % 2 == 0 and now < 2
        return [_wide_band(), *([KeepOut(Rect(0, 510, 200, 60), "inventory")] if flicker else [])]

    moves, seen = _moves(Layout(), WIDE, _tenths(6), keep_at, lambda now: [_box("a", 350, units=3), _box("b", 500, units=3)], "b")
    assert all(placed.folded and not placed.dimmed for now, placed in seen), seen
    assert moves == [(0.0, 216, 142), (4.9, 8, 500)], moves


# The item after it: columns left behind by a card with no place, title bars that went back with no hold, and title bars past
# a chat-box column's end.

def test_a_column_s_x_does_not_depend_on_a_card_with_no_place_at_all():
    """Defect 1: "b" (300 wide) has no place at all, not even for its title bar, while an area covers the first column below
    "a" (on even tenths), and is drawn dimmed there; on odd tenths its title bar fits under "a". Its search with no place made
    every column it could, the second 8 u right of "a" (216, not of "b" drawn there) and the third 8 u right of that one's
    width for "b", so "c" (100 wide) was drawn at 524 and 424 by turns in its third column. The dimmed card now counts in
    its column's width and leaves no empty columns behind, so "c" stays at 424."""
    picture = (900, 768)

    def keep_at(now):
        covered = round(now * 10) % 2 == 0
        return [KeepOut(Rect(0, 713, 900, 55), "status_bar"), KeepOut(Rect(310, 142, 20, 571), "shop"),
                KeepOut(Rect(640, 142, 260, 571), "trade"), *([KeepOut(Rect(0, 450, 230, 263), "inventory")] if covered else [])]

    cards = lambda now: [_box("a", 300, units=3), _box("b", 100, width=300, units=3), _box("c", 100, width=100, units=3)]
    room = Layout()
    moves, seen = _moves(room, picture, _tenths(2), keep_at, cards, "c")
    assert moves == [(0.0, 424, 142)], moves
    dimmed = [room.place(picture, keep_at(now), Sizes(1, 1), (60, 26), None, None, None, cards(now), None, now).cards["b"].dimmed
              for now in (2.1, 2.2)]
    assert dimmed == [False, True], "b has no place at all on even tenths"


def test_a_title_bar_that_went_back_behind_the_card_above_is_held_in_its_column():
    """Defect 2: "b" is folded for want of room, and its title bar has no place from the column of "n" (the third, filled
    to the band) rightwards, so it goes back to an earlier column: the second, under "m", or the first, under "a", while an
    area below "a" comes and goes with each picture until 2 s. The rule that moves a card at once when its held column lies
    before the card above's sent it back and forth with each picture. It now keeps the second column, and goes back to the
    first only once that has had room for 3 s."""
    picture = (900, 768)

    def keep_at(now):
        covered = round(now * 10) % 2 == 0 and now < 2
        return [KeepOut(Rect(0, 713, 900, 55), "status_bar"), *([KeepOut(Rect(0, 450, 250, 263), "inventory")] if covered else [])]

    cards = lambda now: [_box("a", 300, width=250, units=3), _box("m", 300, width=250, units=3), _box("n", 560, width=250, units=3),
                         _box("b", 300, units=3)]
    moves, seen = _moves(Layout(), picture, _tenths(6), keep_at, cards, "b")
    assert all(placed.folded and not placed.dimmed for now, placed in seen), seen
    assert moves == [(0.0, 266, 450), (4.9, 8, 450)], moves


def test_a_title_bar_never_sits_past_a_chat_box_column_s_end_below_the_card_above():
    """Defect 3: "a" fills the first column to its end (563, over the chat box). The column's end was never above its start
    plus a title bar, and its start counted "a", so the title bar of "b" (folded by the player) fitted at 571 to 595, past
    the column's end, and any title bars after it below that. It now goes to the second column: a title bar fits only where
    its top lies before the column's end. Under a card ending at 542 it still fits, at 550, reaching past the end by 11. A
    column whose top an area pushes down below its end still has room for a title bar just below the area. And where no
    column has room before its end, the title bar goes past a chat-box column's end, over the chat box, which is not read,
    rather than being drawn dimmed in its first slot over the band."""
    folded = CardBox("b", 200, lambda cap: 24, 5, folded=True)
    moves, seen = _moves(Layout(), WIDE, _tenths(2), lambda now: [_wide_band()], lambda now: [_box("a", 421, units=3), folded], "b")
    assert moves == [(0.0, 216, 142)], moves
    assert all(not placed.dimmed for now, placed in seen), seen
    shorter = _moves(Layout(), WIDE, _tenths(1), lambda now: [_wide_band()], lambda now: [_box("a", 400, units=3), folded], "b")[0]
    assert shorter == [(0.0, 8, 550)], shorter
    pushed = [_wide_band(), KeepOut(Rect(0, 100, 600, 480), "inventory")]  # both columns' tops at 588, below their end
    alone = _fresh(WIDE, pushed, [folded])
    assert alone.rect == Rect(8, 588, 200, 24) and not alone.dimmed, alone
    full = _fresh(WIDE, [_wide_band()], [_box("a", 421, units=3), _box("m", 421, units=3), folded])
    assert full.rect == Rect(216, 571, 200, 24) and not full.dimmed, full


# The item after that: a dimmed card's column and height, and title bars between a place before a column's end and one past it.

def _dimmed_card_s_height(now):
    """"b" needs 250 and 300 by turns until 2 s, then 250."""
    return 300 if now < 2 and round(now * 10) % 2 else 250


def _unfolded(height):
    """A card the player unfolded where it has no room: it is drawn open, dimmed."""
    return CardBox("b", 200, lambda cap: height, 3, unfold=True)


def _sizes(seen):
    """Each change of a card's height, as (time, height), from what `_moves` gives."""
    return [(pytest.approx(now), placed.rect.height) for number, (now, placed) in enumerate(seen)
            if not number or placed.rect.height != seen[number - 1][1].rect.height]


def test_a_card_with_no_place_is_dimmed_in_the_column_it_is_held_in():
    """Fault 1: only the title bar of "b" fits, in the second column, and a shop's edge there leaves it no place on even tenths.
    It was then drawn dimmed in the first column, under "a", so it went between 8 and 116, and "c" between 316 and 116, with
    every picture. It is now dimmed where it is held, so both stay after the first move."""
    def keep_at(now):
        return [_wide_band(), KeepOut(Rect(0, 250, 108, 463), "inventory"),
                *([KeepOut(Rect(290, 150, 20, 563), "shop")] if round(now * 10) % 2 == 0 else [])]

    cards = lambda now: [_box("a", 100, width=100, units=3), _box("b", 600, width=300, units=3), _box("c", 100, width=100, units=3)]
    moves, seen = _moves(Layout(), WIDE, _tenths(2), keep_at, cards, "b")
    assert moves == [(0.0, 8, 744), (0.1, 116, 142)], moves
    assert [placed.dimmed for now, placed in seen[:4]] == [True, False, True, False], "b has no place on even tenths"
    moves, seen = _moves(Layout(), WIDE, _tenths(2), keep_at, cards, "c")
    assert moves == [(0.0, 316, 142), (0.1, 116, 174)], moves


def test_the_cards_after_a_dimmed_card_go_on_from_its_column():
    """Fault 1: "b" loses its place in the second column at 1 s and is dimmed there. "c", below it, stays below it: it does not go
    back to the first column, where a card only 100 wide has room, 3 s later."""
    def keep_at(now):
        return [_wide_band(), KeepOut(Rect(109, 142, 6, 571), "inventory"), *([KeepOut(Rect(290, 150, 20, 563), "shop")] if now >= 1 else [])]

    cards = lambda now: [_box("a", 100, width=100, units=3), _box("b", 600, width=300, units=3), _box("c", 100, width=100, units=3)]
    moves, seen = _moves(Layout(), WIDE, _tenths(6), keep_at, cards, "c")
    assert moves == [(0.0, 116, 174)], moves


def test_a_title_bar_past_its_column_s_end_is_held_while_an_earlier_place_comes_and_goes():
    """Fault 2: the title bar of "b" has a place under "a", before the first column's end, on odd tenths until 2 s and always
    from then; otherwise only one under "m", past the second column's end (563). It went between them with every picture. It
    now keeps the second column, and goes back once the first has had room for 3 s."""
    def keep_at(now):
        covered = now < 2 and round(now * 10) % 2 == 0
        return [_wide_band(), *([KeepOut(Rect(0, 480, 200, 233), "inventory")] if covered else [])]

    cards = lambda now: [_box("a", 330, units=3), _box("m", 421, units=3), _box("b", 600, units=3)]
    moves, seen = _moves(Layout(), WIDE, _tenths(6), keep_at, cards, "b")
    assert moves == [(0.0, 216, 571), (4.9, 8, 480)], moves
    assert all(placed.folded and not placed.dimmed for now, placed in seen), seen


def test_a_title_bar_past_its_column_s_end_is_held_while_a_later_place_comes_and_goes():
    """Fault 2, the other way: the place before a column's end is in the later column."""
    def keep_at(now):
        covered = now < 2 and round(now * 10) % 2 == 0
        return [_wide_band(), *([KeepOut(Rect(216, 100, 200, 613), "shop")] if covered else [])]

    cards = lambda now: [_box("a", 421, units=3), CardBox("b", 200, lambda cap: 24, 5, folded=True)]
    moves, seen = _moves(Layout(), WIDE, _tenths(6), keep_at, cards, "b")
    assert moves == [(0.0, 8, 571), (4.9, 216, 142)], moves
    assert not any(placed.dimmed for now, placed in seen), seen


def test_a_title_bar_no_longer_past_its_column_s_end_keeps_the_cards_order_at_once():
    """Only a title bar whose place is still past its column's end is held from a later column. At 1 s the cards above "b"
    change: the first column has room before its end, but the card above "b" is in the second, so "b" follows it at once."""
    def keep_at(now):
        return [_wide_band(), *([KeepOut(Rect(216, 100, 200, 613), "shop")] if now < 1 else [])]

    def cards(now):
        above = [_box("a", 421, units=3)] if now < 1 else [_box("s", 100, units=3), _box("m", 400, units=3)]
        return [*above, CardBox("b", 200, lambda cap: 24, 5, folded=True)]

    moves, seen = _moves(Layout(), WIDE, _tenths(3), keep_at, cards, "b")
    assert moves == [(0.0, 8, 571), (1.0, 216, 550)], moves


def test_a_dimmed_card_keeps_its_height_while_its_lines_change():
    """Fault 3: "b", which the player unfolded, has no room below an area (338 to 563) and is dimmed over it. Its height was
    cut back to what it needed in each picture, so it and the title bar of "c" below it moved with every picture. It now
    shrinks 3 s after it last needed more, like any other card."""
    keep = [_band(713), _area(160, 330)]
    cards = lambda now: [_unfolded(_dimmed_card_s_height(now)), CardBox("c", 200, lambda cap: 24, 5, folded=True)]
    moves, seen = _moves(Layout(), NARROW, _tenths(6), lambda now: keep, cards, "b")
    assert _sizes(seen) == [(0.0, 250), (0.1, 300), (5.0, 250)], _sizes(seen)
    assert all(placed.dimmed and placed.rect.y == 142 for now, placed in seen), seen
    moves, seen = _moves(Layout(), NARROW, _tenths(6), lambda now: keep, cards, "c")
    assert moves == [(0.0, 8, 400), (0.1, 8, 450), (5.0, 8, 400)], moves


def test_a_dimmed_card_keeps_no_height_from_while_it_had_a_place_or_from_before_n_more_was_closed():
    """Only heights it needed while dimmed the same way are held. "b" is 450 tall with room; an area then leaves it none, and it
    is dimmed at the 130 of its 4 lines at once. Its lines then take 50 more, which go at 2 s and are held; "N more" closed at
    3 s, it is drawn at what it needs closed."""
    def cards(now):
        more = 50 if 1.5 <= now < 2 else 0
        return [CardBox("b", 200, lambda cap: 120 + 20 * (cap - 4), 20, more_open=now < 3, unfold=True,
                        open_height=lambda cap: 130 + more + 20 * (cap - 4))]

    moves, seen = _moves(Layout(), NARROW, _tenths(4), _blocked((1, 9), bottom=760), cards, "b")
    assert _sizes(seen)[1:] == [(1.0, 130), (1.5, 180), (3.0, 120)], _sizes(seen)


def test_a_dimmed_card_s_held_height_ends_8_u_above_what_it_would_newly_meet():
    """Fault 3: "b" needs 300 until 1 s, over both areas, and 250 from then, above the second (430). Its held height would keep
    it on the second, so it is cut back to 8 u above it (280), not to 250; it shrinks to 250 3 s later."""
    keep = [_band(713), _area(160, 330), _area(430, 470, "shop")]
    moves, seen = _moves(Layout(), NARROW, _tenths(5), lambda now: keep, lambda now: [_unfolded(300 if now < 1 else 250)], "b")
    assert _sizes(seen) == [(0.0, 300), (1.0, 280), (4.0, 250)], _sizes(seen)


def test_a_dimmed_card_kept_inside_the_picture_keeps_its_height_and_its_place():
    """Fault 3: below an area reaching to 660 there is no room for "b", which is moved up to end at the picture's bottom. With
    its height following each picture, its top went between 518 and 468."""
    keep = [_band(713), _area(100, 660)]
    moves, seen = _moves(Layout(), NARROW, _tenths(6), lambda now: keep, lambda now: [_unfolded(_dimmed_card_s_height(now))], "b")
    assert moves == [(0.0, 8, 518), (0.1, 8, 468), (5.0, 8, 518)], moves


def _after_a_picture_away(away, picture, keep_at, others, card_at):
    """Places "b" at 0 s and at 0.2 s, after the cards `others`. At 0.1 s it is missing, or dragged by the player to
    where it moves none of the others. Gives both places."""
    room, places = Layout(), []
    for now in (0, 0.1, 0.2):
        card = card_at(now)
        if now == 0.1:
            card = replace(card, dragged=(400, 600)) if away == "dragged" else None
        cards = [*others, *([card] if card else [])]
        places.append(room.place(picture, keep_at(now), Sizes(1, 1), (60, 26), None, None, None, cards, None, now).cards.get("b"))
    return places[0], places[2]


@pytest.mark.parametrize("away", ["missing", "dragged"])
def test_a_dimmed_card_back_after_a_picture_away_keeps_no_height_from_before(away):
    """"b" is dimmed at 300 tall, is away for a picture, and comes back needing 250: it is dimmed anew, so it is 250 tall at once."""
    keep = [_band(713), _area(160, 330)]
    before, after = _after_a_picture_away(away, NARROW, lambda now: keep, [], lambda now: _unfolded(300 if now < 0.2 else 250))
    assert before.dimmed and before.rect.height == 300, before
    assert after.dimmed and after.rect.height == 250, after


@pytest.mark.parametrize("away", ["missing", "dragged"])
@pytest.mark.parametrize("covered, others, past, place", [
    (Rect(0, 480, 200, 233), (330, 421), (216, 571), (8, 480)),  # the place before a column's end is in the earlier column
    (Rect(216, 100, 200, 613), (421,), (8, 571), (216, 142)),  # and in the later one
])
def test_a_title_bar_back_after_a_picture_away_is_not_held_past_its_column_s_end(away, covered, others, past, place):
    """The title bar of "b" is past its column's end, is away for a picture, and comes back when it has a place before the end of
    another column: it takes that place at once."""
    keep_at = lambda now: [_wide_band(), *([KeepOut(covered, "inventory")] if now < 0.2 else [])]
    above = [_box(f"above {number}", height, units=3) for number, height in enumerate(others)]
    before, after = _after_a_picture_away(away, WIDE, keep_at, above, lambda now: CardBox("b", 200, lambda cap: 24, 5, folded=True))
    assert (before.rect.x, before.rect.y) == past and not before.dimmed, before
    assert (after.rect.x, after.rect.y) == place and not after.dimmed, after


def test_the_30_plugin_buttons_are_shared_through_the_screen():
    """Review finding 5, criterion 10 through the screen: two plugins of 25 buttons each draw 25 and 5 Buttons, the second's
    other 20 as text; folding the first gives the second all 25. LeafPeek's own buttons are drawn whatever the count."""
    from test_host import plugin

    def plugin_buttons(shapes, prefix):  # not the title bar, whose text is the name alone
        return [s for s in deep(shapes) if isinstance(s, Button) and s.text.startswith(prefix) and s.text != prefix]

    # five rows of five buttons, so that every button lies within the card's 14 lines
    two = [plugin(name, [[(f"{name}{row}{i}", f"{name}{row}{i}") for i in range(5)] for row in range(5)]) for name in ("P", "Q")]
    screen, now = screen_for(two, status_bar=737 * 2)
    picture = (1366 * 2, 768 * 2)  # room enough for both cards open
    shapes = screen.now(picture=picture)
    assert len(plugin_buttons(shapes, "P")) == 25 and len(plugin_buttons(shapes, "Q")) == 5
    as_text = [s for s in shapes if isinstance(s, Text) and s.text.startswith("Q") and s.text != "Q"]  # not inside a Button
    assert len(as_text) == 20
    assert any(isinstance(s, Button) and s.text == "Q" and s.drag for s in shapes)  # its title bar
    every = [s for s in deep(shapes) if isinstance(s, Button)]
    assert len(every) - len(plugin_buttons(shapes, "P")) - len(plugin_buttons(shapes, "Q")) > 0  # the dock's and the title bars
    screen.fold("P")
    shapes = screen.now(picture=picture)
    assert len(plugin_buttons(shapes, "P")) == 0 and len(plugin_buttons(shapes, "Q")) == 25


# ------------------------------------------------------------------------------------------------------------ shapes on the game


def test_shapes_on_the_game():
    """Criterion 11: an outline at scale 2 is a Box with thickness 2; a remembered one has dash 6; a chip label anchored
    bottom-right at the picture's corner stays inside the picture; a plain label is a glass RoundedBox and a Text(backed=False)."""
    sizes = Sizes(2, 1)
    shapes = [read_shape(s) for s in (
        {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "good"},
        {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "remembered"},
        {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "bad", "thickness": 2},
        {"shape": "line", "x1": 0, "y1": 0, "x2": 9, "y2": 9, "colour": "#123456"},
        {"shape": "label", "x": 2732, "y": 1536, "text": "−8%", "tone": "good", "mark": "down", "style": "chip", "anchor": "bottom-right"},
        {"shape": "label", "x": 10, "y": 10, "text": "plain", "tone": "warning"},
        {"shape": "label", "x": 10, "y": 10, "text": "weak", "tone": "good", "strength": 0, "style": "chip"})]
    found = game_shapes(shapes, sizes, (2732, 1536), measure)
    assert found[0] == Box(1, 2, 3, 4, look.tone("good").colour.hex, 2, 0)
    assert found[1].thickness == 2 and found[1].dash == 6 and found[2].thickness == 4
    assert isinstance(found[3], Line) and found[3].colour == "#123456" and found[3].thickness == 2
    chip_box, chip_text = found[4], found[5]
    assert chip_box.x + chip_box.width <= 2732 and chip_box.y + chip_box.height <= 1536 and chip_text.text == "▼ −8%"
    assert chip_box.border == look.colour("chip-ring").hex
    plain_box, plain_text = found[6], found[7]
    assert plain_box.fill == look.colour("glass").hex and not plain_text.backed and plain_text.text == "! plain"
    weak_box, weak_text = found[8], found[9]
    assert weak_box.fill == look.tone("neutral").fill.hex and weak_text.text == "weak"  # strength 0 is drawn neutral, unmarked


def test_dimmed_shapes_carry_the_look_s_opacity_into_buttons():
    shapes = layout.dimmed([Box(0, 0, 1, 1), Button(0, 0, 20, 20, "a", lambda: None, drawn=(Text(0, 0, "a"),)), RoundedBox(0, 0, 1, 1)])
    assert shapes[0].opacity == look.DIMMED and shapes[1].drawn[0].opacity == look.DIMMED
    assert shapes[2].opacity == look.DIMMED and shapes[2].border_opacity == look.DIMMED


# ------------------------------------------------------------------------------------------------ through the screen (step 4)
#
# These draw through `Screen`, as the overlay does, with the helpers of tests/test_host.py, the fake measure above and a clock
# the test moves.

import json  # noqa: E402
import logging  # noqa: E402
from pathlib import Path  # noqa: E402

from leafpeek.host.plugins import Drawing  # noqa: E402
from leafpeek.overlay import Dialog  # noqa: E402
from leafpeek.plugin import Plugin  # noqa: E402

DEBUGGER_DRAWING = Path(__file__).parent / "fixtures" / "debugger" / "all-on.json"  # the Debugger's whole drawing, made by its tests

# Criterion 1's areas, as written in the spec (Decision 18): (x, y, width, height) at 1366 x 768, 1280 x 720 and 1024 x 768;
# None where the area is not open.
WINDOWS = ((1366, 768), (1280, 720), (1024, 768))
SPEC_AREAS = {
    "level_badge": ((329, 744, 34, 13), (286, 696, 34, 13), (158, 744, 34, 13)),
    "job_text": ((363, 738, 128, 11), (320, 690, 128, 11), (192, 738, 128, 11)),
    "name_text": ((363, 752, 128, 11), (320, 704, 128, 11), (192, 752, 128, 11)),
    "hp_text": ((520, 737, 90, 12), (477, 689, 90, 12), (349, 737, 90, 12)),
    "mp_text": ((631, 737, 90, 12), (588, 689, 90, 12), (460, 737, 90, 12)),
    "exp_text": ((747, 737, 106, 12), (704, 689, 106, 12), (576, 737, 106, 12)),
    "gain_lines": ((1060, 536, 300, 82), (1017, 488, 300, 82), (889, 536, 300, 82)),
    "minimap": ((0, 0, 560, 66), (0, 0, 560, 66), (0, 0, 560, 66)),
    "inventory": ((650, 110, 174, 276), (650, 110, 174, 276), (650, 110, 174, 276)),
    "player_shop": ((840, 110, 512, 400), None, None),
}
MINIMAP_RIGHT = 172


def message(items):
    """A plugin's drawing message, as the plugin side makes it from what its `draw` gives."""
    made = Plugin()
    made.draw(lambda state: items)
    return made.drawing(None)


def entry(name, drawing, short_title=None, **more):
    """A plugin's part of the view, as the host makes it."""
    return {"name": name, "title": name, "short_title": short_title, "on": True, "problem": "",
            **Drawing.of(drawing).to_json(), **more}


def built_in_plugins(folder, on_the_game=True, asks=False):
    """The three built-in plugins' drawings, made by their own tests' fakes, and a fourth plugin of 30 lines of 20 letters.
    Without `on_the_game`, their shapes on the game are left out: those are drawn where the plugin says, not placed, and the
    Debugger's labels are glass surfaces too."""
    from test_market_analyzer import Game, row, shop
    from test_progression_tracker import Player
    folder.mkdir(parents=True, exist_ok=True)
    player = Player(folder)
    player.press("Start session")
    if not asks:  # as for most of a session: it asks for the inventory for five minutes at most
        player.press("Not now")
    player.after(60, exp=1000, mesos=50, item="Charm of the Undead", id=4000020)
    market = Game().show(shop([row("Leaf", 100, 3), row("Opal", 800), row("Garnet", 1200, 2), row("Red Potion", 50, 100)],
                              "A name that fills the card"))  # longer than the game's names, so that this card is as wide as a card can be
    long = [{"colour": "#ffffff", "parts": [{"text": f"line {i:02} " + "x" * 12}]} for i in range(30)]
    made = [entry("Progression Tracker", message(player.rows()), "Tracker"), entry("Market Analyzer", message(market), "Market"),
            entry("Debugger", json.loads(DEBUGGER_DRAWING.read_text(encoding="utf-8")), "Debugger"),
            entry("Long", {"shapes": [], "panel": long})]
    return made if on_the_game else [{**p, "shapes": []} for p in made]


def screen_for(plugins, file=None, **given):
    """A `Display` measuring with the fake measure, on a clock the test moves: `now[0]`."""
    from test_host import Display
    now = [0.0]
    screen = Display(plugins, file, clock=lambda: now[0], **given)
    screen.measure = measure
    return screen, now


def deep(shapes):
    found = []
    for shape in shapes:
        found.append(shape)
        if isinstance(shape, Button):
            found.extend(deep(shape.drawn))
        elif isinstance(shape, Dialog):
            found.extend(deep(shape.contents))
    return found


def surfaces(shapes):
    """The glass surfaces of the dock, the cards and the notices."""
    glass = look.colour("glass").hex
    return [s for s in shapes if isinstance(s, RoundedBox) and s.fill == glass]


def rect_of(shape):
    return Rect(shape.x, shape.y, shape.width, shape.height)


def card_surfaces(shapes):
    """Each card's surface, by its title bar: a dragging Button with a title, at the surface's top-left corner."""
    bars = [s for s in shapes if isinstance(s, Button) and s.drag and s.text]
    return {bar.text: next(s for s in surfaces(shapes) if (s.x, s.y) == (bar.x, bar.y)) for bar in bars}


def overlaps(a, b):
    return a.x < b.right and b.x < a.right and a.y < b.bottom and b.y < a.bottom


@pytest.mark.parametrize("asks", [False, True], ids=["", "the tracker asks"])
@pytest.mark.parametrize("text_size", [1, 1.5])
@pytest.mark.parametrize("window", WINDOWS)
def test_with_every_built_in_plugin_on_nothing_covers_what_is_read(tmp_path, window, text_size, asks):
    """Criterion 1: at every size and text size, no rectangle of the dock, a card or a notice meets the status bar's band, the
    minimap cut at its edge, or any other area grown by 4 u; every item lies inside the picture; none is dimmed. Checked at 1 s,
    once every area has settled. At 150% the Debugger's card has no free place open, so it is folded to its title bar (review
    round 1's decision); every text then lies on its surface, so a folded card draws its title bar alone. The long plugin's
    card is open at 1 s at 1280 x 720 and 1024 x 768, in the room above the inventory or beside it (the mid-column line cap
    item). At 1366 x 768 it is folded too at 1 s: the height it had before the areas settled is held, so it fits nowhere at
    0.5 s and waits 3 s to unfold (drawn first at 1 s here, it fits open from then). The Debugger's title bar takes its natural
    place on the picture where it folds (the column-hold item's review round 1), so it never holds the room the long card opens
    in. By 4 s the long card is open there as well, and only the Debugger is folded at every size."""
    column = WINDOWS.index(window)
    areas = {name: list(at[column]) for name, at in SPEC_AREAS.items() if at[column] is not None}
    status_bar = areas["exp_text"][1]
    screen, now = screen_for(built_in_plugins(tmp_path / "tracker", on_the_game=False, asks=asks), status_bar=status_bar, chosen={"text_size": text_size})
    screen.view.update(areas=areas, minimap_right=MINIMAP_RIGHT,
                       notices=[{"text": "The game's window is partly covered", "tone": "warning"}, {"text": "Saved a picture", "tone": "info"}])
    screen.now(picture=window)
    now[0] = 1.0  # every area settled
    shapes = screen.now(picture=window)
    items = [rect_of(s) for s in surfaces(shapes)]
    cards = card_surfaces(shapes)
    assert set(cards) == {"Progression Tracker", "Market Analyzer", "Debugger", "Long"} and len(items) == len(cards) + 3  # the dock and each notice
    keep = [Rect(0, status_bar - 24, window[0], window[1] - (status_bar - 24))]
    keep += [Rect(*(at if name != "minimap" else (0, 0, MINIMAP_RIGHT, 66))).grown(4) for name, at in areas.items()]
    for item in items:
        assert 0 <= item.x and 0 <= item.y and item.right <= window[0] and item.bottom <= window[1], item
        assert not [k for k in keep if overlaps(item, k)], (item, [k for k in keep if overlaps(item, k)])
    assert all(s.border_opacity == 1 for s in surfaces(shapes))  # dimming multiplies it; the glass's own opacity is its colour's
    on_surfaces = [rect_of(s) for s in surfaces(shapes)]
    for text in (s for s in deep(shapes) if isinstance(s, Text)):  # a card folded for want of room draws its title bar alone
        assert any(r.holds((text.x, text.y)) and text.y + text.line <= r.bottom + 1e-6 for r in on_surfaces), text
    bar = Sizes(1, text_size).bar
    folded = {name for name, surface in cards.items() if surface.height == bar}
    if asks:  # its card is 3 lines higher then, so that others can fold for want of room, and it never does
        assert "Progression Tracker" not in folded
    elif text_size == 1.5:
        assert folded == ({"Debugger", "Long"} if window == (1366, 768) else {"Debugger"}), folded
        now[0] = 4.0
        assert {name for name, surface in card_surfaces(screen.now(picture=window)).items() if surface.height == bar} == {"Debugger"}
    else:
        assert not folded, folded


def test_the_long_card_stays_open_when_the_inventory_and_shop_open_during_play(tmp_path):
    """The column-hold item's review round 1: at 1366 x 768 and 150% text size, with the inventory and player shop closed, the
    Debugger is open at the top of the third column and the long plugin's card below it. When both windows open at 10 s the
    Debugger has no free place open and folds at 10.5 s (once the areas count). On that picture its title bar takes its natural
    place, in the first column, and the long card moves once, up its column, and stays open. Holding the title bar in the
    column the Debugger had while open put it in the long card's room, which folded the long card from 10.5 s to 16.5 s."""
    window = (1366, 768)
    areas = {name: list(at[0]) for name, at in SPEC_AREAS.items() if at[0] is not None}
    closed = {name: at for name, at in areas.items() if name not in ("inventory", "player_shop")}
    screen, now = screen_for(built_in_plugins(tmp_path / "tracker", on_the_game=False), status_bar=areas["exp_text"][1], chosen={"text_size": 1.5})
    bar = Sizes(1, 1.5).bar
    moves, last = {}, {}
    for step in range(201):
        now[0] = step / 10
        screen.view.update(areas=areas if now[0] >= 10 else closed, minimap_right=MINIMAP_RIGHT,
                           notices=[{"text": "The game's window is partly covered", "tone": "warning"}, {"text": "Saved a picture", "tone": "info"}])
        cards = card_surfaces(screen.now(picture=window))
        if now[0] >= 7:  # open since the start's held heights let it fit (6.5 s)
            assert cards["Long"].height > bar, now[0]
        if now[0] >= 10:
            for name, surface in cards.items():
                rect = rect_of(surface)
                if name in last and (rect.x, rect.y) != last[name]:
                    moves.setdefault(name, []).append((pytest.approx(now[0]), rect.x, rect.y))
        last = {name: (rect_of(surface).x, rect_of(surface).y) for name, surface in cards.items()}
    assert moves == {"Debugger": [(10.5, 8, 531.5)], "Long": [(10.5, 556, 398)]}, moves


def test_the_column_hold_adds_no_move_when_the_windows_first_settle(tmp_path):
    """Criterion 12: at 1280 x 720 and 100% text size with the inventory open, the cards' columns change when the areas settle
    at 0.5 s. Each card moves once (the Debugger to x 836, the long plugin's card to x 376), and the Debugger is never drawn
    past its column's end (515 in the column at x 376): the column hold never keeps a card in the room above an area past the
    column's end."""
    window = (1280, 720)
    areas = {name: list(at[1]) for name, at in SPEC_AREAS.items() if at[1] is not None}
    screen, now = screen_for(built_in_plugins(tmp_path / "tracker", on_the_game=False), status_bar=areas["exp_text"][1])
    screen.view.update(areas=areas, minimap_right=MINIMAP_RIGHT,
                       notices=[{"text": "The game's window is partly covered", "tone": "warning"}, {"text": "Saved a picture", "tone": "info"}])
    moves, last = {}, {}
    for step in range(41):
        now[0] = step / 10
        for name, surface in card_surfaces(screen.now(picture=window)).items():
            rect = rect_of(surface)
            if name == "Debugger" and rect.x == 376:
                assert rect.bottom <= 515 + 1e-6, (now[0], rect)
            if name in last and (rect.x, rect.y) != last[name]:
                moves.setdefault(name, []).append((pytest.approx(now[0]), rect.x))
            last[name] = (rect.x, rect.y)
    assert moves == {"Debugger": [(0.5, 836)], "Long": [(0.5, 376)]}, moves

def _minimap_screen(scale=1):
    """A screen with one card, and `top(bottom, at, **more)`: the card's top at that time with the minimap ending at `bottom`."""
    from test_host import plugin
    screen, now = screen_for([plugin("One", [[("hello",)]])])
    picture = (PICTURE[0] * scale, PICTURE[1] * scale)

    def top(bottom, at, **more):
        now[0] = at
        screen.view.update({"scale": scale, "areas": {"minimap": [0, 0, 560 * scale, 66 * scale]}, "minimap_right": MINIMAP_RIGHT * scale,
                            "minimap_bottom": bottom, **more})
        return card_surfaces(screen.now(picture=picture))["One"].y

    return screen, top


def test_the_card_starts_below_the_minimap_down_at_once_and_up_after_a_minute():
    _, top = _minimap_screen()
    assert top(150, 0.0) == 162 and top(226, 0.25) == 238  # on the first picture, and at once
    assert top(150, 1.0) == 238 and top(150, 60.75) == 238 and top(150, 61.0) == 162
    assert _minimap_screen(scale=2)[1](452, 0.0) == 476


def test_a_change_of_map_or_a_minimized_minimap_moves_the_card_only_after_three_seconds():
    _, top = _minimap_screen()
    gone = {"areas": {}, "minimap_right": None}
    assert top(226, 0.0) == 238 and [top(None, t / 10, **gone) for t in range(1, 12)] == [238] * 11  # the screen is black meanwhile
    assert top(226, 1.2) == 238
    for bottom, more in ((20, {}), (None, gone)):
        _, top = _minimap_screen()
        assert top(226, 0.0) == 238 and top(bottom, 0.5, **more) == 238 and top(bottom, 2.9, **more) == 238
        assert top(bottom, 3.0, **more) == 142 and top(226, 3.5) == 238


def test_a_view_with_no_lower_edge_starts_the_cards_at_142():
    """An older host sends no key, and a wrong one is not read."""
    for wrong in (None, "226", True, float("nan"), [226]):
        assert _minimap_screen()[1](wrong, 0.0) == 142
    screen, top = _minimap_screen()
    top(None, 0.0)
    del screen.view["minimap_bottom"]
    assert card_surfaces(screen.now(picture=PICTURE))["One"].y == 142


def test_a_card_with_no_room_is_folded_and_the_player_can_still_unfold_it(tmp_path):
    """Review round 1's decision: at 150% in criterion 1's view at 1366 x 768 the Debugger's card has no free place open, so it
    is folded to its title bar, not dimmed, and its chip shows the folded dot. Clicking its title bar unfolds it anyway, for this
    run: it is then placed open, dimmed where it has no room, and overlay.json is not changed. Clicking again folds it as the
    player's own fold, which is kept."""
    file = tmp_path / "overlay.json"
    areas = {name: list(at[0]) for name, at in SPEC_AREAS.items()}
    screen, now = screen_for(built_in_plugins(tmp_path / "tracker", on_the_game=False), file, status_bar=737, chosen={"text_size": 1.5})
    screen.view.update(areas=areas, minimap_right=MINIMAP_RIGHT)
    screen.now(picture=PICTURE)
    now[0] = 1.0
    shapes = screen.now(picture=PICTURE)
    bar = next(s for s in shapes if isinstance(s, Button) and s.text == "Debugger" and s.drag)
    assert bar.height == rect_of(card_surfaces(shapes)["Debugger"]).height  # its title bar alone
    assert card_surfaces(shapes)["Debugger"].border_opacity == 1  # not dimmed
    chip = [s for s in shapes if isinstance(s, Button) and s.text == "Debugger"][-1]
    assert next(d for d in chip.drawn if isinstance(d, Dot)).fill == look.colour("lichen").hex
    bar.press()
    now[0] = 1.1
    shapes = screen.now(picture=PICTURE)
    opened = card_surfaces(shapes)["Debugger"]
    assert opened.height > bar.height and opened.border_opacity == look.DIMMED
    assert not file.exists() and screen.folded == set()
    next(s for s in shapes if isinstance(s, Button) and s.text == "Debugger" and s.drag).press()
    assert screen.folded == {"Debugger"} and json.loads(file.read_text(encoding="utf-8"))["folded"] == ["Debugger"]


def test_a_card_folded_for_room_waits_three_seconds_to_unfold_and_its_chip_unfolds_it_at_once():
    """Through the screen: an area across the first column folds a 14-row card for want of room. The area goes at 2 s, and is
    still kept clear until 5 s (an area is held 3 s after it goes). At 6 s the room is back but the card waits, folded, with its
    chip's folded dot; a press on its chip unfolds it at once."""
    from test_host import plugin
    screen, now = screen_for([plugin("Tall", [[(f"row {i:02}",)] for i in range(14)])], status_bar=737)
    window = (300, 768)
    area = {"inventory": [0, 130, 300, 345]}  # with its 4 u margin it ends at 479: 14 rows do not fit below it, 4 do not either

    def view(at, areas):
        now[0] = at
        screen.view["areas"] = areas
        screen.view["minimap_right"] = None
        return screen.now(picture=window)

    def folded(shapes):
        return rect_of(card_surfaces(shapes)["Tall"]).height == next(s for s in shapes if isinstance(s, Button) and s.text == "Tall" and s.drag).height

    view(0, area)
    assert folded(view(1, area))
    for at in (2, 3, 4, 5, 6):
        shapes = view(at, {})
    assert folded(shapes)  # the room is back since 5 s: still folded at 6 s
    chip = [s for s in shapes if isinstance(s, Button) and s.text == "Tall"][-1]
    assert next(d for d in chip.drawn if isinstance(d, Dot)).fill == look.colour("lichen").hex
    chip.press()
    assert not folded(view(6.1, {}))


def test_fewer_is_not_drawn_on_a_card_whose_lines_dropped_after_n_more_was_opened():
    """Review round 2, finding 3, through the screen: "N more" opened on a 20-row card, whose rows then drop to 5. The card shows
    its 5 rows with no "Fewer" button; when its rows grow again, its "N more" is still open."""
    from test_host import plugin
    screen, now = screen_for([plugin("Card", [[(f"row {i:02}",)] for i in range(20)])], status_bar=737)
    next(s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text.endswith("more ▾")).press()
    assert "Fewer ▴" in [s.text for s in deep(screen.now(picture=PICTURE)) if isinstance(s, Text)]
    screen.view["plugins"] = [plugin("Card", [[(f"row {i:02}",)] for i in range(5)])]
    now[0] = 10.0  # past the 3 s a card's height is held
    shapes = screen.now(picture=PICTURE)
    words = [s.text for s in deep(shapes) if isinstance(s, Text)]
    assert "row 04" in words and "Fewer ▴" not in words and not any(w.endswith("more ▾") for w in words)
    screen.view["plugins"] = [plugin("Card", [[(f"row {i:02}",)] for i in range(20)])]
    assert "row 19" in [s.text for s in deep(screen.now(picture=PICTURE)) if isinstance(s, Text)]


def test_an_open_n_more_keeps_its_height_through_the_screen_while_its_rows_cross_its_cap():
    """Review round 3, finding 1, through the screen: "N more" open on a card whose rows go 12, 16, 12, 16 with each picture. The
    card's height stays at its open height rather than changing with each picture, moving every card below it."""
    from test_host import plugin

    def card_rows(count):
        return plugin("Card", [[(f"row {i:02}",)] for i in range(count)])

    screen, now = screen_for([card_rows(16)], status_bar=737)
    next(s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text.endswith("more ▾")).press()
    heights = []
    for step in range(1, 30):
        now[0] = step / 10
        screen.view["plugins"] = [card_rows(16 if step % 2 else 12)]
        heights.append(rect_of(card_surfaces(screen.now(picture=PICTURE))["Card"]).height)
    assert len(set(heights)) == 1, heights


def test_each_card_is_one_surface_with_no_backed_text():
    """Criterion 4, in criterion 1's view at 1366 x 768."""
    import tempfile
    with tempfile.TemporaryDirectory() as folder:
        plugins = built_in_plugins(Path(folder) / "tracker", on_the_game=False)
    screen, now = screen_for(plugins, status_bar=737)
    screen.view.update(areas={name: list(at[0]) for name, at in SPEC_AREAS.items()}, minimap_right=MINIMAP_RIGHT)
    screen.now(picture=PICTURE)
    now[0] = 1.0
    shapes = screen.now(picture=PICTURE)
    corners = Sizes(1, 1).corners("surface")
    for title, surface in card_surfaces(shapes).items():
        inside_it = [s for s in deep(shapes) if isinstance(s, (RoundedBox, Text)) and rect_of(surface).holds((s.x, s.y))]
        assert [s for s in inside_it if isinstance(s, RoundedBox) and (s.large, s.small) == corners] == [surface], title
        assert not [s for s in inside_it if isinstance(s, Text) and s.backed], title


def faintness(shapes, title):
    """How faint each shape of a card is drawn: its opacity, or a surface's border opacity (its glass has an opacity of its own),
    for those whose corner lies on the card's surface."""
    surface = rect_of(card_surfaces(shapes)[title])
    on_it = [s for s in deep(shapes) if hasattr(s, "opacity") and surface.holds((getattr(s, "x", getattr(s, "x1", -1)), getattr(s, "y", getattr(s, "y1", -1))))]
    assert len(on_it) > 3
    return {round(s.border_opacity if isinstance(s, RoundedBox) else s.opacity, 6) for s in on_it}


def test_a_card_dragged_onto_the_status_bar_or_met_by_the_description_is_dimmed_unless_the_mouse_is_over_it(tmp_path):
    """Criterion 3."""
    from test_host import plugin
    pointer = [None]
    screen, now = screen_for([plugin("One", [[("hello",)]])], tmp_path / "overlay.json", status_bar=700)
    screen.pointer = lambda: pointer[0]
    shapes = screen.now(picture=PICTURE)
    assert faintness(shapes, "One") == {1}  # off every area
    bar = next(s for s in shapes if isinstance(s, Button) and s.text == "One" and s.drag)
    bar.dragged(0, 690 - bar.y, True)  # onto the status bar's band
    shapes = screen.now(picture=PICTURE)
    assert faintness(shapes, "One") == {look.DIMMED}
    surface = card_surfaces(shapes)["One"]
    pointer[0] = (surface.x + 5, surface.y + 5)
    assert faintness(screen.now(picture=PICTURE), "One") == {1}

    for area, moves in (("descriptions", False), ("my_extension", True)):  # only the description dims; another area moves the card
        screen, now = screen_for([plugin("One", [[("hello",)]])], status_bar=700)
        before = rect_of(card_surfaces(screen.now(picture=PICTURE))["One"])
        screen.view["areas"] = {area: [0, before.y + 4, 400, 30]}
        screen.now(picture=PICTURE)
        now[0] = 1.0
        shapes = screen.now(picture=PICTURE)
        after = rect_of(card_surfaces(shapes)["One"])
        assert (after != before) == moves
        assert faintness(shapes, "One") == ({1} if moves else {look.DIMMED})


def test_a_card_folds_from_its_title_bar_and_its_chip_and_stays_folded(tmp_path):
    """Criterion 5: the title bar's click and the dock chip's click each fold and unfold; overlay.json holds `folded`; a new
    screen on that file starts with the card folded."""
    from test_host import plugin
    file = tmp_path / "overlay.json"
    screen, _ = screen_for([plugin("One", [[("hello",)]])], file)

    def words(on):
        return [s.text for s in deep(on.now(picture=PICTURE)) if isinstance(s, Text)]

    def press(on, which):  # 0 is the title bar, -1 the dock's chip
        [s for s in on.now(picture=PICTURE) if isinstance(s, Button) and s.text == "One"][which].press()

    for which in (0, -1):
        assert "hello" in words(screen)
        press(screen, which)
        assert "hello" not in words(screen) and json.loads(file.read_text(encoding="utf-8"))["folded"] == ["One"]
        press(screen, which)
        assert "hello" in words(screen) and json.loads(file.read_text(encoding="utf-8"))["folded"] == []
    press(screen, 0)
    again, _ = screen_for([plugin("One", [[("hello",)]])], file)
    assert "hello" not in words(again) and "One" in words(again)


def test_today_s_overlay_json_and_a_wrong_folded_are_read(tmp_path, caplog):
    """Criterion 5: today's file (no `folded`, a place for the toolbar, "") is read with nothing folded and the dock at that place;
    a `folded` that is a number, or a list holding a number, folds nothing, keeps every place and logs one line."""
    from test_host import plugin
    file = tmp_path / "overlay.json"
    for folded in (None, 3, ["One", 4]):
        saved = {"text_size": 1, "capture_delay": 0, "places": {"1366x768": {"": [300, 20]}}}
        if folded is not None:
            saved["folded"] = folded
        file.write_text(json.dumps(saved), encoding="utf-8")
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="leafpeek"):
            screen, _ = screen_for([plugin("One", [[("hello",)]])], file)
            shapes = screen.now(picture=PICTURE)
        dock = surfaces(shapes)[-1]
        assert screen.folded == set() and (dock.x, dock.y) == (300, 20)
        assert len([r for r in caplog.records if "folded" in r.getMessage()]) == (0 if folded is None else 1)


def test_notices_through_the_screen():
    """Criterion 7, the screen's half: a plugin's problem is drawn as its text alone; a host info notice has no seconds left; an
    older view's `notice` is one warning; five notices show three and "2 more in Settings", which opens the window; with the
    window open, no notice meets it."""
    from test_host import plugin
    screen, _ = screen_for([{**plugin("One", []), "problem": "It stopped: see its log"}])
    screen.view["notices"] = [{"text": "Reading is paused", "tone": "info"}]
    words = [s.text for s in deep(screen.now(picture=PICTURE)) if isinstance(s, Text)]
    assert "It stopped: see its log" in words and not [w for w in words if "One" in w and "stopped" in w]
    assert not [w for w in words if re.fullmatch(r"\d+ s", w)]

    screen, _ = screen_for([plugin("One", [[("hello",)]])])
    words = [s.text for s in deep(screen.now("The game is not found", PICTURE)) if isinstance(s, Text)]
    assert words.count("!") == 1 and "The game is not found" in words  # a text alone, as an older host's `notice`, is a warning

    screen.view["notices"] = [{"text": f"warning {i}", "tone": "warning"} for i in range(2)] + [{"text": f"info {i}", "tone": "info"} for i in range(2)]
    shapes = screen.now(("bad one", "bad"), PICTURE)
    words = [s.text for s in deep(shapes) if isinstance(s, Text)]
    assert [w for w in words if w.startswith(("bad", "warning", "info"))] == ["bad one", "warning 0", "warning 1"]
    more = next(s for s in shapes if isinstance(s, Button) and s.text == "2 more in Settings")
    more.press()
    shapes = screen.now(("bad one", "bad"), PICTURE)
    window = next(rect_of(s) for s in shapes if isinstance(s, Dialog))
    notices = [rect_of(s) for s in surfaces(shapes) if any(t.text == "bad one" for t in deep(shapes) if isinstance(t, Text) and rect_of(s).holds((t.x, t.y)))]
    assert notices and not overlaps(notices[0], window)


def test_a_delayed_capture_counts_down_as_a_quiet_chip_in_the_dock(monkeypatch):
    """Criterion 7: "Capture in N" is a dock chip, and no notice."""
    from test_host import plugin
    clock = [100.0]
    monkeypatch.setattr(layout.time if hasattr(layout, "time") else __import__("time"), "monotonic", lambda: clock[0])
    import time as time_module
    monkeypatch.setattr(time_module, "monotonic", lambda: clock[0])
    screen, _ = screen_for([plugin("One", [])], capture=lambda: None, chosen={"delay": 3})
    screen.press("Capture", PICTURE)
    shapes = screen.now(picture=PICTURE)
    chip = next(s for s in shapes if isinstance(s, Button) and s.text == "Capture in 3")
    dock = surfaces(shapes)[-1]
    assert rect_of(dock).holds((chip.x, chip.y)) and not [s for s in deep(shapes) if isinstance(s, Text) and s.text in ("!", "i", "✕")]


def test_the_dock_s_chips_open_the_window_at_a_plugin_with_a_problem_or_off():
    """Criterion 8, the screen's half: a problem chip's or an off chip's click opens the settings window at that plugin; the dock
    is at minimap_right + 10 u when given and at 182 u when it is null or absent."""
    from test_host import plugin
    for changed in ({"problem": "It stopped"}, {"on": False}):
        screen, _ = screen_for([plugin("One", [[("hello",)]]), {**plugin("Two", []), **changed}])
        chip = [s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text == "Two"][-1]
        chip.press()
        window = screen.window(PICTURE)
        assert window is not None and "▸ Two" in [s.text for s in window.contents if isinstance(s, Button)]
    for right, x in ((172, 182), (None, 182), (300, 310)):
        screen, now = screen_for([plugin("One", [[("hello",)]])])
        screen.view.update(minimap_right=right, areas={"minimap": [0, 0, 560, 66]} if right else {})  # the edge comes with its area
        screen.now(picture=PICTURE)
        now[0] = 1.0  # the edge is steadied with the areas
        assert surfaces(screen.now(picture=PICTURE))[-1].x == x


def test_a_warning_from_the_overlay_shows_in_the_notices():
    """Criterion 14: a `warning` notice the overlay gives (as the share warning will) shows in the stack with its mark."""
    from test_host import plugin
    screen, _ = screen_for([plugin("One", [[("hello",)]])])
    words = [s.text for s in deep(screen.now([("Sharing the whole screen shows the overlay twice", "warning")], PICTURE)) if isinstance(s, Text)]
    assert "!" in words and "Sharing the whole screen shows the overlay twice" in words


def worst_case_seconds(measure):
    """Criterion 17's worst case: the dock, six cards of 14 lines (of 30), three notices, the settings window open, at scale 1.5;
    the median time of `Screen.shapes` over 20 drawings, after one to warm up."""
    import statistics
    import time
    from test_host import plugin
    plugins = [plugin(f"Plugin {n}", [[(f"line {i:02} of plugin {n}",)] for i in range(30)]) for n in range(6)]
    screen, now = screen_for(plugins, scale=1.5, status_bar=737 * 1.5)
    screen.measure = measure
    screen.view["notices"] = [{"text": "A bad thing", "tone": "bad"}, {"text": "A warning", "tone": "warning"}, {"text": "Some news", "tone": "info"}]
    picture = (1366 * 1.5, 768 * 1.5)
    screen.press("Settings", picture)
    times = []
    for number in range(21):
        now[0] = number
        start = time.perf_counter()
        screen.now(picture=picture)
        times.append(time.perf_counter() - start)
    return statistics.median(times[1:])


@pytest.mark.timing
@pytest.mark.skipif(sys.platform != "darwin", reason="timed with the Mac canvas's measure")
def test_the_worst_case_draws_in_under_10_ms_on_the_mac():
    """Criterion 17, with AppKit's measure kept as the Mac canvas keeps it (by text, size, face and weight)."""
    import functools
    from leafpeek.platform.mac.overlay import measure as appkit
    kept = functools.lru_cache(maxsize=None)(lambda text, size, face, weight: appkit(text, face, weight, size))
    seconds = worst_case_seconds(lambda text, size, *, face, weight: kept(text, size, face, weight))
    print(f"criterion 17: {seconds * 1000:.2f} ms")
    assert seconds < 0.010


@pytest.mark.timing
@pytest.mark.skipif(sys.platform != "win32", reason="timed with the Windows canvas's real measure")
@pytest.mark.parametrize("screen_scale", [1.0, 1.5])
def test_the_worst_case_draws_in_under_10_ms_on_windows(real_windows_canvas, screen_scale):
    """Criterion 17 with real GDI's measure, which the Windows canvas keeps itself, at the screen scales 1 and 1.5."""
    seconds = worst_case_seconds(lambda text, size, *, face, weight: real_windows_canvas.measure(text, size, face, weight, screen_scale))
    print(f"criterion 17 on Windows at screen scale {screen_scale}: {seconds * 1000:.2f} ms")
    assert seconds < 0.010


def test_rows_one_after_another_read_as_one_list_with_no_gap_between_parts():
    """Implement decision: no part gap opens between consecutive rows (today's panels are all rows), but one does before a
    part of another type."""
    sizes = Sizes(1, 1)
    three = card(rows(3, 10), sizes)
    line = three.lines[0].height
    assert card_height(three, sizes, layout.MOST_LINES, False) == pytest.approx(sizes.bar + sizes.body_top + sizes.body_bottom + 3 * line)
    mixed = card([*rows(2, 10), {"type": "stat", "label": "Kills", "value": {"number": 3}}], sizes)
    assert [l.starts for l in mixed.lines] == [True, False, True]


# ------------------------------------------------------------------------------------------------------------- wrapped rows


def wrapped(text, *pieces, **more):
    return {"type": "row", "pieces": [{"text": text}, *pieces], "wrap": True, **more}


def words(count, start=0):
    """Four-letter words: at the body's 7.2 pixels a letter, nine of them fill a card's 340-pixel line."""
    return " ".join(f"w{i:03}" for i in range(start, start + count))


def text_lines(shapes):
    """The texts drawn, by line: grouped by their y, top to bottom."""
    found = {}
    for shape in flat(shapes):
        if isinstance(shape, Text):
            found.setdefault(shape.y, []).append(shape)
    return [found[y] for y in sorted(found)]


def without_addresses(found):
    """Shapes as text, with the addresses of the functions in them left out, so two drawings can be compared."""
    return re.sub(r"<function \S+ at 0x[0-9A-Fa-f]+>", "<function>", repr(found))


def test_an_address_is_taken_out_whatever_the_case_of_its_letters():
    """The Mac writes a function's address in small letters, Windows in capitals: both are left out."""

    class Written:
        def __init__(self, text):
            self.text = text

        def __repr__(self):
            return self.text

    assert without_addresses([Written("<function f at 0x7f3a2b1c>"), Written("<function g.<locals>.h at 0x000001E4282B3A00>")]) \
        == "[<function>, <function>]"


def test_a_wrapped_row_is_drawn_on_as_many_lines_as_it_needs_and_never_cut():
    """Spec criterion 1: a row three card lines long gives at least three lines of text, each within the card's inner width,
    none with "…", and the row's words in order."""
    sizes = Sizes(1, 1)
    cards = Cards(sizes, measure, 1_000_000)
    text = words(26)
    assert len(text) * 7.2 > 2 * cards.inner
    made = card([wrapped(text)], sizes)
    shapes = drawn(made)[0]
    body = [s for s in flat(shapes) if isinstance(s, Text)][2:]  # after the title and its chevron
    assert len({s.y for s in body}) >= 3 and len(made.lines) >= 3
    for shape in body:
        assert measure(shape.text, shape.size, face=shape.face, weight=shape.weight) <= cards.inner + 1e-6
        assert "…" not in shape.text
    assert " ".join(s.text for s in body).split() == text.split()
    assert made.width == sizes.card_most  # a card holding a row that wraps is as wide as a card may be


def test_a_wrapped_word_too_long_for_a_line_breaks_between_letters():
    """Spec criterion 2: one 200-letter word, no "…", and the pieces joined are the word."""
    word = "".join(chr(ord("a") + i % 26) for i in range(200))
    shapes = drawn(card([wrapped(word)]))[0]
    body = texts(shapes)[2:]
    assert len(body) >= 4 and "…" not in "".join(body) and "".join(body) == word


def test_a_wrapped_row_never_splits_a_button_and_keeps_their_order():
    """Spec criterion 3: long text then two buttons: each button is one whole Button with its full text, in order, and each
    one's action sends its own id."""
    made = card([wrapped(words(15), {"button": "Start Recording", "id": "start"}, {"button": "Discard this one", "id": "discard"})])
    buttons = [s for s in drawn(made)[0] if isinstance(s, Button)][1:]  # after the title bar
    assert [b.text for b in buttons] == ["Start Recording", "Discard this one"]
    assert [b.action() for b in buttons] == ["start", "discard"]
    assert "…" not in "".join(texts(drawn(made)[0]))


def test_a_wrapped_row_that_fits_is_drawn_as_the_same_row_without_wrap():
    """Spec criterion 4."""
    short = {"type": "row", "pieces": [{"text": "a short line"}, {"button": "Go", "id": "go"}], "tone": "bad"}
    plain, asked = drawn(card([short])), drawn(card([{**short, "wrap": True}]))
    assert without_addresses(plain) == without_addresses(asked)


def test_a_card_counts_wrapped_lines_against_its_cap():
    """Spec criterion 6: 20 wrapped rows of 3 lines each, with room for 14 lines, show 14 lines and "46 more ▾"."""
    made = card([wrapped(words(27, 27 * i)) for i in range(20)])
    assert len(made.lines) == 60 and made.units == 60
    shown = texts(drawn(made)[0])
    assert "46 more ▾" in shown and len(shown) == 2 + 14 + 1


# --------------------------------------------------------------------------------------------------------- scrolling cards


def scrolled(made, at, cap=layout.MOST_LINES, budget=30, more_open=True, folded=False):
    """The card drawn with "N more" open at the cap placement gives, scrolled to `at`, and what its Up, Down and wheel asked."""
    from leafpeek.host.overlay_layout import Scroll
    sizes = Sizes(1, 1)
    asked = []
    scroll = Scroll(at, lambda lines, most: asked.append(("by", lines, most)), lambda steps, most: asked.append(("wheel", steps, most)))
    rect = Rect(8, 142, made.width, card_height(made, sizes, cap, folded, more_open))
    shapes, used = card_shapes(made, sizes, measure, rect, cap, folded, more_open, budget, lambda: None, lambda: None, None, scroll=scroll)
    return shapes, used, asked, rect


def areas_of(shapes):
    from leafpeek.overlay import ScrollArea
    return [s for s in shapes if isinstance(s, ScrollArea)]


def named(shapes, text):
    (found,) = [s for s in shapes if isinstance(s, Button) and s.text == text]
    return found


LONG_ROW = 48  # letters of a row in the monospaced font: a card nearly as wide as a card may be, with room for its place at its foot


def row_texts(shapes):
    return [t for t in texts(shapes) if t.endswith("x" * (LONG_ROW - 2))]


def line_text(number):
    return f"{number:02}" + "x" * (LONG_ROW - 2)


def test_a_card_whose_open_lines_do_not_fit_shows_a_window_of_them_with_its_place_up_and_down():
    """Spec criterion 8: lines from the scroll position, whole lines only, at today's open height; a foot with "Fewer ▴", "Lines
    a–b of n", Up and Down; and one ScrollArea over the body, from under the title bar to the card's bottom."""
    sizes = Sizes(1, 1)
    made = card(rows(40, LONG_ROW))
    for at, first in ((0, 0), (5, 5)):
        shapes, _, _, rect = scrolled(made, at)
        assert row_texts(shapes) == [line_text(i) for i in range(first, first + 14)]
        assert rect.height == card_height(made, sizes, layout.MOST_LINES, False, True)
        foot = texts(shapes)
        assert "Fewer ▴" in foot and f"Lines {first + 1}–{first + 14} of 40" in foot and "Up" in foot and "Down" in foot
        (area,) = areas_of(shapes)
        assert (area.x, area.y, area.width, area.height) == (rect.x, rect.y + sizes.bar, rect.width, rect.height - sizes.bar)
        assert shapes.index(area) == 1  # right after the card's surface, so every button lies above it
        up, down = named(shapes, "Up"), named(shapes, "Down")
        assert up.x + up.width <= down.x and down.x + down.width <= rect.right - sizes.card_side + 1e-6
        assert named(shapes, "Fewer ▴").y == up.y == down.y


def test_up_and_down_keep_their_places_as_the_window_moves():
    made = card(rows(40, LONG_ROW))
    places = {(named(s, "Up").x, named(s, "Down").x) for s in (scrolled(made, at)[0] for at in (0, 9, 26))}
    assert len(places) == 1


def test_a_card_closed_or_open_with_every_line_shown_draws_as_today():
    """Spec criterion 9: no ScrollArea, no Up, no Down, and the same shapes as without a scroll."""
    made = card(rows(40, LONG_ROW))
    sizes = Sizes(1, 1)
    for cap, more_open in ((layout.MOST_LINES, False), (40, True)):
        shapes = scrolled(made, 3, cap=cap, more_open=more_open)[0]
        assert not areas_of(shapes) and "Up" not in texts(shapes) and "Down" not in texts(shapes)
        assert without_addresses(shapes) == without_addresses(drawn(made, sizes, cap=cap, more_open=more_open)[0])
    shapes = drawn(made, sizes, more_open=True)[0]  # no scroll given: as today
    assert not areas_of(shapes) and "Up" not in texts(shapes)


def test_up_down_and_the_wheel_ask_to_move_by_lines_within_the_last_window():
    """Spec criterion 10, the layout's half: Up asks for one line back and Down one line on, each with the last position; the
    screen keeps them within 0 and that. The wheel's steps are handed on."""
    made = card(rows(40, LONG_ROW))
    shapes, _, asked, _ = scrolled(made, 0)
    named(shapes, "Up").press()
    named(shapes, "Down").press()
    areas_of(shapes)[0].turned(2.5)
    assert asked == [("by", -1, 26), ("by", 1, 26), ("wheel", 2.5, 26)]


def test_a_position_past_the_end_draws_the_last_full_window():
    """Spec criterion 11, the layout's half."""
    shapes = scrolled(card(rows(40, LONG_ROW)), 100)[0]
    assert row_texts(shapes) == [line_text(i) for i in range(26, 40)] and "Lines 27–40 of 40" in texts(shapes)


def button_rows(count):
    return [{"type": "row", "pieces": [{"text": f"row {i:02}"}, {"button": f"b{i:02}", "id": f"b{i:02}"}]} for i in range(count)]


def test_after_scrolling_a_button_in_the_window_works_and_one_outside_is_neither_drawn_nor_counted():
    """Spec criterion 13."""
    shapes, used, _, _ = scrolled(card(button_rows(40)), 10)
    plugin = [s for s in shapes if isinstance(s, Button) and s.text.startswith("b")]
    assert [b.text for b in plugin] == [f"b{i:02}" for i in range(10, 24)] and used == 14
    assert [b.action() for b in plugin][:2] == ["b10", "b11"]
    assert "row 09" not in texts(shapes) and "row 24" not in texts(shapes)


def test_up_and_down_are_drawn_when_the_plugins_buttons_are_used_up():
    """Spec criterion 14: they are LeafPeek's own, like "N more", and not among the 30."""
    shapes, used, _, _ = scrolled(card(button_rows(40)), 0, budget=0)
    assert used == 0 and named(shapes, "Up") and named(shapes, "Down")
    assert not [s for s in shapes if isinstance(s, Button) and s.text.startswith("b")]


def test_a_narrow_card_s_foot_leaves_out_its_place_rather_than_crowd_up_and_down():
    """Implement finding: at a card's least width the foot has room for "Fewer ▴", Up and Down but hardly a letter between."""
    shapes = scrolled(card(rows(40)), 0)[0]
    assert "Up" in texts(shapes) and "Down" in texts(shapes) and not [t for t in texts(shapes) if t.startswith("Lines") or t == "…"]


def _scrolling_screen(count=40):
    """A screen with one card of `count` rows whose "N more" is open, past the 3 s its height is held."""
    from test_host import plugin
    screen, now = screen_for([plugin("Forty", [[(f"row {i:02}",)] for i in range(count)])], status_bar=737)
    next(s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text.endswith("more ▾")).press()
    now[0] = 1.0
    return screen, now


def _shown_rows(shapes):
    return [s.text for s in deep(shapes) if isinstance(s, Text) and s.text.startswith("row ")]


def _press(screen, text):
    next(s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text == text).press()


def test_down_and_up_move_the_window_by_a_line_and_stop_at_either_end():
    """Spec criterion 10, through the screen: Down shows the second line first, Up goes back; Up at the top and Down at the
    bottom change nothing; "Fewer ▴" then "N more ▾" shows the card from its first line."""
    screen, _ = _scrolling_screen()
    first = _shown_rows(screen.now(picture=PICTURE))
    assert first[0] == "row 00" and "row 39" not in first
    _press(screen, "Down")
    assert _shown_rows(screen.now(picture=PICTURE))[0] == "row 01"
    _press(screen, "Up")
    _press(screen, "Up")
    assert _shown_rows(screen.now(picture=PICTURE)) == first
    for _ in range(60):
        _press(screen, "Down")
    last = _shown_rows(screen.now(picture=PICTURE))
    assert last[-1] == "row 39"
    _press(screen, "Down")
    assert _shown_rows(screen.now(picture=PICTURE)) == last
    _press(screen, "Fewer ▴")
    next(s for s in screen.now(picture=PICTURE) if isinstance(s, Button) and s.text.endswith("more ▾")).press()
    assert _shown_rows(screen.now(picture=PICTURE))[0] == "row 00"


def test_at_the_bottom_a_card_that_loses_lines_still_shows_a_full_window_to_its_last_line():
    """Spec criterion 11: with the window at the bottom, the plugin drops 5 rows; the last row shown is the card's last, and one
    Up moves one line up from there."""
    from test_host import plugin
    screen, _ = _scrolling_screen()
    for _ in range(60):
        _press(screen, "Down")
    before = len(_shown_rows(screen.now(picture=PICTURE)))
    screen.view["plugins"] = [plugin("Forty", [[(f"row {i:02}",)] for i in range(35)])]
    shown = _shown_rows(screen.now(picture=PICTURE))
    # The window holds fewer rows than the card keeps, so a full window to the last row is `before` rows, not all 35.
    assert before < 35 and shown[-1] == "row 34" and len(shown) == before
    _press(screen, "Up")
    assert _shown_rows(screen.now(picture=PICTURE))[0] == f"row {int(shown[0][4:]) - 1:02}"


def test_a_wheel_step_moves_one_line_and_half_steps_add_up():
    """Spec criterion 12: one step down moves one line, three steps three, and two half steps one."""
    from leafpeek.overlay import ScrollArea
    screen, _ = _scrolling_screen()

    def turn(steps):
        next(s for s in screen.now(picture=PICTURE) if isinstance(s, ScrollArea)).turned(steps)
        return int(_shown_rows(screen.now(picture=PICTURE))[0][4:])

    assert turn(1) == 1 and turn(3) == 4 and turn(0.5) == 4 and turn(0.5) == 5 and turn(-2) == 3


# Work item 2026-12-18-overlay-layout-a-card-with-n-more-open-over-the-chat-box-keeps-its-height-while-its-lines-change.

def test_an_open_n_more_over_the_chat_box_keeps_its_height_while_its_lines_cross_its_cap():
    """The first column lies over the chat box: with the band at 713 it ends at 563. "N more" open, with lines going 24 and 14 by
    turns: at 24 it is drawn open down to 672 (530 tall), at 14 it shows all its lines closed. It is drawn 530 tall throughout,
    not 530 and cut back to the column's end (421) by turns, and the card after it keeps its place."""
    room, heights, after = Layout(), [], []
    for step in range(41):
        units = 24 if step % 2 == 0 else 14
        cards = [_rows_card("b", units, more_open=True), _box("c", 60)]
        placed = room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, cards, None, step / 10).cards
        heights.append(placed["b"].rect.height)
        after.append((placed["c"].rect.x, placed["c"].rect.y))
    assert set(heights) == {530}, heights
    assert len(set(after)) == 1, after
    for step in range(41, 75):  # its lines stay at 14: 3 s after it last needed 530, it is drawn at its height now
        placed = room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [_rows_card("b", 14, more_open=True)],
                            None, step / 10).cards["b"]
    assert placed.rect.height == 310, placed


def test_a_card_without_n_more_open_is_still_cut_back_at_the_column_s_end():
    room = Layout()
    room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [_rows_card("b", 14)], None, 0.0)
    area = KeepOut(Rect(600, 0, 10, 10), "inventory")  # elsewhere: only the column's end limits it
    tall = CardBox("b", 200, lambda cap: 500 if cap >= 14 else 30 + 20 * cap, 14)
    room.place(PICTURE, [_band(713), area], Sizes(1, 1), (60, 26), None, None, None, [tall], None, 0.1)
    placed = room.place(PICTURE, [_band(713), area], Sizes(1, 1), (60, 26), None, None, None, [_rows_card("b", 14)], None, 0.2).cards["b"]
    assert placed.rect.bottom <= 563 + 1e-6, placed


# Work item 2026-12-18-overlay-layout-a-card-that-was-hidden-or-dragged-comes-back-without-its-old-column-and-sizes.

def _height_after(missing, comes_back_at=None):
    """A card 400 tall at 0 s, missing until `missing`, then back needing 250: the height it is drawn at."""
    room = Layout()
    room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [_box("a", 400)], None, 0.0)
    for step in range(1, int(round(missing * 10))):
        room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [], None, step / 10)
    return room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, [_box("a", 250)], None, missing).cards["a"].rect.height


def test_a_card_missing_for_less_than_three_seconds_keeps_its_height():
    assert _height_after(0.1) == 400 and _height_after(2.9) == 400


def test_a_card_missing_for_three_seconds_comes_back_as_a_new_card():
    assert _height_after(3.0) == 250


def test_a_card_folded_for_room_and_missing_for_three_seconds_comes_back_open():
    room, sizes = Layout(), Sizes(1, 1)
    no_room = [_band(713), KeepOut(Rect(0, 150, PICTURE[0], 400), "inventory")]  # no column has room for it open
    placed = room.place(PICTURE, no_room, sizes, (60, 26), None, None, None, [_box("a", 300)], None, 0.0).cards["a"]
    assert placed.folded
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [], None, 1.0)
    placed = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 300)], None, 3.0).cards["a"]
    assert not placed.folded, placed


def test_a_card_the_player_dragged_comes_back_as_a_new_card():
    room, sizes = Layout(), Sizes(1, 1)
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 400)], None, 0.0)
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 300, dragged=(700, 300))], None, 0.1)
    placed = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 250)], None, 0.2).cards["a"]
    assert placed.rect.height == 250, placed


def test_a_dragged_card_keeps_its_own_height_while_dragged():
    room, sizes = Layout(), Sizes(1, 1)
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 400)], None, 0.0)
    first = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 300, dragged=(700, 300))], None, 0.1)
    later = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 250, dragged=(700, 300))], None, 0.2)
    assert first.cards["a"].rect.height == 300 and later.cards["a"].rect.height == 300


def test_a_card_missing_for_three_seconds_comes_back_at_its_width_now():
    room, sizes = Layout(), Sizes(1, 1)
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 100, width=300)], None, 0.0)
    kept = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 100, width=200)], None, 2.9).cards["a"]
    room = Layout()
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 100, width=300)], None, 0.0)
    new = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 100, width=200)], None, 3.0).cards["a"]
    assert kept.rect.width == 300 and new.rect.width == 200, (kept, new)


def test_a_card_dragged_and_given_back_takes_its_first_column_with_room_at_once():
    room, sizes = Layout(), Sizes(1, 1)
    area = KeepOut(Rect(0, 100, 260, 600), "inventory")  # over the first column: the card goes to a later one
    first = room.place(PICTURE, [_band(713), area], sizes, (60, 26), None, None, None, [_box("a", 200)], None, 0.0).cards["a"]
    assert first.rect.x > 8, first
    room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 200, dragged=(700, 300))], None, 0.1)
    back = room.place(PICTURE, [_band(713)], sizes, (60, 26), None, None, None, [_box("a", 200)], None, 0.2).cards["a"]
    assert back.rect.x == 8, back


def _sizes_after(pictures):
    """The width and height of card "a" at the last of `pictures`: (cards, time) pairs."""
    room = Layout()
    for cards, now in pictures:
        placed = room.place(PICTURE, [_band(713)], Sizes(1, 1), (60, 26), None, None, None, cards, None, now).cards
    return placed["a"].rect.width, placed["a"].rect.height


def test_a_dragged_card_missing_for_three_seconds_comes_back_as_a_new_card():
    gone = [([], step / 10) for step in range(1, 30)]
    dragged = _box("a", 400, width=300, dragged=(700, 300))
    assert _sizes_after([([dragged], 0.0), *gone, ([_box("a", 250, width=200)], 3.0)]) == (200, 250)
    assert _sizes_after([([dragged], 0.0), *gone, ([_box("a", 250, width=200, dragged=(700, 300))], 3.0)]) == (200, 250)


def test_a_card_whose_drag_ended_while_it_was_missing_comes_back_as_a_new_card():
    pictures = [([_box("a", 100)], 0.0), ([_box("a", 400, dragged=(700, 300))], 0.1), ([], 0.2), ([_box("a", 250)], 0.3)]
    assert _sizes_after(pictures)[1] == 250


# ------------------------------------------------------------------------------------------- what does not read, in one line


def unread(*shorts, told_by=(), do=""):
    """The view's `now` with one panel, of which these parts do not read. `told_by`: the plugins that tell it in the first part of their panel."""
    return [{"panel": "descriptions", "title": "Item descriptions", "reads": None,
             "unread": [{"text": f"{short}, in full.", "do": do, "short": short, "told_by": [{"plugin": name, "at": [[0]]} for name in told_by]} for short in shorts]}]


def unread_line(shapes):
    """The one line and its surface, or None: a text by itself in `lichen`, which no card and no notice has."""
    found = [s for s in shapes if isinstance(s, Text) and s.text.startswith("The ")]
    assert len(found) <= 1
    return (found[0], next(s for s in surfaces(shapes) if rect_of(s).holds((found[0].x, found[0].y)) and s.height < 40)) if found else None


NAME = "The item's name does not read"


def with_now(now, *plugins, **given):
    screen, clock = screen_for(list(plugins), **given)
    screen.view["now"] = now
    return screen, clock


def test_one_quiet_line_under_the_dock_says_what_does_not_read():
    from test_host import plugin
    screen, _ = with_now(unread(NAME, "The other"), plugin("One", [[("hello",)]]))
    shapes = screen.now(picture=PICTURE)
    text, surface = unread_line(shapes)
    dock = surfaces(shapes)[-1]
    assert text.text == NAME and text.colour == look.colour("lichen").hex and not [s for s in deep(shapes) if isinstance(s, Text) and s.text in ("!", "i", "✕")]
    assert surface.x == dock.x and dock.y + dock.height < surface.y < dock.y + dock.height + 10


def test_the_line_moves_nothing_when_it_comes_and_goes():
    from test_host import plugin
    screen, now = with_now([], plugin("One", [[("hello",)]]), plugin("Two", [[("hello",)]] * 12))
    screen.view["notices"] = [{"text": "Some news", "tone": "info"}]
    places = lambda shapes: [(type(s), s.x, s.y) for s in deep(shapes) if hasattr(s, "x")]  # noqa: E731
    before = places(screen.now(picture=PICTURE))
    screen.view["now"], now[0] = unread(NAME), 0.1
    shapes = screen.now(picture=PICTURE)
    text, surface = unread_line(shapes)
    assert [one for one in places(shapes) if one not in ((Text, text.x, text.y), (RoundedBox, surface.x, surface.y))] == before
    notice = next(s for s in surfaces(shapes) if any(t.text == "Some news" and rect_of(s).holds((t.x, t.y)) for t in deep(shapes) if isinstance(t, Text)))
    assert surface.y > notice.y + notice.height - 0.01  # under the notices, which have the first place


def test_the_line_is_what_the_player_can_do_something_about_first():
    screen, _ = with_now([*unread(NAME), *unread("The pointer is on it: move it", do="Move the mouse.")])
    assert unread_line(screen.now(picture=PICTURE))[0].text == "The pointer is on it: move it"


def test_what_an_open_card_says_is_not_said_again():
    """The plugin gives way to nobody on its own card; the line gives way to it. Where nobody sees the card, the line stands."""
    from test_host import plugin
    screen, _ = with_now(unread(NAME, told_by=["One"]), plugin("One", [[("hello",)]]), plugin("Two", [[("hello",)]]))
    assert unread_line(screen.now(picture=PICTURE)) is None
    screen.fold("One")
    assert unread_line(screen.now(picture=PICTURE)) is not None
    screen.fold("One")
    screen.fold("Two")
    assert unread_line(screen.now(picture=PICTURE)) is None
    screen._show("One", None, False)
    assert unread_line(screen.now(picture=PICTURE)) is not None
    screen._show("One", None, True)
    for change in ({"problem": "It stopped"}, {"on": False}, {"panel": []}):
        screen.view["plugins"][0] = {**plugin("One", [[("hello",)]]), **change}
        assert unread_line(screen.now(picture=PICTURE)) is not None
    screen.view["plugins"][0] = plugin("One", [[("hello",)]])
    screen.view["now"] = [*unread(NAME, told_by=["One"]), *unread("The other", told_by=["Three"])]
    assert unread_line(screen.now(picture=PICTURE))[0].text == "The other"


@pytest.mark.parametrize("now", [None, [], "x", {"a": 1}, [None, 3, {}], [{"unread": "x"}], [{"unread": [3, {}, {"short": 3}, {"short": ""}]}],
                                 [{"panel": "minimap", "title": "Minimap", "reads": "The map's name is read.", "unread": []}]])
def test_no_line_without_anything_to_say_or_from_an_older_host(now):
    from test_host import plugin
    screen, _ = with_now(now, plugin("One", [[("hello",)]]))
    assert unread_line(screen.now(picture=PICTURE)) is None
    del screen.view["now"]
    assert unread_line(screen.now(picture=PICTURE)) is None


def test_the_line_lies_over_no_card_and_not_over_the_settings_window():
    """Both may stand under the dock: the card where the player dragged it, and the window where it opens."""
    from test_host import plugin
    screen, _ = with_now(unread(NAME), plugin("One", [[("hello",)]]))
    dock = surfaces(screen.now(picture=PICTURE))[-1]
    under = unread_line(screen.now(picture=PICTURE))[1]
    assert under.y > dock.y + dock.height
    size = "x".join(map(str, PICTURE))
    screen._own.places[size] = {"One": (dock.x / screen.scale, (dock.y + dock.height + 6) / screen.scale)}
    beside = unread_line(screen.now(picture=PICTURE))[1]
    assert beside.x >= dock.x + dock.width
    del screen._own.places[size]
    assert unread_line(screen.now(picture=PICTURE))[1] == under
    screen.press("Settings", PICTURE)
    assert unread_line(screen.now(picture=PICTURE))[1].x >= dock.x + dock.width


def test_the_line_stays_under_the_dock_while_the_cards_keep_clear_of_a_wider_minimap_seen_before():
    screen, now = with_now(unread(NAME))
    screen.view.update(areas={"minimap": [0, 0, 560, 66]}, minimap_right=400, minimap_bottom=226)
    screen.now(picture=PICTURE)
    now[0] = 1.0
    screen.view["minimap_right"] = MINIMAP_RIGHT
    shapes = screen.now(picture=PICTURE)
    dock, line = surfaces(shapes)[-1], unread_line(shapes)[1]
    assert dock.x == line.x == MINIMAP_RIGHT + 10 and dock.y + dock.height < line.y < dock.y + dock.height + 10


def test_the_line_is_faint_over_the_item_details_unless_the_mouse_is_over_it():
    """They open anywhere, and the line does not move out of their way."""
    screen, now = with_now(unread(NAME))
    pointer = [None]
    screen.pointer = lambda: pointer[0]
    faint = lambda: (lambda text, surface: (rect_of(surface), text.opacity, surface.border_opacity))(*unread_line(screen.now(picture=PICTURE)))  # noqa: E731
    where, *clear = faint()
    assert clear == [1, 1]
    screen.view["areas"] = {"descriptions": [where.x + 10, where.y + 4, 400, 300]}
    faint()
    now[0] = 1.0  # an area counts once it has stayed for a moment
    assert faint() == (where, look.DIMMED, look.DIMMED)
    pointer[0] = (where.x + 5, where.y + 5)
    assert faint() == (where, 1, 1)


def test_a_card_folded_for_want_of_room_does_not_say_it():
    from test_host import plugin
    screen, now = with_now(unread(NAME, told_by=["Tall"]), plugin("Tall", [[(f"row {i:02}",)] for i in range(14)]), status_bar=737)
    screen.now(picture=(300, 768))
    assert screen._unread_now(screen.view) == ""
    screen.view["areas"] = {"inventory": [0, 130, 300, 345]}  # 14 rows do not fit below it
    for now[0] in (1, 2):
        screen.now(picture=(300, 768))
    assert screen._for_room == {"Tall"} and screen._unread_now(screen.view) == NAME


@pytest.mark.parametrize("odd", ["One", None, 3, ["One"], [{}], [{"plugin": None}], [{"plugin": ["One"], "at": [[0]]}], {"plugin": "One", "at": [[0]]},
                                 *([{"plugin": "One", "at": at}] for at in (None, 0, [], [0], [[]], [["0"]], [[[0]]], [[True, 0.0]], [[0], [9]], [[-1]]))])
def test_an_odd_told_by_is_nobody(odd):
    from test_host import plugin
    screen, _ = with_now([{"unread": [{"short": NAME, "told_by": odd}]}], plugin("One", [[("hello",)]]))
    assert unread_line(screen.now(picture=PICTURE)) is not None


def test_a_plugin_whose_group_the_player_hid_does_not_say_it():
    """The numbers are those of the view's panel, whatever is hidden before a part."""
    from test_host import plugin
    given = plugin("One", [[(word,)] for word in ("deals", "checks", "last")])
    for part, group in zip(given["panel"], ("deals", "checks")):
        part["when"] = {group: True}
    screen, _ = with_now(unread(NAME, told_by=["One"]), {**given, "groups": [{"name": name, "description": "", "shown": True} for name in ("checks", "deals")]})
    by = screen.view["now"][0]["unread"][0]["told_by"][0]
    line = lambda at: by.update(at=at) or unread_line(screen.now(picture=PICTURE)) is not None  # noqa: E731
    assert not line([[1]]) and not line([[0], [2]])
    screen._show("One", "checks", False)
    assert line([[1]]) and line([[0], [1]]) and not line([[0, 1]]) and not line([[0], [2]])  # of one reason another part tells it too; of two both must be drawn
    screen._show("One", "deals", False)
    assert line([[0, 1]]) and not line([[2]])


def test_a_row_behind_more_does_not_say_it():
    """Only what the player sees counts: not the rows that "N more" stands for, nor those that are scrolled away."""
    from test_host import plugin
    rows = [[(f"row {n:02}",)] for n in range(60)]
    screen, now = with_now(unread(NAME, told_by=["Tall"]), plugin("Tall", rows))
    by = screen.view["now"][0]["unread"][0]["told_by"][0]

    def silent():
        """The rows for which the line gives way, and those that are drawn."""
        found = set()
        for n in range(60):
            by["at"] = [[n]]
            shapes = screen.now(picture=PICTURE)
            found |= {n} if unread_line(shapes) is None else set()
        return found, {int(s.text[4:]) for s in deep(shapes) if isinstance(s, Text) and s.text.startswith("row ")}

    told, drawn = silent()
    assert told == drawn == set(range(layout.MOST_LINES))
    screen._more_or_fewer("Tall")
    now[0] += 5
    told, opened = silent()
    assert told == opened > drawn and len(opened) < 60
    screen._scroll["Tall"] = 60
    told, scrolled = silent()
    assert told == scrolled and 59 in scrolled and 0 not in scrolled


def test_a_part_of_which_only_the_beginning_is_drawn_does_not_say_it():
    sizes, drawn = Sizes(1, 1), []
    maker = Cards(sizes, measure, 0.0)
    row = lambda text: {"type": "row", "pieces": [{"text": text}], "wrap": True}  # noqa: E731
    stat = {"type": "stat", "label": "Kills", "value": {"number": 12}}
    card = layout.make_card("One", "One", [row("a"), row("word " * 60), stat, stat, stat, {"type": "section", "title": "s", "parts": [row("a"), row("b")]}, row("z")], maker, lambda id: None)
    of = [line.of for line in card.lines]
    long = of.count((1,))
    assert of == [(0,), *[(1,)] * long, (2, 3), (4,), *[(5,)] * 3, (6,)] and long > 2
    for cap in range(1, card.units + 1):
        shown = len(layout.shown_lines(card, cap)[0])
        drawn.append(layout.parts_in_sight(card, sizes, cap, False, None))
        assert drawn[-1] == {at for each in of[:shown] for at in each if at not in {n for rest in of[shown:] for n in rest}}
    assert drawn[0] == {0} == drawn[long - 1] and {0, 1} <= drawn[long] and drawn[-1] == set(range(7))


def test_no_line_while_everything_is_hidden():
    screen, _ = with_now(unread(NAME))
    screen.press("Hide", PICTURE)
    assert unread_line(screen.now(picture=PICTURE)) is None


def test_a_line_that_is_too_long_is_cut():
    line = layout.now_line("The " + "x" * 200, Sizes(1, 1), measure)
    assert line.text.endswith("…") and line.width <= Sizes(1, 1).notice_most


def test_where_the_line_stands():
    """Under the dock, else under the notices, right of the dock, or above it; over nothing, and nowhere without a free place."""
    sizes, line, dock = Sizes(1, 1), layout.NowLine("The line", 100, 24), Rect(200, 100, 300, 26)
    at = lambda *taken, notices=None, keep=(), picture=PICTURE: layout.now_place(line, dock, notices, keep, taken, sizes, picture)  # noqa: E731
    below, beside, above = Rect(200, 130, 100, 24), Rect(504, 101, 100, 24), Rect(200, 72, 100, 24)
    assert at() == layout.Placed(below)
    assert at(notices=Rect(200, 130, 200, 50)) == layout.Placed(Rect(200, 184, 100, 24))
    under = Rect(150, 150, 100, 100)
    assert at(under).rect == beside and at(keep=[KeepOut(under, "shop")]).rect == beside
    assert at(under, Rect(550, 0, 100, 200)).rect == above
    assert at(under, picture=(560, 768)).rect == above  # it would leave the picture on the right
    assert at(under, Rect(550, 0, 100, 200), Rect(200, 0, 50, 80)) is None
    assert at(keep=[KeepOut(under, "descriptions", dims=True)]) == layout.Placed(below, True)
