"""The parts that a reader could not read (`leafpeek.extend.Unread`), from the reader to a plugin (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and). Each code of the item descriptions and
of a player shop's rows has a picture here that gives it, and one in which it would be untrue."""

from __future__ import annotations

import io
import json
import logging
from dataclasses import replace

import cv2
import numpy as np
import pytest

import chrome_like
import fakes
import leafpeek
from chrome_like import LINED_UP, analysed, through_browser
from conftest import make_frame
from leafpeek import extend
from leafpeek.builtin import descriptions as d, player_shop
from leafpeek.engine import analysis
from leafpeek.engine.analysis import ReadArea, UnreadPart, analyse
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.engine.kept import Kept, remembering
from leafpeek.engine.loop import Looked, StateView
from leafpeek.engine.state import Accepted
from leafpeek.extend import Extension, PanelPlace, Reading, Reasons, Unread
from leafpeek.frames.parts import Parts
from leafpeek.host.now import Now
from leafpeek.host.plugins import plain, unread_for_plugins
from leafpeek.host.readings_file import readings_file
from leafpeek.platform.base import CaptureReason
from leafpeek.plugin import Plugin
from test_descriptions import covered_dot, equipment, margin, picture
from test_descriptions_browser import AT, PIECES, TINT, ground, pair, piece, put
from test_extension import Brightness, Corner, Hidden, Unseen
from test_shop_in_stock_rows import halved, window_with

SECRET = "Secretname"  # as if read from the game

# --- what an extension declares, and what the engine passes on --------------------------------------------------------------------


@pytest.fixture(autouse=True)
def nothing_told_yet(monkeypatch):
    monkeypatch.setattr(analysis, "_told", set())


REASONS = Reasons(parts={"patch": ("dark", "torn")}, facts={"row": None, "side": ("left", "right")})


def said_by(*parts, reasons=REASONS):
    """What is passed on when a reader gives a value and says this."""
    class Says(Brightness):
        def read(self, area):
            return {"test.sum": Reading.of(1, parts), "test.limit": Reading.none("torn", parts[:1])}

    unread = []
    readings = analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[Says()], reasons=reasons)], unread=unread)
    assert (readings["test.sum"].value, readings["test.limit"].reason) == (1, "torn")  # whatever it says
    return unread


def test_what_is_declared_is_passed_on_once_with_its_place_in_the_picture():
    one, other = Unread("patch", "dark", (("row", 4), ("side", "left")), (1, 2, 3, 4)), Unread("patch", "torn")
    assert said_by(one, other) == [UnreadPart("test.brightness", "patch", "dark", (("row", 4), ("side", "left")), (4, 6, 3, 4)), UnreadPart("test.brightness", "patch", "torn")]


@pytest.mark.parametrize("bad", [
    Unread(SECRET, "dark"), Unread("patch", SECRET), Unread("patch", "dark", ((SECRET, 1),)), Unread("patch", "dark", (("side", SECRET),)),
    Unread("patch", "dark", (("row", SECRET),)), Unread("patch", "dark", (("row", True),)), Unread("patch", "dark", (("row", 1.5),)), Unread("patch", "dark", (("side", 1),)),
    Unread("patch", "dark", ("row",)), Unread("patch", "dark", None), Unread("patch", "dark", (), "here"), Unread("patch", "dark", (), (1, 2)), Unread(["patch"], "dark"), SECRET, None])
def test_what_is_not_declared_is_left_out_and_loses_no_reading(caplog, bad):
    with caplog.at_level(logging.WARNING, "leafpeek"):
        for _ in range(3):
            assert [one.code for one in said_by(Unread("patch", "torn"), bad)] == ["torn"]
    assert len(caplog.records) == 1 and "test.brightness" in caplog.text and SECRET not in caplog.text


@pytest.mark.parametrize("bad", [Unread("patch", "dark"), np.array([1, 2]), [], None], ids=["one part", "an array", "an empty list", "nothing"])
def test_what_is_no_list_of_parts_loses_no_reading(bad):
    class Says(Brightness):
        def read(self, area):
            return {"test.sum": Reading(1, unread=5), "test.limit": Reading(1, unread=bad)}

    unread = []
    readings = analyse(make_frame().pixels, [Extension("test", panels=[Corner()], readers=[Says()], reasons=REASONS)], unread=unread)
    assert readings["test.sum"].value == 1 and unread == []


def test_a_panel_s_odd_answer_loses_no_picture():
    class Odd(Hidden):
        def locate(self, pixels):
            return Reading(None, "torn", unread=np.array([1, 2]))

    unread = []
    assert analyse(make_frame().pixels, [Extension("test", panels=[Odd()], reasons=REASONS)], unread=unread) == {} and unread == []


def test_an_extension_can_be_a_key():
    """As before it could declare reasons."""
    assert {Extension("test", reasons=REASONS): 1}[Extension("test", reasons=REASONS)] == 1


def test_a_reader_of_an_extension_that_declares_nothing_says_nothing():
    assert said_by(Unread("patch", "dark"), reasons=Reasons()) == []


