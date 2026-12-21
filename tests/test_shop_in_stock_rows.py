"""In-stock rows of a player shop whose item picture has the pointer's lightest cream beside its count (Auto HP and Auto MP
Potion Skill, Windows at 2560 x 1440, read with the `windows` font set).

The crops in fixtures/windows/in-stock-rows were cut one interface column right of `player_shop.ROW_PLACE` (their README), so each
is halved as the engine halves a doubled interface and placed one column right of the row's place, where the reader saw it."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from leafpeek.engine import glyphs
from fakes import HAND_FORMS

CROPS = Path(__file__).parent / "fixtures" / "windows" / "in-stock-rows"
WINDOWS_ROW = Path(__file__).parent / "fixtures" / "windows" / "row-bazlud.png"
CUT_OFF = 1  # interface columns between the row's place and the crops' first column

HP, MP, RING = ("Auto HP Potion Skill", 5190000), ("Auto MP Potion Skill", 5190001), ("Snowy Christmas Label Ring", 1112161)


def row(item, sold, price=119998):
    """What a row of these crops reads as: its name, ID, count, bundle size, price and whether it is sold."""
    return (*item, 0 if sold else 1, 1, price, sold)


LISTS = {
    "shop-identical-pages-1-000045-thumb124-list.png": [row(HP, False), row(MP, False)] * 3,
    "shop-identical-pages-1-000020-thumb62-list.png": [row(HP, False), row(MP, False)] * 2 + [row(HP, False), row(MP, True)],
    "shop-identical-pages-1-000005-thumb0-list-sold.png": [row(RING, True, 274998)] * 2 + [row(HP, True), row(MP, True)] * 2,
}
SINGLE = {
    "shop-identical-pages-1-000045-thumb124-row1-auto-hp.png": [row(HP, False)],
    "shop-identical-pages-1-000045-thumb124-row2-auto-mp.png": [row(MP, False)],
}


@pytest.fixture(autouse=True)
def fresh():
    glyphs.clear_caches()
    yield
    glyphs.clear_caches()


def halved(name):
    return cv2.imread(str(CROPS / name))[::2, ::2]


def window_with(rows, shift=CUT_OFF):
    """A player shop's window, black but for these rows from the first row's place on, `shift` columns right of it."""
    left, top, width, _ = player_shop.ROW_PLACE
    window = np.zeros((top + player_shop.ROWS * player_shop.PITCH + 20, left + width + 30, 3), np.uint8)
    window[top:top + rows.shape[0], left + shift:left + shift + rows.shape[1]] = rows
    return window


def read(name):
    token = extend._FONT_SET.set("windows")
    try:
        shop = player_shop.read_window(window_with(halved(name)))
    finally:
        extend._FONT_SET.reset(token)
    return [None if found is None else (found.name, found.id, found.count, found.per_bundle, found.price, found.sold)
            for found in shop.rows]


@pytest.mark.parametrize("name, expected", [*LISTS.items(), *SINGLE.items()])
def test_every_row_reads(name, expected):
    """Criterion 1: every row of each crop, in stock or sold. Below a single row's crop the window is black, which is no row."""
    assert read(name)[:len(expected)] == expected


BOUNDARY = [(247, 246, 245), (253, 253, 252)]  # the column pair between a row's picture and its text, in stock and sold (blue, green, red)


def boundary(window):
    """The window columns of the first row's boundary pair, on its third line."""
    line = window[player_shop.ROW_PLACE[1] + 2]
    return [column for column in range(30, 50) if any((line[column] == colour).all() for colour in BOUNDARY)]


@pytest.mark.parametrize("name", [*LISTS, *SINGLE])
def test_the_crops_are_placed_where_the_reader_saw_them(name):
    """The crops' boundary falls, placed one column right, where a Windows row's does at its own place: they were cut one column
    off, as the window is drawn as one piece."""
    assert boundary(window_with(halved(name))) == boundary(window_with(cv2.imread(str(WINDOWS_ROW)), shift=0)) == [40, 41]


def test_the_icon_s_cream_beside_the_count_is_not_the_hand():
    """Criterion 3: the place after the Auto HP row's "1" has 20 pixels of the hand's lightest cream, the icon's own background,
    each beside the icon's yellows; it is not taken for the hand."""
    window = window_with(halved("shop-identical-pages-1-000045-thumb124-row1-auto-hp.png"))
    x, y = player_shop.SLOT
    after = window[y + slots.DIGITS_TOP - 1:y + slots.DIGITS_TOP + 10, x + 5:x + 5 + slots.PLACE]  # a "1" is 5 columns wide
    assert slots.hand_pixels(after) == slots.HIDES
    assert not slots.hand_hides(after)


@pytest.mark.parametrize("form", sorted(HAND_FORMS))
def test_the_hand_s_colours_touch_only_black_white_or_its_own(form):
    """Criterion 4: in every recorded form, each pixel of the hand's colours has, on its four sides, only black, white or one of the
    hand's colours. A see-through neighbour, or the picture's edge, fails. The rule in `slots.hand_hides` rests on it."""
    picture = HAND_FORMS[form]
    colours, opaque = picture[..., :3], picture[..., 3] == 255
    assert set(np.unique(picture[..., 3]).tolist()) <= {0, 255}  # nothing part see-through, which would mix colours
    hand = (colours[:, :, None] == slots.HAND).all(-1).any(-1) & opaque
    beside = np.pad((colours[:, :, None] == slots.BESIDE_HAND).all(-1).any(-1) & opaque, 1)
    for y, x in zip(*np.nonzero(hand)):
        assert beside[y, x + 1] and beside[y + 2, x + 1] and beside[y + 1, x] and beside[y + 1, x + 2], (y, x)
