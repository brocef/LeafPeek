"""Items on cooldown in a browser's pictures: the dark band over the lower part of a slot, found, named under, and its count read.

The whole measurement (every known picture, every row, every place of the hand) is in the work item
2026-12-18-name-an-item-under-a-cooldown-in-a-browser-s-pictures-such-as-return-scroll-to-my-home; here is a chosen part of it."""

from __future__ import annotations

import json
from pathlib import Path

import fakes
import numpy as np
import pytest
from kept_pictures import cleared, kept
from test_inventory import slot_at, through_browser, with_items, write_count
from test_learning import made

from leafpeek import extend
from leafpeek.builtin import inventory, pointer, slots
from leafpeek.engine.analysis import analyse
from leafpeek.engine.learning import name_learned
from leafpeek.frames import pictures
from leafpeek.tables import items
from leafpeek.tables.seen import LearnedPictures, SeenItems

REAL = Path(__file__).parent / "fixtures" / "cooldown"  # real slots on cooldown (crops.json)
STARTS = [(0, 0), (1, 0), (0, 1), (1, 1)]  # where a browser's 2 x 2 blocks of colour can begin
KEPT = [(items.pictured(f), art) for f, art in zip(*items._kept())]
ROWS = [1, 4, 8, 12, 15, 17, 18, 22, 27, 31]
SOFT = ((2, 0.11), (1, 0.75))  # how much the two rows above the band are darkened, measured on the real slots


@pytest.fixture
def browser():
    with extend._reading_as(browser=True):
        yield


def banded(art, row):
    """The picture under a cooldown's band from this row, as the game draws it."""
    dark, picture = slots.cooled(art), art.astype(float)
    picture[row:] = dark[row:]
    for above, share in SOFT:
        if row >= above:
            picture[row - above] += share * (dark[row - above] - art[row - above])
    return np.round(picture).astype(np.uint8)