@pytest.mark.parametrize("given", [{"parts": {"Patch": ("dark",)}}, {"parts": {"patch": ("too dark",)}}, {"parts": {"patch": "dark"}}, {"parts": {"patch": (1,)}},
                                   {"facts": {"": None}}, {"facts": {"side": "left"}}, {"facts": {"side": (1,)}}, {"facts": {"side": ("",)}}])
def test_a_declaration_that_says_nothing_certain_is_refused_when_it_is_made(given):
    with pytest.raises(ValueError):
        Reasons(**given)


def test_two_readings_are_equal_whatever_they_say_of_unread_parts():
    assert Reading.of(1, (Unread("patch", "dark"),)) == Reading.of(1) and Reading.none("torn", (Unread("patch", "dark"),)) == Reading.none("torn")
    assert hash(Reading.of(1, (Unread("patch", "dark"),))) == hash(Reading.of(1))


def test_a_panel_that_cannot_be_read_says_it_once_for_all_its_readers():
    class Torn(Hidden):
        def locate(self, pixels):
            return Reading.none("covered", (Unread("patch", "torn", place=(5, 6, 7, 8)),))

    class Other(Unseen):
        name, produces = "test.other", ("test.other",)

    unread = []
    analyse(make_frame().pixels, [Extension("test", panels=[Torn()], reasons=REASONS), Extension("readers", readers=[Unseen(), Other()])], unread=unread)
    assert unread == [UnreadPart("test.unseen", "patch", "torn", (), (5, 6, 7, 8))]


# --- the item descriptions ---------------------------------------------------------------------------------------------------------


@pytest.fixture
def windows():
    with extend._reading_as(False, "windows"):
        yield


def unread_of(pixels, letters="windows"):
    """What the descriptions reader says of a picture, in LeafPeek's own capture: part, code and facts, without places."""
    unread = []
    analyse(pixels.copy(), [d.EXTENSION], font_set=letters, unread=unread)
    assert all(one.reader == "descriptions" for one in unread)
    return [(one.part, one.code, dict(one.facts)) for one in unread]


def shared(pixels, start=LINED_UP, letters="windows"):
    """The same as this system's Chrome sends the picture."""
    given, unread, real = [], [], analysis._analyse

    def keeping(*all_given):
        given.append(all_given[-1])
        return real(*all_given)

    analysis._analyse = keeping
    try:
        analysed(through_browser(pixels, *start, seed=3, noise=1.0, system="windows"), [d.EXTENSION], start, letters)
    finally:
        analysis._analyse = real
    unread, = given
    return [(one.part, one.code, dict(one.facts)) for one in unread]


def shown(change, name="Green Napoleon"):
    """A piece's description with something of it changed. `change` gets its ink, the white line's row and the tops of its lines."""
    ink = piece(name).copy()
    change(ink, *d._stat_tops(ink))
    return put(ground(1, colourful=0.5), ink)


def first_ink(ink, top, colour, wide=2):
    """Takes away the first columns that have this colour in a line of stats."""
    part = ink[top:top + d.HEIGHT, 8:d.WIDTH]
    at = int(np.flatnonzero((part == colour).all(-1).any(0))[0])
    part[:, at:at + wide] = 0


def number_of(name, label):
    ink = piece(name)
    return next(n for n, top in enumerate(d._stat_tops(ink)[1]) if d._line(ink[top:top + d.HEIGHT, 8:d.WIDTH])[0] == label)


@pytest.mark.parametrize("name", PIECES)
def test_nothing_is_said_of_a_piece_that_reads_in_full(windows, name):
    pixels = shown(lambda ink, line, tops: None, name)
    assert unread_of(pixels) == [] == shared(pixels)


def test_a_line_of_stats_is_named_by_its_label_and_says_how_far_the_reading_came(windows):
    dex = number_of("Green Napoleon", "DEX")
    count = len(d._stat_tops(piece("Green Napoleon"))[1])

    def line(code, stat="DEX", at=dex):
        return [("stat", code, {"box": 1, "line": at + 1, **({"stat": stat} if stat else {}), "lines": count, "read": count - 1})]

    def without(colour):
        def change(ink, _, tops):
            part = ink[tops[dex]:tops[dex] + d.HEIGHT, 8:d.WIDTH]
            part[(part == colour).all(-1)] = 0
        return change

    def other_sum(ink, _, tops):  # the change of another line behind the same base: every piece of it reads
        part = ink[tops[dex]:tops[dex] + d.HEIGHT, 8:d.WIDTH]
        white, filled, *_ = d._parts(part)
        values = piece("Iron Knuckle")
        for top in d._stat_tops(values)[1]:
            other = values[top:top + d.HEIGHT, 8:d.WIDTH]
            label, total, _ = d._line(other)
            if isinstance(total, int) and total != d._line(part)[1]:
                its = d._parts(other)[1]
                width = its[-1] - its[0] + 1
                if width <= filled[-1] - filled[0] + 1:
                    part[:, filled[0]:filled[-1] + 1] = 0
                    part[:, filled[-1] + 1 - width:filled[-1] + 1] = other[:, its[0]:its[-1] + 1]
                    return
        raise AssertionError("no other value fits there")

    for change, expected in (
            (lambda ink, _, tops: first_ink(ink, tops[dex], d.CREAM), line("label_unread", None)),
            (without(d.WHITE), line("no_value", None)),
            (lambda ink, _, tops: first_ink(ink, tops[dex], d.WHITE, 3), line("value_unread")),
            (without(d.MORE), line("change_unread")),
            (other_sum, line("sum_differs")),
            (lambda ink, _, tops: first_ink(ink, tops[0], d.WHITE, 3), line("word_unread", "Type", 0))):
        pixels = shown(change)
        assert unread_of(pixels) == expected, expected
        assert shared(pixels) == expected, expected


