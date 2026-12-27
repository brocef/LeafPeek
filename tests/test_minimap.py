"""The minimap's title: made pictures of every title, and the project owner's recordings (skipped without them)."""

from __future__ import annotations

import time
from dataclasses import replace
from pathlib import Path

import change_channel_screens
import cv2
import numpy as np
import pytest

from leafpeek import extend
from leafpeek.builtin import minimap
from leafpeek.builtin.gain_messages import font
from leafpeek.engine.analysis import analyse
from leafpeek.engine.glyphs import FONT_SETS, TEMPLATES, overlaid
from leafpeek.frames import data
from leafpeek.tables import maps, straight

WORLD = cv2.imread(str(TEMPLATES / "minimap-world.png"))
LETTER_GAP, SPACE_GAP = 2, 5  # in the full title: between most letters, and most words


def buttons(pixels, x, y, minus, plus):
    pixels[y:y + WORLD.shape[0], x:x + WORLD.shape[1]] = WORLD
    (mx, my), (px, py) = minimap.MINUS, minimap.PLUS
    pixels[y + my - 2:y + my + 3, x + mx - 2:x + mx + 3] = minus
    pixels[y + py - 2:y + py + 3, x + px - 2:x + px + 3] = plus


def bar(street, name, plus=minimap.GREY, spaced=False, colon_gap=None):
    """A picture with the minimized minimap: "Street: Name" on its grey bar, or "Street : Name" when `spaced`, as some streets are.
    `colon_gap` sets the empty columns between the street and the colon instead; the game's vary."""
    letters = font()
    head, tail = letters.draw(street + (" :" if spaced else ":")), letters.draw(name.replace("I", "l"))
    if colon_gap is not None:
        street_ink, colon = letters.draw(street.replace("I", "l")), letters.glyphs[":"].ink
        street_ink = street_ink[:, :np.flatnonzero(street_ink.any(axis=0))[-1] + 1]  # so that the gap is exactly `colon_gap`
        after = letters.glyphs[":"].after
        head = np.hstack([street_ink, np.zeros((11, colon_gap), bool), colon, np.zeros((11, after), bool)])
    ink = np.zeros((11, head.shape[1] + 2 + tail.shape[1]), bool)
    ink[:, :head.shape[1]] = head
    ink[:, head.shape[1] + 2:] = tail  # the name's first letter is 4 columns after the colon, as in the recordings
    pixels = np.zeros((300, 900, 3), np.uint8)
    left, y = 7, 5  # the street's first letter 7 columns into the bar
    x = left + ink.shape[1] + 40
    pixels[1:20, 1:x + 38] = 221
    pixels[y + 1:y + 12, left:left + ink.shape[1]][ink] = 0
    buttons(pixels, x, y, minimap.GREY, plus)
    return pixels


def placed(text, letter_gap=LETTER_GAP, space_gap=SPACE_GAP, font=None):
    """A full title's line and each letter's columns in it. Two letters of a word are as far apart as the font expects them, at
    least 1 column, or `letter_gap` where it expects nothing."""
    font = font or minimap.title_font()
    ink = np.zeros((minimap.LINE_ROWS, 600), bool)
    places, last = [], None
    for c in text:
        if c != " ":
            start = 0
            if last is not None:
                expected = None if last == " " else font.expected_gap(last, c)
                start = places[-1][1] + (space_gap if last == " " else letter_gap if expected is None else max(1, expected))
            places.append((start, start + font.letters[c].shape[1]))
            ink[:, start:places[-1][1]] = font.letters[c]
        last = c
    return ink[:, :places[-1][1]], places


def line(text, letter_gap=LETTER_GAP, space_gap=SPACE_GAP):
    return placed(text, letter_gap, space_gap)[0]


def full(street, name, panel=153, gaps=(LETTER_GAP, SPACE_GAP)):
    """A picture with the full minimap: the map's icon, then the street over the name."""
    top, bottom = line(street, *gaps), line(name, *gaps)
    pixels = np.zeros((300, 900, 3), np.uint8)
    left, y = 51, 7  # 8 columns after the icon's last dark column (6 after the reader's `left`), as in the recordings
    x = left + max(top.shape[1], bottom.shape[1]) + 10
    pixels[y + 18:y + 56, 44:x + minimap.RIGHT] = panel
    pixels[y + 19:y + 56, 8:44] = 0
    for ink, row in ((top, minimap.LINES[0]), (bottom, minimap.LINES[1])):
        pixels[y + row:y + row + minimap.LINE_ROWS, left:left + ink.shape[1]][ink] = 255
    buttons(pixels, x, y, minimap.BLUE, minimap.GREY)
    return pixels


def read(pixels):
    return analyse(pixels, [minimap.EXTENSION])["map"]


def drawable(letters, title):
    return set(title.replace(" ", "")) <= set(letters)


def test_every_title_on_the_bar_reads_back():
    letters = set(font().glyphs) | {"I"}
    titles = {(m.street, m.name) for m in maps.table() if drawable(letters, m.street + ": " + m.name)}
    assert len(titles) >= 358  # all but the one title with *, which the pixel letters do not have yet
    for street, name in titles:
        found = read(bar(street, name)).value
        assert (found.street, found.name) == (street, name)


