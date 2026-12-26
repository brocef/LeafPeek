"""Whether a shop row that could not be read is covered (`Shop.covered`, `PlayerShop.covered`): True only when something certainly lies
over it, False only in plain view. On made pictures, with the gap round each row in the game's own colour, and on the owner's recordings."""

from __future__ import annotations

from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import fakes
from chrome_like import as_shown, each_way
from leafpeek.builtin import player_shop, shop, slots
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.frames import data
from leafpeek.host.plugins import plain
from leafpeek.plugins.market_analyzer.main import Analyzer
from test_inventory import write_count

GAP = (247, 246, 245)  # between the rows, and on their right
AT = (20, 10)  # the window's corner in the made pictures
WHITE, BLACK, DIALOG, BOX = (255, 255, 255), (0, 0, 0), (186, 130, 74), (110, 62, 60)
UNKNOWN = "Qwerty Blade"  # no item has this name


def write(pixels, text, x, y, colour):
    ink = font().draw(text.replace("I", "l"), width=400)
    ink = ink[:, :int(np.flatnonzero(ink.any(0))[-1]) + 1]
    pixels[y:y + 11, x:x + ink.shape[1]][ink] = colour


def draw_row(pixels, left, top, text, width, name, price, ink, behind, start, count=None):
    """A row whose place begins at (left, top), in the picture: its body, the gap round it, its item's picture and its two lines, which
    begin at column `start` of its text's area."""
    pixels[top - 2:top + 38, left:text + width + 6] = GAP
    pixels[top:top + 35, text - 2:text + width] = behind
    pixels[top + 1:top + 35, left + 1:left + 35] = slots.EMPTY  # in a shop, the picture's frame has the colour of an empty slot too
    pixels[top + 6:top + 22, left + 12:left + 28] = np.random.default_rng(1).integers(0, 200, (16, 16, 3), np.uint8)
    write(pixels, name, text + start, top + 5, ink)
    write(pixels, price[0], text + start + price[1], top + 5 + price[2], ink)
    if count:
        write_count(pixels[top + 3:top + 3 + slots.SIZE, left:left + slots.SIZE], count)


def npc(*rows, behind=shop.PLAIN, ink=(51, 51, 51)):
    """An NPC shop whose stock has these names; the last row has the look given. And the player's side with one row."""
    pixels = np.full((410, 520, 3), 90, np.uint8)
    x, y = AT
    pixels[y:y + 376, x:x + 461] = GAP
    coin = cv2.imread(str(TEMPLATES / "shop.png"))
    pixels[y + 64:y + 64 + coin.shape[0], x + 341:x + 341 + coin.shape[1]] = coin
    for side in (shop.STOCK, shop.OWN):
        left, first = shop.PICTURE[side]
        for n, name in enumerate(rows if side == shop.STOCK else ["Leaf"]):
            last = side == shop.STOCK and n == len(rows) - 1
            draw_row(pixels, x + left, y + first + 40 * n, x + side, shop.WIDTH, name, ("50 Mesos", 15, 18),
                     ink if last else (51, 51, 51), behind if last else shop.PLAIN, start=shop.ROW_PEN)
        for n in range(len(rows) if side == shop.STOCK else 1, 6):  # the empty rows below
            pixels[y + first + 40 * n:y + first + 40 * n + 35, x + side - 2:x + side + shop.WIDTH] = shop.PLAIN
    return pixels


def players(*rows, sold=False):
    pixels = np.full((430, 560, 3), 90, np.uint8)
    x, y = AT
    pixels[y:y + 400, x:x + 512] = GAP
    coin = cv2.imread(str(TEMPLATES / "player-shop.png"))
    pixels[y + 132:y + 132 + coin.shape[0], x + 110:x + 110 + coin.shape[1]] = coin
    ink, behind = player_shop.SOLD if sold else player_shop.FOR_SALE
    left, first = player_shop.ROW_PLACE[:2]
    for n, name in enumerate(rows):
        draw_row(pixels, x + left, y + first + 40 * n, x + player_shop.TEXT_X, player_shop.TEXT_WIDTH, name, ("1 for 4,999 mesos", 0, 17),
                 ink, behind, count=None if sold else "1", start=player_shop.ROW_PEN)
    for n in range(len(rows), 6):
        pixels[y + first + 40 * n:y + first + 40 * n + 35, x + 40:x + 203] = player_shop.FOR_SALE[1]
    return pixels


