"""The description reader: made pictures, and real ones (skipped without the recordings)."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from leafpeek.builtin import descriptions as d
from leafpeek.builtin.descriptions import Equipment, Stat
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data

MAIN = "auto-session-20261204-105026"


def picture(*names, at=(300, 200), seed=1):
    """Descriptions with a name each, side by side, over scenery that shows through."""
    pixels = np.random.default_rng(seed).integers(0, 120, (720, 1280, 3), np.uint8)
    for i, (name, colour) in enumerate(names):
        x, y = at[0] + 238 * i, at[1]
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


def test_an_improved_item_and_the_worn_one():
    found = read(picture(("Dark Avenger (F) (+12)", d.ORANGE), ("Iron Ore", d.WHITE))).value
    assert [(f.name, f.improved, f.gender, f.id) for f in found] == [("Dark Avenger", 12, "F", 1051016), ("Iron Ore", 0, None, 4010001)]


def test_a_covered_name_is_never_read_as_another():
    pixels = picture(("Iron Ore", d.WHITE))
    pixels[200:214, 330:334] = 255  # the mouse's hand has white in it
    assert read(pixels).value is None
    assert read(np.full((720, 1280, 3), 90, np.uint8)).reason == "not_open"


def test_a_name_at_the_edge_of_the_picture():
    assert read(picture(("Iron Ore", d.WHITE), at=(1040, 690))).value[0].name == "Iron Ore"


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
        pixels[y:y + 5, x:x + 5] = (221, 221, 187)  # the mouse's hand on the first dot
        assert read(pixels).reason == "covered"
