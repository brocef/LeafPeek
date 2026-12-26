"""An item that the owner drags from the inventory over the list of a player's shop: the game draws it at half strength beside the closed hand (`pointer.DRAGGED`), over a row's
count, name and price, or over an empty slot (work item 2026-12-26-the-own-shop-an-item-dragged-over-the-list-is-never-read-wrong). What it covers is read right or not at
all, and the list keeps its length. The rows are drawn; the items are real pictures. Every seller and title here is invented."""

from __future__ import annotations

from itertools import product
from pathlib import Path

import cv2
import numpy as np
import pytest

from chrome_like import SENDERS, STARTS, through_browser
from fakes import hand, pasted
from leafpeek import extend
from leafpeek.builtin import player_shop, pointer, slots
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.tables import items
from test_player_shop_browser import SELLER, TITLE, drawn, row, short
from test_shop_row_covered import AT

CUTS = Path(__file__).parent / "fixtures" / "windows" / "own-shop"
WAYS = [None, *product(SENDERS, STARTS)]
ways = pytest.mark.parametrize("way", WAYS, ids=lambda way: "exact" if way is None else f"{way[0]}-{way[1][0]}{way[1][1]}")
EDGE = (190, 201, 206)  # the darker line down the left of an empty slot's place, and along its top
ROOM = 40  # so many pixels of the game round the drawn shop, where the hand can be too
# Eight of the kept item pictures: dark, pale and many-coloured ones, small and large
ITEMS = [picture for picture in items._kept()[1][::12]][:8]
STARS, CHARM = row("Tobi Throwing Stars", 3999999, 690, 690), row("Safety Charm", 122222, 23, 3)
FULL = [row("Moon Rock", 33333, 18), STARS, row("Blue Moon", 1111, sold=True), CHARM, row("Diamond", 7, 74), row("Dragon Skin", 999, 200)]
SCROLLS = [row("Overall Armor STR Scroll:...", 29999999, 16, tier="Greater"), row("Overall Armor DEF Scroll:...", 54, 42, tier="Chaos"), row("Overall Armor STR Scroll:...", 5999, 31, tier="Intermediate"),
           row("Overall Armor DEF Scroll:...", 54, tier="Chaos", sold=True), row("Moon Rock", 33333, 100), row("Overall Armor STR Scroll:...", 777, 25, tier="Greater")]
NAME_TOP = player_shop.NAME_TOP


def shop(rows, thumb=93):
    """A picture with this shop, its empty slots drawn as the game draws them, the own shop's button of an open one, and `ROOM` round it."""
    pixels = drawn(*rows, thumb=thumb, short=thumb is None, own=True)
    window = pixels[AT[1]:, AT[0]:]
    for number in range(len(rows), player_shop.ROWS):
        x, y = player_shop.SLOT[0], player_shop.SLOT[1] + number * player_shop.PITCH
        window[y:y + slots.SIZE, x:x + slots.SIZE] = slots.EMPTY
        window[y - 3:y + slots.SIZE, x] = window[y - 3, x:x + slots.SIZE] = EDGE
    return np.pad(pixels, ((ROOM, ROOM), (ROOM, ROOM), (0, 0)), mode="edge")


