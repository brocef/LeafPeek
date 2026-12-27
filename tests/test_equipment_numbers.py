"""`equipment_numbers`: a description's stats and remaining slots, given also when its name, its Type or its Attack Speed does not read
(the equipment hover item's spec, section 5, criterion 13), and the tool that counts them in a folder of pictures."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek.builtin import descriptions as d
from leafpeek.builtin.descriptions import Stat
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.plugins.market_analyzer import groups
from leafpeek.tables import equipment
from fakes import hand, pasted
from test_descriptions import MAIN, SEEN, covered_dot, margin, picture
from test_windows_bold12 import CROPS, frame

CROPS_BY_NAME = {crop["shows"]: crop for crop in CROPS}
BOW = CROPS_BY_NAME["Magical Destruction Bow"]  # its "Knockback Chance: 20%" does not read: "%" is not learned on Windows
READABLE = [crop for crop in CROPS if crop is not BOW]


def read(pixels, font_set="windows"):
    return analyse(pixels, [d.EXTENSION], font_set=font_set)


def numbers(pixels, font_set="windows"):
    return read(pixels, font_set)["equipment_numbers"].value


def expected(crop):
    return tuple(Stat(*stat) for stat in crop["expected"]["stats"]), crop["expected"]["enhancements"]


def without_words(monkeypatch):
    """No word of the two lists can be read, as with letters not learned yet."""
    monkeypatch.setattr(d, "TYPES", set())
    monkeypatch.setattr(d, "SPEEDS", set())


def corner(crop):
    (x, y), = d._dot().places(frame(crop))
    return x - d.DOT_AT[0], y - d.DOT_AT[1]


def nameless(crop):
    """The crop's frame with the end of its name covered, so that the name does not read."""
    pixels = frame(crop)
    x, y = corner(crop)
    name = pixels[y:y + d.NAME_HEIGHT, x + d.NAME:x + d.WIDTH]
    end = int(np.flatnonzero(d._is(name, d.WHITE, d.ORANGE).any(axis=0))[-1]) + 1
    name[:, end - 8:end] = 0
    return pixels


def line_tops(crop):
    """The top row, in the frame, of each stat line of the crop's description."""
    x, y = corner(crop)
    return [y + top for top in d._stat_tops(frame(crop)[y:, x:])[1]]


@pytest.mark.parametrize("crop", READABLE, ids=lambda crop: crop["file"])
def test_each_windows_description_gives_the_numbers_read_by_eye(crop):
    found, = numbers(frame(crop))
    assert (found.stats, found.enhancements) == expected(crop)


@pytest.mark.parametrize("crop", READABLE, ids=lambda crop: crop["file"])
def test_the_numbers_do_not_need_the_words(crop, monkeypatch):
    without_words(monkeypatch)
    seen = read(frame(crop))
    found, = seen["equipment_numbers"].value
    assert (found.stats, found.enhancements, found.type) == (*expected(crop), None)
    assert all(one.equipment is None for one in seen["descriptions"].value or ())  # which needs every word, as before


def test_a_stat_whose_number_holds_an_unlearned_letter_gives_no_numbers():
    found, = numbers(frame(BOW))
    assert (found.stats, found.enhancements) == (None, None)


def test_a_description_without_a_readable_name_gives_its_numbers_and_no_name():
    crop = CROPS_BY_NAME["Gold Arbion (+2)"]
    seen = read(nameless(crop))
    assert seen["descriptions"].reason == "unreadable"
    found, = seen["equipment_numbers"].value
    assert (found.name, found.improved, found.gender) == (None, None, None)
    assert (found.stats, found.enhancements, found.type) == (*expected(crop), "Gloves")


def test_an_improved_item_s_name_comes_with_its_n():
    crop = CROPS_BY_NAME["Gold Arbion (+2)"]
    seen = read(frame(crop))
    (found,), (whole,) = seen["equipment_numbers"].value, seen["descriptions"].value
    assert (found.name, found.improved, found.gender) == (whole.name, whole.improved, whole.gender) == ("Gold Arbion", 2, None)
    assert (found.stats, found.enhancements, found.type) == (*expected(crop), "Gloves")


