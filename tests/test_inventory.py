"""The inventory reader: made pictures, and the recording that was made for it (skipped without it)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
import pytest
import fakes
from chrome_like import LINED_UP, STARTS, analysed, as_shown, chrome_like, each_way, moved, starts, through_browser
from kept_pictures import kept

from leafpeek import extend
from leafpeek.builtin import inventory, shop, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.engine.learning import name_learned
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
    pixels[y:y + 276, x:x + 184] = slots.FRAME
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
    assert [(i, s.name, s.count, s.id) for i, s in enumerate(found) if not s.empty] == [(0, "Red Potion", 1, None), (6, "Red Potion", 44, None), (12, "Red Potion", 700, None), (29, "Red Potion", 9, None)]  # two IDs share the name


def test_thousands_of_an_item(known):
    assert [read(window({3: text})).value.slots[3].count for text in ("1000", "2000")] == [1000, 2000]
    assert read(window({4: "2000"})).value.slots[4].count is None  # the last column is cut off in the fourth digit
    assert read(window({4: "200"})).value.slots[4].count == 200


def test_an_unknown_item_and_a_closed_window():
    assert read(window({3: "5"})).value.slots[3] == inventory.Slot()  # it fills its slot, so whether it is covered is not certain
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


# Written down by eye: the first view of three tabs. The Etc tab's first slot has 4 Torn Ledger Pages, whose picture nine other Etc items share: no name, but its number.
USE = {0: ("Mokbi Throwing Stars", 0), 5: ("Kumbi Throwing Stars", 44), 6: ("Kumbi Throwing Stars", 700), 9: ("Red Potion", 63), 11: ("Orange Potion", 100), 16: ("White Potion", 72),
       17: ("Orange Potion", 31), 18: ("Blue Potion", 35), 19: ("Warrior Potion", 9), 20: ("Magic Potion", 96), 21: ("Dexterity Potion", 54), 24: ("Arrows for Bows", 19),
       26: ("Pumpkin Pie", 411), 27: ("Pet Food", 74), 28: ("Return Scroll - Nearest Town", 15), 29: ("Return Scroll to Lith Harbor", 4)}
ETC = {0: (None, 4), 4: ("Bronze Ore", 100), 8: ("Iron Ore", 6), 9: ("Mithril Ore", 4), 10: ("Adamantium Ore", 46), 11: ("Silver Ore", 81), 12: ("Orihalcon Ore", 3), 13: ("Gold Ore", 80),
       14: ("Bronze Ingot", 58), 15: ("Mithril Ingot", 9), 16: ("Adamantium Ingot", 17), 17: ("Silver Ingot", 35), 20: ("Garnet Ore", 29), 24: ("Opal Ore", 37), 26: ("Topaz Ore", 95), 28: ("Black Crystal Ore", 2)}
EQUIP = {0: ("Blood Avarice", 1), 1: ("Blue Bamboo Hat", 1), 2: ("Mithril Maul", 1), 5: ("Niam", 1), 8: ("Eagle Crow", 1), 9: ("Blue Axe", 1), 26: ("Dark Avenger", 1), 29: ("Iron Dagger", 1)}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not RECORDING.exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame, tab, known_slots", [(30, "use", USE), (541, "etc", ETC), (273, "equip", EQUIP)])
def test_the_recorded_tabs(frame, tab, known_slots):
    found = read(cv2.imread(str(RECORDING / f"frames/{frame:06}.png"))).value
    assert found.tab == tab and {i: (found.slots[i].name, found.slots[i].count) for i in known_slots} == known_slots


@pytest.mark.owner_data  # reads the owner's recordings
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


# Pictures from a browser's screen sharing: near colours, never exact (`leafpeek.extend.from_browser`).

HAND = fakes.POINTER_HAND  # the open hand, as the game draws it


def with_items(contents, at=(100, 50)):
    """An open inventory. `contents` gives each filled slot's item and count."""
    pixels = window({}, at)
    x, y = at
    for number, (name, count) in contents.items():
        row, column = divmod(number, 5)
        slot = pixels[y + 44 + 34 * row:y + 76 + 34 * row, x + 36 * column:x + 36 * column + 32]
        slot[:] = kept(name)  # its recorded count cleared
        if count:
            write_count(slot, count)
    tab = x + inventory.TABS["use"]
    pixels[y + inventory.TAB_ROW - 5:y + inventory.TAB_ROW + 6, tab - 10:tab + 20] = inventory.CHOSEN  # a tab, not one pixel
    return pixels


