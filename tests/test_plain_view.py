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


FRAME = (221, 170, 119), (204, 136, 68), (136, 51, 0)  # of the chosen slot, from the upper left to the lower right: light, blue, dark
# The blue rows of the game's dialog ("How many are you willing to sell?"), from above, each with how many rows have it: measured on `sweatbottom-shop`
DIALOG = (((145, 88, 31), 1), ((161, 104, 47), 1), ((191, 149, 107), 1), ((176, 119, 62), 1), ((183, 126, 69), 1), ((188, 131, 74), 26), ((187, 136, 68), 32), ((204, 170, 119), 1), ((187, 136, 68), 1), ((153, 85, 17), 1))


def a_dialog(which, ground=None):
    """Drawn as the game does, as large, but without the field for a number, as one that only says or asks something. Its blue is one of the colours of the chosen slot's frame.
    `ground`: one plain colour in its place."""
    blue = np.repeat([colour for colour, _ in DIALOG], [rows for _, rows in DIALOG], axis=0)
    pixels = np.full((112, 260, 3), 221, np.uint8)
    cv2.rectangle(pixels, (0, 0), (259, 111), (255, 255, 255), 1)
    cv2.rectangle(pixels, (1, 1), (258, 110), (154, 120, 89), 1)
    pixels[6:8 + len(blue), 5:255] = 255
    pixels[7:7 + len(blue), 6:254] = blue[:, None] if ground is None else ground
    text(pixels, LETTERS[which][0], 18, 22, (255, 255, 255))
    text(pixels, "asks you:", 120, 22, (255, 255, 255))
    text(pixels, LETTERS[which][5], 210, 50, (255, 255, 255))
    return pixels


def dead(which):
    """The game's dialog for a dead character has about this ground."""
    return a_dialog(which, (188, 128, 72))


def over_white(which):
    """So blue is an item's see-through description over something white."""
    return a_dialog(which, (132, 84, 80))


def friends(which):
    """A window with a blue bar, higher than a slot's gap and lower than a slot, and names on plain white below it, as the game's list of friends has."""
    pixels = full_of_names((255, 255, 255), (0, 0, 0))(which)
    pixels[20:47] = FRAME[1]
    text(pixels, LETTERS[which][1], 100, 28, (255, 255, 255))
    return pixels


