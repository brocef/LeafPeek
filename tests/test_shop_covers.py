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
from fakes import HAND_FORMS, hand, pasted
from chrome_like import starts, through_browser
from test_inventory import write_count

COVERS = Path(__file__).parent / "fixtures" / "windows" / "shop-covers"
LESSER = "row-0-lesser-scroll-count-1-icon-in-hand-colours.png"
INTERMEDIATE = "row-1-reads.png"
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


def hand_fragment():
    """The real hand's piece in row-2's crop (rows 24 to 35, columns 183 to 198): its pixels of black, white or the hand's
    colours. That leaves out the row's background and the line under the row (row 35, columns 183 to 191)."""
    piece = crop("row-2-hand-over-price-end.png")[24:36, 183:199]
    ours = (piece == 0).all(-1) | (piece == 255).all(-1) | (piece[:, :, None] == slots.HAND).all(-1).any(-1)
    return piece, ours


# Step 1: the hand beside a count needs some of its body colours (spec Design 2)

def test_the_scroll_s_count_is_read():
    """Criterion 5: the Lesser scroll's picture has 23 pixels of the last two of `slots.HAND`'s colours beside its count
    ((204, 204, 187), the second of them, is in no form of the hand), and none of the other four."""
    assert reading("windows", slots.count, slot_of(LESSER)) == 1


@starts
def test_the_scroll_s_count_is_read_in_a_browser_s_copy(start):
    """The same row as a browser sends it, where the hand's colours are only near."""
    with extend._reading_as(True, "windows"):
        row = through_browser(crop(LESSER), *start)
        assert slots.count(row[3:3 + slots.SIZE, 0:slots.SIZE]) == 1


# Where 20 or more of a form's pixels fall in a digit's place, with the fewest of `slots.HAND[:4]` among them.
HIDING = {"open": (439, 7), "pointing": (406, 4), "pointing-thumb": (403, 4), "closed": (363, 4), "closed-thumb-out": (388, 4),
          "leaning": (394, 4), "leaning-far": (378, 4), "pointing-thumb-mouse": (356, 14), "leaning-mouse-red": (347, 14)}


@pytest.mark.parametrize("form", sorted(HAND_FORMS))
def test_the_hand_hides_a_digit_s_place_wherever_it_could(form):
    """Criterion 3: each form of the hand at every place where 20 or more of its pixels fall in a digit's place; `HAND_BODY` (4)
    of them are always of `slots.HAND[:4]`."""
    colours, shown = hand(form)
    place = np.empty((*PLACE, 3), np.uint8)
    place[:] = slots.EMPTY
    found, fewest = 0, None
    for top in range(-31, PLACE[0]):
        for left in range(-31, PLACE[1]):
            area = pasted(place, colours, shown, top, left)
            if slots.hand_pixels(area) >= slots.HIDES:
                found += 1
                assert slots.hand_hides(area), (top, left)
                body = int((area[:, :, None] == slots.HAND[:4]).all(-1).any(-1).sum())
                fewest = body if fewest is None else min(fewest, body)
    assert (found, fewest) == HIDING[form]


MARGIN = 8  # the row's background round the slot


