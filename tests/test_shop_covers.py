"""Player shop rows covered only beyond their text, and counts beside item pictures that share some of the pointer's colours.

The crops in fixtures/windows/shop-covers are the six rows of one picture of another player's shop (Windows, read with the
`windows` font set), each cut at `player_shop.ROW_PLACE`."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, slots
from leafpeek.engine import glyphs
from test_inventory import write_count

COVERS = Path(__file__).parent / "fixtures" / "windows" / "shop-covers"
LESSER = "row-0-lesser-scroll-count-1-icon-in-hand-colours.png"
INTERMEDIATE = "row-1-reads.png"
HAND = cv2.imread(str(Path(__file__).parent / "fixtures" / "pointer-hand.png"), cv2.IMREAD_UNCHANGED)
PLACE = (11, 8)  # a digit's place beside a count: its rows and columns (`slots.count`)


@pytest.fixture(autouse=True)
def fresh():
    glyphs.clear_caches()
    yield
    glyphs.clear_caches()


def reading(font_set, function, *args):
    token = extend._FONT_SET.set(font_set)
    try:
        return function(*args)
    finally:
        extend._FONT_SET.reset(token)


def crop(name):
    return cv2.imread(str(COVERS / name))


def slot_of(name):
    """The row's item picture, as `player_shop._row` cuts it (the slot is 3 rows below the row's top)."""
    return crop(name)[3:3 + slots.SIZE, 0:slots.SIZE].copy()


def white_hand():
    """The test hand with its see-through inside filled white, as the real hand is: in each row, every see-through pixel
    between the row's first and last solid pixel. The colours, and where the hand is."""
    shown = HAND[..., 3] > 0
    colours, filled = HAND[..., :3].copy(), shown.copy()
    for row in range(HAND.shape[0]):
        solid = np.flatnonzero(shown[row])
        if len(solid):
            gap = np.zeros(HAND.shape[1], bool)
            gap[solid[0]:solid[-1] + 1] = True
            gap &= ~shown[row]
            colours[row, gap] = 255
            filled[row, gap] = True
    return colours, filled


def hand_fragment():
    """The real hand's piece in row-2's crop (rows 24 to 35, columns 183 to 198): its pixels of black, white or the hand's
    colours. That leaves out the row's background and the line under the row (row 35, columns 183 to 191)."""
    piece = crop("row-2-hand-over-price-end.png")[24:36, 183:199]
    ours = (piece == 0).all(-1) | (piece == 255).all(-1) | (piece[:, :, None] == slots.HAND).all(-1).any(-1)
    return piece, ours


def pasted(canvas, colours, where, top, left):
    """`canvas` with these colours over it where `where` says, their top left at (top, left); parts outside are cut off."""
    out = canvas.copy()
    height, width = where.shape
    y0, x0 = max(top, 0), max(left, 0)
    y1, x1 = min(top + height, canvas.shape[0]), min(left + width, canvas.shape[1])
    if y0 >= y1 or x0 >= x1:
        return out
    mask = where[y0 - top:y1 - top, x0 - left:x1 - left]
    out[y0:y1, x0:x1][mask] = colours[y0 - top:y1 - top, x0 - left:x1 - left][mask]
    return out


# Step 1: the hand beside a count needs some of its body colours (spec Design 2)

def test_the_scroll_s_count_is_read():
    """Criterion 5: the Lesser scroll's picture has 23 pixels of the hand's two shared colours beside its count, and none of
    the other four."""
    assert reading("windows", slots.count, slot_of(LESSER)) == 1


def test_the_hand_hides_a_digit_s_place_wherever_it_could():
    """Criterion 3: the test hand at every place where 20 or more of its pixels fall in a digit's place."""
    shown = HAND[..., 3] > 0
    place = np.empty((*PLACE, 3), np.uint8)
    place[:] = slots.EMPTY
    found = 0
    for top in range(-HAND.shape[0] + 1, PLACE[0]):
        for left in range(-HAND.shape[1] + 1, PLACE[1]):
            area = pasted(place, HAND[..., :3], shown, top, left)
            if slots.hand_pixels(area) >= slots.HIDES:
                found += 1
                assert slots._hand_hides(area), (top, left)
    assert found == 514


