"""Shops other players run (`leafpeek.builtin.player_shop`). The captures show other players' names and stay in the owner's data
folder, so these tests read them only where they are, and never write a seller's name or a shop's title here."""

from dataclasses import asdict

import cv2
import numpy as np
import pytest

from leafpeek.builtin import player_shop
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.plugins.market_analyzer.visits import rows_of
from leafpeek.tables import items


def capture(name):
    path = data.recording_path(name) / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's captures of player shops")
    return cv2.imread(str(path))


def read(name):
    return analyse(capture(name), [player_shop.EXTENSION])["player_shop"].value


# (name, count, per_bundle, price, sold) for each row, None for one that cannot be read for certain
ROWS = {
    "capture-20261208-123000": [("Black Sunglasses", 1, 1, 649999, False), ("White Label Ring", 1, 1, 3599999, False),
                                ("Heart Sunglasses", 1, 1, 349999, False), ("Frameless Glasses", 1, 1, 3249999, False),
                                ("Orange Mushroom Balloon", 1, 1, 149999, False), ("Bunny Earmuffs", 1, 1, 349999, False)],
    "capture-20261208-123008": [("Moon Rock", 18, 1, 33333, False), ("Black Crystal", 22, 1, 9999, False), ("Diamond", 74, 1, 3999, False),
                                ("Drake's Blood", 21, 1, 2999, False), ("Dragon Skin", 200, 1, 999, False),
                                ("Shoes Speed Scroll: Chaos", 32, 1, 75000, False)],
    # "One-Handed Blunt Weap..." and "Overall Armor DEF Scroll:..." could each be several scrolls; "Pet Equip Jump Scroll"
    # stops being read at the J after a space
    "capture-20261208-123013": [("Fairy Wand", 1, 1, 79999, False), None, ("Hat Accuracy Scroll: Intermediate", 0, 1, 54999, True),
                                ("Topwear HP Scroll: Intermediate", 0, 1, 19999, True), None, None],
    # "Overall Armor STR Scroll:..." could be several scrolls
    "capture-20261208-123018": [("Spear Attack Scroll: Greater", 1, 1, 29999, False), ("Polearm Attack Scroll: Greater", 1, 1, 49999, False),
                                ("Shoes Speed Scroll: Chaos", 0, 1, 54999, True), ("Shield Accuracy Scroll: Chaos", 1, 1, 9999, False),
                                ("Topwear DEF Scroll: Chaos", 2, 1, 4999, False), None],
}


@pytest.mark.parametrize("name", ROWS)
def test_the_rows_of_the_owner_s_captures(name):
    shop = read(name)
    assert [None if r is None else (r.name, r.count, r.per_bundle, r.price, r.sold) for r in shop.rows] == ROWS[name]
    assert shop.seller  # read, but not written here
    for row in shop.rows:
        if row is not None:
            assert row.id is None or items.by_id(row.id).name == row.name


def test_titles_are_read_where_the_font_has_their_letters():
    assert read("capture-20261208-123000").title and read("capture-20261208-123008").title
    assert read("capture-20261208-123013").title is None  # not every letter of it is matched


def test_the_market_analyzer_takes_the_reading_as_it_is():
    shop = read("capture-20261208-123008")
    rows = rows_of(asdict(shop))
    assert [(r.name, r.count, r.price) for r in rows][:2] == [("Moon Rock", 18, 33333), ("Black Crystal", 22, 9999)]


def test_a_covered_row_is_not_read():
    pixels = capture("capture-20261208-123008").copy()
    pixels[152 + 161 + 40:152 + 161 + 46, 422 + 60:422 + 90] = (40, 200, 40)  # something over the second row's name
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert shop.rows[1] is None and shop.rows[0] is not None and shop.rows[2] is not None


def test_the_player_s_own_shop_is_not_taken_for_another_s():
    """It has the same coin, but no button to buy (m0-p2-1366-sharp-2026-12-03 is captured at full pixel size)."""
    path = data.recording_path("m0-p2-1366-sharp-2026-12-03") / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    pixels = cv2.imread(str(path))
    assert player_shop._coin().places(pixels)  # the coin is there
    assert analyse(pixels, [player_shop.EXTENSION])["player_shop"].reason == "not_open"


@pytest.mark.parametrize("left", range(150, 215, 16))
def test_the_window_stays_found_with_the_pointer_over_the_button_to_buy(left):
    """The player points there to buy; a window lost for 2 seconds would split the Market Analyzer's visit."""
    pixels = capture("capture-20261208-123018").copy()
    pointer = pixels[152 + 117:152 + 145, 422 + 127:422 + 150].copy()  # where it is in that capture, beside the buttons
    pixels[152 + 88:152 + 116, 422 + left:422 + left + 23] = pointer
    assert analyse(pixels, [player_shop.EXTENSION])["player_shop"].value is not None


def test_no_window_is_found_where_there_is_none():
    assert analyse(np.full((768, 1366, 3), 120, np.uint8), [player_shop.EXTENSION])["player_shop"].reason == "not_open"


@pytest.mark.parametrize("shown, expected", [
    ("Moon Rock", ("Moon Rock", 4010107)),
    ("Spear Attack Scroll: Great...", ("Spear Attack Scroll: Greater", 2044302)),
    ("Overall Armor DEF Scroll:...", None),  # Chaos, Greater, Intermediate or Lesser
    ("No Such Item", None),
    ("No Such Ite...", None),
])
def test_a_shown_name_is_looked_up_in_every_category(shown, expected):
    found = items.shown_anywhere(shown)
    assert (None if found is None else (found[0], found[1].id if found[1] else None)) == expected