def test_every_title_the_full_letters_cover_reads_back():
    letters = minimap.title_font().letters
    titles = {(m.street, m.name) for m in maps.table() if drawable(letters, m.street + m.name)}
    assert len(titles) >= 50  # the titles recorded so far teach these letters; more recordings cover more
    for street, name in titles:
        found = read(full(street, name)).value
        assert found is not None and (found.street, found.name) == (street, name), (street, name)


@pytest.mark.timing
def test_titles_read_back_when_every_gap_is_one_that_letters_and_words_share(monkeypatch):
    """A gap of 3 can be between two letters or two words, so each one doubles the readings; the table still settles them. With no
    pair's gap known, as for letters no picture showed side by side, all of them are allowed.
    The reading of all the titles is timed five times, after the first (unmeasured, which loads the letters and checks every
    title), and the fastest counts, so that a busy machine does not fail it by chance."""
    unmeasured = replace(minimap.title_font(), pair_gaps={}, word_pair_gaps={})
    monkeypatch.setattr(minimap, "title_font", lambda: unmeasured)
    letters = unmeasured.letters
    titles = sorted({(m.street, m.name) for m in maps.table() if drawable(letters, m.street + m.name)})
    pictures = [full(street, name, gaps=(3, 3)) for street, name in titles]
    for (street, name), pixels in zip(titles, pictures):
        found = read(pixels).value
        assert found is not None and (found.street, found.name) == (street, name), (street, name)
    fastest = float("inf")
    for _ in range(5):
        start = time.perf_counter()
        for pixels in pictures:
            read(pixels)
        fastest = min(fastest, time.perf_counter() - start)
    assert fastest / len(titles) < 0.05


def test_the_full_title_reads_on_any_panel():
    for panel in (120, 142, 153, 170):
        assert read(full("Dungeon", "Ant Tunnel IV", panel)).value.id == maps.titled("Dungeon", "Ant Tunnel IV")[0].id


def test_a_shared_title_gives_its_maps():
    ids = tuple(m.id for m in maps.titled("Hidden Street", "Coconut Harvest"))
    assert len(ids) == 3
    found = read(bar("Hidden Street", "Coconut Harvest")).value
    assert isinstance(found, minimap.MapTitle) and found.ids == ids and found.id is None


def test_states_and_reasons():
    assert read(np.zeros((300, 900, 3), np.uint8)).reason == "not_open"
    assert read(bar("Dungeon", "Regular Saunas")).reason == "not_in_table"
    assert read(bar("Dungeon", "Regular Sauna", plus=minimap.BLUE)).value.id == 10005002  # the "+" shows when it can be opened
    compact = bar("Dungeon", "Regular Sauna")
    x, y = minimap._world().places(compact)[0]
    buttons(compact, x, y, minimap.BLUE, minimap.BLUE)
    assert read(compact).reason == "no_name_shown"
    assert read(full("Dungeon", "Ant Tunnel VV")).reason == "not_in_table"


def test_a_covered_end_gives_no_map():
    """Another window over the end of the name: never the shorter title that is left, "Ant Tunnel I" or "Ant Tunnel II"."""
    for hidden in (4, 8):
        pixels = full("Dungeon", "Ant Tunnel III")
        x = minimap._world().places(pixels)[0][0]
        start = 52 + line("Ant Tunnel III").shape[1] - hidden
        pixels[7 + minimap.LINES[1] - 2:7 + 56, start:x + minimap.RIGHT] = 40
        assert read(pixels).value is None
        pixels = bar("Dungeon", "Ant Tunnel III")
        x = minimap._world().places(pixels)[0][0]
        start = 7 + font().draw("Dungeon:").shape[1] + 2 + font().draw("Ant Tunnel lll").shape[1] - hidden
        for cover in (40, 180, 255):  # a light one is not ink, so only the check after the name catches it
            covered = pixels.copy()
            covered[2:19, start:x - 29] = cover
            assert read(covered).value is None, cover


@pytest.mark.parametrize("street, name, kept", [("Dungeon", "Swampy Land in a Deep Forest", "Deep Forest"),
                                                ("Dungeon", "Deep Ant Tunnel I", "Ant Tunnel I")])
def test_a_covered_beginning_gives_no_map(street, name, kept):
    """A box over the first words of the name, ending between two words: never the shorter title that is left."""
    assert maps.titled(street, kept)
    for cover in (0, 40, 120, 153):  # 153 is the panel's own colour: only the rule on where a line begins catches it
        pixels = full(street, name)
        x = minimap._world().places(pixels)[0][0]
        covered_width = line(name).shape[1] - line(kept).shape[1] - 2
        pixels[7 + minimap.LINES[1] - 1:7 + minimap.LINES[1] + 12, 51:51 + covered_width] = cover
        assert read(pixels).value is None, cover
        pixels[7 + 19:7 + 56, 0:51 + covered_width] = 0  # a dark box over the icon too
        assert read(pixels).value is None, cover
    for cover in (40, 180, 255):
        pixels = bar(street, name)
        start = 7 + font().draw(street + ":").shape[1] + 2
        width = font().draw(name.replace("I", "l")).shape[1] - font().draw(kept.replace("I", "l")).shape[1] - 2
        pixels[2:19, start:start + width] = cover
        assert read(pixels).value is None, cover


