"""A description's name that the item's own picture reaches, with its glow or its tip (work item
2026-12-22-descriptions-a-name-does-not-read-where-the-item-s-tall-picture-reaches-up-beside-it-as-with-crescent): a real one, and drawn ones
with a glow over some of their pixels or a tip under them. A wrong name is worse than none."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from chrome_like import LINED_UP, SENDERS, STARTS, analysed, through_browser
from leafpeek import extend
from leafpeek.builtin import descriptions as d
from leafpeek.engine.analysis import analyse
from leafpeek.frames import pictures
from leafpeek.tables import items
import test_descriptions

CROP = Path(__file__).parent / "fixtures" / "glowing-name" / "dark-seraphim.png"
GLOW = (200, 90, 105)  # the glow's own colour in these made pictures: it takes less of the blue than of the rest, as the real one


def picture(*names):
    """A drawn description on the box's own colour, which the game always shows around a name."""
    pixels = test_descriptions.picture(*names)
    box = pixels[190:420, 300:540]
    ground = ~d._is(box, d.DOT, d.WHITE, d.ORANGE)
    box[ground] = np.random.default_rng(2).integers((55, 0, 0), (130, 88, 86), (ground.sum(), 3))
    return pixels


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


def test_a_name_without_near_coloured_pixels_is_looked_at_once(monkeypatch):
    looks, look = [], d._name_in
    monkeypatch.setattr(d, "_name_in", lambda *args, **more: looks.append(1) or look(*args, **more))
    assert read(picture(("Iron Ore", d.WHITE))) == ([("Iron Ore", 0, None)], [])
    assert len(looks) == 1


def test_a_name_that_reads_stands_where_a_further_look_gives_none():
    """Nearly white pixels in a name that reads: with them it would not read."""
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


@pytest.mark.parametrize("name, across, expected", [
    ("Orange Striped Trainer", slice(59, d.WIDTH), ("Orange Striped Trainer", 0, None)),  # else "Orange", an item too
    ("Dark Avenger (F)", slice(103, d.WIDTH), ("Dark Avenger", 0, "F")),  # else without its gender, which picks another ID
])
def test_a_name_whose_last_words_alone_lie_under_a_glow_is_not_cut_short(name, across, expected):
    pixels = glowing(name, d.WHITE, 0.04, rows=slice(0, 13), across=across)
    assert d._name_in(pixels[200:, 300:])[:3] == (expected[0].split(" Striped")[0], 0, None)
    assert read(pixels) == ([expected], [])


def two_strengths(strong, faint=0.04):
    pixels = glowing("Orange Striped Trainer", d.WHITE, faint, rows=slice(0, 13), across=slice(9, 59))
    under = pixels[200:213, 359:300 + d.WIDTH]
    under[:] = np.round((1 - strong) * under + strong * np.array(GLOW))
    return pixels


@pytest.mark.parametrize("strong", [0.2, 0.3, 0.45])
def test_a_name_is_not_taken_where_the_line_goes_on_under_a_stronger_glow(strong):
    pixels = two_strengths(strong)
    assert d._name_in(d._without_glow(pixels[200:, 300:]), known_only=True)[0] == "Orange"
    assert read(pixels)[0] == []


@pytest.mark.parametrize("system", SENDERS)
def test_nor_in_a_browser_s_picture(system):
    """There 4% off is still within the limit of the first look, so the first word is 10% off."""
    pixels = two_strengths(0.3, faint=0.1)[100:400, 200:700]
    found = analysed(through_browser(pixels, *LINED_UP, seed=3, noise=1.0, system=system), [d.EXTENSION], LINED_UP, "crossover")[1]
    assert found["descriptions"].value is None and [one.name for one in found["equipment_numbers"].value] == [None]


def glow(pixels, x):
    pixels[200:213, x:540] = np.round(0.3 * pixels[200:213, x:540] + 0.7 * np.array(GLOW))


