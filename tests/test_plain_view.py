"""Which pieces of the panels are shown in a picture for somebody else (leafpeek/host/plain_view.py): all of them when nothing lies over them, and no pixel of a name when a window with names does.

Windows of many kinds with invented names are laid over each panel, at places that a fixed seed gives. Each picture is made twice, with other names: where the two differ is a name. The kinds
that no window of the game has are the hardest ones: names straight on the very colour that a proof looks for."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from chrome_like import SENDERS, halved, moved
from test_showable import EDGE, NAMES, a_shop, an_inventory, both, described, game, sent, the_games_shop, ways

from leafpeek import extend
from leafpeek.builtin import inventory, player_shop, shop, shop_rows, slots, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.extend import PanelPlace
from leafpeek.host import plain_view as v

LETTERS = (("Quarmby7", "Leafling", "Tobble", "xXMapleXx", "llil", "Zed"), ("Brimsly2", "Moonchip", "Wibbly", "oOStormOo", "tltt", "Amy"))
SEEN = 8  # a browser mixes a little of the next pixel's colour in: at most 4 of 255 beside a name
AT = (120, 90)  # where the panel's window stands in the small pictures here


def text(pixels, its, x, y, ink):
    drawn = font().draw(its)
    place = pixels[y:y + drawn.shape[0], x:x + drawn.shape[1]]
    place[drawn[:place.shape[0], :place.shape[1]]] = ink


def full_of_names(ground, ink, size=(260, 200), border=None):
    """A window of one colour with names all over it."""
    def made(which):
        pixels = np.full((size[1], size[0], 3), ground, np.uint8)
        for row, y in enumerate(range(3, size[1] - 14, 16)):
            for column, x in enumerate(range(4, size[0] - 60, 84)):
                text(pixels, LETTERS[which][(row + column) % 6], x, y, ink)
        if border is not None:
            pixels[:2] = pixels[-2:] = pixels[:, :2] = pixels[:, -2:] = border
        return pixels
    return made


def plate(ground, ink, high):
    """A name on a small plate without a border."""
    def made(which):
        pixels = np.full((high, 72, 3), ground, np.uint8)
        text(pixels, LETTERS[which][0], 3, (high - 11) // 2, ink)
        return pixels
    return made


def a_players_shop(which):
    window = a_shop()
    for x, y, width, height in NAMES:
        window[y:y + height, x:x + width] = 255
        for n, down in enumerate(range(y, y + height - 10, 14)):
            text(window, f"{LETTERS[which][n % 6]} : {LETTERS[which][-n % 6]}", x + 2, down, (0, 0, 0))
    return window


def a_trade(which):
    """Slots like the inventory's, with names between them on the gap's colour."""
    window = an_inventory()
    for n, y in enumerate(range(52, 250, 34)):
        window[y:y + 13, 46:150] = slots.FRAME
        text(window, LETTERS[which][n % 6], 48, y, (0, 0, 0))
    return window


BLACK, WHITE, DARK = (0, 0, 0), (255, 255, 255), (30, 30, 30)
OVER = {
    "a player's shop": a_players_shop, "a trade": a_trade, "a chat": full_of_names(WHITE, BLACK, border=(109, 84, 54)), "a dark chat": full_of_names(DARK, WHITE),
    "names on the gap's colour": full_of_names(slots.FRAME, BLACK), "names on a slot's colour": full_of_names(slots.EMPTY, BLACK), "names on a row's colour": full_of_names(shop.PLAIN, BLACK),
    "names on a sold row's colour": full_of_names(player_shop.SOLD[1], player_shop.SOLD[0]), "names on the bar's colour": full_of_names(v.BEHIND[5], WHITE),
    "a dark plate": plate(DARK, WHITE, 14), "a plate of the gap's colour": plate(slots.FRAME, BLACK, 13), "a plate of a slot's colour": plate(slots.EMPTY, BLACK, 13),
    "a plate of a row's colour": plate(shop.PLAIN, BLACK, 17), "a white plate": plate(WHITE, BLACK, 13),
}
# Each panel: its window, where its title or corner is in that, and the place whose pieces are of interest
PANELS = {"inventory": (an_inventory, (EDGE, EDGE), (0, 0, 206, 288)), "player_shop": (a_shop, (0, 0), (0, 125, 240, 275)), "shop": (the_games_shop, (0, 0), (0, 55, 461, 315))}


def panel(name):
    """A small picture with this panel, and its place there."""
    if name == "status_bar":
        pixels = game()[640:, 180:840]
        x, y = status_bar.expected_place((720, 1280))
        return pixels, PanelPlace(x - 180, y - 640), (60, 40, 580, 40)
    window, (left, top), (x, y, width, height) = PANELS[name][0](), *PANELS[name][1:]
    pixels = np.full((window.shape[0] + 2 * AT[1], window.shape[1] + 2 * AT[0], 3), 90, np.uint8)
    pixels[AT[1]:AT[1] + window.shape[0], AT[0]:AT[0] + window.shape[1]] = window
    return pixels, PanelPlace(AT[0] + left, AT[1] + top), (AT[0] + x, AT[1] + y, width, height)


def seen(pixels, name, place, system="windows", size="double"):
    """The pieces shown of this panel, and the picture in which LeafPeek looks, as this system's Chrome sent it."""
    whole = SENDERS[system](pixels) if size == "normal" else halved(SENDERS[system](pixels.repeat(2, 0).repeat(2, 1)))
    with extend._reading_as(True, "crossover"):
        return v.pieces(np.ascontiguousarray(whole), name, place), whole