@pytest.mark.parametrize("picture", [LESSER, INTERMEDIATE])
@pytest.mark.parametrize("text", ["11", "15"])
@pytest.mark.parametrize("cover", [*sorted(HAND_FORMS), "row-2's piece"])
def test_a_count_beside_a_scroll_is_never_read_short_under_the_hand(picture, text, cover):
    """Criterion 3: a hand over a count beside a picture that has two of `slots.HAND`'s colours. Each form of the hand is placed
    1 pixel apart wherever it overlaps the slot, its shape over the slot given as the reader gives it; the real hand's piece
    in row-2's crop, which is no whole form, wherever it overlaps the digits' rows, for the colour checks alone. Each reading
    is None or the true count."""
    token = extend._FONT_SET.set("windows")
    try:
        canvas = np.empty((slots.SIZE + 2 * MARGIN, slots.SIZE + 2 * MARGIN, 3), np.uint8)
        canvas[:] = player_shop.FOR_SALE[1]
        slot = canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]
        slot[:] = slot_of(picture)
        write_count(slot, text)
        assert slots.count(canvas[MARGIN:MARGIN + slots.SIZE, MARGIN:MARGIN + slots.SIZE]) == int(text)
        if cover in HAND_FORMS:
            colours, where = hand(cover)
            places = [(y, x) for y in range(-31, 32) for x in range(-31, 32)]
        else:
            colours, where = hand_fragment()
            height, width = where.shape
            top = slots.DIGITS_TOP - 1
            places = [(y, x) for y in range(top - height + 1, top + PLACE[0]) for x in range(-width + 1, slots.SIZE)]
        wrong, read = [], 0
        for y, x in places:
            pixels = pasted(canvas, colours, where, MARGIN + y, MARGIN + x)
            shape = pasted(np.zeros((*canvas.shape[:2], 1), bool), np.ones((*where.shape, 1), bool), where, MARGIN + y, MARGIN + x)[..., 0]
            inside = slice(MARGIN, MARGIN + slots.SIZE)
            got = slots.count(pixels[inside, inside], hand=shape[inside, inside] if cover in HAND_FORMS else None)
            if got == int(text):
                read += 1
            elif got is not None:
                wrong.append((x, y, got))
        assert not wrong, wrong[:10]
        assert read > 0  # it is not refusing everything
        print(f"{picture} {text} {cover}: read at {read} of {len(places)} places")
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


def read_price(line):
    """The price line that a covered one stands for, or None."""
    found = player_shop.PRICE.fullmatch(read_line(line, price=True) or "")
    return found and f"{found[1]} for {found[2]} mesos"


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
    for column in range(first_dot, dots[-1] + 1):  # over the "..." (right after its last dot, it reads: see below)
        cases.append((f"'...' cut at {column}", covered(drawn(short), column), False))
    price = "1 for 25,555 mesos"
    for column in range(ink_columns("1 for 25,")[-1] + 1, ink_columns("1 for 25,555 m")[-1] + 1):  # up to the last column of "mesos"'s "m"
        cases.append((f"a price cut at {column}", covered(drawn(price), column), True))
    for word in ("Gold", "Gold Mo", "Gold Moon Sho"):  # over part of a letter: each column of the next letter
        start, end = ink_columns(word)[-1] + 1, ink_columns(name[:len(word) + 1])[-1]
        for column in range(start, end + 1):
            cases.append((f"letter after {word!r} cut at {column}", covered(drawn(name), column), False))
    outlined = covered(drawn(name), last + 3)
    outlined[:, last + 2] = INK  # a cover's outline in the ink's colour, one empty column after the name
    cases.append(("ink just left of the cover", outlined, False))
    touching = covered(drawn(name), last + 2)  # a cover's black outline right against a whole name's last letter
    touching[:, last + 1] = INK
    cases.append(("an outline touching a whole name's end", touching, False))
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
        assert read_price(covered(drawn(price), ink_columns(price)[-1] + 2)) == price
        # a cover with no outline right against the last dot, or the last "s": that column is the text's own
        assert read_line(covered(drawn(short), ink_columns(short)[-1] + 1)) == short
        assert read_price(covered(drawn(price), ink_columns(price)[-1] + 1)) == price
        # a cover whose own ink-coloured column looks like a fourth dot, a dot's step after the last one: as an outline it is
        # left out, which reads, so it is never taken for text ("Gold Moon Sh...." would name items beginning "Gold Moon Sh.")
        dotted = covered(drawn(short), ink_columns(short)[-1] + 4)
        dotted[8, ink_columns(short)[-1] + 3] = INK
        assert read_line(dotted) == short
        # a cover's black outline right against the last dot is left out as an outline, and the dot is whole
        touching = covered(drawn(short), ink_columns(short)[-1] + 2)
        touching[:, ink_columns(short)[-1] + 1] = INK
        assert read_line(touching) == short
        # without a cover the line reads as before
        assert read_line(drawn(name)) == name and read_line(drawn(price), price=True) == price
    finally:
        extend._FONT_SET.reset(token)