def hand(pixels, x):
    pixels[204:230, x:x + 20] = 0
    pixels[205:229, x + 1:x + 19] = 255


def window(pixels, x):
    pixels[150:300, x:700] = (170, 150, 140)


def pale_window(pixels, x):
    pixels[150:300, x:700] = 255


COVERS = pytest.mark.parametrize("cover", [glow, hand, window, pale_window])


@COVERS
@pytest.mark.parametrize("letters", ["crossover", "windows"])
@pytest.mark.parametrize("name, end", [("Orange Striped Trainer", "Orange"), ("Dark Avenger (F)", "Dark Avenger")])
def test_a_name_is_not_taken_where_something_covers_the_line_after_it(cover, name, end, letters):
    token = extend._FONT_SET.set(letters)
    try:
        pixels, wide = glowing(name, d.WHITE, 0.04), d._bold(14).draw(end, start=0).shape[1]
    finally:
        extend._FONT_SET.reset(token)
    cover(pixels, 309 + wide + 3)
    assert read(pixels, letters)[0] == []


@COVERS
@pytest.mark.parametrize("system", SENDERS)
def test_nor_is_it_in_a_browser_s_picture(cover, system):
    pixels = glowing("Orange Striped Trainer", d.WHITE, 0.1)
    cover(pixels, 362)
    found = analysed(through_browser(pixels[100:400, 200:700], *LINED_UP, seed=3, noise=1.0, system=system), [d.EXTENSION], LINED_UP, "crossover")[1]
    assert found["descriptions"].value is None and [one.name for one in found["equipment_numbers"].value] == [None]


def test_an_orange_name_is_taken_with_its_end_whatever_follows():
    """It is taken with its closing "(+N)" alone, so nothing of it can be missing."""
    pixels = glowing("Dark Avenger (F) (+12)", d.ORANGE, 0.04)
    window(pixels, 309 + d._bold(14).draw("Dark Avenger (F) (+12)", start=0).shape[1] + 3)
    assert read(pixels) == ([("Dark Avenger", 12, "F")], [])


def test_a_further_look_takes_no_name_that_the_picture_s_edge_may_cut():
    line = glowing("Orange Striped Trainer", d.WHITE, 0.04, rows=slice(0, 13), across=slice(9, d.WIDTH))[200:, 300:]
    assert d._name(line)[0] == "Orange Striped Trainer"
    assert d._name(line[:, :62]) is None


# The name of the owner's Windows report -230919, 126 columns from the name's place: "#" is exact white, "x" black. The tip of the item's
# picture stands under the letters, and its two white pixels in the last row are no letter's.
CRESCENT_POLEARM = """
.......#...............................................................#####.............##...................................
.....#####....................................................##.......######............##...................................
....#....#...##.......#.......##.......#.......#.....##..#...#####.....##...##.....#.....##.....#.......##....##....##.....#..
....#........####...#####....####....####....#####...######..#####.....##...##...#####...##...#####....####...####..#####.###.
...##........##.....#...#...##.......#..#....#...#...##...##..##.......######....#...#...##...#...#.......##..##....##..##..##
...##........##....######....##.....##......######...##...##..##.......#####....##...##..##..######.......##..##....##..##..##
....#........##....#######......#...##......#######..##...##..##.......##.......##...##..##..#######...#..##..##....##..##..##
....#....#...##.....#...........##...#..#....#.......##...##..##.......##........#...#...##...#........#..##..##....##..##..##
.....#####...##.....#####....####....####....#####...##...##...##......##........#####...##...#####....###.#..##....##..##..##
......##.....##.......#.......##.......#.......#.....##...##....#......##..........#.....##.....#.......#..#..##....##..##..##
..................................................xxxx........................................................................
..................................................xxxx........................................................................
................................................xx##..xx......................................................................
""".split()


