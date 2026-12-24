"""What of a picture may be shown to somebody else (leafpeek/host/showable.py): that no known name stays, on made pictures sent as Chrome sends them, and that LeafPeek reads
the covered picture as it reads the whole one, also on the owner's pictures. A failure tells places and names of values, never what stood in a picture.

That nothing of a name stays is told by two pictures that differ in the names alone: what is made of them must be the same, pixel for pixel."""

from __future__ import annotations

from dataclasses import replace

import cv2
import numpy as np
import pytest
from chrome_like import SENDERS, moved
from conftest import owner_data_folder
from owner_pictures import readable
from parts_pictures import paste, scene
from test_player_shop_browser import ROWS, drawn
from test_shop_row_covered import AT, npc

from leafpeek import extend
from leafpeek.builtin import descriptions as d, inventory, player_shop, shop, status_bar
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data
from leafpeek.host import showable as s

SHOP, INVENTORY = (200, 60), (900, 60)
# Of the window of a player's shop, each part that holds other players' names; and the character's name, from the bar's badge
NAMES = ((12, 15, 500, 14), (12, 137, 88, 11), (130, 45, 380, 95), (236, 154, 284, 248))
CHARACTER = (70, 8, 120, 11)
MAKER = (75, -24, 63, 10)  # where it stands in Chrome's pictures, from the box's left edge and the name's top
ONE, OTHER = 1, 2  # two sets of names


def write(pixels, place, names):
    """Another strong colour in the place for each set of names. A browser mixes it with its neighbours'."""
    x, y, width, height = place
    pixels[max(0, y):max(0, y + height), max(0, x):max(0, x + width)] = {ONE: (170, 90, 170), OTHER: (90, 170, 90)}[names]


def a_shop(names=ONE):
    """A player's shop, as large as its window is, with names all over it."""
    window = np.full((406, 523, 3), (247, 246, 245), np.uint8)
    window[:400, :512] = drawn(*ROWS)[AT[1]:AT[1] + 400, AT[0]:AT[0] + 512]
    for place in NAMES:
        write(window, place, names)
    return window


def the_games_shop():
    window = npc("Leaf", "Apple")[AT[1]:AT[1] + 376, AT[0]:AT[0] + 461]
    for n, x in enumerate((*shop.TABS.values(), shop.ALL, shop.BUY_BACK)):
        window[shop.TAB_ROW - 4:shop.TAB_ROW + 5, x - 4:x + 5] = shop.CHOSEN if n in (0, 4) else shop.NOT_CHOSEN
    return window


def game(*windows, size=(1280, 720), names=ONE):
    """The game with these windows, each with its place, the later ones on top."""
    pixels = scene({"status_bar"}, size=size)
    (x, y, width, height), (left, top) = CHARACTER, status_bar.expected_place(pixels.shape)
    write(pixels, (left + x, top + y, width, height), names)
    for window, at in windows:
        paste(pixels, window, at)
    return pixels


def an_inventory():
    return scene({"inventory"}, inventory_at=(0, 0))[:276, :194]


def described(pixels, at, maker=ONE, name="Iron Ore", rows=150):
    """An item's description whose name begins at `at`, over what is there: a see-through box, higher by the line with its maker's name. `maker` None for none."""
    x, y = at
    top = max(0, y - d.ABOVE_NAME - (d.OWNER if maker else 0))
    box = pixels[top:y + rows, max(0, x):x + d.NARROWEST]
    box[:] = np.clip(0.3 * box + np.array((58, 14, 12)), 0, 255)
    pixels[y + 2:y + 7, x + 3:x + 8][d.DOT_SHAPE] = d.DOT
    ink = d._bold(14).draw(name, 220, start=0)
    pixels[y:y + ink.shape[0], x + d.NAME:x + d.NAME + 220][ink] = d.WHITE
    if maker:
        left, above, width, height = MAKER
        write(pixels, (x + left, y + above, width, height), maker)
    return pixels


# How a picture arrives: which system's Chrome sends it, and the interface at normal or double size, there also a row off
SIZES = {"normal": lambda pixels: pixels, "double": lambda pixels: pixels.repeat(2, 0).repeat(2, 1), "double, a row off": lambda pixels: moved(pixels.repeat(2, 0).repeat(2, 1), 1, 0)}
ways = pytest.mark.parametrize("way", [(system, size) for system in SENDERS for size in SIZES], ids=lambda way: ", ".join(way))


def sent(pixels, way):
    return SENDERS[way[0]](SIZES[way[1]](pixels))