def test_the_word_after_type_is_unread_beside_numbers_that_read(windows):
    pixels = shown(lambda ink, _, tops: first_ink(ink, tops[0], d.WHITE, 3))
    numbers, = analyse(pixels, [d.EXTENSION], font_set="windows")["equipment_numbers"].value
    assert numbers.stats is not None and [code for _, code, _ in unread_of(pixels)] == ["word_unread"]


def test_a_requirement_and_the_jobs(windows):
    def level(ink, line, _):
        ink[line + d.ROW[0]:line + d.ROW[0] + 3, slice(*d.NUMBER)] = 0

    def jobs(ink, line, _):
        ink[line + d.JOB_ROWS[0] + 2, d.JOBS["thief"][0] + 2:d.JOBS["thief"][0] + 6] = (d.CAN, d.CAN, d.CANNOT, d.CANNOT)

    assert unread_of(shown(level)) == [("requirement", "unread", {"box": 1, "need": "level"})] == shared(shown(level))
    assert unread_of(shown(jobs)) == [("jobs", "unread", {"box": 1})]


def places_of(pixels):
    unread = []
    analyse(pixels, [d.EXTENSION], font_set="windows", unread=unread)
    return {(one.part, *dict(one.facts).values()): one.place for one in unread}


def test_a_requirement_s_and_the_jobs_places(windows):
    def change(ink, line, _):
        for n in (0, 2):
            ink[line + d.ROW[0] + n * d.ROW[1]:line + d.ROW[0] + n * d.ROW[1] + 3, slice(*d.NUMBER)] = 0
        ink[line + d.JOB_ROWS[0] + 2, d.JOBS["thief"][0] + 2:d.JOBS["thief"][0] + 6] = (d.CAN, d.CAN, d.CANNOT, d.CANNOT)

    line, wide = AT[1] + d._stat_tops(piece("Green Napoleon"))[0], d.NUMBER[1] - d.NUMBER[0]
    assert places_of(shown(change)) == {
        ("requirement", 1, d.REQUIREMENTS[0]): (AT[0] + d.NUMBER[0], line + d.ROW[0], wide, 7),
        ("requirement", 1, d.REQUIREMENTS[2]): (AT[0] + d.NUMBER[0], line + d.ROW[0] + 2 * d.ROW[1], wide, 7),
        ("jobs", 1): (AT[0], line + d.JOB_ROWS[0], d.WIDTH, d.JOB_ROWS[1] - d.JOB_ROWS[0])}


def test_a_label_that_is_none_of_the_list_is_not_passed_on(windows, monkeypatch):
    """The reader leaves it out itself, so the line is still named by its number."""
    dex = number_of("Green Napoleon", "DEX")
    monkeypatch.setattr(d, "LABELS", d.LABELS - {"DEX"})
    (_, code, facts), = unread_of(shown(lambda ink, _, tops: first_ink(ink, tops[dex], d.WHITE, 3)))
    assert code == "value_unread" and facts["line"] == dex + 1 and "stat" not in facts


def test_lines_that_all_read_and_are_not_all(windows):
    """Without its last line some could be hidden; one of the Cash Shop's items shows its Type alone, and lacks nothing."""
    def last_mark(ink, _, tops):
        ink[tops[-1] + d.MARK[0], d.MARK[1]:d.MARK[2]] = 0

    def second_mark(ink, _, tops):
        ink[tops[1]:, :] = 0

    def another_first(ink, _, tops):
        ink[tops[0]:tops[0] + d.HEIGHT] = ink[tops[1]:tops[1] + d.HEIGHT].copy()

    count = len(d._stat_tops(piece("Green Napoleon"))[1])
    assert unread_of(shown(last_mark)) == [("stats", "no_last_line", {"box": 1, "lines": count - 1, "read": count - 1})] == shared(shown(last_mark))
    assert unread_of(shown(another_first)) == [("stats", "no_type", {"box": 1, "lines": count, "read": count})]
    assert unread_of(shown(second_mark)) == [] == shared(shown(second_mark))


def test_an_item_that_shows_its_type_and_speed_alone_lacks_nothing():
    words, stat = [("Type", "Bow", 0), ("Attack Speed", "Fast", 0)], ("STR", 5, 0)
    for lines, codes in ((words, []), (words[:1], []), ([*words, stat], ["no_last_line"]), ([stat, (d.LAST_LINE, 7, 0)], ["no_type"])):
        tops = [130 + 20 * n for n in range(len(lines))]
        said = d._unread_lines(100, tops, lines, [[] for _ in lines], [0] * len(d.REQUIREMENTS), ("thief",))
        assert [one.code for one in said] == codes, lines


def test_nothing_is_said_of_the_stats_of_an_item_that_has_none():
    """Not even over a white window whose edge looks like the line of a piece's box."""
    pixels = picture(("Iron Ore", d.WHITE))
    pixels[320:500, 250:700] = 255
    assert unread_of(pixels, "crossover") == []


