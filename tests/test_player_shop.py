"""Shops other players run (`leafpeek.builtin.player_shop`). The captures show other players' names and stay in the owner's data
folder, so these tests read them only where they are, and never write a seller's name or a shop's title here."""

from __future__ import annotations

import random
from dataclasses import asdict
from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import player_shop, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data
from leafpeek.plugins.market_analyzer.visits import rows_of
from leafpeek.tables import items

pytestmark = pytest.mark.owner_data  # most of these tests read the owner's captures and recordings


def capture(name):
    path = data.recording_path(name) / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's captures of player shops")
    return cv2.imread(str(path))


def read(name):
    return analyse(capture(name), [player_shop.EXTENSION])["player_shop"].value


def frame(name, number):
    path = data.recording_path(name) / f"frames/{number:06d}.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of player shops")
    return cv2.imread(str(path))


# Rows read since a cover over a row's end no longer refuses it (2026-12-13), each checked by eye on enlarged crops: the
# list had scrolled, so no nearby frame shows them uncovered. (name, ID, count, per bundle, price, sold) by row.
COVERED_BEYOND = {
    305: {2: ("Blue Axe", 1412004, 1, 1, 9999, False), 3: ("Mithril War Boots", 1072044, 1, 1, 1999, False)},
    306: {2: ("Blood Avarice", 1472015, 1, 1, 39999, False), 3: ("Blue Bamboo Hat", 1002083, 1, 1, 4999, False),
          4: ("Mithril Maul", 1422004, 1, 1, 9999, False), 5: ("Niam", 1412005, 1, 1, 10999, False)},
    626: {1: ("Weighted Earrings", 1032002, 1, 1, 6999, False)},
}


@pytest.mark.parametrize("number", COVERED_BEYOND)
def test_rows_covered_beyond_their_text_read(number):
    """m0-p2-dell-2-2026-12-03: rows whose lines something covers only past their text. The seller and title are not looked at."""
    shop = analyse(frame("m0-p2-dell-2-2026-12-03", number), [player_shop.EXTENSION])["player_shop"].value
    for row, expected in COVERED_BEYOND[number].items():
        found = shop.rows[row]
        assert found is not None, row
        assert (found.name, found.id, found.count, found.per_bundle, found.price, found.sold) == expected


# (name, count, per_bundle, price, sold) for each row, None for one that cannot be read for certain
ROWS = {
    "capture-20261208-123000": [("Black Sunglasses", 1, 1, 649999, False), ("White Label Ring", 1, 1, 3599999, False),
                                ("Heart Sunglasses", 1, 1, 349999, False), ("Frameless Glasses", 1, 1, 3249999, False),
                                ("Orange Mushroom Balloon", 1, 1, 149999, False), ("Bunny Earmuffs", 1, 1, 349999, False)],
    "capture-20261208-123008": [("Moon Rock", 18, 1, 33333, False), ("Black Crystal", 22, 1, 9999, False), ("Diamond", 74, 1, 3999, False),
                                ("Drake's Blood", 21, 1, 2999, False), ("Dragon Skin", 200, 1, 999, False),
                                ("Shoes Speed Scroll: Chaos", 32, 1, 75000, False)],
    # "One-Handed Blunt Weap..." and "Overall Armor DEF Scroll:..." could each be four scrolls: their pictures show the tier
    "capture-20261208-123013": [("Fairy Wand", 1, 1, 79999, False), ("One-Handed Blunt Weapon Attack Scroll: Intermediate", 1, 1, 29999, False),
                                ("Hat Accuracy Scroll: Intermediate", 0, 1, 54999, True),
                                ("Topwear HP Scroll: Intermediate", 0, 1, 19999, True), ("Overall Armor DEF Scroll: Intermediate", 0, 1, 19999, True),
                                ("Pet Equip Jump Scroll: Intermediate", 0, 1, 49999, True)],
    # "Overall Armor STR Scroll:..." could be four scrolls: its picture shows the tier
    "capture-20261208-123018": [("Spear Attack Scroll: Greater", 1, 1, 29999, False), ("Polearm Attack Scroll: Greater", 1, 1, 49999, False),
                                ("Shoes Speed Scroll: Chaos", 0, 1, 54999, True), ("Shield Accuracy Scroll: Chaos", 1, 1, 9999, False),
                                ("Topwear DEF Scroll: Chaos", 2, 1, 4999, False), ("Overall Armor STR Scroll: Greater", 1, 1, 31999, False)],
}


@pytest.mark.parametrize("name", ROWS)
def test_the_rows_of_the_owner_s_captures(name):
    shop = read(name)
    rows = shop.rows  # taken out first: a failing assert on `shop.rows` would print the whole reading, the seller with it
    assert [None if r is None else (r.name, r.count, r.per_bundle, r.price, r.sold) for r in rows] == ROWS[name]
    read_ok = bool(shop.seller)  # read, but not written here: a failure prints only this
    assert read_ok
    for row in rows:
        if row is not None:
            assert row.id is None or items.by_id(row.id).name == row.name


def test_titles_are_read_where_the_font_has_their_letters():
    first_read = read("capture-20261208-123000").title is not None  # a failure prints only these
    second_read = read("capture-20261208-123008").title is not None
    assert first_read and second_read
    unread = read("capture-20261208-123013").title is None  # not every letter is matched (a failure does not print it)
    assert unread


def test_the_market_analyzer_takes_the_reading_as_it_is():
    shop = read("capture-20261208-123008")
    rows = rows_of(asdict(shop))
    assert [(r.name, r.count, r.price) for r in rows][:2] == [("Moon Rock", 18, 33333), ("Black Crystal", 22, 9999)]


def test_a_covered_row_is_not_read():
    pixels = capture("capture-20261208-123008").copy()
    pixels[152 + 161 + 40:152 + 161 + 46, 422 + 60:422 + 90] = (40, 200, 40)  # something over the second row's name
    rows = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value.rows
    assert rows[1] is None and rows[0] is not None and rows[2] is not None


def test_the_player_s_own_shop_is_read_like_any_other():
    """It has the same window (m0-p2-1366-sharp-2026-12-03 is captured at full pixel size); the Market Analyzer marks it as
    the player's by the seller's name, which here is the character's name in the status bar."""
    path = data.recording_path("m0-p2-1366-sharp-2026-12-03") / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    found = analyse(cv2.imread(str(path)), [player_shop.EXTENSION, status_bar.EXTENSION])
    shop = found["player_shop"].value
    whole = shop is not None and len(shop.rows) == 6 and None not in shop.rows  # a failure prints only this
    assert whole
    same = bool(shop.seller) and shop.seller == found["character_name"].value  # compared, so a failure does not print them
    assert same