def test_a_made_description_without_any_name():
    crop = CROPS_BY_NAME["Bone Helm"]
    pixels = frame(crop)
    x, y = corner(crop)
    pixels[y:y + d.NAME_HEIGHT, x + d.NAME:x + d.WIDTH] = 0
    seen = read(pixels)
    assert seen["descriptions"].reason == "unreadable"
    found, = seen["equipment_numbers"].value
    assert found.name is None and (found.stats, found.enhancements) == expected(crop)


def test_the_name_type_and_place_come_with_the_numbers():
    seen = read(frame(CROPS_BY_NAME["Bone Helm"]))
    found, = seen["equipment_numbers"].value
    whole, = seen["descriptions"].value
    assert (found.name, found.improved, found.gender, found.type) == ("Bone Helm", 0, None, "Hat")
    assert (found.place, found.at_edge) == (whole.place, whole.at_edge)


# What is not sure gives no numbers

def spoiled(crop, top, left, height, width):
    """The crop's frame with a part of its description hidden by plain grey, from the description's top left."""
    pixels = frame(crop)
    x, y = corner(crop)
    pixels[y + top:y + top + height, x + left:x + left + width] = 90
    return pixels


def nothing_read(pixels):
    return all(found.stats is None and found.enhancements is None for found in numbers(pixels) or ())


@pytest.mark.parametrize("part", ["a stat's name", "a stat's number", "the slots", "a requirement", "a job", "the last line", "the Type's label"])
def test_one_hidden_part_gives_no_numbers(part):
    crop = CROPS_BY_NAME["Bone Helm"]  # Type, STR, MaxHP, Weapon Def., Accuracy, Remaining Enhancements
    line, tops = d._stat_tops(frame(crop)[corner(crop)[1]:, corner(crop)[0]:])
    assert len(tops) == 6
    where = {"a stat's name": (tops[1], 8, d.HEIGHT, 12), "a stat's number": (tops[1], 30, d.HEIGHT, 190), "the slots": (tops[5], 130, d.HEIGHT, 90),
             "a requirement": (line + d.ROW[0], d.NUMBER[0], 7, 20), "a job": (line + d.JOB_ROWS[0], d.JOBS["warrior"][0], 7, 39),
             "the last line": (tops[5], 0, 30, d.WIDTH), "the Type's label": (tops[0], 8, d.HEIGHT, 25)}[part]
    assert not nothing_read(frame(crop))
    assert nothing_read(spoiled(crop, *where))


def test_a_description_without_a_type_line_gives_no_numbers():
    """Every piece of equipment with stats shows one first, so without it a part of the box is missing."""
    crop = CROPS_BY_NAME["Bone Helm"]
    pixels, first = frame(crop), line_tops(crop)[0]
    pixels[first:-d.PITCH] = pixels[first + d.PITCH:].copy()  # the lines below it, moved up over it
    assert len(d._stat_tops(pixels[corner(crop)[1]:, corner(crop)[0]:])[1]) == 5
    assert nothing_read(pixels)


def test_a_description_that_shows_only_a_type_has_no_numbers():
    crop = CROPS_BY_NAME["Bone Helm"]
    x, y = corner(crop)
    tops = line_tops(crop)
    pixels = frame(crop)
    pixels[tops[1]:, :] = 0  # as a cosmetic piece shows itself: nothing below its Type
    found, = numbers(pixels)
    assert (found.stats, found.enhancements, found.type) == (None, None, None)


def test_a_covered_dot_gives_no_value_at_all():
    crop = CROPS_BY_NAME["Bone Helm"]
    x, y = corner(crop)
    seen = read(covered_dot(margin(frame(crop), x, y), x, y, -12, -10))
    assert (seen["equipment_numbers"].value, seen["equipment_numbers"].reason) == (None, "covered")
    assert read(np.full((720, 1280, 3), 90, np.uint8))["equipment_numbers"].reason == "not_open"