def laid(pixels, window, x, y):
    """The window over the picture, cut at its edges."""
    pixels = pixels.copy()
    left, top = max(0, -x), max(0, -y)
    under = pixels[max(0, y):max(0, y + window.shape[0]), max(0, x):max(0, x + window.shape[1])]
    under[:] = window[top:top + under.shape[0], left:left + under.shape[1]]
    return pixels


def of_a_name(one, other, shown):
    """How many pixels of a name are in these pieces."""
    names = np.abs(one.astype(int) - other).max(axis=-1) > SEEN
    uncovered = np.zeros(names.shape, bool)
    for x, y, width, height in shown:
        uncovered[y:y + height, x:x + width] = True
    return int((names & uncovered).sum())


sizes = pytest.mark.parametrize("size", ["normal", "double"])
systems = pytest.mark.parametrize("system", SENDERS)
# How many pieces each has: the inventory its title, six tabs, 30 slots, the mesos, two arrows and the handle; a player's shop its coin, six rows, the gap beside each, two arrows and the track; the
# game's shop its coin, the mesos, six tabs, and on both sides six rows and the gap beside each; the status bar the badge, level, job, and three labels with their numbers
PIECES = {"inventory": 41, "player_shop": 16, "shop": 32, "status_bar": 9}


@systems
@sizes
@pytest.mark.parametrize("name", PIECES)
def test_every_piece_is_shown_when_nothing_lies_over_the_panel(name, system, size):
    pixels, place, _ = panel(name)
    assert len(seen(pixels, name, place, system, size)[0]) == PIECES[name]