def wreathed(pixels):
    """`full`'s picture with Forgotten Hollow's icon, whose frame has white pixels on its right edge and three just outside it."""
    cut = cv2.imread(str(Path(__file__).parent / "fixtures/windows/party-quest/minimap-title-174125.png"))[::2, ::2]
    pixels, icon = pixels.copy(), (slice(7 + minimap.ICON[0], 7 + minimap.ICON[0] + 33), slice(8, 45))
    pixels[7 + minimap.ICON[0]:7 + minimap.ICON[1], 8:45] = 153
    pixels[icon] = cut[icon]  # the button is 7 rows down in both
    return pixels


@pytest.mark.parametrize("street, name", [("Dungeon", "Deep Ant Tunnel I"), ("Hidden Street", "Monkey Swamp I"), ("Victoria Road", "Perion")])
def test_a_title_reads_beside_an_icon_with_white_on_its_dark_edge(street, name):
    found = read(wreathed(full(street, name))).value
    assert found is not None and (found.street, found.name) == (street, name)


def no_icon():
    """The own capture of Hidden Street, Marr's Forest, a map without an icon, cut from the panel's white left border on; here over scenery."""
    cut = cv2.imread(str(Path(__file__).parent / "fixtures/minimap-frame/no-icon-marrs-forest.png"))
    pixels = np.random.default_rng(4).integers(0, 255, (120, cut.shape[1] + 160, 3), np.uint8)
    pixels[3:3 + cut.shape[0], 100:100 + cut.shape[1]] = cut
    return pixels


def without_icon(street, name):
    """`full`'s picture of a map that has no icon: the panel's border stands 11 columns left of the ink, and nothing between them."""
    pixels = full(street, name)
    top, bottom = 7 + minimap.ICON[0] - 1, 7 + minimap.ICON[1]
    pixels[top:bottom, :51 - 11] = 30  # dark scenery, as dark as an icon's frame
    pixels[top:bottom, 40:51] = 153
    pixels[top:bottom, 40], pixels[top:bottom, 41] = 255, (153, 119, 85)
    return pixels


def test_the_title_of_a_map_without_an_icon_reads():
    found = read(no_icon()).value
    assert found is not None and (found.street, found.name) == ("Hidden Street", "Marr's Forest")


def test_every_title_reads_without_an_icon_too():
    letters = minimap.title_font().letters
    titles = {(m.street, m.name) for m in maps.table() if drawable(letters, m.street + m.name)}
    for street, name in titles:
        found = read(without_icon(street, name)).value
        assert found is not None and (found.street, found.name) == (street, name), (street, name)


@pytest.mark.parametrize("cover", [0, 40, 153, 255])
def test_a_box_over_the_beginning_of_a_title_without_an_icon_gives_no_map(cover):
    """"Deep Ant Tunnel I" must not read as "Ant Tunnel I", wherever the box begins and however high it is."""
    whole = without_icon("Dungeon", "Deep Ant Tunnel I")
    end = 51 + line("Deep Ant Tunnel I").shape[1] - line("Ant Tunnel I").shape[1] - 2
    for left in (20, 38, 40, 41, 42, 46, 49, 51):
        for top in range(7 + minimap.ICON[0], 7 + minimap.LINES[1] + 1, 3):
            for bottom in range(7 + minimap.LINES[1] + minimap.LINE_ROWS, 7 + minimap.ICON[1] + 1, 2):
                for right in range(end - 6, end + 1):
                    covered = whole.copy()
                    covered[top:bottom, left:right] = cover
                    assert read(covered).value is None, (left, right, top, bottom)


@pytest.mark.parametrize("cover", [(153, 153, 153), (60, 60, 60), (255, 255, 255)])
@pytest.mark.parametrize("covered", [44, 51])
def test_a_covered_icon_is_not_a_map_without_one(cover, covered):
    """The border stands where it does beside an icon, 7 columns before it."""
    pixels = full("Dungeon", "Ant Tunnel IV")
    rows = slice(7 + minimap.ICON[0] - 1, 7 + minimap.ICON[1])
    pixels[rows, 1:8] = 153
    pixels[rows, 1], pixels[rows, 2] = 255, (153, 119, 85)
    assert read(pixels).value.name == "Ant Tunnel IV"
    pixels[rows, 8:covered] = cover
    assert read(pixels).value is None


@pytest.mark.parametrize("spoil", [lambda p: p[40:44, 100:102].fill(90), lambda p: p[30:33, 105:108].fill(90), lambda p: p[24:60, 101].fill(120)], ids=["border", "between", "dark column"])
def test_a_title_without_an_icon_needs_the_whole_border_and_a_bare_panel_after_it(spoil):
    pixels = no_icon()
    spoil(pixels)
    assert read(pixels).reason == "unreadable"


