"""A plugin's own card on the web pages' Overview, `overview` (the Overview's cards, plan step 1; criteria 2 to 5): the kit makes its parts, the host checks
them as it checks `web_panel`, and a plugin, a display or a page without them is as before. The shared cases are in tests/ui_parts/."""

from __future__ import annotations

import io
import json
import re

import numpy as np
import pytest

import waiting
from leafpeek.engine.inputs import PushInput
from leafpeek.host import plugins as bridge
from leafpeek.host.host import Host
from leafpeek.host.plugins import Drawing, Wrong
from leafpeek.host.screen import Screen
from leafpeek.plugin import Box, Button, Cell, Chips, Choice, Explains, Input, Notice, Outline, Plugin, Row, Stat, Table, TableRow, When
from test_hide import make_plugin

STATE = {"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
RED, BLUE = 2000000, 2000003


def started(draw=lambda state: [], card=None, web=None):
    plugin = Plugin()
    plugin._out = io.StringIO()
    plugin.draw(draw)
    if web is not None:
        plugin.web_panel(web)
    if card is not None:
        plugin.overview(card)
    plugin.receive(STATE)
    return plugin


def last(plugin):
    return json.loads(plugin._out.getvalue().splitlines()[-1])


def raises(state):
    raise RuntimeError("no card today")


ERROR = [{"parts": [{"text": "RuntimeError: no card today"}], "colour": "#ff5050"}]


# The kit

def test_a_plugin_s_function_gives_its_card():
    seen = []
    plugin = started(lambda state: [Stat("Kills", 1), Outline(1, 2, 3, 4)], lambda state: seen.append(state.time) or [Notice("on the card"), Row("old")])
    message = last(plugin)
    assert message["overview"] == [{"type": "notice", "text": "on the card"}, {"parts": [{"text": "old"}], "colour": "#ffe060"}]
    assert [p["type"] for p in message["panel"]] == ["stat"] and len(message["shapes"]) == 1 and seen == [1.0] and "web_panel" not in message
    Drawing.of(message)


def test_a_plugin_without_such_a_function_sends_the_message_it_sent_before():
    assert last(started(lambda state: [Notice("x")])) == {"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": "x"}], "data": None}
    assert "overview" not in last(started(raises))


def test_the_function_is_asked_last_so_that_it_can_show_what_draw_found():
    order = []
    started(lambda state: order.append("draw") or [], lambda state: order.append("card") or [], lambda state: order.append("web") or [])
    assert order == ["draw", "web", "card"]


def test_what_is_clicked_typed_and_paged_there_reaches_the_plugin():
    got = []
    plugin = started(lambda state: [Row(Button("Reset", lambda: got.append("reset")))],
                     lambda state: [Input("search", "Search", got.append),
                                    Table(["A"], [TableRow(["x"], id="x", action=lambda: got.append("row"))], id="t", total=9, offset=0, page=got.append)])
    for message in ({"type": "input", "id": "search", "text": "Opal"}, {"type": "click", "id": "x"}, {"type": "page", "id": "t", "offset": 4},
                    {"type": "click", "id": "Reset"}):
        plugin.receive(message)
    assert got == ["Opal", "row", 4, "reset"]


class Counting:
    """Its method is another object each time it is named, and equal, as a plugin's own methods are."""

    def __init__(self):
        self.pauses = 0

    def pause(self):
        self.pauses += 1


def test_a_button_with_the_same_function_stands_in_the_panel_the_page_and_the_card():
    tracker = Counting()
    button = lambda state: [Row(Button("Pause", tracker.pause))]  # noqa: E731
    for where in ({"draw": button}, {"web": button}):
        plugin = started(card=button, **where)
        assert last(plugin)["overview"][0]["parts"] == [{"button": "Pause", "id": "Pause"}]
        before = tracker.pauses
        plugin.receive({"type": "click", "id": "Pause"})
        assert tracker.pauses == before + 1


@pytest.mark.parametrize("card", [
    lambda got: [Row(Button("Reset", lambda: got.append("card")))],  # another function
    lambda got: [Input("Reset", "Reset", lambda text: got.append("card"))],  # another kind
], ids=["another function", "another kind"])
@pytest.mark.parametrize("where", ["draw", "web"])
def test_an_id_that_would_do_something_else_there_is_an_error_on_the_card_and_the_other_button_stays(where, card, capsys):
    got = []
    own = lambda state: [Row(Button("Reset", lambda: got.append("own")))]  # noqa: E731
    plugin = started(card=lambda state: card(got), **{where: own})
    message = last(plugin)
    assert "'Reset'" in json.dumps(message["overview"]) and len(message["overview"]) == 1 and "something else" in json.dumps(message["overview"])
    assert message["panel" if where == "draw" else "web_panel"][0]["parts"] == [{"button": "Reset", "id": "Reset"}]
    plugin.receive({"type": "click", "id": "Reset"})
    assert got == ["own"]