@pytest.mark.parametrize("name", ["Bone Helm", "Gold Arbion (+2)", "Sapphire Fitted Mail (F)"])
def test_the_pointer_over_a_description_hides_numbers_and_never_changes_them(name):
    """The hand over every place of the stat lines, every third pixel: the numbers are then as they are, or none."""
    crop = CROPS_BY_NAME[name]
    x, y = corner(crop)
    tops = line_tops(crop)
    colours, where = hand()
    hidden = 0
    for top in range(tops[0] - where.shape[0] + 1, tops[-1] + d.HEIGHT, 3):
        for left in range(x + 10, x + d.WIDTH, 3):
            for found in numbers(pasted(frame(crop), colours, where, top, left)) or ():
                hidden += found.stats is None
                assert found.stats is None or (found.stats, found.enhancements) == expected(crop), (top - y, left - x)
    assert hidden


def test_each_description_keeps_its_place_in_the_value_when_its_numbers_do_not_read():
    """The first is the item under the mouse, so a worn item's numbers must never stand first in place of unread ones."""
    crop = CROPS_BY_NAME["Bone Helm"]
    x, y = corner(crop)
    box = frame(crop)[y - 2:y + 260, x - 2:x + d.WIDTH + 2].copy()
    pixels = np.zeros((720, 1280, 3), np.uint8)
    for left in (300, 300 + d.BESIDE):
        pixels[200:200 + box.shape[0], left:left + box.shape[1]] = box
    both = numbers(pixels)
    assert [found.enhancements for found in both] == [7, 7]
    top = 202 + d._stat_tops(box[2:, 2:])[1][1]
    pixels[top:top + d.HEIGHT, 310:500] = 90  # the left one's first stat
    first, second = numbers(pixels)
    assert (first.stats, first.enhancements) == (None, None) and second.enhancements == 7


def test_a_box_whose_end_is_not_known_counts_as_at_the_picture_s_edge():
    """Neither its name nor its stats say where it ends."""
    pixels = picture(("Iron Ore", d.WHITE))
    box = pixels[198:302, 298:582]
    box[box.max(-1) < 120] = (90, 45, 45)  # the scenery there, so that the name has a box around it
    found, = numbers(pixels.copy(), "crossover")
    assert (found.name, found.at_edge) == ("Iron Ore", False)
    pixels[200:214, 330:334] = 255
    found, = numbers(pixels, "crossover")
    assert (found.name, found.stats, found.at_edge) == (None, None, True)


# Where the mouse points, from the pointer's hand

def with_hand(form, tip, at=(300, 200)):
    """A description whose corner is at `at`, and the hand drawn over it with its tip this far from there. What `mouse` says, from the same corner."""
    crop = CROPS_BY_NAME["Bone Helm"]
    x, y = corner(crop)
    pixels = np.zeros((720, 1280, 3), np.uint8)
    box = frame(crop)[y - 2:y + 260, x - 2:x + d.WIDTH + 2]
    left, top = at[0] - 2, at[1] - 2
    pixels[top:top + box.shape[0], left:left + box.shape[1]] = box[:720 - top]
    _, solid, colours, *_ = next(one for one in d.pointer._forms()[0] if one[0] == form)
    row, column = at[1] + tip[1] - d.TIPS[form][1], at[0] + tip[0] - d.TIPS[form][0]
    pixels[row:row + 32, column:column + 32][solid] = colours[solid]
    found, = numbers(pixels)
    # the reader's area begins at the description's corner, as `place` does
    return found if found.mouse is None else replace(found, mouse=(found.mouse[0] - found.place[0], found.mouse[1] - found.place[1]))


LOWER, HIGHER = (-6, -36), (-6, -60)  # without and with a line naming the item's maker


