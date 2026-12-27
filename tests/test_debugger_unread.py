"""What the Debugger says of each part that does not read: an outline, a line beside it, and the same line in its panel (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, criterion 12). The parts come from the readers
themselves, over the made-up pictures of test_unread.py, or are made here where only their number or their place matters."""

from __future__ import annotations

import re
import sys
from dataclasses import replace
from itertools import combinations, product
from pathlib import Path

import cv2
import numpy as np
import pytest

import fakes
from leafpeek import extend
from leafpeek.builtin import descriptions as d, player_shop
from leafpeek.engine.analysis import analyse
from leafpeek.host.plugins import Drawing, Manifest, areas_for_plugins, plain, unread_for_plugins
from leafpeek.plugin import Area, Box, Plugin, Row, State, Text, Unread, Value
from leafpeek.plugins.debugger import main, unread as words
from on_overlay import on_display
from test_debugger import GROUPS, KEY, SHOP_AREA, SIX_ROWS, _covered, drawn, fresh  # noqa: F401 - `fresh` is a fixture
from test_descriptions_browser import AT, ground, pair, piece, put
from test_remembered_on_real_pictures import COVERED
from chrome_like import through_browser
from test_descriptions import equipment, picture
from test_shop_in_stock_rows import halved, window_with
from test_unread import LIST, at_the_bottom, first_ink, number_of, shown, two_lines

SIZE = 1280, 720  # of the made-up game, in pixels of its interface


@pytest.fixture(autouse=True)
def windows_letters():
    with extend._reading_as(False, "windows"):
        yield


def state_of(pixels, time=1.0, end=SIZE, letters="windows"):
    """What the plugin gets of a picture with item details. `end`: how far the areas go, which is all that a plugin knows of the picture's size."""
    areas, unread = {}, []
    readings = analyse(pixels.copy(), [d.EXTENSION], areas, font_set=letters, unread=unread)
    values = {name: Value(plain(one.value), time, True) for name, one in readings.items() if one.value is not None}
    known = {name: Area(**one) for name, one in plain(areas_for_plugins(areas)).items()} | {"gain_lines": Area(end[0] - 200, end[1] - 100, 200, 100, "", 1)}
    return State(time, values, known, 1, picture_time=time, unread=tuple(map(Unread.of, unread_for_plugins(unread))))


def said_of(state):
    """The lines on the game, those of the panel, and the outlines in red."""
    items = on_display(main.unread(state))
    return ([one.text for one in items if isinstance(one, Text) and len(one.text) > 3], [one.parts[0] for one in items if isinstance(one, Row)],
            [(one.x, one.y, one.width, one.height) for one in items if isinstance(one, Box) and one.colour == main.RED])


# --- what it says itself, so that LeafPeek's own line does not (docs/plugins.md, "Saying yourself what does not read") ---------------


def marked_rows(state):
    """The Debugger's real drawing after the host has checked it, and the codes and facts that each marked row of its panel tells of."""
    made = Plugin()
    made.draw(lambda _: [one for some in main.placed(state) for one in some])
    drawing = Drawing.of(made.drawing(state), Manifest.read(Path(main.__file__).parent).groups)
    return [(drawing.panel[at], told) for at, told in drawing.explains.items()]


def told_of(state):
    """By the group, the parts that the Debugger says it tells of, by their reader, part and code."""
    found = {}
    for its, told in marked_rows(state):
        assert list(its["when"].values()) == [True]
        found.setdefault(*its["when"], set()).update(one[:3] for one in told)
    return found


@pytest.mark.parametrize("part, code", [(part, code) for part, codes in d.REASONS.parts.items() for code in codes])
def test_it_tells_of_each_part_of_the_item_details(part, code):
    one = Unread("descriptions", part, code, {"box": 1}, None)
    assert told_of(State(1.0, {}, {}, unread=(one, replace(one, facts={"box": 2})))) == {"descriptions": {("descriptions", part, code)}}


def test_it_tells_of_each_row_of_a_shop_and_of_a_reader_of_others_in_their_groups():
    rows = [Unread("player_shop", "row", code, {"row": n}, (10, 40 * n, 200, 36)) for n, code in enumerate(("covered", "in_view", "in_view", "perhaps_covered"), 1)]
    assert told_of(State(1.0, {}, {}, unread=(*rows, Unread("somebody.quests", "step", "torn", {}, None)))) == {
        "player_shops": {("player_shop", "row", code) for code in ("covered", "in_view", "perhaps_covered")}, "read_areas": {("somebody.quests", "step", "torn")}}


def test_each_line_of_the_panel_tells_only_of_the_parts_that_it_names():
    """Two rows of a shop with one code can stand in two lines, one of them behind "N more"."""
    rows = [Unread("player_shop", "row", code, {"row": n, "price": price}, (10, 40 * n, 200, 36))
            for n, (code, price) in enumerate((("covered", "read"), ("in_view", "read"), ("perhaps_covered", "read"), ("in_view", "not_read"), ("in_view", "read")), 1)]
    told = {panel["pieces"][0]["text"].split(":")[0]: its for panel, its in marked_rows(State(1.0, {}, {}, unread=tuple(rows)))}
    of = lambda code, *numbers: {("player_shop", "row", code, (("row", n),)) for n in numbers}  # noqa: E731
    assert told == {"row ?+1": of("covered", 1), "rows ?+2 and ?+5": of("in_view", 2, 5), "row ?+3": of("perhaps_covered", 3), "row ?+4": of("in_view", 4)}
    stats = [Unread("descriptions", "stat", "value_unread", {"box": 1, "line": n, "stat": stat}, (10, 40 * n, 200, 18)) for n, stat in ((2, "STR"), (3, "DEX"))]
    (line, its), = marked_rows(State(1.0, {}, {}, unread=tuple(stats)))  # one line names both
    assert its == {("descriptions", "stat", "value_unread", (("box", 1), ("stat", stat))) for stat in ("STR", "DEX")} and {"STR", "DEX"} <= set(re.findall(r"\w+", line["pieces"][0]["text"]))


def test_it_does_not_tell_of_the_parts_for_which_it_had_no_room():
    many = tuple(Unread("somebody.quests", f"step_{n}", "torn", {f"fact_{k}": k for k in range(20)}, None) for n in range(200))
    told = told_of(State(1.0, {}, {}, unread=many))["read_areas"]
    assert 0 < len(told) < 200 and ("somebody.quests", "step_199", "torn") not in told


# --- the words ---------------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("part, code", [(part, code) for part, codes in d.REASONS.parts.items() for code in codes])
def test_each_code_of_the_item_descriptions_has_words(part, code):
    """And a new one must get some: the general words do not say why."""
    one = Unread("descriptions", part, code, {"box": 1, "line": 4, "lines": 5, "read": 3, "need": "level"}, None)
    line, = words.said([one])
    assert line.words != words._other([one]) and code not in line.words and line.code == f"{part} {code}"


@pytest.mark.parametrize("code", player_shop.REASONS.parts["row"])
def test_each_code_of_a_shop_s_row_has_words(code):
    assert code == "covered" or code not in words.row_words(Unread("player_shop", "row", code, {"row": 1}, None))


@pytest.mark.parametrize("code, facts, said", [
    ("covered", {"name": "not_read", "price": "not_read"}, "covered, nothing read"),
    ("covered", {"name": "read", "price": "not_read"}, "covered: name read, price not read"),
    ("covered", {"name": "read", "price": "read", "count": "not_read"}, "covered: name and price read, count not read"),
    ("in_view", {"name": "not_known", "price": "read"}, "in plain view, but not read: name fits no item, or several, price read"),
    ("perhaps_covered", {"name": "not_read", "price": "not_read"}, "not read, perhaps covered: name and price not read"),
    ("covered", {}, "covered"),
])
def test_a_row_says_how_far_the_reading_came(code, facts, said):
    assert words.row_words(Unread("player_shop", "row", code, {"row": 2, **facts}, None)) == said


# --- the words against what the reader saw: a picture for each code -------------------------------------------------------------------

DEX = 1  # the line of "DEX" in Green Napoleon, from 0
STAT_LINE = "line 2 (DEX) of 5 found: "


def without(*colours, line=DEX):
    """The description with none of these colours in one of its lines."""
    def change(ink, _, tops):
        part = ink[tops[line]:tops[line] + d.HEIGHT, 8:d.WIDTH]
        for colour in colours:
            part[(part == colour).all(-1)] = 0
    return shown(change)