def test_each_id_stands_once_within_the_card():
    tracker = Counting()
    message = last(started(card=lambda state: [Row(Button("Pause", tracker.pause)), Row(Button("Pause", tracker.pause))]))
    assert "two things have the id 'Pause'" in json.dumps(message["overview"])


def test_the_ids_of_chips_cannot_be_shared():
    """The guide says so: their functions are made anew at each drawing."""
    chips = lambda state: [Chips([Choice("all", "All")], action=print)]  # noqa: E731
    assert "'all'" in json.dumps(last(started(chips, chips))["overview"])


def test_an_error_in_the_function_stands_on_the_card_and_all_else_is_as_it_was(capsys):
    got = []
    draw = lambda state: [Stat("Kills", 1), Outline(1, 2, 3, 4), Row(Button("Go", lambda: got.append("panel")))]  # noqa: E731
    web = lambda state: [Input("search", "Search", got.append)]  # noqa: E731
    without, plugin = last(started(draw, None, web)), started(draw, raises, web)
    message = last(plugin)
    assert message.pop("overview") == ERROR and message == without
    plugin.receive({"type": "click", "id": "Go"})
    plugin.receive({"type": "input", "id": "search", "text": "Opal"})
    assert got == ["panel", "Opal"]
    assert capsys.readouterr().err.count("RuntimeError: no card today") == 1  # written once, though there were three drawings


def test_an_error_in_the_card_and_one_in_the_page_are_each_written_once(capsys):
    def no_page(state):
        raise KeyError("no page")

    plugin = started(card=raises, web=no_page)
    plugin.receive(STATE)
    plugin.finish()
    err = capsys.readouterr().err
    assert err.count("RuntimeError: no card today") == 1 and err.count("KeyError: ") == 1 and err.count("the same error again, 1 times") == 2


def test_after_an_error_in_draw_the_card_shows_it_and_the_function_is_not_asked():
    """It would show the figures of the last good drawing as if they were current."""
    asked, wrong = [], []

    def draw(state):
        if wrong:
            raise RuntimeError("no card today")
        return []

    plugin = started(draw, lambda state: asked.append(1) or [Stat("Kills", 5), Row(Button("Go", print))])
    assert len(last(plugin)["overview"]) == 2
    wrong.append(1)
    plugin.receive(STATE)
    message = last(plugin)
    assert message["overview"] == message["panel"] == ERROR and asked == [1] and plugin._actions["click"] == {}


@pytest.mark.parametrize("where", ["draw", "web", "card"])
def test_a_long_error_is_cut_so_that_the_host_takes_the_drawing(where, capsys):
    """One text may have 500 letters, and the host refuses a drawing with a longer one whole."""
    def fails(state):
        raise RuntimeError("wrong " * 200)

    given = {"draw": lambda state: [Notice("on the game")], "web": lambda state: [Notice("on the page")], "card": lambda state: [Notice("on the card")]}
    drawn = Drawing.of(last(started(**given | {where: fails})))
    said = {"draw": drawn.panel, "web": drawn.web_panel, "card": drawn.overview}
    text = said[where][0]["pieces"][0]["text"]
    assert text.startswith("RuntimeError: wrong wrong") and text.endswith("…") and 490 < len(text) <= 500
    assert where == "draw" or said["draw"][0]["text"] == "on the game"
    assert where == "web" or said["web"][0]["text"] == "on the page"
    assert "wrong " * 200 in capsys.readouterr().err  # the log has it whole


@pytest.mark.parametrize("where", ["draw", "web", "card"])
def test_an_error_with_half_a_letter_is_shown_with_a_question_mark_for_it(where, capsys):
    """As in the name of a file that is not valid text. The host refuses a drawing with such a text whole."""
    def fails(state):
        raise RuntimeError("no file caf\udce9.txt")

    drawn = Drawing.of(last(started(**{where: fails})))
    said = {"draw": drawn.panel, "web": drawn.web_panel, "card": drawn.overview}[where]
    assert said[0]["pieces"][0]["text"] == "RuntimeError: no file caf?.txt"


def test_an_error_is_cut_only_beyond_the_limit_and_never_within_a_path():
    """The host writes a folder of the computer by its name, and would not know half of one."""
    def said(words):
        def fails(state):
            raise RuntimeError(words)
        return last(started(fails))["panel"][0]["parts"][0]["text"]

    most = 500 - len("RuntimeError: ")
    assert said("x" * most) == "RuntimeError: " + "x" * most
    assert said("x" * (most + 1)) == "RuntimeError: " + "x" * (most - 1) + "…"
    for path in ("/Users/somebody/data/file", r"C:\Users\somebody\file"):
        assert said("x" * (most - 12) + f" '{path}' is not there") == "RuntimeError: " + "x" * (most - 12) + " …"