# A price whose "mesos" is covered from its first "e" on

COVERED_PRICES = ["1 for 25,555 mesos", "1 for 7 mesos", "10 for 1,111 mesos", "250 for 88 mesos", "3 for 2,147,483,647 mesos"]


def end_of_m(price):
    """The last column of the "m" of "mesos"."""
    return ink_columns(price.removesuffix("esos"))[-1]


@pytest.fixture(params=FONT_SETS)
def letters(request):
    with extend._reading_as(False, request.param):
        yield request.param


@pytest.mark.parametrize("price", COVERED_PRICES)
def test_a_price_is_read_from_its_whole_m_on(letters, price):
    """With a cover that has no outline, one with an outline, and one that begins with a strip of the row's own colour, which cannot be seen."""
    line, last = drawn(price), end_of_m(price)
    for column in range(player_shop.ROW_PEN, player_shop.TEXT_WIDTH - 1):
        assert read_price(covered(line, column)) == (price if column > last else None), column
        outlined = covered(line, column + 1)
        outlined[:, column] = INK
        assert read_price(outlined) == (price if column > last else None), column
        for wide in range(1, min(15, player_shop.TEXT_WIDTH - column)):
            strip = covered(line, column + wide)
            strip[:, column:column + wide] = BACKGROUND
            assert read_price(strip) == (price if column > last else None), (column, wide)
        alone = line.copy()  # such a strip with nothing else beside it
        alone[:, column:] = BACKGROUND
        assert read_price(alone) in ((None, price) if column > last else (None,)), column


def test_an_m_that_is_cut_is_no_m(letters):
    """Cut, it is a part that looks like an "r" or an "n". Where a cover's black outline takes the place of its last stroke, it is whole again,
    and all before it is in sight."""
    price = "1 for 15,999 mesos"
    line, last = drawn(price), end_of_m(price)
    first = ink_columns("1 for 15,999 ")[-1] + 1
    stroke = line[:, last].copy()
    for column in range(first, last + 1):
        cut = covered(line, column + 3)
        cut[:, column:column + 3] = BACKGROUND
        assert read_price(cut) is None, column
    cut = covered(line, last + 1)
    cut[:, last] = stroke
    assert read_price(cut) == price


@pytest.mark.parametrize("text", ["1 for 1599 mesos", "1 for 15,99 mesos", "1 for ,999 mesos", "1 for 15,999m", "15,999 mesos", "for 15,999 mesos",
                                  "1 for 15,999 n", "1 for 15,999 r", "1 for 15,999 M", "1 for 15 999 mesos"])
def test_what_is_no_price_is_not_read_before_a_cover(letters, text):
    line = drawn(text)
    for column in range(player_shop.ROW_PEN, player_shop.TEXT_WIDTH):
        assert read_price(covered(line, column)) is None, column


def test_a_cover_in_front_of_the_price_leaves_it_unread(letters):
    """What stands right of a cover is never read, and what a strip of the row's own colour hides in front is missed (`ROW_PEN`)."""
    price = "11 for 15,999 mesos"
    line, last = drawn(price), end_of_m(price)
    for column in range(player_shop.ROW_PEN, last + 1):
        over = line.copy()
        over[:, column] = COVER
        assert read_price(over) is None, column
    hidden = covered(line, last + 1)
    hidden[:, :ink_columns("1")[-1] + 1] = BACKGROUND
    assert read_price(hidden) is None


def test_the_cover_s_own_ink_beside_the_price_changes_nothing(letters):
    """One column in the ink's colour, with any of its pixels, at each place after the "m": the price is the same or not read."""
    price, read = "1 for 15,999 mesos", 0
    line, last = drawn(price), end_of_m(price)
    for column in range(last - 8, last + 14):
        for top in range(player_shop.LINE):
            for bottom in range(top + 1, player_shop.LINE + 1):
                over = covered(line, column + 1)
                over[:, column] = BACKGROUND
                over[top:bottom, column] = INK
                found = read_price(over)
                assert found in (None, price), (column, top, bottom, found)
                read += found is not None
                assert found == price or column <= last, (column, top, bottom)
    assert read


