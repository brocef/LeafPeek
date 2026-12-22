"""Parts for web pages alone, `web_panel` (the Market Analyzer's page item, plan step 1; criteria 3 and 4): the kit makes them, the host
checks them as it checks `panel`, and a plugin, a display or a page without them is as before. The shared cases are in tests/ui_parts/."""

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
from leafpeek.plugin import Box, Button, Cell, Chart, Input, Notice, Outline, Plugin, Row, Series, Stat, Table, TableRow
from test_hide import make_plugin

STATE = {"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
RED, BLUE = 2000000, 2000003


def started(draw=lambda state: [], web=None):
    plugin = Plugin()
    plugin._out = io.StringIO()
    plugin.draw(draw)
    if web is not None:
        plugin.web_panel(web)
    plugin.receive(STATE)
    return plugin


def last(plugin):
    return json.loads(plugin._out.getvalue().splitlines()[-1])


# The kit

def test_a_plugin_s_function_gives_the_parts_for_web_pages():
    seen = []
    plugin = started(lambda state: [Stat("Kills", 1), Outline(1, 2, 3, 4)], lambda state: seen.append(state.time) or [Notice("on the page"), Row("old")])
    message = last(plugin)
    assert message["web_panel"] == [{"type": "notice", "text": "on the page"}, {"parts": [{"text": "old"}], "colour": "#ffe060"}]
    assert [p["type"] for p in message["panel"]] == ["stat"] and len(message["shapes"]) == 1 and seen == [1.0]
    Drawing.of(message)


def test_a_plugin_without_such_a_function_sends_the_message_it_sent_before():
    assert last(started(lambda state: [Notice("x")])) == {"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": "x"}], "data": None}


def test_the_function_is_asked_after_draw_so_that_it_can_show_what_draw_found():
    order = []
    started(lambda state: order.append("draw") or [], lambda state: order.append("web") or [])
    assert order == ["draw", "web"]


def test_what_is_clicked_typed_and_paged_there_reaches_the_plugin():
    got = []
    plugin = started(lambda state: [Row(Button("Reset", lambda: got.append("reset")))],
                     lambda state: [Input("search", "Search", got.append),
                                    Table(["A"], [TableRow(["x"], id="x", action=lambda: got.append("row"))], id="t", total=9, offset=0, page=got.append)])
    for message in ({"type": "input", "id": "search", "text": "Opal"}, {"type": "click", "id": "x"}, {"type": "page", "id": "t", "offset": 4},
                    {"type": "click", "id": "Reset"}):
        plugin.receive(message)
    assert got == ["Opal", "row", 4, "reset"]


def test_an_id_in_both_panels_is_refused_by_the_kit_and_the_panel_stays():
    got = []
    plugin = started(lambda state: [Row(Button("Reset", lambda: got.append("panel")))], lambda state: [Row(Button("Reset", lambda: got.append("page")))])
    message = last(plugin)
    assert "two things have the id 'Reset'" in json.dumps(message["web_panel"]) and message["panel"][0]["parts"] == [{"button": "Reset", "id": "Reset"}]
    plugin.receive({"type": "click", "id": "Reset"})
    assert got == ["panel"]


def _raises(state):
    raise RuntimeError("no page today")


def test_an_error_in_the_function_shows_on_the_page_and_the_panel_and_the_shapes_are_still_drawn(capsys):
    message = last(started(lambda state: [Stat("Kills", 1), Outline(1, 2, 3, 4)], _raises))
    assert message["web_panel"] == [{"parts": [{"text": "RuntimeError: no page today"}], "colour": "#ff5050"}]
    assert message["panel"] == [{"type": "stat", "label": "Kills", "value": {"number": 1}}] and len(message["shapes"]) == 1
    assert "no page today" in capsys.readouterr().err


def test_an_error_in_draw_leaves_the_page_s_parts_and_what_they_do():
    got = []
    plugin = started(_raises, lambda state: [Input("search", "Search", got.append)])
    message = last(plugin)
    assert "no page today" in json.dumps(message["panel"]) and message["web_panel"][0]["type"] == "input"
    plugin.receive({"type": "input", "id": "search", "text": "Opal"})
    assert got == ["Opal"]


