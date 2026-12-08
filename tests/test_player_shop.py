"""Shops other players run (`leafpeek.builtin.player_shop`). The captures show other players' names and stay in the owner's data
folder, so these tests read them only where they are, and never write a seller's name or a shop's title here."""

from dataclasses import asdict

import cv2
import numpy as np
import pytest

from leafpeek.builtin import player_shop, status_bar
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
    # "One-Handed Blunt Weap..." and "Overall Armor DEF Scroll:..." could each be several scrolls
    "capture-20261208-123013": [("Fairy Wand", 1, 1, 79999, False), None, ("Hat Accuracy Scroll: Intermediate", 0, 1, 54999, True),
                                ("Topwear HP Scroll: Intermediate", 0, 1, 19999, True), None,
                                ("Pet Equip Jump Scroll: Intermediate", 0, 1, 49999, True)],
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


def test_the_player_s_own_shop_is_read_like_any_other():
    """It has the same window (m0-p2-1366-sharp-2026-12-03 is captured at full pixel size); the Market Analyzer marks it as
    the player's by the seller's name, which here is the character's name in the status bar."""
    path = data.recording_path("m0-p2-1366-sharp-2026-12-03") / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    found = analyse(cv2.imread(str(path)), [player_shop.EXTENSION, status_bar.EXTENSION])
    shop = found["player_shop"].value
    assert shop is not None and len(shop.rows) == 6 and None not in shop.rows
    assert shop.seller and shop.seller == found["character_name"].value  # read, but not written here


def test_the_window_stays_found_with_the_button_to_buy_lit():
    """The pointer lights "BUY ITEM" (capture-20261208-132232); a window lost for 2 seconds would split the Market Analyzer's visit."""
    shop = read("capture-20261208-132232")
    assert shop is not None and shop.seller and len(shop.rows) == 6


@pytest.mark.parametrize("left", range(150, 215, 16))
def test_the_window_stays_found_with_the_pointer_over_the_button_to_buy(left):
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


# The window's corner in the owner's captures, and the scroll bar's track (x, y, width, height) from there
CORNER = (422, 152)


def _track(pixels):
    left, top, width, height = player_shop.TRACK
    x, y = CORNER
    return pixels[y + top:y + top + height, x + left:x + left + width]


@pytest.mark.parametrize("name, first, last", [
    ("capture-20261208-123008", True, False), ("capture-20261208-123013", True, False),  # the thumb at the top
    ("capture-20261208-123000", False, True), ("capture-20261208-123018", False, True),  # and at the bottom
])
def test_the_scroll_bar_says_which_end_of_the_list_is_shown(name, first, last):
    shop = read(name)
    assert (shop.first_row_visible, shop.last_row_visible) == (first, last)
    assert type(shop.first_row_visible) is bool and type(shop.last_row_visible) is bool


@pytest.mark.parametrize("down", range(0, 211 - 28 + 1, 30))
def test_the_scroll_bar_under_the_pointer_is_not_read(down):
    pixels = capture("capture-20261208-123008").copy()
    place = (slice(152 + 117, 152 + 145), slice(422 + 127, 422 + 150))  # beside the buttons in -123018
    pointer, without = capture("capture-20261208-123018")[place], pixels[place]
    under = _track(pixels)[down:down + 28, 0:23]
    mask = (pointer != without).any(axis=-1)  # only what differs from -123008 there: the pointer, not its background
    under[mask] = pointer[mask]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible) == (None, None)


def test_a_thumb_between_the_ends_shows_neither_end():
    pixels = capture("capture-20261208-123008").copy()
    track = _track(pixels)
    empty, thumb = player_shop._bar()
    track[:] = empty
    track[93:93 + len(thumb)] = thumb
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible) == (False, False)


def test_a_bar_with_no_thumb_is_not_read():
    """A list of six rows or fewer has not been captured; if its bar has no thumb, nothing is known from it."""
    pixels = capture("capture-20261208-123008").copy()
    _track(pixels)[:] = player_shop._bar()[0]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible) == (None, None)


def test_plugins_receive_which_part_is_shown_and_the_same_rows():
    from leafpeek.host.plugins import plain
    value = plain(read("capture-20261208-123008"))
    assert value["first_row_visible"] is True and value["last_row_visible"] is False
    assert [(r.name, r.count) for r in rows_of(value)][:2] == [("Moon Rock", 18), ("Black Crystal", 22)]


def test_a_reading_built_without_the_scroll_bar_knows_neither_end():
    shop = player_shop.PlayerShop("a", "b", ())
    assert (shop.first_row_visible, shop.last_row_visible) == (None, None)


def _emptied(pixels, from_row):
    """The reading of a capture with its rows from this one down emptied: their text lines left as the plain background."""
    for row in range(from_row, player_shop.ROWS):
        top = CORNER[1] + player_shop.NAME_TOP + row * player_shop.PITCH
        left = CORNER[0] + player_shop.TEXT_X
        pixels[top:top + player_shop.PRICE_BELOW + player_shop.LINE, left:left + player_shop.TEXT_WIDTH] = player_shop.FOR_SALE[1]
    return analyse(pixels, [player_shop.EXTENSION])["player_shop"].value


def test_an_empty_row_shows_the_end_and_the_scroll_bar_the_start():
    """An empty row proves only that the list's end is visible; the start is the scroll bar's to say."""
    shop = _emptied(capture("capture-20261208-123000").copy(), 4)  # the thumb at the bottom: scrolled to the end
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (False, True)
    shop = _emptied(capture("capture-20261208-123008").copy(), 4)  # the thumb at the top: the start shown as well
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (True, True)


def test_an_empty_row_with_the_scroll_bar_covered_shows_only_the_end():
    pixels = capture("capture-20261208-123000").copy()
    _track(pixels)[100:120] = (40, 200, 40)  # something over the bar
    shop = _emptied(pixels, 4)
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (None, True)


def test_the_player_s_own_shop_scrolled_to_its_end_does_not_show_its_start():
    """m0-p2-dell-2-2026-12-03 frame 304: the owner's own shop scrolled to its end shows two rows of its list, then empty
    ones; the pointer is over the scroll bar (and two rows), so the bar is not read and the start is not known."""
    path = data.recording_path("m0-p2-dell-2-2026-12-03") / "frames/000304.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    shop = analyse(cv2.imread(str(path)), [player_shop.EXTENSION])["player_shop"].value
    assert len(shop.rows) == 4 and shop.rows[0] is not None and shop.rows[1] is not None
    assert (shop.first_row_visible, shop.last_row_visible) == (None, True)
