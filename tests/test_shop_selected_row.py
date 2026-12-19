"""The selected row of an NPC shop's own list: orange, with white text (auto-session-20261204-105026, frames 630 to 679). White is text only
there, and a row is read only when all its text is certain."""

from __future__ import annotations

from pathlib import Path

import cv2
import pytest

import fakes
from leafpeek.builtin import shop, slots
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.tables import items
from test_inventory import write_count
from test_shop_row_covered import AT, BOX, DIALOG, WHITE, npc, read, row_at, write

ORANGE = shop.SELECTED[0]
LEMON = Path(__file__).parent / "fixtures" / "shop-selected" / "lemon.png"  # the row alone, from 7 rows above its name to 31 below


def selected(*rows):
    """A shop whose last row in the stock is selected."""
    return npc(*rows, behind=ORANGE, ink=WHITE)


def rewrite(pixels, side, line, text, ink, behind):
    """Another text in a line of a side's first row: 0 is the name, 1 the price."""
    x, y = AT[0] + side + 15 * line, AT[1] + shop.FIRST + 18 * line
    pixels[y:y + 11, x:AT[0] + side + shop.WIDTH] = behind
    write(pixels, text, x, y, ink)


@pytest.mark.parametrize("name", ["Lemon", "Apple", "All Cure Potion", "Iron Ore", "Return Scroll to Sleepywood", "Qwerty Blade"])
def test_the_selected_row_is_read(name):
    found, known = read(selected("Leaf", name)), items.named(name)
    assert [(row.name, row.price, row.count) for row in found.stock] == [("Leaf", 50, None), (name, 50, None)]
    assert found.stock[1].id == (known.id if known else None) and found.covered == (None, None, None)


@pytest.mark.parametrize("price", ["1 Mesos", "1,120 Mesos", "40,000 Mesos", "1,117,411 Mesos"])
def test_its_price_is_read(price):
    pixels = selected("Lemon")
    rewrite(pixels, shop.STOCK, 1, price, WHITE, ORANGE)
    assert read(pixels).stock[0].price == int(price.split()[0].replace(",", ""))


def test_its_count_is_read():
    """As the list of what was sold may show one."""
    pixels, (left, top) = selected("Lemon"), shop.PICTURE[shop.STOCK]
    write_count(pixels[AT[1] + top:AT[1] + top + slots.SIZE, AT[0] + left:AT[0] + left + slots.SIZE], "145")
    assert read(pixels).stock[0].count == 145


def test_the_recorded_row_is_read():
    row = cv2.imread(str(LEMON))
    pixels, (x, y) = npc("Leaf", "Apple"), row_at("stock")
    left, top = x - shop.STOCK + shop.PICTURE[shop.STOCK][0], y - 7
    pixels[top:top + row.shape[0], left:left + row.shape[1]] = row
    found = read(pixels)
    assert (found.stock[1].name, found.stock[1].price, found.stock[1].count, found.covered) == ("Lemon", 150, None, (None, None, None))


# What stays unread

def test_white_text_on_the_plain_background_is_not_read():
    assert read(npc("Leaf", "Apple", ink=WHITE)).stock[1] is None


def test_white_text_on_the_player_s_side_is_not_read():
    """The game writes the player's selected row with dark text (133 recorded rows)."""
    x, y = AT[0] + shop.OWN, AT[1] + shop.FIRST
    for ink in ((51, 51, 51), WHITE):
        pixels = npc("Leaf")
        pixels[y - 5:y + 30, x - 2:x + shop.WIDTH] = ORANGE
        for line, text in enumerate(("Leaf", "50 Mesos")):
            rewrite(pixels, shop.OWN, line, text, ink, ORANGE)
        assert [row and row.name for row in read(pixels).own] == [None if ink == WHITE else "Leaf"]


@pytest.mark.parametrize("dark", [0, 1], ids=["name", "price"])
def test_a_row_with_one_white_and_one_dark_line_is_not_read(dark):
    pixels = selected("Lemon")
    rewrite(pixels, shop.STOCK, dark, ("Lemon", "50 Mesos")[dark], (51, 51, 51), ORANGE)
    assert read(pixels).stock == (None,)


@pytest.mark.parametrize("sent", [True, False], ids=["near colours", "the game's own colours"])
def test_a_selected_row_from_a_browser_is_not_read(sent):
    """None was recorded there, so how its colours arrive is not known. Not even when they are exact."""
    pixels = selected("Leaf", "Apple")
    found = read(pixels, browser=True) if sent else analyse(pixels, [shop.EXTENSION], browser=True)["shop"].value
    assert found.stock[0].name == "Leaf" and found.stock[1] is None and found.covered[1] is None


def first(pixels):
    """The stock's first row, from the window alone."""
    x, y = AT
    return shop._rows(pixels[y:y + 376, x:x + 461], shop.STOCK)[0]


@pytest.fixture(scope="module")
def whole():
    pixels = selected("Slime Bubble")
    rewrite(pixels, shop.STOCK, 1, "1,120 Mesos", WHITE, ORANGE)
    row = first(pixels)
    assert (row.name, row.price) == ("Slime Bubble", 1120)
    return pixels, row


@pytest.mark.parametrize("form", sorted(fakes.HAND_FORMS))
def test_a_selected_row_under_the_hand_is_never_read_wrongly(whole, form):
    (pixels, row), (x, y), seen = whole, row_at("stock", 0), set()
    for top in range(y - 32, y + 30, 2):
        for left in range(x - 32, x + 110, 3):
            found = first(fakes.pasted(pixels, *fakes.hand(form), top, left))
            assert found in (None, row), (top - y, left - x)
            seen.add(found is None)
    assert seen == {True, False}


@pytest.mark.parametrize("colour", [WHITE, (221, 221, 221), DIALOG, BOX], ids=["white", "grey", "a dialog", "a description"])
@pytest.mark.parametrize("width", [1, 2, 3, 10, 40, 157])
def test_a_selected_row_with_a_box_over_it_is_never_read_wrongly(whole, colour, width):
    """Boxes that pass over the whole row, and ones that reach into its lines from above or from below."""
    (pixels, row), (x, y), seen = whole, row_at("stock", 0), set()
    for top, bottom in [(-7, 31), *((-7, n) for n in range(1, 29, 2)), *((n, 31) for n in range(1, 29, 2))]:
        for left in range(0, 158 - width, 1 if width < 10 else 3):
            under = pixels.copy()
            under[y + top:y + bottom, x + left:x + left + width] = colour
            found = first(under)
            assert found in (None, row), (top, bottom, left)
            seen.add(found is None)
    assert True in seen


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("frame, read_now", [(640, True), (645, True), (668, True), (679, True), (630, False), (650, False)])
def test_the_recorded_pictures(frame, read_now):
    """In the last two the hand or a dialog is over the text."""
    path = data.recording_path("auto-session-20261204-105026") / f"frames/{frame:06}.png"
    if not path.exists():
        pytest.skip("needs the owner's recordings of shops")
    found = analyse(cv2.imread(str(path)), [shop.EXTENSION])["shop"].value
    row = found.stock[2]
    assert (row and (row.name, row.price, row.count)) == (("Lemon", 150, None) if read_now else None)
    assert found.covered[2] is (None if read_now else True)