MARGIN = 8  # the row's background round the slot


def old_count(slot):
    """The count as read before `HAND_BODY`: 20 or more of the hand's colours alone hid a digit."""
    saved = slots._hand_hides
    slots._hand_hides = lambda area: slots.hand_pixels(area) >= slots.HIDES
    try:
        return slots.count(slot)
    finally:
        slots._hand_hides = saved


# "15" under the white-filled hand is read as 1 at a few places beside either scroll, with the rule before HAND_BODY as well
# (at the same places): there only 16 or 17 of the place's pixels have the hand's colours, below HIDES, and the rest of the
# hand there is white, which is no colour of HAND and is the digits' own fill in their top rows. That is the test hand's
# see-through problem, older than this item (2026-12-13-the-test-picture-of-the-pointer-s-hand-is-see-through-...), so this
# sweep asks only that HAND_BODY reads no count short that the old rule did not.
SAME_AS_BEFORE = {("white hand", "15")}


@pytest.mark.parametrize("picture", [LESSER, INTERMEDIATE])
@pytest.mark.parametrize("text", ["11", "15"])
@pytest.mark.parametrize("hand", ["white hand", "row-2's piece"])
def test_a_count_beside_a_scroll_is_never_read_short_under_the_hand(picture, text, hand):
    """Criterion 3: a hand over a count beside a picture that has two of the hand's colours. The white-filled test hand is
    placed 1 pixel apart wherever it overlaps the slot; the real hand's piece wherever it overlaps the digits' rows. Each
    reading is None or the true count; for "15" under the white hand, or the same as the old rule's (SAME_AS_BEFORE)."""
    token = extend._FONT_SET.set("windows")
    try:
        canvas = np.empty((slots.SIZE + 2 * MARGIN, slots.SIZE + 2 * MARGIN, 3), np.uint8)
        canvas[:] = player_shop.FOR_SALE[1]
        slot = canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]
        slot[:] = slot_of(picture)
        write_count(slot, text)
        assert slots.count(canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]) == int(text)
        if hand == "white hand":
            colours, where = white_hand()
            places = [(y, x) for y in range(-31, 32) for x in range(-31, 32)]
        else:
            colours, where = hand_fragment()
            height, width = where.shape
            top = slots.DIGITS_TOP - 1
            places = [(y, x) for y in range(top - height + 1, top + PLACE[0]) for x in range(-width + 1, slots.SIZE)]
        wrong, read, as_before = [], 0, 0
        for y, x in places:
            pixels = pasted(canvas, colours, where, MARGIN + y, MARGIN + x)
            seen = pixels[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]
            got = slots.count(seen)
            if got == int(text):
                read += 1
            elif got is not None:
                if (hand, text) in SAME_AS_BEFORE and got == old_count(seen):
                    as_before += 1
                else:
                    wrong.append((x, y, got))
        assert not wrong, wrong[:10]
        assert read > 0  # it is not refusing everything
        print(f"{picture} {text} {hand}: read at {read} of {len(places)} places, short as before at {as_before}")
    finally:
        extend._FONT_SET.reset(token)


# Step 2: a covered row's line reads when its own text shows it is complete (spec Design 1)

# (name, ID, count, per bundle, price, sold) of each crop: spec criterion 1
CROPS = {
    LESSER: ("Shoes Speed Scroll: Lesser", 2040704, 1, 1, 19111, False),
    INTERMEDIATE: ("Shoes Speed Scroll: Intermediate", 2040705, 8, 1, 199111, False),
    "row-2-hand-over-price-end.png": ("Shoes Evasion Scroll: Greater", 2040710, 1, 1, 9111, False),
    "row-3-description-over-row-end.png": ("Gloves Crit. Rate Scroll: Intermediate", 2040813, 5, 1, 211111, False),
    "row-4-description-over-row-end.png": ("Gloves Accuracy Scroll: Greater", 2040810, 1, 1, 5111, False),
    "row-5-description-over-row-end.png": ("Gold Moon Shoes", 1072102, 1, 1, 25555, False),
}


def window_with(row):
    """A player shop's window, empty but for this row in its first place."""
    left, top, width, height = player_shop.ROW_PLACE
    window = np.zeros((top + player_shop.ROWS * player_shop.PITCH + 20, left + width + 30, 3), np.uint8)
    window[top:top + height, left:left + width] = row
    return window


