"""Shops other players run (`leafpeek.builtin.player_shop`). The captures show other players' names and stay in the owner's data
folder, so these tests read them only where they are, and never write a seller's name or a shop's title here."""

from dataclasses import asdict

import cv2
import numpy as np
import pytest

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


# (name, count, per_bundle, price, sold) for each row, None for one that cannot be read for certain
ROWS = {
    "capture-20261208-123000": [("Black Sunglasses", 1, 1, 649999, False), ("White Label Ring", 1, 1, 3599999, False),
                                ("Heart Sunglasses", 1, 1, 349999, False), ("Frameless Glasses", 1, 1, 3249999, False),
                                ("Orange Mushroom Balloon", 1, 1, 149999, False), ("Bunny Earmuffs", 1, 1, 349999, False)],
    "capture-20261208-123008": [("Moon Rock", 18, 1, 33333, False), ("Black Crystal", 22, 1, 9999, False), ("Diamond", 74, 1, 3999, False),
                                ("Drake's Blood", 21, 1, 2999, False), ("Dragon Skin", 200, 1, 999, False),
                                ("Shoes Speed Scroll: Chaos", 32, 1, 75000, False)],
    # "One-Handed Blunt Weap..." and "Overall Armor DEF Scroll:..." could each be several scrolls
    "capture-20261208-123013": [("Fairy Wand", 1, 1, 79999, False), None, ("Hat Accuracy Scroll: Intermediate", 0, 1, 54999, True),
                                ("Topwear HP Scroll: Intermediate", 0, 1, 19999, True), None,
                                ("Pet Equip Jump Scroll: Intermediate", 0, 1, 49999, True)],
    # "Overall Armor STR Scroll:..." could be several scrolls
    "capture-20261208-123018": [("Spear Attack Scroll: Greater", 1, 1, 29999, False), ("Polearm Attack Scroll: Greater", 1, 1, 49999, False),
                                ("Shoes Speed Scroll: Chaos", 0, 1, 54999, True), ("Shield Accuracy Scroll: Chaos", 1, 1, 9999, False),
                                ("Topwear DEF Scroll: Chaos", 2, 1, 4999, False), None],
}


@pytest.mark.parametrize("name", ROWS)
def test_the_rows_of_the_owner_s_captures(name):
    shop = read(name)
    assert [None if r is None else (r.name, r.count, r.per_bundle, r.price, r.sold) for r in shop.rows] == ROWS[name]
    assert shop.seller  # read, but not written here
    for row in shop.rows:
        if row is not None:
            assert row.id is None or items.by_id(row.id).name == row.name


def test_titles_are_read_where_the_font_has_their_letters():
    assert read("capture-20261208-123000").title and read("capture-20261208-123008").title
    unread = read("capture-20261208-123013").title is None  # not every letter is matched (a failure does not print it)
    assert unread


def test_the_market_analyzer_takes_the_reading_as_it_is():
    shop = read("capture-20261208-123008")
    rows = rows_of(asdict(shop))
    assert [(r.name, r.count, r.price) for r in rows][:2] == [("Moon Rock", 18, 33333), ("Black Crystal", 22, 9999)]


def test_a_covered_row_is_not_read():
    pixels = capture("capture-20261208-123008").copy()
    pixels[152 + 161 + 40:152 + 161 + 46, 422 + 60:422 + 90] = (40, 200, 40)  # something over the second row's name
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert shop.rows[1] is None and shop.rows[0] is not None and shop.rows[2] is not None


def test_the_player_s_own_shop_is_read_like_any_other():
    """It has the same window (m0-p2-1366-sharp-2026-12-03 is captured at full pixel size); the Market Analyzer marks it as
    the player's by the seller's name, which here is the character's name in the status bar."""
    path = data.recording_path("m0-p2-1366-sharp-2026-12-03") / "frames/000001.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    found = analyse(cv2.imread(str(path)), [player_shop.EXTENSION, status_bar.EXTENSION])
    shop = found["player_shop"].value
    assert shop is not None and len(shop.rows) == 6 and None not in shop.rows
    same = bool(shop.seller) and shop.seller == found["character_name"].value  # compared, so a failure does not print them
    assert same


