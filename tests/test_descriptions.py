"""The description reader: made pictures, and real ones (skipped without the recordings)."""

from __future__ import annotations

import time

import cv2
import numpy as np
import pytest

from leafpeek.builtin import descriptions as d
from leafpeek.builtin.descriptions import Equipment, Stat
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import data
from fakes import hand, pasted

MAIN = "auto-session-20261204-105026"


def in_a_box(pixels, x, y, width=d.NARROWEST):
    """The box round a name's rows: as the game's, about 0.3 of what is behind it and a dark blue."""
    box = pixels[y - d.ABOVE_NAME:y + d.NAME_HEIGHT + 3, x:x + width]
    box[:] = 0.3 * box + np.array((55, 8, 8))


def picture(*names, at=(300, 200), seed=1):
    """Descriptions with a name each, side by side, over scenery that shows through their boxes."""
    pixels = np.random.default_rng(seed).integers(0, 120, (720, 1280, 3), np.uint8)
    for i, (name, colour) in enumerate(names):
        x, y = at[0] + 238 * i, at[1]
        in_a_box(pixels, x, y)
        dot = np.array([[abs(c - 2) + abs(r - 2) <= 2 for c in range(5)] for r in range(5)])
        pixels[y + 2:y + 7, x + 3:x + 8][dot] = d.DOT
        ink = d._bold(14).draw(name, 220, start=0)
        pixels[y:y + ink.shape[0], x + d.NAME:x + d.NAME + 220][ink] = colour
    return pixels


def read(pixels):
    return analyse(pixels, [d.EXTENSION])["descriptions"]


@pytest.mark.parametrize("name, improved, gender", [("Iron Ore", 0, None), ("Red Sauna Robe (F)", 0, "F"), ("Return Scroll - Nearest Town", 0, None)])
def test_a_name_is_read_over_any_scenery(name, improved, gender):
    for seed in range(5):
        found = read(picture((name, d.WHITE), seed=seed)).value
        assert [(f.name, f.improved, f.gender) for f in found] == [(name.removesuffix(" (F)"), improved, gender)]


def test_a_maker_s_line_above_the_name_changes_nothing():
    """Made equipment shows the name of the player who made it, "<name>'s" in orange, `OWNER` rows above the item's name. It is outside
    the reader's area, which begins at the name's top, and it is never read. Here a made one, in the Mac's letters."""
    for name, colour in (("Black Red-Lined Shoes", d.WHITE), ("Dark Avenger (F) (+12)", d.ORANGE)):
        plain = picture((name, colour))
        made = plain.copy()
        ink = d._bold(14).draw("Maker's", 120, start=0)
        made[200 - d.OWNER:200 - d.OWNER + ink.shape[0], 360:480][ink] = d.ORANGE
        assert (made != plain).any()
        assert read(made) == read(plain) and read(plain).value is not None


def test_a_name_ends_at_the_border_of_a_box_wider_than_usual():
    """The game widens a box to fit a long name. Its see-through border, white here as a white window stands behind it, is then at
    neither of the two usual places, and the name ends 9 columns before it (a Windows report of 2026-12-14; here in the Mac's letters)."""
    name = "One-Handed Axe Attack Scroll: Intermediate"
    pixels = picture()  # the scenery alone: `picture` draws a name in 220 columns, too few for this one
    x, y = 300, 200
    ink = d._bold(14).draw(name, 400, start=0)
    border = d.NAME + int(np.flatnonzero(ink.any(axis=0))[-1]) + 10  # 9 empty columns after the name's last
    assert border > d.WIDEST
    in_a_box(pixels, x, y, border)
    pixels[y + 2:y + 7, x + 3:x + 8][d.DOT_SHAPE] = d.DOT
    pixels[y:y + ink.shape[0], x + d.NAME:x + d.NAME + 400][ink] = d.WHITE
    pixels[y - 8:y + 40, x + border:x + border + 20] = 255  # the window behind
    pixels[y - 8:y + 40, x + border + 1] = (124, 74, 68)  # the box's last column of its own colour, beyond its border
    found = read(pixels).value or ()
    assert [(f.name, f.id) for f in found] == [(name, 2043101)]