CONTENTS = {2: ("Mokbi Throwing Stars", "700"), 3: ("Red Potion", "63"), 7: ("Pumpkin Pie", "552"), 8: ("Magic Potion", "28"),
            9: ("Warrior Potion", "9"), 15: ("Return Scroll to Lith Harbor", "4"), 21: ("Blue Potion", "150")}


@starts
def test_an_inventory_from_a_browser_is_read_in_full(start):
    found = analysed(through_browser(with_items(CONTENTS), *start, seed=sum(start)), [inventory.EXTENSION], start)[1]["inventory"].value
    assert found.tab == "use"
    read = {i: (s.name, str(s.count)) for i, s in enumerate(found.slots) if not s.empty}
    assert read == CONTENTS


@starts
def test_the_engine_finds_the_start_and_names_every_item_there(tmp_path, monkeypatch, start):
    """A whole double-size picture, the status bar included, as Chrome sends it. These items are not named in a picture that is off when they are
    compared with the game's own colours."""
    from test_learning import made, taught
    from test_status_bar import EXTENSION as STATUS_BAR, doubled_over_a_map

    contents = {3: ("Blood Avarice", None), 7: ("Forked Dagger", None), 8: ("Red Potion", "63")}
    pixels = with_items(contents)
    x, y = slot_at(14)
    pixels[y:y + 32, x:x + 32] = made(1)
    whole, (down, across), areas = doubled_over_a_map("level-42"), start, {}
    whole[100:100 + 2 * 400, 200:200 + 2 * 400] = pixels[:400, :400].repeat(2, 0).repeat(2, 1)
    used, nearest = [], items.nearest
    monkeypatch.setattr(items, "nearest", lambda slot, learned=None, start=None: used.append(start) or nearest(slot, learned, start))
    sent = chrome_like(moved(whole, down, across), noise=1.0)
    readings = analyse(sent, [STATUS_BAR, inventory.EXTENSION], areas, browser=True)
    assert (areas["inventory"].scale, areas["inventory"].down, areas["inventory"].across) == (2, down, across)
    assert used and set(used) == {start}  # the very start: some items are named with a wrong one too
    found = name_learned(sent, readings, areas, taught(tmp_path, (made(1), "Odd Leaf")))["inventory"].value.slots
    assert {n: slot.name for n, slot in enumerate(found) if not slot.empty} == {3: "Blood Avarice", 7: "Forked Dagger", 8: "Red Potion", 14: "Odd Leaf"}


def test_at_normal_size_a_browser_s_picture_has_no_start(tmp_path, monkeypatch):
    from test_learning import made, taught

    used, areas = [], {}
    monkeypatch.setattr(items, "nearest", lambda slot, learned=None, start=None: used.append((learned is not None, start)))
    pixels = through_browser(with_items(CONTENTS))  # near the game's colours, so that no fingerprint matches
    readings = analyse(pixels, [inventory.EXTENSION], areas, browser=True)
    name_learned(pixels, readings, areas, taught(tmp_path, (made(1), "Odd Leaf")))
    assert set(used) == {(False, None), (True, None)}


@pytest.mark.parametrize("start", STARTS[1:], ids=["row-off", "column-off", "both-off"])
def test_the_mouse_over_part_of_an_item_is_weighed_against_its_picture_as_sent(start):
    """Pet Food has the colours of the mouse pointer's hand, of which a picture that is off shows up to 24 pixels fewer. Compared with the game's own
    colours, the hand over it would pass for the item's."""
    pixels = with_items({12: ("Pet Food", None)})
    x, y = slot_at(12)
    names = []
    for _ in range(2):
        names.append(analysed(through_browser(pixels, *start), [inventory.EXTENSION], start)[1]["inventory"].value.slots[12].name)
        pixels[y + 7:y + 12, x + 24:x + 29] = slots.HAND[0]
    assert names == ["Pet Food", None]