@pytest.mark.parametrize("wrong", [Box(1, 2, 3, 4), Outline(1, 2, 3, 4), "text", When([Notice("x")], counts=True),
                                   Explains(Notice("x"), [("player_shop", "seller", "unread")])], ids=lambda wrong: type(wrong).__name__)
def test_what_is_not_a_part_is_an_error_there(wrong, capsys):
    message = last(started(lambda state: [Notice("x")], lambda state: [wrong]))
    assert "TypeError" in message["overview"][0]["parts"][0]["text"] and message["panel"][0]["type"] == "notice"


# The host's check: the shared cases hold the places; here, what is counted and gathered over all three

def drawing(panel=(), web=(), card=()):
    return {"type": "draw", "shapes": [], "panel": list(panel), "web_panel": list(web), "overview": list(card), "data": None}


@pytest.mark.parametrize("what, third", [
    ("panel entries", lambda which: [{"type": "notice", "text": ""}] * (bridge.MOST_PANEL // 3)),
    ("letters", lambda which: [{"type": "notice", "text": "x" * 500}] * (bridge.MOST_LETTERS // 1500)),
    ("ids", lambda which: [{"type": "chips", "choices": [{"id": f"{which}{n}", "text": "x"} for n in range(bridge.MOST_IDS // 3)]}])])
def test_the_limits_count_the_three_together(what, third):
    more = {"ids": [{"type": "chips", "choices": [{"id": f"more{n}", "text": "x"} for n in range(3)]}],
            "letters": [{"type": "notice", "text": "x" * 500}] * 3}.get(what, [{"type": "notice", "text": "x"}] * 3)
    Drawing.of(drawing(third("a"), third("b"), third("c")))
    for lists in ((third("a") + more, third("b"), third("c")), (third("a"), third("b"), third("c") + more)):
        with pytest.raises(Wrong, match=f"too much to draw: more than [0-9,]+ {what}"):
            Drawing.of(drawing(*lists))


def test_its_items_are_gathered_too():
    table = lambda item: Table(["Item"], [[Cell("x", item=item)]]).message()  # noqa: E731
    assert Drawing.of(drawing([table(RED)], [], [table("Blue Potion")])).items == {RED, BLUE}


def test_a_part_of_the_card_has_no_when():
    with pytest.raises(Wrong, match="overview 1"):
        Drawing.of(drawing(card=[{"type": "notice", "text": "x", "when": {"counts": True}}]))


SHOWS_PATHS = """
from leafpeek.plugin import Button, Notice, Plugin, Row
plugin = Plugin()
plugin.draw(lambda state: [Notice("on the game")])
plugin.overview(lambda state: [Notice(__file__), Row(Button("one", print, id=__file__), tone="neutral")])
plugin.run()
"""


@pytest.mark.parametrize("hides", [True, False])
def test_the_folders_in_its_texts_are_hidden_as_in_the_panel(tmp_path, hides):
    make_plugin(tmp_path / "more", "shows", SHOWS_PATHS)
    frames = PushInput()
    host = Host(frames, tmp_path / "player", [tmp_path / "more"], hide_computer=hides)
    host.start()
    try:
        shown = lambda: next(p for p in host.view()["plugins"] if p["name"] == "shows")  # noqa: E731
        frames.submit(np.zeros((20, 20, 3), np.uint8))
        waiting.until(lambda: shown()["overview"], 20, "the plugin did not draw; a view has no event")
        notice, row = shown()["overview"]
    finally:
        host.stop()
    assert (str(tmp_path) in notice["text"]) is not hides and ("<plugins>" in notice["text"]) is hides
    assert str(tmp_path) in row["pieces"][0]["id"]  # a click sends it back


def test_the_overlay_draws_the_same_with_and_without_it():
    """It does not even read the card's parts, which it would do for every view."""
    def view(card):
        message = {"type": "draw", "shapes": [], "panel": [Notice("on the game").message()], "data": None} | ({} if card is None else {"overview": card})
        return {"picture": [1000, 700], "scale": 1, "areas": {}, "notices": [], "settings": {},
                "plugins": [{"name": "a", "title": "A", "on": True, "problem": "", **Drawing.of(message).to_json()}]}

    drawn = []
    for card in (None, [], [Notice("on the card").message()]):
        screen = Screen(lambda message: None)
        drawn.append([re.sub(r"0x[0-9a-fA-F]+", "", repr(shape)) for shape in screen.shapes(view(card))])  # a function's address is no part of it
    assert drawn[0] == drawn[1] == drawn[2] and "on the game" in str(drawn[0]) and "on the card" not in str(drawn[2])
    assert screen._plugins[0].drawing["panel"] and screen._plugins[0].drawing["overview"] is None