def test_the_places_are_those_of_the_parts(windows):
    """In the picture's pixels, also where a browser's picture starts a row and a column off the interface's blocks."""
    def change(ink, _, tops):
        ink[tops[1]:tops[1] + d.HEIGHT, 8:d.WIDTH][(ink[tops[1]:tops[1] + d.HEIGHT, 8:d.WIDTH] == d.WHITE).all(-1)] = 0
        ink[:d.NAME_HEIGHT, 30:32] = 0

    unread, tops = [], d._stat_tops(piece("Green Napoleon"))[1]
    analyse(shown(change), [d.EXTENSION], font_set="windows", unread=unread)
    stat, name = unread
    assert (stat.part, stat.place) == ("stat", (AT[0] + 8, AT[1] + tops[1], d.WIDTH - 8, d.HEIGHT))
    assert (name.part, name.place[:2], name.place[3]) == ("name", (AT[0] + d.NAME, AT[1]), d.NAME_HEIGHT) and 60 < name.place[2] < 120
    passed = analysis._unread("descriptions", [Reading.none("unreadable", (Unread("name", "no_ink", place=(4, 5, 6, 7)),))], d.REASONS, (100, 200), (2, 1, 0))
    assert passed == [UnreadPart("descriptions", "name", "no_ink", (), (2 * 104, 2 * 205 + 1, 12, 14))]


def test_the_worn_item_s_box_is_the_second_one(windows):
    """Its parts say so, and their places are in its own box and not in the hovered one's."""
    pixels = pair(40)
    assert unread_of(pixels) == []
    rows, columns = np.nonzero((pixels == d.DOT).all(-1))
    x = int(columns.max()) + 1 - len(d.DOT_SHAPE)
    y = int(rows[columns >= x].min())
    left, top = x - d.DOT_AT[0], y - d.DOT_AT[1]
    pixels[top:top + d.NAME_HEIGHT, left + 30:left + 32] = 0
    unread = []
    analyse(pixels, [d.EXTENSION], font_set="windows", unread=unread)
    one, = unread
    assert (one.part, one.code, dict(one.facts), one.place[:2]) == ("name", "letters_unread", {"box": 2}, (left + d.NAME, top))


def test_the_hand_on_the_worn_item_s_dot_is_not_said_of_the_hovered_one(windows):
    """Nothing is read then, and the box that is named is the second. Where both dots are hidden, the hovered item's is."""
    pixels = pair(1)
    left, top = 40, 60
    colours, where = fakes.hand("pointing")
    worn = fakes.pasted(pixels, colours, where, top - 4, left + d.BESIDE - 4)
    assert unread_of(worn) == [("box", "covered", {"box": 2})]
    worn[top + d.DOT_AT[1]:top + d.DOT_AT[1] + 5, left + d.DOT_AT[0]:left + d.DOT_AT[0] + 5] = 40
    assert unread_of(worn) == [("box", "no_dot", {"box": 1})]


def test_the_place_of_a_box_that_shows_only_its_line_is_the_hovered_one_s(windows):
    ink = piece("Iron Knuckle").copy()
    line, tops = d._stat_tops(ink)
    ink[:d.NAME_HEIGHT] = 0
    ink[tops[0]:] = 0
    unread = []
    analyse(put(put(ground(5, (420, 700)), ink, (70, 30)), piece("Dark Pilfer"), (70 + d.BESIDE, 30)), [d.EXTENSION], font_set="windows", unread=unread)
    one, = unread
    assert (one.code, dict(one.facts), one.place) == ("no_dot", {"box": 1}, (70, 30 + line - d.LINE.start, d.WIDTH, d.LINE.start + 1))


def test_the_worn_item_s_name_is_covered_only_where_its_own_box_is_at_an_edge(windows, monkeypatch):
    asked = []
    monkeypatch.setattr(d, "_hand_on_name", lambda area, x, y, width: asked.append(x) or False)
    pixels = pair(1)
    for left in (40, 40 + d.BESIDE):
        pixels[60:60 + d.NAME_HEIGHT, left + 30:left + 32] = 0
    monkeypatch.setattr(d, "_box_touches_edge", lambda picture, x, y, **more: x > d.BESIDE)
    monkeypatch.setattr(d, "_worn_box_at_edge", lambda *given: False)
    unread_of(pixels)
    assert len(asked) == 1 and asked[0] > d.BESIDE


def test_of_a_name_s_two_colours_the_one_with_more_ink_counts():
    """The hand has a little white, and so has what is behind the box: that is not why an improved item's name does not read."""
    pixels = picture(("Iron Ore (+3)", d.ORANGE))
    line = pixels[200:200 + d.NAME_HEIGHT, 300 + d.NAME:530]
    line[:, 10:12] = 0
    line[4:6, 1:3] = d.WHITE
    whole, unread = [], []
    assert d._name(pixels[200:580, 300:780], whole) is None and len({width for width, _ in whole}) == 2
    analyse(pixels, [d.EXTENSION], unread=unread)
    assert unread[0].place[2] == max(whole)[0]