# Whether a slot without a name is covered (`Slot.covered`): True only with the pointer's hand found over it, False only in plain view.

COVERED = 12  # the slot looked at, away from the window's edges, unless a test says otherwise
NEAR_BLACK, WHITE, MID_GREY = (30, 25, 20), (255, 255, 255), (128, 128, 128)


def slot_at(number, at=(100, 50)):
    """The left and top of a slot in the picture."""
    return at[0] + 36 * (number % 5), at[1] + 44 + 34 * (number // 5)


def unknown_item(number=COVERED):
    """An inventory with one item that LeafPeek does not know, with the empty slot's colour around it as the game's items have."""
    pixels = window({})
    x, y = slot_at(number)
    pixels[y + 3:y + 29, x + 3:x + 29] = np.random.default_rng(1).integers(0, 200, (26, 26, 3), np.uint8)
    return pixels


def seen_as(pixels, browser, number=COVERED):
    pixels = np.ascontiguousarray(pixels[:340, :300])  # the window and a little more: a browser's picture takes long to make
    found = analyse(as_shown(pixels, browser), [inventory.EXTENSION], browser=bool(browser))["inventory"].value.slots[number]
    assert found.name is None and not found.empty
    return found.covered


@each_way
@pytest.mark.parametrize("number", [0, 4, COVERED, 25, 29])  # the corners too, where the window's edge cuts the frame off
def test_an_unknown_item_in_plain_view_is_not_covered(browser, number):
    assert seen_as(unknown_item(number), browser, number) is False


@each_way
def test_an_item_s_outline_and_shadow_over_its_frame_do_not_cover_it(browser):
    pixels = unknown_item()
    x, y = slot_at(COVERED)
    pixels[y + 8:y + 16, x - 1] = 0
    pixels[y + 32, x + 6:x + 18] = np.round(np.array(slots.FRAME) * 0.6)
    assert seen_as(pixels, browser) is False


@each_way
@pytest.mark.parametrize("form", ["open", "closed", "pointing", "leaning"])
def test_an_unknown_item_under_the_hand_is_covered(browser, form):
    colours, where = fakes.hand(form)
    x, y = slot_at(COVERED)
    assert seen_as(fakes.pasted(unknown_item(), colours, where, y + 6, x + 4), browser) is True


@each_way
@pytest.mark.parametrize("colour", [(0, 0, 0), NEAR_BLACK, WHITE, MID_GREY, slots.FRAME], ids=["black", "near black", "white", "grey", "the frame's colour"])
@pytest.mark.parametrize("text", [False, True])
def test_an_item_wholly_under_a_box_is_never_said_to_be_in_plain_view(browser, colour, text):
    """Such as a description or another window, with or without something drawn on it over the slot."""
    pixels = unknown_item()
    x, y = slot_at(COVERED)
    pixels[y - 10:y + 42, x - 10:x + 42] = colour
    if text:
        pixels[y + 10:y + 20, x + 4:x + 28] = np.random.default_rng(2).integers(0, 200, (10, 24, 3), np.uint8)
    assert seen_as(pixels, browser) is None


@each_way
@pytest.mark.parametrize("colour", [(0, 0, 0), NEAR_BLACK, WHITE, MID_GREY], ids=["black", "near black", "white", "grey"])
def test_an_item_with_one_side_of_its_frame_under_a_box_may_be_covered(browser, colour):
    pixels = unknown_item()
    x, y = slot_at(COVERED)
    pixels[y - 10:y + 42, x - 10:x + 6] = colour
    assert seen_as(pixels, browser) is None


@each_way
@pytest.mark.parametrize("colour", [WHITE, (120, 60, 60)], ids=["white", "blue"])
def test_an_item_with_a_corner_under_a_box_may_be_covered(browser, colour):
    """Less than half of two sides: more than half of each is still the frame's own colour."""
    pixels = unknown_item()
    x, y = slot_at(COVERED)
    pixels[y - 10:y + 12, x - 10:x + 12] = colour
    assert seen_as(pixels, browser) is None


@each_way
def test_an_item_under_a_hand_of_a_form_never_recorded_is_not_said_to_be_in_plain_view(browser):
    """A hand is smaller than a slot, so one that the search does not know may lie inside the frame and leave all of it in view."""
    pixels = unknown_item()
    x, y = slot_at(COVERED)
    pixels[y + 8:y + 16, x + 8:x + 16] = slots.HAND[0]
    assert seen_as(pixels, browser) is None


@each_way
def test_a_named_slot_and_an_empty_one_do_not_say_whether_they_are_covered(browser):
    pixels = with_items(CONTENTS)
    found = read_each_way(pixels, browser).slots
    assert found[3].name and found[0].empty and all(slot.covered is None for slot in found if slot.name or slot.empty)
    assert all(slot.name or slot.empty for slot in found)


LEARNED = Path(__file__).parent / "fixtures" / "browser-learned"  # real slots as Chrome on Windows sent them, and learned pictures (crops.json)


def test_real_slots_from_chrome_on_windows_are_named_by_learned_pictures():
    """All but Aquamarine (slot 19): the Etc item Sparkling Rock has the same picture (`icons.name_in_tab`)."""
    from leafpeek.tables.seen import LearnedPictures

    pixels = window({})
    pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS["etc"]] = inventory.CHOSEN
    doubled = pixels.repeat(2, 0).repeat(2, 1)
    crops = json.loads((LEARNED / "crops.json").read_text(encoding="utf-8"))["crops"]
    for crop in crops:
        x, y = slot_at(crop["slot"] - 1)
        doubled[2 * y - 2:2 * y + 66, 2 * x - 2:2 * x + 66] = cv2.imread(str(LEARNED / crop["file"]))  # the slot with its frame
    pixels, areas = cv2.resize(doubled, pixels.shape[1::-1], interpolation=cv2.INTER_AREA), {}
    readings = analyse(pixels, [inventory.EXTENSION], areas, browser=True)
    learned = LearnedPictures(LEARNED / "items")
    learned.refresh()
    assert len(learned.fingerprints) == 7
    for shown, named in ((readings, {}), (name_learned(pixels, readings, areas, learned),
                                          {18: ("Amethyst", 7), 20: ("Emerald", 13), 21: ("Lupin Doll", 200), 30: ("Processed Leather", 37)})):
        found = {n: slot for n, slot in enumerate(shown["inventory"].value.slots, 1) if not slot.empty}
        assert found.keys() == {crop["slot"] for crop in crops}
        assert {n: (slot.name, slot.count) for n, slot in found.items() if slot.name} == named
        assert all(found[n].covered is False for n in (7, 17, 22, 23)) and all(slot.covered is None for slot in found.values() if slot.name)