@pytest.mark.parametrize("stage, id, letters", [("1st Stage", 80000000, "crossover"), ("1st Stage", 80000000, "windows"), ("Last Stage", 80000400, "crossover")])
def test_the_titles_of_kerning_city_s_party_quest_read(stage, id, letters):
    """No picture of them exists. Party Quester has a card in these two stages."""
    with extend._reading_as(False, letters):
        pixels = full("Hidden Street", f"1st Accompaniment <{stage}>")
    assert analyse(pixels, [minimap.EXTENSION], font_set=letters)["map"].value.id == id


@pytest.mark.parametrize("cover", [0, 40, 153, 255])
@pytest.mark.parametrize("icon", [lambda pixels: pixels, wreathed], ids=["plain", "wreath"])
def test_a_box_of_any_height_over_the_beginning_never_leaves_a_shorter_title(icon, cover):
    """From the icon's last columns, or from right of it, to the end of the first word: a dark box can look like more of the icon's
    frame. "Deep Ant Tunnel I" must not read as "Ant Tunnel I"."""
    pixels = icon(full("Dungeon", "Deep Ant Tunnel I"))
    end = 51 + line("Deep Ant Tunnel I").shape[1] - line("Ant Tunnel I").shape[1] - 2
    for left in (40, 44, 46):
        for top in range(7 + minimap.ICON[0], 7 + minimap.LINES[1] + 1, 3):
            for bottom in range(7 + minimap.LINES[1] + minimap.LINE_ROWS, 7 + minimap.ICON[1] + 1, 2):
                for right in range(end - 6, end + 1):
                    covered = pixels.copy()
                    covered[top:bottom, left:right] = cover
                    assert read(covered).value is None, (left, right, top, bottom)


@pytest.mark.parametrize("name, shorter", [("East Rocky Mountain VII", "East Rocky Mountain VI"),
                                           ("Tree Dungeon, Forest Up North VII", "Tree Dungeon, Forest Up North VI"),
                                           ("Tree Dungeon, Forest Up North VIII", "Tree Dungeon, Forest Up North VII")])
def test_a_hidden_i_after_a_v_gives_no_map(name, shorter):
    """V and I are 1 column apart, so hiding the first I leaves 4 columns: a gap the digit 1 also has, but V and I do not."""
    assert maps.titled("Victoria Road", shorter)
    pixels = full("Victoria Road", name)
    assert read(pixels).value.name == name
    start, end = placed(name)[1][name.replace(" ", "").index("V") + 1]
    for cover in (153, 150, 120):  # the panel's own colour, and darker ones that are not ink either
        covered = pixels.copy()
        covered[7 + minimap.LINES[1]:7 + minimap.LINES[1] + minimap.LINE_ROWS, 51 + start:51 + end] = cover
        assert read(covered).value is None, cover


@pytest.mark.parametrize("font_set", FONT_SETS)
def test_no_name_with_letters_hidden_inside_it_reads_as_another(font_set):
    """Every run of letters inside every name of the table, hidden by something that is not ink."""
    font = minimap.TitleFont.parse(overlaid("minimap", font_set))
    names = {straight(m.name) for m in maps.table()}
    letters_only = {n.replace(" ", "").replace("l", "I") for n in names}
    tried = 0
    for name in sorted(names):
        letters = name.replace(" ", "")
        if not set(letters) <= set(font.letters):
            continue
        ink, places = placed(name, min(font.letter_gaps), max(font.space_gaps), font)
        for i in range(1, len(letters)):
            for j in range(i + 1, len(letters)):
                if (letters[:i] + letters[j:]).replace("l", "I") not in letters_only:
                    continue  # what is left is no name, whatever the gaps
                hidden = ink.copy()
                hidden[:, places[i][0]:places[j - 1][1]] = False
                assert set(font.fitting(font.readings(hidden) or [], names)) <= {name}, (name, letters[i:j])
                tried += 1
    assert tried >= {"crossover": 100, "windows": 1}[font_set]


def stroke_font(pair_gaps, word_pair_gaps=None):
    """Four letters, each one column wide and unlike the others, that may be 1 to 4 columns apart."""
    letters = {c: np.arange(minimap.LINE_ROWS)[:, None] <= n for n, c in enumerate("abcd")}
    return minimap.TitleFont(letters, frozenset({1, 2, 3, 4}), frozenset({5, 6}), pair_gaps, word_pair_gaps or {})


def apart(font, first, second, gap):
    return np.hstack([font.letters[first], np.zeros((minimap.LINE_ROWS, gap), bool), font.letters[second]])


def widest_read(font, first, second):
    return max(g for g in (1, 2, 3, 4) if font.fitting(font.readings(apart(font, first, second, g)), [first + second]))


def test_a_measured_pair_is_read_up_to_its_gap_and_no_wider():
    font = stroke_font({"ab": 2})
    assert widest_read(font, "a", "b") == 2
    assert font.fitting(font.readings(apart(font, "a", "b", 1)), ["ab"]) == ["ab"]  # something hidden only ever widens a gap


