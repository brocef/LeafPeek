"""In-stock rows of a player shop whose item picture has the pointer's lightest cream beside its count (Auto HP and Auto MP
Potion Skill, Windows at 2560 x 1440, read with the `windows` font set).

The crops in fixtures/windows/in-stock-rows were cut one interface column right of `player_shop.ROW_PLACE` (their README), so each
is halved as the engine halves a doubled interface and placed one column right of the row's place, where the reader saw it.

The rows as a browser sends them are made with `chrome_like`: no real picture from a browser shows these icons yet (work item
2026-12-21-player-shops-from-a-browser-read-a-count-whose-picture-has-the-pointer-s-lightest-cream-beside-it-as-the)."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from leafpeek.engine import glyphs
from leafpeek.engine.colours import snapped
from chrome_like import starts, systems, through_browser
from fakes import HAND_FORMS, hand, pasted
from test_inventory import write_count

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


# The same rows as a browser sends them


def read_from_browser(name, system, start, seed):
    with extend._reading_as(True, "windows"):
        shop = player_shop.read_window(through_browser(window_with(halved(name)), *start, system=system, seed=seed))
    return [None if found is None else (found.name, found.id, found.count, found.per_bundle, found.price, found.sold)
            for found in shop.rows]


@starts
@systems
@pytest.mark.parametrize("name, expected", LISTS.items())
def test_every_row_reads_as_a_browser_sends_it(name, expected, system, start):
    """With `through_browser`'s noise, which is more than Chrome's. From Windows, both a row and a column off, a row may stay unread."""
    for seed in range(3):
        got = read_from_browser(name, system, start, seed)
        if (system, start) == ("windows", (1, 1)):
            assert len(got) == len(expected) and all(one in (None, true) for one, true in zip(got, expected)), seed
        else:
            assert got == expected, seed


HP_SLOT = "shop-identical-pages-1-000045-thumb124-row1-auto-hp.png"
PLACE = (11, slots.PLACE)  # a digit's place beside a count: its rows and columns (`slots.count`)
EDGE = 12  # interface pixels round a slot or a place, so that a browser's blur has something there


def icon():
    """The Auto HP row's item picture, as the reader cuts it."""
    x, y = player_shop.SLOT
    return window_with(halved(HP_SLOT))[y:y + slots.SIZE, x:x + slots.SIZE].copy()


def beside_the_count():
    """The place after that picture's "1", which is 5 columns wide."""
    return icon()[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10, 5:5 + slots.PLACE]


def striped():
    """A place made to mislead: the icon's light cyan with a line of its blue in every third column."""
    place = np.full((*PLACE, 3), (255, 255, 221), np.uint8)
    place[:, ::3] = (255, 221, 119)
    return place


def enough_of_the_hand(area):
    """Whether HIDES pixels are near the hand's colours and HAND_BODY of them near its first four, whatever is beside them."""
    near = snapped(area, [tuple(c) for c in slots.HAND.tolist()], slots.NEAR_HAND)
    body = int((near[:, :, None] == slots.HAND[:4]).all(-1).any(-1).sum())
    return slots.hand_pixels(area) >= slots.HIDES and body >= slots.HAND_BODY


@starts
@systems
@pytest.mark.parametrize("behind", [beside_the_count, striped])
def test_a_browser_s_hand_over_such_a_picture_still_hides_the_place(behind, system, start):
    """Each form, wherever HIDES or more pixels of its own colours fall in the place, over the icon and over a harder picture of
    the same colours: whenever its colours alone say that the hand is there, the picture's blue does not take that back."""
    canvas = np.full((PLACE[0] + 2 * EDGE, PLACE[1] + 2 * EDGE, 3), slots.EMPTY, np.uint8)
    inside = np.s_[EDGE:EDGE + PLACE[0], EDGE:EDGE + PLACE[1]]
    canvas[inside] = behind()
    sheets = []
    for form in sorted(HAND_FORMS):
        colours, shown = hand(form)
        own = ((colours[:, :, None] == slots.HAND).all(-1).any(-1) & shown)[..., None]
        for top in range(-31, PLACE[0]):
            for left in range(-31, PLACE[1]):
                if pasted(np.zeros((*PLACE, 1), bool), own, own[..., 0], top, left).sum() >= slots.HIDES:
                    sheets.append(pasted(canvas, colours, shown, EDGE + top, EDGE + left))
    hidden = 0
    with extend._reading_as(True, "windows"):
        seen = through_browser(np.concatenate(sheets), *start, system=system)
        for n in range(len(sheets)):
            area = seen[n * len(canvas):(n + 1) * len(canvas)][inside]
            if enough_of_the_hand(area):
                hidden += 1
                assert slots.hand_hides(area, beside_count=True), n
    assert hidden > 0.8 * len(sheets) > 2500


