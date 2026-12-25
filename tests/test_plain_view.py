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


# The blue rows of the game's dialog ("How many are you willing to sell?"), from above, each with how many rows have it: measured on `sweatbottom-shop`
DIALOG = (((145, 88, 31), 1), ((161, 104, 47), 1), ((191, 149, 107), 1), ((176, 119, 62), 1), ((183, 126, 69), 1), ((188, 131, 74), 26), ((187, 136, 68), 32), ((204, 170, 119), 1), ((187, 136, 68), 1), ((153, 85, 17), 1))


def a_dialog(which):
    """Drawn as the game does, as large, but without the field for a number, as one that only says or asks something. Its blue is one of the colours of the chosen slot's frame."""
    blue = np.repeat([colour for colour, _ in DIALOG], [rows for _, rows in DIALOG], axis=0)
    pixels = np.full((112, 260, 3), 221, np.uint8)
    cv2.rectangle(pixels, (0, 0), (259, 111), (255, 255, 255), 1)
    cv2.rectangle(pixels, (1, 1), (258, 110), (154, 120, 89), 1)
    pixels[6:8 + len(blue), 5:255] = 255
    pixels[7:7 + len(blue), 6:254] = blue[:, None]
    text(pixels, LETTERS[which][0], 18, 22, (255, 255, 255))
    text(pixels, "asks you:", 120, 22, (255, 255, 255))
    text(pixels, LETTERS[which][5], 210, 50, (255, 255, 255))
    return pixels