def sent(arts, start=(0, 0), seed=0):
    """Each slot as a browser sends it, halved again as the core does: all on one sheet, which is far quicker than one by one."""
    cell, wide = 48, 20
    sheet = np.full((-(-len(arts) // wide) * cell, wide * cell, 3), slots.FRAME, np.uint8)
    places = [(i // wide * cell + 8, i % wide * cell + 8) for i in range(len(arts))]
    for (y, x), art in zip(places, arts):
        sheet[y:y + slots.SIZE, x:x + slots.SIZE] = art
    seen = through_browser(sheet, *start, seed=seed)
    return [seen[y:y + slots.SIZE, x:x + slots.SIZE] for y, x in places]


def read(picture, hand=None):
    slot = inventory._slot(picture, None, hand)
    return slot.name, slot.count


@pytest.mark.parametrize("start", STARTS)
def test_the_real_slots_on_cooldown_are_named_with_their_count(browser, start):
    crops = json.loads((REAL / "crops.json").read_text(encoding="utf-8"))["crops"]
    assert len(crops) == 10
    found = sent([pictures.read(REAL / crop["file"]) for crop in crops], start, seed=sum(start))
    assert [read(slot) for slot in found] == [(crop["name"], crop["count"]) for crop in crops]
    assert [slots.cooldown_top(slot) for slot in found] == [crop["row"] for crop in crops]


def test_a_kept_item_under_a_band_is_named_as_itself_or_not_at_all(browser):
    named = many = 0
    for n, row in enumerate(ROWS):
        for (name, _), slot in zip(KEPT, sent([banded(art, row) for _, art in KEPT], STARTS[n % 4], seed=row)):
            found = inventory._slot(slot, None).name
            assert found in (None, name), (name, row, found)
            if row <= 18:
                many, named = many + 1, named + (found is not None)
    assert named >= 0.85 * many


def test_an_item_that_is_not_known_gets_no_other_item_s_name_under_a_band(browser, monkeypatch):
    """Each kept item's own picture is taken away in turn. The two boar teeth are taken for each other, as without a band (docs/items.md)."""
    prints, arts = items._kept()
    teeth = {"Fire Boar's Tooth", "Wild Boar Tooth"}
    for n, row in enumerate((1, 10, 17)):
        for i, slot in enumerate(sent([banded(art, row) for art in arts], STARTS[n], seed=row)):
            others = [j for j in range(len(arts)) if j != i]
            monkeypatch.setattr(items, "_kept", lambda others=others: (tuple(prints[j] for j in others), arts[others]))
            items._kept_cooled.cache_clear()
            found = inventory._slot(slot, None).name
            assert found is None or {found, items.pictured(prints[i])} == teeth, (items.pictured(prints[i]), row, found)
    items._kept_cooled.cache_clear()


def test_an_unknown_item_like_a_known_one_but_for_its_colour_is_not_named(browser):
    """Green Hawkeye, which LeafPeek does not ship, beside Blue Hawkeye, which it does: with up to 30 pixels off, as without a band, it is named Blue."""
    green = pictures.read(REAL / "green-hawkeye.png")
    for start in STARTS:
        assert {inventory._slot(slot, None).name for slot in sent([banded(green, row) for row in range(1, 32)], start)} == {None}


def test_no_kept_picture_without_a_band_is_taken_for_one(browser):
    for start in STARTS:
        assert [name for (name, _), slot in zip(KEPT, sent([art for _, art in KEPT], start)) if slots.cooldown_top(slot) is not None] == []


def test_a_row_of_the_band_s_colour_in_an_item_without_a_band_changes_nothing(browser):
    picture = kept("Red Potion")
    write_count(picture, "63")
    picture[2, 4:10] = slots.cooled(slots.EMPTY)
    (slot,) = sent([picture])
    assert slots.cooldown_top(slot) is None and read(slot) == ("Red Potion", 63)


@pytest.mark.parametrize("row", [1, 12, 18])
def test_a_count_under_a_band_is_read_right_or_not_at_all(browser, row):
    right = 0
    for n, text in enumerate(("8", "17", "96", "100", "552", "1000")):
        arts = []
        for _, art in KEPT[n % 2::2]:
            arts.append(cleared(art))
            write_count(arts[-1], text)
        for slot in sent([banded(art, row) for art in arts], STARTS[n % 4], seed=n):
            name, count = read(slot)
            assert count in (None, int(text)), (name, text, count)
            right += count is not None
    assert right >= 0.8 * 3 * len(KEPT)


def test_a_slot_of_the_last_column_is_named_though_the_window_cuts_it_off(browser):
    """The window's area is 174 pixels wide, so slots in the last column are 30 wide, not 32."""
    art = kept("Return Scroll to My Home")
    for text, count in (("17", 17), ("1000", 1000), ("2000", None), ("200", 200)):  # 2000's last digit is cut off: not 200
        shown = art.copy()
        write_count(shown, text)
        for start in STARTS:
            (slot,) = sent([banded(shown, 9)], start)
            assert read(slot[:, :30]) == ("Return Scroll to My Home", count), text


def under_hand(text, row, form, y, x):
    """The scroll with this count under a band, and the hand with its top left at (y, x) of the slot: the slot as sent, and the hand's
    mask over it as the reader finds it."""
    art = kept("Return Scroll to My Home")
    write_count(art, text)
    canvas = np.full((96, 96, 3), slots.FRAME, np.uint8)
    canvas[32:64, 32:64] = banded(art, row)
    seen = through_browser(fakes.pasted(canvas, *fakes.hand(form), 32 + y, 32 + x))
    over = pointer.hand_over(seen)
    return seen[32:64, 32:64], None if over is None else over[32:64, 32:64]


# Where a hand drawn with the small mouse picture covers the second digit, the search does not find the hand there, and none of its colours
# is in that digit's place: 11 and 17 were read as 1 until a pixel darker or brighter than the band allows said that something is over it.
SHORT = [("11", 15, "leaning-mouse-red", -10, -19), ("11", 15, "leaning-mouse-red", -10, -18), ("11", 15, "leaning-mouse-red", -10, -17),
         ("11", 15, "pointing-thumb-mouse", -10, -19), ("11", 15, "pointing-thumb-mouse", -10, -18), ("11", 15, "pointing-thumb-mouse", -10, -17),
         ("17", 3, "leaning-mouse-red", -10, -19), ("17", 3, "leaning-mouse-red", -10, -18), ("17", 3, "pointing-thumb-mouse", -10, -19),
         ("17", 3, "pointing-thumb-mouse", -10, -18)]


@pytest.mark.parametrize("text, row, form, y, x", SHORT)
def test_a_count_whose_second_digit_the_hand_with_a_mouse_picture_hides_is_not_read_short(browser, text, row, form, y, x):
    assert read(*under_hand(text, row, form, y, x)) == ("Return Scroll to My Home", None)


@pytest.mark.parametrize("form", sorted(fakes.HAND_FORMS))
def test_a_count_under_a_band_is_never_read_short_under_the_hand(browser, form):
    read_right = 0
    for text, row in (("17", 3), ("554", 9)):
        for y in range(-10, 32, 7):
            for x in range(-18, 32, 6):
                name, count = read(*under_hand(text, row, form, y, x))
                assert name in (None, "Return Scroll to My Home") and count in (None, int(text)), (text, y, x, name, count)
                read_right += count is not None
    assert read_right  # the hand is beside the count at some of the places


def test_a_count_whose_next_digit_s_place_the_hand_s_mask_reaches_is_not_read(browser):
    """The mask alone, over a slot with nothing on it: the colour checks would let the count through."""
    art = kept("Return Scroll to My Home")
    write_count(art, "17")
    (slot,) = sent([banded(art, 9)])
    mask = np.zeros((32, 32), bool)
    mask[25, 15] = True  # the place after 17 is columns 13 to 20
    assert read(slot) == ("Return Scroll to My Home", 17) and read(slot, mask) == ("Return Scroll to My Home", None)


def test_the_whole_reader_names_a_slot_under_a_band_and_leaves_no_doubt_about_its_cover():
    pixels = with_items({7: ("Return Scroll to My Home", "17"), 8: ("Red Potion", "63")})
    x, y = slot_at(7)
    pixels[y:y + slots.SIZE, x:x + slots.SIZE] = banded(pixels[y:y + slots.SIZE, x:x + slots.SIZE], 9)
    found = analyse(through_browser(pixels), [inventory.EXTENSION], browser=True)["inventory"].value.slots
    assert [(s.name, s.count, s.id, s.covered) for s in found[7:9]] == [("Return Scroll to My Home", 17, 2030010, None), ("Red Potion", 63, found[8].id, None)]


def learned_from(folder, *named):
    seen = SeenItems(folder)
    for picture, name in named:
        seen.picture(slots.fingerprint(picture), picture, name)
    seen.save()
    learned = LearnedPictures(folder)
    learned.refresh()
    return learned


@pytest.mark.parametrize("name", ["Odd Leaf", None])
def test_a_learned_item_is_named_under_a_band_and_one_without_a_name_stays_unnamed(tmp_path, name):
    item = made(1)
    learned = learned_from(tmp_path, (item, name))
    write_count(item, "37")
    pixels, areas = with_items({}), {}
    x, y = slot_at(7)
    pixels[y:y + slots.SIZE, x:x + slots.SIZE] = banded(item, 9)
    pixels = through_browser(pixels)
    readings = analyse(pixels, [inventory.EXTENSION], areas, browser=True)
    assert readings["inventory"].value.slots[7].name is None
    slot = name_learned(pixels, readings, areas, learned)["inventory"].value.slots[7]
    assert (slot.name, slot.count) == ((name, 37) if name else (None, None))


def test_a_learned_picture_without_a_name_stops_a_shipped_one_from_naming_a_slot_under_a_band(tmp_path):
    other = kept("Return Scroll to My Home")
    other[5:8, 20:22] = 255 - other[5:8, 20:22]  # nearly the same item, which nobody named
    learned, areas = learned_from(tmp_path, (other, None)), {}
    pixels = with_items({7: ("Return Scroll to My Home", "17")})
    x, y = slot_at(7)
    pixels[y:y + slots.SIZE, x:x + slots.SIZE] = banded(pixels[y:y + slots.SIZE, x:x + slots.SIZE], 9)
    pixels = through_browser(pixels)
    readings = analyse(pixels, [inventory.EXTENSION], areas, browser=True)
    assert readings["inventory"].value.slots[7].name == "Return Scroll to My Home"
    assert name_learned(pixels, readings, areas, learned)["inventory"].value.slots[7].name is None
