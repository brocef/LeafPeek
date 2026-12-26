"""A slot of a player's shop with no item, also under an item's description (`player_shop._empty_under`), on drawn windows with no name of anybody."""

from __future__ import annotations

import numpy as np
import pytest

from leafpeek.builtin import player_shop, slots
from leafpeek.builtin.player_shop import FOR_SALE, LINE, NAME_TOP, PITCH, PRICE_BELOW, ROW_PLACE, ROWS, SLOT, TEXT_WIDTH, TEXT_X
from leafpeek.helpers.shop_slots import ShopSlots
from fakes import pasted
from test_inventory import with_bar
from test_player_shop_browser import AT, row as item
from test_player_shop_browser import drawn as whole_picture
from test_pointer_hand import form

EDGE = (190, 201, 206)  # the darker line down the left of an empty slot's place, and along its top
BOX = (110, 60, 70)  # a description's blue, near enough: no colour of a row


def window():
    """One whose six slots are all empty."""
    drawn = np.full((420, 512, 3), 255, np.uint8)
    for row in range(ROWS):
        x, y, width, height = ROW_PLACE
        drawn[y + row * PITCH:y + row * PITCH + height, x:x + width] = FOR_SALE[1]
        x, y = SLOT[0], SLOT[1] + row * PITCH
        drawn[y:y + slots.SIZE, x:x + slots.SIZE] = slots.EMPTY
        drawn[y - 3:y + slots.SIZE, x] = drawn[y - 3, x:x + slots.SIZE] = EDGE
    return drawn


def cover(drawn, left):
    drawn[:, left:] = BOX
    return drawn


@pytest.mark.parametrize("browser", [False, True])
@pytest.mark.parametrize("left", [SLOT[0] + slots.SIZE, TEXT_X + 5, TEXT_X + 60, TEXT_X + TEXT_WIDTH - 10])
def test_empty_slots_are_known_under_a_description(monkeypatch, left, browser):
    monkeypatch.setattr(player_shop, "from_browser", lambda: browser)
    monkeypatch.setattr(slots, "from_browser", lambda: browser)
    unread = []
    shop = player_shop.read_window(cover(window(), left), unread)
    assert shop.rows == () and shop.last_row_visible and not [one for one in unread if one.part == "row"]


def test_a_slot_with_a_picture_is_a_row_that_does_not_read():
    drawn = window()
    x, y = SLOT
    drawn[y + 10:y + 20, x + 10:x + 20] = (40, 40, 200)
    shop = player_shop.read_window(cover(drawn, TEXT_X + 5))
    assert shop.rows == (None,)  # and the empty ones after it are none


@pytest.mark.parametrize("line", [0, PRICE_BELOW])
def test_a_slot_with_a_letter_in_sight_is_not_empty(line):
    drawn = window()
    drawn[NAME_TOP + line + 3:NAME_TOP + line + LINE - 3, TEXT_X + 4] = FOR_SALE[0]
    assert player_shop.read_window(cover(drawn, TEXT_X + 20)).rows == (None,)


@pytest.mark.parametrize("name", ["pointing", "closed"])
@pytest.mark.parametrize("left", [40, 70, 150])
def test_the_pointer_s_black_outline_is_no_letter(name, left):
    picture, shop = form(name), window()
    shop = pasted(shop, picture[..., :3], picture[..., 3] > 0, NAME_TOP - 4, left)
    assert player_shop.read_window(shop).rows == ()


@pytest.mark.parametrize("browser", [False, True])
@pytest.mark.parametrize("down", [-2, 0, 2])
@pytest.mark.parametrize("right", [-2, 0, 2])
@pytest.mark.parametrize("over", [2, 4])
def test_an_empty_slot_of_the_inventory_over_the_list_is_none_of_the_shop_s(monkeypatch, over, right, down, browser):
    """It has the same colour, size and darker line at its left and top, as recorded (`fixtures/inventory-quiver-dragged-over-11.png`), but no line above it. The rows under
    it are there, and are only not read."""
    monkeypatch.setattr(player_shop, "from_browser", lambda: browser)
    monkeypatch.setattr(slots, "from_browser", lambda: browser)
    pixels, its = whole_picture(*[item("Leaf", 5)] * 6, thumb=93), with_bar("middle", (0, 0), {})[:276, :184]  # an open inventory, whose first slot is at (0, 44)
    for top in range(44, 44 + 6 * 34, 34):
        for first in range(0, 5 * 36, 36):
            its[top:top + slots.SIZE, first] = its[top, first:first + slots.SIZE] = EDGE
    x, y = AT[0] + SLOT[0] + right, AT[1] + SLOT[1] + over * PITCH - 44 + down
    pixels[y:y + its.shape[0], x:x + its.shape[1]] = its[:pixels.shape[0] - y]
    shop = player_shop.read_window(pixels[AT[1]:AT[1] + 420, AT[0]:AT[0] + 512])
    assert len(shop.rows) == ROWS and not shop.last_row_visible


def test_a_slot_whose_picture_is_partly_hidden_is_not_said_to_be_empty():
    assert player_shop.read_window(cover(window(), SLOT[0] + 20)).rows == (None,) * ROWS


@pytest.mark.parametrize("seen, said", [
    ([(True, True, 0)], "page 1 of 1"), ([(True, False, 0)], "page 1 of ?"), ([(False, True, 186)], "page 2? of 2?"), ([(None, None, None)], "page unknown"),
    ([(False, False, 93)], "page 2 of 3"), ([(False, False, 93), (False, True, 186)], "page 3 of 3"),
])
def test_the_page_is_said_as_it_is_known(seen, said):
    slots_seen = ShopSlots()
    for n, (first, last, position) in enumerate(seen):
        rows = [{"name": f"Item {n}{k}", "price": 1, "per_bundle": 1} for k in range(6)]
        slots_seen.take({"rows": rows, "first_row_visible": first, "last_row_visible": last, "scroll_position": position})
    assert slots_seen.page_text() == said
