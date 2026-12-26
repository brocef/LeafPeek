"""A count whose next digit is under something other than the mouse's hand, such as the corner of an item's description: it is left
unread, never read short (work item
2026-12-25-inventory-a-count-is-not-read-short-when-a-description-s-corner-hides-its-next-digit)."""

from __future__ import annotations

import numpy as np
import pytest

import fakes
from chrome_like import STARTS, each_way
from leafpeek.builtin import player_shop, shop, slots
from test_inventory import read_each_way, with_items, write_count
from test_player_shop_browser import drawn, row
from test_shop_row_covered import AT, npc
from test_shop_row_covered import read as read_shop

BESIDE, LAST = 12, 14  # a slot in the middle of the window, and one in its last column, which the reader's area cuts 2 pixels short
COUNTS = ["7", "12", "41", "554", "1111"]
WHITE, DIALOG = (255, 255, 255), (186, 130, 74)
CHOSEN = (204, 136, 68)  # the line round the chosen slot


def corner_of(number, at=(100, 50)):
    down, across = divmod(number, 5)
    return at[0] + 36 * across, at[1] + 44 + 34 * down


def width(text):
    return sum(slots._digits()[digit][0].shape[1] for digit in text)


def covered(pixels, x, y, kind, wide=282, high=150):
    """The picture with a box whose upper left corner is at (x, y): see-through as an item's description, or of one colour."""
    out = pixels.copy()
    under = out[y:y + high, x:x + wide]
    under[:] = np.round(under * 0.3 + np.array((90, 45, 45)) * 0.8) if kind == "description" else kind
    return out


def count_of(pixels, number, browser=False):
    """The slot's count, read from the inventory's part of the picture alone, for the test's time."""
    return read_each_way(pixels[:340, :300], browser).slots[number].count


def ends(text):
    """What a cover's left edge may stand on: every column from the first digit to well past the last."""
    return range(1, min(width(text) + 10, 30))


@pytest.mark.parametrize("kind", ["description", WHITE, DIALOG, (0, 0, 0), slots.EMPTY, slots.FRAME],
                         ids=["description", "white", "dialog", "black", "the slot's colour", "the frame's colour"])
@pytest.mark.parametrize("number", [BESIDE, LAST], ids=["middle", "last column"])
def test_a_count_beside_a_box_is_never_read_short(kind, number):
    x, y = corner_of(number)
    wrong, read = [], 0
    for text in COUNTS:
        pixels = with_items({number: ("Red Potion", text)})
        assert count_of(pixels, number) == int(text)
        for column in ends(text):
            for top in range(17, 34):
                got = count_of(covered(pixels, x + column, y + top, kind), number)
                read += got == int(text)
                if got not in (None, int(text)):
                    wrong.append((text, column, top, got))
    assert wrong == []
    assert read > 100  # a box that begins below the digits, or right of the next digit's place, leaves the count


@pytest.mark.parametrize("start", STARTS, ids=["lined-up", "row-off", "column-off", "both-off"])
@pytest.mark.parametrize("number", [BESIDE, LAST], ids=["middle", "last column"])
def test_a_count_beside_a_box_is_never_read_short_from_a_browser(start, number):
    x, y = corner_of(number)
    wrong = []
    for text in ("12", "554"):
        pixels = with_items({number: ("Red Potion", text)})
        assert count_of(pixels, number, start) == int(text)
        for kind in ("description", WHITE):
            for column in ends(text):
                for top in (18, 21, 24):
                    got = count_of(covered(pixels, x + column, y + top, kind), number, start)
                    if got not in (None, int(text)):
                        wrong.append((text, kind, column, top, got))
    assert wrong == []


@each_way
@pytest.mark.parametrize("number", [BESIDE, LAST], ids=["middle", "last column"])
def test_a_count_with_the_frame_hidden_but_not_its_next_digit_is_read(browser, number):
    """A box that begins below the slot's digits, as wide as it likes, and the line round the chosen slot hide no digit."""
    x, y = corner_of(number)
    pixels = with_items({number: ("Red Potion", "12")})
    below = covered(pixels, x - 20, y + slots.SIZE, "description")
    chosen = pixels.copy()
    chosen[y - 1:y + 33, x - 1], chosen[y - 1:y + 33, x + 32], chosen[y - 1, x - 1:x + 33], chosen[y + 32, x - 1:x + 33] = (CHOSEN,) * 4
    for seen in (below, chosen):
        assert count_of(seen, number, browser) == 12


def test_a_box_over_the_chosen_slot_leaves_its_count_unread():
    x, y = corner_of(BESIDE)
    pixels = with_items({BESIDE: ("Red Potion", "12")})
    pixels[y - 1:y + 33, x + 32] = pixels[y + 32, x - 1:x + 33] = CHOSEN
    assert count_of(pixels, BESIDE) == 12
    assert count_of(covered(pixels, x + width("1"), y + 19, "description"), BESIDE) is None


@each_way
def test_the_hand_over_the_frame_alone_leaves_the_count(browser):
    """As on a recorded slot of the last column, with the hand under it (gameplay-2026-12-03, picture 621)."""
    x, y = corner_of(LAST)
    pixels = with_items({LAST: ("Red Potion", "55")})
    colours, where = fakes.hand("open")
    assert count_of(fakes.pasted(pixels, colours, where, y + 32, x + 14), LAST, browser) == 55


# In the shops a row is not read with a cover over its text, which begins just right of its picture. So nothing as wide as a window of the
# game, the narrowest description being 230 wide, can hide a digit and leave the row.

@pytest.mark.parametrize("browser", [False, STARTS[0]], ids=["exact", "browser"])
@pytest.mark.parametrize("kind", ["player's", "npc"])
def test_a_shop_s_count_beside_a_box_is_never_read_short(kind, browser):
    for text in ("12",) if browser else ("12", "554"):
        if kind == "npc":
            pixels, (left, top) = npc("Leaf"), shop.PICTURE[shop.OWN]
            write_count(pixels[AT[1] + top:AT[1] + top + 36, AT[0] + left:AT[0] + left + 36], text)
        else:
            pixels, (left, top) = drawn(row("Icicle", 50, int(text))), player_shop.SLOT

        def count(seen):
            found = read_shop(seen, browser)
            its = found.own[0] if kind == "npc" else found.rows[0]
            return its and its.count

        assert count(pixels) == int(text)
        for column in range(4, 14, 3) if browser else ends(text):
            for down in range(-4, 33, 6 if browser else 3):
                got = count(covered(pixels, AT[0] + left + column, AT[1] + top + down, "description"))
                assert got in (None, int(text)), (text, column, down)
