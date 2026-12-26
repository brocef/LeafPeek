"""Whether a row's two lines are wholly in plain view (`PlayerShop.text_in_view`), which says that no window reaches over them (work item
2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why; "criterion" is its spec's)."""

from __future__ import annotations

import numpy as np
import pytest

from chrome_like import through_browser
from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from test_cape_count import ROW, window

LEFT, TOP, WIDTH = player_shop.TEXT_X, player_shop.NAME_TOP + ROW * player_shop.PITCH, player_shop.TEXT_WIDTH
WINDOWS = {"grey": (200, 200, 200), "black": (0, 0, 0), "the gap's colour": (247, 246, 245), "white": (255, 255, 255)}


@pytest.fixture(autouse=True)
def windows_letters():
    token = extend._FONT_SET.set("windows")
    yield
    extend._FONT_SET.reset(token)


@pytest.fixture
def unread():
    """The real list with a count that does not read: the cape's is spoiled."""
    seen = window()
    x, y = player_shop.SLOT
    seen[y + ROW * player_shop.PITCH + slots.DIGITS_TOP + 2, x + 3] = (1, 2, 3)
    return seen


def told(seen):
    return player_shop.read_window(seen).text_in_view[ROW]


def test_a_row_without_its_count_has_its_text_in_view(unread):
    shop = player_shop.read_window(unread)
    assert shop.rows[ROW] is None and shop.text_in_view == (True, True, True, True, False, False)  # the description lies over the ends of the last two, which read


def test_a_name_that_no_table_has_is_in_view_too(unread):
    """Its first letters are changed for others of the same line."""
    name = unread[TOP:TOP + player_shop.LINE, LEFT:LEFT + WIDTH]
    name[:, 60:] = player_shop.FOR_SALE[1]
    assert player_shop.read_window(unread).rows[ROW] is None and told(unread)


@pytest.mark.parametrize("colour", WINDOWS.values(), ids=WINDOWS)
def test_a_window_over_any_column_of_the_text_is_seen(unread, colour):
    """Criterion 9: from the left up to each column, from each column to the right, and from below or above, over one line alone."""
    for column in range(LEFT, LEFT + WIDTH):
        for part in (np.s_[:, :column + 1], np.s_[:, column:], np.s_[:TOP + 1, column:column + 1], np.s_[TOP + player_shop.PRICE_BELOW + player_shop.LINE - 1:, column:column + 1]):
            seen = unread.copy()
            seen[part] = colour
            row = player_shop.read_window(seen).text_in_view
            assert len(row) <= ROW or not row[ROW] or (seen[TOP:, LEFT:LEFT + WIDTH][:28] == unread[TOP:, LEFT:LEFT + WIDTH][:28]).all(), (column, part)


def test_a_window_left_of_the_text_leaves_it_in_view(unread):
    """So the mouse must be on the text for this to say anything."""
    unread[:, :LEFT - 2] = (200, 200, 200)
    assert player_shop.read_window(unread).rows[ROW] is None and told(unread)


def test_a_browser_s_picture_says_it_too(unread):
    with extend._reading_as(True, "windows"):
        shop = player_shop.read_window(through_browser(unread, 0, 0))
        assert shop.rows[ROW] is not None or shop.text_in_view[ROW]