@pytest.mark.parametrize("name, expected", CROPS.items())
def test_each_covered_row_reads(name, expected):
    """Criterion 1."""
    found = reading("windows", player_shop._row, window_with(crop(name)), 0)
    assert isinstance(found, player_shop.PlayerShopRow)
    assert (found.name, found.id, found.count, found.per_bundle, found.price, found.sold) == expected


@pytest.mark.parametrize("name", [name for name in CROPS if name != INTERMEDIATE])
def test_each_covered_row_is_unread_with_the_mac_s_letters(name):
    """Criterion 1's covered rows (0 and 2 to 5) are Windows pictures: read with the Mac's font set they stay unread, rather
    than giving a row with a wrong line."""
    assert reading("crossover", player_shop._row, window_with(crop(name)), 0) is None


INK, BACKGROUND = player_shop.FOR_SALE
COVER = (40, 200, 40)  # neither ink nor background
FONT_SETS = ["crossover", "windows"]


def drawn(text):
    """A row's line with this text, as the game draws it (the names font with its capital I), on a row for sale."""
    ink = glyphs.Font.load("names").draw(text, player_shop.TEXT_WIDTH, start=4)
    line = np.empty((player_shop.LINE, player_shop.TEXT_WIDTH, 3), np.uint8)
    line[:] = BACKGROUND
    line[ink] = INK
    return line


def ink_columns(text):
    return np.flatnonzero(glyphs.Font.load("names").draw(text, 400, start=4).any(axis=0))  # wide enough for any name


def covered(line, column):
    out = line.copy()
    out[:, column:] = COVER
    return out


def read_line(line, price=False):
    return player_shop._row_line(line, INK, BACKGROUND, price)


def refused_cases():
    """(name, line, price) for every case of criterion 2 that must be None, in the current font set."""
    cases = []
    name = "Gold Moon Shoes"
    last = ink_columns(name)[-1]
    for empty in range(0, 8):  # 0 to 7 empty columns before the cover
        cases.append((f"whole name, {empty} empty", covered(drawn(name), last + 1 + empty), False))
    short = "Gold Moon Sh..."
    dots = ink_columns(short)
    first_dot = ink_columns("Gold Moon Sh")[-1] + 1
    for column in range(first_dot, dots[-1] + 2):  # over the "...", and right after its last dot
        cases.append((f"'...' cut at {column}", covered(drawn(short), column), False))
    price = "1 for 25,555 mesos"
    ink = ink_columns(price)
    for column in range(ink_columns("1 for 25,555 ")[-1] + 1, ink[-1] + 2):  # over "mesos", and right after its last ink
        cases.append((f"'mesos' cut at {column}", covered(drawn(price), column), True))
    for word in ("Gold", "Gold Mo", "Gold Moon Sho"):  # over part of a letter: each column of the next letter
        start, end = ink_columns(word)[-1] + 1, ink_columns(name[:len(word) + 1])[-1]
        for column in range(start, end + 1):
            cases.append((f"letter after {word!r} cut at {column}", covered(drawn(name), column), False))
    outlined = covered(drawn(name), last + 3)
    outlined[:, last + 2] = INK  # a cover's outline in the ink's colour, one empty column after the name
    cases.append(("ink just left of the cover", outlined, False))
    cases.append(("the whole line", covered(drawn(name), 0), False))
    # Z's first column is the "." glyph in both font sets. The cover starts right after it. No item name holds "..", so a
    # text before a cut that ends in ".." followed by such a column cannot be a real shortened name, and must not read.
    z_first = ink_columns("Gold Moon..Z")[len(ink_columns("Gold Moon.."))]
    cases.append(("'..Z' cut after Z's first column", covered(drawn("Gold Moon..Z"), z_first + 1), False))
    return cases


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_a_cover_that_could_hide_a_letter_is_refused(font_set):
    """Criterion 2: a cover that could hide a letter leaves the line unread (None, never "")."""
    token = extend._FONT_SET.set(font_set)
    try:
        read = {case: read_line(line, price) for case, line, price in refused_cases()}
        assert all(found is None for found in read.values()), {case: found for case, found in read.items() if found is not None}
    finally:
        extend._FONT_SET.reset(token)


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_a_cover_after_the_text_is_read(font_set):
    """Criterion 2: a whole name with 8 empty columns before the cover; a "..." name or a whole price with one."""
    token = extend._FONT_SET.set(font_set)
    try:
        name, short, price = "Gold Moon Shoes", "Gold Moon Sh...", "1 for 25,555 mesos"
        assert read_line(covered(drawn(name), ink_columns(name)[-1] + 1 + player_shop.TEXT_GAP + 1)) == name
        assert read_line(covered(drawn(short), ink_columns(short)[-1] + 2)) == short
        assert read_line(covered(drawn(price), ink_columns(price)[-1] + 2), price=True) == price
        # without a cover the line reads as before
        assert read_line(drawn(name)) == name and read_line(drawn(price), price=True) == price
    finally:
        extend._FONT_SET.reset(token)