def covered(pixels, places):
    """The two pictures that a page gets, as the reader's worker makes them (web/library/src/reader/worker.ts): one of a single colour with the shown parts, and the whole one, both with
    the hidden parts covered last. tests/test_reader_in_browser.py compares the worker's with these."""
    alone, whole = np.empty_like(pixels), pixels.copy()
    alone[:] = s.COVER
    for x, y, width, height in places.shown:
        alone[y:y + height, x:x + width] = pixels[y:y + height, x:x + width]
    for x, y, width, height in places.hidden:
        for picture in (alone, whole):
            picture[y:y + height, x:x + width] = s.COVER
    return alone, whole


def both(pixels):
    found = s.showable(pixels)
    assert found is not None
    return covered(pixels, found), found


def assert_no_name_stays(picture, way, *where, frame=True):
    """`picture` makes the game's picture with one set of names. `frame`: whether the picture for the frame must be free of them too, and not only the covered one."""
    one, other = (sent(picture(names), way) for names in (ONE, OTHER))
    (ours, places), (theirs, same) = both(one), both(other)
    assert places == same, where
    left = [int((a != b).any(axis=-1).sum()) for a, b in zip(ours, theirs)]
    assert left[:1 + frame] == [0, 0][:1 + frame], where
    assert (one != other).any()


def values(pixels, letters="crossover"):
    readings = analyse(pixels, [status_bar.EXTENSION, shop.EXTENSION, player_shop.EXTENSION, inventory.EXTENSION], browser=True, font_set=letters)
    found = {name: reading.value for name, reading in readings.items() if not name.startswith("character_name")}
    if found["player_shop"] is not None:  # why a row does not read can be a hand that reaches out of the part shown
        found["player_shop"] = replace(found["player_shop"], title=None, seller=None, covered=())
    return found


def saved(pixels):
    return cv2.imdecode(cv2.imencode(".png", pixels)[1], cv2.IMREAD_COLOR)


# --- no known name stays (criterion 2) ----------------------------------------------------------------------------------------------


@ways
def test_no_name_of_a_shop_or_of_the_character_stays_wherever_the_window_is(way):
    """Also where the shop itself is not read, as at normal size from a Mac, and where the picture's edge cuts it."""
    for at in ((200, 60), (0, 0), (-60, 100), (757, 40), (900, 250), (379, 128), (333, -14), (201, 61)):
        assert_no_name_stays(lambda names: game((a_shop(names), at), names=names), way, at)


@ways
@pytest.mark.parametrize("over", [False, True], ids=["inventory below", "inventory above"])
def test_no_name_stays_where_a_shop_and_the_inventory_lie_over_each_other(way, over):
    for at in ((560, 250), (205, 150), (380, 60), (150, 200), (620, 100)):  # over the chat, the coin, an arrow, the rows, and the right edge
        assert_no_name_stays(lambda names: game(*[(an_inventory(), at), (a_shop(names), SHOP)][::-1 if over else 1], names=names), way, at)


@ways
def test_of_a_shop_whose_marks_are_all_covered_no_name_is_in_the_covered_picture(way):
    """The inventory lies over its coin and an arrow, so LeafPeek does not find it. Only where the player adds a part by hand can its names be seen (the spec's named gap)."""
    ours, theirs = (both(sent(game((a_shop(names), SHOP), (an_inventory(), (240, 40)), names=names), way))[0][0] for names in (ONE, OTHER))
    other = (ours != theirs).any(axis=-1).astype(np.uint8)
    assert not cv2.erode(other, np.ones((3, 3), np.uint8)).any()  # a browser mixes the colours beside the inventory into its edge, two pixels wide at most


@ways
def test_the_name_of_an_item_s_maker_does_not_stay_over_a_part_that_is_shown(way):
    for window, at in ((an_inventory(), INVENTORY), (a_shop(), SHOP), (the_games_shop(), SHOP)):
        for right, down in ((-60, 90), (-100, 60), (-20, 180), (-90, 230)):
            assert_no_name_stays(lambda names: described(game((window, at)), (at[0] + right, at[1] + down), names), way, at, right, down)


@ways
def test_the_name_of_a_worn_item_s_maker_does_not_stay(way):
    """Its description stands beside the other one, which has no such line."""
    def picture(names):
        return described(described(game((the_games_shop(), SHOP)), (150, 200), None), (150 + d.BESIDE, 224), names)

    assert_no_name_stays(picture, way)


@ways
def test_a_description_without_a_maker_covers_nothing(way):
    pixels = game((the_games_shop(), SHOP))
    assert both(sent(described(pixels.copy(), (SHOP[0] + 100, SHOP[1] + 90), None), way))[1] == both(sent(pixels, way))[1]