@pytest.mark.parametrize("form", sorted(d.TIPS))
@pytest.mark.parametrize("point", [LOWER, HIGHER])
@pytest.mark.parametrize("off", [(0, 0), (1, -1), (-2, 2)])
def test_the_hand_says_which_of_the_two_points_the_mouse_is_on(form, point, off):
    found = with_hand(form, (point[0] + off[0], point[1] + off[1]))
    assert found.mouse == point and not found.at_edge


@pytest.mark.parametrize("tip", [(-6, -46), (4, -36), (-6, -75)])
def test_a_hand_that_is_not_where_the_box_puts_it_says_nothing(tip):
    """The box follows the mouse a picture late."""
    assert with_hand("pointing", tip).mouse is None


def test_at_the_picture_s_edge_the_hand_alone_says_where_the_mouse_is():
    found = with_hand("pointing", (-6, 60), at=(300, 520))
    assert found.at_edge and found.mouse == (-6, 60)


@pytest.mark.parametrize("tip, at", [
    ((-60, 60), (300, 520)),  # far left of the box, which the bottom edge pushed up
    ((290, 60), (300, 520)),  # and far right of it
    ((-6, 380), (1050, 300)),  # far below the top of one at the right edge
])
def test_at_the_picture_s_edge_the_hand_is_found_far_from_the_box(tip, at):
    found = with_hand("pointing", tip, at=at)
    assert found.at_edge and found.mouse == tip


def test_a_hand_in_a_browser_s_picture_or_of_a_form_without_a_known_tip_or_one_of_two_says_nothing(monkeypatch):
    assert with_hand("pointing", LOWER).mouse == LOWER
    finds = d.pointer.finds
    for change in (lambda found: found * 2, lambda found: [("another form", *found[0][1:])], lambda found: []):
        with monkeypatch.context() as patch:
            patch.setattr(d.pointer, "finds", lambda area, change=change: change(finds(area)))
            assert with_hand("pointing", LOWER).mouse is None
    said = []
    whole = d._mouse

    def in_a_browser(area, one):
        said.append(whole(area, one))
        with monkeypatch.context() as patch:
            patch.setattr(d.extend, "from_browser", lambda: True)
            said.append(whole(area, one))
        return said[0]

    monkeypatch.setattr(d, "_mouse", in_a_browser)
    with_hand("pointing", LOWER)
    assert said[0] is not None and said[1] is None


def test_without_the_hand_or_the_whole_picture_nothing_is_said():
    crop = CROPS_BY_NAME["Bone Helm"]
    found, = numbers(frame(crop))
    assert found.mouse is None and d._mouse(frame(crop), found) is None


# The owner's recording

@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not data.recording_path(MAIN).exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame_number", SEEN)
def test_the_recorded_descriptions_give_the_same_numbers_without_the_words(frame_number, monkeypatch):
    pixels = cv2.imread(str(data.recording_path(MAIN) / f"frames/{frame_number:06}.png"))
    kit = SEEN[frame_number][2]
    for words in (True, False):
        if not words:
            without_words(monkeypatch)
        found = numbers(pixels, "crossover")[0]
        assert (found.stats, found.enhancements, found.type) == (kit.stats, kit.enhancements, kit.type if words else None)


# Whether numbers fit an item of the tables

HELM, = equipment.of("Bone Helm")
HELM_STATS = (("STR", 4, 0), ("MaxHP", 5, 0), ("Weapon Def.", 49, -1), ("Accuracy", 4, 0))


def test_the_numbers_of_every_windows_description_fit_its_item():
    for crop in CROPS:
        name, gender = d.re.fullmatch(r"(.+?)(?: \(([FM])\))?(?: \(\+\d+\))?", crop["shows"]).groups()
        record, = equipment.of(name, gender)
        stats, left = expected(crop)
        assert groups.misfit(record, [(s.name, s.total, s.added) for s in stats], left) is None, crop["file"]


