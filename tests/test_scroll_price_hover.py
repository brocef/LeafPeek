"""Where the mouse is when a scrolled item's description shows, on the Mac: crops of the owner's capture
scrolled-item-hover-4 (tests/fixtures/scroll-price/crops.json), pasted into a black frame of the interface's size and read
with the crossover set.

The scrolled-item price item pairs a description with the shop row under the mouse, taking the mouse's point as
`descriptions.HOVERED` from the description's dot (its spec, decision 1). These captures show that offset holds on the Mac
too, measured from the box's top: a description whose item names the player who made or first owned it has a line above
the name, its box begins `OWNER` (24) rows higher, and the point is that much higher than the name alone gives. In this
capture the row below sells the same item at another price, so the uncorrected point would name the wrong price had the
pointer rested a few rows lower.

The reader does not tell whether a box has that line; the verdict checks both points the pointer can be on, the lower one
from the name alone and the higher one `OWNER` rows above it, and gives a price only when they agree (spec decision 1,
"The two-point check"). Plan step 7's `hovered_points` must give the two points these tests take."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from leafpeek.builtin import descriptions as d, player_shop
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.frames import pictures

CROPS = Path(__file__).parent / "fixtures" / "scroll-price"
ABOUT = json.loads((CROPS / "crops.json").read_text(encoding="utf-8"))
EXTENSIONS = [d.EXTENSION, player_shop.EXTENSION]
TOP = 13  # how far above the name's top the box begins when there is no owner's line (captures 1 to 3 of the task)


def frame() -> np.ndarray:
    pixels = np.zeros((720, 1280, 3), np.uint8)
    for crop in ABOUT["crops"]:
        x, y, w, h = crop["x"], crop["y"], crop["width"], crop["height"]
        pixels[y:y + h, x:x + w] = pictures.read(str(CROPS / crop["file"]))
    return pixels


def read():
    pixels, areas = frame(), {}
    readings = analyse(pixels, EXTENSIONS, areas=areas, font_set="crossover")
    return pixels, readings, areas


def name_corner(areas, description) -> tuple[int, int]:
    left, top = corner(areas["descriptions"])
    return left + description.place[0], top + description.place[1]


def box_top(picture: np.ndarray, x: int, y: int) -> int:
    """The first row of the box, up the column 100 pixels right of the name's corner (x, y), where neither line has text."""
    return y - d._box_end(d._tinted(picture[:y + 1, x + 100][::-1])) + 1


def row_at(areas, x: int, y: int) -> tuple[int, int] | None:
    """The shop row that holds the point, and how many rows below that row's top the point is."""
    left, top = corner(areas["player_shop"])
    a, b, w, h = player_shop.ROW_PLACE
    for row in range(player_shop.ROWS):
        row_top = top + b + row * player_shop.PITCH
        if left + a <= x < left + a + w and row_top <= y < row_top + h:
            return row, y - row_top
    return None


def test_the_description_and_the_rows_read():
    _, readings, _ = read()
    description = readings["descriptions"].value[0]
    assert (description.name, description.improved, description.gender) == ("Blue Arten", 2, None)
    assert description.equipment.type == "Gloves" and description.equipment.enhancements == 2
    assert [(s.name, s.total, s.added) for s in description.equipment.stats] == [
        ("INT", 4, 0), ("Magic Attack", 8, 8), ("Weapon Def.", 8, 0), ("Magic Def.", 10, 0), ("Critical Rate", 2, 0)]
    rows = readings["player_shop"].value.rows
    assert [(r.name, r.price, r.sold) for r in rows[:2]] == [("Blue Arten", 999999, False), ("Blue Arten", 269999, False)]


def test_an_owner_s_line_puts_the_box_s_top_24_rows_higher():
    pixels, readings, areas = read()
    x, y = name_corner(areas, readings["descriptions"].value[0])
    assert y - box_top(interface(pixels, areas["descriptions"]), x, y) == TOP + d.OWNER


def test_the_point_taken_from_the_box_s_top_is_the_finger_s_tip_on_the_hovered_row():
    pixels, readings, areas = read()
    x, y = name_corner(areas, readings["descriptions"].value[0])
    picture = interface(pixels, areas["descriptions"])
    top = box_top(picture, x, y)
    point = (x + d.DOT_AT[0] + d.HOVERED[0], top + TOP + d.DOT_AT[1] + d.HOVERED[1])
    assert row_at(areas, *point) == (0, 5)
    around = picture[point[1] - 1:point[1] + 2, point[0] - 1:point[0] + 2]
    assert (around == 0).all(axis=-1).any()  # the hand's black outline


def test_the_point_taken_from_the_name_alone_is_24_rows_low_near_the_next_row_of_the_same_name():
    _, readings, areas = read()
    x, y = name_corner(areas, readings["descriptions"].value[0])
    assert row_at(areas, x + d.DOT_AT[0] + d.HOVERED[0], y + d.DOT_AT[1] + d.HOVERED[1]) == (0, 5 + d.OWNER)


def test_both_points_fall_in_row_0_and_with_the_box_18_rows_lower_in_rows_0_and_1_away_from_the_boundaries():
    """Criterion 8 (a) and (b): as captured, both points are in row 0 (priced 999,999); moved 18 rows lower they fall in
    rows 0 and 1, which sell the item at different prices, and neither is within 4 pixels of a row's top or bottom, so only
    the disagreement of the two prices can refuse it."""
    _, readings, areas = read()
    x, y = name_corner(areas, readings["descriptions"].value[0])
    lower = (x + d.DOT_AT[0] + d.HOVERED[0], y + d.DOT_AT[1] + d.HOVERED[1])
    higher = (lower[0], lower[1] - d.OWNER)
    height = player_shop.ROW_PLACE[3]
    assert [row_at(areas, *point) for point in (higher, lower)] == [(0, 5), (0, 29)]
    assert height - 29 == 7 and player_shop.PITCH - 29 == 11  # the lower point: 7 rows above row 0's bottom, 11 above row 1's top
    moved = [row_at(areas, px, py + 18) for px, py in (higher, lower)]
    assert moved == [(0, 23), (1, 7)]
    assert all(4 < into < height - 4 for _, into in moved)


def test_hovered_points_gives_the_two_points():
    """Plan step 7: `hovered_points` of the crop's description gives the lower point (from the name alone) and the higher one."""
    _, readings, areas = read()
    description = readings["descriptions"].value[0]
    x, y = name_corner(areas, description)
    left, top = corner(areas["descriptions"])
    lower, higher = d.hovered_points(description)
    assert (left + lower[0], top + lower[1]) == (x + d.DOT_AT[0] + d.HOVERED[0], y + d.DOT_AT[1] + d.HOVERED[1])
    assert [row_at(areas, left + px, top + py) for px, py in (higher, lower)] == [(0, 5), (0, 29)]
    assert not description.at_edge