def dragged(pixels, item, form, top, left, corner=(ROOM + AT[1], ROOM + AT[0]), higher=0):
    """The picture with this item carried by a hand whose picture's top left is at (top, left) of the shop's window. `higher`: 1 where the item is a row lower."""
    pixels = pixels.copy()
    top, left = corner[0] + top, corner[1] + left
    y, x = top + pointer.DRAGGED[0] + higher, left + pointer.DRAGGED[1]
    its = np.s_[max(0, y):max(0, y + slots.SIZE), max(0, x):max(0, x + slots.SIZE)]
    under = pixels[its]
    item = item[max(0, -y):, max(0, -x):][:under.shape[0], :under.shape[1]]
    solid = (item != slots.EMPTY).any(-1)
    under[solid] = ((under[solid].astype(int) + item[solid]) // 2).astype(np.uint8)
    return pasted(pixels, *hand(form), top, left)


def seen(pixels, way, seed=0):
    if way is None:
        return analyse(pixels, [player_shop.EXTENSION])["player_shop"].value
    system, start = way
    return analyse(through_browser(pixels, *start, seed=seed, noise=1.0, system=system), [player_shop.EXTENSION], browser=True, font_set=extend.font_set())["player_shop"].value


def sweep(rows, places, way, carried=ITEMS, thumb=93):
    """Reads the shop with the hand at each of these places, one carried item and one closed hand after the other: (what was read wrong, how many rows read)."""
    clean, wrong, right = shop(rows, thumb), [], 0
    true = [short(one) for one in seen(clean, None).rows]
    assert len(true) == len(rows) and None not in true
    for number, (top, left) in enumerate(places):
        what = number % len(carried), pointer.CARRIES[number % 2], top, left
        found = seen(dragged(clean, carried[what[0]], *what[1:], higher=number // 2 % 2), way, number)
        if found is None:  # the item or the hand lies over the coin by which the window is found
            assert 90 < top < 170 and 75 < left < 150, what
            continue
        got = [short(one) for one in found.rows]
        wrong += [(what, n, one, other) for n, (one, other) in enumerate(zip(got, true)) if one not in (None, other)]
        wrong += [(what, "rows", len(got), len(true))] if len(got) != len(true) else []
        wrong += [(what, name) for name, real in (("title", TITLE), ("seller", SELLER)) if getattr(found, name) not in (None, real)]
        right += sum(one is not None for one in got)
    return wrong, right


def some(places, way, exact, browser):
    """Every so many of the places: a browser's picture takes far longer."""
    return list(places)[(0 if way is None else WAYS.index(way)) % 7::exact if way is None else browser]


@ways
@pytest.mark.parametrize("rows", [FULL, SCROLLS], ids=["items", "scrolls"])
def test_a_count_under_a_dragged_item_is_never_read_short(rows, way):
    """The carried item over the counts of every row in turn."""
    places = [(player_shop.SLOT[1] + slots.DIGITS_TOP + down + player_shop.PITCH * (n % 6), left)
              for n, (down, left) in enumerate(product(range(-24, 14, 3), range(-18, 32, 3)))]
    wrong, right = sweep(rows, some(places, way, 1, 7), way)
    assert not wrong, (len(wrong), wrong[:6])
    assert right > 3 * len(some(places, way, 1, 7))


# As a sweep found them before the dragged item's place counted as covered: the hand's form, the item's number among the kept pictures, the hand's place, and the noise's number
FOUND = [(None, "closed-thumb-out", 82, 304, 6, 0, FULL), (None, "closed", 94, 339, 17, 0, FULL), (None, "closed", 95, 383, 12, 0, FULL), (("windows", (0, 0)), "closed", 98, 304, 12, 444, FULL),
         (("mac", (1, 0)), "closed", 38, 327, 14, 73, SCROLLS), (("windows", (1, 0)), "closed-thumb-out", 20, 346, 2, 33, SCROLLS)]


@pytest.mark.parametrize("way, form, item, top, left, seed, rows", FOUND)
def test_the_counts_that_the_sweep_found_read_short(way, form, item, top, left, seed, rows):
    pixels = shop(rows)
    for higher in (0, 1):
        found = seen(dragged(pixels, items._kept()[1][item], form, top, left, higher=higher), way, seed)
        assert [one for one, true in zip(found.rows, rows) if one is not None and not one.sold and one.count != true[2]] == []


@ways
def test_a_count_is_never_read_short_with_the_hand_at_the_list_s_edges(way):
    """There the hand is outside the reader's area, wholly or but for a few pixels, and the item is not."""
    end = player_shop.SLOT[1] + 5 * player_shop.PITCH + slots.SIZE  # below the last slot
    places = [*product(range(end - 9, end + 9, 2), range(-24, 40, 5)), *product(range(150, 400, 9), (-26, -22, -18)), *product(range(124, 160, 4), range(-20, 36, 8)), *product(range(150, 400, 25), (170, 196))]
    wrong, right = sweep(FULL, some(places, way, 1, 9), way)
    assert not wrong, (len(wrong), wrong[:6])
    assert right


@ways
@pytest.mark.parametrize("rows", [FULL, SCROLLS], ids=["items", "scrolls"])
def test_a_name_and_a_price_under_a_dragged_item_are_read_right_or_not(rows, way):
    places = [(NAME_TOP + down + player_shop.PITCH * (n % 6), left) for n, (down, left) in enumerate(product(range(-24, 24, 6), range(40, 215, 7)))]
    wrong, right = sweep(rows, some(places, way, 1, 11), way)
    assert not wrong, (len(wrong), wrong[:6])
    assert right


@ways
def test_a_scroll_dragged_over_a_scroll_of_another_tier_never_changes_it(way):
    carried = []
    for path in sorted(items.TIER_ICONS.glob("*.png")):
        picture = np.full((32, 32, 3), slots.EMPTY, np.uint8)
        picture[items.FINGERPRINT] = cv2.imread(str(path))
        carried.append(picture)
    places = [(player_shop.SLOT[1] - pointer.DRAGGED[0] + down + player_shop.PITCH * (n % 6), player_shop.SLOT[0] - pointer.DRAGGED[1] + across)
              for n, (down, across) in enumerate(product(range(-3, 4), range(-3, 4)))]
    wrong, _ = sweep(SCROLLS, some(places, way, 1, 5), way, carried)
    assert not wrong, (len(wrong), wrong[:6])


@ways
@pytest.mark.parametrize("many", [0, 3, 5])
def test_an_empty_slot_under_a_dragged_item_is_no_row(many, way):
    """Over the place of its picture, over its text and over both, in every empty slot, down to the last, where the hand is below the reader's area."""
    first = player_shop.SLOT[1] + many * player_shop.PITCH
    places = [*product(range(first - 30, 398, 5), range(-24, 60, 7)), *product(range(first - 30, 398, 13), range(60, 215, 14))]
    wrong, right = sweep(FULL[:many], some(places, way, 2, 23), way, thumb=None)
    assert not wrong, (len(wrong), wrong[:6])
    assert right or not many


def test_no_price_has_so_wide_a_gap_as_an_empty_slot_must_show():
    """Within the columns where even the shortest price has letters."""
    rng = np.random.default_rng(5)
    prices = [(1, 1), (1, 1111111), (111, 11111)] + [(int(rng.integers(1, 1000)), int(rng.integers(1, 10 ** int(rng.integers(1, 11))))) for _ in range(300)]
    for bundle, price in prices:
        inked = np.flatnonzero(font().draw(f"{bundle} for {price:,} mesos", width=300, start=player_shop.ROW_PEN).any(0))
        assert max(np.diff(inked)) - 1 <= player_shop.TEXT_GAP and inked[0] <= player_shop.ROW_PEN + 3, (bundle, price)
        assert inked[-1] >= player_shop.PRICE_LEAST, (bundle, price)


# The owner's own pictures on Windows, cut to the list: (the item's row is None where it may be left unread)
KUMBI, SPEAR, STR = ("Kumbi Throwing Stars", 1, 1, 619999, False), ("Spear Attack Scroll: Greater", 1, 1, 21999, False), ("Overall Armor STR Scroll: Greater", 7, 1, 28499, False)
BAZLUD, EMERALD, MISSEL = ("Bazlud", 1, 1, 99999, False), ("Emerald Earrings", 1, 1, 24999, False), ("Steel Missel", 1, 1, 14999, False)
AVARICE, TITAN, SCIMITAR = ("Blood Avarice", 1, 1, 19999, False), ("Titan", 1, 1, 11999, False), ("Scimitar", 1, 1, 8999, False)
SECOND, PANTS = ("Bazlud", 1, 1, 24999, False), ("Brown Legolia Pants", 1, 1, 5999, False)
REAL = {388: [KUMBI, SPEAR], 537: [KUMBI, SPEAR, STR], 578: [KUMBI, SPEAR, STR, BAZLUD], 579: [KUMBI, SPEAR, STR, BAZLUD], 627: [KUMBI, SPEAR, STR, BAZLUD, EMERALD],
        656: [KUMBI, SPEAR, STR, BAZLUD, EMERALD, MISSEL], 685: [AVARICE], 753: [AVARICE, TITAN, SCIMITAR], 754: [AVARICE, TITAN, SCIMITAR], 790: [AVARICE, TITAN, SCIMITAR, SECOND],
        792: [AVARICE, TITAN, SCIMITAR, SECOND], 833: [AVARICE, TITAN, SCIMITAR, SECOND, PANTS]}


def of_cut(number, way):
    """The cut in a window of its own, as the reader is given it."""
    window = np.full((400, 512, 3), 255, np.uint8)
    window[150:400, :230] = cv2.imread(str(CUTS / f"list-with-a-dragged-item-{number}.png"))
    if way is not None:
        window = through_browser(window, *way[1], noise=1.0, system=way[0])
    with extend._reading_as(way is not None, "windows"):
        return player_shop.read_window(window)


@ways
@pytest.mark.parametrize("number", REAL)
def test_the_owner_s_pictures_of_an_item_dragged_over_the_list(number, way):
    found = of_cut(number, way)
    got = [short(one) for one in found.rows]
    assert len(got) == len(REAL[number]) and found.last_row_visible
    assert [one for one, true in zip(got, REAL[number]) if one not in (None, true)] == []
    assert sum(one is None for one in got) <= 2  # the item and the hand reach over two rows at most


@ways
def test_an_inventory_s_empty_slots_under_a_dragged_item_are_none_of_the_shop_s(way):
    """An open inventory over the list, from which the item is dragged: its empty slots have the same colour, size and darker line, and lie where the shop's pictures do. The rows
    under it are there, and are only not read."""
    pixels = shop(FULL)
    frame, across = (247, 246, 245), slots.SIZE + 4
    x, y = ROOM + AT[0] + player_shop.SLOT[0], ROOM + AT[1] + player_shop.SLOT[1] + 2 * player_shop.PITCH
    for down, right in product(range(4), range(5)):
        top, left = y + down * player_shop.PITCH, x + right * across
        pixels[top - 4:top + 36, left - 2:left + across] = frame
        pixels[top:top + 32, left:left + 32] = slots.EMPTY
        pixels[top:top + 32, left] = pixels[top, left:left + 32] = EDGE
    for number, (top, left) in enumerate(some(product(range(230, 380, 12), range(-10, 60, 10)), way, 1, 9)):
        found = seen(dragged(pixels, ITEMS[number % len(ITEMS)], pointer.CARRIES[number % 2], top, left), way, number)
        assert len(found.rows) == 6 and found.rows[2:] == (None,) * 4, (top, left)


# Another window over the list

FRAME, GREY, BLUE = (247, 246, 245), (245, 245, 245), (110, 62, 60)  # the inventory's frame, a pale grey, and a description's blue


@ways
@pytest.mark.parametrize("held", [False, True], ids=["alone", "with an item held over the row above"])
@pytest.mark.parametrize("colour", [FRAME, GREY, BLUE, player_shop.SOLD[1]], ids=["frame", "grey", "blue", "a sold row's"])
def test_a_box_over_a_row_s_text_does_not_end_the_list(colour, held, way):
    """In a browser's pictures a pale box passes for the colour behind a sold row, and the row for a sold one without a word. Its picture and count stay in sight."""
    pixels, top = shop(FULL), ROOM + AT[1] + NAME_TOP + player_shop.PITCH
    pixels[top - 6:top + 32, ROOM + AT[0] + player_shop.TEXT_X - 2:ROOM + AT[0] + player_shop.TEXT_X + player_shop.TEXT_WIDTH + 2] = colour
    if held:
        pixels = dragged(pixels, ITEMS[2], "closed", player_shop.SLOT[1] + 5, 20)
    found = seen(pixels, way)
    assert len(found.rows) == len(FULL) and found.rows[1] is None and not found.last_row_visible
    assert [short(one) for one in found.rows[2:]] == [short(one) for one in seen(shop(FULL), None).rows[2:]]


@ways
def test_a_box_with_an_empty_slot_s_colour_and_nearly_its_line_does_not_end_the_list(way):
    """The boxes behind the portraits in the shop's own header look so: their left line is 12 from the empty slot's (`NEAR_EDGE`), and they are wide enough to hide a text's beginning."""
    for number, (slot, higher) in enumerate(product(range(6), (5, 8, 11, 14, 17))):
        pixels = shop(FULL)
        top, left = ROOM + AT[1] + player_shop.SLOT[1] + slot * player_shop.PITCH - higher, ROOM + AT[0] + player_shop.SLOT[0] - 3
        pixels[top:top + 56, left:left + 54] = slots.EMPTY
        for column, colour in enumerate([(210, 220, 222), (202, 210, 212), (228, 234, 235)], left + 2):
            pixels[top:top + 56, column] = colour
        assert len(seen(pixels, way, number).rows) == len(FULL), (slot, higher)


@ways
def test_a_window_over_rows_and_an_item_held_there_lose_no_row(way):
    """A pale window over the left or the right part of some rows, and an item dragged from it."""
    clean, places = shop(FULL), some(product(range(170, 380, 14), range(-10, 150, 20)), way, 1, 9)
    for number, (top, left) in enumerate(places):
        pixels, colour = clean.copy(), (FRAME, GREY, BLUE)[number % 3]
        x, y = ROOM + AT[0] + (-20, 40, 120)[number % 3], ROOM + AT[1] + 190 + 13 * (number % 5)
        pixels[y:y + 100, x:x + 170] = colour
        found = seen(dragged(pixels, ITEMS[number % len(ITEMS)], pointer.CARRIES[number % 2], top, left), way, number)
        assert len(found.rows) == len(FULL), (number, top, left)


@ways
def test_an_empty_slot_in_sight_is_known_beside_a_hand_that_drags_nothing_and_under_a_description(way):
    """The place where the hand would draw an item touches the slot, but the slot is all in sight. Only the text is hidden, so just the older rule can tell."""
    pixels = shop(FULL[:3], None)
    pixels[ROOM + AT[1] + 150:, ROOM + AT[0] + player_shop.TEXT_X + 2:ROOM + AT[0] + 260] = BLUE
    top, left = player_shop.SLOT[1] + 3 * player_shop.PITCH + 10, player_shop.SLOT[0] + slots.SIZE + 2
    found = seen(pasted(pixels, *hand("closed"), ROOM + AT[1] + top, ROOM + AT[0] + left), way)
    assert len(found.rows) == 3


@ways
@pytest.mark.parametrize("sold", [False, True], ids=["for sale", "sold"])
def test_the_hand_s_light_pixels_never_sell_a_row_nor_put_it_up_again(sold, way):
    """In a browser's pictures some of them pass for the colour behind a sold row, and one such pixel in the name line makes the row count as sold: it is then not read."""
    rows = [row("Moon Rock", 33333, 18, sold=sold)] * 6
    places = [(NAME_TOP + down + player_shop.PITCH * (n % 6), left) for n, (down, left) in enumerate(product(range(-26, 6, 3), range(36, 205, 9)))]
    wrong, right = sweep(rows, some(places, way, 1, 9), way)
    assert not wrong, (len(wrong), wrong[:6])
    assert right