def test_the_window_stays_found_with_the_button_to_buy_lit():
    """The pointer lights "BUY ITEM" (capture-20261208-132232); a window lost for 2 seconds would split the Market Analyzer's visit."""
    shop = read("capture-20261208-132232")
    found = shop is not None and bool(shop.seller) and len(shop.rows) == 6  # a failure does not print the seller
    assert found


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


@pytest.mark.parametrize("name, first, last, position", [
    ("capture-20261208-123008", True, False, 0), ("capture-20261208-123013", True, False, 0),  # the thumb at the top
    ("capture-20261208-123000", False, True, 186), ("capture-20261208-123018", False, True, 186),  # and at the bottom
])
def test_the_scroll_bar_says_which_end_of_the_list_is_shown(name, first, last, position):
    shop = read(name)
    seen = (shop.first_row_visible, shop.last_row_visible, shop.scroll_position)  # not the whole reading, which has the seller
    assert seen == (first, last, position)
    assert type(seen[0]) is bool and type(seen[1]) is bool and type(seen[2]) is int


@pytest.mark.parametrize("down", range(0, 211 - 28 + 1, 30))
def test_the_scroll_bar_is_read_with_the_pointer_on_it(down):
    """The thumb is at the top, 25 lines high, so only the first of these places of the pointer touches it, and leaves enough of it in sight."""
    pixels = capture("capture-20261208-123008").copy()
    place = (slice(152 + 117, 152 + 145), slice(422 + 127, 422 + 150))  # beside the buttons in -123018
    pointer, without = capture("capture-20261208-123018")[place], pixels[place]
    under = _track(pixels)[down:down + 28, 0:23]
    mask = (pointer != without).any(axis=-1)  # only what differs from -123008 there: the pointer, not its background
    under[mask] = pointer[mask]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    seen = (shop.first_row_visible, shop.last_row_visible, shop.scroll_position)
    assert seen == (True, False, 0)


def test_a_thumb_between_the_ends_shows_neither_end():
    pixels = capture("capture-20261208-123008").copy()
    track = _track(pixels)
    empty, thumb = player_shop._bar()
    track[:] = empty
    track[93:93 + len(thumb)] = thumb
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    seen = (shop.first_row_visible, shop.last_row_visible, shop.scroll_position)
    assert seen == (False, False, 93)


def test_a_bar_with_no_thumb_is_not_read():
    """Its arrows are blue, as those of a list that can scroll: the thumb is hidden or not drawn yet, and nothing is known."""
    pixels = capture("capture-20261208-123008").copy()
    _track(pixels)[:] = player_shop._bar()[0]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    seen = (shop.first_row_visible, shop.last_row_visible, shop.scroll_position)
    assert seen == (None, None, None)


def test_plugins_receive_which_part_is_shown_and_the_same_rows():
    from leafpeek.host.plugins import plain
    value = plain(read("capture-20261208-123008"))
    assert value["first_row_visible"] is True and value["last_row_visible"] is False
    assert value["scroll_position"] == 0
    assert [(r.name, r.count) for r in rows_of(value)][:2] == [("Moon Rock", 18), ("Black Crystal", 22)]


def test_a_reading_built_without_the_scroll_bar_knows_neither_end():
    from leafpeek.host.plugins import plain
    shop = player_shop.PlayerShop("a", "b", ())
    assert (shop.first_row_visible, shop.last_row_visible, shop.scroll_position) == (None, None, None)
    assert "scroll_position" in plain(shop) and plain(shop)["scroll_position"] is None


# The thumb's position, from generated pictures (no file read but the repository's templates)

def _bar_window(*thumbs, arrows=(None, None)):
    """A grey window, the size the reader is given, with the empty track, a thumb at each position given, and the upper and the
    lower arrow, each "blue", "grey" or None for neither in sight."""
    window = np.full((400, 512, 3), 120, np.uint8)
    left, top, width, height = player_shop.TRACK
    empty, thumb = player_shop._bar()
    track = window[top:top + height, left:left + width]
    track[:] = empty
    for at in thumbs:
        track[at:at + len(thumb)] = thumb
    for n, colour in enumerate(arrows):
        if colour:
            at = player_shop.ARROWS[n]
            window[at:at + player_shop.ARROW, left:left + width] = player_shop._arrows()[colour == "grey"][n]
    return window


BLUE, GREY = ("blue", "blue"), ("grey", "grey")


def _over_lines(window, first, last, colour=(40, 200, 40)):
    """Something over these lines of the bar, counted from the track's top."""
    left, top, width = player_shop.TRACK[:3]
    window[top + first:top + last, left:left + width] = colour
    return window


def _bar(window):
    shop = player_shop.read_window(window)
    return shop.first_row_visible, shop.last_row_visible, shop.scroll_position


@pytest.mark.parametrize("at", [0, 1, 93, 185, 186])
@pytest.mark.parametrize("arrows", [BLUE, ("blue", None), (None, "blue")])
def test_a_whole_thumb_is_read_whatever_covers_the_rest(at, arrows):
    """Criterion 3: the track covered up to the thumb, from it on, or on both sides."""
    for above, below in ((True, False), (False, True), (True, True)):
        window = _bar_window(at, arrows=arrows)
        if above:
            _over_lines(window, 0, at)
        if below:
            _over_lines(window, at + 25, 211)
        assert _bar(window) == (at == 0, at == 186, at)


@pytest.mark.parametrize("change", ["two thumbs", "most of it covered", "no arrow in sight", "a grey arrow", "an empty track", "a covered track"])
def test_a_doubtful_bar_gives_no_position(change):
    """Criterion 4. The lines 130 to 150 are covered in every one, so that today's rule for a free track decides none."""
    window = {"two thumbs": lambda: _bar_window(0, 93, arrows=BLUE),
              "most of it covered": lambda: _over_lines(_bar_window(93, arrows=BLUE), 80, 114),
              "no arrow in sight": lambda: _bar_window(93),
              "a grey arrow": lambda: _bar_window(93, arrows=("blue", "grey")),
              "an empty track": lambda: _bar_window(arrows=BLUE),
              "a covered track": lambda: _bar_window()}[change]()
    assert _bar(_over_lines(window, 130, 150)) == (None, None, None)