def test_a_pair_never_measured_is_held_to_the_gap_the_others_settle():
    """a-d is a-b less c-b plus c-d; b-a is settled by nothing, so any gap letters can have is allowed."""
    font = stroke_font({"ab": 3, "cb": 2, "cd": 1})
    assert font.expected_gap("a", "d") == 2 and widest_read(font, "a", "d") == 2
    assert font.expected_gap("b", "a") is None and widest_read(font, "b", "a") == 4
    apart_groups = stroke_font({"ab": 3, "cd": 1})  # nothing links the two pairs
    assert apart_groups.expected_gap("a", "d") is None and widest_read(apart_groups, "a", "d") == 4


def test_gaps_between_words_settle_pairs_only_when_they_settle_the_space():
    font = stroke_font({"ab": 2, "cb": 2, "cd": 2}, {"ad": 5})
    assert font.expected_gap("a", "d") == 2  # so the space is 3 wide
    linked = stroke_font({"ab": 2, "cb": 2, "cd": 2, "da": 1}, {"ad": 5, "bd": 6})
    assert linked.expected_gap("b", "d") == 3 and linked.expected_gap("b", "a") is None
    unsettled = stroke_font({"ab": 2}, {"cb": 5})  # the space can be any width, so c-b inside a word is not known
    assert unsettled.expected_gap("c", "b") is None and unsettled.expected_gap("a", "b") == 2


def test_the_mac_s_measured_gaps_settle_v_before_i():
    font = minimap.TitleFont.parse(overlaid("minimap", "crossover"))
    assert "VI" not in font.pair_gaps and font.expected_gap("V", "I") == 1
    assert len(font.pair_gaps) >= 170 and set(font.pair_gaps.values()) <= font.letter_gaps
    assert all(font.expected_gap(*pair) == gap for pair, gap in font.pair_gaps.items())


# The project owner's recordings, and what each shows: (frames, title), with None for the street and name when no name is shown
RECORDED = {
    "sweatbottom-shop": [(None, ("Dungeon", "Regular Sauna"))],
    "auto-session-20261204-105026": [(None, ("Dungeon", "Regular Sauna"))],
    "sizes-lg-2026-12-03": [(None, ("Dungeon", "Regular Sauna"))],
    "auto-level-up-20261205-121803": [(None, ("Dungeon", "Ant Tunnel IV"))],
    "auto-level-up-20261206-012118": [(None, ("Hidden Street", "Monkey Swamp I"))],
    "auto-new-level-digit-20261206-003202": [((1, 62), ("Hidden Street", "Monkey Swamp I")), ((66, 74), ("Victoria Road", "Kerning City"))],
    "gains-2560": [(None, ("Dungeon", "Ant Tunnel IV"))],
    "gains-bright-2": [((1, 161), ("Warning Street", "Perion Dungeon Entrance")), ((165, 360), ("Dungeon", "Deep Forest"))],
    "gains-bright": [((1, 39), ("Victoria Road", "Perion")), ((43, 203), ("Warning Street", "Deep Valley I")),
                     ((208, 360), ("Warning Street", "Deep Valley II"))],
    "gameplay-2026-12-03": [((1, 166), ("Dungeon", "Ant Tunnel IV")), ((167, 2000), None)],
    "level-up-41-to-42": [(None, ("Hidden Street", "Land of Wild Boar"))],
    "m0-p2-1366-sharp-2026-12-03": [(None, ("Hidden Street", "Free Market <3>"))],
    "own-shop-open": [(None, ("Hidden Street", "Free Market <3>"))],  # a blurred recording: nothing is read, and nothing wrong
    # Single pictures saved with the overlay's Capture button (2026-12-07), full and minimized; None is the compact minimap.
    "capture-20261207-102234": [(None, ('Hidden Street', 'Free Market <1>'))],
    "capture-20261207-102237": [(None, None)],
    "capture-20261207-102238": [(None, ('Hidden Street', 'Free Market <1>'))],
    "capture-20261207-102249": [(None, ('Hidden Street', 'Free Market <2>'))],
    "capture-20261207-102256": [(None, ('Hidden Street', 'Free Market <4>'))],
    "capture-20261207-102303": [(None, ('Hidden Street', 'Free Market <10>'))],
    "capture-20261207-102304": [(None, None)],
    "capture-20261207-102305": [(None, ('Hidden Street', 'Free Market <10>'))],
    "capture-20261207-102610": [(None, ('Victoria Road', 'The Tree Tunnel At the Forest Up North'))],
    "capture-20261207-102719": [(None, ('Victoria Road', 'Tree Dungeon, Forest Up North IX'))],
    "capture-20261207-102722": [(None, ('Victoria Road', 'Tree Dungeon, Forest Up North IX'))],
    "capture-20261207-102724": [(None, None)],
    "capture-20261207-102854": [(None, ('Victoria Road', 'Excavation Site I'))],
    "capture-20261207-102942": [(None, ('Victoria Road', 'Excavation Site <Camp>'))],
    "capture-20261207-102945": [(None, ('Victoria Road', 'Excavation Site <Camp>'))],
    "capture-20261207-103151": [(None, ('Victoria Road', 'Remains <Tomb> I'))],
    "capture-20261207-113546": [(None, ('Hidden Street', 'Free Market <8>'))],
    "capture-20261207-113550": [(None, ('Hidden Street', 'Free Market <8>'))],
    "capture-20261207-113556": [(None, ('Hidden Street', 'Free Market <9>'))],
    "capture-20261207-113558": [(None, ('Hidden Street', 'Free Market <9>'))],
    "capture-20261207-113608": [(None, ('Hidden Street', 'Free Market <7>'))],
    "capture-20261207-113610": [(None, ('Hidden Street', 'Free Market <7>'))],
    "capture-20261207-113621": [(None, ('Hidden Street', 'Free Market <16>'))],
    "capture-20261207-113624": [(None, ('Hidden Street', 'Free Market <16>'))],
    "capture-20261207-113633": [(None, ('Hidden Street', 'Free Market <15>'))],
    "capture-20261207-113634": [(None, ('Hidden Street', 'Free Market <15>'))],
    "capture-20261207-113924": [(None, ('Victoria Road', 'Henesys Town Hall'))],
    "capture-20261207-113927": [(None, ('Victoria Road', 'Henesys Town Hall'))],
    "capture-20261207-114016": [(None, ('Victoria Road', 'Yellow Mushroom House'))],
    "capture-20261207-114409": [(None, ('Florina Road', 'A Look-Out Shed Around the Beach'))],
    "capture-20261207-114412": [(None, ('Florina Road', 'A Look-Out Shed Around the Beach'))],
    "capture-20261208-095459": [(None, ('Victoria Road', "The Entrance of Golem's Temple"))],  # full title: G and '
    "capture-20261208-095502": [(None, ('Victoria Road', "The Entrance of Golem's Temple"))],  # minimized bar
    "m0-kill-2026-12-02": [(None, ("Dungeon", "Ant Tunnel IV"))],
}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("name", sorted(RECORDED))
def test_recordings(name):
    recording = data.recording_path(name)
    if not recording.exists():
        pytest.skip("needs the project owner's recordings")
    read_any = False
    for path in sorted((recording / "frames").glob("*.png"))[::3]:
        number = int(path.stem)
        expected = next((t for frames, t in RECORDED[name] if frames is None or frames[0] <= number <= frames[1]), ...)
        found = read(cv2.imread(str(path)))
        if expected is None:
            assert found.reason == "no_name_shown", path
        elif found.value is not None:
            assert (found.value.street, found.value.name) == expected, path
            read_any = True
    if name not in ("own-shop-open", "m0-kill-2026-12-02") and any(t is not None for _, t in RECORDED[name]):  # blurred; a compact one has no name
        assert read_any


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.timing
def test_speed():
    """The fastest of five readings of the pictures, after one unmeasured reading of the first, which loads the letters."""
    recording = data.recording_path("level-up-41-to-42")
    if not recording.exists():
        pytest.skip("needs the project owner's recordings")
    pictures = [cv2.imread(str(p)) for p in sorted((recording / "frames").glob("*.png"))[::10]]
    read(pictures[0])
    fastest = float("inf")
    for _ in range(5):
        start = time.perf_counter()
        for pixels in pictures:
            read(pixels)
        fastest = min(fastest, time.perf_counter() - start)
    assert fastest / len(pictures) < 0.005