SHORTENED_WITHIN = {"windows": 150, "crossover": 153}  # the last column of ink the sweep lets a line have (spec, Problem)
PRICES = ["1 for 25,555 mesos", "1 for 9,999 mesos", "10 for 1,111 mesos", "3 for 11 mesos", "1 for 2,147,483,647 mesos"]


def shortened(text, within):
    """The text as the game shows it: whole when its ink ends at or before `within`, else its longest beginning with "..."
    that does."""
    if ink_columns(text)[-1] <= within:
        return text
    for end in range(len(text) - 1, 0, -1):
        shown = text[:end] + "..."
        if ink_columns(shown)[-1] <= within:
            return shown
    return None


def real_covers(line, column, hand_too):
    """The line covered from this column by a block, by a block with a black outline 1 and 2 columns wide on its left, and
    (with `hand_too`) by the white-filled hand, its first column one left of this one, at heights from 30 rows above the line
    to 10 below in steps of 3."""
    out = [covered(line, column)]
    for wide in (1, 2):
        b = covered(line, column)
        b[:, max(column - wide, 0):column] = INK
        out.append(b)
    if hand_too:
        colours, where = white_hand()
        out += [pasted(line, colours, where, top, column - 1) for top in range(-30, 11, 3)]
    return out


SAMPLED = 15  # names drawn at random, and as many holding "." or "1 ": the sweep takes about 15 seconds a font set


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_real_covers_never_give_a_wrong_line(font_set, monkeypatch):
    """Criterion 2's sweep: lines of item names (shortened as the game does) and prices, covered at every column. Every line
    read is the drawn text, or for a name, a text that names the same item."""
    import random
    from leafpeek.tables import items
    text_of, known = player_shop._text, {}

    def remembered(ink):  # the same ink before a cover recurs often; `_text` depends on nothing else
        key = (ink.shape, ink.tobytes())
        if key not in known:
            known[key] = text_of(ink)
        return known[key]

    monkeypatch.setattr(player_shop, "_text", remembered)
    token = extend._FONT_SET.set(font_set)
    try:
        full = glyphs.Font.load("names")
        names = sorted(n for n in items._index().by_name if full.can_draw(n))
        marked = [n for n in names if "." in n or "1 " in n]
        sample = random.Random(1).sample(names, SAMPLED) + random.Random(2).sample(marked, SAMPLED) + ["Gold Moon Shoes"]
        wrong, read = [], 0
        for text, price in [(n, False) for n in sample] + [(p, True) for p in PRICES]:
            shown = text if price else shortened(text, SHORTENED_WITHIN[font_set])
            if shown is None:
                continue
            truth = None if price else items.shown_anywhere(shown)
            line = drawn(shown)
            for column in range(2, player_shop.TEXT_WIDTH):
                for cover in real_covers(line, column, hand_too=price or column % 4 == 0):
                    found = read_line(cover, price)
                    if found is None:
                        continue
                    read += 1
                    if found != shown and (price or items.shown_anywhere(found) != truth):
                        wrong.append((shown, column, found))
        assert not wrong, wrong[:10]
        assert read > 0
        print(f"{font_set}: {len(sample)} names and {len(PRICES)} prices, {read} covered lines read")
    finally:
        extend._FONT_SET.reset(token)