@pytest.mark.parametrize("code, name, colour, change", [
    ("no_ink", "Iron Ore", d.WHITE, lambda line: line.fill(0)),
    ("letters_unread", "Iron Ore", d.WHITE, lambda line: line[:, 10:12].fill(0)),
    ("wrong_colour", "Iron Ore", d.ORANGE, None), ("wrong_colour", "Iron Ore (+3)", d.WHITE, None),
    ("end_hidden", "Iron Ore", d.WHITE, lambda line: line[:, 60:].fill(200))])
def test_why_a_name_does_not_read(code, name, colour, change):
    pixels = picture((name, colour))
    if change is not None:
        change(pixels[200:200 + d.NAME_HEIGHT, 300 + d.NAME:530])
    assert unread_of(pixels, "crossover") == [("name", code, {"box": 1})]


def test_a_name_that_no_item_has(windows):
    """The Windows letters are learned from few pictures, so a name counts only when an item has it. What it reads as is not passed on."""
    assert unread_of(picture(("Iron Ironore", d.WHITE))) == [("name", "no_such_item", {"box": 1})]
    assert unread_of(picture(("Iron Ore", d.WHITE))) == []


def test_a_name_that_is_several_items(monkeypatch):
    """No two names of the tables look alike in a known picture, so the letters are made to say so."""
    real = d._all
    monkeypatch.setattr(d, "_all", lambda which, ink: ("Iron Ore", "Gold Ore") if which == 14 else real(which, ink))
    assert unread_of(picture(("Iron Ore", d.WHITE)), "crossover") == [("name", "several_texts", {"box": 1})]


def at_the_bottom(over, letters="Iron Knuckle", form="pointing"):
    """A piece whose box the picture's bottom edge pushed up, so that the hand's lowest `over` rows lie on the rows of its name."""
    ink = piece(letters)
    pixels = ground(1, (AT[1] + ink.shape[0] + 12, 620), colourful=0.5)
    pixels = put(pixels, ink)
    colours, where = fakes.hand(form)
    lowest = int(np.flatnonzero(where.any(1))[-1])
    return fakes.pasted(pixels, colours, where, AT[1] + over - 1 - lowest, AT[0] - 2)


def test_a_name_under_the_pointer_s_hand(windows):
    """It says so where a pixel of the hand lies on the name's line, and not where the hand is just above a name that does not read for another reason."""
    for over in (6, 9):
        assert [one[:2] for one in unread_of(at_the_bottom(over)) if one[0] == "name"] == [("name", "covered")]
        assert [one[:2] for one in shared(at_the_bottom(over)) if one[0] == "name"] == [("name", "covered")]
    beside = at_the_bottom(0)
    assert unread_of(beside) == []
    beside[AT[1]:AT[1] + d.NAME_HEIGHT, AT[0] + 30:AT[0] + 32] = 0
    assert [one[:2] for one in unread_of(beside)] == [("name", "letters_unread")] == [one[:2] for one in shared(beside)]
    colours, where = fakes.hand("pointing")
    first = int(np.flatnonzero(where.any(1))[0])
    above = at_the_bottom(-60)  # its hand is far above; another stands with its first row just below the name's last
    above[AT[1]:AT[1] + d.NAME_HEIGHT, AT[0] + 30:AT[0] + 32] = 0
    below = fakes.pasted(above, colours, where, AT[1] + d.NAME_HEIGHT - first, AT[0] + 20)
    assert ("name", "letters_unread") in [one[:2] for one in unread_of(below)]


def test_the_hand_is_looked_for_only_at_an_edge(windows, monkeypatch):
    """Away from the edges the game keeps the hand above the box, and the search would take time in every picture."""
    asked = []
    monkeypatch.setattr(d, "_hand_on_name", lambda *given: asked.append(given) or False)
    ink = piece("Iron Knuckle").copy()
    ink[:d.NAME_HEIGHT, 30:32] = 0
    assert [code for _, code, _ in unread_of(put(ground(1, (600, 620), colourful=0.5), ink))] == ["letters_unread"] and not asked


def searches(pictures, monkeypatch):
    """How often the hand was searched in these pictures, which one engine reads as this system's Chrome sends them, and what each said."""
    count, said, memory, real = [], [], Kept(), d.pointer.finds
    monkeypatch.setattr(d.pointer, "finds", lambda area: count.append(1) or real(area))
    with remembering(memory):
        for seed, pixels in enumerate(pictures):
            def with_memory(*given, **more):
                return analyse(*given, **more, kept=memory)
            monkeypatch.setattr(chrome_like, "analyse", with_memory)
            _, readings, _ = analysed(through_browser(pixels, *LINED_UP, seed=seed, noise=1.0, system="windows"), [d.EXTENSION], LINED_UP, "windows")
            said.append(sorted({one.code for reading in readings.values() for one in reading.unread if one.part in ("name", "box")}))
    return len(count), said