def test_letters_that_could_be_two_titles_give_none():
    """No two titles in the table look alike today, but a reading that could be either is never settled by a guess."""
    assert minimap._titled(["Dungeon"], ["Ant Tunnel I", "Ant Tunnel II"]).reason == "unreadable"
    assert minimap._titled(["Dungeon"], ["Ant Tunnel II", "Ant Tunnel Il"]).value.name == "Ant Tunnel II"  # one spelling only is a title


def test_no_street_ends_with_another():
    """Both readers rely on this: a cover over the start of both lines could otherwise leave another real street."""
    streets = {m.street for m in maps.table()}
    assert not [(a, b) for a in streets for b in streets if a != b and a.endswith(b)]


def test_too_many_readings_give_none():
    """A letter in two pieces that each read as another letter: with seven of them there are 128 readings, and the search stops at 64.
    The true one may be among those left out, so the line is not read."""
    stroke = np.ones((minimap.LINE_ROWS, 1), bool)
    h = np.hstack([stroke, np.zeros((minimap.LINE_ROWS, 2), bool), stroke])
    letters = minimap.TitleFont({"H": h, "l": stroke}, frozenset({2}), frozenset({5}))
    ink = np.hstack([np.hstack([h, np.zeros((minimap.LINE_ROWS, 2), bool)]) for _ in range(7)])[:, :-2]
    assert letters.readings(ink) is None
    assert letters.readings(ink[:, :4 * 6 - 2])  # four of them: 16 readings


def test_too_many_readings_on_the_bar_give_none(monkeypatch):
    """Readings that begin with a space are dropped after the search; the count that stops the search is taken before that."""
    real = font()

    class Many:
        glyphs = real.glyphs

        def texts(self, ink, start=None, limit=None):
            true = real.texts(ink, start=start, limit=limit)
            return true + [" " + t for t in true for _ in range(limit)][:limit - len(true)]

    monkeypatch.setattr(minimap, "font", lambda: Many())
    assert read(bar("Dungeon", "Regular Sauna")).reason == "unreadable"