@pytest.mark.parametrize("change", ["a pixel changed", "its first line covered", "its last line covered"])
def test_a_thumb_with_little_over_it_gives_its_place(change):
    """Unread until 2026-12-25: the rest of it says where it is (`shop_bar`)."""
    window = _bar_window(93, arrows=BLUE)
    if change == "a pixel changed":
        left, top = player_shop.TRACK[:2]
        window[top + 93 + 12, left + 10] += 1
    else:
        _over_lines(window, *((80, 94) if "first" in change else (117, 140)))
    assert _bar(_over_lines(window, 130, 150)) == (False, False, 93)


def test_the_quick_rule_is_asked_first_and_alone_where_it_reads(monkeypatch):
    """Criterion 12, and a short list, which the quick rule tells."""
    monkeypatch.setattr(player_shop.shop_bar, "place", lambda bar: pytest.fail("the slow rule was asked"))
    assert _bar(_over_lines(_bar_window(93, arrows=BLUE), 130, 150)) == (False, False, 93)
    assert _bar(_bar_window(arrows=GREY)) == (True, True, 0)


def _six(window, rows):
    """The window with this many rows that cannot be read, and the places after them empty."""
    for row in range(rows, player_shop.ROWS):
        top = player_shop.NAME_TOP + row * player_shop.PITCH
        window[top:top + player_shop.PRICE_BELOW + player_shop.LINE, player_shop.TEXT_X:player_shop.TEXT_X + player_shop.TEXT_WIDTH] = player_shop.FOR_SALE[1]
    return window


@pytest.mark.parametrize("rows", [0, 2, 6])
@pytest.mark.parametrize("arrows", [GREY, ("grey", None), (None, "grey")])
def test_a_list_too_short_to_scroll_shows_its_start_and_its_end(rows, arrows):
    """Criterion 5. Exactly six rows are such a list too. One grey arrow is enough, with part of the track covered."""
    for covered in (False, True):
        window = _six(_bar_window(arrows=arrows), rows)
        if covered:
            _over_lines(window, 60, 211)
        shop = player_shop.read_window(window)
        assert (len(shop.rows), _bar(window)) == (rows, (True, True, 0))


@pytest.mark.parametrize("arrows", [(None, None), ("grey", "blue"), ("blue", "grey"), ("blue", None)])
def test_an_empty_track_is_no_short_list_without_its_grey_arrows(arrows):
    assert _bar(_bar_window(arrows=arrows)) == (None, None, None)


def test_the_grey_arrows_are_the_ones_the_game_draws():
    """Cut from LeafPeek's own captures on Windows; every pixel is equal, so an own capture knows a short list by them."""
    for name, arrow in zip(("up", "down"), player_shop._arrows()[1]):
        cut = cv2.imread(str(Path(__file__).parent / "fixtures" / "windows" / f"shop-bar-arrow-{name}-grey.png"))
        assert cut.shape == arrow.shape and (cut == arrow).all()


def test_the_blue_arrows_are_the_ones_the_game_draws():
    """In the owner's captures at both ends of the list, and in every Windows piece where one is in sight."""
    for name in ("capture-20261208-123008", "capture-20261208-123018"):
        pixels, left = capture(name), CORNER[0] + player_shop.TRACK[0]
        for at, arrow in zip(player_shop.ARROWS, player_shop._arrows()[0]):
            assert (pixels[CORNER[1] + at:CORNER[1] + at + player_shop.ARROW, left:left + 25] == arrow).all()


def test_the_thumb_s_lowest_place_is_named():
    assert player_shop.SCROLL_END == player_shop.TRACK[3] - len(player_shop._bar()[1]) == 186


@pytest.mark.parametrize("k", [0, 1, 92, 93, 185, 186])
def test_every_place_of_the_thumb_is_passed_on(k):
    """Criterion 1. The grey rows are not read, so six places are read and the bar alone says whether the end is shown."""
    shop = player_shop.read_window(_bar_window(k))
    assert shop.scroll_position == k and type(shop.scroll_position) is int
    assert len(shop.rows) == 6 and (shop.first_row_visible, shop.last_row_visible) == (k == 0, k == 186)


def _one_pixel_changed():
    window = _bar_window(93)
    left, top = player_shop.TRACK[:2]
    window[top + 93 + 12, left + 10] = (0, 0, 255)
    return window


def _block_over():
    window = _bar_window(93)
    left, top, width = player_shop.TRACK[:3]
    window[top + 100:top + 120, left:left + width] = (40, 200, 40)
    return window


@pytest.mark.parametrize("window", [_bar_window, lambda: _bar_window(0, 100), _one_pixel_changed, _block_over],
                         ids=["no thumb", "two thumbs", "one pixel changed", "a block over the bar"])
def test_a_bar_that_is_not_the_track_and_one_thumb_gives_no_position(window):
    """Criterion 2."""
    shop = player_shop.read_window(window())
    assert shop.scroll_position is None and shop.first_row_visible is None


def test_plugins_receive_the_position_or_none():
    """Criterion 5: the key is there whether the bar is read or not."""
    from leafpeek.host.plugins import plain
    assert plain(player_shop.read_window(_bar_window(93)))["scroll_position"] == 93
    value = plain(player_shop.read_window(_bar_window()))
    assert "scroll_position" in value and value["scroll_position"] is None


def _fitting(track):
    """Every place of the thumb for which the track's lines that differ from the empty track and that thumb are one run of
    fewer than 28 lines (the pointer is 28 high), with how many lines differ."""
    empty, thumb = player_shop._bar()
    found = {}
    for at in range(len(track) - len(thumb) + 1):
        expected = np.repeat(empty, len(track), axis=0)
        expected[at:at + len(thumb)] = thumb
        lines = np.flatnonzero((track != expected).any(axis=-1).any(axis=-1))
        if len(lines) < 28 and (len(lines) == 0 or lines[-1] - lines[0] + 1 == len(lines)):
            found[at] = len(lines)
    return found


@pytest.mark.parametrize("frame, at, read", [("000305.png", 93, 93), ("000304.png", 186, 186)])
def test_a_thumb_between_the_ends_is_drawn_as_at_the_ends(frame, at, read):
    """Criterion 4, a guard against going backwards (it passes before the change). m0-p2-dell-2-2026-12-03: a 14-row list
    moved by clicks on its track, with the pointer over the track. Every line the pointer does not cover is the empty track
    or the thumb at one place, and no other place fits. In 305 the pointer is on the thumb, whose rest gives its place."""
    window = _window("m0-p2-dell-2-2026-12-03", frame)
    left, top, width, height = player_shop.TRACK
    assert _fitting(window[top:top + height, left:left + width]) == {at: 21}
    position = player_shop.read_window(window).scroll_position
    assert position == read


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
    seen = (len(shop.rows), shop.first_row_visible, shop.last_row_visible)
    assert seen == (4, False, True)
    shop = _emptied(capture("capture-20261208-123008").copy(), 4)  # the thumb at the top: the start shown as well
    seen = (len(shop.rows), shop.first_row_visible, shop.last_row_visible)
    assert seen == (4, True, True)