# An item's description box over a row's end, as the crops show it: columns 151 to 160 (the box's first ten) of each line.
# It has no outline in the ink's colour: its first column is already its own colour, with the row's background before it.
NAME_ROWS, PRICE_ROWS, LINE_LEFT = slice(5, 16), slice(22, 33), 37  # the lines' rows and first column in a crop
DESCRIBED = ["row-3-description-over-row-end.png", "row-4-description-over-row-end.png", "row-5-description-over-row-end.png"]


def description(name, price=False):
    return crop(name)[PRICE_ROWS if price else NAME_ROWS, LINE_LEFT + 151:LINE_LEFT + 161]


def described(line, column, piece):
    """The line with a piece of the description box pasted from this column, cut at the line's end."""
    out = line.copy()
    width = min(piece.shape[1], out.shape[1] - column)
    out[:, column:column + width] = piece[:, :width]
    return out


REPORT = ("Painting of Zombie Mush...", "1 for 249,999 mesos")  # report-item-20261214-160818's third row


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_the_report_s_row_reads(font_set):
    """A name's last dot right against an item's description box (the Mac's report, whose frame is gone, drawn again): that
    column is the text's own, not the cover's outline."""
    token = extend._FONT_SET.set(font_set)
    try:
        name, price = REPORT
        last = ink_columns(name)[-1]
        if font_set == "crossover":
            assert last == 146  # the report's column, with the box from 147
        left, top, width, height = player_shop.ROW_PLACE
        row = np.empty((height, width, 3), np.uint8)
        row[:] = BACKGROUND
        row[3:3 + slots.SIZE, 0:slots.SIZE] = slot_of(INTERMEDIATE)  # an item picture whose count reads 8
        line_top, line_left = player_shop.NAME_TOP - top, player_shop.TEXT_X - left
        for below, text, price_line in ((0, name, False), (player_shop.PRICE_BELOW, price, True)):
            line = described(drawn(text), last + 1, description(DESCRIBED[0], price_line))
            row[line_top + below:line_top + below + player_shop.LINE, line_left:line_left + player_shop.TEXT_WIDTH] = line
        found = player_shop._row(window_with(row), 0)
        assert isinstance(found, player_shop.PlayerShopRow)
        assert (found.name, found.id, found.count, found.per_bundle, found.price, found.sold) == (
            "Painting of Zombie Mushmom", 3000060, 8, 1, 249999, False)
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


def real_covers(line, column, hand_too, price=False):
    """The line covered from this column by a block, by a block with a black outline 1 and 2 columns wide on its left, by
    the pieces of an item's description box in the crops (`DESCRIBED`, the price line's rows for a price), and (with
    `hand_too`) by the open hand, its first column one left of this one, at heights from 30 rows above the line to 10 below
    in steps of 3."""
    out = [covered(line, column)] + [described(line, column, description(name, price)) for name in DESCRIBED]
    for wide in (1, 2):
        b = covered(line, column)
        b[:, max(column - wide, 0):column] = INK
        out.append(b)
    if hand_too:
        colours, where = hand()
        out += [pasted(line, colours, where, top, column - 1) for top in range(-30, 11, 3)]
    return out


SAMPLED = 15  # names drawn at random, and as many holding "." or "1 ": the sweep takes about 25 seconds a font set on an idle machine, about a minute under load


@pytest.fixture
def cached_text(monkeypatch):
    """`player_shop._text` remembering its answers: the same ink before a cover recurs often, and `_text` depends on nothing
    else (the font set is fixed within a test)."""
    text_of, known = player_shop._text, {}

    def remembered(ink):
        key = (ink.shape, ink.tobytes())
        if key not in known:
            known[key] = text_of(ink)
        return known[key]

    monkeypatch.setattr(player_shop, "_text", remembered)