def test_the_window_stays_found_with_the_button_to_buy_lit():
    """The pointer lights "BUY ITEM" (capture-20261208-132232); a window lost for 2 seconds would split the Market Analyzer's visit."""
    shop = read("capture-20261208-132232")
    assert shop is not None and shop.seller and len(shop.rows) == 6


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
    assert (shop.first_row_visible, shop.last_row_visible, shop.scroll_position) == (first, last, position)
    assert type(shop.first_row_visible) is bool and type(shop.last_row_visible) is bool and type(shop.scroll_position) is int


@pytest.mark.parametrize("down", range(0, 211 - 28 + 1, 30))
def test_the_scroll_bar_under_the_pointer_is_not_read(down):
    pixels = capture("capture-20261208-123008").copy()
    place = (slice(152 + 117, 152 + 145), slice(422 + 127, 422 + 150))  # beside the buttons in -123018
    pointer, without = capture("capture-20261208-123018")[place], pixels[place]
    under = _track(pixels)[down:down + 28, 0:23]
    mask = (pointer != without).any(axis=-1)  # only what differs from -123008 there: the pointer, not its background
    under[mask] = pointer[mask]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible, shop.scroll_position) == (None, None, None)


def test_a_thumb_between_the_ends_shows_neither_end():
    pixels = capture("capture-20261208-123008").copy()
    track = _track(pixels)
    empty, thumb = player_shop._bar()
    track[:] = empty
    track[93:93 + len(thumb)] = thumb
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible, shop.scroll_position) == (False, False, 93)


def test_a_bar_with_no_thumb_is_not_read():
    """A list of six rows or fewer has not been captured; if its bar has no thumb, nothing is known from it."""
    pixels = capture("capture-20261208-123008").copy()
    _track(pixels)[:] = player_shop._bar()[0]
    shop = analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    assert (shop.first_row_visible, shop.last_row_visible, shop.scroll_position) == (None, None, None)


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

def _bar_window(*thumbs):
    """A grey window, the size the reader is given, with the empty track and a thumb at each position given."""
    window = np.full((400, 512, 3), 120, np.uint8)
    left, top, width, height = player_shop.TRACK
    empty, thumb = player_shop._bar()
    track = window[top:top + height, left:left + width]
    track[:] = empty
    for at in thumbs:
        track[at:at + len(thumb)] = thumb
    return window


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


@pytest.mark.parametrize("frame, at", [("000305.png", 93), ("000304.png", 186)])
def test_a_thumb_between_the_ends_is_drawn_as_at_the_ends(frame, at):
    """Criterion 4, a guard against going backwards (it passes before the change). m0-p2-dell-2-2026-12-03: a 14-row list
    moved by clicks on its track, with the pointer over the track. Every line the pointer does not cover is the empty track
    or the thumb at one place, and no other place fits. The bar is covered, so the reading gives no position."""
    window = _window("m0-p2-dell-2-2026-12-03", frame)
    left, top, width, height = player_shop.TRACK
    assert _fitting(window[top:top + height, left:left + width]) == {at: 21}
    assert player_shop.read_window(window).scroll_position is None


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
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (False, True)
    shop = _emptied(capture("capture-20261208-123008").copy(), 4)  # the thumb at the top: the start shown as well
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (True, True)


def test_an_empty_row_with_the_scroll_bar_covered_shows_only_the_end():
    pixels = capture("capture-20261208-123000").copy()
    _track(pixels)[100:120] = (40, 200, 40)  # something over the bar
    shop = _emptied(pixels, 4)
    assert len(shop.rows) == 4 and (shop.first_row_visible, shop.last_row_visible) == (None, True)