@starts
def test_two_items_that_a_browser_cannot_tell_apart_are_both_left_unnamed(start):
    contents = {0: ("Fire Boar's Tooth", "3"), 1: ("Wild Boar Tooth", "5")}
    found = analyse(through_browser(with_items(contents), *start), [inventory.EXTENSION], browser=True)["inventory"].value
    assert [(s.name, s.count) for s in found.slots[:2]] == [(None, None), (None, None)]


@starts
def test_without_being_told_it_came_from_a_browser_its_near_colours_are_not_read(start):
    pixels = through_browser(with_items(CONTENTS), *start)
    assert analyse(pixels, [inventory.EXTENSION])["inventory"].reason == "not_open"  # its title is not there exactly
    with_title = pixels.copy()
    with_title[50:50 + TITLE.shape[0], 100:100 + TITLE.shape[1]] = TITLE
    found = analyse(with_title, [inventory.EXTENSION])["inventory"].value
    # The exact rules alone decide. A row off, the noise happens to give one pixel of the chosen tab its exact colour.
    assert (found.tab is None or (start, found.tab) == ((1, 0), "use")) and not any(s.empty or s.name for s in found.slots)


def pointed(pixels, number, at=(100, 50)):
    """The pointer's hand over a slot, as recorded: over the slot's count."""
    x, y = at
    row, column = divmod(number, 5)
    slot = pixels[y + 44 + 34 * row:y + 76 + 34 * row, x + 36 * column:x + 36 * column + 32]
    shown = HAND[..., 3] > 0
    slot[shown] = HAND[..., :3][shown]
    return pixels


