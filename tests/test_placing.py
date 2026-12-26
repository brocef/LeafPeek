"""Where the overlay draws when a browser shares the game's window ("the game's place", criteria 5 to 9), with made windows and no system."""

from __future__ import annotations

import pytest

from leafpeek.host.placing import NOTICES, SIZE, UNKNOWN, bare, place
from leafpeek.platform.base import GameWindow, Rect, Size, canvas_scale

# The Mac's window of 1366 x 768 on a Retina screen, which macOS counts in points: a title bar of 28, and 2 pixels for each point.
RETINA = GameWindow(1, "MapleStory Classic World", "", Rect(50, 128, 1366, 768), Size(1366, 768), Rect(50, 100, 1366, 796))
# A full screen of 1920 x 1100, where the Mac's guess took 20 points for a title bar that is not there.
FULL = GameWindow(1, "MapleStory Classic World", "", Rect(0, 20, 1920, 1080), Size(1920, 1080), Rect(0, 0, 1920, 1100))


def view(picture, surface="window", **more):
    return {"picture": picture, "scale": 1, "plugins": [], "share": {"surface": surface}, **more}


def on_screen(window, x, y):
    """Where a canvas draws a point of the picture."""
    scale = canvas_scale(window)
    return window.screen.x + x * scale, window.screen.y + y * scale


@pytest.mark.parametrize("window, scale, picture, point, there", [
    (RETINA, 2.0, [2732, 1592], (100, 156), (100, 178)),  # criterion 5: by the drawing area alone, it would be at 206
    (FULL, 1.0, [1920, 1100], (10, 10), (10, 10)),  # criterion 6
])
def test_a_picture_of_the_window_lies_on_its_whole_frame(window, scale, picture, point, there):
    placed = place(window, scale, view(picture))
    assert placed.notice == "" and placed.window.screen == window.frame and placed.window.drawing == Size(*picture)
    assert on_screen(placed.window, *point) == there
    assert placed.window.id == window.id


@pytest.mark.parametrize("window, scale, picture, fits", [
    (RETINA, 2.0, [2734, 1590], True), (RETINA, 2.0, [2735, 1592], False), (RETINA, 2.0, [2732, 1595], False),  # criterion 7
    (RETINA, 2.0, [2732, 1536], False),  # criterion 8: the title bar left out,
    (GameWindow(1, "", "", Rect(50, 128, 1366, 768), Size(1366, 768), Rect(50, 100, 1366, 796)), 1.0, [1380, 803], False),  # a border all round,
    (RETINA, 2.0, [1366, 796], False),  # half the size,
    (RETINA, None, [2732, 1592], False),  # no scale,
    (GameWindow(1, "", "", RETINA.screen, RETINA.drawing), 2.0, [2732, 1592], False),  # and no frame
])
def test_a_picture_fits_only_within_two_pixels_on_each_side(window, scale, picture, fits):
    placed = place(window, scale, view(picture))
    assert (placed.notice, placed.settling) == (("", False) if fits else (SIZE, True))
    if not fits:
        assert placed.window == window  # for the dock


@pytest.mark.parametrize("share, notice", [({"surface": "monitor"}, NOTICES["monitor"]), ({"surface": "browser"}, NOTICES["browser"]), ({"surface": "unknown"}, UNKNOWN),
                                           ({"surface": "application"}, UNKNOWN), ({"surface": ["window"]}, UNKNOWN), ({}, UNKNOWN), ("window", UNKNOWN)])
def test_any_other_share_does_not_fit_though_its_size_would(share, notice):
    """Criterion 9. The notice comes at once: only a size can still settle."""
    placed = place(RETINA, 2.0, {**view([2732, 1592]), "share": share})
    assert (placed.window, placed.notice, placed.settling) == (RETINA, notice, False)


@pytest.mark.parametrize("given", [{"share": None}, {}])
def test_without_a_share_the_picture_lies_on_the_drawing_area_as_before(given):
    """Criterion 10: pictures of LeafPeek's own capture, and an older host."""
    placed = place(RETINA, 2.0, {"picture": [2732, 1536], **given})
    assert placed.notice == "" and placed.window.screen == RETINA.screen and placed.window.drawing == Size(2732, 1536)


@pytest.mark.parametrize("surface", ["window", "monitor", "unknown"])
def test_before_the_first_picture_there_is_nothing_to_place_and_nothing_to_say(surface):
    placed = place(RETINA, 2.0, view(None, surface))
    assert (placed.window, placed.notice) == (RETINA, "")


def test_a_bare_view_holds_nothing_that_was_read_and_every_plugin():
    plugins = [{"name": "one", "title": "One", "on": True, "problem": "", "shapes": [{"shape": "label"}], "panel": [{"type": "row"}], "settings": {"started": True}}]
    full = view([2732, 1592], "monitor", areas={"minimap": [0, 0, 9, 9]}, minimap_right=172, minimap_bottom=226, status_bar=1500, text_size=1.2, notices=[], before_play=True, plugins=plugins)
    kept = {**full, "plugins": [{**plugins[0]}]}
    found = bare(full, RETINA, 2.0)
    assert found == {**full, "picture": [1366, 768], "areas": {}, "minimap_right": None, "minimap_bottom": None, "status_bar": None, "plugins": [{**plugins[0], "shapes": [], "panel": []}]}
    assert full == kept  # the view itself is as it was


@pytest.mark.parametrize("interface, screen, expected", [(2, 2.0, 1), (4, 2.0, 2), (1, 2.0, 1), (2, 1.0, 2), (1, 1.0, 1), (2, None, 2)])
def test_a_bare_view_s_dock_has_the_size_it_has_in_a_share_that_fits(interface, screen, expected):
    assert bare({**view([2732, 1592]), "scale": interface}, RETINA, screen)["scale"] == expected