@pytest.mark.parametrize("over", OVER)
@pytest.mark.parametrize("name", PIECES)
def test_no_pixel_of_a_name_is_shown_wherever_a_window_lies_over_a_panel(name, over):
    pixels, place, (left, top, width, height) = panel(name)
    whole = len(seen(pixels, name, place)[0])
    rng, fewer = np.random.default_rng([sorted(PIECES).index(name), sorted(OVER).index(over)]), 0
    windows = [OVER[over](which) for which in (0, 1)]
    down, across = windows[0].shape[:2]
    for number in range(24):
        x, y = int(rng.integers(left - across + 1, left + width)), int(rng.integers(top - down + 1, top + height))
        if number % 2 and name != "status_bar":  # in step with the slots and the rows
            pitch = (inventory.PITCH if name == "inventory" else (230, shop.PITCH))
            x, y = (at + int(rng.integers(-3, 4)) * step + int(rng.integers(-3, 4)) for at, step in zip((place.x, place.y), pitch))
        system, size = list(SENDERS)[number // 2 % 2], ("normal", "double")[number // 4 % 2]
        (one, first), (two, second) = (seen(laid(pixels, window, x, y), name, place, system, size) for window in windows)
        assert [of_a_name(first, second, shown) for shown in (one, two)] == [0, 0], (x, y, system, size)
        fewer += len(one) < whole
    assert fewer > 5  # it did lie over pieces


@ways
@pytest.mark.parametrize("at", [(480, 260), (300, 140), (420, 200)], ids=str)
def test_no_name_of_a_shop_is_left_whose_coin_and_arrow_a_description_hides(at, way):
    """The fault that the review found: a player's shop lies over the inventory, below its title, and the description of an item over the coin and the arrow by which LeafPeek finds the shop. So it
    finds the inventory alone."""
    def picture(which):
        pixels = game((an_inventory(), (420, 60)), (a_players_shop(which), at))
        return sent(described(pixels, (at[0] + 100, at[1] + 125), None, rows=120), way)

    one, other = picture(0), picture(1)
    (ours, found), (theirs, _) = both(one), both(other)
    assert (one != other).any() and any(part[2] in (34, 68) for part in found.shown)  # slots in plain view are shown
    assert of_a_name(one, other, found.shown) == 0
    assert np.abs(ours[0].astype(int) - theirs[0]).max() <= SEEN


@pytest.mark.parametrize("name", ["inventory", "player_shop", "shop"])
def test_what_the_picture_s_edge_cuts_is_not_shown_and_the_rest_is(name):
    """A window that is dragged over an edge: of the pieces that lie whole in the picture, with their borders, none is lost, and there is none of the others."""
    pixels, place, (left, top, width, height) = panel(name)
    every = set(seen(pixels, name, place)[0])
    for x, y, right, bottom in ((left + 30, 0, *pixels.shape[1::-1]), (0, top + 50, *pixels.shape[1::-1]), (0, 0, left + width - 50, pixels.shape[0]), (0, 0, pixels.shape[1], top + height - 70)):
        x, y = x // 2 * 2, y // 2 * 2
        shown = {(a + x, b + y, c, e) for a, b, c, e in seen(pixels[y:bottom, x:right], name, PanelPlace(place.x - x, place.y - y))[0]}
        assert shown != every and all(any(p <= a and q <= b and a + c <= p + u and b + e <= q + w for p, q, u, w in every) for a, b, c, e in shown)  # of a scroll bar's track, a part can stay
        inside = {(a, b, c, e) for a, b, c, e in every if a > x + 1 and b > y + 1 and a + c < right - 1 and b + e < bottom - 1}
        inside -= {(a, b, c, e) for a, b, c, e in inside if c == shop_rows.BESIDE and not any(one[0] + one[2] == a and one[1] == b for one in inside)}  # it goes with its row
        # Without a shop's coin nothing of the shop is known
        coin = {"player_shop": player_shop.COIN, "shop": shop.COIN}.get(name)
        assert inside <= shown or coin and not (x <= place.x + coin[0] < right - 20 and y <= place.y + coin[1] < bottom - 20) and not shown


def test_a_large_item_may_reach_over_a_slot_s_border_and_a_window_may_not():
    """Ten pixels in the middle of a side, as a large item's picture does. The lowest window with a name in it is higher."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    slot = x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2
    for part, kept in ((np.s_[y + 8:y + 18, x + 28:x + 33], True), (np.s_[y + 8:y + 19, x + 28:x + 33], False), (np.s_[y - 1:y + 4, x + 28:x + 33], False), (np.s_[y + 8:y + 18, x + 28:x + 33], True)):
        covered = pixels.copy()
        covered[part] = BLACK
        assert (slot in seen(covered, "inventory", place)[0]) == kept


def test_the_chosen_slot_and_those_beside_it_are_shown():
    """Its blue frame lies over the gap round it, and over a line of the gap of the slots above and below."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    for out, colour in ((2, v.CHOSEN_LIGHT[0]), (1, v.CHOSEN[0]), (0, v.CHOSEN_DARK[0])):
        cv2.rectangle(pixels, (x - out, y - out), (x + slots.SIZE - 1 + out, y + slots.SIZE - 1 + out), colour, 1)
    pixels[y + slots.SIZE + 1, x - 1:x + slots.SIZE + 1] = v.CHOSEN_DARK[0]
    assert len(seen(pixels, "inventory", place)[0]) == PIECES["inventory"]


def test_a_text_that_does_not_belong_on_the_status_bar_is_covered():
    """The character's name is written like the job, and a name could stand where a number does."""
    pixels, place, _ = panel("status_bar")
    areas = status_bar.StatusBar.areas
    for name, its in (("job", areas["job"]), ("hp", areas["hp"]), ("exp", areas["exp"])):
        changed = pixels.copy()
        part = changed[place.y + its.y:place.y + its.y + its.height, place.x + its.x + 2:place.x + its.x + its.width - 8]
        part[:] = np.array(v.BEHIND if its.height == 12 else v.BEHIND[1:], np.uint8)[:, None]
        text(part, LETTERS[0][0], 3, 0, WHITE)
        shown = seen(changed, "status_bar", place)[0]
        assert len(shown) == PIECES["status_bar"] - 1, name
        assert not any(x <= place.x + its.x + 30 < x + width and y <= place.y + its.y + 5 < y + height for x, y, width, height in shown), name
