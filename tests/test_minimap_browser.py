"""The minimap's title read from a browser's pictures at double size (work item 2026-12-06-read-the-map-name-from-a-browser-s-screen-sharing):
pieces of Chrome's own pictures, and pieces of LeafPeek's own captures sent as Chrome sends them from a Mac and from Windows.
A wrong map is worse than none, since plugins keep their records by map."""

from __future__ import annotations

from collections import Counter
from itertools import product

import cv2
import numpy as np
import pytest

import fakes
from chrome_like import LINED_UP, SENDERS, STARTS, analysed, chrome_like, halved, through_browser
from leafpeek.builtin import minimap as m, status_bar
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.frames import data, pictures
from leafpeek.tables import maps
from test_minimap import bar, buttons, drawable, full, placed
from test_windows_fonts import FIXTURES as WINDOWS

HERE = WINDOWS.parent / "browser-minimap"
PANEL = (204, 187, 153)
WAYS = list(product(SENDERS, STARTS))
ways = pytest.mark.parametrize("system, start", WAYS, ids=[f"{system}-{down}{across}" for system, (down, across) in WAYS])
# Chrome's own pictures from a Mac, cut to the minimap's title, with where the game's doubled pixels start in the whole picture.
FROM_CHROME = {
    "chrome-ant-tunnel-i.png": (LINED_UP, "Dungeon", "Ant Tunnel I"),
    "chrome-ant-tunnel-i-row-off.png": ((1, 0), "Dungeon", "Ant Tunnel I"),
    "chrome-ant-tunnel-iv.png": (LINED_UP, "Dungeon", "Ant Tunnel IV"),
    "chrome-monkey-swamp-i.png": (LINED_UP, "Hidden Street", "Monkey Swamp I"),
    "chrome-kerning-city.png": (LINED_UP, "Victoria Road", "Kerning City"),
    "chrome-bar-regular-sauna.png": (LINED_UP, "Dungeon", "Regular Sauna"),
    "chrome-bar-perion-weapon-store.png": (LINED_UP, "Victoria Road", "Perion Weapon Store"),
    "chrome-bar-perion-weapon-store-row-off.png": ((1, 0), "Victoria Road", "Perion Weapon Store"),
}
# LeafPeek's own captures, in exact colours: the letters they are read with, and their title.
OWN = {
    "own-forest-up-north-ix.png": ("crossover", "Victoria Road", "Tree Dungeon, Forest Up North IX"),
    "own-ant-tunnel-iv.png": ("crossover", "Dungeon", "Ant Tunnel IV"),
    "own-bar-excavation-site-camp.png": ("crossover", "Victoria Road", "Excavation Site <Camp>"),
    "minimap-victoria-road-perion-street-corner.png": ("windows", "Victoria Road", "Perion Street Corner"),
    "minimap-hidden-street-free-market-2.png": ("windows", "Hidden Street", "Free Market <2>"),
    "minimap-bar-hidden-street-free-market-20.png": ("windows", "Hidden Street", "Free Market <20>"),
}


def own(name):
    """The piece with room below and to its right, as in a whole picture."""
    folder = HERE if name.startswith("own") else WINDOWS
    return np.pad(pictures.read(str(folder / name)), ((0, 20), (0, 20), (0, 0)))


def readings(pixels, way, letters="crossover", seed=3):
    system, start = way
    return analysed(through_browser(pixels, *start, seed=seed, noise=1.0, system=system), [m.EXTENSION], start, letters)[1]


def title(found):
    value = found["map"].value
    return value and (value.street, value.name)


def button(pixels):
    return m._world().places(pixels)[0]


def blue(pixels):
    """`test_minimap.full` draws the panel in one grey; the game's is blue, and a browser's reader asks for it."""
    pixels = pixels[:90, :button(pixels)[0] + 60].copy()
    pixels[(pixels == 153).all(-1)] = PANEL
    return pixels


# --- whole titles -----------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", FROM_CHROME)
def test_chrome_s_own_pictures_read(name):
    start, *true = FROM_CHROME[name]
    seen = halved(pictures.read(str(HERE / name)))
    found = analysed(seen, [m.EXTENSION], start)[1]
    assert title(found) == tuple(true)
    assert found["minimap_edge"].value == seen.shape[1] - 2  # each is cut 2 columns right of where the minimap ends