@pytest.mark.parametrize("street, name", [("Victoria Road", "Kerning City"), ("Hidden Street", "Monkey Swamp I"), ("Dungeon", "Ant Tunnel IV")])
def test_a_street_with_a_space_before_the_colon_is_read(street, name):
    found = read(bar(street, name, spaced=True))
    assert (found.value.street, found.value.name) == (street, name)


def test_no_street_is_another_followed_by_more_words():
    """The bar drops spaces after the street ("Victoria Road :"), so a cover over a street's last words, leaving spaces, must not
    leave another real street."""
    streets = {m.street for m in maps.table()}
    assert not [(a, b) for a in streets for b in streets if b.startswith(a + " ")]


@pytest.mark.parametrize("gap", [2, 3, 4, 5, 7])
def test_the_gap_before_the_bar_s_colon_may_vary(gap):
    found = read(bar("Florina Road", "A Look-Out Shed Around the Beach", colon_gap=gap))
    assert (found.value.street, found.value.name) == ("Florina Road", "A Look-Out Shed Around the Beach")


def test_a_gap_before_the_colon_wider_than_any_seen_is_not_read():
    assert read(bar("Florina Road", "A Look-Out Shed Around the Beach", colon_gap=minimap.COLON_GAP + 1)).reason == "unreadable"


def test_no_street_begins_with_another():
    """The bar reads the street up to its last ink, whatever the gap before the colon, so a cover over a street's end must not leave
    another real street."""
    streets = {m.street for m in maps.table()}
    assert not [(a, b) for a in streets for b in streets if a != b and b.startswith(a)]


def paired(letters, pair):
    """The letters with one more entry: the pair's two letters drawn touching, with no empty column between them."""
    return {**letters, pair: np.hstack([letters[pair[0]], letters[pair[1]]])}


def drawn(text, letters, letter_gap=LETTER_GAP, space_gap=SPACE_GAP):
    """A line's ink, each entry of two characters used wherever the text has it (so its letters touch)."""
    pieces, i = [], 0
    while i < len(text):
        if text[i] == " ":
            pieces.append(np.zeros((minimap.LINE_ROWS, space_gap - letter_gap), bool))
            i += 1
            continue
        c = text[i:i + 2] if text[i:i + 2] in letters else text[i]
        pieces += [letters[c], np.zeros((minimap.LINE_ROWS, letter_gap), bool)]
        i += len(c)
    return np.hstack(pieces)[:, :-letter_gap]


def pair_font(*pairs, without=()):
    font = minimap.title_font()
    letters = dict(font.letters)
    for pair in pairs:
        letters = paired(letters, pair)
    letters = {c: g for c, g in letters.items() if c not in without}
    return minimap.TitleFont(letters, font.letter_gaps, font.space_gaps)


def test_an_entry_of_two_characters_reads_its_titles():
    """On Windows the W and a of "Warning" touch: one entry of two characters reads them, with no gap between its letters."""
    letters = pair_font("Wa", without="W")
    ink = drawn("Warning Street", letters.letters)
    readings = letters.readings(ink)
    assert ("Warning Street" in letters.fitting(readings, ["Warning Street", "W arning Street"]))
    assert letters.fitting(readings, ["W arning Street"]) == []  # no space can be inside the pair
    assert all(gaps[0] is None for text, gaps in readings if text.startswith("Wa"))


def test_a_title_with_a_touching_pair_reads_on_the_full_minimap(monkeypatch):
    letters = pair_font("Wa", "Vi", without="WV")
    y = 7  # as `full` places the title
    pictures = {}
    for street, name in (("Warning Street", "The Swamp of Despair I"), ("Victoria Road", "Perion Street Corner")):
        pixels = full(street, name)  # with the letters apart, redrawn below with the pairs touching
        for text, row in ((street, minimap.LINES[0]), (name, minimap.LINES[1])):
            pixels[y + row:y + row + minimap.LINE_ROWS, 51:51 + line(text).shape[1]] = 153
            ink = drawn(text, letters.letters)
            pixels[y + row:y + row + minimap.LINE_ROWS, 51:51 + ink.shape[1]][ink] = 255
        pictures[street, name] = pixels
    monkeypatch.setattr(minimap, "title_font", lambda: letters)
    for (street, name), pixels in pictures.items():
        found = read(pixels).value
        assert found is not None and (found.street, found.name) == (street, name)


def test_a_touching_pair_and_its_two_letters_apart_each_read_only_as_themselves():
    """Entries match whole pieces, and pieces are at least one empty column apart: the pair never reads as its letters apart, nor
    its letters apart as the pair."""
    letters = pair_font("Wa")
    touching = drawn("Warning", letters.letters)
    apart = drawn("Warning", minimap.title_font().letters)
    assert [gaps[0] for _, gaps in letters.readings(touching)] == [None]
    assert None not in {gaps[0] for _, gaps in letters.readings(apart)}
    assert letters.fitting(letters.readings(touching), ["Warning"]) == ["Warning"]
    assert letters.fitting(letters.readings(apart), ["Warning"]) == ["Warning"]
    assert pair_font("Wa", without="Wa").readings(apart) == []
    assert pair_font(without="").readings(touching) == []