def test_an_empty_row_with_the_scroll_bar_s_thumb_covered_shows_only_the_end():
    pixels = capture("capture-20261208-123000").copy()
    _track(pixels)[190:] = (40, 200, 40)  # something over the thumb
    shop = _emptied(pixels, 4)
    seen = (len(shop.rows), shop.first_row_visible, shop.last_row_visible)
    assert seen == (4, None, True)


def test_the_player_s_own_shop_scrolled_to_its_end_does_not_show_its_start():
    """m0-p2-dell-2-2026-12-03 frame 304: the owner's own shop scrolled to its end shows two rows of its list, then empty
    ones, which are no rows, also under the hand; the pointer is over the scroll bar (and two rows), but not over its thumb, which stands at the end."""
    path = data.recording_path("m0-p2-dell-2-2026-12-03") / "frames/000304.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    shop = analyse(cv2.imread(str(path)), [player_shop.EXTENSION])["player_shop"].value
    seen = (len(shop.rows), shop.rows[0] is not None, shop.rows[1] is not None, shop.first_row_visible, shop.last_row_visible)
    assert seen == (2, True, True, False, True)


# The seller's name and the shop's title: each capture's reading is compared with its uncovered reading, never with a name.
OWN_SHOP = ("m0-p2-1366-sharp-2026-12-03", "000001.png")


def _window(name, frame="000001.png"):
    path = data.recording_path(name) / "frames" / frame
    if not path.exists():
        pytest.skip("needs the owner's captures of player shops")
    pixels = cv2.imread(str(path))
    place = player_shop.PlayerShopWindow().locate(pixels)
    return pixels[place.y:place.y + 400, place.x:place.x + 512].copy()


def _pointer():
    """The pointer beside the buttons in -123018, and which of its pixels are the pointer (those that differ from -123008)."""
    place = (slice(117, 145), slice(127, 150))
    pointer = _window("capture-20261208-123018")[place]
    return pointer, (pointer != _window("capture-20261208-123008")[place]).any(axis=-1)


def _covered(window, field, x, kind):
    top = getattr(player_shop, field.upper())[0]
    if kind == "block":
        window[top - 2:top + player_shop.LINE + 2, x:x + 6] = (40, 200, 40)
    elif kind == "strip":  # two pixels high, inside the line
        window[top + 4:top + 6, x:x + 3] = (128, 128, 128)
    else:
        pointer, mask = _pointer()
        under = window[top - 6:top + 22, x:x + 23]
        under[mask] = pointer[mask]
    return getattr(player_shop.read_window(window), field)


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-123008", "000001.png"), ("capture-20261208-132223", "000001.png")])
@pytest.mark.parametrize("kind", ["block", "strip", "pointer"])
def test_a_seller_with_anything_over_it_is_not_read(name, frame, kind):
    """Before, a cover over the end of the name shortened it (a separate Market Analyzer visit, or another's shop taken for
    the player's own); now anything in the seller's box but the white name and the box's blue leaves it unread."""
    window = _window(name, frame)
    read_ok = bool(player_shop.read_window(window).seller)  # read, but not written here
    assert read_ok
    _, left, width = player_shop.SELLER
    for x in range(left, left + width, 3):
        unread = _covered(window.copy(), "seller", x, kind) is None  # compared, so a failure does not print the name
        assert unread, (kind, x)


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-123008", "000001.png"), ("capture-20261208-132223", "000001.png")])
@pytest.mark.parametrize("kind", ["block", "strip", "pointer"])
def test_a_title_with_anything_over_it_is_not_read(name, frame, kind):
    window = _window(name, frame)
    title = player_shop.read_window(window).title
    read_ok = bool(title)  # read, but not written here
    assert read_ok
    _, left, _ = player_shop.TITLE
    for x in range(left, left + 8 * len(title), 3):
        unread = _covered(window.copy(), "title", x, kind) is None  # compared, so a failure does not print the title
        assert unread, (kind, x)


def test_covers_beside_the_seller_and_title_leave_them_read_the_same():
    window = _window(*OWN_SHOP)
    shop = player_shop.read_window(window)
    for field in ("seller", "title"):
        top, left, width = getattr(player_shop, field.upper())
        covered = window.copy()
        covered[top - 6:top - 1, left:left + width] = (40, 200, 40)  # just above the line
        covered[top + player_shop.LINE + 1:top + player_shop.LINE + 4, left:left + width] = (40, 200, 40)  # just below it
        same = getattr(player_shop.read_window(covered), field) == getattr(shop, field)  # a failure does not print it
        assert same, field


def _seller_moved(window, right):
    """The window with the seller's name moved this many columns right, the box's blue behind it."""
    top, left, width = player_shop.SELLER
    area = window[top:top + player_shop.LINE, left:left + width]
    ink = (area == 255).all(axis=-1)
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[np.roll(ink, right, axis=1)] = 255
    return player_shop.read_window(window).seller