@ways
@pytest.mark.parametrize("name", OWN)
def test_a_captured_title_reads_as_either_system_sends_it(name, system, start):
    letters, *true = OWN[name]
    pixels = own(name)
    exact = analyse(pixels.copy(), [m.EXTENSION], font_set=letters)
    assert title(exact) == tuple(true)
    assert readings(pixels, (system, start), letters) == exact


def wreath():
    """The title beside Forgotten Hollow's icon, which has white pixels on its frame's right edge; the cut is at double size."""
    return np.pad(pictures.read(str(WINDOWS / "party-quest" / "minimap-title-174125.png"))[::2, ::2], ((0, 20), (0, 20), (0, 0)))


@ways
def test_a_title_beside_an_icon_with_white_on_its_dark_edge_reads(system, start):
    for seed in range(5):
        assert title(readings(wreath(), (system, start), "windows", seed)) == ("Hidden Street", "The Dimlit Path"), seed


@ways
def test_a_covered_title_beside_that_icon_is_whole_or_not_given(system, start):
    for colour in (PANEL, *COVERS):
        for right in (54, 60, 75):  # over the beginning of both lines, and of the name alone
            for top in (m.LINES[0] - 2, m.LINES[1] - 1):
                pixels = wreath()
                y = button(pixels)[1]
                pixels[y + top:y + m.ICON[1] - 4, 46:right] = colour
                assert title(readings(pixels, (system, start), "windows")) is None, (colour, right, top)
    for n, form in enumerate(fakes.HAND_FORMS):
        for left in range(30, 90, 12):
            pixels = wreath()
            covered = fakes.pasted(pixels, *fakes.hand(form), button(pixels)[1] + 20, left)
            assert title(readings(covered, (system, start), "windows", n)) in (None, ("Hidden Street", "The Dimlit Path")), (form, left)


def without_an_icon():
    """The title of a map that has no icon, with scenery round its panel."""
    cut = pictures.read(str(WINDOWS.parent / "minimap-frame" / "no-icon-marrs-forest.png"))
    pixels = np.random.default_rng(4).integers(0, 255, (90, cut.shape[1] + 80, 3), np.uint8)
    pixels[4:4 + cut.shape[0], 60:60 + cut.shape[1]] = cut
    return pixels


@ways
def test_the_title_of_a_map_without_an_icon_reads(system, start):
    for seed in range(5):
        assert title(readings(without_an_icon(), (system, start), seed=seed)) == ("Hidden Street", "Marr's Forest"), seed


@ways
def test_a_covered_title_without_an_icon_is_whole_or_not_given(system, start):
    for colour in (PANEL, *COVERS):
        for left in (58, 62, 70):
            for right in (76, 84, 95):
                for top in (m.LINES[0] - 2, m.LINES[1] - 1):
                    pixels = without_an_icon()
                    y = button(pixels)[1]
                    pixels[y + top:y + m.ICON[1] - 4, left:right] = colour
                    assert title(readings(pixels, (system, start))) is None, (colour, left, right, top)


def test_every_title_on_the_bar_reads_as_itself():
    letters = set(font().glyphs) | {"I"}
    titles = sorted({(one.street, one.name) for one in maps.table() if drawable(letters, one.street + ": " + one.name)})
    assert len(titles) >= 358
    for n, (street, name) in enumerate(titles):
        pixels = bar(street, name)
        pixels = pixels[:60, :button(pixels)[0] + 60]
        assert title(readings(pixels, WAYS[n % len(WAYS)], seed=n)) == (street, name)


def test_every_full_title_the_letters_cover_reads_as_itself():
    letters = m.title_font().letters
    titles = sorted({(one.street, one.name) for one in maps.table() if drawable(letters, one.street + one.name)})
    assert len(titles) >= 300
    for n, (street, name) in enumerate(titles):
        assert title(readings(blue(full(street, name)), WAYS[n % len(WAYS)], seed=n)) == (street, name)


# --- what is not read -------------------------------------------------------------------------------------------------------------