@pytest.mark.parametrize("wrong", [Box(1, 2, 3, 4), Outline(1, 2, 3, 4), "text"])
def test_what_is_not_a_part_is_an_error_there(wrong, capsys):
    message = last(started(lambda state: [Notice("x")], lambda state: [wrong]))
    assert "TypeError" in message["web_panel"][0]["parts"][0]["text"] and message["panel"][0]["type"] == "notice"


# The host's check: the shared cases hold the places; here, what is counted and gathered over both

def drawing(panel=(), web=()):
    return {"type": "draw", "shapes": [], "panel": list(panel), "web_panel": list(web), "data": None}


def _chart(points):
    return Chart([Series("s", [(n, 1) for n in range(points)])]).message()


def _ids(first, count):
    return {"type": "chips", "choices": [{"id": f"{first}{n}", "text": "x"} for n in range(count)]}


@pytest.mark.parametrize("what, half", [
    ("panel entries", lambda which: [{"type": "notice", "text": ""}] * (bridge.MOST_PANEL // 2)),
    ("chart points", lambda which: [_chart(bridge.MOST_POINTS // 2)]),
    ("letters", lambda which: [{"type": "notice", "text": "x" * 500}] * (bridge.MOST_LETTERS // 1000)),
    ("ids", lambda which: [_ids(which, bridge.MOST_IDS // 2)]),
    ("buttons in rows", lambda which: [{"type": "row", "pieces": [{"button": "x", "id": f"{which}{n}"} for n in range(bridge.MOST_BUTTONS // 2)]}]),
    ("shapes and pieces of today's rows together", lambda which: [{"parts": [], "colour": "#ffffff"}] * (bridge.MOST_DRAWN // 2))])
def test_the_limits_count_both_together(what, half):
    more = {"chart points": [_chart(1)], "ids": [_ids("more", 1)], "buttons in rows": [{"type": "row", "pieces": [{"button": "x", "id": "more"}]}],
            "shapes and pieces of today's rows together": [{"parts": [], "colour": "#ffffff"}]}.get(what, [{"type": "notice", "text": "x"}])
    Drawing.of(drawing(half("a"), half("b")))  # at the limit
    for panel, web in ((half("a") + more, half("b")), (half("a"), half("b") + more)):
        with pytest.raises(Wrong, match=f"too much to draw: more than [0-9,]+ {what}"):
            Drawing.of(drawing(panel, web))


def test_the_items_of_both_are_gathered():
    table = lambda item: Table(["Item"], [[Cell("x", item=item)]]).message()  # noqa: E731
    assert Drawing.of(drawing([table(RED)], [table("Blue Potion")])).items == {RED, BLUE}


def test_parts_nested_past_python_s_own_limit_are_refused():
    deep = {"type": "notice", "text": "x"}
    for _ in range(5000):
        deep = {"type": "section", "title": "", "parts": [deep]}
    with pytest.raises(Wrong):
        Drawing.of(drawing([], [deep]))


SHOWS_PATHS = """
from leafpeek.plugin import Button, Notice, Plugin, Row
plugin = Plugin()
plugin.draw(lambda state: [Notice("on the game")])
plugin.web_panel(lambda state: [Notice(__file__), Row(Button("one", print, id=__file__), tone="neutral")])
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
        waiting.until(lambda: shown()["web_panel"], 20, "the plugin did not draw; a view has no event")
        notice, row = shown()["web_panel"]
    finally:
        host.stop()
    assert (str(tmp_path) in notice["text"]) is not hides and ("<plugins>" in notice["text"]) is hides
    assert str(tmp_path) in row["pieces"][0]["id"]  # a click sends it back


def test_the_overlay_draws_the_panel_alone():
    """It does not even read the page's parts, which it would do for every view."""
    def view(web):
        return {"picture": [1000, 700], "scale": 1, "areas": {}, "notices": [], "settings": {},
                "plugins": [{"name": "a", "title": "A", "on": True, "problem": "", "shown": True, **Drawing.of(drawing([Notice("on the game").message()], web)).to_json()}]}

    drawn = []
    for web in ([], [Notice("on the page").message()]):
        screen = Screen(lambda message: None)
        drawn.append([re.sub(r"0x[0-9a-fA-F]+", "", repr(shape)) for shape in screen.shapes(view(web))])  # a function's address is no part of it
    assert drawn[0] == drawn[1] and "on the game" in str(drawn[0]) and "on the page" not in str(drawn[1])
    assert screen._plugins[0].drawing["panel"] and screen._plugins[0].drawing["web_panel"] is None