def crescent_polearm():
    pixels = picture(("Iron Ore", d.WHITE))
    line = pixels[200:213, 309:309 + len(CRESCENT_POLEARM[0])]
    line[:] = 60
    rows = np.array([list(row) for row in CRESCENT_POLEARM])
    line[rows == "#"], line[rows == "x"] = 255, 0
    return pixels


def test_a_name_with_the_tip_of_the_item_s_picture_under_it_is_read():
    assert read(crescent_polearm(), "windows") == ([("Crescent Polearm", 0, None)], [])


@pytest.mark.parametrize("system", SENDERS)
def test_so_it_is_from_a_browser_s_picture(system):
    sent = through_browser(crescent_polearm()[100:400, 200:700], *LINED_UP, seed=3, noise=1.0, system=system)
    found = analysed(sent, [d.EXTENSION], LINED_UP, "windows")[1]
    assert [one.name for one in found["descriptions"].value or ()] == ["Crescent Polearm"]


def with_tip(name, colour=d.WHITE, wide=2):
    """A drawn name with white pixels of its own colour in its last row, under its first letter."""
    pixels = picture((name, colour))
    pixels[212, 309:309 + wide] = colour
    return pixels


@pytest.mark.parametrize("letters", ["crossover", "windows"])
@pytest.mark.parametrize("name, colour, expected", [
    ("Dark Avenger (F)", d.WHITE, ("Dark Avenger", 0, "F")),  # the last pixel of the Mac's ")" is loose too
    ("Dark Avenger (F) (+12)", d.ORANGE, ("Dark Avenger", 12, "F")),
    ("Bloody Mantis (F)", d.WHITE, ("Bloody Mantis", 0, "F")),
    ("Amethyst Ore", d.WHITE, ("Amethyst Ore", 0, None)),  # and that of the "y"
])
def test_a_tip_harms_no_tail(name, colour, expected, letters):
    if letters == "windows" and "(+12)" in name:
        pytest.skip("the Windows letters have no 2 in a +N yet")
    token = extend._FONT_SET.set(letters)
    try:
        pixels = with_tip(name, colour)
    finally:
        extend._FONT_SET.reset(token)
    assert read(pixels, letters) == ([expected], [])


def test_a_tip_beside_the_name_s_end_is_no_next_word():
    pixels = with_tip("Iron Ore")
    pixels[210:213, 366:370] = 255
    assert read(pixels) == ([("Iron Ore", 0, None)], [])


def with_border(name, border):
    """The border shows what is behind the box. After it comes one column of the box's colour, and then the game."""
    pixels = glowing(name, d.WHITE, 0.04)
    pixels[190:240, 300 + border:302 + border] = [[200] * 3, (90, 40, 40)]
    pixels[190:240, 302 + border:330 + border] = 180
    return pixels


@pytest.mark.parametrize("name", ["Crossbow Attack Scroll: Greater", "Red-Dotted Feathered Bandana", "Cape Magic Def. Scroll: Lesser"])
def test_nothing_after_the_box_s_border_is_a_next_word(name):
    """These end 0, 3 and 10 columns before it."""
    assert read(with_border(name, d.BORDER_FROM)) == ([(name, 0, None)], [])


def test_a_column_where_no_border_can_stand_may_hide_a_next_word():
    assert read(with_border("Iron Ore", 68)) == ([], [("name", "letters_unread")])


def test_a_window_where_the_border_can_stand_may_hide_a_next_word():
    """The border is one column wide."""
    name = "Red-Dotted Feathered Bandana"
    pixels = with_border(name, d.BORDER_FROM)
    pixels[150:300, 300 + d.BORDER_FROM:700] = (170, 150, 140)
    assert read(pixels) == ([], [("name", "letters_unread")])