@ways
def test_the_compact_minimap_has_no_name_but_an_edge(system, start):
    pixels = blue(full("Dungeon", "Ant Tunnel IV"))
    x, y = button(pixels)
    buttons(pixels, x, y, m.BLUE, m.BLUE)
    found = readings(pixels, (system, start))
    assert found["map"].reason == "no_name_shown" and found["minimap_edge"].value == x + m.EDGE


@ways
def test_a_button_of_another_colour_gives_no_map(system, start):
    for (across, down), others in ((m.PLUS, [(170, 150, 120), (150, 150, 150), (190, 190, 190), (60, 170, 200)]),
                                   (m.MINUS, [(204, 153, 34), (238, 187, 68), (221, 170, 136), (51, 170, 221)])):
        for colour in others:
            pixels = own("own-ant-tunnel-iv.png")
            x, y = button(pixels)
            pixels[y + down - 2:y + down + 3, x + across - 2:x + across + 3] = colour
            assert readings(pixels, (system, start))["map"].reason == "unreadable", colour


@pytest.mark.parametrize("name", ["own-ant-tunnel-iv.png", "own-bar-excavation-site-camp.png"])
def test_at_normal_size_nothing_is_read(name):
    found = analyse(chrome_like(own(name)), [m.EXTENSION], browser=True)
    assert found["map"].reason == found["minimap_edge"].reason == "not_open"


def test_the_search_allows_each_channel_what_it_is_given():
    """The button's orange is far off in blue in a browser's picture, and hardly at all in green."""
    picture = np.full((40, 60, 3), 90, np.uint8)
    rows, columns = m._world()._bgr.shape[:2]
    shifted = m._world()._bgr.astype(int) + (70, 0, 0)
    picture[9:9 + rows, 12:12 + columns] = np.clip(shifted, 0, 255)
    assert m._world().near(picture, 5000) == [] and m._world().near(picture, 5000, (110, 12, 55)) == [(12, 9)]
    picture[9:9 + rows, 12:12 + columns, 1] = np.clip(shifted[..., 1] - 20, 0, 255)
    assert m._world().near(picture, 5000, (110, 12, 55)) == []


def test_the_own_capture_never_uses_near_colours(monkeypatch):
    def refuse(*_):
        raise AssertionError("a browser's rule in the own capture")

    for rule in ("in_inks", "brightness", "near_title_lines"):
        monkeypatch.setattr(m, rule, refuse)
    monkeypatch.setattr(m.Finder, "near", refuse)
    for name, (letters, *true) in OWN.items():
        assert title(analyse(own(name), [m.EXTENSION], font_set=letters)) == tuple(true)
    assert analyse(np.zeros((90, 300, 3), np.uint8), [m.EXTENSION])["map"].reason == "not_open"


# --- covers -----------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("form", fakes.HAND_FORMS)
@pytest.mark.parametrize("name", OWN)
def test_a_title_under_the_pointer_s_hand_is_whole_or_not_given(name, form):
    letters, *true = OWN[name]
    pixels, rng = own(name), np.random.default_rng(sum(map(ord, name + form)))
    x, y = button(pixels)
    rows = (y - 24, y + 10) if "-bar-" in name else (y + 2, y + 44)
    found = Counter()
    for n in range(8):
        top, left = int(rng.integers(*rows)), int(rng.integers(max(0, x - 190), x - 20))
        covered = fakes.pasted(pixels, *fakes.hand(form), top, left)
        found[title(readings(covered, WAYS[n], letters, seed=n))] += 1
    assert set(found) <= {None, tuple(true)} and found[None]


# Each cover's colour: the panel's shadow, greys near the bar's and near the soft edges' brightness, a soft edge's own, white and black, and
# the colours nearest to the panel's and the bar's that the game's windows have in the recordings.
COVERS = [(156, 117, 82), (181, 181, 181), (217, 217, 217), (219, 219, 219), (229, 220, 206), (255, 255, 255), (0, 0, 0),
          (204, 187, 170), (187, 187, 153), (202, 186, 160), (238, 221, 204), (213, 223, 225), (238, 221, 221)]