@ways
def test_a_description_that_is_not_found_covers_the_whole_part_it_lies_over(way):
    """Something lies over its dot. Its maker's name would stay."""
    x, y = SHOP[0] + 60, SHOP[1] + 90

    def picture(names):
        pixels = described(game((the_games_shop(), SHOP)), (x, y), names)
        pixels[y:y + 9, x:x + 12] = (200, 200, 200)
        return pixels

    assert_no_name_stays(picture, way, frame=way != ("mac", "normal"))  # there the game's shop is not found
    assert len(both(sent(picture(ONE), way))[1].shown) == len(s.SHOWN["status_bar"])


@ways
def test_another_window_with_a_shop_s_coin_shows_nothing_of_itself(way):
    """A coin alone does not tell a shop: the arrows of its scroll bar are not there, or the tabs of the game's shop."""
    def players(names):
        window = a_shop(names)
        write(window, (5, 154, 224, 242), names)
        return window

    def games(names):
        window = the_games_shop()
        window[shop.TAB_ROW - 5:shop.TAB_ROW + 6] = (247, 246, 245)
        write(window, (40, 200, 300, 100), names)
        return window

    for window in (players, games):
        assert_no_name_stays(lambda names: game((window(names), SHOP), names=names), way, frame=False)
        assert len(both(sent(game((window(ONE), SHOP)), way))[1].shown) == len(s.SHOWN["status_bar"])


@ways
def test_without_the_status_bar_the_known_names_are_covered_all_the_same(way):
    """Something lies over its badge and its labels, by which the interface's size is told."""
    def picture(names):
        pixels = game((a_shop(names), SHOP), names=names)
        x, y = status_bar.expected_place(pixels.shape)
        for left, top, width, height in status_bar.LABELS.values():
            pixels[max(0, y + top - 2):y + top + height + 2, x + left - 2:x + left + width + 2] = 90
        return pixels

    assert_no_name_stays(picture, way)


# --- it reads again (criteria 1 and 3) ----------------------------------------------------------------------------------------------


HIGH = {"normal": (1280, 720), "double": (1280, 720), "normal in a high window": (2560, 1440)}


@pytest.mark.parametrize("system", SENDERS)
@pytest.mark.parametrize("size", HIGH)
def test_the_covered_picture_reads_as_the_whole_one(system, size):
    """A window that is as high as one with a doubled interface, but at normal size, is the case in which flat colour could be taken for a doubled one."""
    for window in (a_shop(), the_games_shop()):
        pixels = game((window, SHOP), (an_inventory(), INVENTORY), size=HIGH[size])
        pixels = SENDERS[system](SIZES["double" if size == "double" else "normal"](pixels))
        (alone, _), found = both(pixels)
        whole, seen = values(pixels), values(saved(alone))
        assert {name for name in whole if whole[name] != seen[name]} == set()
        read = {name for name, value in whole.items() if value is not None}
        assert {"level", "job", "hp", "mp", "exp", "inventory", "inventory_part"} <= read
        if size == "double":
            assert ("player_shop" in read) != ("shop" in read) and {"player_shop", "shop"} & read
            assert all(row is not None for row in (whole["player_shop"].rows if whole["player_shop"] else whole["shop"].stock))


@ways
def test_outside_the_shown_parts_there_is_one_colour(way):
    (alone, _), found = both(sent(game((a_shop(), SHOP), (an_inventory(), INVENTORY)), way))
    for x, y, width, height in found.shown:
        alone[y:y + height, x:x + width] = s.COVER
    assert (alone == s.COVER).all()


def test_the_places_lie_in_the_picture_and_are_whole_numbers():
    for at in ((-60, -30), (1100, 600)):
        found = s.showable(sent(game((a_shop(), at), (an_inventory(), at)), ("mac", "double")))
        assert found.shown and found.hidden
        for x, y, width, height in found.shown + found.hidden:
            assert {type(n) for n in (x, y, width, height)} == {int}
            assert 0 <= x < x + width <= 2560 and 0 <= y < y + height <= 1440


# --- what is decided (criterion 4), and what is not known (criterion 5) --------------------------------------------------------------


def test_each_panel_is_shown_in_part_or_left_out():
    """A new panel fails here until somebody has decided what of it holds names."""
    panels = {panel.name for extension in BUILT_IN_EXTENSIONS for panel in extension.panels}
    assert not s.SHOWN.keys() & s.NOT_SHOWN and s.SHOWN.keys() | s.NOT_SHOWN == panels


def test_the_shown_part_of_a_shop_holds_all_that_is_read_there_but_its_names():
    left, top, width, height = s.SHOP_ROWS
    (bar, _, wide, _), (upper, lower) = player_shop.TRACK, player_shop.ARROWS
    first = player_shop.ROW_PLACE
    for x, y, across, down in ((bar, upper, wide, lower + player_shop.ARROW - upper), (*first[:3], first[3] + player_shop.PITCH * (player_shop.ROWS - 1))):
        assert left <= x and top <= y and x + across <= left + width and y + down <= top + height