@pytest.mark.parametrize("system", SENDERS)
def test_the_box_s_brightest_colour_hides_nothing_in_a_browser_s_picture(system):
    """What the browser sends for it is a little beyond the box's own colours."""
    pixels = glowing("Dark Avenger (F)", d.WHITE, 0.1)
    box = pixels[190:420, 300:540]
    box[box.max(-1) < 131] = [high for _, high in d.TINTED]
    sent = through_browser(pixels[100:400, 200:700], *LINED_UP, seed=3, noise=1.0, system=system)
    assert not d._tinted(sent[100:110, 220:232]).all()
    found = analysed(sent, [d.EXTENSION], LINED_UP, "crossover")[1]
    assert [(one.name, one.gender) for one in found["descriptions"].value or ()] == [("Dark Avenger", "F")]


@pytest.mark.parametrize("rows", [7, 10, 12])
@pytest.mark.parametrize("colour", [d.WHITE, d.ORANGE])
def test_a_box_whose_name_the_picture_s_lower_edge_cuts_has_no_name(rows, colour):
    assert read(picture(("Iron Ore", colour))[:200 + rows]) == ([], [("name", "letters_unread")])


def test_a_tip_of_one_pixel_is_left_out_too():
    assert read(with_tip("Iron Ore", wide=1)) == ([("Iron Ore", 0, None)], [])


def test_only_a_name_of_the_tables_is_taken_above_a_tip():
    assert read(with_tip("Iron Oro")) == ([], [("name", "letters_unread")])


def test_a_tail_that_a_glow_cuts_loose_makes_no_other_name():
    """A "j" without its row 10 has a loose tail, and without that the ink of an "i", which no item's name has there."""
    pixels = glowing("SF Ninja Mask", d.WHITE, 0.3, rows=slice(10, 11), across=slice(0, 100))
    assert read(pixels) == ([], [("name", "letters_unread")])


# What stands after a name in exact white, which the first look reads (work item 2026-12-25-descriptions-a-name-cut-at-a-word-by-the-picture-s-
# edge-or-another-window-reads-as-a-shorter-item).

def wide_box(name, border=280, behind=180):
    """A name in the box of an item that is no equipment, or in one that the game widened. The border shows what is `behind` the box, as the game after it does."""
    pixels = picture()
    pixels[190:420, 300:302 + border] = (90, 40, 40)
    pixels[190:420, 300 + border] = behind
    pixels[190:420, 302 + border:] = behind
    dot = np.array([[abs(c - 2) + abs(r - 2) <= 2 for c in range(5)] for r in range(5)])
    pixels[202:207, 303:308][dot] = d.DOT
    ink = d._bold(14).draw(name, start=0)
    pixels[200:200 + len(ink), 309:309 + ink.shape[1]][ink] = 255
    return pixels


def end_of(name):
    return 309 + d._bold(14).draw(name, start=0).shape[1]


@COVERS
@pytest.mark.parametrize("letters", ["crossover", "windows"])
@pytest.mark.parametrize("name, end", [("Pink Bunny Cap", "Pink Bunny"), ("Orange Striped Trainer", "Orange"), ("Dark Avenger (F)", "Dark Avenger")])
def test_a_white_name_is_not_taken_where_something_covers_the_line_after_it(cover, name, end, letters):
    with extend._reading_as(False, letters):
        pixels, after = picture((name, d.WHITE)), end_of(end)
    cover(pixels, after + 3)
    found, ((part, code),) = read(pixels, letters)
    # white of a cover counts as ink of the name
    assert found == [] and part == "name" and code == ("letters_unread" if cover in (hand, pale_window) else "end_hidden")


@COVERS
@pytest.mark.parametrize("system", SENDERS)
def test_nor_is_a_white_one_in_a_browser_s_picture(cover, system):
    pixels = picture(("Orange Striped Trainer", d.WHITE))
    cover(pixels, 362)
    found = analysed(through_browser(pixels[100:400, 200:700], *LINED_UP, seed=3, noise=1.0, system=system), [d.EXTENSION], LINED_UP, "crossover")[1]
    assert found["descriptions"].value is None and [one.name for one in found["equipment_numbers"].value] == [None]