def read_each_way(pixels, browser):
    """The inventory of the pixels themselves, or of the picture a browser sends that begins there (`each_way`)."""
    readings = analysed(through_browser(pixels, *browser), [inventory.EXTENSION], browser)[1] if browser else analyse(pixels, [inventory.EXTENSION])
    return readings["inventory"].value


@each_way
def test_a_count_under_the_pointer_is_not_read_short(browser):
    found = read_each_way(pointed(with_items({21: ("Blue Potion", "150")}), 21), browser)
    assert found.slots[21].count is None


SWEEP = dict(CONTENTS) | {4: ("Orange Potion", "100"), 5: ("Dexterity Potion", "79"), 6: ("White Potion", "72"), 10: ("Kumbi Throwing Stars", "700"), 11: ("Pet Food", "55")}
# Where a form of the hand, its top left there, hid a count's next digit and the count was read short by the colour checks
# alone (as before the hand was found by its pictures): each form pasted at every place over this inventory, 1 pixel apart,
# with the Mac's exact colours (43 places) and through a browser (the two of closed-thumb-out after them, 552 read as 55). For
# example the open hand at (212, 114) read 63 as 6; the closed hand at (137, 242) read 150 as 1. The last two are the hand
# with the small mouse picture drawn over it, measured the same way (Mac only; 79 read as 7): before those forms had pictures
# of their own, the Mac's search did not find them (work item
# 2026-12-14-find-the-pointer-s-hand-when-the-small-mouse-picture-covers-part-of-it-by-cutting-those-sightings-as-their).
SHORT = [("closed", 103, 141), ("closed", 104, 140), ("closed", 104, 141), ("closed", 137, 242), ("closed", 140, 174), ("closed", 176, 140),
         ("closed", 211, 107), ("closed", 212, 107), ("closed-thumb-out", 103, 142), ("closed-thumb-out", 103, 176), ("closed-thumb-out", 104, 142),
         ("closed-thumb-out", 104, 176), ("closed-thumb-out", 111, 176), ("closed-thumb-out", 112, 176), ("closed-thumb-out", 136, 244),
         ("closed-thumb-out", 139, 142), ("closed-thumb-out", 139, 176), ("closed-thumb-out", 144, 244), ("closed-thumb-out", 145, 244),
         ("closed-thumb-out", 175, 108), ("closed-thumb-out", 175, 142), ("closed-thumb-out", 176, 108), ("closed-thumb-out", 183, 108),
         ("closed-thumb-out", 183, 142), ("closed-thumb-out", 184, 108), ("closed-thumb-out", 211, 108), ("closed-thumb-out", 211, 142),
         ("closed-thumb-out", 212, 108), ("closed-thumb-out", 212, 142), ("closed-thumb-out", 244, 108), ("closed-thumb-out", 245, 108),
         ("closed-thumb-out", 252, 108), ("closed-thumb-out", 253, 108), ("leaning", 107, 146), ("leaning-far", 106, 143), ("open", 104, 148),
         ("open", 104, 149), ("open", 140, 182), ("open", 176, 148), ("open", 212, 114), ("open", 212, 115), ("pointing", 106, 147),
         ("pointing-thumb", 106, 147), ("closed-thumb-out", 142, 137), ("closed-thumb-out", 186, 137),
         ("leaning-mouse-red", 109, 147), ("pointing-thumb-mouse", 108, 148)]


@each_way
def test_a_count_whose_next_digit_the_hand_hides_is_never_read_short(browser):
    """Through the reader, which finds the hand itself."""
    clean = with_items(SWEEP)
    truth = [s.count for s in read_each_way(clean, browser).slots]
    assert truth.count(None) == 30 - len(SWEEP)
    for form, x, y in SHORT:
        colours, where = fakes.hand(form)
        pixels = fakes.pasted(clean, colours, where, y, x)
        found = read_each_way(pixels, browser)
        assert all(s.count in (None, t) for s, t in zip(found.slots, truth)), (form, x, y, [(s.count, t) for s, t in zip(found.slots, truth) if s.count not in (None, t)])