@pytest.mark.parametrize("panel", [panel for extension in BUILT_IN_EXTENSIONS for panel in extension.panels], ids=lambda panel: panel.name)
def test_a_failed_search_for_any_panel_gives_nothing(panel, monkeypatch):
    pixels = sent(game((a_shop(), SHOP)), ("windows", "double"))
    assert s.showable(pixels) is not None
    monkeypatch.setattr(type(panel), "locate", lambda self, pixels: 1 / 0)
    assert s.showable(pixels) is None


def test_more_boxes_than_the_game_draws_give_nothing(monkeypatch):
    monkeypatch.setattr(d, "_near_line_boxes", lambda pixels: None)
    assert s.showable(sent(game(), ("mac", "double"))) is None


def test_a_picture_with_nothing_of_the_game_shows_nothing():
    for size in ((48, 64), (4, 4), (1, 1), (1500, 2000)):
        (alone, _), found = both(np.random.default_rng(1).integers(0, 255, (*size, 3), np.uint8))
        assert found.shown == () and (alone == s.COVER).all()


# --- the owner's pictures ------------------------------------------------------------------------------------------------------------


FOLDER = owner_data_folder(data.leafpeek_folder()) / "browser-check"
SETS = [(name, letters, step) for name, letters, step in (("player-shops-20261219-123426", "windows", 25), ("player-shops-20261219-123316", "windows", 9), ("20261205-211038", "crossover", 4))
        if (FOLDER / name).is_dir()]


@pytest.mark.owner_data
@pytest.mark.skipif(not SETS, reason="needs the owner's pictures from Chrome")
def test_the_owner_s_pictures_read_the_same_and_hold_no_name_that_reads():
    makers = names = 0
    for folder, letters, step in SETS:
        for name, pixels in readable(FOLDER / folder, [path.name for path in sorted((FOLDER / folder).glob("*.png"))[::step]]):
            found = s.showable(pixels, letters)
            pictures = covered(pixels, found)
            boxes = [part for part in found.hidden if part[2] == 2 * (d.WIDEST + 2 * s.MAKER_MARGIN)]
            makers += len(boxes)
            if not boxes:  # else a part of a window is covered too
                whole, seen = values(pixels, letters), values(saved(pictures[0]), letters)
                assert {one for one in whole if whole[one] != seen[one]} == set(), (folder, name)
            told = [_names(picture, letters) for picture in (pixels, *pictures)]
            names += told[0]
            assert told[1:] == [0, 0], (folder, name)
    assert names > 20


def _names(pixels, letters):
    """How many names LeafPeek itself reads there."""
    readings = analyse(pixels, [status_bar.EXTENSION, player_shop.EXTENSION], browser=True, font_set=letters)
    its = readings["player_shop"].value
    return sum(bool(value) for value in (readings["character_name"].value, its and its.title, its and its.seller))


@pytest.mark.owner_data
@pytest.mark.skipif(not SETS, reason="needs the owner's pictures from Chrome")
def test_the_lines_with_a_maker_in_the_owner_s_pictures_are_covered():
    """They are orange, in rows -24 to -15 above the item's name. The items' own names, some of them orange too, stay."""
    from leafpeek.engine import analysis, colours

    seen = 0
    for folder in ("player-shops-20261219-123316", "player-shops-20261219-123426"):
        for name, pixels in readable(FOLDER / folder, [path.name for path in sorted((FOLDER / folder).glob("*.png"))[::3]]):
            halved = np.ascontiguousarray(pixels[::2, ::2])
            with extend._reading_as(True, "windows"):
                dots = d._dots(halved)
            above = [np.s_[max(0, y - 2 - 24):max(0, y - 2 - 14), x + 55:x + 145] for x, y in dots
                     if d._tinted(halved[max(0, y - 36):max(0, y - 18), x + 1:x + 217], d.NEAR_TINT).mean() > 0.5]  # else it is something else that is orange

            def ink(picture):
                whole = analysis._halved(picture, 0, 0)
                return [int((colours.in_inks(whole[part], (d.N_ORANGE,)) == d.ORANGE).all(axis=-1).sum()) for part in above if whole[part].size]

            before = [n for n in ink(pixels) if n > 60]
            if before:
                seen += len(before)
                assert all(max(ink(picture), default=0) == 0 for picture in covered(pixels, s.showable(pixels, "windows"))), (folder, name)
    assert seen >= 3