@pytest.mark.parametrize("left", [0, 5, 12])
def test_a_white_name_is_not_taken_where_the_picture_ends_just_after_it(left):
    pixels = picture(("Pink Bunny Cap", d.WHITE))
    assert read(pixels[:, :end_of("Pink Bunny") + left])[0] == []


def test_a_name_whose_next_word_alone_is_under_a_strong_glow_is_not_taken():
    pixels = picture(("Orange Striped Trainer", d.WHITE))
    glow(pixels, 358)
    assert read(pixels) == ([], [("name", "end_hidden")])


def test_a_white_name_with_the_box_s_own_colour_after_it_is_taken():
    assert read(picture(("Pink Bunny", d.WHITE))) == ([("Pink Bunny", 0, None)], [])


LONG = "Overall Armor LUK Scroll: Intermediate"  # it ends right at the border


@pytest.mark.parametrize("behind", [180, 255, (60, 60, 60)])
def test_what_stands_beyond_the_box_is_no_next_word(behind):
    """Something dark behind the box gives a border of the box's own colours (the owner's stocking recording, picture 505), and then only the box's width says where it ends."""
    pixels = wide_box(LONG, behind=behind)
    pixels[190:420, 589:] = (120, 200, 240)
    assert read(pixels) == ([(LONG, 0, None)], [])


@pytest.mark.parametrize("behind", [180, (60, 60, 60)])
def test_a_long_name_in_a_box_at_the_picture_s_right_edge_is_taken(behind):
    """The game puts such a box one column from the edge."""
    assert read(wide_box(LONG, behind=behind)[:, :583]) == ([(LONG, 0, None)], [])


def test_a_name_in_a_box_that_the_game_widened_is_taken():
    name = "One-Handed Axe Attack Scroll: Intermediate"
    assert read(wide_box(name, border=end_of(name) - 300 + 9)) == ([(name, 0, None)], [])


def scenery(kind):
    """What can stand behind a box: a border over it has the box's own colours in some rows only."""
    out = np.full((230, 400, 3), (90, 60, 50), np.uint8)
    if kind == "dark above":
        out[16:] = (200, 190, 180)
    elif kind == "dark below":
        out[:16] = (200, 190, 180)
    elif kind == "tiles":
        out = np.random.default_rng(5).integers(20, 200, (29, 50, 3), np.uint8).repeat(8, 0).repeat(8, 1)[:230]
    elif kind == "noise":
        out = np.random.default_rng(3).integers(0, 120, out.shape, np.uint8)
    return out


SCENERY = ["dark above", "dark below", "tiles", "noise"]
LONG_NAMES = [LONG, "Staff Magic Attack Scroll: Intermediate", "The Second Piece of an Ancient Scroll", "One-Handed Axe Attack Scroll: Greater"]


def over(kind, name, width):
    """The name in a box `width` wide over this scenery, which shows through the box and stands bare in its border."""
    pixels, behind = wide_box(name), scenery(kind)
    pixels[190:420, 300:700] = behind
    pixels[190:420, 300:300 + width] = np.round(0.3 * behind[:, :width] + (55, 8, 8)).astype(np.uint8)
    pixels[190:420, 298 + width] = behind[:, width - 2]
    dot, ink = wide_box(name)[202:207, 303:308], d._bold(14).draw(name, start=0)
    pixels[202:207, 303:308][(dot == d.DOT).all(-1)] = d.DOT
    pixels[200:200 + len(ink), 309:309 + ink.shape[1]][ink] = 255
    return pixels


@pytest.mark.parametrize("kind", SCENERY)
@pytest.mark.parametrize("letters", ["crossover", "windows"])
def test_a_border_over_mixed_scenery_is_no_next_word(kind, letters):
    with extend._reading_as(False, letters):
        pictures = {(name, width): over(kind, name, width) for width, names in ((d.WIDEST, LONG_NAMES), (d.NARROWEST, ["Classic Beginnings Label Ring", "Well-Loved Brown Bamboo Hat"])) for name in names}
        assert [d._name(p[200:, 300:], box_end=width if width == d.NARROWEST else None)[0] for (_, width), p in pictures.items()] == [n for n, _ in pictures]
    assert [(name, read(p, letters)) for (name, _), p in pictures.items() if read(p, letters) != ([(name, 0, None)], [])] == []