@starts
@systems
@pytest.mark.parametrize("text", ["11", "15"])
def test_a_browser_s_count_on_such_a_picture_is_never_read_short_under_the_hand(text, system, start):
    """Each form of the hand at places spread over the slot, its shape over the slot given as the reader gives it (widened by a
    pixel, for the blur). Each reading is None or the true count."""
    canvas = np.full((slots.SIZE + 2 * EDGE, slots.SIZE + 2 * EDGE, 3), player_shop.FOR_SALE[1], np.uint8)
    inside = np.s_[EDGE:EDGE + slots.SIZE, EDGE:EDGE + slots.SIZE]
    canvas[inside] = icon()
    write_count(canvas[inside], text)
    places = [(form, y, x) for form in sorted(HAND_FORMS) for y in range(-31, 32, 3) for x in range(-31, 32, 3)]
    sheet = np.concatenate([pasted(canvas, *hand(form), EDGE + y, EDGE + x) for form, y, x in places])
    wrong, read = [], 0
    with extend._reading_as(True, "windows"):
        seen = through_browser(sheet, *start, system=system)
        for n, (form, y, x) in enumerate(places):
            shown = hand(form)[1]
            over = pasted(np.zeros((*canvas.shape[:2], 1), bool), shown[..., None], shown, EDGE + y, EDGE + x)[..., 0]
            over = cv2.dilate(over.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            got = slots.count(seen[n * len(canvas):(n + 1) * len(canvas)][inside], hand=over[inside])
            read += got == int(text)
            if got not in (None, int(text)):
                wrong.append((form, y, x, got))
    assert not wrong, wrong[:10]
    assert read > 0  # it is not refusing everything


def hand_coloured(area):
    """Which pixels are near one of the hand's colours."""
    near = snapped(area, [tuple(c) for c in slots.HAND.tolist()], slots.NEAR_HAND)
    return (near[:, :, None] == slots.HAND).all(-1).any(-1)


def places_by_the_count(form):
    """Every fifth place of this form at which 10 or more pixels of its own colours fall beside the first or the second digit."""
    colours, shown = hand(form)
    own = ((colours[:, :, None] == slots.HAND).all(-1).any(-1) & shown)[..., None]
    found = []
    for top in range(-31, slots.SIZE):
        for left in range(-31, slots.SIZE):
            there = pasted(np.zeros((slots.SIZE, slots.SIZE, 1), bool), own, own[..., 0], top, left)[slots.DIGITS_TOP - 1:slots.DIGITS_TOP + 10]
            if max(there[:, 5:5 + slots.PLACE].sum(), there[:, 10:10 + slots.PLACE].sum()) >= 10:
                found.append((form, top, left))
    return found[::5]


def areas_join(area, pen, without_hand, place):
    """Whether, in this area beside the digits read (from column `pen` on), hand-coloured pixels joined side to side hold both pixels
    of the hand and of the picture under it."""
    form, top, left = place
    rows = slice(slots.DIGITS_TOP - 1, slots.DIGITS_TOP + 10)
    colours, shown = hand(form)
    nothing = np.zeros((slots.SIZE, slots.SIZE, 1), bool)
    own = ((colours[:, :, None] == slots.HAND).all(-1).any(-1) & shown)[..., None]
    of_hand, covered = (pasted(nothing, what, shown, top, left)[rows, pen:pen + slots.PLACE, 0] for what in (own, shown[..., None]))
    like, picture = (hand_coloured(pixels) for pixels in (area, without_hand[rows, pen:pen + slots.PLACE]))
    areas = cv2.connectedComponents(like.astype(np.uint8), connectivity=4)[1]
    return bool(np.intersect1d(areas[like & of_hand], areas[like & picture & ~covered]).size)


@starts
@systems
def test_a_browser_s_hand_over_the_whole_icon_is_refused_wherever_its_colours_alone_say_so(system, start, monkeypatch):
    """The hand over the icon and its count "11" before the picture is made as Chrome sends it, read by the colour checks alone: the
    reader is not told where the hand is. Wherever enough of the hand's colours are beside the digits read, the count is not read;
    and no area of the hand's own pixels joins one of the icon's. The icon's "1" with no hand reads (but for the start that is off
    both ways from Windows, where it may not)."""
    canvas = np.full((slots.SIZE + 2 * EDGE, slots.SIZE + 2 * EDGE, 3), player_shop.FOR_SALE[1], np.uint8)
    inside = np.s_[EDGE:EDGE + slots.SIZE, EDGE:EDGE + slots.SIZE]
    canvas[inside] = icon()
    with extend._reading_as(True, "windows"):
        alone = slots.count(through_browser(canvas, *start, system=system)[inside])
    assert alone == 1 or (alone is None and (system, start) == ("windows", (1, 1)))
    write_count(canvas[inside], "11")

    asked = []
    hides = slots.hand_hides

    def noted(area, beside_count=False):
        asked.append((area.copy(), hides(area, beside_count)))
        return asked[-1][1]

    monkeypatch.setattr(slots, "hand_hides", noted)
    places = [place for form in sorted(HAND_FORMS) for place in places_by_the_count(form)]
    sheet = np.concatenate([pasted(canvas, *hand(form), EDGE + y, EDGE + x) for form, y, x in places])
    beside = slice(slots.DIGITS_TOP - 1, slots.DIGITS_TOP + 10)
    refused, joined, lost = 0, 0, []
    with extend._reading_as(True, "windows"):
        seen = through_browser(sheet, *start, system=system)
        for n, place in enumerate(places):
            asked.clear()
            slot = seen[n * len(canvas):(n + 1) * len(canvas)][inside]
            got = slots.count(slot)
            (area, hidden), = asked
            # The place asked about is after the first digit or the second; before them no digit was read, and so no count.
            pen = next((pen for pen in (5, 10) if np.array_equal(slot[beside, pen:pen + slots.PLACE], area)), None)
            if pen is not None and enough_of_the_hand(area):
                refused += 1
                joined += areas_join(area, pen, canvas[inside], place)
                if got is not None or not hidden:
                    lost.append((*place, got))
    assert not joined, joined
    assert not lost, (len(lost), lost[:10])
    assert refused > 25, (refused, len(places))