@pytest.mark.parametrize("under_a_hand", ["name", "box"])
def test_the_hand_is_searched_once_while_the_box_stays_as_it_is(windows, monkeypatch, under_a_hand):
    """A browser's pictures of one thing differ a little, and other things move. A hand that comes or goes is noticed."""
    x, y = AT
    if under_a_hand == "name":
        covered, free = at_the_bottom(6), at_the_bottom(-60)
        free[y:y + d.NAME_HEIGHT, x + 30:x + 32] = 0
        other = "letters_unread"
    else:
        covered, free, (x, y), other = two_lines(hand_at=0), two_lines(), (300, 200), "no_dot"
    assert searches([covered] * 5, monkeypatch) == (1, [["covered"]] * 5)
    elsewhere = [covered.copy() for _ in range(3)]
    for n, pixels in enumerate(elsewhere):
        pixels[y + 60:y + 70, x + 240 + 9 * n:x + 250 + 9 * n] = 255
    assert searches(elsewhere, monkeypatch)[0] == 1
    assert searches([free, covered, free, free], monkeypatch) == (3, [[other], ["covered"], [other], [other]])


def test_an_error_in_finding_out_why_loses_nothing(windows, monkeypatch):
    def fails(*given, **more):
        raise RuntimeError("a mistake")

    monkeypatch.setattr(d.pointer, "solid", fails)
    pixels = at_the_bottom(6)
    readings = analyse(pixels, [d.EXTENSION], font_set="windows")
    assert readings["equipment_numbers"].value[0].stats is not None and readings["descriptions"].reason == "unreadable"
    assert [one[:2] for one in unread_of(pixels)] == [("name", "letters_unread")]
    dotless = covered_dot(margin(equipment(picture(("Iron Ore", d.WHITE)), 300, 200), 300, 200), 300, 200, -20, -5)
    assert unread_of(dotless, "crossover") == [("box", "no_dot", {"box": 1})]


def two_lines(hand_at=None, higher=0):
    """A piece whose name stands on two lines: they are in the middle of the box, which is a line higher and has no dot. `hand_at`: the hand's top, from the
    box's top; None where the game has it, away from the edges. `higher`: so many rows above the box have its colour too."""
    pixels = np.random.default_rng(1).integers(150, 256, (720, 1280, 3), np.uint8)
    x, top = 300, 200
    line = top + d.ABOVE_NAME + 15 + 115
    pixels[top - higher:line + 60, x - 2:x + d.NARROWEST - 2] = TINT + 40
    for n, text in enumerate(("Ink and Wash", "Bubble Ring")):
        ink = d._bold(14).draw(text, 120, start=0)
        pixels[top + 11 + 15 * n:top + 11 + 15 * n + ink.shape[0], x + 60:x + 180][ink] = d.WHITE
    equipment(pixels, x, line - 115)
    colours, where = fakes.hand("pointing")
    return fakes.pasted(pixels, colours, where, top + (d.ABOVE_NAME - 40 if hand_at is None else hand_at), x - 10)


def test_a_box_without_its_dot_is_covered_only_where_the_hand_lies_on_the_dot_s_place():
    moved = covered_dot(margin(equipment(picture(("Iron Ore", d.WHITE)), 300, 200), 300, 200), 300, 200, -20, -5)
    assert unread_of(moved, "crossover") == [("box", "covered", {"box": 1})]
    aside = margin(equipment(picture(("Iron Ore", d.WHITE)), 300, 200), 300, 200)
    aside[202:207, 303:308] = 40
    assert unread_of(covered_dot(aside, 300, 200, -20, 40), "crossover") == [("box", "no_dot", {"box": 1})]
    pixels = two_lines()
    assert unread_of(pixels, "crossover") == [("box", "no_dot", {"box": 1})]
    assert analyse(pixels, [d.EXTENSION])["descriptions"].reason == "no_dot"
    assert unread_of(two_lines(hand_at=0), "crossover") == [("box", "covered", {"box": 1})]  # pushed up under the hand: it can have a dot there
    assert unread_of(two_lines(hand_at=-82, higher=150), "crossover") == [("box", "no_dot", {"box": 1})]  # its top is not known, so nothing is said of the dot's place
    assert unread_of(picture(), "crossover") == [] == unread_of(picture(("Iron Ore", d.WHITE)), "crossover")


def test_the_hand_just_above_the_dot_s_place_does_not_cover_it():
    """The place is worked out from the box's top, to the row."""
    pixels = equipment(picture(("Iron Ore", d.WHITE)), 300, 200)
    pixels[200 - 13:200 + d.LINE.start + 10, 300 + d.NARROWEST - 6:300 + d.NARROWEST - 3] = TINT  # 13 rows above the name, as measured
    pixels[202:207, 303:308] = 40
    colours, where = fakes.hand("pointing")
    lowest = int(np.flatnonzero(where.any(1))[-1])
    left = 303 - int(np.flatnonzero(where[lowest])[0])
    for row, code in ((201, "no_dot"), (202, "covered")):
        assert unread_of(fakes.pasted(pixels, colours, where, row - lowest, left), "crossover") == [("box", code, {"box": 1})], row


def test_a_box_s_place_begins_where_names_do():
    unread = []
    analyse(two_lines(), [d.EXTENSION], unread=unread)
    line = 200 + d.ABOVE_NAME + 15 + 115
    assert unread[0].place == (300, line - d.LINE.start, d.WIDTH, d.LINE.start + 1)