# Counts whose last digit is a 1, 2, 4 or 7: with the hand over that digit's lower stroke, little or none of its fill shows
# (a review's sweep over one slot found them read short, 17 as 1, 44 as 4, 554 as 55)
# One case for each count and each way, so that a run with workers spreads them out.
@pytest.mark.parametrize("browser, text", [
    pytest.param(browser, text, id=f"{way}-{text}")
    for way, browser in zip(["exact", "lined-up", "row-off", "column-off", "both-off"], [False, *STARTS])
    for text in (("11", "17", "44", "554") if browser else ("11", "14", "17", "41", "42"))])
def test_a_count_is_never_read_short_wherever_the_hand_is_over_its_slot(browser, text):
    """The open hand at every place, 1 pixel apart, where it overlaps one slot, its shape over the slot given as the reader
    gives it (widened by a pixel in a browser's pictures). At the starts that are off, 3 pixels apart, for the suite's time."""
    from leafpeek import extend
    shown, margin = HAND[..., 3] > 0, 8  # the inventory's background round the slot, for the browser's blur at its edges
    places = range(-31, 32, 3 if browser and browser != LINED_UP else 1)
    token = extend._BROWSER.set(bool(browser))
    try:
        clean = np.full((32 + 2 * margin, 32 + 2 * margin, 3), 221, np.uint8)
        write_count(slot := clean[margin:margin + 32, margin:margin + 32], text)
        slot[slots.DIGITS_TOP + 11:] = PICTURE[slots.DIGITS_TOP + 11:]
        slot[:slots.DIGITS_TOP - 1] = PICTURE[:slots.DIGITS_TOP - 1]
        assert slots.count(as_shown(clean, browser)[margin:margin + 32, margin:margin + 32]) == int(text)
        wrong = []
        for y in places:
            for x in places:
                pixels = clean.copy()
                top, left = margin + y, margin + x
                rows, cols = slice(max(top, 0), top + 32), slice(max(left, 0), left + 32)
                mask = shown[rows.start - top:rows.start - top + pixels[rows, cols].shape[0], cols.start - left:cols.start - left + pixels[rows, cols].shape[1]]
                pixels[rows, cols][mask] = HAND[..., :3][rows.start - top:, cols.start - left:][:mask.shape[0], :mask.shape[1]][mask]
                seen = as_shown(pixels, browser)
                hand = fakes.pasted(np.zeros((*pixels.shape[:2], 1), bool), np.ones((32, 32, 1), bool), shown, top, left)[..., 0]
                if browser:
                    hand = cv2.dilate(hand.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                got = slots.count(seen[margin:margin + 32, margin:margin + 32], hand=hand[margin:margin + 32, margin:margin + 32])
                if got not in (None, int(text)):
                    wrong.append((x, y, got))
        assert not wrong, (text, wrong[:10])
    finally:
        extend._BROWSER.reset(token)


def test_a_name_of_two_categories_is_named_within_the_chosen_tab(monkeypatch):
    monkeypatch.setattr(items, "_pictures", lambda: {slots.fingerprint(PICTURE): "Leaf"})
    pixels = window({0: "5"})
    assert read(pixels).value.slots[0].id is None  # no tab is chosen in the picture: Leaf is an Etc item and a cash hat
    pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS["etc"]] = inventory.CHOSEN
    found = read(pixels).value
    assert (found.tab, found.slots[0].name, found.slots[0].id) == ("etc", "Leaf", 4000011)
    pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS["etc"]] = 240
    pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS["deco"]] = inventory.CHOSEN
    found = read(pixels).value
    assert (found.tab, found.slots[0].id) == ("deco", 1017057)  # the decoration tab holds cash equipment: the Leaf hat


# The chosen tab while it flashes: when a new item arrives in a tab, the game makes it flash. The chosen tab then cycles through three
# pinks and never shows `CHOSEN`; a tab that is not chosen flashes in greys (measured on `report-item-20261216-151046`, `-151057` and
# `auto-session-20261204-105026`). Written out here rather than taken from `inventory`, so that its colours are checked too.
PINKS = [(154, 132, 238), (179, 163, 242), (221, 214, 249)]
GREYS = [(201, 201, 201), (215, 215, 215), (237, 237, 237)]


