"""Where the minimap ends below (work item 2026-12-15-read-the-minimap-s-height-so-cards-start-below-its-map-picture), on pieces of
the project owner's recordings and browser pictures. Each piece begins at the picture's top, 30 columns left of the WORLD button, is
72 columns wide and ends 3 rows below the minimap. It holds no player's name and no chat. In the two from the Free Market the map's
picture is painted grey, since a part of another player's character and of an empty balloon showed there."""

from __future__ import annotations

import numpy as np
import pytest

from chrome_like import LINED_UP, analysed
from fakes import hand, pasted
from leafpeek import extend
from leafpeek.builtin import minimap as m
from leafpeek.engine.analysis import analyse
from leafpeek.frames import pictures
from test_minimap import announced, full
from test_windows_fonts import FIXTURES as WINDOWS

HERE = WINDOWS.parent / "minimap-frame"
# Each piece: the minimap's state, and its lower edge in rows from the top of the game.
OWN = {
    "perion-dungeon-entrance.png": ("full", 226),
    "free-market-1.png": ("full", 150),
    "free-market-1-compact.png": ("compact", 106),
    "bar-henesys.png": ("minimized", 20),
}
FROM_CHROME = {
    "chrome-mac-kerning-city.png": ("full", 218),
    "chrome-windows-compact.png": ("compact", 110),
}


def piece(name):
    return pictures.read(str(HERE / name))


@pytest.mark.parametrize("name", [*OWN, *FROM_CHROME])
def test_each_piece_holds_one_button_and_its_state(name):
    pixels = piece(name)
    shown, bottom = {**OWN, **FROM_CHROME}[name]
    assert pixels.shape == (bottom + 3, 72, 3)
    with extend._reading_as(name in FROM_CHROME):
        (x, y), = m._places(pixels)
        assert x == 30 and m.state(pixels, x, y) == shown


def bottom(pixels, browser=False):
    """`minimap_bottom` as rows from the picture's top, or None. The button is 7 or 5 rows down, so the area begins 2 or 0 rows down."""
    areas = {}
    found = (analysed(pixels, [m.EXTENSION], LINED_UP)[1] if browser else analyse(pixels, [m.EXTENSION], areas))["minimap_bottom"]
    assert found.reason == ""  # the button is found in every picture asked here
    with extend._reading_as(browser):
        (_, y), = m._places(pixels)
    return None if found.value is None else max(0, y - m.TOP) + found.value


@pytest.mark.parametrize("name", [*OWN, *FROM_CHROME])
def test_the_lower_edge_is_the_first_row_below_the_minimap(name):
    assert bottom(piece(name), name in FROM_CHROME) == {**OWN, **FROM_CHROME}[name][1]


def on_a_wide_picture(name):
    """The piece without the 3 rows under it, on a dark picture with room for the pointer's hand on every side, and its button's place."""
    made = piece(name)[:-3]
    pixels = np.full((made.shape[0] + 40, 272, 3), 40, np.uint8)
    pixels[:made.shape[0], 100:172] = made
    with extend._reading_as(name in FROM_CHROME):
        (x, y), = m._places(pixels)
    return pixels, x, y


@pytest.mark.parametrize("button", ["MINUS", "PLUS"])
@pytest.mark.parametrize("name", [*OWN, *FROM_CHROME])
def test_the_pointer_on_a_button_hides_no_edge(name, button):
    """The player opens and closes the minimap with these buttons, so the pointer covers one just as the edge changes. The fingertip is
    put on each pixel of the button. Where the hand covers the WORLD button too, no minimap is found, and nothing is said here."""
    pixels, x, y = on_a_wide_picture(name)
    colours, where = hand("pointing")
    tip_row = int(np.flatnonzero(where.any(axis=1))[0])
    tip_column = int(np.flatnonzero(where[tip_row])[0])
    dx, dy = getattr(m, button)
    states, edges = set(), set()
    for row in range(y + dy - 4, y + dy + 5):
        for column in range(x + dx - 4, x + dx + 5):
            covered = pasted(pixels, colours, where, row - tip_row, column - tip_column)
            with extend._reading_as(name in FROM_CHROME):
                if m._places(covered) != [(x, y)]:
                    continue
                states.add(m.state(covered, x, y))
            edges.add(bottom(covered, name in FROM_CHROME))
    assert None in states  # some of these places do hide the state
    assert edges == {{**OWN, **FROM_CHROME}[name][1]}


def state_hidden(pixels):
    """A copy with something over the "–" and "+" buttons, so that the minimap's state is not known."""
    y = m._places(pixels)[0][1]
    made = pixels.copy()
    for dx, dy in (m.MINUS, m.PLUS):
        made[y + dy, 30 + dx] = (250, 10, 250)
    assert m.state(made, 30, y) is None
    return made


@pytest.mark.parametrize("name", OWN)
def test_with_the_state_not_known_one_changed_pixel_of_the_frame_still_gives_no_edge(name):
    pixels, (shown, end) = state_hidden(piece(name)), OWN[name]
    assert bottom(pixels) == end
    y = m._places(pixels)[0][1]
    if shown == "minimized":
        places = [(y + 5 + row, 30 + 28 + column) for row, line in enumerate(m.BAR_FRAME) for column, c in enumerate(line) if c != "."]
    else:
        places = [(row, 30 + column) for row in range(y + 5, end - 5) for column in (38, 39)]
        places += [(end - 8 + row, 30 + 28 + column) for row, line in enumerate(m.CORNERS[shown]) for column, c in enumerate(line) if c != "."]
    for row, column in places:
        assert bottom(changed(pixels, row, column)) is None, (row, column)


