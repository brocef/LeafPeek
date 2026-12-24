"""What the Debugger says of each part that does not read: an outline, a line beside it, and the same line in its panel (work item
2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and, criterion 12). The parts come from the readers
themselves, over the made-up pictures of test_unread.py, or are made here where only their number or their place matters."""

from __future__ import annotations

import sys
from dataclasses import replace
from itertools import combinations, product

import cv2
import pytest

import fakes
from leafpeek import extend
from leafpeek.builtin import descriptions as d, player_shop
from leafpeek.engine.analysis import analyse
from leafpeek.host.plugins import Drawing, Manifest, areas_for_plugins, plain, unread_for_plugins
from leafpeek.plugin import Area, Box, Row, State, Text, Unread, Value
from leafpeek.plugins.debugger import main, unread as words
from on_overlay import on_display
from test_debugger import GROUPS, KEY, SHOP_AREA, SIX_ROWS, _covered, drawn, fresh  # noqa: F401 - `fresh` is a fixture
from test_descriptions_browser import AT, ground, pair, piece, put
from test_remembered_on_real_pictures import COVERED
from test_unread import at_the_bottom, first_ink, number_of, shown, two_lines

SIZE = 1280, 720  # of the made-up game, in pixels of its interface


@pytest.fixture(autouse=True)
def windows_letters():
    with extend._reading_as(False, "windows"):
        yield


def state_of(pixels, time=1.0, end=SIZE):
    """What the plugin gets of a picture with item details. `end`: how far the areas go, which is all that a plugin knows of the picture's size."""
    areas, unread = {}, []
    readings = analyse(pixels.copy(), [d.EXTENSION], areas, font_set="windows", unread=unread)
    values = {name: Value(plain(one.value), time, True) for name, one in readings.items() if one.value is not None}
    known = {name: Area(**one) for name, one in plain(areas_for_plugins(areas)).items()} | {"gain_lines": Area(end[0] - 200, end[1] - 100, 200, 100, "", 1)}
    return State(time, values, known, 1, picture_time=time, unread=tuple(map(Unread.of, unread_for_plugins(unread))))


def said_of(state):
    """The lines on the game, those of the panel, and the outlines in red."""
    items = on_display(main.unread(state))
    return ([one.text for one in items if isinstance(one, Text) and len(one.text) > 3], [one.parts[0] for one in items if isinstance(one, Row)],
            [(one.x, one.y, one.width, one.height) for one in items if isinstance(one, Box) and one.colour == main.RED])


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


# --- from the readers to the game --------------------------------------------------------------------------------------------------


def test_a_line_of_stats_is_outlined_and_named():
    dex = number_of("Green Napoleon", "DEX")
    pixels, top = shown(lambda ink, _, tops: first_ink(ink, tops[dex], d.WHITE, 3)), d._stat_tops(piece("Green Napoleon"))[1][dex]
    game, panel, outlined = said_of(state_of(pixels))
    assert game == [f"a. line {dex + 1} (DEX) of 5: label read, value not [stat value_unread]"]
    assert panel == [f"a. under the mouse, line {dex + 1} (DEX) of 5: label read, value not (4 of the 5 lines read) [descriptions stat value_unread]"]
    assert outlined == [(AT[0] + 8, AT[1] + top, d.WIDTH - 8, d.HEIGHT)]


def test_the_hand_on_a_name():
    game, panel, outlined = said_of(state_of(at_the_bottom(6)))
    assert game == ["a. name: the pointer lies on it [name covered]"] and panel == ["a. under the mouse, name: the pointer lies on it [descriptions name covered]"]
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
    assert game == ["a. under the mouse, lines 2 (STR) and 3 (Weapon Def.) of 6: label read, value not [stat value_unread]", "b. worn, name: not all of its letters read [name letters_unread]"]
    assert [line.split(",")[0] for line in panel] == ["a. under the mouse", "b. worn"] and len(outlined) == 3


def test_what_all_reads_says_nothing():
    state = state_of(pair(40))
    assert said_of(state) == ([], [], []) and state.unread == ()


def test_a_part_without_a_place_is_in_the_panel_alone():
    game, panel, outlined = said_of(State(1.0, {}, {}, unread=(Unread("descriptions", "box", "gave_up", {}, None),)))
    assert game == outlined == [] and panel == ["a. too many places look like an item's details, so none is read [descriptions box gave_up]"]