@pytest.mark.parametrize("stats, left, why", [
    (HELM_STATS, 7, None),
    (HELM_STATS, 0, None),
    (HELM_STATS, 8, "more slots than the item has"),
    ((("STR", 5, 0), *HELM_STATS[1:]), 7, "STR is not the item's"),
    ((("STR", 14, 10), *HELM_STATS[1:]), 2, None),
    ((*HELM_STATS, ("LUK", 3, 3)), 2, None),  # a stat the scrolls added
    ((*HELM_STATS, ("LUK", 3, 0)), 2, "LUK is not the item's"),
    (HELM_STATS[:2] + HELM_STATS[3:], 7, "Weapon Def. is missing"),
    ((*HELM_STATS, ("Knockback Chance", 20, 0)), 7, None),  # the table leaves this line out
])
def test_what_does_not_fit_is_named(stats, left, why):
    assert groups.misfit(HELM, stats, left) == why


def test_a_standard_stat_small_enough_to_have_fallen_to_0_may_be_missing():
    record = equipment.Equipment(1, "Piece", None, 7, {"Accuracy": 1, "Weapon Def.": 50})
    assert groups.misfit(record, [("Weapon Def.", 50, 0)], 7) is None
    assert groups.misfit(record, [("Accuracy", 1, 0)], 7) == "Weapon Def. is missing"


def test_an_item_whose_slots_the_table_lacks_fits_by_its_stats():
    record = equipment.Equipment(1, "Piece", None, None, {"Weapon Def.": 50})
    assert groups.misfit(record, [("Weapon Def.", 50, 0)], 7) is None


# The tool that counts them in a folder

def tool():
    path = Path(__file__).parent.parent / "tools" / "read_equipment_numbers.py"
    spec = importlib.util.spec_from_file_location("read_equipment_numbers", path)
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)  # its dataclass looks its module up there
    spec.loader.exec_module(module)
    return module


def printed(folder, capsys, *frames):
    for number, pixels in enumerate(frames):
        cv2.imwrite(str(folder / f"a-player-{number}.png"), pixels)
    assert tool().main([str(folder), "--font-set", "windows"]) == 0
    return capsys.readouterr().out.splitlines()


def test_the_tool_prints_each_description_once_and_counts_them(tmp_path, capsys):
    helm = CROPS_BY_NAME["Bone Helm"]
    x, y = corner(helm)
    unnamed = nameless(CROPS_BY_NAME["Gold Arbion (+2)"])
    cosmetic = frame(helm)
    cosmetic[line_tops(helm)[1]:, :] = 0
    out = printed(tmp_path, capsys, frame(helm), frame(helm), unnamed, frame(BOW), cosmetic, covered_dot(margin(frame(helm), x, y), x, y, -12, -10))
    assert out[0] == ("  1. Bone Helm: STR 4, MaxHP 5, Weapon Def. 49 (-1), Accuracy 4; 7 slots left; numbers fit it, all slots left"
                      " [2 times, first in picture 1]")
    assert out[1].startswith("  2. name not read: ") and "numbers fit " in out[1] and "NO item" not in out[1]
    assert "NOT READ: line 4 (Knockback Chance) [" in out[2]
    assert "Bone Helm: shows only its Type" in out[3]
    assert out[4:] == ["6 pictures, 1 with a description that is covered or has no dot",
                       "3 different descriptions with stats: 2 read, of which 2 fit the tables, 0 do not, 0 are not in them; 1 not read",
                       "1 more show only a Type"]
    assert "a-player" not in "".join(out)  # nor any file name


def test_the_tool_never_prints_a_line_s_text_that_the_tables_do_not_have():
    found = tool()
    assert found.word("Weapon Def.") == "Weapon Def." and found.word("Somebody") == "another line"


def test_the_tool_says_when_there_are_no_pictures(tmp_path, capsys):
    assert tool().main([str(tmp_path), "--font-set", "windows"]) == 2
    assert capsys.readouterr().out == "No pictures there.\n"