def test_more_places_than_a_game_s_and_a_browser_s_picture_at_normal_size(windows):
    many = np.full((720, 1280, 3), (90, 45, 45), np.uint8)
    for n in range(d.MOST_PLACES + 1):
        equipment(many, 1000 if n % 2 else 20, 30 + 8 * (n // 2), jobs=None)
    assert unread_of(many) == [("box", "gave_up", {})]
    unread, pixels = [], shown(lambda ink, line, tops: None)
    readings = analyse(through_browser(pixels, noise=1.0, system="windows"), [d.EXTENSION], browser=True, font_set="windows", unread=unread)
    assert readings["descriptions"].reason == "unreadable" and [(one.part, one.code) for one in unread] == [("box", "normal_size")]


# --- the rows of a player's shop -----------------------------------------------------------------------------------------------------


def rows_of(window):
    unread = []
    with extend._reading_as(False, "windows"):
        shop = player_shop.read_window(window, unread)
        assert shop == player_shop.read_window(window)
    assert all(one.place == (5, 156 + 40 * (dict(one.facts)["row"] - 1), 199, 36) and one.part == "row" for one in unread)
    return shop, {dict(one.facts)["row"]: (one.code, {n: v for n, v in one.facts if n != "row"}) for one in unread}


LIST = "shop-identical-pages-1-000020-thumb62-list.png"


def test_a_shop_s_rows_say_whether_they_are_covered_and_how_far_the_reading_came():
    window = window_with(halved(LIST))
    shop, unread = rows_of(window)
    assert unread == {} and len(shop.rows) == 6
    colours, where = fakes.hand()
    name, below = player_shop.NAME_TOP, player_shop.NAME_TOP + player_shop.PRICE_BELOW
    over_name = fakes.pasted(window, colours, where, name - 14, 44)
    over_price = fakes.pasted(window, colours, where, below - 2, 44)
    assert rows_of(over_name)[1][1] == ("covered", {"name": "not_read", "price": "read"})
    assert rows_of(over_price)[1][1] == ("covered", {"name": "read", "price": "not_read"})
    lost = window.copy()  # part of a letter is missing, in the row's own colour: nothing lies there, and the name does not read
    row = lost[name:name + player_shop.LINE, player_shop.TEXT_X:player_shop.TEXT_X + player_shop.TEXT_WIDTH]
    ground_colour = np.array(player_shop.SOLD[1] if (row == player_shop.SOLD[1]).all(-1).any() else player_shop.FOR_SALE[1])
    row[4:7, 4:9] = ground_colour
    code, came = rows_of(lost)[1][1]
    assert code != "covered" and came["price"] == "read" and came["name"] in ("not_read", "not_known")


def test_a_row_s_name_that_no_item_has_and_a_count_that_does_not_read(monkeypatch):
    window = window_with(halved(LIST))
    with monkeypatch.context() as patched:
        patched.setattr(player_shop.items, "shown_anywhere", lambda *given: None)
        assert rows_of(window)[1][1][1] == {"name": "not_known", "price": "read"}
    monkeypatch.setattr(player_shop.slots, "count", lambda *given, **more: None)
    assert {"name": "read", "price": "read", "count": "not_read"} in [came for _, came in rows_of(window)[1].values()]


def test_every_code_of_a_row_is_one_of_what_its_shop_says():
    """`PlayerShop.covered` and the code are the same thing, for the plugins that ask for either."""
    assert set(player_shop.REASONS.parts["row"]) == {player_shop.ROW_CODES[said] for said in (True, False, None)}
    window = window_with(halved(LIST))
    colours, where = fakes.hand()
    for top in range(150, 200, 7):
        shop, unread = rows_of(fakes.pasted(window, colours, where, top, 30))
        assert {n + 1: player_shop.ROW_CODES[shop.covered[n]] for n, row in enumerate(shop.rows) if row is None} == {n: code for n, (code, _) in unread.items()}


# --- the engine, the host and a plugin ------------------------------------------------------------------------------------------------


def seen(pixels, time):
    from test_engine import _seen
    return replace(_seen(), pixels=pixels, time=time) if pixels is not None else Observation(time, None, None, CaptureReason.MINIMIZED)


def test_the_engine_keeps_what_the_last_picture_said():
    engine = leafpeek.Engine(frames=PushInput(clock=lambda: 1.0), keep_last_picture=True)
    dotless = two_lines()
    engine.process(seen(dotless, 1.0))
    assert [(one.reader, one.part, one.code) for one in engine.state.unread()] == [("descriptions", "box", "no_dot")]
    values, looked = engine.state._of_one_picture()
    assert looked.unread == engine.state.unread() and looked.time == 1.0
    kept = readings_file(engine._kept_picture(), "descriptions", ["descriptions"])
    assert "unread" not in kept and "no_dot" not in json.dumps({name: entry for name, entry in kept.items() if name != "values"})
    engine.process(seen(picture(("Iron Ore", d.WHITE)), 2.0))
    assert engine.state.unread() == ()
    engine.process(seen(dotless, 3.0))
    assert engine.state.unread() != ()
    assert engine.state._looked.taken
    engine.process(seen(None, 4.0))  # no picture: nothing of an older one is said
    assert engine.state.unread() == () and (engine.state._looked.taken, engine.state._looked.time) == (False, 3.0)


def test_nothing_unread_stands_beside_the_values_of_a_newer_picture():
    """The engine puts the values in place just before the rest of a picture."""
    state, one = StateView(), UnreadPart("descriptions", "name", "no_ink")
    state._looked, state._values = Looked(unread=(one,), time=1.0), {"hp": Accepted(5, 1.0, True)}
    assert state._of_one_picture()[1].unread == (one,)
    state._values = {"hp": Accepted(6, 2.0, True)}
    values, looked = state._of_one_picture()
    assert values["hp"].value == 6 and looked.unread == ()


def test_a_box_without_a_place_is_not_said_to_be_open_by_a_picture_that_did_not_look():
    """Where nothing of it reads its panel has no area, so no part asks for it before the next whole picture."""
    engine = leafpeek.Engine(frames=PushInput())
    engine.process(seen(two_lines(), 1.0))
    assert [one.part for one in engine.state.unread()] == ["box"]
    engine.process(replace(seen(two_lines(), 2.0), parts=Parts(None, False, {"status_bar": (0, 600, 1280, 120)})))
    assert engine.state.unread() == ()


def test_an_open_box_without_a_place_stays_on_the_card_while_pictures_come_in_parts():
    """A whole picture comes every 2 seconds, and the parts between them do not look for the box: "What is read" said "in the picture" and "not in the picture" by turns. Nothing is
    said of why, since only the whole pictures show it. It goes with the first whole picture that shows no box, and at once where the pictures stop."""
    engine, now, time = leafpeek.Engine(frames=PushInput()), Now({"descriptions": "descriptions"}), [0.0]

    def entries(pixels, parts=None):
        time[0] += 0.4
        engine.process(replace(seen(pixels, time[0]), parts=parts))
        values, looked = engine.state._of_one_picture()
        now.see(looked, values)
        return [(one["panel"], one["unread"]) for one in now.entries({})]

    part, whole, box = Parts(None, False, {"status_bar": (0, 600, 1280, 120)}), Parts(None, False, None), [("descriptions", [])]
    for _ in range(3):
        assert entries(two_lines(), whole) == box
        for _ in range(4):
            assert entries(two_lines(), part) == box and engine.state.unread() == ()
    closed = np.zeros_like(two_lines())
    assert entries(closed, part) == box and entries(closed, whole) == [] == entries(closed, part)
    assert entries(two_lines(), whole) == box == entries(two_lines(), part)
    assert entries(two_lines(), Parts(None, False, {"descriptions": (0, 0, 60, 60)})) == [] == entries(two_lines(), part)  # looked for there, and not found
    assert entries(two_lines(), whole) == box and entries(None) == [] == entries(two_lines(), part)
    assert entries(two_lines(), whole) == box == entries(two_lines(), part) and entries(None) == [] == entries(two_lines(), part)  # the same where the box is only perhaps open


def test_a_search_that_gave_up_gives_no_entry_in_the_parts_after_it():
    """Nobody knows whether a box is open there."""
    gave_up, now = UnreadPart("descriptions", "box", "gave_up"), Now({"descriptions": "descriptions"})
    now.see(Looked(unread=(gave_up,), time=1.0), {})
    now.see(Looked(time=1.4, perhaps=(gave_up,)), {})
    assert now.entries({}) == []


def test_a_panel_that_was_not_looked_for_keeps_what_it_said():
    engine = leafpeek.Engine(frames=PushInput())
    pixels = picture(("Iron Ore", d.ORANGE))
    engine.process(seen(pixels, 1.0))
    first = engine.state.unread()
    engine.process(replace(seen(pixels, 2.0), parts=Parts(None, False, {"status_bar": (0, 600, 1280, 120)})))
    assert engine.state.unread() == first != ()
    engine.process(replace(seen(pixels, 3.0), parts=Parts(None, False, {"descriptions": (0, 0, 100, 100)})))
    assert engine.state.unread() == ()


STATE = {"type": "state", "time": 12.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}


def received(message):
    states, kit = [], Plugin()
    kit.draw(lambda state: states.append(state) or [])
    kit._out = io.StringIO()
    kit.receive(message)
    return states[0]


def test_a_plugin_gets_them_and_an_older_host_sends_none():
    unread = unread_for_plugins([UnreadPart("descriptions", "stat", "value_unread", (("box", 1), ("stat", "Knockback Chance")), (1, 2, 3, 4)), UnreadPart("x", "y", "z")])
    message = json.loads(json.dumps({**STATE, "unread": plain(unread)}))
    message["unread"][0]["something_newer"] = 5
    first, other = received(message).unread
    assert (first.reader, first.part, first.code, dict(first.facts), first.place) == ("descriptions", "stat", "value_unread", {"box": 1, "stat": "Knockback Chance"}, (1, 2, 3, 4))
    assert (dict(other.facts), other.place) == ({}, None)
    assert received(STATE).unread == ()


def test_the_host_sends_them_with_the_values_of_the_same_picture(tmp_path, monkeypatch):
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    host.engine.process(seen(two_lines(), 1.0))
    sent = []
    monkeypatch.setattr(host._plugins, "step", lambda now, state: sent.append(state))
    host._step(1.5)
    assert [(one["reader"], one["code"]) for one in sent[0]["unread"]] == [("descriptions", "no_dot")]