def sample_names():
    """The sweep's names, in the current font set: some drawn at random, as many holding "." or "1 ", and "Gold Moon Shoes"."""
    import random
    from leafpeek.tables import items
    full = glyphs.Font.load("names")
    names = sorted(n for n in items._index().by_name if full.can_draw(n))
    marked = [n for n in names if "." in n or "1 " in n]
    return random.Random(1).sample(names, SAMPLED) + random.Random(2).sample(marked, SAMPLED) + ["Gold Moon Shoes"]


# The two sweeps below are each split into parts that take every PARTS-th line from the same list, so that a run with
# workers spreads them out; together the parts sweep every line, as one test did before.
COVER_PARTS, DOTS_PARTS = 8, 2


@pytest.mark.parametrize("part", range(COVER_PARTS))
@pytest.mark.parametrize("font_set", FONT_SETS)
def test_real_covers_never_give_a_wrong_line(font_set, part, cached_text):
    """Criterion 2's sweep: lines of item names (shortened as the game does) and prices, covered at every column. Every line
    read is the drawn text, or for a name, a text that names the same item."""
    from leafpeek.tables import items
    token = extend._FONT_SET.set(font_set)
    try:
        sample = sample_names()
        wrong, read = [], 0
        for text, price in ([(n, False) for n in sample] + [(p, True) for p in PRICES])[part::COVER_PARTS]:
            shown = text if price else shortened(text, SHORTENED_WITHIN[font_set])
            if shown is None:
                continue
            truth = None if price else items.shown_anywhere(shown)
            line = drawn(shown)
            for column in range(2, player_shop.TEXT_WIDTH):
                for cover in real_covers(line, column, hand_too=price or column % 4 == 0, price=price):
                    found = read_price(cover) if price else read_line(cover)
                    if found is None:
                        continue
                    read += 1
                    if found != shown and (price or items.shown_anywhere(found) != truth):
                        wrong.append((shown, column, found))
        assert not wrong, wrong[:10]
        assert read > 0
        print(f"{font_set}, part {part}: of {len(sample)} names and {len(PRICES)} prices, {read} covered lines read")
    finally:
        extend._FONT_SET.reset(token)


@pytest.mark.parametrize("part", range(DOTS_PARTS))
@pytest.mark.parametrize("font_set", FONT_SETS)
def test_the_hand_round_a_shortened_name_s_dots_never_gives_a_wrong_line(font_set, part, cached_text):
    """Where ink right against a cover is read as the text's own (a name's last dot), densely: each form of the hand at every
    height from 31 rows above the line to 10 below, with its leftmost pixel within the line at every column from 6 before
    the first dot of a shortened name's "..." to 3 after its last dot. Every line read is the drawn text, or a text naming
    the same item."""
    from leafpeek.tables import items
    token = extend._FONT_SET.set(font_set)
    try:
        wrong, read, tried = [], 0, 0
        cut = [(text, shown) for text in sample_names() if (shown := shortened(text, SHORTENED_WITHIN[font_set])) not in (None, text)]
        for text, shown in cut[part::DOTS_PARTS]:
            truth, line = items.shown_anywhere(shown), drawn(shown)
            dots = ink_columns(shown)
            first_dot = ink_columns(shown[:-3])[-1] + 1
            for form in sorted(HAND_FORMS):
                colours, where = hand(form)
                for top in range(-31, 11):
                    within = where[max(0, -top):max(0, player_shop.LINE - top)]  # its rows over the line
                    if not within.any():
                        continue
                    leftmost = int(np.flatnonzero(within.any(axis=0))[0])
                    for column in range(first_dot - 6, dots[-1] + 4):
                        found = read_line(pasted(line, colours, where, top, column - leftmost))
                        tried += 1
                        if found is None:
                            continue
                        read += 1
                        if found != shown and items.shown_anywhere(found) != truth:
                            wrong.append((shown, form, column, top, found))
        assert not wrong, wrong[:10]
        assert read > 0
        print(f"{font_set}: {tried} placements, {read} read")
    finally:
        extend._FONT_SET.reset(token)