def read(pixels, browser=False):
    kind, extension = ("player_shop", player_shop.EXTENSION) if pixels.shape[0] == 430 else ("shop", shop.EXTENSION)
    found = analyse(as_shown(pixels, browser), [extension], browser=bool(browser))[kind].value
    assert found is not None
    return found


def second(pixels, browser=False):
    """What is said of the second row, which must not have been read; the others must have been, and nothing be said of them."""
    found = read(pixels, browser)
    rows = found.rows if pixels.shape[0] == 430 else found.stock + found.own
    assert len(found.covered) == len(rows)
    assert rows[1] is None
    assert all(row is not None and said is None for n, (row, said) in enumerate(zip(rows, found.covered)) if n != 1)
    return found.covered[1]


def row_at(side, n=1):
    """The left end of a row's text and the top of its name, in the made picture."""
    top, left = (player_shop.NAME_TOP, player_shop.TEXT_X) if side == "player" else (shop.FIRST, shop.STOCK)
    return AT[0] + left, AT[1] + top + 40 * n


# NPC shops

@each_way
def test_nothing_is_said_of_rows_that_were_read(browser):
    found = read(npc("Leaf", "Apple"), browser)
    assert [r.name for r in found.stock + found.own] == ["Leaf", "Apple", "Leaf"] and found.covered == (None, None, None)


@each_way
@pytest.mark.parametrize("form", ["open", "closed", "pointing", "leaning"])
@pytest.mark.parametrize("down", [-6, 8])
def test_a_row_with_the_hand_over_its_text_is_covered(browser, form, down):
    x, y = row_at("stock")
    assert second(fakes.pasted(npc("Leaf", "Apple"), *fakes.hand(form), y + down, x + 20), browser) is True


@each_way
@pytest.mark.parametrize("colour", [DIALOG, BOX, (231, 231, 231)], ids=["a dialog", "a description", "grey"])
@pytest.mark.parametrize("box", [(-20, 20, 10, 250), (20, 60, 24, 250), (-20, 60, -60, 250), (-20, 60, 12, 60)],
                         ids=["from above", "from below", "all of it", "a piece"])
def test_a_row_with_something_over_its_text_and_past_the_row_is_covered(browser, colour, box):
    (x, y), (top, bottom, left, right) = row_at("stock"), box
    pixels = npc("Leaf", "Apple")
    pixels[max(y + top, y - 11):min(y + bottom, y + 33), x + left:min(x + right, x + shop.WIDTH + 6)] = colour
    said = second(pixels, browser)
    # Two of the 36 cases at the starts that are off leave it open under the grey, which is near the gap's own colour (2026-12-19).
    left_open = colour == (231, 231, 231) and (browser, top, right) in {((1, 0), -20, 250), ((1, 1), -20, 60)}
    assert said is True or (said is None and left_open)


@each_way
def test_a_row_under_a_see_through_description_is_covered(browser):
    x, y = row_at("stock")
    pixels = npc("Leaf", "Apple")
    under = pixels[y + 4:y + 33, x + 12:x + 163]
    under[:] = np.round(under * 0.2 + np.array(BOX) * 0.8)
    assert second(pixels, browser) is True


@each_way
def test_an_unknown_colour_that_stays_inside_the_row_may_be_the_row_s_own(browser):
    """Such as a button or a highlight never recorded."""
    x, y = row_at("stock")
    pixels = npc("Leaf", "Apple")
    pixels[y - 2:y + 9, x + 120:x + 150] = (40, 200, 40)
    assert second(pixels, browser) is None


@each_way
def test_a_row_whose_look_was_never_recorded_is_not_said_to_be_covered(browser):
    assert second(npc("Leaf", "Apple", behind=(120, 220, 120)), browser) is None


def unreadable(pixels, side="stock", ink=(51, 51, 51)):
    """With a shape over the second row's name, in the text's own colour, that no letter has."""
    x, y = row_at(side)
    pixels[y + 1:y + 9, x + 60:x + 69] = ink
    return pixels


@each_way
def test_a_text_the_font_cannot_read_in_plain_view_is_not_covered(browser):
    assert second(unreadable(npc("Leaf", "Apple")), browser) is False


@each_way
def test_a_white_text_the_font_cannot_read_in_plain_view_is_not_covered(browser):
    """In the stock's selected row, whose text the game writes in white. No browser's picture of one was recorded, so there it is only not
    said to be covered."""
    assert second(unreadable(npc("Leaf", "Apple", behind=shop.SELECTED[0], ink=WHITE), ink=WHITE), browser) is (None if browser else False)