def test_the_outline_of_a_whole_area_gives_way_to_its_parts():
    """A name that does not read leaves the reader's area without a value. Its red outline is far larger than the box, and says less."""
    state = state_of(at_the_bottom(6))
    assert state.areas["descriptions"].reason == "unreadable"
    assert "unreadable" not in [one.text for one in on_display(main.boxes(state)) if isinstance(one, Text)]
    assert "unreadable" in [one.text for one in on_display(main.boxes(replace(state, unread=()))) if isinstance(one, Text)]
    without_place = replace(state, unread=(Unread("descriptions", "box", "normal_size", {}, None),))
    assert "unreadable" in [one.text for one in on_display(main.boxes(without_place)) if isinstance(one, Text)]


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
    """Where a text is drawn at most."""
    width, height = words.wide(text.text, text.size), text.size * words.LINE
    return text.x - width if text.right else text.x, text.y, text.x if text.right else text.x + width, text.y + height


def _meet(a, b):
    return a[0] < b[2] - 0.01 and b[0] < a[2] - 0.01 and a[1] < b[3] - 0.01 and b[1] < a[3] - 0.01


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
        assert not any(_meet(line, box) for line in lines for box in boxes), (left, top, count)
        assert all(line[0] >= 0 and line[1] >= 0 and line[2] <= scale * SIZE[0] and line[3] <= scale * SIZE[1] for line in lines), (left, top, count)
        tags = [_rect(one) for one in texts if len(one.text) <= 3]
        parts = [words.edges(one.place) for one in state.unread]
        assert not any(_meet(tag, part) for tag in tags for part in parts), (left, top, count)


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