@pytest.mark.parametrize("kind", SCENERY)
@pytest.mark.parametrize("system, start", [(s, w) for s in SENDERS for w in ((0, 0), (0, 1), (1, 0), (1, 1))])
def test_nor_is_it_one_in_a_browser_s_picture(kind, system, start):
    for name in LONG_NAMES:
        pixels = over(kind, name, d.WIDEST)[100:440, 200:700]
        found = analysed(through_browser(pixels, *start, seed=3, noise=1.0, system=system), [d.EXTENSION], start, "crossover")[1]["descriptions"]
        assert found.value and found.value[0].name == name


def test_equipment_s_box_ends_sooner():
    """With the stats read the box is `NARROWEST` wide, also where its border is as dark as the box."""
    pixels, after = np.full((13, 260, 3), (90, 40, 40), np.uint8), 222
    pixels[:, d.NARROWEST + 1:] = 255
    assert d._goes_on(pixels, after) and not d._goes_on(pixels, after, d.NARROWEST)


def test_no_item_s_name_that_begins_a_longer_one_ends_where_a_usual_box_does():
    """In a widened box the next word then begins before a usual box's end (a space is 3 to 5 columns), so what is looked at there says that it comes."""
    names, letters = {items.straight(one.name) for one in items.table()}, set(d._bold(14).glyphs) | {" "}
    long = [n for n in names if set(n) <= letters and end_of(n) - 300 > d.WIDEST - 8]
    assert long and not [(n, m) for n in long for m in names if m.startswith(n + " ")]


def cut_names():
    """Each name of the tables that begins another's or is followed by a gender, with the longer text."""
    names = {items.straight(one.name): one for one in items.table()}
    words = [(name[:n], name) for name in names for n, c in enumerate(name) if c == " " and name[:n] in names]
    return words + [(items.straight(one.name), f"{items.straight(one.name)} ({g})") for one in items.table() for g in "FM" if one.category == "Equip" and one.of_gender(g)]


@pytest.mark.parametrize("letters", ["crossover", "windows"])
def test_no_item_s_name_is_taken_for_a_longer_one_that_is_cut(letters):
    wrong, seen = [], 0
    with extend._reading_as(False, letters):
        font = d._bold(14)
        for short, long in cut_names():
            if not set(long) <= {*font.glyphs, " "}:
                continue
            seen += 1
            ink, end = font.draw(long, start=0), d.NAME + font.draw(short, start=0).shape[1]
            whole = np.full((30, 480, 3), (90, 40, 40), np.uint8)
            whole[:len(ink), d.NAME:d.NAME + ink.shape[1]][ink] = 255
            covered = whole.copy()
            covered[:, end + 2:] = (170, 150, 140)
            read = [d._name(pixels) for pixels in (whole, covered, whole[:, :end + 2])]
            if not read[0] or read[1:] != [None, None]:
                wrong.append((long, read))
    assert seen > 800 and wrong == []


# A browser's picture shares its colours between neighbours, so a bright item that shows through the box takes the box's own colour beside it out of
# its limits. There a name is asked for what follows it only where a longer name can begin with it.
WAYS = pytest.mark.parametrize("system, start", [(s, w) for s in SENDERS for w in STARTS])


def beside_a_bright_item(name):
    """A description over a blue item with pale spots just after the name, in the colours of the recording's: all are the box's own."""
    pixels = picture((name, d.WHITE))
    item = pixels[196:212, end_of(name) + 3:end_of(name) + 20]
    item[:] = (132, 11, 9)
    item[::4, ::4] = item[1::4, 1::4] = (132, 80, 73)
    return pixels