def test_the_player_s_own_shop_scrolled_to_its_end_does_not_show_its_start():
    """m0-p2-dell-2-2026-12-03 frame 304: the owner's own shop scrolled to its end shows two rows of its list, then empty
    ones; the pointer is over the scroll bar (and two rows), so the bar is not read and the start is not known."""
    path = data.recording_path("m0-p2-dell-2-2026-12-03") / "frames/000304.png"
    if not path.exists():
        pytest.skip("needs the owner's recording of their own shop")
    shop = analyse(cv2.imread(str(path)), [player_shop.EXTENSION])["player_shop"].value
    assert len(shop.rows) == 4 and shop.rows[0] is not None and shop.rows[1] is not None
    assert (shop.first_row_visible, shop.last_row_visible) == (None, True)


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
    assert player_shop.read_window(window).seller  # read, but not written here
    _, left, width = player_shop.SELLER
    for x in range(left, left + width, 3):
        unread = _covered(window.copy(), "seller", x, kind) is None  # compared, so a failure does not print the name
        assert unread, (kind, x)


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-123008", "000001.png"), ("capture-20261208-132223", "000001.png")])
@pytest.mark.parametrize("kind", ["block", "strip", "pointer"])
def test_a_title_with_anything_over_it_is_not_read(name, frame, kind):
    window = _window(name, frame)
    title = player_shop.read_window(window).title
    assert title  # read, but not written here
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


@pytest.mark.parametrize("name, frame", [OWN_SHOP, ("capture-20261208-132223", "000001.png")])
def test_a_seller_reaching_either_end_of_its_box_is_not_read(name, frame):
    """The name is centred: ink in the box's first or last two columns could be a name that goes on past it."""
    window = _window(name, frame)
    seller = player_shop.read_window(window).seller
    _, left, width = player_shop.SELLER
    ink = (window[player_shop.SELLER[0]:player_shop.SELLER[0] + player_shop.LINE, left:left + width] == 255).all(axis=-1).any(axis=0)
    first, last = int(np.argmax(ink)), width - 1 - int(np.argmax(ink[::-1]))
    # Each compared first, so a failure does not print the name
    same_short_of_end = _seller_moved(window.copy(), width - 3 - last) == seller  # two columns short of the end: the same
    unread_at_end = _seller_moved(window.copy(), width - 2 - last) is None
    same_short_of_start = _seller_moved(window.copy(), 2 - first) == seller
    unread_at_start = _seller_moved(window.copy(), 1 - first) is None
    assert same_short_of_end and unread_at_end and same_short_of_start and unread_at_start, (
        same_short_of_end, unread_at_end, same_short_of_start, unread_at_start)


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
    any word space) leaves it unread; a title that stops just short of them is read the same."""
    window = _window(name)
    title = player_shop.read_window(window).title
    assert title  # read, but not written here
    _, _, width = player_shop.TITLE
    filled = np.flatnonzero((window[player_shop.TITLE[0]:][:player_shop.LINE, player_shop.TITLE[1]:][:, :width] == 0)
                            .all(axis=-1).any(axis=0))
    gaps = [(a + 1, b - 1) for a, b in zip(filled, filled[1:]) if b - a - 1 >= 3]  # the blank columns of each word space
    assert gaps, "the title has no word space"
    for first, last in gaps:
        for right in range(width - 1 - last, width - first):  # the line's end falls inside the space: the next word is cut off
            unread = _title_moved(window.copy(), right) is None  # compared, so a failure does not print the title
            assert unread, right
    same = _title_moved(window.copy(), width - 1 - player_shop.TITLE_END - filled[-1]) == title  # just short of the last columns
    assert same


def test_the_widest_word_space_cut_off_at_the_title_s_end_is_not_read():
    """A space after a "1" leaves 7 empty columns, the widest the font has: a drawn title cut off there is not read either."""
    window = _window(*OWN_SHOP)
    top, left, width = player_shop.TITLE
    ink = font().draw("Sale 1 Day", width=width)
    filled = np.flatnonzero(ink.any(axis=0))
    gaps = [(a + 1, b - 1) for a, b in zip(filled, filled[1:]) if b - a - 1 >= 3]
    assert max(b - a + 1 for a, b in gaps) == 7
    area = window[top:top + player_shop.LINE, left:left + width]
    area[:] = 255
    area[ink] = 0
    assert player_shop.read_window(window).title == "Sale 1 Day"
    first, last = gaps[-1]  # the space after the "1"
    for right in range(width - 1 - last, width - first):
        assert _title_moved(window.copy(), right) is None, right