@pytest.mark.parametrize("colour", COVERS)
@pytest.mark.parametrize("name, shorter", [("Ant Tunnel III", "Ant Tunnel II"), ("Ant Tunnel III", "Ant Tunnel I"), ("Ant Tunnel IV", "Ant Tunnel I")])
def test_a_covered_end_never_leaves_a_shorter_title(name, shorter, colour):
    for way in WAYS:
        pixels = blue(full("Dungeon", name))
        x, y = button(pixels)
        pixels[y + m.LINES[1] - 2:y + m.ICON[1], 51 + placed(shorter)[0].shape[1] + 1:x + m.RIGHT] = colour
        assert title(readings(pixels, way)) is None, way
        pixels = bar("Dungeon", name)
        x, y = button(pixels)
        start = 7 + font().draw("Dungeon:").shape[1] + 2 + font().draw(shorter.replace("I", "l")).shape[1]
        pixels[2:19, start:x + m.BAR_END] = colour
        assert title(readings(pixels[:60, :x + 60], way)) is None, way


@ways
def test_a_covered_beginning_never_leaves_a_shorter_title(system, start):
    """"Deep Ant Tunnel I" must not read as "Ant Tunnel I", even when the cover has the panel's own colour or the bar's."""
    name, kept = "Deep Ant Tunnel I", "Ant Tunnel I"
    for colour in (PANEL, *COVERS):
        pixels = blue(full("Dungeon", name))
        y = button(pixels)[1]
        pixels[y + m.LINES[1] - 1:y + m.LINES[1] + 12, 51:51 + placed(name)[0].shape[1] - placed(kept)[0].shape[1] - 2] = colour
        assert title(readings(pixels, (system, start))) is None, colour
    for colour in ((m.BAR,) * 3, *COVERS):
        pixels = bar("Dungeon", name)
        left = 7 + font().draw("Dungeon:").shape[1] + 2
        pixels[2:19, left:left + font().draw(name.replace("I", "l")).shape[1] - font().draw(kept.replace("I", "l")).shape[1] - 2] = colour
        assert title(readings(pixels[:60, :button(pixels)[0] + 60], (system, start))) is None, colour


@ways
def test_a_hidden_stroke_inside_a_name_gives_no_map(system, start):
    name = "East Rocky Mountain VII"
    first, last = placed(name)[1][name.replace(" ", "").index("V") + 1]
    for colour in (PANEL, (181, 181, 181)):
        pixels = blue(full("Victoria Road", name))
        y = button(pixels)[1]
        assert title(readings(pixels, (system, start))) == ("Victoria Road", name)
        pixels[y + m.LINES[1]:y + m.LINES[1] + m.LINE_ROWS, 51 + first:51 + last] = colour
        assert title(readings(pixels, (system, start))) is None, colour


@ways
def test_a_cover_over_the_icon_gives_no_map(system, start):
    for colour in ((60, 60, 60), PANEL, (255, 255, 255)):
        pixels = own("own-ant-tunnel-iv.png")
        x, y = button(pixels)
        pixels[y + m.ICON[0]:y + m.ICON[1], :45] = colour
        assert readings(pixels, (system, start))["map"].reason == "unreadable", colour


# --- soft edges that may be ink ---------------------------------------------------------------------------------------------------


def line(text, width=400, first=6):
    ink = placed(text)[0]
    out = np.zeros((m.LINE_ROWS, width), bool)
    out[:, first:first + ink.shape[1]] = ink
    return out


def names_of(sure, may_be, panel=None):
    """The names of the table that a line can be, with the bare panel wherever nothing may be ink."""
    letters = m.title_font()
    return sorted(letters.fitting(letters.near_readings(sure, may_be, ~may_be if panel is None else panel) or [], {one.name for one in maps.table()}))


def test_without_soft_edges_the_readings_are_the_own_capture_s():
    letters = m.title_font()
    for text in ("Ant Tunnel IV", "Excavation Site <Camp>", "Monkey Swamp I", "Henesys Town Hall"):
        ink = line(text)
        assert sorted(letters.near_readings(ink, ink, ~ink)) == sorted(letters.readings(ink))