def tabbed(colours, moved=(0, 0, 0)):
    """An open inventory whose tabs' pixels are the given colours, each moved by `moved` in each channel (as a browser's are)."""
    pixels = window({})
    for tab, colour in colours.items():
        pixels[50 + inventory.TAB_ROW, 100 + inventory.TABS[tab]] = np.clip(np.add(colour, moved), 0, 255)
    return pixels


def flashing_cases():
    """Each case: the tabs' colours and the tab read from them."""
    for pink in PINKS:
        yield {"etc": pink}, "etc"
        yield {"use": pink, "etc": pink}, None  # two tabs that could each be the chosen one: none is
    for grey in GREYS:
        yield {"equip": inventory.CHOSEN, "etc": grey}, "equip"  # a tab that is not chosen flashing beside the chosen one


@pytest.mark.parametrize("colours, tab", list(flashing_cases()))
def test_the_chosen_tab_is_told_while_it_flashes(colours, tab):
    assert read(tabbed(colours)).value.tab == tab


@pytest.mark.parametrize("moved", [(4, -4, 4), (-4, 4, -4)])
@pytest.mark.parametrize("colours, tab", list(flashing_cases()))
def test_the_chosen_tab_is_told_while_it_flashes_in_a_browser(colours, tab, moved):
    assert analyse(tabbed(colours, moved), [inventory.EXTENSION], browser=True)["inventory"].value.tab == tab


REPORTS = {stamp: data.recording_path(f"report-item-20261216-{stamp}") / "frames/000001.png" for stamp in ("151011", "151021", "151046", "151057")}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not all(path.exists() for path in REPORTS.values()), reason="needs the project owner's recordings")
def test_the_owner_s_reports_while_the_etc_tab_flashes():
    found = {stamp: read(cv2.imread(str(path))).value for stamp, path in REPORTS.items()}
    assert {stamp: value.tab for stamp, value in found.items()} == {"151011": "equip", "151021": "equip", "151046": "etc", "151057": "etc"}
    leaf = found["151046"].slots[7]
    assert (leaf.name, leaf.count, leaf.id) == ("Leaf", 24, 4000011)  # Leaf is also a cash hat: the tab decides


@pytest.mark.owner_data  # reads the owner's recordings; learns only into the test's own folder
@pytest.mark.skipif(not all(REPORTS[stamp].exists() for stamp in ("151046", "151057")), reason="needs the project owner's recordings")
def test_an_item_in_a_flashing_tab_is_learned_and_named(tmp_path):
    from leafpeek.builtin import descriptions
    from leafpeek.engine.learning import Learner
    from leafpeek.extend import Reading
    from leafpeek.tables.seen import SeenItems

    learner = Learner(SeenItems(tmp_path))  # an empty folder of learned items, so only these two pictures teach it

    def look(stamp, described=True):
        pixels, areas = cv2.imread(str(REPORTS[stamp])), {}
        readings = analyse(pixels, [shop.EXTENSION, inventory.EXTENSION, descriptions.EXTENSION], areas)
        if not described:  # as a moment later, with the pointer moved off the items
            readings["descriptions"] = Reading.none("not_open")
        return learner.complete(pixels, readings, areas)[0]["inventory"].value

    for _ in range(3):
        look("151046", described=False)  # the Blue Snail Shell's picture is recorded, unnamed
    for _ in range(2):
        last = look("151057")  # its description is open
    assert (last.slots[1].name, last.slots[1].id) == ("Blue Snail Shell", 4000002)


# Which part of the tab is in sight, told by the scroll bar (`InventoryPart`). The pieces in `fixtures/inventory-bar` are the bar alone, cut from the owner's
# own captures on Windows and, as `chrome-…`, from what Chrome sent there.

BAR = inventory.InventoryWindow.areas["scroll_bar"]
BARS = Path(__file__).parent / "fixtures" / "inventory-bar"
PARTS = {"top": 15, "middle": 90, "end": 166, "whole": "whole"}