def other_value(ink, _, tops):
    """The value "+3" in place of "+4", before "(3 +1)": everything reads, and does not add up."""
    part, other = (ink[tops[n]:tops[n] + d.HEIGHT, 8:d.WIDTH] for n in (DEX, 3))
    (its, theirs) = (d._parts(one)[1] for one in (part, other))
    value = other[:, theirs[0]:theirs[-1] + 1].copy()
    part[:, its[0]:its[-1] + 1] = 0
    part[:, its[-1] + 1 - value.shape[1]:its[-1] + 1] = value


def no_type(ink, _, tops):
    ink[tops[0]:tops[0] + d.HEIGHT] = ink[tops[1]:tops[1] + d.HEIGHT].copy()


def last_mark(ink, _, tops):
    ink[tops[-1] + d.MARK[0], d.MARK[1]:d.MARK[2]] = 0


def two_needs(ink, line, _):
    for n in (0, 2):
        ink[line + d.ROW[0] + n * d.ROW[1]:line + d.ROW[0] + n * d.ROW[1] + 3, slice(*d.NUMBER)] = 0


def torn_jobs(ink, line, _):
    ink[line + d.JOB_ROWS[0] + 2, d.JOBS["thief"][0] + 2:d.JOBS["thief"][0] + 6] = (d.CAN, d.CAN, d.CANNOT, d.CANNOT)


def named(name, colour=d.WHITE, change=lambda line: None):
    pixels = picture((name, colour))
    change(pixels[200:200 + d.NAME_HEIGHT, 300 + d.NAME:530])
    return pixels


