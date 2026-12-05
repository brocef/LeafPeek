"""The inventory reader: made pictures, and the recording that was made for it (skipped without it)."""

from collections import Counter

import cv2
import numpy as np
import pytest

from leafpeek.builtin import inventory, shop, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import PanelPlace
from leafpeek.frames import data
from leafpeek.tables import items

RECORDING = data.recording_path("auto-session-20261204-105026")
TITLE = cv2.imread(str(TEMPLATES / "inventory.png"))
PICTURE = np.random.default_rng(1).integers(0, 200, (32, 32, 3), np.uint8)  # an item that no game has


def write_count(picture, text):
    pen = 0
    for digit in text:
        inside, outline = slots._digits()[digit]
        area = picture[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, pen:pen + inside.shape[1]]
        area[outline] = 0
        area[1:-1][inside[1:-1]] = slots._colours(inside)
        pen += inside.shape[1]


def window(contents, at=(100, 50)):
    """A picture with an open inventory. `contents` is the count in each slot."""
    pixels = np.full((720, 1280, 3), 90, np.uint8)
    x, y = at
    pixels[y:y + 276, x:x + 184] = 240
    pixels[y:y + TITLE.shape[0], x:x + TITLE.shape[1]] = TITLE
    for number in range(30):
        row, column = divmod(number, 5)
        slot = pixels[y + 44 + 34 * row:y + 76 + 34 * row, x + 36 * column:x + 36 * column + 32]
        slot[:] = slots.EMPTY
        if number in contents:
            slot[:] = PICTURE
            write_count(slot, contents[number])
    return pixels


@pytest.fixture
def known(monkeypatch):
    monkeypatch.setattr(items, "_pictures", lambda: {slots.fingerprint(PICTURE): "Red Potion"})


def read(pixels):
    return analyse(pixels, [inventory.EXTENSION])["inventory"]


@pytest.mark.parametrize("at", [(0, 0), (100, 50), (1096, 440)])
def test_slots_are_read_wherever_the_window_is(known, at):
    found = read(window({0: "1", 6: "44", 12: "700", 29: "9"}, at)).value.slots
    assert [(i, s.name, s.count, s.id) for i, s in enumerate(found) if not s.empty] == [(0, "Red Potion", 1, 270), (6, "Red Potion", 44, 270), (12, "Red Potion", 700, 270), (29, "Red Potion", 9, 270)]


def test_thousands_of_an_item(known):
    assert [read(window({3: text})).value.slots[3].count for text in ("1000", "2000")] == [1000, 2000]
    assert read(window({4: "2000"})).value.slots[4].count is None  # the last column is cut off in the fourth digit
    assert read(window({4: "200"})).value.slots[4].count == 200


def test_an_unknown_item_and_a_closed_window():
    assert read(window({3: "5"})).value.slots[3] == inventory.Slot()
    assert read(np.full((720, 1280, 3), 90, np.uint8)).reason == "not_open"


def test_the_mouse_on_the_end_of_a_count_never_makes_it_shorter(known):
    pixels = window({0: "100"})
    pixels[50 + 44 + 20:50 + 44 + 31, 100 + 5:100 + 21] = (221, 221, 187)
    assert read(pixels).value.slots[0].count is None


def test_a_picture_is_found_wherever_it_is_exact():
    picture = np.random.default_rng(2).integers(0, 255, (9, 12, 3), np.uint8)
    pixels = np.full((200, 300, 3), 7, np.uint8)
    pixels[20:29, 30:42] = pixels[191:200, 288:300] = pixels[100:109, 100:112] = picture
    pixels[104, 104] += 1
    assert Finder(picture).places(pixels) == [(30, 20), (288, 191)] and Finder(picture).places(pixels[:5]) == []


# Written down by eye: the first view of three tabs.
USE = {0: ("Mokbi Throwing Stars", 0), 5: ("Kumbi Throwing Stars", 44), 6: ("Kumbi Throwing Stars", 700), 9: ("Red Potion", 63), 11: ("Orange Potion", 100), 16: ("White Potion", 72),
       17: ("Orange Potion", 31), 18: ("Blue Potion", 35), 19: ("Warrior Potion", 9), 20: ("Magic Potion", 96), 21: ("Dexterity Potion", 54), 24: ("Arrows for Bows", 19),
       26: ("Pumpkin Pie", 411), 27: ("Pet Food", 74), 28: ("Return Scroll - Nearest Town", 15), 29: ("Return Scroll to Lith Harbor", 4)}
ETC = {0: ("Torn Ledger Pages", 4), 4: ("Bronze Ore", 100), 8: ("Iron Ore", 6), 9: ("Mithril Ore", 4), 10: ("Adamantium Ore", 46), 11: ("Silver Ore", 81), 12: ("Orihalcon Ore", 3), 13: ("Gold Ore", 80),
       14: ("Bronze Ingot", 58), 15: ("Mithril Ingot", 9), 16: ("Adamantium Ingot", 17), 17: ("Silver Ingot", 35), 20: ("Garnet Ore", 29), 24: ("Opal Ore", 37), 26: ("Topaz Ore", 95), 28: ("Black Crystal Ore", 2)}
EQUIP = {0: ("Blood Avarice", 1), 1: ("Blue Bamboo Hat", 1), 2: ("Mithril Maul", 1), 5: ("Niam", 1), 8: ("Eagle Crow", 1), 9: ("Blue Axe", 1), 26: ("Dark Avenger", 1), 29: ("Iron Dagger", 1)}


@pytest.mark.skipif(not RECORDING.exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame, tab, known_slots", [(30, "use", USE), (541, "etc", ETC), (273, "equip", EQUIP)])
def test_the_recorded_tabs(frame, tab, known_slots):
    found = read(cv2.imread(str(RECORDING / f"frames/{frame:06}.png"))).value
    assert found.tab == tab and {i: (found.slots[i].name, found.slots[i].count) for i in known_slots} == known_slots


@pytest.mark.skipif(not RECORDING.exists(), reason="needs the project owner's recordings")
def test_covered_counts_are_not_read_shorter_and_moved_shops_are_read():
    counts, rows, shops = Counter(), 0, set()
    for path in sorted((RECORDING / "frames").iterdir())[::3] + [RECORDING / f"frames/{n:06}.png" for n in (436, 447, 561)]:
        pixels = cv2.imread(str(path))
        found = analyse(pixels, [inventory.EXTENSION, shop.EXTENSION])
        for slot in found["inventory"].value.slots if found["inventory"].value else ():
            if slot.name and slot.count is not None:
                counts[slot.name, slot.count] += 1
        if found["shop"].value:
            place = shop.ShopWindow().locate(np.ascontiguousarray(pixels[::2, ::2]))
            assert isinstance(place, PanelPlace)
            shops.add((place.x, place.y))
            rows += sum(row is not None for row in found["shop"].value.own)
    assert shops == {(220, 152), (411, 173)} and rows > 300
    assert not {("Return Scroll to My Home", 1), ("Blue Potion", 1), ("Screw", 1)} & counts.keys()  # 13, 100 and 10, partly covered