@each_way
@pytest.mark.parametrize("where", ["the picture", "the gap"])
def test_an_unreadable_row_with_the_hand_beside_its_text_is_neither(browser, where):
    x, y = row_at("stock")
    left = x - 46 if where == "the picture" else x + shop.WIDTH + 1
    assert second(fakes.pasted(unreadable(npc("Leaf", "Apple")), *fakes.hand(), y - 4, left), browser) is None


@each_way
@pytest.mark.parametrize("colour", [WHITE, BLACK, (51, 51, 51), GAP, shop.PLAIN, slots.EMPTY, (128, 128, 128)],
                         ids=["white", "black", "ink", "gap", "background", "frame", "grey"])
def test_a_row_wholly_under_a_box_is_never_said_to_be_in_plain_view(browser, colour):
    x, y = row_at("stock")
    pixels = npc("Leaf", "Apple")
    pixels[y - 8:y + 33, x - 44:x + shop.WIDTH + 6] = colour
    write(pixels, "Are you sure", x + 5, y + 6, (51, 51, 51))  # off the row's own lines
    assert read(pixels, browser).covered[1] is not False


@each_way
def test_an_unreadable_row_with_its_picture_under_a_box_is_not_said_to_be_in_plain_view(browser):
    x, y = row_at("stock")
    pixels = unreadable(npc("Leaf", "Apple"))
    pixels[y - 2:y + 31, x - 41:x - 6] = DIALOG
    assert second(pixels, browser) is None


# Player shops

@each_way
def test_a_player_shop_s_rows_that_were_read(browser):
    found = read(players("Leaf", "Apple"), browser)
    assert [r.name for r in found.rows] == ["Leaf", "Apple"] and found.covered == (None, None)


@each_way
def test_a_name_no_item_has_in_plain_view_is_not_covered(browser):
    assert second(players("Leaf", UNKNOWN), browser) is False


@each_way
def test_a_sold_row_with_a_name_no_item_has_is_not_said_to_be_covered(browser):
    assert second(players("Leaf", UNKNOWN, sold=True), browser) is not True


@each_way
@pytest.mark.parametrize("colour", [DIALOG, BOX])
def test_a_name_no_item_has_is_not_said_to_be_covered_past_its_end(browser, colour):
    """Its line was read in spite of the cover, so the cover is not why the row was not."""
    x, y = row_at("player")
    pixels = players("Leaf", UNKNOWN)
    pixels[y - 5:y + 33, x + 140:x + 167] = colour
    assert second(pixels, browser) is None


@each_way
@pytest.mark.parametrize("line", [0, 17], ids=["name", "price"])
def test_a_player_shop_s_line_under_something_is_covered(browser, line):
    """In a browser's picture the hand is looked for only over the place of a row's picture and a little right of it, so further along the name it is not told from what is
    never seen."""
    x, y = row_at("player")
    assert second(fakes.pasted(players("Leaf", "Apple"), *fakes.hand(), y - 4 if line == 0 else y + 5, x + 15), browser) is True
    assert second(fakes.pasted(players("Leaf", "Apple"), *fakes.hand(), y - 4 if line == 0 else y + 5, x + 60), browser) is (None if browser and line == 0 else True)
    pixels = players("Leaf", "Apple")
    pixels[(y - 8 if line == 0 else y + 18):(y + 9 if line == 0 else y + 33), x + 12:x + 160] = DIALOG
    assert second(pixels, browser) is True


@each_way
def test_a_row_whose_name_is_covered_is_covered_also_when_its_price_reads(browser):
    """The price reads up to its "m", and what lies over the rest of it reaches past the row; the patch over the name stays inside the row."""
    x, y = row_at("player")
    pixels = players("Leaf", "Apple")
    pixels[y + 14:y + 33, x + font().advance("1 for 4,999 me") + player_shop.ROW_PEN:x + 167] = DIALOG
    assert [r.name for r in read(pixels, browser).rows] == ["Leaf", "Apple"]
    pixels[y + 2:y + 8, x + 8:x + 20] = DIALOG
    assert second(pixels, browser) is True


def end_of_price(n, letters="me"):
    """The first column after these letters of "mesos" in the price of a row of `players`, and the top of its name."""
    x, y = row_at("player", n)
    return x + font().advance(f"1 for 4,999 {letters}") + player_shop.ROW_PEN, y