def many_boxes():
    pixels = np.full((720, 1280, 3), (90, 45, 45), np.uint8)
    for n in range(d.MOST_PLACES + 1):
        equipment(pixels, 1000 if n % 2 else 20, 30 + 8 * (n // 2), jobs=None)
    return pixels


# (the code, the picture, the letters, all that the panel says of it without the reader's own words)
SEEN = [
    ("box covered", lambda: two_lines(hand_at=0), "crossover", "under the mouse, the pointer lies on the place of the name's dot: nothing reads"),
    ("box no_dot", two_lines, "crossover", "under the mouse, no dot is found before the name: nothing reads"),
    ("box gave_up", many_boxes, "windows", "too many places look like an item's details: none is read"),
    ("name covered", lambda: at_the_bottom(6), "windows", "under the mouse, name: the pointer lies on its line"),
    ("name no_ink", lambda: named("Iron Ore", change=lambda line: line.fill(0)), "crossover", "under the mouse, name: nothing white or orange where it begins"),
    ("name no_ink", lambda: named("Iron Ore", (0, 255, 0)), "crossover", "under the mouse, name: nothing white or orange where it begins"),  # it has letters all the same
    ("name letters_unread", lambda: named("Iron Ore", change=lambda line: line[:, 10:12].fill(0)), "crossover", "under the mouse, name: the known letters do not fit all of it"),
    ("name no_such_item", lambda: named("Iron Ironore"), "windows", "under the mouse, name: it reads, but LeafPeek's list has no such item"),
    ("name wrong_colour", lambda: named("Iron Ore", d.ORANGE), "crossover", "under the mouse, name: it reads, but is orange without a (+N), or white with one"),
    ("name wrong_colour", lambda: named("Iron Ore (+3)"), "crossover", "under the mouse, name: it reads, but is orange without a (+N), or white with one"),
    ("name end_hidden", lambda: named("Iron Ore", change=lambda line: line[:, 60:].fill(200)), "crossover", "under the mouse, name: it reads, but something right after it may hide another word"),
    ("stat label_unread", lambda: shown(lambda ink, _, tops: first_ink(ink, tops[DEX], d.CREAM)), "windows", "under the mouse, line 2 of 5 found: label not read (4 of the 5 read)"),
    # the same words where the label is whole and where nothing is left of the line: the reader does not look at it
    ("stat no_value", lambda: without(d.WHITE), "windows", "under the mouse, line 2 of 5 found: nothing white in it, so no value; label not tried (4 of the 5 read)"),
    ("stat no_value", lambda: without(d.WHITE, d.CREAM), "windows", "under the mouse, line 2 of 5 found: nothing white in it, so no value; label not tried (4 of the 5 read)"),
    ("stat value_unread", lambda: shown(lambda ink, _, tops: first_ink(ink, tops[DEX], d.WHITE, 3)), "windows", f"under the mouse, {STAT_LINE}label read, value not (4 of the 5 read)"),
    ("stat change_unread", lambda: without(d.MORE), "windows", f"under the mouse, {STAT_LINE}label and value read, what stands after them not (4 of the 5 read)"),
    ("stat sum_differs", lambda: shown(other_value), "windows", f"under the mouse, {STAT_LINE}all read, but the value is not the sum of what is in brackets (4 of the 5 read)"),
    ("stat word_unread", lambda: shown(lambda ink, _, tops: first_ink(ink, tops[0], d.WHITE, 3)), "windows",
     "under the mouse, line 1 (Type) of 5 found: label read, no known word after it (4 of the 5 read)"),
    ("stats no_type", lambda: shown(no_type), "windows", "under the mouse, stats: none of the 5 lines found is the Type"),
    ("stats no_last_line", lambda: shown(last_mark), "windows", "under the mouse, stats: the last of the 4 lines found is not Remaining Enhancements, so some can be missing"),
    ("requirement unread", lambda: shown(two_needs), "windows", "under the mouse, the level and DEX it needs: not read"),
    ("jobs unread", lambda: shown(torn_jobs), "windows", "under the mouse, the row of its jobs: not read"),
]


@pytest.mark.parametrize("code, pixels, letters, said", SEEN, ids=[f"{one[0]}-{n}" for n, one in enumerate(SEEN)])
def test_the_words_say_what_the_reader_saw(code, pixels, letters, said):
    with extend._reading_as(False, letters):  # its letters are drawn with the same set
        made = pixels()
    assert said_of(state_of(made, letters=letters))[1] == [f"a. {said} [descriptions {code}]"]


def test_the_words_of_the_two_codes_that_no_such_picture_gives(monkeypatch):
    """A name that several items fit, for which the letters are made to say so, and a browser's picture with the interface at its normal size."""
    real, unread = d._all, []
    with monkeypatch.context() as patched:
        patched.setattr(d, "_all", lambda which, ink: ("Iron Ore", "Gold Ore") if which == 14 else real(which, ink))
        assert said_of(state_of(named("Iron Ore"), letters="crossover"))[1] == ["a. under the mouse, name: it reads in more than one way [descriptions name several_texts]"]
    analyse(through_browser(shown(lambda ink, line, tops: None), noise=1.0, system="windows"), [d.EXTENSION], browser=True, font_set="windows", unread=unread)
    state = State(1.0, {}, {}, unread=tuple(map(Unread.of, unread_for_plugins(unread))))
    assert said_of(state)[1] == ["a. item details are not read in a browser's picture with the game's interface at its normal size [descriptions box normal_size]"]


def test_every_code_has_such_a_picture():
    every = {f"{part} {code}" for part, codes in d.REASONS.parts.items() for code in codes}
    assert every == {one[0] for one in SEEN} | {"name several_texts", "box normal_size"}


def rows_told(window):
    """The words for each row of a real shop's window that does not read, by its number."""
    unread = []
    player_shop.read_window(window, unread)
    return {dict(one.facts)["row"]: words.row_words(Unread("player_shop", one.part, one.code, dict(one.facts), one.place)) for one in unread}


def test_the_words_of_a_row_say_what_the_reader_saw(monkeypatch):
    window = window_with(halved(LIST))
    colours, where = fakes.hand()
    name, price = player_shop.NAME_TOP, player_shop.NAME_TOP + player_shop.PRICE_BELOW
    assert rows_told(window) == {}
    assert rows_told(fakes.pasted(window, colours, where, name - 14, 44))[1] == "covered: name not read, price read"
    assert rows_told(fakes.pasted(window, colours, where, price - 2, 44))[1] == "covered: name read, price not read"
    with monkeypatch.context() as patched:
        patched.setattr(player_shop.items, "shown_anywhere", lambda *given: None)
        assert rows_told(window)[1] in (f"{words.ROW[code]}: name fits no item, or several, price read" for code in ("in_view", "perhaps_covered"))
    monkeypatch.setattr(player_shop.slots, "count", lambda *given, **more: None)
    assert any(one.endswith("name and price read, count not read") for one in rows_told(window).values())


# --- from the readers to the game --------------------------------------------------------------------------------------------------


def test_a_line_of_stats_is_outlined_and_named():
    dex = number_of("Green Napoleon", "DEX")
    pixels, top = shown(lambda ink, _, tops: first_ink(ink, tops[dex], d.WHITE, 3)), d._stat_tops(piece("Green Napoleon"))[1][dex]
    game, panel, outlined = said_of(state_of(pixels))
    assert game == [f"a. line {dex + 1} (DEX) of 5 found: label read, value not [stat value_unread]"]
    assert panel == [f"a. under the mouse, line {dex + 1} (DEX) of 5 found: label read, value not (4 of the 5 read) [descriptions stat value_unread]"]
    assert outlined == [(AT[0] + 8, AT[1] + top, d.WIDTH - 8, d.HEIGHT)]


def test_the_hand_on_a_name():
    game, panel, outlined = said_of(state_of(at_the_bottom(6)))
    assert game == ["a. name: the pointer lies on its line [name covered]"] and panel == ["a. under the mouse, name: the pointer lies on its line [descriptions name covered]"]
    assert [place[:2] for place in outlined] == [(AT[0] + d.NAME, AT[1])]


def test_a_box_of_which_nothing_reads():
    game, panel, outlined = said_of(state_of(two_lines()))
    assert game == [f"a. {words.BOX['no_dot']} [box no_dot]"] and panel == [f"a. under the mouse, {words.BOX['no_dot']} [descriptions box no_dot]"] and len(outlined) == 1


def two_boxes():
    """The hovered item's box with two lines that do not read for one reason, and the worn one's without its name."""
    ink, worn = piece("Iron Knuckle").copy(), piece("Dark Pilfer").copy()
    for n in (1, 2):
        first_ink(ink, d._stat_tops(ink)[1][n], d.WHITE, 3)
    worn[:d.NAME_HEIGHT, 30:32] = 0
    return put(put(ground(5, (720, 1280), 0.5), ink, (400, 200)), worn, (400 + d.BESIDE, 200))


def test_of_two_boxes_each_line_says_whose_it_is():
    game, panel, outlined = said_of(state_of(two_boxes()))
    assert game == ["a. under the mouse, lines 2 (STR) and 3 (Weapon Def.) of 6 found: label read, value not [stat value_unread]", "b. worn, name: the known letters do not fit all of it [name letters_unread]"]
    assert [line.split(",")[0] for line in panel] == ["a. under the mouse", "b. worn"] and len(outlined) == 3


def test_what_all_reads_says_nothing():
    state = state_of(pair(40))
    assert said_of(state) == ([], [], []) and state.unread == ()


def test_a_part_without_a_place_is_in_the_panel_alone():
    game, panel, outlined = said_of(State(1.0, {}, {}, unread=(Unread("descriptions", "box", "gave_up", {}, None),)))
    assert game == outlined == [] and panel == ["a. too many places look like an item's details: none is read [descriptions box gave_up]"]


def test_the_outline_of_a_whole_area_gives_way_to_its_parts():
    """A name that does not read leaves the reader's area without a value. Its red outline is far larger than the box, and says less."""
    state = state_of(at_the_bottom(6))
    assert state.areas["descriptions"].reason == "unreadable"
    assert "unreadable" not in [one.text for one in on_display(main.boxes(state)) if isinstance(one, Text)]
    assert "unreadable" in [one.text for one in on_display(main.boxes(replace(state, unread=()))) if isinstance(one, Text)]
    without_place = replace(state, unread=(Unread("descriptions", "box", "normal_size", {}, None),))
    assert "unreadable" in [one.text for one in on_display(main.boxes(without_place)) if isinstance(one, Text)]
    far = replace(state, unread=(Unread("descriptions", "name", "no_ink", {"box": 1}, (30000, 0, 5, 5)),))
    assert "unreadable" in [one.text for one in on_display(main.boxes(far)) if isinstance(one, Text)]


# --- many at once ------------------------------------------------------------------------------------------------------------------


def broken_box(left, top, count, box=1, scale=1):
    """That many parts of one box, each with a reason of its own."""
    every = [("name", "letters_unread", {}, 0), ("requirement", "unread", {"need": "level"}, 20), ("jobs", "unread", {}, 100),
             *(("stat", code, {"line": n, "lines": 6, "read": 0}, 110 + 16 * n) for n, code in enumerate(d.REASONS.parts["stat"], 1))]
    return [Unread("descriptions", part, code, {"box": box, **facts}, (scale * (left + 8), scale * (top + down), scale * 216, scale * 11)) for part, code, facts, down in every[:count]]


def with_boxes(*lefts, top=200, count=3, scale=1, text_size=1.0, size=SIZE):
    """A state with a box at each of these places in the interface, and `count` parts of each that do not read."""
    numbers = [{"place": [left - lefts[0], 0, 0, 14], "stats": None} for left in lefts]
    wide, high = min(480, size[0] - lefts[0]), min(380, size[1] - top)  # as the engine cuts it at the picture's end
    areas = {"descriptions": Area(scale * lefts[0], scale * top, scale * wide, scale * high, "unreadable", scale), "exp_text": Area(0, 0, scale * size[0], scale * size[1], "", scale)}
    parts = [one for box, left in enumerate(lefts, 1) for one in broken_box(left, top, count, box, scale)]
    return State(1.0, {"equipment_numbers": Value(numbers, 1.0, True)}, areas, scale, text_size, picture_time=1.0, unread=tuple(parts))


def test_parts_that_fail_for_one_reason_are_one_line_and_each_keeps_its_outline():
    needs = [Unread("descriptions", "requirement", "unread", {"box": 1, "need": need}, (500, 220 + 12 * n, 24, 7)) for n, need in enumerate(("level", "str", "dex"))]
    game, panel, outlined = said_of(replace(with_boxes(400), unread=tuple(needs)))
    assert game == ["a. the level, STR and DEX it needs: not read [requirement unread]"] and len(panel) == 1 and len(outlined) == 3


def test_too_many_lines_say_how_many_more_there_are():
    state = with_boxes(300, 300 + d.BESIDE, count=9)
    items, (game, panel, outlined) = on_display(main.unread(state)), said_of(state)
    assert len(game) == words.MOST_LABELS and game[-1] == "13 more in the Debugger's panel"
    assert len(panel) == len(outlined) == 18  # none is left out there
    letters = [line.split(".")[0] for line in panel]
    assert letters == list("abcdefghijklmnopqr") and {one.text for one in items if isinstance(one, Text)} >= set(letters)  # a part without a line has its letter
    just = with_boxes(300, count=words.MOST_LABELS)
    assert len(said_of(just)[0]) == words.MOST_LABELS and "more" not in said_of(just)[0][-1]


def _rect(text):
    """Where a text is drawn at most. Worked out here again, so that a mistake in the plugin's own does not hide itself."""
    width, height = words.wide(text.text, text.size), text.size * words.LINE
    return text.x - width if text.right else text.x, text.y, text.x if text.right else text.x + width, text.y + height


def _meet(a, b):
    return a[0] < b[2] - 0.01 and b[0] < a[2] - 0.01 and a[1] < b[3] - 0.01 and b[1] < a[3] - 0.01


def _whole(box, scale=1):
    """A box of item details with the margins that the game draws: 4 columns left of its white line, 13 rows above its name and 3 columns right of its width."""
    return box[0] - 4 * scale, box[1] - 13 * scale, box[2] + 3 * scale, box[3]


def _inside(at, size, scale=1):
    return at[0] >= 0 and at[1] >= 0 and at[2] <= scale * size[0] + 0.02 and at[3] <= scale * size[1] + 0.02


@pytest.mark.parametrize("scale, text_size", [(1, 1.0), (2, 1.0), (1, 1.4), (2, 0.6)])
@pytest.mark.parametrize("two", [False, True], ids=["one box", "two boxes"])
def test_no_line_lies_over_a_box_or_another_line(scale, text_size, two):
    """Wherever the boxes are open: the lines stand to the right, to the left, below or above."""
    for left, top, count in product((10, 200, 420, 600, 800, 1050), (30, 230, 440), (1, 3, 9)):
        lefts = (left, left + d.BESIDE) if two else (left,)
        if lefts[-1] + d.WIDTH > SIZE[0]:
            continue
        state = with_boxes(*lefts, top=top, count=count, scale=scale, text_size=text_size)
        texts = [one for one in on_display(main.unread(state)) if isinstance(one, Text)]
        lines = [_rect(one) for one in texts if len(one.text) > 3]
        boxes = words.boxes(state)
        assert lines and not any(_meet(a, b) for a, b in combinations(lines, 2)), (left, top, count)
        assert not any(_meet(line, _whole(box, scale)) for line in lines for box in boxes), (left, top, count)
        assert all(line[0] >= 0 and line[1] >= 0 and line[2] <= scale * SIZE[0] and line[3] <= scale * SIZE[1] for line in lines), (left, top, count)
        tags = [_rect(one) for one in texts if len(one.text) <= 3]
        parts = [words.edges(one.place) for one in state.unread]
        assert not any(_meet(tag, part) for tag in tags for part in parts), (left, top, count)
        assert all(_inside(tag, SIZE, scale) for tag in tags) and not any(_meet(a, b) for a, b in combinations([*tags, *lines], 2)), (left, top, count)


@pytest.mark.parametrize("lefts, top, side", [((200,), 200, "right"), ((900,), 200, "left"), ((420, 420 + d.BESIDE), 200, "below"), ((420, 420 + d.BESIDE), 440, "above")])
def test_the_lines_stand_where_there_is_room(lefts, top, side):
    state = with_boxes(*lefts, top=top, count=9)
    (left, high, _, low), right = words.boxes(state)[0], words.boxes(state)[-1][2]
    for line in (_rect(one) for one in on_display(main.unread(state)) if isinstance(one, Text) and len(one.text) > 3):
        assert {"right": line[0] >= right, "left": line[2] <= left, "below": line[1] >= low, "above": line[3] <= high}[side]


def test_a_line_level_with_its_part_needs_no_letter_beside_it():
    texts = [one.text for one in on_display(main.unread(with_boxes(300, count=1))) if isinstance(one, Text)]
    assert len(texts) == 1 and texts[0].startswith("a. ")
    pushed = [one.text for one in on_display(main.unread(with_boxes(300, count=9, text_size=1.4))) if isinstance(one, Text)]
    assert "e" in pushed and "d" not in pushed  # its line had to move down, so its letter stands at the part
    assert {"a", "b"} <= {one.text for one in on_display(main.unread(with_boxes(300, 300 + d.BESIDE, count=1))) if isinstance(one, Text)}


def test_the_end_of_a_box_is_told_by_a_line_that_does_not_read():
    state = state_of(two_boxes())
    first, second = words.boxes(state)
    rows = d._stat_tops(piece("Iron Knuckle"))[1]
    assert first[:3] == (400, 200, 400 + d.WIDTH) and first[3] == 200 + rows[-1] + d.PITCH + words.FOOT
    assert second[0] == 400 + d.BESIDE and second[3] < first[3]  # its stats read
    assert words.boxes(with_boxes(400, count=1))[0][3] == 200 + words.TALLEST  # nothing tells it


WIDTHS_AT = (6, 10, 12, 15, 20, 28, 40)


def _lines_on_the_game():
    return [*said_of(with_boxes(300, count=9))[0], *said_of(state_of(two_boxes()))[0], *(f"a. {text} [box covered]" for text in words.BOX.values()),
            "2. covered, nothing read; from 12 s ago [row covered]", "?+2. in plain view, but not read: name and price read, count not read [row in_view]"]


def _enough(measured, most):
    """The label is the text and 0.4 of its size on each side, in the look's `label` step (`overlay_layout._label`), whatever font the plugin's own `Text` names."""
    for text, size, width in measured:
        drawn = width + 0.8 * size
        assert drawn <= words.wide(text, size) <= most * drawn, (text, size, drawn)  # and not much more, or a line is shortened that had room


@pytest.mark.skipif(sys.platform != "darwin", reason="measures with the Mac's font")
def test_the_width_counted_on_is_enough_for_the_mac_s_font():
    from leafpeek import look
    from leafpeek.platform.mac.overlay import measure
    weight = look.step("label").weight
    _enough([(text, size, measure(text, "system", weight, size)) for text, size in product(_lines_on_the_game(), WIDTHS_AT)], 1.15)


@pytest.mark.skipif(sys.platform != "win32", reason="measures with Windows' font")
def test_the_width_counted_on_is_enough_for_windows_font():
    from leafpeek import look
    from leafpeek.platform.win.overlay import text_widths
    weight, asked = look.step("label").weight, [*product([*_lines_on_the_game(), "a", "3", "?+4"], (*WIDTHS_AT, 13, 14))]  # below 14 pixels Windows draws another weight
    widths = text_widths([(text, "system", weight, size) for text, size in asked])
    _enough([(text, size, width) for (text, size), width in zip(asked, widths, strict=True)], 1.2)


@pytest.mark.parametrize("text_size", [1.0, 1.5, 2.0])
@pytest.mark.parametrize("code", ["covered", "no_dot"])
def test_the_line_of_a_box_that_does_not_read_lies_beside_it_and_never_over_its_stats(code, text_size):
    for size in ((1024, 768), (1366, 768)):
        for x, y in product(range(20, size[0] - 224, 80), range(20, size[1] - 100, 80)):
            one = Unread("descriptions", "box", code, {"box": 1}, (x, y, d.WIDTH, d.LINE.start + 1))
            state = State(1.0, {}, {"exp_text": Area(0, 0, *size, "", 1)}, 1, text_size, picture_time=1.0, unread=(one,))
            box, = words.boxes(state)
            assert box[3] >= min(y + 200, size[1])  # where its stats are
            lines = [_rect(one) for one in on_display(main.unread(state)) if isinstance(one, Text) and len(one.text) > 3]
            assert not any(_meet(line, box) or not _inside(line, size) for line in lines), (size, x, y)
            assert text_size > 1 or lines and (lines[0][0] >= box[2] or lines[0][2] <= box[0]), (size, x, y)


@pytest.mark.parametrize("scale", [1, 2])
def test_the_item_details_are_kept_free_with_their_margins(scale):
    """The game's box begins 4 pixels left of its name and 13 above it, and ends 3 right of its lines."""
    box = (400, 200, 624, 465)
    kept, = words.details([box], scale)
    assert kept == _whole(box, scale) == (400 - 4 * scale, 200 - 13 * scale, 624 + 3 * scale, 465)


def test_a_width_counts_small_text_wider_and_an_unknown_letter_widest():
    assert words.wide("covered", 10) / 10 > words.wide("covered", 15) / 15 == words.wide("covered", 30) / 30
    assert words.wide("\u8449", 20) >= words.wide("W", 20) > words.wide("i", 20)


def test_a_text_is_cut_to_the_room_and_left_whole_where_nothing_would_be_left_of_it():
    text = "under the mouse, the pointer lies on the place of the name's dot"
    short = words._fitting(text, 10, 200)
    assert words.SHORTEST <= len(short) < len(text) and 190 < words.wide(short, 10) <= 200
    assert words._fitting(text, 10, 1000) == words._fitting(text, 10, 50) == text


def test_without_any_room_there_is_no_letter_and_no_number_over_what_it_is_about():
    everywhere = [(0, 0, 1280, 720)]
    assert words._letter("a", (505, 256, 704, 292), (500, 200, 724, 400), 1, main.RED, (1280, 720), everywhere) is None
    one = Unread("player_shop", "row", "covered", {"row": 1, **NOTHING}, (505, 256, 199, 36))
    row = words.ShopRow((505, 256, 704, 292), "1", one, "covered, nothing read", main.RED)
    assert list(words.rows_beside([row], (500, 100, 1012, 500), State(1.0, {}, {"exp_text": Area(0, 0, 1280, 720, "", 1)}), everywhere)) == []


# --- the rows of a player's shop ---------------------------------------------------------------------------------------------------


def shop_state(rows, time, *codes, area=SHOP_AREA, visible=True, read_at=None, **key):
    """A shop's state in which each row that is None says why: `codes` are (row from 1, code, facts)."""
    said = codes or [(n, "covered", {"name": "not_read", "price": "not_read"}) for n, row in enumerate(rows, 1) if row is None]
    parts = tuple(Unread("player_shop", "row", code, {"row": n, **facts}, (area.x + 10, area.y + 312 + 80 * (n - 1), 398, 72)) for n, code, facts in said)
    value = {**KEY, **key, "rows": rows, "covered": [True if row is None else None for row in rows]}
    return State(time, {"player_shop": Value(value, time if read_at is None else read_at, visible)}, {"player_shop": area, "exp_text": Area(0, 0, 2560, 1440, "", 2)}, 2, unread=parts)


FAR = Area(900, 100, 1024, 800, "", 2)  # with room on its left


def rows_said(state, memory):
    """The lines on the game with their colours, the panel's rows with a tone, and the outlines by their row."""
    items = on_display(main.placed(state, memory)[0])
    return ([(one.text, one.colour) for one in items if isinstance(one, Text) and "[" in one.text], [one.parts[0] for one in items if isinstance(one, Row) and one.tone],
            [(int((one.y - 312 - state.areas["player_shop"].y) // 80) + 1, one.colour) for one in items if isinstance(one, Box)])


def test_a_covered_row_says_why_and_a_remembered_one_how_old_it_is():
    memory = main.Remembered()
    list(main.placed(shop_state(_covered(SIX_ROWS, 4), 1.0, area=FAR), memory)[0])
    game, panel, outlined = rows_said(shop_state(_covered(SIX_ROWS, 2, 4), 3.0, area=FAR), memory)
    assert game == [("3. covered, nothing read; from 2 s ago [row covered]", main.REMEMBERED), ("5. covered, nothing read [row covered]", main.RED)]
    assert panel == ["rows 3 and 5: covered, nothing read; 3 from 2 s ago [player_shop row covered]"]
    assert sorted(outlined) == [(1, main.GREEN), (2, main.GREEN), (3, main.REMEMBERED), (4, main.GREEN), (5, main.RED), (6, main.GREEN)]


def test_rows_with_different_reasons_have_a_line_each_in_the_panel():
    state = shop_state(_covered(SIX_ROWS, 0, 1, 2), 1.0, (1, "covered", {"name": "read", "price": "not_read"}), (2, "covered", {"name": "read", "price": "not_read"}),
                       (3, "in_view", {"name": "not_known", "price": "read"}))
    assert rows_said(state, main.Remembered())[1] == ["rows 1 and 2: covered: name read, price not read [player_shop row covered]",
                                                      "row 3: in plain view, but not read: name fits no item, or several, price read [player_shop row in_view]"]


def test_a_place_past_the_list_s_end_says_so():
    memory = main.Remembered()
    list(main.placed(shop_state(SIX_ROWS[:2], 1.0), memory)[0])
    game, panel, _ = rows_said(shop_state([*SIX_ROWS[:2], None], 1.5), memory)
    assert game == [(f"3. covered, nothing read; {main.PAST_THE_END} [row covered]", main.RED)]
    assert panel == [f"row 3: covered, nothing read; {main.PAST_THE_END} [player_shop row covered]"]
    in_view, _, _ = rows_said(shop_state([*SIX_ROWS[:2], None], 2.0, (3, "in_view", {})), memory)
    assert in_view == [(f"3. in plain view, but not read; {main.PAST_THE_END} [row in_view]", main.RED)]  # not said to be covered


def test_a_row_has_its_number_in_the_shop():
    page_two = {"first_row_visible": False, "last_row_visible": False, "scroll_position": 93}
    assert rows_said(shop_state(_covered(SIX_ROWS, 2), 1.0, **page_two), main.Remembered())[1][0].startswith("row 9: ")
    assert rows_said(shop_state(_covered(SIX_ROWS, 2), 1.0), None)[1][0].startswith("row ?+3: ")  # without a memory nothing knows the page


@pytest.mark.parametrize("age, colour", [(1.0, main.REMEMBERED), (5.0, main.RED)])
def test_rows_are_named_beside_a_value_that_is_not_accepted_now(age, colour):
    """During an identity check: the shop's last value is drawn for 2 seconds more, and what does not read now is said all the same."""
    state = shop_state(SIX_ROWS, 1.0 + age, (2, "covered", {}), visible=False, read_at=1.0, area=FAR)
    game, panel, outlined = rows_said(state, main.Remembered())
    assert [one[1] for one in game] == [colour] and panel == ["row ?+2: covered" + "; from 1 s ago" * (colour == main.REMEMBERED) + " [player_shop row covered]"]
    assert [where[1] for where in outlined if where[0] == 2] == [colour]
    assert (" from 1 s ago" in game[0][0]) == (colour == main.REMEMBERED)


@pytest.mark.parametrize("left, side", [(900, "left"), (200, "right"), (1500, "left"), (0, "right")])
def test_a_shop_s_lines_stand_beside_its_window(left, side):
    state = shop_state([None] * 6, 1.0, area=Area(left, 100, 1024, 800, "", 2))
    lines = [_rect(one) for one in on_display(main.placed(state, main.Remembered())[0]) if isinstance(one, Text)]
    assert len(lines) == 6 and not any(_meet(a, b) for a, b in combinations(lines, 2))
    assert all(line[2] <= left if side == "left" else line[0] >= left + 1024 for line in lines)
    assert all(abs((line[1] + line[3]) / 2 - (100 + 312 + 80 * n + 36)) < 1 for n, line in enumerate(lines))  # level with its row


def test_without_room_beside_the_window_each_row_has_its_number_alone():
    """No line stands in the window: over the owner's stored pictures none ever had to."""
    state = shop_state([None] * 6, 1.0, area=Area(100, 100, 1024, 800, "", 2))
    state = replace(state, areas={**state.areas, "exp_text": Area(0, 0, 1130, 900, "", 2)})
    texts = [one for one in on_display(main.placed(state, main.Remembered())[0]) if isinstance(one, Text)]
    assert [one.text for one in texts] == list("123456") and not any(_meet(_rect(one), words.edges(row.place)) for one in texts for row in state.unread)


def test_the_covered_rows_of_a_real_picture():
    """The owner's cut picture of a shop, with an item's details over rows 2 to 4."""
    window = cv2.imread(str(COVERED / "ps-t8.png"))
    canvas, told = fakes.np.zeros((400, 512, 3), fakes.np.uint8), []
    canvas[150:150 + window.shape[0], :window.shape[1]] = window
    value = plain(player_shop.read_window(canvas, told))
    parts = tuple(Unread("player_shop", one.part, one.code, dict(one.facts), one.place) for one in told)
    state = State(1.0, {"player_shop": Value({**value, "title": "Made-up wares"}, 1.0, True)}, {"player_shop": Area(0, 0, 512, 400, "", 1)}, unread=parts)
    assert rows_said(state, main.Remembered())[1] == ["rows 2, 3 and 4: covered, nothing read [player_shop row covered]"]


def shop_and_details(size, *rows, left=None, mouse=(29, 3), text_size=1.0, scale=1, parts=3, remembered=True):
    """A shop, 100 pixels from the picture's top and in its middle unless `left` says otherwise, with the details of the item in row `mouse[1]` open over it. `rows`: (number, facts) of those that do not read.
    The state, and the Debugger's memory of a picture before it, in which every row read."""
    left, facts = (size[0] - 512) // 2 if left is None else left, dict(rows)
    x, y = left + mouse[0], 100 + 156 + 40 * (mouse[1] - 1) + 48  # as the box follows the mouse
    areas = {"player_shop": Area(scale * left, scale * 100, scale * 512, scale * 400, "", scale), "exp_text": Area(0, 0, scale * size[0], scale * size[1], "", scale)}
    memory = main.Remembered()
    value = {**KEY, "rows": SIX_ROWS, "covered": [None] * 6}
    if remembered:
        list(main.placed(State(1.0, {"player_shop": Value(value, 1.0, True)}, areas, scale, text_size, picture_time=1.0), memory)[0])
    unread = [Unread("player_shop", "row", "covered", {"row": n, **its}, tuple(scale * v for v in (left + 5, 256 + 40 * (n - 1), 199, 36))) for n, its in rows]
    areas = {**areas, "descriptions": Area(scale * x, scale * y, scale * min(480, size[0] - x), scale * min(380, size[1] - y), "unreadable", scale)}
    values = {"player_shop": Value({**value, "rows": _covered(SIX_ROWS, *(n - 1 for n in facts)), "covered": [True if n + 1 in facts else None for n in range(6)]}, 2.0, True),
              "equipment_numbers": Value([{"place": [0, 0, 0, 14], "stats": None}], 2.0, True)}
    return State(2.0, values, areas, scale, text_size, picture_time=2.0, unread=(*unread, *broken_box(x, y, parts, scale=scale))), memory


NOTHING, NO_PRICE, NO_COUNT = {"name": "not_read", "price": "not_read"}, {"name": "read", "price": "not_read"}, {"name": "read", "price": "read", "count": "not_read"}


def of_rows(state, memory):
    """The texts about the rows that do not read, by the row's number: its line, or its number alone."""
    found = {}
    for one in on_display(main.placed(state, memory)[0]):
        if isinstance(one, Text) and one.size != 8 * state.scale or isinstance(one, Text) and one.colour == main.RED:
            found[int(one.text.split(".")[0])] = one
    return found


@pytest.mark.parametrize("size, left", [((1024, 768), None), ((1024, 768), 0), ((1024, 768), 512), ((1280, 720), None), ((1280, 720), 330), ((800, 600), None), ((1366, 768), None)])
@pytest.mark.parametrize("scale, text_size", [(1, 1.0), (2, 1.0), (1, 1.5), (1, 2.0), (2, 1.5), (1, 2.5), (2, 0.6)])
def test_no_row_s_line_lies_over_the_item_details_or_their_lines(size, left, scale, text_size):
    for row, facts, parts, remembered in product((1, 2, 3, 4), (NOTHING, NO_PRICE, NO_COUNT), (1, 3, 9), (True, False)):
        rows = [(row, facts), *((n, NOTHING) for n in range(row + 1, min(row + 4, 7)))]
        state, memory = shop_and_details(size, *rows, left=left, mouse=(29, row), text_size=text_size, scale=scale, parts=parts, remembered=remembered)
        case, box = (row, facts, parts, remembered), _whole(words.boxes(state)[0], scale)
        lines = {n: _rect(one) for n, one in of_rows(state, memory).items() if "." in one.text}
        others = [_rect(one) for one in on_display(main.placed(state, memory)[1]) if isinstance(one, Text)]
        assert all(_inside(line, size, scale) for line in [*lines.values(), *others]), case
        assert not any(_meet(line, one) for line in lines.values() for one in [box, *others]) and not any(_meet(a, b) for a, b in combinations(lines.values(), 2)), case
        for n, line in lines.items():  # level with its row, and not over any
            top = scale * (256 + 40 * (n - 1))
            assert top - 0.02 <= line[1] and line[3] <= top + scale * 36 + 0.02 and not any(_meet(line, words.edges(one.place)) for one in state.unread if one.part == "row"), case


def test_one_longer_reason_moves_no_line_to_the_other_side():
    """1280 x 720 doubled: the line of the counted row is shortened, and the others stay as they were."""
    alone, memory = shop_and_details((1280, 720), (3, NOTHING), (4, NOTHING), left=330, scale=2)
    before = of_rows(alone, memory)
    state, memory = shop_and_details((1280, 720), (2, NO_COUNT), (3, NOTHING), (4, NOTHING), left=330, scale=2)
    found = of_rows(state, memory)
    assert {n: found[n] for n in (3, 4)} == before and all(one.text.endswith("from 1 s ago [row covered]") for one in before.values())
    assert found[2].text == "2. covered: name and price read, count not read; from 1 s ago" and _rect(found[2])[2] <= 2 * 330
    assert "row 2: covered: name and price read, count not read; from 1 s ago [player_shop row covered]" in [one.parts[0] for one in on_display(main.placed(state, memory)[0]) if isinstance(one, Row)]


@pytest.mark.parametrize("room, said", [
    (450, "2. covered: name and price read, count not read; from 1 s ago [row covered]"), (360, "2. covered: name and price read, count not read; from 1 s ago"),
    (290, "2. covered: name and price read, count not read"), (180, "2. covered: count not read"), (75, "2. covered"), (60, None)])
def test_a_line_is_shortened_as_far_as_it_must_be(room, said):
    """With so many pixels left of the shop, and none on its right or in it. A remembered row has its number already, and the panel has the whole line in every case."""
    state, memory = shop_and_details((room + 512, 720), (2, NO_COUNT), left=room, mouse=(203, 1), parts=0)
    found = of_rows(state, memory)
    assert (found[2].text if 2 in found else None) == said
    drawn = on_display(main.placed(state, memory)[0])
    assert "row 2: covered: name and price read, count not read; from 1 s ago [player_shop row covered]" in [one.parts[0] for one in drawn if isinstance(one, Row)]
    assert [(one.text, one.colour) for one in drawn if isinstance(one, Text) and one.text == "2"] == [("2", main.REMEMBERED)]


@pytest.mark.parametrize("room, said", [
    (450, f"3. covered, nothing read; {main.PAST_THE_END} [row covered]"), (370, f"3. covered, nothing read; {main.PAST_THE_END}"), (200, "3. perhaps past the list's end"),
    (90, "3. no item?"), (60, "3")])
def test_a_shortened_line_never_says_that_an_item_is_past_the_list_s_end(room, said):
    state, _ = shop_and_details((room + 512, 720), (3, NOTHING), left=room, mouse=(203, 1), parts=0)
    memory, shop = main.Remembered(), state.values["player_shop"]
    before = replace(state, values={"player_shop": replace(shop, value={**shop.value, "rows": SIX_ROWS[:2], "covered": [None] * 2}, read_at=1.0)}, unread=(), time=1.0, picture_time=1.0)
    list(main.placed(before, memory)[0])
    state = replace(state, values={**state.values, "player_shop": replace(shop, value={**shop.value, "rows": [*SIX_ROWS[:2], None], "covered": [None, None, True]})})
    assert of_rows(state, memory)[3].text == said


@pytest.mark.parametrize("room, code, facts, said", [
    (370, "covered", NO_PRICE, "3. covered: price not read"), (90, "covered", NO_PRICE, "3. covered"), (520, "in_view", NO_COUNT, "3. not read: count not read"), (90, "in_view", {}, "3. not read"),
    (90, "covered", {"name": "not_known"}, "3. covered"), (90, "perhaps_covered", NOTHING, "3. no item?")])
def test_a_place_past_the_list_s_end_where_something_reads_is_not_called_empty(room, code, facts, said):
    """The reader ends the list at an empty place in plain view, so one that it names there is none."""
    one = Unread("player_shop", "row", code, {"row": 3, **facts}, (room + 5, 336, 199, 36))
    row = words.ShopRow((room + 5, 336, room + 204, 372), "3", one, words.row_words(one), main.RED, past=main.PAST_THE_END)
    state = State(1.0, {}, {"exp_text": Area(0, 0, room + 512, 720, "", 1)})
    assert [text.text for text in words.rows_beside([row], (room, 100, room + 512, 500), state)] == [said]


def test_a_line_moves_within_its_row_before_it_is_shortened():
    """Another line may cross the row's middle."""
    one = Unread("player_shop", "row", "covered", {"row": 1, **NOTHING}, (505, 256, 199, 36))
    row = words.ShopRow((505, 256, 704, 292), "1", one, "covered, nothing read", main.RED)
    state = State(1.0, {}, {"exp_text": Area(0, 0, 1280, 720, "", 1)})
    for crossing, top in ((None, 256 + (36 - 10 * words.LINE) / 2), ((0, 270, 1280, 275), 256), ((0, 256, 1280, 272), 292 - 10 * words.LINE)):
        text, = words.rows_beside([row], (500, 100, 1012, 500), state, [] if crossing is None else [crossing])
        assert text.text == "1. covered, nothing read [row covered]" and text.y == pytest.approx(top) and text.right


def drawn_whole(state):
    """All texts on the game: the Debugger's own, and the lines and letters about what does not read."""
    texts = [one for one in on_display(main.draw(state)) if isinstance(one, Text)]
    ours = [one for one in texts if ". " in one.text[:5] or one.text in "abcdefghijklmnopqr"]
    return [one for one in texts if one not in ours], ours


@pytest.mark.parametrize("text_size", [1.0, 1.5, 2.0])
def test_no_line_lies_over_the_debugger_s_own_texts(text_size, monkeypatch):
    """HP, MP and EXP at the picture's foot, beside and below item details, and the numbers of an inventory right of a shop."""
    for left, row, foot in product((0, 256, 512), (1, 3, 5), (600, 640, 700)):
        state, memory = shop_and_details((1024, 768), (row, NO_COUNT), (row + 1, NOTHING), left=left, mouse=(29, row), text_size=text_size)
        x, y = state.areas["descriptions"].x, state.areas["descriptions"].y
        areas = {**state.areas, "hp_text": Area(x + 230, y + 130, 90, 12, "", 1), "mp_text": Area(x - 120, y + 60, 90, 12, "", 1), "exp_text": Area(x, foot, 90, 12, "", 1),
                 "gain_lines": Area(824, 668, 200, 100, "", 1), "inventory": Area(left + 520, 240, 180, 260, "", 1)}
        slots = [{"place": [6 + 36 * (n % 5), 6 + 36 * (n // 5), 32, 32], "name": None, "covered": True, "empty": False} for n in range(30)]
        values = {**state.values, **{name: Value(v, 2.0, True) for name, v in (("hp", 812), ("hp_max", 950), ("mp", 5), ("mp_max", 250), ("exp", 1234), ("exp_percent", 12.34), ("inventory", {"tab": "etc", "mesos": 5, "slots": slots}))}}
        monkeypatch.setattr(main, "seen", memory)
        own, ours = drawn_whole(replace(state, areas=areas, values=values))
        assert len(own) > 6 and ours
        assert not any(_meet(_rect(a), _rect(b)) for a in ours for b in own), (left, row, foot, [(a.text, b.text) for a in ours for b in own if _meet(_rect(a), _rect(b))])


def test_a_line_that_has_no_room_beside_the_debugger_s_own_texts_is_only_in_the_panel():
    """Each place of the line is taken by a text, so its part keeps its outline and its letter."""
    state = with_boxes(400, count=1)
    line, = [one for one in on_display(main.unread(state)) if isinstance(one, Text) and len(one.text) > 3]
    taken = [(0, 0, 395, 720), (627, 0, 1280, 100), (660, 100, 1280, 720), (0, 0, 1280, 185), (0, 470, 1280, 720)]
    drawn = on_display(main.unread(state, taken))
    texts = [one for one in drawn if isinstance(one, Text)]
    assert line.text.startswith("a. ") and [one.text for one in texts] == ["a"] and not any(_meet(_rect(texts[0]), one) for one in taken)
    assert len([one for one in drawn if isinstance(one, Box)]) == 1 and "letters_unread" in next(one.parts[0] for one in drawn if isinstance(one, Row))


def test_the_rows_that_do_not_read_follow_the_shop_s_rows_in_the_panel():
    state, memory = shop_and_details((1280, 720), (2, NOTHING))
    drawn = [one for one in main.placed(state, memory)[0] if "player_shops" in one.groups]
    assert len(drawn) == 2 and any(isinstance(one, Row) and "[player_shop row covered]" in one.parts[0] for one in on_display(drawn[1:]))


def test_a_row_whose_page_was_perhaps_left_says_so_on_the_game_too():
    memory = main.Remembered()
    list(main.placed(shop_state(SIX_ROWS, 1.0, area=FAR), memory)[0])
    game, panel, _ = rows_said(shop_state(_covered(SIX_ROWS, 2), 5.0, area=FAR), memory)
    assert game == [("3. covered, nothing read; from 4 s ago, page perhaps left since [row covered]", main.REMEMBERED)]
    assert panel == ["row 3: covered, nothing read; from 4 s ago, page perhaps left since [player_shop row covered]"]


def test_the_reason_is_worth_the_other_side():
    """The short word alone comes after a line with its reason on the right."""
    state, memory = shop_and_details((1280, 720), (2, NO_COUNT), left=80)
    line = of_rows(state, memory)[2]
    assert "count not read" in line.text and _rect(line)[0] >= 80 + 512


def test_a_row_without_any_room_has_its_number_and_no_line():
    """One that is not remembered has none of the outlines' numbers, so it gets one."""
    state, memory = shop_and_details((512 + 14, 720), (2, NOTHING), left=14, mouse=(203, 1), remembered=False)
    one = of_rows(state, memory)[2]
    assert one.text == "2" and _inside(_rect(one), (526, 720)) and not _meet(_rect(one), words.boxes(state)[0])
    assert "row 2: covered, nothing read [player_shop row covered]" in [one.parts[0] for one in on_display(main.placed(state, memory)[0]) if isinstance(one, Row)]


def test_the_lines_of_a_box_that_nothing_reads_of_and_a_shop_s_rows():
    """Only its own part tells where it is. The rows' lines keep clear of it."""
    state, memory = shop_and_details((1024, 768), (3, NOTHING), (4, NOTHING), left=60)
    x, y = 60 + 230, 100 + 156 + 48
    values = {name: one for name, one in state.values.items() if name != "equipment_numbers"}
    unread = (*state.unread[:2], Unread("descriptions", "box", "no_dot", {"box": 1}, (x, y, d.WIDTH, d.LINE.start + 1)))
    state = replace(state, values=values, unread=unread, areas={name: one for name, one in state.areas.items() if name != "descriptions"})
    box, = words.boxes(state)
    assert box == (x, y, x + d.WIDTH, y + words.TALLEST)
    lines = [_rect(one) for one in [*of_rows(state, memory).values(), *(one for one in on_display(main.unread(state)) if isinstance(one, Text))]]
    assert len(lines) >= 3 and not any(_meet(line, box) for line in lines) and not any(_meet(a, b) for a, b in combinations(lines, 2))


def test_lines_that_would_go_past_the_picture_s_end_stand_higher():
    parts = [radar((300, 700 + 5 * n, 40, 4), code=code) for n, code in enumerate(("torn", "dark", "lost"))]
    state = State(1.0, {}, {"exp_text": Area(0, 0, 1280, 720, "", 1)}, unread=tuple(parts))
    lines = [_rect(one) for one in on_display(main.unread(state)) if isinstance(one, Text) and len(one.text) > 3]
    assert len(lines) == 3 and all(_inside(line, SIZE) and line[0] > 340 for line in lines) and not any(_meet(a, b) for a, b in combinations(lines, 2))


def test_a_box_of_another_item_is_wider():
    """Only equipment has a worn one beside it, and a part that no other item has says so too."""
    def widths(*lefts, count):
        return [right - left for left, _, right, _ in words.boxes(with_boxes(*lefts, count=count))]
    assert widths(300, count=1) == [d.WIDEST] and widths(300, count=2) == [d.WIDTH] and widths(300, 300 + d.BESIDE, count=1) == [d.WIDTH] * 2


def test_two_long_lines_on_a_small_screen_are_cut_to_it():
    for text_size, left, count in product((1.4, 2.0), (0, 100, 300), (1, 3, 9)):
        state = with_boxes(left, left + d.BESIDE, top=60, count=count, text_size=text_size, size=(800, 600))
        texts = [one for one in on_display(main.unread(state)) if isinstance(one, Text)]
        assert all(_inside(_rect(one), (800, 600)) for one in texts) and not any(_meet(_rect(one), box) for one in texts if len(one.text) > 3 for box in words.boxes(state))
        assert any(len(one.text) > 3 for one in texts)


def test_a_line_that_is_cut_loses_the_names_of_its_stats_before_its_end():
    """What failed stands there. The panel has the names."""
    parts = [Unread("descriptions", "stat", "value_unread", {"box": 1, "line": n, "lines": 6, "read": 4, "stat": stat}, (108, 60 + 110 + 16 * n, 216, 11)) for n, stat in ((2, "Knockback Chance"), (3, "Weapon Def."))]
    named, short = "lines 2 (Knockback Chance) and 3 (Weapon Def.) of 6 found: label read, value not", "lines 2 and 3 of 6 found: label read, value not"
    for wide, said in ((520, f"a. {named}"), (400, f"a. {short}")):
        state = replace(with_boxes(100, top=60, size=(wide, 600)), unread=tuple(parts))
        game, panel, _ = said_of(state)
        assert game == [said] and panel == [f"a. under the mouse, {named} (4 of the 6 read) [descriptions stat value_unread]"]


def test_where_the_details_fill_the_picture_each_part_has_its_letter_alone():
    state = with_boxes(5, 5 + d.BESIDE, top=20, count=3, size=(480, 290))
    texts = [one.text for one in on_display(main.unread(state)) if isinstance(one, Text)]
    assert sorted(texts) == list("abcdef") and len(said_of(state)[1]) == 6


# --- the groups, and the readers of others -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("reader, group", [("descriptions", "descriptions"), ("player_shop", "player_shops"), ("inventory", "inventory"), ("somebody.radar", "read_areas")])
def test_what_does_not_read_is_hidden_with_the_group_of_its_reader(fresh, reader, group):  # noqa: F811
    facts = {"row": 1} if reader == "player_shop" else {}
    state = State(1.0, {}, {}, unread=(Unread(reader, "row", "torn", facts, (300, 300, 50, 20)),))
    whole = drawn(state)
    assert len(whole["shapes"]) >= 2 and len(whole["panel"]) == 1
    for name in GROUPS:
        left = drawn(state, **{name: False})
        assert (left["shapes"], left["panel"]) == (([], []) if name == group else (whole["shapes"], whole["panel"])), name


def test_a_part_without_words_is_said_by_its_own():
    """A reader of others, or a code that a newer LeafPeek has."""
    parts = tuple(Unread("somebody.radar", "far_dot", "torn", {"dot": n, "side": "left"}, (10 * n, 300, 5, 5)) for n in range(1, 9))
    game, panel, outlined = said_of(State(1.0, {}, {}, unread=parts))
    assert game == ["a. far dot does not read in 8 places; dot 1, 2, 3, 4, 5, 6 and 2 more; side left [far_dot torn]"] and len(outlined) == 8
    assert panel == [game[0].replace("[far_dot", "[somebody.radar far_dot")]
    newer = Unread("descriptions", "stat", "smudged", {"box": 1, "line": 2}, (300, 300, 50, 20))
    assert said_of(State(1.0, {}, {}, unread=(newer,)))[1] == ["a. under the mouse, stat does not read; line 2 [descriptions stat smudged]"]
    assert words.row_words(Unread("player_shop", "row", "smudged", {"row": 2}, None)) == "row does not read; row 2"


def test_any_number_of_parts_is_a_drawing_that_the_host_takes():
    """It refuses one that is too large, whole. The line says how many parts there are."""
    parts = tuple(Unread("somebody.radar", "dot", "torn", {"dot": n}, (n, 300, 5, 5)) for n in range(5000))
    message = main.plugin.drawing(State(1.0, {}, {}, unread=parts))
    checked = Drawing.of(message, GROUPS_DECLARED)
    assert "in 5000 places" in str(checked.panel) and "4940 of its 5000 places not outlined" in str(checked.panel) and len(checked.shapes) < 200


GROUPS_DECLARED = Manifest.read(COVERED.parents[3] / "leafpeek" / "plugins" / "debugger").groups


def drawn_for_others(*parts):
    """The drawing as the host takes it: it raises for one that is refused. One in which the plugin itself fails has the error in its panel."""
    checked = Drawing.of(main.plugin.drawing(State(1.0, {}, {"exp_text": Area(0, 0, 1280, 720, "", 1)}, unread=parts)), GROUPS_DECLARED)
    panel = [piece["text"] for row in checked.panel for piece in row["pieces"]]
    assert not [text for text in panel if "Error" in text or "Wrong" in text], panel
    return [one["shape"] for one in checked.shapes].count("outline"), panel


def radar(place, facts=None, part="dot", code="torn", reader="somebody.radar"):
    return Unread(reader, part, code, facts or {}, place)


@pytest.mark.parametrize("box", [2, 1, 0, -1, "left", 10 ** 30])
def test_the_fact_box_of_another_reader_is_one_of_its_facts(box):
    """Only in `descriptions` does it say which item it is."""
    _, panel = drawn_for_others(radar((300, 300, 50, 20), {"box": box}))
    shown = "a number too long to show" if box == 10 ** 30 else box
    assert panel == [f"a. dot does not read; box {shown} [somebody.radar dot torn]"]
    outlined, panel = drawn_for_others(*(radar((300 + n, 300, 50, 20), {"box": n}) for n in range(400)))
    assert panel == ["a. dot does not read in 400 places; box 0, 1, 2, 3, 4, 5 and 394 more (340 of its 400 places not outlined) [somebody.radar dot torn]"] and outlined == 1 + 60


@pytest.mark.parametrize("facts", [{"box": -1}, {"box": "left"}, {"box": 1, "line": "x", "lines": [2]}, {"line": 10 ** 5000}, {"box": 1, "need": "luck"}, {"text": "x" * 5000}, {"box": 77}, {}])
def test_no_fact_breaks_the_drawing(facts):
    for reader, part, code in (("descriptions", "stat", "value_unread"), ("descriptions", "stats", "no_type"), ("descriptions", "requirement", "unread"), ("descriptions", "new", "torn"),
                               ("player_shop", "row", "covered"), ("player_shop", "seller", "torn"), ("somebody.radar", "stat", "value_unread")):
        for its in (facts, {**facts, "row": 1}, {**facts, "row": -3}, {**facts, "row": "x"}):
            outlined, panel = drawn_for_others(radar((300, 300, 50, 20), its, part, code, reader))
            assert outlined == 2 and len(panel) == 1 and f"[{reader} {part} {code}]" in panel[0] or "…" in panel[0], (reader, part, its)


def test_a_long_fact_leaves_room_for_the_others_and_a_row_that_no_shop_has_is_no_row():
    _, panel = drawn_for_others(radar((300, 300, 50, 20), {"text": "x" * 5000, "dot": 3}))
    assert panel == [f"a. dot does not read; text {'x' * 39}…; dot 3 [somebody.radar dot torn]"]
    _, panel = drawn_for_others(radar((300, 300, 50, 20), {"row": 9}, "row", "covered", "player_shop"))
    assert panel == ["a. row does not read; row 9 [player_shop row covered]"]


@pytest.mark.parametrize("place", [(30000, 10, 5, 5), (10, -20001, 5, 5), (10, 10, 25000, 5), (10, 10, -4, 5)])
def test_a_place_that_cannot_be_drawn_is_left_out_and_counted(place):
    outlined, panel = drawn_for_others(radar(place), radar((300, 300, 50, 20)))
    assert outlined == 1 + 1 and panel == ["a. dot does not read in 2 places (1 of its 2 places not outlined) [somebody.radar dot torn]"]
    outlined, panel = drawn_for_others(radar(place))
    assert outlined == 1 and panel == ["a. dot does not read (1 of its 1 place not outlined) [somebody.radar dot torn]"]


@pytest.mark.parametrize("place", [(-90, 10, 50, 20), (10, -90, 50, 20), (1290, 10, 50, 20), (10, 730, 50, 20), (300, 300, 0, 0)])
def test_the_panel_says_where_no_outline_can_be_seen(place):
    """The picture is 1280 x 720."""
    text = "outside the picture as far as is known, or of size 0, so perhaps without an outline to see"
    _, panel = drawn_for_others(radar(place), radar((300, 300, 50, 20)))
    assert panel == [f"a. dot does not read in 2 places (1 of its 2 places {text}) [somebody.radar dot torn]"]
    _, panel = drawn_for_others(radar(place))
    assert panel == [f"a. dot does not read (its place {text}) [somebody.radar dot torn]"]
    x, y, wide, high = place
    if wide:  # one that reaches into the picture
        _, panel = drawn_for_others(radar((min(max(x, -40), 1270), min(max(y, -10), 710), wide, high)))
        assert panel == ["a. dot does not read [somebody.radar dot torn]"]


def test_more_parts_than_a_drawing_holds():
    """The host refuses a drawing with more than 20,000 letters or 2,000 shapes. LeafPeek's own parts come first, and the panel says how many are left out."""
    kinds = [radar((n % 1200, 300, 5, 5), {"a": "x" * 40}, part=f"dot_{n}") for n in range(900)]
    of_many = [radar((5, 5, 5, 5), reader=f"somebody.radar{n}") for n in range(900)]
    for parts in (kinds, of_many, [radar((n % 1200, 300, 5, 5), part=f"dot_{n % 80}") for n in range(5000)]):
        outlined, panel = drawn_for_others(*parts, *broken_box(300, 200, 9))
        assert len([text for text in panel if "[descriptions" in text]) == 9 and outlined <= 1 + words.MOST_DRAWN + 9
        assert panel[-1].endswith("more parts do not read: too many to show")
        left = int(panel[-1].split()[0])
        said = sum(int(text.split(" in ")[1].split()[0]) if " in " in text else 1 for text in panel[:-1] if "radar" in text)
        assert left + said == len(parts)


def test_the_outlines_of_all_readers_together_have_a_limit():
    parts = [radar((n * 20, 300, 5, 5), reader=f"somebody.radar{k}", code=code) for k in range(10) for code in ("torn", "dark") for n in range(60)]
    outlined, panel = drawn_for_others(*parts)
    assert outlined == 1 + words.MOST_DRAWN and sum("60 of its 60 places not outlined" in text for text in panel) == 13 and any("20 of its 60 places" in text for text in panel)


def test_the_lines_of_two_readers_do_not_lie_over_each_other():
    state = with_boxes(300, count=3)
    state = replace(state, unread=(radar((300, 205, 240, 20)), radar((300, 225, 240, 20), code="lost"), *state.unread))
    texts = [_rect(one) for one in on_display(main.unread(state)) if isinstance(one, Text) and len(one.text) > 3]
    assert len(texts) == 5 and not any(_meet(a, b) for a, b in combinations(texts, 2))