def _seller_window(text, right=0):
    """A grey window with this name drawn in white on the seller box's blue, centred as the game centres it (its first letter's
    space at (85 - advance) // 2, rounded down), then moved `right` columns."""
    window = np.full((400, 512, 3), 120, np.uint8)
    top, left, width = player_shop.SELLER
    area = window[top:top + player_shop.LINE, left:left + width]
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[font().draw(text, width=width, start=(width - font().advance(text)) // 2 + right)] = 255
    return window


def _names(advance):
    """Names of letters and digits with this advance in the names font, built as a capital, some e's, i's and r's, then a
    digit or not. No l, which `with_capital_i` may change."""
    for capital, digit in (("K", ""), ("R", ""), ("K", "7")):
        for ees in range(12):
            for eyes in range(4):
                for ars in range(4):
                    name = capital + "e" * ees + "i" * eyes + "r" * ars + digit
                    if font().advance(name) == advance:
                        yield name


def test_a_seller_is_read_only_where_the_game_centres_it():
    """Criterion 5. All five sellers seen begin at (85 - advance) // 2: a name of any advance from 20 to 80, drawn there, reads;
    one column left or right of there, it does not. Nor does a centred name with a space, as a cover over the middle of a name
    is read as spaces."""
    for advance in range(20, 81):
        name = next(_names(advance), None)
        assert name is not None, advance  # found, so the test cannot pass by drawing nothing
        assert player_shop._seller(_seller_window(name)) == name, name
        assert player_shop._seller(_seller_window(name, -1)) is None, name
        assert player_shop._seller(_seller_window(name, 1)) is None, name
    assert player_shop._seller(_seller_window("Kee Rer")) is None


@pytest.mark.parametrize("name", ["Vl", "Ell", "Al9"])
def test_a_seller_with_capital_i_cannot_decide_is_read_as_the_font_reads_it(name):
    """A capital followed only by l's could be "Vl" or "VI": `with_capital_i` cannot choose. The seller is read as the font
    reads it, with l, so the shop is recorded. A name it can decide still gets its capital I."""
    assert player_shop._seller(_seller_window(name)) == name
    assert player_shop._seller(_seller_window("VlP")) == "VIP"


def test_the_same_undecidable_seller_drawn_twice_reads_the_same():
    """The reading is fixed by the pixels, so the same name gives the same seller each time, and the Market Analyzer, which
    compares sellers exactly, keeps one shop for it."""
    first, second = player_shop._seller(_seller_window("Vl")), player_shop._seller(_seller_window("Vl"))
    assert first is not None and first == second


def test_a_title_or_row_name_with_capital_i_cannot_decide_stays_unread():
    """Only the seller is read with l; a title stays unread. (A row's name is decided by the item table instead:
    `tests/test_player_shop_capital_i.py`.)"""
    ink = font().draw("Vl", width=40, start=2)
    assert player_shop._only(ink, ~ink) is None


def test_a_seller_reaching_either_end_of_its_box_is_not_read():
    """Criterion 7. A centred name whose ink is in the box's first or last two columns could go on past it: not read, but for one of 12 letters
    (below). One whose ink stops at column 2 or 82 is."""
    width = player_shop.SELLER[2]
    reach = {}  # (first ink, last ink) of a centred name: the name
    for advance in range(76, 86):  # 85 and less, so the name starts inside the box
        for name in _names(advance):
            if len(name) == player_shop.LONGEST_NAME:
                continue
            ink = font().draw(name, width=width + 20, start=(width - advance) // 2)
            filled = np.flatnonzero(ink.any(axis=0))
            reach.setdefault((int(filled[0]), int(filled[-1])), name)
    for wanted, read in ((lambda f, l: f == 1, False), (lambda f, l: l == 83, False),
                         (lambda f, l: f == 2 and l <= 82, True), (lambda f, l: l == 82 and f >= 2, True)):
        names = [name for (f, l), name in reach.items() if wanted(f, l)]
        assert names  # found, so the test cannot pass by drawing nothing
        for name in names:
            window = np.full((400, 512, 3), 120, np.uint8)
            top, left, _ = player_shop.SELLER
            area = window[top:top + player_shop.LINE, left:left + width]
            area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
            area[font().draw(name, width=width + 20, start=(width - font().advance(name)) // 2)[:, :width]] = 255
            assert (player_shop._seller(window) == name) is read, name


def _cut_window(text, start):
    """As `_seller_window`, but for a name that begins at this column, also left of the box, and is cut off at both of its ends."""
    window = _seller_window("K")
    top, left, width = player_shop.SELLER
    area = window[top:top + player_shop.LINE, left:left + width]
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[font().draw(text, width=width + 150, start=start + 60)[:, 60:60 + width]] = 255
    return window


LONG_LETTERS = "abcdefghijklmnopqrstuvwxyzBCDEFGHJKLMNOPQRSTUVWXYZ023456789"  # no I and no 1: the font has no I


def _long_names(seed, advances, letters=player_shop.LONGEST_NAME, most=60):
    """Made-up names of this many letters, with one of these advances."""
    rng, found = random.Random(seed), []
    while len(found) < most:
        name = "".join(rng.choices(LONG_LETTERS, k=letters))
        if font().advance(name) in advances and ("l" not in name or player_shop.with_capital_i(name) == name):  # not one read with an I
            found.append(name)
    return found


def _place(name):
    """The first and the last column with ink of a centred name, also outside its box."""
    ink = np.flatnonzero(font().draw(name, width=300, start=100 + (85 - font().advance(name)) // 2).any(axis=0))
    return int(ink[0]) - 100, int(ink[-1]) - 100


def _full_names(rng, first, last, most, advances=range(84, 88), whole=True):
    """Made-up names of 12 letters with this first and last one. Whole, they end exactly in the box's last column; else they lose ink at an end."""
    found = []
    for _ in range(6000):
        name = first + "".join(rng.choices(LONG_LETTERS, k=10)) + last
        if font().advance(name) in advances:
            left, right = _place(name)
            if (left >= 0 and right == 84) if whole else (left < 0 or right > 84):
                found.append(name)
                if len(found) == most:
                    break
    return found


def _wider_twins(name):
    """The names with another first and last letter that look the same in the box, found by drawing every one that leaves the middle letters
    where they are."""
    wide = {c: font().advance(c) for c in font().glyphs if c != " "}
    middle, seen = font().advance(name[1:-1]), _box_ink(name)
    second = (85 - wide[name[0]] - middle - wide[name[-1]]) // 2 + wide[name[0]]
    return [other for a in wide for z in wide if (85 - wide[a] - middle - wide[z]) // 2 + wide[a] == second
            and (other := a + name[1:-1] + z) != name and (_box_ink(other) == seen).all()]


def _box_ink(name):
    return font().draw(name, width=205, start=60 + (85 - font().advance(name)) // 2)[:, 60:145]


def _as_read(name):
    return player_shop.with_capital_i(name) or name


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_of_twelve_letters_that_fills_its_box_is_read(font_set):
    """No name has more letters, so nothing of it is hidden. One column off its place, or with one letter fewer, it is not read."""
    with extend._reading_as(False, font_set):
        at_an_edge, full = 0, 0
        for name in _long_names(1, range(82, 86), most=150):
            to_the_end = bool(font().draw(name, width=85, start=(85 - font().advance(name)) // 2)[:, -1].any())
            full += to_the_end
            at_an_edge += font().advance(name) > 82 and not to_the_end
            assert player_shop._seller(_seller_window(name)) == name, name
            assert player_shop._seller(_cut_window(name, 1 + (85 - font().advance(name)) // 2)) is None, name
            assert player_shop._seller(_cut_window(name, -1 + (85 - font().advance(name)) // 2)) is None, name
        assert at_an_edge > 20 and full
        for name in _long_names(2, (84, 85, 86, 87), letters=11, most=40):
            assert player_shop._seller(_cut_window(name, (85 - font().advance(name)) // 2)) is None, name


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_that_ends_in_its_box_s_last_column_is_read_with_any_first_and_last_letter(font_set):
    """12 letters whose ink ends in the last column: the one of 2026-12-26 has advance 87 and begins one column left of its box. Each is read,
    but for one that a name with a wider first and last letter, cut off at both ends, looks the same as."""
    with extend._reading_as(False, font_set):
        rng, last_ones, first_ones, advances = random.Random(5), set(), set(), set()
        pairs = [(c, "") for c in LONG_LETTERS + "1"] + [("", c) for c in LONG_LETTERS + "1"]
        for first, last in pairs:
            # a first letter that keeps no empty column on its left cannot begin left of the box, so its last one keeps none on its right
            for name in _full_names(rng, first or rng.choice("BDbeh"), last or ("k" if font().glyphs[first].before == 0 else rng.choice("aeosBD")), 3):
                assert not _wider_twins(name)  # only with one of a few letters at both ends (below)
                assert player_shop._seller(_cut_window(name, (85 - font().advance(name)) // 2)) == _as_read(name), name
                first_ones.add(name[0])
                last_ones.add(name[-1])
                advances.add(font().advance(name))
        assert 87 in advances
        # the 1 and the Mac's M keep 2 or 3 empty columns on their right, so they never end there
        assert set(LONG_LETTERS + "1") - last_ones == {c for c in LONG_LETTERS + "1" if font().glyphs[c].after > 1}
        assert first_ones == set(LONG_LETTERS + "1")


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_that_a_wider_name_cut_off_at_both_ends_looks_like_is_not_read(font_set):
    """The game centres a name, so one wider letter moves it, and a cut at one end alone never passes. With one at each end, both names give
    the same picture: "d...m" is "l...n"."""
    with extend._reading_as(False, font_set):
        rng, met = random.Random(6), set()
        for first, last in product("lvd", "lnrvc"):
            for name in _full_names(rng, first, last, 12):
                twins = _wider_twins(name)
                expected = None if twins else _as_read(name)
                assert player_shop._seller(_cut_window(name, (85 - font().advance(name)) // 2)) == expected, name
                for twin in twins[:5]:
                    assert player_shop._seller(_cut_window(twin, (85 - font().advance(twin)) // 2)) is None, twin
                    met.add((name[0] + name[-1], twin[0] + twin[-1]))
        assert ("ln", "dm") in met and {pair[0][1] for pair in met} == set("lnrv")  # never c: q and d are only one column wider
        assert {pair[0][0] for pair in met} == ({"l", "v"} if font_set == "windows" else {"l"})  # the Mac's v ends with its box only behind an l


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_cover_that_reaches_in_from_an_end_of_the_box_gives_no_other_seller(font_set):
    """Of any width, also one that ends just where a letter does, and of the box's own blue too, which cannot be seen: a name that loses a letter,
    or a part of one, at one end is no longer where its centre says. Only a "q" (on the Mac a "d" too) that loses just its last column to that
    blue can still read as a "c", as anywhere in the box: the "c" is one column narrower, which half of the time leaves the name where it is."""
    with extend._reading_as(False, font_set):
        rng, (top, left, width) = random.Random(12), player_shop.SELLER
        blue = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
        whole, upper = slice(top, top + player_shop.LINE), slice(top, top + 4)
        for first, last in ("De", "Bq", "hm", "bB", "dw", "Hh", "Mk", "Dl", "ln"):
            for name in _full_names(rng, first, last, 3):
                bare = _cut_window(name, (85 - font().advance(name)) // 2)
                for wide, (rows, colour) in product(range(1, 16), ((whole, blue), (whole, 255), (whole, 50), (upper, 50), (upper, 120))):
                    if last == "q" and colour is blue and wide == 1:
                        continue
                    for columns in (slice(left, left + wide), slice(left + width - wide, left + width)):
                        window = bare.copy()
                        window[rows, columns] = colour
                        found = player_shop._seller(window)
                        assert found in (None, _as_read(name)), (name, found, wide, columns)


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_of_twelve_letters_that_loses_ink_at_an_end_is_not_read(font_set):
    """Advance 88 and more always does; 85 to 87 with some letters."""
    with extend._reading_as(False, font_set):
        rng, tried = random.Random(8), 0
        for last in LONG_LETTERS:
            for name in _full_names(rng, rng.choice(LONG_LETTERS), last, 6, range(85, 91), whole=False):
                tried += 1
                assert player_shop._seller(_cut_window(name, (85 - font().advance(name)) // 2)) is None, name
        assert tried > 200


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_with_room_for_a_letter_out_of_sight_at_each_end_is_not_read(font_set):
    """The game centres a name wider than the box too. "a", 10 letters of advance 83 and "e" are 12, and the box shows the 10 alone, away from
    its edges. With 11 letters only one more could be out of sight, and it would move the name."""
    with extend._reading_as(False, font_set):
        for name in _long_names(9, (83,), letters=10):
            assert player_shop._seller(_seller_window(name)) is None, name
            assert (_box_ink(f"a{name}e") == _box_ink(name)).all() and player_shop._seller(_cut_window(f"a{name}e", (85 - font().advance(f"a{name}e")) // 2)) is None, name
        for letters, advances in ((10, (81, 82)), (11, (82, 83)), (12, (82, 83))):
            for name in _long_names(10, advances, letters=letters, most=20):
                expected = _as_read(name) if letters == 12 or min(_place(name)[0], 84 - _place(name)[1]) >= 2 else None
                assert player_shop._seller(_seller_window(name)) == expected, name


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_that_the_game_may_have_shortened_is_not_read(font_set):
    """Whether it shortens one with "..." is not known. 9 letters and "..." are 12 signs, and could fill the box."""
    with extend._reading_as(False, font_set):
        dots = font().advance("...")
        for name in _long_names(4, range(82 - dots, 86 - dots), letters=9):
            assert player_shop._seller(_seller_window(name + "...")) is None, name
        for name in ("Grimoak..", "Grimoak...", "Tobble9.."):  # in the middle of the box
            assert player_shop._seller(_seller_window(name)) is None, name
        assert player_shop._seller(_seller_window("Grimoak")) == "Grimoak"


@pytest.mark.parametrize("font_set", ["windows", "crossover"])
def test_a_seller_wider_than_its_box_gives_no_other_name(font_set):
    """Cut off at both ends, as its centre says. (The game does centre such a name: the one of 2026-12-26 begins one column left of its box.)"""
    with extend._reading_as(False, font_set):
        for name in _long_names(3, range(86, 110), most=500):
            assert player_shop._seller(_cut_window(name, (85 - font().advance(name)) // 2)) in (None, name), name


def _seller_moved(window, right):
    """The window with the seller's name moved this many columns right, the box's blue behind it."""
    top, left, width = player_shop.SELLER
    area = window[top:top + player_shop.LINE, left:left + width]
    ink = (area == 255).all(axis=-1)
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[np.roll(ink, right, axis=1)] = 255
    return player_shop.read_window(window).seller


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-132223", "000001.png")])
def test_a_real_seller_moved_one_column_is_not_read(name, frame):
    window = _window(name, frame)
    read_ok = player_shop._seller(window) is not None  # read, but not written here
    unread = _seller_moved(window.copy(), -1) is None and _seller_moved(window.copy(), 1) is None
    assert read_ok and unread


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-123000", "000001.png"), ("capture-20261208-123008", "000001.png"),
                                         ("capture-20261208-132223", "000001.png")])
def test_the_seller_s_blue_over_part_of_the_name_does_not_give_another(name, frame):
    """Criterion 3. The box's own blue over any 1 to 30 columns of it, at every start column, cannot be seen; before, it left
    part of the name, read as a whole name. Now that is not centred, or holds a space. Each reading is compared with the
    uncovered one, so a failure prints only places."""
    window = _window(name, frame)
    seller = player_shop._seller(window)
    read_ok = seller is not None  # read, but not written here
    assert read_ok
    top, left, width = player_shop.SELLER
    blue = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    wrong = []
    for at in range(width):
        for covered in range(1, 31):
            cover = window.copy()
            part = cover[top:top + player_shop.LINE, left + at:left + min(width, at + covered)]
            part[:] = blue
            found = player_shop._seller(cover)
            if found is not None and found != seller:
                wrong.append((at, covered))
    assert wrong == []


def test_sellers_refused_by_the_centring_or_space_check_are_counted_and_logged_once_a_minute(monkeypatch, caplog):
    """A wrong letter split would show in the log rather than shops going silently unrecorded. Only the count is logged."""
    clock = [1000.0]
    monkeypatch.setattr(player_shop, "_now", lambda: clock[0])
    monkeypatch.setattr(player_shop, "_refusals", player_shop._Refusals())
    caplog.set_level("INFO", logger="leafpeek")
    off = _seller_window("Keeer", 1)
    assert player_shop._seller(off) is None
    assert player_shop._seller(_seller_window("Kee Rer")) is None
    clock[0] += 30
    assert player_shop._seller(off) is None
    assert player_shop._seller(_seller_window("Keeer")) == "Keeer"  # read: not counted
    logged = [r.getMessage() for r in caplog.records if r.name == "leafpeek"]
    assert len(logged) == 1 and "1 " in logged[0] and "Keeer" not in logged[0], logged
    clock[0] += 31
    assert player_shop._seller(off) is None
    logged = [r.getMessage() for r in caplog.records if r.name == "leafpeek"]
    assert len(logged) == 2 and "3 " in logged[1], logged  # the two not logged yet, and this one


def _unmatched_window():
    """A seller box of the box's blue with a white square in it, at rows 4-6 and columns 41-43: centred ink that is no text of
    the names font."""
    window = _seller_window("Keeer")
    top, left, width = player_shop.SELLER
    area = window[top:top + player_shop.LINE, left:left + width]
    area[:] = np.array(player_shop.SELLER_BLUE, np.uint8)[:, None]
    area[4:7, 41:44] = 255
    return window


def test_a_seller_matching_no_text_is_counted_apart(monkeypatch):
    """A name with a character the font lacks would leave its shop unrecorded; it is counted, apart from the centring and
    space refusals, so that it shows in the log."""
    clock = [1000.0]
    monkeypatch.setattr(player_shop, "_now", lambda: clock[0])
    refusals = player_shop._Refusals()
    refusals.logged = clock[0]  # a line was just written, so this count waits
    monkeypatch.setattr(player_shop, "_refusals", refusals)
    assert player_shop._seller(_unmatched_window()) is None
    assert (refusals.unmatched, refusals.centring) == (1, 0)


def test_both_counts_are_logged_in_one_line(monkeypatch, caplog):
    clock = [1000.0]
    monkeypatch.setattr(player_shop, "_now", lambda: clock[0])
    refusals = player_shop._Refusals()
    refusals.logged = clock[0]
    monkeypatch.setattr(player_shop, "_refusals", refusals)
    caplog.set_level("INFO", logger="leafpeek")
    assert player_shop._seller(_seller_window("Keeer", 1)) is None
    assert player_shop._seller(_unmatched_window()) is None
    clock[0] += 61
    player_shop._refusals.write_due()
    logged = [r.getMessage() for r in caplog.records if r.name == "leafpeek"]
    assert len(logged) == 1, logged
    assert "2 seller name(s) left unread (1 not centred" in logged[0]
    assert "1 matching no single text in the names font" in logged[0]
    assert "Keeer" not in logged[0]


def test_a_waiting_refusal_count_is_written_at_the_next_reading_a_minute_later(monkeypatch, caplog):
    """A count made within a minute of the last line is not lost when no other seller is refused: the next reading of a shop
    window a minute or more after that line writes it, even when its seller is read."""
    clock = [1000.0]
    monkeypatch.setattr(player_shop, "_now", lambda: clock[0])
    monkeypatch.setattr(player_shop, "_refusals", player_shop._Refusals())
    caplog.set_level("INFO", logger="leafpeek")
    off, read = _seller_window("Keeer", 1), _seller_window("Keeer")

    def lines():
        return [r.getMessage() for r in caplog.records if r.name == "leafpeek"]

    refused = player_shop.read_window(off).seller is None
    assert refused and len(lines()) == 1
    clock[0] = 1030.0
    refused = player_shop.read_window(off).seller is None
    assert refused and len(lines()) == 1
    clock[0] = 1050.0
    seen = player_shop.read_window(read).seller == "Keeer"
    assert seen and len(lines()) == 1
    clock[0] = 1061.0
    seen = player_shop.read_window(read).seller == "Keeer"
    second = len(lines()) == 2 and "1 " in lines()[1]
    assert seen and second
    assert not any("Keeer" in line for line in lines())
    clock[0] = 1200.0
    seen = player_shop.read_window(read).seller == "Keeer"
    assert seen and len(lines()) == 2


def test_a_title_reaching_the_end_of_its_line_is_not_read():
    window = _window(*OWN_SHOP)
    top, left, width = player_shop.TITLE
    window[top + 3, left + width - 1] = 0  # a dot of ink in the line's last column
    unread = player_shop.read_window(window).title is None  # compared, so a failure does not print the title
    assert unread


def _title_moved(window, right):
    """The window with the title moved this many columns right on its white, and whatever passes the line's end cut off, as the
    box's white goes on past the line read."""
    top, left, width = player_shop.TITLE
    area = window[top:top + player_shop.LINE, left:left + width]
    ink = (area == 0).all(axis=-1)
    moved = np.zeros_like(ink)
    moved[:, right:] = ink[:, :width - right]
    area[:] = 255
    area[moved] = 0
    return player_shop.read_window(window).title


# the captures whose titles have spaces
@pytest.mark.parametrize("name", ["capture-20261208-123000", "capture-20261208-123008", "capture-20261208-132223"])
def test_a_title_cut_off_at_a_word_space_is_not_read(name):
    """The title's white box goes on past the line read, so a long title whose word space falls at the line's end showed only
    its first words, and those were read as the whole title. Now ink anywhere in the line's last TITLE_END columns (wider than
    any word space) leaves it unread. A real title moved at all no longer begins where the game puts it, so it is not read
    either: one column right is enough. Titles that stop just short of the last columns are drawn (see below)."""
    window = _window(name)
    read_ok = player_shop.read_window(window).title is not None  # read, but not written here
    assert read_ok
    _, _, width = player_shop.TITLE
    filled = np.flatnonzero((window[player_shop.TITLE[0]:][:player_shop.LINE, player_shop.TITLE[1]:][:, :width] == 0)
                            .all(axis=-1).any(axis=0))
    gaps = [(a + 1, b - 1) for a, b in zip(filled, filled[1:]) if b - a - 1 >= 3]  # the blank columns of each word space
    assert gaps, "the title has no word space"
    for first, last in gaps:
        for right in range(width - 1 - last, width - first):  # the line's end falls inside the space: the next word is cut off
            unread = _title_moved(window.copy(), right) is None  # compared, so a failure does not print the title
            assert unread, right
    unread = _title_moved(window.copy(), 1) is None
    assert unread


def _title_window(text, start=None):
    """A grey window with this title drawn on the title line's white, its first letter's space at `start` (by default
    `TITLE_PEN`, where the game puts it), and whatever passes the line's end cut off."""
    window = np.full((400, 512, 3), 120, np.uint8)
    top, left, width = player_shop.TITLE
    area = window[top:top + player_shop.LINE, left:left + width]
    area[:] = 255
    area[font().draw(text, width=width + 400, start=player_shop.TITLE_PEN if start is None else start)[:, :width]] = 0
    return window


def test_a_title_is_read_only_where_the_game_starts_it():
    """Criterion 6. Every title in the owner's captures and recordings has its first letter's space at line column 2."""
    pen = player_shop.TITLE_PEN
    assert player_shop._title(_title_window("Sale 1 Day")) == "Sale 1 Day"
    assert player_shop._title(_title_window("Sale 1 Day", pen - 1)) is None
    assert player_shop._title(_title_window("Sale 1 Day", pen + 1)) is None


def _title_ending(suffix, wanted):
    """Titles drawn from `TITLE_PEN`, a word of narrow letters of varying length, then `suffix` (a space and a word), so that
    the line's last column falls on each blank column of the suffix's space; and one whose last ink is in column `wanted`
    (just before the last TITLE_END columns). Returns ({blank offset: text}, text or None)."""
    width = player_shop.TITLE[2]
    cut, short = {}, None
    for eyes in range(0, 12):
        for ees in range(0, 90):
            text = "Sale " + "e" * ees + "i" * eyes + suffix
            ink = font().draw(text, width=width + 400, start=player_shop.TITLE_PEN)
            filled = np.flatnonzero(ink.any(axis=0))
            gaps = [(a + 1, b - 1) for a, b in zip(filled, filled[1:]) if b - a - 1 >= 3]
            first, last = gaps[-1]  # the suffix's space
            if first <= width - 1 <= last:
                cut.setdefault(width - 1 - first, text)
            if filled[-1] == wanted:
                short = short or text
    return cut, short


@pytest.mark.parametrize("suffix, blank", [(" Day", 5), ("1 Day", 7)], ids=["a normal space", "the space after a 1"])
def test_a_drawn_title_cut_off_at_a_word_space_is_not_read(suffix, blank):
    """Criterion 7: the end rule still holds with the start fixed. A normal word space leaves 5 blank columns between letters,
    the one after a "1" 7 (the widest). With the line's end on each of them, the title is not read; a title whose ink stops
    just before the last TITLE_END columns is."""
    width = player_shop.TITLE[2]
    cut, short = _title_ending(suffix, width - 1 - player_shop.TITLE_END)
    assert sorted(cut) == list(range(blank)), sorted(cut)  # every place was found, so the test cannot pass by finding none
    for offset, text in cut.items():
        assert player_shop._title(_title_window(text)) is None, offset
    assert short is not None
    assert player_shop._title(_title_window(short)) == short


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-123000", "000001.png"), ("capture-20261208-123008", "000001.png"),
                                         ("capture-20261208-132223", "000001.png")])
def test_white_over_a_title_s_first_words_does_not_give_the_rest(name, frame):
    """Criterion 4. White, the title's own background, over the line's first 1 to 199 columns cannot be seen; before, the
    rest of the title was read as the whole title. Now it does not begin where the game puts it."""
    window = _window(name, frame)
    title = player_shop._title(window)
    read_ok = title is not None  # read, but not written here
    assert read_ok
    top, left, _ = player_shop.TITLE
    wrong = []
    for covered in range(1, 200):
        cover = window.copy()
        cover[top:top + player_shop.LINE, left:left + covered] = 255
        found = player_shop._title(cover)
        if found is not None and found != title:  # compared, so a failure prints only the widths
            wrong.append(covered)
    assert wrong == []