def test_a_pair_s_letters_are_compared_through_alike():
    """I and l have the same ink in the title letters, so I stands for both; a pair holding l is compared the same way."""
    letters = pair_font("Wl", without="W")
    ink = drawn("Wl Street", letters.letters)
    assert letters.fitting(letters.readings(ink), ["Wl Street"]) == ["Wl Street"]


def test_the_minimap_s_edge_is_the_world_button_s_x_plus_40():
    """The new overlay layout's criterion 15: where the minimap ends, from the WORLD button the reader already finds, in pixels of
    the interface from its area's left edge; none, with the reason not_open, where it gives no map because the button is not found."""
    for pixels in (bar("Dungeon", "Regular Sauna"), full("Dungeon", "Ant Tunnel IV")):
        x, _ = minimap._world().places(pixels)[0]
        found = analyse(pixels, [minimap.EXTENSION])
        assert found["minimap_edge"].value == x + 40 and found["map"].value is not None
    nothing = analyse(np.zeros((300, 900, 3), np.uint8), [minimap.EXTENSION])
    assert nothing["minimap_edge"].value is None and nothing["minimap_edge"].reason == "not_open" and nothing["map"].reason == "not_open"
    assert minimap.MinimapReader.produces == ("map", "minimap_edge", "minimap_bottom")  # the map first: an area's reason is the first output's
    assert all(d.announced is False for d in minimap.EXTENSION.values if d.name != "map")


# An announcement across the top halves the brightness of the picture's first rows, and with them the minimap's buttons (work item
# 2026-12-06-detect-the-server-and-channel-from-the-change-channel-window-..., part B)

ANNOUNCED = 23  # rows it darkens; a full title stands below them


def announced(pixels):
    pixels = pixels.copy()
    pixels[:ANNOUNCED] //= 2
    return pixels


def test_an_announcement_hides_neither_the_map_nor_the_minimap_s_edge():
    pixels = full("Dungeon", "Ant Tunnel IV")
    before, found = (analyse(one, [minimap.EXTENSION]) for one in (pixels, announced(pixels)))
    assert found == before and found["map"].value.name == "Ant Tunnel IV"


def test_under_an_announcement_the_bar_s_name_is_not_read_but_its_edge_is():
    pixels = bar("Dungeon", "Regular Sauna")
    before, found = (analyse(one, [minimap.EXTENSION]) for one in (pixels, announced(pixels)))
    assert found["map"].reason == "unreadable" and found["minimap_edge"] == before["minimap_edge"]


def test_under_an_announcement_the_compact_minimap_has_no_name():
    pixels = full("Dungeon", "Ant Tunnel IV")
    buttons(pixels, *minimap._world().places(pixels)[0], minimap.BLUE, minimap.BLUE)
    assert read(announced(pixels)).reason == "no_name_shown"


def test_a_whole_picture_at_half_its_brightness_gives_no_map():
    """As the screen fades on the way to another map."""
    assert read(full("Dungeon", "Ant Tunnel IV") // 2).value is None


def test_buttons_of_which_only_one_is_dark_give_no_map():
    pixels = announced(full("Dungeon", "Ant Tunnel IV"))
    x, y = minimap._dark_world().places(pixels)[0]
    across, down = minimap.MINUS
    pixels[y + down - 2:y + down + 3, x + across - 2:x + across + 3] = minimap.BLUE
    assert read(pixels).reason == "unreadable"


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_map_in_every_bright_picture_of_the_change_of_channel():
    """An announcement ran all the while."""
    found = [read(cv2.imread(str(path))).value for path in change_channel_screens.frames()]
    assert {n for n, one in enumerate(found) if one is None} == change_channel_screens.DARK
    assert {(one.street, one.name) for one in found if one is not None} == {("Victoria Road", "Perion")}


@pytest.mark.parametrize("street, name", [("Victoria Road", "Perion"), ("Dungeon", "Ant Tunnel III")])
def test_the_pointer_s_hand_on_the_title_never_makes_another_name(street, name):
    """The channel is kept when the map's name is another one than before, so a name misread under the hand would keep an old channel. Over the middle no name reads."""
    pixels, hand = full(street, name), cv2.imread(str(TEMPLATES / "pointer-hand" / "pointing.png"), cv2.IMREAD_UNCHANGED)
    solid = hand[..., 3] > 0
    right, found = minimap._world().places(pixels)[0][0] + 40, []
    for y in range(0, 64, 3):
        for x in range(30, right, 3):
            covered = pixels.copy()
            covered[y:y + solid.shape[0], x:x + solid.shape[1]][solid] = hand[..., :3][solid]
            value = read(covered).value
            assert value is None or (value.street, value.name) == (street, name), (x, y)
            found.append(value is None)
    assert 50 < sum(found) < len(found)