def test_an_improved_item_and_the_worn_one():
    found = read(picture(("Dark Avenger (F) (+12)", d.ORANGE), ("Iron Ore", d.WHITE))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [("Dark Avenger", 12, "F", 1051016), ("Iron Ore", 0, None, 4010001)]


def test_a_name_read_two_ways_is_checked_without_its_endings():
    """A point and a comma look alike, so "Dr. Lim Hat" reads two ways, and only the real name is kept. The check is of the
    name alone: no item is named "Dr. Lim Hat (+3)", so checking the whole text once dropped both readings."""
    found = read(picture(("Dr. Lim Hat (+3)", d.ORANGE))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [("Dr. Lim Hat", 3, None, 1002996)]
    found = read(picture(("Dr. Lim Hat", d.WHITE))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [("Dr. Lim Hat", 0, None, 1002996)]


@pytest.mark.parametrize("shown, colour, expected", [
    ("Red Cloth Vest (F)", d.WHITE, ("Red Cloth Vest", 0, "F", 1041011)),
    ("Red Cloth Vest (M)", d.WHITE, ("Red Cloth Vest", 0, "M", 1040010)),
    ("Dark Shadow Pants (M) (+3)", d.ORANGE, ("Dark Shadow Pants", 3, "M", 1060059)),
    ("Blue Moon (F)", d.WHITE, ("Blue Moon", 0, "F", 1041078)),  # an earring and a female top share the name
    ("Blue Moon (M)", d.WHITE, ("Blue Moon", 0, "M", None)),  # no version of it is for men
    ("Blue Moon", d.WHITE, ("Blue Moon", 0, None, None)),  # without an ending, nothing says which it is
    ("Blue Shark (M)", d.WHITE, ("Blue Shark", 0, "M", None)),  # its only ID is for women, so the gender shown contradicts it
])
def test_the_gender_shown_picks_the_version(shown, colour, expected):
    found = read(picture((shown, colour))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [expected]


@pytest.mark.parametrize("shown, expected", [("Dark Force Horns (M)", 1007167), ("Dark Force Mail (F)", 1057237)])
def test_a_name_that_itself_ends_in_a_gender(shown, expected):
    """A few Cash Shop items have "(M)" or "(F)" in their own name; "Dark Force Horns" without it is another item."""
    found = read(picture((shown, d.WHITE))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [(shown, 0, None, expected)]


def test_a_covered_name_is_never_read_as_another():
    pixels = picture(("Iron Ore", d.WHITE))
    pixels[200:214, 330:334] = 255  # the mouse's hand has white in it
    assert read(pixels).value is None
    assert read(np.full((720, 1280, 3), 90, np.uint8)).reason == "not_open"


def test_a_name_at_the_edge_of_the_picture():
    assert read(picture(("Iron Ore", d.WHITE), at=(1040, 690))).value[0].name == "Iron Ore"


LINE_BELOW = 115  # how far below the name's top every recorded description has its white line


def equipment(pixels, x, y, width=d.WIDTH, mark=True, jobs="ok"):
    """The parts of an equipment description below its name, for a box whose left edge is x and name's top is y: the white
    line, the jobs row (jobs "ok"; "both" gives the first job both colours; None draws none) and the first stat's mark."""
    line = y + LINE_BELOW
    pixels[line, x:x + width] = d.WHITE
    pixels[line, [x - 1, x + width]] = 0  # so that the scenery cannot lengthen the line
    if jobs is not None:
        for i, (a, b) in enumerate(d.JOBS.values()):
            pixels[line - 16:line - 14, x + a:x + a + 2] = d.CAN if i < 2 else d.CANNOT
        if jobs == "both":
            a = d.JOBS["beginner"][0]
            pixels[line - 12:line - 10, x + a + 4:x + a + 6] = d.CANNOT
    if mark:
        pixels[line + d.STATS + 4, x + 4:x + 7] = d.CAN
    return pixels


HAND_PLACES = ((-20, -5), (-12, -10), (-6, -2))  # the hand's top left, from the box's top left; each hides the dot


def covered_dot(pixels, x, y, top, left):
    colours, where = hand()
    return pasted(pixels, colours, where, y + top, x + left)


def margin(pixels, x, y):
    """The box's own colour up its right margin, from the line to the box's top: it says where the dot should be."""
    pixels[y - d.ABOVE_NAME:y + LINE_BELOW + 1, x + d.NARROWEST - 6:x + d.NARROWEST - 3] = (90, 45, 45)
    return pixels


def moved_up(seed, place):
    return covered_dot(margin(equipment(picture(("Iron Ore", d.WHITE), seed=seed), 300, 200), 300, 200), 300, 200, *place)


@pytest.mark.parametrize("place", HAND_PLACES)
@pytest.mark.parametrize("seed", range(5))
def test_an_equipment_description_whose_dot_the_hand_covers_is_covered(seed, place):
    """Criterion 1: the game moved the box up under the pointer, whose hand covers the dot."""
    pixels = moved_up(seed, place)
    assert d._dot().places(pixels) == []
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "covered")


@pytest.mark.parametrize("seed", range(5))
def test_the_same_description_in_full_view_is_read(seed):
    """Criterion 2."""
    reading = read(equipment(picture(("Iron Ore", d.WHITE), seed=seed), 300, 200))
    assert reading.value[0].name == "Iron Ore" and reading.reason != "covered"


@pytest.mark.parametrize("width, mark, jobs", [(d.WIDTH, False, None), (d.WIDTH + 1, True, "ok"), (d.WIDTH, False, "ok"), (d.WIDTH, True, "both")])
def test_a_line_without_the_rest_of_a_description_is_not_taken_for_one(width, mark, jobs):
    """Criterion 3: no dot, and a white line that lacks one of the other parts."""
    for seed in range(3):
        assert read(equipment(picture(seed=seed), 300, 200, width, mark, jobs)).reason == "not_open"


def test_nothing_is_read_from_a_box_found_without_its_dot():
    """Criterion 4: the name is all in view, but the dot is not. No hand lies there, so it is not said to be covered."""
    pixels = margin(equipment(picture(("Iron Ore", d.WHITE)), 300, 200), 300, 200)
    pixels[202:207, 303:308] = 40
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "no_dot")


def test_a_worn_item_is_never_read_for_a_moved_up_box_beside_it():
    """Criterion 12: the hovered box (left) was moved 40 rows higher than the worn item's (right), so its line is 75 rows below
    the worn item's dot, outside the rows `_line_left` looks at."""
    pixels = picture(("Iron Ore", d.WHITE), at=(538, 200))
    left = picture(("Steel Shield", d.WHITE), at=(300, 160), seed=2)
    pixels[150:200, 290:530] = left[150:200, 290:530]
    pixels = covered_dot(margin(equipment(equipment(pixels, 538, 200), 300, 160), 300, 160), 300, 160, *HAND_PLACES[0])
    assert len(d._dot().places(pixels)) == 1
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "covered")


def test_a_requirement_s_digit_is_never_read_as_another():
    """All ten are learned, and no digit is another one with some of its pixels hidden, so a partly covered digit is not read
    as a different one."""
    shapes = {digit: np.frombuffer(key, bool).reshape(7, -1) for key, digit in d._digits().items()}
    assert sorted(shapes) == list("0123456789")
    for a, whole in shapes.items():
        for b, other in shapes.items():
            if a != b and whole.shape == other.shape:
                assert (other & ~whole).any(), f"{b} is a part of {a}"


def test_lines_without_a_jobs_row_do_not_hide_a_moved_up_box():
    """Codex's case in review round 2: the picture of the test above, plus seven white lines with a mark below them but no jobs
    row. They are not boxes, so they must not count towards MOST_BOXES; round 2 counted them, took nothing, and read the worn
    item ("Iron Ore") for the hovered "Steel Shield"."""
    pixels = picture(("Iron Ore", d.WHITE), at=(538, 200))
    left = picture(("Steel Shield", d.WHITE), at=(300, 160), seed=2)
    pixels[150:200, 290:530] = left[150:200, 290:530]
    pixels = covered_dot(margin(equipment(equipment(pixels, 538, 200), 300, 160), 300, 160), 300, 160, *HAND_PLACES[0])
    for i in range(7):
        pixels = equipment(pixels, 1000, 250 + 30 * i, jobs=None)
    assert len(d._dot().places(pixels)) == 1
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "covered")
    assert sorted(d._white_line_boxes(pixels)) == [(300, 275), (538, 315)]  # the two boxes, each found by its parts


def test_a_search_that_cannot_finish_within_its_bound_reads_nothing():
    """More places than MOST_PLACES that look like a box (a line, its ends and the mark) are not looked at further; then
    nothing is read, even beside a dot, since one of them could be the box under the pointer."""
    pixels = picture(("Iron Ore", d.WHITE), at=(538, 200))
    for i in range(d.MOST_PLACES + 1):
        pixels = equipment(pixels, 1000 if i % 2 else 20, 230 + 7 * (i // 2), jobs=None)
    assert len(d._dot().places(pixels)) == 1
    assert d._white_line_boxes(pixels) is None
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "gave_up")


def white_and_marks(kind):
    """Pictures no game draws, in which the white line and the mark below it fit almost everywhere: every other row white and
    the rest CAN; white rows with a CAN row 15 below them, every 16 to 20 rows; and the alternating rows again, but with the
    white rows cut into pieces of exactly WIDTH, so that every part of a box fits, the jobs row included (all CAN), 1,725
    times (no real picture holds more than two boxes, so the search gives up and nothing is read); and the alternating rows
    with only every third pixel of the white rows white, so that a line's first pixel and both its ends fit at about 122,000
    places."""
    pixels = np.zeros((720, 1280, 3), np.uint8)
    if kind == "striped":
        y, k = 0, 0
        while y + 15 < 720:
            pixels[y], pixels[y + 15] = d.WHITE, d.CAN
            y, k = y + 16 + k % 5, k + 1
    else:
        pixels[0::2], pixels[1::2] = d.WHITE, d.CAN
        if kind == "cut":
            pixels[0::2, d.WIDTH::d.WIDTH + 1] = 0
        if kind == "sparse":
            pixels[0::2, 1::3] = pixels[0::2, 2::3] = 0
    pixels.flags.writeable = False  # as the engine gives it
    return pixels


@pytest.mark.timing
@pytest.mark.parametrize("kind, boxes, reason", [("alternating", [], "not_open"), ("striped", [], "not_open"), ("cut", None, "gave_up"), ("sparse", [], "not_open")])
def test_the_search_for_a_box_without_its_dot_stays_quick_on_any_picture(kind, boxes, reason):
    """Criterion 10 on pictures made to be slow: the limit is 5 ms per picture on real ones, so 50 ms is generous. The best of
    five runs is timed, so that a slow or busy machine does not fail it by chance; round 1's code took 103 to 1,008 ms on these.
    In `cut` the search gives up: nothing is read from a picture the game cannot draw."""
    pixels = white_and_marks(kind)
    d._dot().places(pixels)  # as `locate` does first, which converts the picture once for both searches
    d._white_line_boxes(pixels)  # the warm-up; nothing is kept per picture
    times = []
    for _ in range(5):
        start = time.perf_counter()
        assert d._white_line_boxes(pixels) == boxes
        times.append(time.perf_counter() - start)
    assert min(times) < 0.05
    assert read(pixels).reason == reason


ALL = ("beginner", "warrior", "magician", "bowman", "thief")


def needs(level, strength=0, dex=0, int_=0, luk=0, fame=0):
    return tuple(zip(d.REQUIREMENTS, (level, strength, dex, int_, luk, fame)))


# Written down by eye from the pictures: the first description in each.
SEEN = {
    74: ("Dark Master Sergeant", 0, Equipment("Top", None, needs(25, 40, 15), ("warrior",), (Stat("STR", 1), Stat("DEX", 1), Stat("MaxHP", 4, -1), Stat("Weapon Def.", 48, -2)), 7)),
    75: ("Steel Shield", 0, Equipment("Shield", None, needs(15, 20), ("warrior",), (Stat("Weapon Def.", 79, -1),), 7)),
    601: ("Blood Avarice", 0, Equipment("Claw", "Fast", needs(40, 0, 40, 0, 85), ("thief",), (Stat("Weapon Attack", 29), Stat("Accuracy", 1)), 7)),
    606: ("Blue Bamboo Hat", 0, Equipment("Hat", None, needs(25, int_=10), ALL, (Stat("INT", 3, 1), Stat("MaxHP", 6, 1), Stat("Weapon Def.", 22, -2)), 7)),
    714: ("Mithril Maul", 0, Equipment("Two-handed Blunt Weapon", "Average", needs(30, 65, 30), ("warrior",), (Stat("Weapon Attack", 53, 1),), 7)),
    721: ("Sky Sneak Pants", 0, Equipment("Bottom", None, needs(25, 0, 15, 0, 40), ("thief",), (Stat("DEX", 2), Stat("MaxMP", 5), Stat("Weapon Def.", 27, 1)), 7)),
    724: ("Blue Axe", 0, Equipment("Two-handed Axe", "Fast", needs(30, 65, 30), ("warrior",), (Stat("Weapon Attack", 52, 2),), 7)),
    737: ("Niam", 0, Equipment("Two-handed Axe", "Fast", needs(35, 75, 35), ("warrior",), (Stat("Weapon Attack", 55),), 7)),
    740: ("Forked Dagger", 0, Equipment("Dagger", "Fast", needs(27, 0, 22, 0, 54), ("thief",), (Stat("Weapon Attack", 45),), 7)),
    746: ("Weighted Earrings", 0, Equipment("Earrings", None, needs(20), ALL, (Stat("Magic Def.", 24, 2), Stat("Evasion", 1)), 5)),
    762: ("Dark Avenger", 1, Equipment("Outfit", None, needs(35, 0, 25, 0, 60), ("thief",), (Stat("LUK", 9, 3), Stat("MaxHP", 6, 1), Stat("Weapon Def.", 86, 3)), 9)),
    767: ("Blood Avarice", 6, Equipment("Claw", "Fast", needs(40, 0, 40, 0, 85), ("thief",), (Stat("Weapon Attack", 36, 7), Stat("Accuracy", 1)), 0)),
}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame", SEEN)
def test_recorded_equipment(frame):
    found = read(cv2.imread(str(data.recording_path(MAIN) / f"frames/{frame:06}.png"))).value[0]
    assert (found.name, found.improved, found.equipment) == SEEN[frame]


# Every description with (M) or (F) in the owner's Mac recordings, all in this one: the frame, and the name, +N, gender and ID
# of each description in it. The ID's digit for thousands agrees with the gender in every one (docs/game-data.md).
GENDERED = {74: [("Dark Master Sergeant", 0, "M", 1040032)], 183: [("Blue Shark", 0, "F", 1041037)],
            624: [("Red Sauna Robe", 0, "F", 1051004), ("Dark Avenger", 1, "F", 1051016)], 721: [("Sky Sneak Pants", 0, "F", 1061039)]}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame", GENDERED)
def test_recorded_gendered_items(frame):
    found = read(cv2.imread(str(data.recording_path(MAIN) / f"frames/{frame:06}.png"))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == GENDERED[frame]


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
def test_every_recorded_description_has_a_name():
    worn, names = set(), set()
    for path in sorted((data.recording_path(MAIN) / "frames").iterdir())[::2]:
        reading = read(cv2.imread(str(path)))
        assert reading.value or reading.reason == "not_open", path.name
        for i, found in enumerate(reading.value or ()):
            (worn if i else names).add((found.name, found.improved))
    assert worn == {("Meba", 0), ("Dark Pilfer", 0), ("Dark Avenger", 1), ("Emerald Earrings", 2), ("Black Green-Lined Shoes", 0)}
    assert {("Blood Avarice", 6), ("Dagger Attack Scroll: Greater", 0), ("Return Scroll to Forgotten Hollow", 0), ("Emerald Ore", 0)} <= names and len(names) > 75


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
def test_the_worn_item_is_never_taken_for_the_one_under_the_mouse():
    pixels = cv2.imread(str(data.recording_path(MAIN) / "frames/000735.png"))  # the left name is lower than the right one
    assert [found.name for found in read(pixels).value] == ["Mithril War Boots", "Black Green-Lined Shoes"]
    for frame in (735, 767):
        pixels = np.ascontiguousarray(cv2.imread(str(data.recording_path(MAIN) / f"frames/{frame:06}.png"))[::2, ::2])
        x, y = sorted(d._dot().places(pixels))[0]
        pixels[y:y + 5, x:x + 5] = (221, 221, 187)  # a colour of the mouse's hand on the first dot, but no hand
        assert read(pixels).reason == "no_dot"


# The line and its item (`name_line`), on made pictures: a player shop whose rows hold only their name line, and a description
# below and right of the mouse, as the game draws them.
SHOP_AT = (300, 100)  # the player shop window's corner
TINT = (124, 74, 68)  # the description's see-through box over the shop's background


def shop_frame(rows, name="Blue Axe", colour=d.WHITE, row=1, box=(260, 70), size=(720, 1280), down=28):
    """A frame with a player shop whose rows show `rows`, and a description of `name` whose dot puts the mouse on `row`, `down`
    rows below its name line's top. From 19 down (the row begins 5 rows above the line), the point `OWNER` rows higher, where the mouse is when the box has a line
    naming the item's owner above the name, falls on the same row."""
    from leafpeek.builtin import player_shop as ps
    from leafpeek.builtin.gain_messages import font
    from leafpeek.frames import pictures

    pixels = np.random.default_rng(3).integers(0, 120, (*size, 3), np.uint8)
    wx, wy = SHOP_AT
    coin = pictures.read(str(TEMPLATES / "player-shop.png"))
    pixels[wy + ps.COIN[1]:wy + ps.COIN[1] + coin.shape[0], wx + ps.COIN[0]:wx + ps.COIN[0] + coin.shape[1]] = coin
    for i, text in enumerate(rows):
        top = wy + ps.NAME_TOP + i * ps.PITCH
        line = pixels[top:top + ps.LINE, wx + ps.TEXT_X:wx + ps.TEXT_X + ps.TEXT_WIDTH]
        line[:] = ps.FOR_SALE[1]
        if text:
            ink = font().draw(text, ps.TEXT_WIDTH, start=ps.ROW_PEN)
            line[ink] = ps.FOR_SALE[0]
    x, y = wx + 150 + 9, wy + ps.NAME_TOP + row * ps.PITCH + down + 38  # the dot, from the point under the mouse
    pixels[y - 12:y - 12 + box[1], x - 7:x - 7 + box[0]] = TINT
    dot = np.array([[abs(c - 2) + abs(r - 2) <= 2 for c in range(5)] for r in range(5)])
    pixels[y:y + 5, x:x + 5][dot] = d.DOT
    ink = d._bold(14).draw(name, 220, start=0)
    pixels[y - 2:y - 2 + ink.shape[0], x - 3 + d.NAME:x - 3 + d.NAME + 220][ink] = colour
    return pixels


def line_of(pixels):
    from leafpeek.builtin import player_shop

    areas = {}
    readings = analyse(pixels, [d.EXTENSION, player_shop.EXTENSION], areas=areas)
    return d.name_line(pixels, readings, areas)


def test_the_name_line_comes_with_the_text_of_the_row_under_the_mouse():
    pixels = shop_frame(["Opal", "Blue Axe", "Niam"])
    ink, text = line_of(pixels)
    assert text == "Blue Axe"
    assert ink.shape[0] == 13 and ink.dtype == bool
    drawn = d._bold(14).draw("Blue Axe", 220, start=0)  # from where the name begins, as the reader cuts it
    assert (ink == drawn[:, :ink.shape[1]]).all() and not drawn[:, ink.shape[1]:].any() and ink[:, -1].any()


def reason_of(pixels):
    from leafpeek.builtin import player_shop

    areas = {}
    readings = analyse(pixels, [d.EXTENSION, player_shop.EXTENSION], areas=areas)
    return d.why_no_line(pixels, readings, areas)


def test_a_pointer_whose_row_depends_on_the_owner_s_line_gives_no_pairing():
    """The line naming the item's owner is not read. With it the mouse is `OWNER` rows higher than without, so a pairing is
    taken only when both points give the same text (work item 2026-12-14-descriptions-pairing-...)."""
    rows = ["Opal", "Blue Axe", "Niam"]
    assert reason_of(shop_frame(rows, down=4)) == d.ROW_DEPENDS_ON_OWNER  # the higher point is on Opal's row
    assert reason_of(shop_frame(rows, row=0, down=4)) == d.ROW_DEPENDS_ON_OWNER  # the higher point is on no row
    assert reason_of(shop_frame(rows, down=18)) == d.ROW_DEPENDS_ON_OWNER  # the higher point one row above the row
    assert line_of(shop_frame(rows, down=19))[1] == "Blue Axe"  # now both points are on it


def test_two_rows_of_the_same_item_give_it_whichever_the_mouse_is_on():
    assert line_of(shop_frame(["Blue Axe", "Blue Axe", "Niam"], down=4))[1] == "Blue Axe"


def test_a_reason_given_before_is_given_still():
    """A frame refused before is refused for the same reason: those at the lower point come first."""
    pixels = shop_frame(["Opal", ""], down=4)
    assert reason_of(pixels) == "no row or slot under the mouse shows its text"


def test_a_shortened_row_gives_its_text():
    assert line_of(shop_frame(["Opal", "Earring Crit. Damage Scr..."]))[1] == "Earring Crit. Damage Scr..."


def test_a_row_the_pointer_covers_gives_nothing():
    pixels = shop_frame(["Opal", "Blue Axe Blue Axe"])
    from leafpeek.builtin import player_shop as ps

    top = SHOP_AT[1] + ps.NAME_TOP + ps.PITCH
    pixels[top:top + 11, SHOP_AT[0] + ps.TEXT_X + 30:SHOP_AT[0] + ps.TEXT_X + 40] = (221, 221, 187)  # over a letter
    assert line_of(pixels) is None


def test_no_dot_an_orange_name_or_a_box_at_the_frame_s_edge_give_nothing():
    pixels = shop_frame(["Opal", "Blue Axe"])
    pixels[(pixels == d.DOT).all(axis=-1)] = 0
    assert line_of(pixels) is None
    assert line_of(shop_frame(["Opal", "Blue Axe"], colour=d.ORANGE)) is None
    assert line_of(shop_frame(["Opal", "Blue Axe"], box=(1280, 70))) is None  # pushed against the right edge
    assert line_of(shop_frame(["Opal", "Blue Axe"], box=(260, 720))) is None  # and the bottom
    assert line_of(shop_frame(["Opal", "Blue Axe"], box=(260, 70))) is not None


def test_a_box_pushed_against_the_right_edge_is_seen_by_its_real_ending():
    """Along the row above the name the box ends with its tint, one pixel of what is behind, one more pixel of tint, and then
    what is behind it (measured on the owner's Windows pictures and a Mac recording, where a box the game pushed measured 1277
    on a 1280-wide picture before this check looked past the single pixel)."""
    pixels = shop_frame(["Opal", "Blue Axe"], box=(1280, 70))
    pixels[:, 1277] = (255, 255, 255)  # behind the box, through its one clear column
    pixels[:, 1278] = TINT
    pixels[:, 1279] = (231, 231, 230)  # beside the box
    assert d.why_no_line(pixels, *_read(pixels)) == "the box is at the frame's edge"


def test_a_box_pushed_up_from_the_bottom_is_seen_though_the_game_leaves_rows_below_it():
    """The game pushed a box up until it ended 5 rows above the frame's bottom (the owner's task picture
    win-fonts-descriptions-10, where the mouse's hand lay on the box's corner): its last rows are a clear row and one of tint."""
    pixels = shop_frame(["Opal", "Blue Axe"], box=(260, 720))
    pixels[713] = (255, 255, 255)
    pixels[714] = TINT
    pixels[715:] = (220, 146, 0)  # below the box
    assert d.why_no_line(pixels, *_read(pixels)) == "the box is at the frame's edge"


def _read(pixels):
    from leafpeek.builtin import player_shop

    areas = {}
    readings = analyse(pixels, [d.EXTENSION, player_shop.EXTENSION], areas=areas)
    return readings, areas


def test_a_description_beside_another_whose_dot_is_covered_gives_nothing():
    """The one found is then the worn item's, to the right of the one under the mouse. The panel already says "covered" then;
    `name_line` checks it again itself (`_line_left`), as it is given readings and areas from elsewhere."""
    from leafpeek.builtin import player_shop as ps

    pixels = shop_frame(["Opal", "Blue Axe"])
    readings, areas = _read(pixels)  # of the frame without the other description
    x = SHOP_AT[0] + 150 + 9 - d.DOT_AT[0] - d.BESIDE  # the other description's corner
    y = SHOP_AT[1] + ps.NAME_TOP + ps.PITCH + 4 + 38 - d.DOT_AT[1]
    pixels[y + 150, x:x + d.WIDTH] = d.WHITE  # its white line, and nothing white beside it
    pixels[y + 150, [x - 1, x + d.WIDTH]] = 0
    assert d.why_no_line(pixels, readings, areas) == "another description beside it"
    assert line_of(pixels) is None


def with_worn_item(pixels, bottom):
    """The worn item's box beside the one of `shop_frame`, down to this row."""
    dy, dx = (int(n[0]) for n in np.nonzero((pixels == d.DOT).all(axis=-1)))
    x, y = dx - 2 + d.BESIDE, dy  # the dot's first row holds its middle column
    pixels[y - 12:bottom, x - 7:x - 7 + 230] = TINT
    shape = np.array([[abs(c - 2) + abs(r - 2) <= 2 for c in range(5)] for r in range(5)])
    pixels[y:y + 5, x:x + 5][shape] = d.DOT
    return pixels, (x - d.DOT_AT[0], y - d.DOT_AT[1])


def test_a_worn_item_s_box_at_the_frame_s_edge_beside_the_box_gives_no_line():
    """The game then moved both boxes, so the row at the mouse's computed point can be another item's."""
    pixels = shop_frame(["Opal", "Blue Axe"], box=(230, 70))
    assert reason_of(with_worn_item(pixels.copy(), 719)[0]) == "the worn item's box beside it is at the frame's edge"
    pixels, (x, y) = with_worn_item(pixels, 600)
    assert line_of(pixels)[1] == "Blue Axe"
    pixels[y:y + 10, x:x + 10] = TINT  # its dot hidden: only its white line says that it is there
    assert line_of(pixels)[1] == "Blue Axe"
    pixels[y + 150, x:x + d.WIDTH] = d.WHITE
    assert reason_of(pixels) == "the worn item's box beside it is at the frame's edge"


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame", SEEN)
def test_a_recorded_description_with_its_dots_hidden_is_covered(frame):
    """Criterion 5a: real equipment descriptions, the open hand's finger over every dot (its top left 5 rows above and 8 columns
    left of the dot's, where the finger's white and cream cover all of the dot; the old test picture, pasted 2 up and 2 left,
    hid it with a diagonal that is no part of the hand). A dot covered only in part is not found either, which is the case to
    handle."""
    pixels = np.ascontiguousarray(cv2.imread(str(data.recording_path(MAIN) / f"frames/{frame:06}.png"))[::2, ::2])
    colours, where = hand()
    for x, y in d._dot().places(pixels):
        pixels = pasted(pixels, colours, where, y - 5, x - 8)
    assert d._dot().places(pixels) == []
    reading = read(pixels)
    assert (reading.value, reading.reason) == (None, "covered")


# Every recording with an equipment description, and the two where a search for white rows alone is slowest.
WITH_EQUIPMENT = (MAIN, "gameplay-2026-12-03", "gains-bright", "gains-bright-2", "sweatbottom-shop", "m0-p2-dell-2-2026-12-03",
                  "sizes-lg-2026-12-03", "m0-p2-dell-2026-12-03", "game-restart", "m0-interruptions-3-2026-12-02")


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("name", WITH_EQUIPMENT)
def test_no_recorded_picture_without_a_dot_is_taken_for_a_covered_description(name):
    """Criterion 5b: only frame 414 of sizes-lg shows an equipment description without its dot (the hand is on it, and the worn
    item's box beside it shows its own), and it is covered today already."""
    if not data.recording_path(name).exists():
        pytest.skip("needs the project owner's recordings")
    covered, frames = [], data.recording_path(name) / "frames"
    for path in sorted({*sorted(frames.iterdir())[::2], *([frames / "000414.png"] if name == "sizes-lg-2026-12-03" else [])}):
        pixels = cv2.imread(str(path))
        reading = read(pixels)
        if reading.reason == "covered":
            covered.append(path.name)
        elif not d._dot().places(pixels):
            assert reading.reason == "not_open", path.name
    assert covered == (["000414.png"] if name == "sizes-lg-2026-12-03" else [])


# The owner's pictures of 2026-12-25: worn earrings low on the screen, the hand over the dot and the whole name in view.
MOVED_UP = ("description-moved-up-dot-covered-1", "description-moved-up-dot-covered-2")


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("name", MOVED_UP)
def test_a_description_moved_up_under_the_pointer_is_covered(name):
    """Criterion 6: the game itself moved the description up, under the hand."""
    if not data.recording_path(name).exists():
        pytest.skip("needs the project owner's recordings")
    reading = read(cv2.imread(str(data.recording_path(name) / "frames/000001.png")))
    assert (reading.value, reading.reason) == (None, "covered")