def test_a_soft_pixel_may_be_ink_or_not_but_sure_ink_must_be_a_letter_s():
    ink = line("Ant Tunnel IV")
    ys, xs = np.nonzero(ink)
    less, more, stray = ink.copy(), ink.copy(), ink.copy()
    less[ys[::9], xs[::9]] = False  # ink that is not sure
    more[:, xs.max() + 1] = True  # a soft column beside the last letter
    assert names_of(less, more) == ["Ant Tunnel IV"]
    assert names_of(less, less) == []  # a letter's ink where there can be none
    stray[0, xs.min()] = True  # beside the top of the A
    assert not ink[0, xs.min()] and names_of(stray, stray) == []
    for column in (xs.min() - 1, xs.max() + 1):  # beside the line, where the own capture allows a soft edge and the shadow
        beside = ink.copy()
        beside[4, column] = True
        assert names_of(beside, beside, ~beside) == [], column


def test_sure_ink_between_two_letters_is_never_passed_over():
    ink = line("Ant Tunnel IV")
    a, b = placed("Ant Tunnel IV")[1][2][1], placed("Ant Tunnel IV")[1][3][0]
    assert b - a >= 3
    ink[5, 6 + a + 1] = True
    assert names_of(ink, ink) == []


def test_a_letter_under_a_cover_as_bright_as_a_soft_edge_is_not_guessed():
    """Such a cover may be ink everywhere, so a letter would fit under it that nothing in the picture shows."""
    ink, hidden, may_be = line("Ant Tunnel IV"), line("Ant Tunnel IV"), line("Ant Tunnel IV")
    first, last = placed("Ant Tunnel IV")[1]["AntTunnelIV".index("l")]
    hidden[:, 6 + first:6 + last], may_be[:, 6 + first:6 + last] = False, True
    assert names_of(ink, may_be) == ["Ant Tunnel IV"] and names_of(hidden, may_be) == []


def test_only_the_panel_may_show_before_a_line_and_after_its_shadow():
    ink = line("Ant Tunnel IV")
    end = np.flatnonzero(ink.any(axis=0))[-1]
    for column, names in ((0, []), (4, []), (5, ["Ant Tunnel IV"]), (end + 2, ["Ant Tunnel IV"]), (end + 3, []), (399, [])):
        panel = ~ink
        panel[5, column] = False
        assert names_of(ink, ink, panel) == names, column


def test_too_many_readings_give_none():
    stroke = np.ones((m.LINE_ROWS, 1), bool)
    h = np.hstack([stroke, np.zeros((m.LINE_ROWS, 2), bool), stroke])
    letters = m.TitleFont({"H": h, "l": stroke}, frozenset({2}), frozenset({5}))
    ink = np.pad(np.hstack([np.hstack([h, np.zeros((m.LINE_ROWS, 2), bool)]) for _ in range(7)]), ((0, 0), (6, 20)))
    assert letters.near_readings(ink, ink, ~ink) is None
    few = ink.copy()
    few[:, 6 + 4 * 6:] = False
    assert sorted(letters.near_readings(few, few, ~few)) == sorted(letters.readings(few))


# --- the owner's pictures ---------------------------------------------------------------------------------------------------------


@pytest.mark.owner_data  # reads the owner's browser pictures
def test_the_owner_s_browser_pictures():
    folder = data.data_folder() / "browser-check"
    true = {"20261205-170652": ("Dungeon", "Ant Tunnel I"), "20261205-211038": ("Dungeon", "Regular Sauna"), "20261205-223509": ("Dungeon", "Ant Tunnel IV"),
            "20261206-101629": ("Victoria Road", "Perion Weapon Store"), "20261206-105303": ("Hidden Street", "Monkey Swamp I"),
            "20261206-113129": ("Hidden Street", "Monkey Swamp I"), "20261206-114843": ("Victoria Road", "Kerning City")}
    paths = [(path, want) for name, want in true.items() for path in sorted((folder / name).glob("*.png"))]
    if not paths:
        pytest.skip("needs the project owner's browser pictures")
    for path, want in paths:
        assert title(analyse(cv2.imread(str(path)), [status_bar.EXTENSION, m.EXTENSION], browser=True)) == want, path