def open_pieces():
    return [name for name, (shown, _) in OWN.items() if shown != "minimized"]


def changed(pixels, row, column, by=1):
    """A copy with one channel of one pixel changed by so much, towards the middle."""
    made = pixels.copy()
    was = int(made[row, column, 0])
    made[row, column, 0] = was + by if was < 128 else was - by
    return made


@pytest.mark.parametrize("name", open_pieces())
def test_one_changed_pixel_of_the_right_border_gives_no_edge(name):
    pixels, end = piece(name), OWN[name][1]
    y = m._places(pixels)[0][1]
    for row in range(y + 5, end - 5):
        for column in (30 + 38, 30 + 39):
            assert bottom(changed(pixels, row, column)) is None, (row, column)


@pytest.mark.parametrize("name", open_pieces())
def test_one_changed_pixel_of_the_corner_gives_no_edge_unless_it_lies_outside_the_curve(name):
    pixels, end = piece(name), OWN[name][1]
    outside = {(5, 11), (6, 11), (7, 9), (7, 10), (7, 11)}
    for row in range(8):
        for column in range(12):
            found = bottom(changed(pixels, end - 8 + row, 30 + 28 + column))
            assert found == (end if (row, column) in outside else None), (row, column)


@pytest.mark.parametrize("name", open_pieces())
def test_a_cover_over_the_lower_line_left_of_the_corner_changes_nothing(name):
    pixels, end = piece(name), OWN[name][1]
    pixels = pixels.copy()
    pixels[end - 20:, :30 + 28] = 40
    assert bottom(pixels) == end


@pytest.mark.parametrize("name", open_pieces())
def test_a_picture_that_ends_above_the_corner_s_last_row_gives_no_edge(name):
    pixels, end = piece(name), OWN[name][1]
    assert bottom(pixels[:end].copy()) == end
    for rows in (end - 1, end - 5, end - 8, end - 30):
        assert bottom(pixels[:rows].copy()) is None, rows


def test_a_browser_s_pixels_may_be_off_by_16_and_no_more():
    pixels, end = piece("perion-dungeon-entrance.png"), 226
    for row, column in ((100, 30 + 38), (100, 30 + 39), (end - 8, 30 + 28), (end - 1, 30 + 28)):
        assert bottom(changed(pixels, row, column, 16), browser=True) == end, (row, column)
        assert bottom(changed(pixels, row, column, 17), browser=True) is None, (row, column)


@pytest.mark.parametrize("hidden", [False, True])
@pytest.mark.parametrize("name", OWN)
def test_an_announcement_across_the_top_hides_no_edge(name, hidden):
    """It halves the brightness of the first rows, and with them the button and the border's beginning. A new map can have another edge while it runs."""
    pixels = announced(state_hidden(piece(name)) if hidden else piece(name))
    assert bottom(pixels) == OWN[name][1]


@pytest.mark.parametrize("name", open_pieces())
def test_under_an_announcement_a_changed_pixel_of_the_border_still_gives_no_edge(name):
    pixels, end = announced(piece(name)), OWN[name][1]
    y = m._places(pixels)[0][1]
    for row in range(y + 5, end - 5):
        assert bottom(changed(pixels, row, 30 + 38)) is None, row


@pytest.mark.parametrize("name", open_pieces())
def test_a_whole_picture_at_half_its_brightness_gives_no_edge(name):
    """As the screen fades on the way to another map."""
    assert bottom(piece(name) // 2) is None


def test_a_map_read_with_no_sure_edge_leaves_the_area_s_reason_empty():
    """Otherwise the Debugger would draw the minimap as not read."""
    areas = {}
    found = analyse(full("Dungeon", "Ant Tunnel IV"), [m.EXTENSION], areas)  # a made minimap, with no frame
    assert found["map"].value is not None and found["minimap_bottom"].value is None
    assert found["minimap_bottom"].reason == "" and areas["minimap"].reason == ""


def test_with_no_button_the_reason_is_not_open():
    assert analyse(np.zeros((300, 900, 3), np.uint8), [m.EXTENSION])["minimap_bottom"].reason == "not_open"


def test_the_reader_s_area_stays_at_most_560_by_66():
    """Every display keeps clear of the areas it is given, so the edge must not make this one taller."""
    pixels = np.zeros((768, 1366, 3), np.uint8)
    made = piece("perion-dungeon-entrance.png")
    pixels[:made.shape[0], 600:672] = made
    areas = {}
    found = analyse(pixels, [m.EXTENSION], areas)
    assert found["minimap_bottom"].value == 226 - areas["minimap"].y
    assert (areas["minimap"].width, areas["minimap"].height) == (560, 66)


def test_a_reader_given_an_area_alone_has_no_edge():
    """Outside `analyse` the whole picture is not known, and the area ends above the corner."""
    found = m.MinimapReader().read(piece("perion-dungeon-entrance.png")[2:68])
    assert found["minimap_edge"].value == 70 and found["minimap_bottom"] == extend.Reading()