def sent_reading(pixels, system, start, letters="crossover"):
    sent = through_browser(pixels[100:440, 200:700], *start, seed=3, noise=1.0, system=system)
    return analysed(sent, [d.EXTENSION], start, letters)[1]["descriptions"]


@WAYS
@pytest.mark.parametrize("name", ["Blue Potion", "Fall Store Permit"])
def test_a_bright_item_behind_the_box_loses_no_name_in_a_browser_s_picture(name, system, start):
    """As in frames 407 and 578 of the recording auto-session-20261204-105026."""
    pixels = beside_a_bright_item(name)
    assert read(pixels) == ([(name, 0, None)], [])
    found = sent_reading(pixels, system, start)
    assert found.value and found.value[0].name == name


@WAYS
def test_a_browser_s_name_that_no_longer_one_begins_with_is_taken_beside_a_window(system, start):
    """In the game's own pictures it is not: the question costs no right name there, and a new item can be missing in the tables."""
    pixels = picture(("Iron Ore", d.WHITE))
    window(pixels, end_of("Iron Ore") + 3)
    assert read(pixels) == ([], [("name", "end_hidden")])
    found = sent_reading(pixels, system, start)
    assert found.value and found.value[0].name == "Iron Ore"


@WAYS
@pytest.mark.parametrize("name", ["Orange", "Dark Avenger", "Iron Oro"])
def test_a_browser_s_name_that_may_be_longer_is_not(name, system, start):
    """A longer name begins with the first, the game writes a gender after the second, and the tables do not have the third."""
    pixels = picture((name, d.WHITE))
    assert sent_reading(pixels, system, start).value[0].name == name
    window(pixels, end_of(name) + 3)
    assert sent_reading(pixels, system, start).value is None


@pytest.mark.parametrize("letters", ["crossover", "windows"])
def test_no_name_that_is_not_asked_is_the_beginning_of_another(letters):
    """Not of its letters, and not of its ink either, wherever a cover cuts that."""
    with extend._reading_as(False, letters):
        font, inks = d._bold(14), {}
        for name in {items.straight(one.name) for one in items.table()} | {long for _, long in cut_names()}:
            if set(name) <= {*font.glyphs, " "}:
                inks[name] = font.draw(name, start=0).T.tobytes()  # column after column
    lines = sorted((ink, name) for name, ink in inks.items())
    asked = {short for (ink, short), (after, _) in zip(lines, lines[1:]) if after.startswith(ink)}
    assert len(asked) > 400 and not asked & d._never_longer()


@pytest.mark.parametrize("letters", ["crossover", "windows"])
def test_no_item_s_name_is_taken_for_a_longer_one_that_is_cut_in_a_browser_s_picture(letters):
    """Each name in one of the eight ways, in turn."""
    ways, wrong, seen = [(s, w) for s in SENDERS for w in STARTS], [], 0
    with extend._reading_as(True, letters):
        font = d._bold(14)
        for short, long in cut_names():
            if not set(long) <= {*font.glyphs, " "}:
                continue
            system, start = ways[seen % len(ways)]
            seen += 1
            ink, end = font.draw(long, start=0), d.NAME + font.draw(short, start=0).shape[1]
            whole = np.full((30, 480, 3), (90, 40, 40), np.uint8)
            whole[:len(ink), d.NAME:d.NAME + ink.shape[1]][ink] = 255
            covered = whole.copy()
            covered[:, end + 2:] = (170, 150, 140)
            read = []
            for pixels in (whole, covered, whole[:, :end + 2]):
                sent = through_browser(pixels, *start, seed=seen, noise=1.0, system=system)
                read.append(d._name(d._in_exact_colours(sent, sum(start)), sent=sent))
            if not read[0] or read[1:] != [None, None]:
                wrong.append((long, system, start, read))
    assert seen > 800 and wrong == []