FRAME = (221, 170, 119), (204, 136, 68), (136, 51, 0)  # of the chosen slot, from the upper left to the lower right: light, blue, dark
BLACK, WHITE, DARK = (0, 0, 0), (255, 255, 255), (30, 30, 30)
OVER = {
    "a player's shop": a_players_shop, "a trade": a_trade, "a chat": full_of_names(WHITE, BLACK, border=(109, 84, 54)), "a dark chat": full_of_names(DARK, WHITE),
    "names on the gap's colour": full_of_names(slots.FRAME, BLACK), "names on a slot's colour": full_of_names(slots.EMPTY, BLACK), "names on a row's colour": full_of_names(shop.PLAIN, BLACK),
    "names on a sold row's colour": full_of_names(player_shop.SOLD[1], player_shop.SOLD[0]), "names on the bar's colour": full_of_names(v.BEHIND[5], WHITE),
    "a dark plate": plate(DARK, WHITE, 14), "a plate of the gap's colour": plate(slots.FRAME, BLACK, 13), "a plate of a slot's colour": plate(slots.EMPTY, BLACK, 13),
    "a plate of a row's colour": plate(shop.PLAIN, BLACK, 17), "a white plate": plate(WHITE, BLACK, 13),
    "a dialog": a_dialog, "names on the chosen slot's blue": full_of_names(FRAME[1], WHITE), "names on a chosen row's colour": full_of_names(shop.SELECTED[0], WHITE),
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


def choose(pixels, x, y):
    """The chosen slot's frame round the slot at this place, as the game draws it: three lines on each side, and a badge over the upper left corner."""
    light, blue, dark = FRAME
    for out, first, last in ((2, light, dark), (1, blue, blue), (0, dark, light)):
        start, end = -out, slots.SIZE - 1 + out
        pixels[y + end, x + start:x + end + 1] = pixels[y + start:y + end + 1, x + end] = last
        pixels[y + start, x + start:x + end + 1] = pixels[y + start:y + end + 1, x + start] = first
    pixels[y:y + 7, x:x + 7] = FRAME[1]


@systems
@sizes
def test_the_chosen_slot_and_those_beside_it_are_shown(system, size):
    """Its blue frame lies over the gap round it, and over a line of the gap of the slots above and below."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    choose(pixels, x, y)
    assert len(seen(pixels, "inventory", place, system, size)[0]) == PIECES["inventory"]


@systems
def test_the_chosen_slot_is_shown_when_the_mouse_points_at_the_slot_below(system):
    """Whose yellow frame lies over the lowest line of the blue one. At normal size a browser mixes the yellow into the blue line, and the slot is covered."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    choose(pixels, x, y)
    pixels[y + slots.SIZE + 1, x - 1:x + slots.SIZE + 1] = (0, 204, 255)
    assert (x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2) in seen(pixels, "inventory", place, system)[0]


@pytest.mark.parametrize("part", [np.s_[-2, 0:32], np.s_[0:32, -2], np.s_[31, 0:32], np.s_[0:32, 31], np.s_[0, 0:32], np.s_[0:32, 0], np.s_[0:32, 33]], ids=["light above", "light left", "light below", "light right", "dark above", "dark left", "dark right"])
def test_a_chosen_slot_needs_the_light_and_the_dark_line_of_its_frame(part):
    """Each of them, with the blue line whole: blue alone can be the ground of a dialog."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    choose(pixels, x, y)
    pixels[tuple(slice(at + one.start, at + one.stop) if isinstance(one, slice) else at + one for at, one in zip((y, x), part))] = FRAME[1]
    assert (x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2) not in seen(pixels, "inventory", place)[0]


@systems
@sizes
def test_no_pixel_of_a_dialog_is_shown_whose_blue_is_that_of_the_chosen_slot_s_frame(system, size):
    """The fault that a review found: the line round a slot was blue all round, since the slot's whole place lay in the dialog, so it was shown with the name in it."""
    pixels, place, (left, top, width, height) = panel("inventory")
    window, rng = a_dialog(0), np.random.default_rng(5)
    down, across = window.shape[:2]
    for _ in range(60):
        x, y = int(rng.integers(left - 100, left + 60)), int(rng.integers(top + 20, top + height - 60))
        shown, _ = seen(laid(pixels, window, x, y), "inventory", place, system, size)
        assert not [part for part in shown if x < part[0] + part[2] and part[0] < x + across and y < part[1] + part[3] and part[1] < y + down], (x, y)


def test_no_single_line_of_a_window_is_shown_that_looks_like_the_scroll_track():
    """A window with a ground of nearly the track's grey lies over its right half, and in two lines a white letter stands just where the track is lighter."""
    pixels, place, _ = panel("player_shop")
    window = full_of_names(v.BOX_CORNER[1], WHITE)(0)
    x, y = place.x + 219, place.y + 150
    shown, _ = seen(laid(pixels, window, x, y), "player_shop", place, "windows", "normal")
    assert shown and not [part for part in shown if part[0] + part[2] > x and part[1] + part[3] > y and part[1] < y + window.shape[0]]


@pytest.mark.parametrize("name, box", [("inventory", (16, 261, 145, 16)), ("shop", (358, 63, 92, 16))])
def test_the_box_with_the_mesos_is_covered_when_something_else_stands_in_it(name, box):
    """Its border is whole and its number reads, and a name stands beside that, in any colour."""
    pixels, place, _ = panel(name)
    x, y, width, height = box
    its = place.x + x, place.y + y, width, height
    assert its in seen(pixels, name, place)[0]
    for ink in (BLACK, (200, 60, 40), (190, 190, 190)):
        changed = pixels.copy()
        inside = changed[its[1] + 1:its[1] + height - 1, its[0] + 1:its[0] + width - 1]
        text(inside, "Zed", 3 if name == "inventory" else 60, 2, ink)
        assert its not in seen(changed, name, place)[0], ink


def test_the_level_is_covered_when_something_else_stands_beside_it():
    """Its two tiles read, and a letter stands on the bar right of them, too dark to be taken for a third tile."""
    pixels, place, _ = panel("status_bar")
    level = status_bar.StatusBar.areas["level"]
    its = place.x + level.x, place.y + level.y, level.width, level.height
    assert its in seen(pixels, "status_bar", place)[0]
    text(pixels[its[1]:its[1] + its[3], its[0]:its[0] + its[2]], "Z", 25, 1, (80, 80, 80))
    whole = seen(pixels, "status_bar", place)[1]
    assert status_bar.Level().read(whole[its[1]:its[1] + its[3], its[0]:its[0] + its[2]])["level"].value is not None
    assert its not in seen(pixels, "status_bar", place)[0]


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