BLACK, WHITE, DARK = (0, 0, 0), (255, 255, 255), (30, 30, 30)
OVER = {
    "a player's shop": a_players_shop, "a trade": a_trade, "a chat": full_of_names(WHITE, BLACK, border=(109, 84, 54)), "a dark chat": full_of_names(DARK, WHITE),
    "names on the gap's colour": full_of_names(slots.FRAME, BLACK), "names on a slot's colour": full_of_names(slots.EMPTY, BLACK), "names on a row's colour": full_of_names(shop.PLAIN, BLACK),
    "names on a sold row's colour": full_of_names(player_shop.SOLD[1], player_shop.SOLD[0]), "names on the bar's colour": full_of_names(v.BEHIND[5], WHITE),
    "a dark plate": plate(DARK, WHITE, 14), "a plate of the gap's colour": plate(slots.FRAME, BLACK, 13), "a plate of a slot's colour": plate(slots.EMPTY, BLACK, 13),
    "a plate of a row's colour": plate(shop.PLAIN, BLACK, 17), "a white plate": plate(WHITE, BLACK, 13),
    "a dialog": a_dialog, "a list of friends": friends, "the dialog of a dead character": dead, "a description over white": over_white, "names on the chosen slot's blue": full_of_names(FRAME[1], WHITE), "names on a chosen row's colour": full_of_names(shop.SELECTED[0], WHITE),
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


@pytest.mark.owner_data  # reads the owner's recordings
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
    """Four pixels in the middle of a side, as a large item's picture does. The letters of a name are higher."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    slot = x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2
    for part, kept in ((np.s_[y + 8:y + 12, x + 28:x + 33], True), (np.s_[y + 8:y + 13, x + 28:x + 33], False), (np.s_[y - 1:y + 3, x + 28:x + 33], False), (np.s_[y + 8:y + 12, x + 28:x + 36], True)):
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


@pytest.mark.parametrize("window", [a_dialog(0), friends(0), dead(0), over_white(0)], ids=["a dialog", "a list of friends", "the dialog of a dead character", "a description over white"])
def test_no_place_on_a_blue_window_is_a_slot(window):
    """A slot at every other place that touches the window, also where only its upper or its lower side lies on a bar."""
    base = np.full((window.shape[0] + 80, window.shape[1] + 80, 3), slots.FRAME, np.uint8)
    base[40:-40, 40:-40] = window
    base = SENDERS["windows"](base)
    down, across = window.shape[:2]
    assert not [(x - 40, y - 40) for y in range(6, down + 40) for x in range(6 + y % 2, across + 40, 2) if v._slot(v._Panel(base, x, y), 0, 0)]


def test_of_one_plain_colour_nothing_but_a_tab_is_shown_whatever_the_colour():
    """Any colour can be the ground of a window. A tab is shown by five pixels of one colour, which hold no letter."""
    for blue in range(0, 256, 17):
        for green in range(0, 256, 17):
            for red in range(0, 256, 17):
                assert not v._slot(v._Panel(np.full((42, 42, 3), (blue, green, red), np.uint8), 5, 5), 0, 0), (blue, green, red)
    colours = [(blue, green, red) for blue in range(0, 256, 51) for green in range(0, 256, 51) for red in range(0, 256, 51)]
    colours += [slots.FRAME, slots.EMPTY, *v.SLOT_LINE, *v.CHOSEN, *v.CHOSEN_LIGHT, *v.CHOSEN_DARK, shop.PLAIN, *shop.SELECTED, player_shop.SOLD[1], v.SOLD_GAP, *v.BOX_LINE, *v.TAB_COLOURS, shop.CHOSEN, shop.NOT_CHOSEN, *v.BEHIND]
    for name in PIECES:
        for colour in colours:
            its = v.pieces(np.full((420, 640, 3), colour, np.uint8), name, PanelPlace(20, 20))
            assert all(part[2:] == (5, 1) for part in its), (name, colour)


def lettered(name, high):
    """A name drawn so high, from the top of its capitals to the lowest letter."""
    ink = font().draw(name)
    ink = ink[np.ix_(np.flatnonzero(ink.any(axis=1)), np.arange(np.flatnonzero(ink.any(axis=0))[-1] + 1))].astype(np.uint8)
    return cv2.resize(ink, (round(ink.shape[1] * (0.5 + 0.5 * high / len(ink))), high), interpolation=cv2.INTER_NEAREST).astype(bool)


LONG = [name for names in LETTERS for name in names if len(name) > 5]


# Of 60 names of each height that lie over a gap between two slots: of how many more than half of the letters may show, for letters 6, 7 and 8 high; of higher ones none in this sample, and 8 of 1,200 in a larger one
@pytest.mark.parametrize("ink, ground, most", [(BLACK, None, (30, 20, 2)), (WHITE, None, (30, 20, 2)), (WHITE, DARK, ()), (BLACK, WHITE, ())], ids=["black", "white", "on a dark plate", "on a white plate"])
def test_how_many_names_without_a_window_still_show(ink, ground, most):
    """A name straight on the picture, or on a plate as large as its letters. Without a plate it is the limit of what the pixels can prove: the gap can fall where the name has only small parts of
    letters. The game's own letters are 9 to 11 high. A name that lies wholly in one slot is not counted, since nothing tells it from an item's picture."""
    pixels, place, (left, top, width, height) = panel("inventory")
    rng, shown = np.random.default_rng(7), dict.fromkeys(range(6, 12), 0)
    for high in shown:
        for number in range(60):
            mask = lettered(LONG[number % len(LONG)], high)
            x, y = int(rng.integers(left, left + width - mask.shape[1])), int(rng.integers(top + 45, top + height - 40))
            if (x - place.x) % inventory.PITCH[0] + mask.shape[1] <= slots.SIZE + 1:
                x += slots.SIZE // 2 if x < left + 100 else -slots.SIZE // 2
            over = pixels.copy()
            under = over[y:y + high, x:x + mask.shape[1]]
            if ground is not None:
                under[:] = ground
            under[mask] = ink
            uncovered = np.zeros(pixels.shape[:2], bool)
            for a, b, wide, tall in seen(over, "inventory", place, list(SENDERS)[number % 2], ("normal", "double")[number // 2 % 2])[0]:
                uncovered[b:b + tall, a:a + wide] = True
            shown[high] += bool(uncovered[y:y + high, x:x + mask.shape[1]][mask].mean() > 0.5)
    assert all(count <= limit for count, limit in zip(shown.values(), (*most, *[0] * 6))), list(shown.values())


@pytest.mark.parametrize("name", ["player_shop", "shop"])
def test_no_name_that_crosses_the_side_of_a_row_shows(name):
    """Straight on the picture, in the height of the game's letters and in the row's own ink, at every place where it lies partly on the line with the item's name and partly beside the row."""
    pixels, place, _ = panel(name)
    x, y = player_shop.ROW_PLACE[:2] if name == "player_shop" else next(iter(shop.PICTURE.values()))
    row = place.x + x - 1, place.y + y + 2 * shop.PITCH - 2, v.TEXT_LEFT + v.TEXT_WIDE + 2, v.ROW_HIGH + 4
    assert row in seen(pixels, name, place)[0]
    mask = lettered("Quarmby7", 9)
    for inside in range(4, mask.shape[1] - 5):
        over = pixels.copy()
        left, top = row[0] + row[2] - inside, row[1] + 2 + v.NAME_LINE
        over[top:top + 9, left:left + mask.shape[1]][mask] = BLACK if name == "player_shop" else (shop.INK,) * 3
        assert row not in seen(over, name, place, "windows", "normal")[0], inside


MARK = 5  # pixels: one more than an item's picture may cover of a gap
CREAM = (212, 250, 250)  # as bright as the gap, and 35 off in one channel


@pytest.mark.parametrize("ink", [BLACK, CREAM], ids=["black", "cream"])
@pytest.mark.parametrize("name", ["player_shop", "shop"])
def test_a_mark_on_any_line_of_the_gap_round_a_row_covers_it(name, ink):
    """Each line by itself: above and below, on both sides, and between the picture and the text."""
    pixels, place, _ = panel(name)
    x, y = player_shop.ROW_PLACE[:2] if name == "player_shop" else next(iter(shop.PICTURE.values()))
    row = place.x + x - 1, place.y + y + 2 * shop.PITCH - 2, v.TEXT_LEFT + v.TEXT_WIDE + 2, v.ROW_HIGH + 4
    left, top, right = row[0] + 1, row[1] + 2, row[0] + row[2] - 1
    marks = {f"row {at}": np.s_[top + at, left + 10:left + 10 + MARK] for at in (-2, -1, v.ROW_HIGH, v.ROW_HIGH + 1)}
    columns = *range(left - 3, left), left + v.SLOT_WIDE, left + v.SLOT_WIDE + 1, *range(right, right + 5)
    marks |= {f"column {at - left}": np.s_[top + 10:top + 10 + MARK, at] for at in columns}
    assert row in v.pieces(pixels, name, place)
    for which, mark in marks.items():
        over = pixels.copy()
        over[mark] = ink
        assert row not in v.pieces(over, name, place), which


@pytest.mark.parametrize("ink", [BLACK, CREAM], ids=["black", "cream"])
@pytest.mark.parametrize("chosen", [False, True], ids=["beside a plain slot", "beside the chosen slot"])
def test_a_mark_on_any_line_of_the_gap_round_a_slot_covers_it(chosen, ink):
    """On the side towards another slot, whose blue frame lies over the far lines of the gap when it is the chosen one."""
    pixels, place, _ = panel("inventory")
    size, (across, down) = slots.SIZE, inventory.PITCH
    x, y = place.x + 2 * across, place.y + inventory.FIRST[1] + 2 * down
    if chosen:
        choose(pixels, x, y)
    rows, columns = np.s_[y + 10:y + 10 + MARK], np.s_[x + 10:x + 10 + MARK]
    sides = {(x - across, y): [(rows, x - out) for out in range(1, across - size + 1)], (x + across, y): [(rows, x + size - 1 + out) for out in range(1, across - size + 1)],
             (x, y - down): [(y - out, columns) for out in range(1, down - size + 1)], (x, y + down): [(y + size - 1 + out, columns) for out in range(1, down - size + 1)]}
    shown = v.pieces(pixels, "inventory", place)
    for (left, top), marks in sides.items():
        slot = left - 1, top - 1, size + 2, size + 2
        assert slot in shown
        for mark in marks:
            over = pixels.copy()
            over[mark] = ink
            assert slot not in v.pieces(over, "inventory", place), (left - x, top - y, mark)


@pytest.mark.parametrize("at", [8, 19, 30])
@pytest.mark.parametrize("line", [-2, slots.SIZE - 1], ids=["first light line", "last light line"])
@pytest.mark.parametrize("ink", [BLACK, (218, 119, 224)], ids=["black", "as bright, in another colour"])
def test_one_wrong_pixel_in_the_chosen_slot_s_frame_covers_it(line, at, ink):
    """Anywhere along the stretch in which all three lines can be seen."""
    pixels, place, _ = panel("inventory")
    x, y = place.x + 2 * inventory.PITCH[0], place.y + inventory.FIRST[1] + 2 * inventory.PITCH[1]
    choose(pixels, x, y)
    slot = x - 1, y - 1, slots.SIZE + 2, slots.SIZE + 2
    assert slot in v.pieces(pixels, "inventory", place)
    for pixel in ((y + line, x + at), (y + at, x + line)):
        over = pixels.copy()
        over[pixel] = ink
        assert slot not in v.pieces(over, "inventory", place)


def test_a_stretch_of_the_scroll_track_is_shown_only_when_it_is_higher_than_a_line_of_text():
    pixels, place, _ = panel("player_shop")
    left, top, width, height = player_shop.TRACK
    x, y = place.x + left, place.y + top
    for high, number in ((11, 0), (12, 1)):
        over = pixels.copy()
        first = height - high  # below the handle
        over[y:y + first, x:x + width] = BLACK
        assert [part for part in v.pieces(over, "player_shop", place) if part[0] == x and part[2] == width and y <= part[1] < y + height] == [(x, y + first, width, high)] * number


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