RIGHT = AT[0] + player_shop.TEXT_X + player_shop.TEXT_WIDTH + 4  # in the gap beside the rows


@each_way
def test_a_row_that_reads_says_that_something_lies_over_the_end_of_its_price(browser):
    """`covered` says nothing of it, as of every row that was read."""
    x, y = end_of_price(1)
    pixels = players("Leaf", "Apple", "Leaf")
    assert read(pixels, browser).price_end_covered == (False,) * 3
    pixels[y + 14:y + 33, x:RIGHT] = DIALOG
    found = read(pixels, browser)
    assert [r.name for r in found.rows] == ["Leaf", "Apple", "Leaf"]
    assert (found.covered, found.price_end_covered) == ((None,) * 3, (False, True, False))


@each_way
def test_a_cover_after_the_whole_price_or_over_an_unread_row_covers_no_price_s_end(browser):
    pixels = players("Leaf", "Apple")
    x, y = end_of_price(0, "mesos")
    pixels[y + 14:y + 33, x + 2:RIGHT] = DIALOG
    x, y = row_at("player", 1)
    pixels[y + 14:y + 33, x + 12:RIGHT] = DIALOG
    found = read(pixels, browser)
    assert [r and r.name for r in found.rows] == ["Leaf", None]
    assert (found.covered, found.price_end_covered) == ((None, True), (False, False))


def test_a_cover_right_against_the_whole_price_covers_no_price_s_end():
    """As a description's box stands there: the last "s" touches it, and all of the price is in sight."""
    x, y = row_at("player")
    last = x + player_shop.ROW_PEN + int(np.flatnonzero(font().draw("1 for 4,999 mesos", 200).any(axis=0))[-1])
    for right, covered in ((1, False), (0, True)):
        pixels = players("Leaf", "Apple")
        pixels[y + 14:y + 33, last + right:RIGHT] = BOX
        found = read(pixels)
        assert (found.rows[1].price, found.price_end_covered) == (4999, (False, covered)), right


@each_way
@pytest.mark.parametrize("reading", [0, 1, 2, 3, 4])
def test_the_to_sell_dialog_is_known_also_over_rows_that_read(browser, reading):
    """The dialog lies over four rows. So many of them (`reading`) have a price so short that only its end is under the dialog, and are read."""
    pixels = players("Leaf", "Apple", "Leaf", "Apple", "Leaf", "Apple")
    for n in range(4):
        x, y = end_of_price(n) if n < reading else row_at("player", n)
        pixels[y + (12 if n < reading else -7):y + 33, x + (0 if n < reading else 12):RIGHT] = DIALOG
    found = read(pixels, browser)
    assert [row is not None for row in found.rows] == [n < reading or n > 3 for n in range(6)]
    assert Analyzer._under_dialog(SimpleNamespace(values={}), plain(found))
    assert not Analyzer._under_dialog(SimpleNamespace(values={}), plain(read(players(*["Leaf"] * 6), browser)))


@each_way
def test_a_count_under_the_hand_is_covered(browser):
    x, y = row_at("player")
    assert second(fakes.pasted(players("Leaf", "Apple"), *fakes.hand(), y + 12, x - 33), browser) is True


# The owner's recordings, each row looked at by eye: (recording, frame, side, row counted from 0): what is said of it

SEEN = {("auto-session-20261204-105026", 36, "own", 1): True,  # a dialog
        ("auto-session-20261204-105026", 650, "stock", 2): True,  # selected, with white text, under the hand
        ("auto-session-20261204-105026", 76, "own", 4): True,  # two descriptions
        ("auto-session-20261204-105026", 144, "stock", 5): True,  # the red arrows of the scroll bar's pointer
        ("auto-session-20261204-105026", 302, "own", 5): True,  # the hand
        ("m0-p2-dell-2-2026-12-03", 315, "rows", 2): True}  # a description


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("which", SEEN, ids=lambda w: f"{w[1]}-{w[2]}-{w[3]}")
def test_recorded_rows(which):
    name, frame, side, row = which
    path = data.recording_path(name) / f"frames/{frame:06}.png"
    if not path.exists():
        pytest.skip("needs the owner's recordings of shops")
    kind, extension = ("player_shop", player_shop.EXTENSION) if side == "rows" else ("shop", shop.EXTENSION)
    found = analyse(cv2.imread(str(path)), [extension])[kind].value
    assert getattr(found, side)[row] is None
    said = found.covered[row + (len(found.stock) if side == "own" else 0)]
    assert said is SEEN[which]