def with_bar(bar, at=(100, 50), contents=None):
    """An open inventory with this scroll bar: a file's name in `fixtures/inventory-bar`, or its pixels."""
    pixels = window(contents or {}, at)
    x, y = at[0] + BAR.x, at[1] + BAR.y
    pixels[y:y + BAR.height, x:x + BAR.width] = bar if isinstance(bar, np.ndarray) else cv2.imread(str(BARS / f"{bar}.png"))
    return pixels


def part(pixels):
    return analyse(pixels, [inventory.EXTENSION])["inventory_part"]


@each_way
@pytest.mark.parametrize("bar, found", PARTS.items())
def test_the_scroll_bar_says_which_part_of_the_tab_is_in_sight(bar, found, browser):
    if not browser:
        assert part(with_bar(bar)).value == found
        return
    for system in ("mac", "windows"):
        for seed in range(3):
            seen = through_browser(with_bar(bar), *browser, seed=seed, system=system)
            assert analysed(seen, [inventory.EXTENSION], browser)[1]["inventory_part"].value == found


@pytest.mark.parametrize("bar", ["top", "end", "whole"])
def test_the_scroll_bars_that_chrome_sent_are_read(bar):
    with extend._reading_as(True):
        assert inventory.InventoryPart().read(cv2.imread(str(BARS / f"chrome-{bar}.png")))["inventory_part"].value == PARTS[bar]


@pytest.mark.parametrize("row", range(13, 165))
def test_a_handle_is_found_at_every_row(row):
    bar = cv2.imread(str(BARS / "whole.png"))
    arrows, _, handle = inventory._bar()
    bar[:13], bar[189:202], bar[row:row + 25] = arrows[:13], arrows[13:], handle
    assert part(with_bar(bar)).value == row + 2


def test_a_covered_scroll_bar_says_nothing():
    over_handle, hand = with_bar("description-over-handle"), with_bar("middle")
    assert (part(over_handle).value, part(over_handle).reason) == (None, "covered")  # the handle is seen through the description, darker
    hand[50 + BAR.y + 100:50 + BAR.y + 130, 100 + BAR.x + 7:100 + BAR.x + 30] = (221, 221, 187)  # half of the handle under the hand
    assert (part(hand).value, part(hand).reason) == (None, "covered")
    both, whole = cv2.imread(str(BARS / "top.png")), cv2.imread(str(BARS / "whole.png"))
    both[:13] = whole[:13] = 90  # the upper arrow covered: the lower one is enough
    assert part(with_bar(both)).value == 15 and part(with_bar(whole)).value == "whole"
    both[189:] = whole[189:] = 90
    assert part(with_bar(both)).reason == part(with_bar(whole)).reason == "covered"


def test_a_description_over_the_lower_arrow_does_not_hide_the_part():
    assert part(with_bar("description-over-lower-arrow")).value == 15


def test_a_bar_with_two_handles_or_arrows_of_both_colours_says_nothing():
    two, mixed = cv2.imread(str(BARS / "top.png")), cv2.imread(str(BARS / "top.png"))
    two[100:125], mixed[:13] = inventory._bar()[2], cv2.imread(str(BARS / "whole.png"))[:13]
    assert part(with_bar(two)).reason == part(with_bar(mixed)).reason == "covered"


def test_the_inventory_reads_also_where_its_scroll_bar_is_outside_the_picture(known):
    for right in (174, 180, 193):  # the picture ends right after the slots, before the bar, and inside it
        pixels = window({0: "1", 29: "9"})[:, :100 + right]
        found = analyse(pixels, [inventory.EXTENSION])
        assert found["inventory"].value == read(window({0: "1", 29: "9"})).value
        assert (found["inventory_part"].value, found["inventory_part"].reason) == (None, "off_screen")


def test_a_closed_inventory_has_no_part():
    assert part(np.full((720, 1280, 3), 90, np.uint8)).reason == "not_open"


def test_the_part_is_not_announced():
    assert [v.announced for v in inventory.EXTENSION.values if v.name == "inventory_part"] == [False]


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not RECORDING.exists(), reason="needs the project owner's recordings")
@pytest.mark.parametrize("frame, found", [(1, 15), (410, 90), (456, 166), (273, "whole")])
def test_the_recorded_parts(frame, found):
    assert part(cv2.imread(str(RECORDING / f"frames/{frame:06}.png"))).value == found