@pytest.mark.skipif(sys.platform != "darwin", reason="measures with the Mac's font")
def test_the_width_counted_on_is_enough_for_the_mac_s_font():
    from leafpeek import look
    from leafpeek.platform.mac.overlay import measure
    step = look.step("label")
    game = [*said_of(with_boxes(300, count=9))[0], *said_of(state_of(two_boxes()))[0], *(f"a. {text} [box covered]" for text in words.BOX.values()),
            "2. covered, nothing read; from 12 s ago [row covered]", "?+2. in plain view, but not read: name and price read, count not read [row in_view]"]
    for text, size in product(game, (6, 10, 20, 28)):
        assert measure(text, "system", step.weight, size) + 0.8 * size <= words.wide(text, size), text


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
    items = on_display(main.items(state, memory=memory))
    return ([(one.text, one.colour) for one in items if isinstance(one, Text) and "[" in one.text], [one.parts[0] for one in items if isinstance(one, Row) and one.tone],
            [(int((one.y - 312 - state.areas["player_shop"].y) // 80) + 1, one.colour) for one in items if isinstance(one, Box)])


def test_a_covered_row_says_why_and_a_remembered_one_how_old_it_is():
    memory = main.Remembered()
    list(main.items(shop_state(_covered(SIX_ROWS, 4), 1.0, area=FAR), memory=memory))
    game, panel, outlined = rows_said(shop_state(_covered(SIX_ROWS, 2, 4), 3.0, area=FAR), memory)
    assert game == [("3. covered, nothing read; from 2 s ago [row covered]", main.REMEMBERED), ("5. covered, nothing read [row covered]", main.RED)]
    assert panel == ["rows 3 and 5: covered, nothing read [player_shop row covered]"]
    assert sorted(outlined) == [(1, main.GREEN), (2, main.GREEN), (3, main.REMEMBERED), (4, main.GREEN), (5, main.RED), (6, main.GREEN)]


def test_rows_with_different_reasons_have_a_line_each_in_the_panel():
    state = shop_state(_covered(SIX_ROWS, 0, 1, 2), 1.0, (1, "covered", {"name": "read", "price": "not_read"}), (2, "covered", {"name": "read", "price": "not_read"}),
                       (3, "in_view", {"name": "not_known", "price": "read"}))
    assert rows_said(state, main.Remembered())[1] == ["rows 1 and 2: covered: name read, price not read [player_shop row covered]",
                                                      "row 3: in plain view, but not read: name fits no item, or several, price read [player_shop row in_view]"]


def test_a_place_past_the_list_s_end_says_so():
    memory = main.Remembered()
    list(main.items(shop_state(SIX_ROWS[:2], 1.0), memory=memory))
    game, panel, _ = rows_said(shop_state([*SIX_ROWS[:2], None], 1.5), memory)
    assert game == [(f"3. {main.PAST_THE_END} [row covered]", main.RED)] and panel == [f"row 3: {main.PAST_THE_END} [player_shop row covered]"]


def test_a_row_has_its_number_in_the_shop():
    page_two = {"first_row_visible": False, "last_row_visible": False, "scroll_position": 93}
    assert rows_said(shop_state(_covered(SIX_ROWS, 2), 1.0, **page_two), main.Remembered())[1][0].startswith("row 9: ")
    assert rows_said(shop_state(_covered(SIX_ROWS, 2), 1.0), None)[1][0].startswith("row ?+3: ")  # without a memory nothing knows the page


@pytest.mark.parametrize("age, colour", [(1.0, main.REMEMBERED), (5.0, main.RED)])
def test_rows_are_named_beside_a_value_that_is_not_accepted_now(age, colour):
    """During an identity check: the shop's last value is drawn for 2 seconds more, and what does not read now is said all the same."""
    state = shop_state(SIX_ROWS, 1.0 + age, (2, "covered", {}), visible=False, read_at=1.0, area=FAR)
    game, panel, outlined = rows_said(state, main.Remembered())
    assert [one[1] for one in game] == [colour] and panel == ["row ?+2: covered [player_shop row covered]"]
    assert [where[1] for where in outlined if where[0] == 2] == [colour]
    assert (" from 1 s ago" in game[0][0]) == (colour == main.REMEMBERED)


@pytest.mark.parametrize("left, side", [(900, "left"), (200, "right"), (1500, "left"), (0, "right")])
def test_a_shop_s_lines_stand_beside_its_window(left, side):
    state = shop_state([None] * 6, 1.0, area=Area(left, 100, 1024, 800, "", 2))
    lines = [_rect(one) for one in on_display(main.items(state, memory=main.Remembered())) if isinstance(one, Text)]
    assert len(lines) == 6 and not any(_meet(a, b) for a, b in combinations(lines, 2))
    assert all(line[2] <= left if side == "left" else line[0] >= left + 1024 for line in lines)
    assert all(abs((line[1] + line[3]) / 2 - (100 + 312 + 80 * n + 36)) < 1 for n, line in enumerate(lines))  # level with its row


def test_without_room_beside_the_window_the_lines_do_not_lie_over_the_rows():
    state = shop_state([None] * 6, 1.0, area=Area(100, 100, 1024, 800, "", 2))
    state = replace(state, areas={**state.areas, "exp_text": Area(0, 0, 1130, 900, "", 2)})
    lines = [_rect(one) for one in on_display(main.items(state, memory=main.Remembered())) if isinstance(one, Text)]
    assert len(lines) == 6 and all(100 + 10 + 398 <= line[0] < 100 + 1024 for line in lines)


def test_the_covered_rows_of_a_real_picture():
    """The owner's cut picture of a shop, with an item's details over rows 2 to 4."""
    window = cv2.imread(str(COVERED / "ps-t8.png"))
    canvas, told = fakes.np.zeros((400, 512, 3), fakes.np.uint8), []
    canvas[150:150 + window.shape[0], :window.shape[1]] = window
    value = plain(player_shop.read_window(canvas, told))
    parts = tuple(Unread("player_shop", one.part, one.code, dict(one.facts), one.place) for one in told)
    state = State(1.0, {"player_shop": Value({**value, "title": "Made-up wares"}, 1.0, True)}, {"player_shop": Area(0, 0, 512, 400, "", 1)}, unread=parts)
    assert rows_said(state, main.Remembered())[1] == ["rows 2, 3 and 4: covered, nothing read [player_shop row covered]"]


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
    checked = Drawing.of(message, Manifest.read(COVERED.parents[3] / "leafpeek" / "plugins" / "debugger").groups)
    assert "in 5000 places" in str(checked.panel) and len(checked.shapes) < 200
