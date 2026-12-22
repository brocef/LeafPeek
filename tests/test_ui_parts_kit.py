"""The plugin kit's UI parts, tones and shapes (UI parts item, plan step 1; spec criteria 5 and 6, the kit's side)."""

from __future__ import annotations

import io
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

import leafpeek.plugin as kit
from leafpeek.host import ui_parts
from leafpeek.plugin import (Button, Cell, Chart, Chips, Choice, Input, Label, Line, Notice, Outline, Pairs, Plugin, Progress, Row,
                             Section, Series, Stat, Table, TableRow)

BIGGEST = 2**53 - 1
STATE = {"type": "state", "time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}


def started(draw, hello=None):
    """A plugin with this draw function, after `hello` and one state; what it sent is in `sent`."""
    plugin = Plugin()
    plugin._out = io.StringIO()
    plugin.draw(draw)
    plugin.receive(hello or {"type": "hello", "protocol": 1, "data_folder": ".", "leafpeek": "9.9.9"})
    plugin.receive(STATE)
    return plugin


def sent(plugin):
    return [json.loads(line) for line in plugin._out.getvalue().splitlines()]


def test_every_name_the_request_lists_is_in_the_kit():
    for name in ("Pairs", "Stat", "Progress", "Notice", "Table", "TableRow", "Cell", "Section", "Chart", "Series", "Band",
                 "Reference", "TimeRange", "Chips", "Choice", "Input", "Outline", "Label", "TONES", "Row", "Button", "Line"):
        assert hasattr(kit, name) and name in kit.__all__
    assert kit.TONES == ("good", "bad", "warning", "unknown", "remembered", "info", "neutral")


def test_each_part_s_message_leaves_out_its_defaults():
    assert Notice("hi").message() == {"type": "notice", "text": "hi"}
    assert Stat("Kills", Cell(number=12, unit="today"), tone="good").message() == \
        {"type": "stat", "label": "Kills", "value": {"number": 12, "unit": "today"}, "tone": "good"}
    assert Progress("Level", None).message() == {"type": "progress", "label": "Level", "fraction": None}
    assert Pairs([("a", "x"), ("b", 2)]).message() == {"type": "pairs", "pairs": [{"label": "a", "value": "x"}, {"label": "b", "value": {"number": 2}}]}
    assert Section("S", [Notice("n")], folded=True).message() == {"type": "section", "title": "S", "parts": [{"type": "notice", "text": "n"}], "folded": True}
    assert Chips([Choice("a", "A", 3), Choice("b", "B")], chosen="a").message() == \
        {"type": "chips", "choices": [{"id": "a", "text": "A", "count": 3}, {"id": "b", "text": "B"}], "chosen": "a"}
    assert Input("search", "Search", print, placeholder="Item").message() == {"type": "input", "id": "search", "button": "Search", "placeholder": "Item"}
    assert Chart([Series("s", [(1, 2)], style="dots", mark="down", tone="good")], clip=(None, 5)).message() == \
        {"type": "chart", "series": [{"name": "s", "points": [[1, 2]], "style": "dots", "tone": "good", "mark": "down"}], "clip": {"high": 5}}
    assert Table(["A"], [["x"]], sort=0, descending=True).message() == \
        {"type": "table", "columns": ["A"], "rows": [{"cells": ["x"]}], "sort": {"column": 0, "descending": True}}


def test_shapes_and_line_as_before():
    assert Outline(1, 2, 3, 4, tone="bad").message() == {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "bad"}
    assert Label(1, 2, "x", style="chip", tone="good", strength=1).message() == \
        {"shape": "label", "x": 1, "y": 2, "text": "x", "style": "chip", "tone": "good", "strength": 1}
    assert Line(1, 2, 3, 4).message() == {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "colour": "#00ff00"}
    assert Line(1, 2, 3, 4, "#123456").message()["colour"] == "#123456"
    assert Line(1, 2, 3, 4, tone="info", thickness=2).message() == {"shape": "line", "x1": 1, "y1": 2, "x2": 3, "y2": 4, "tone": "info", "thickness": 2}


@pytest.mark.parametrize("make", [
    lambda: Notice("x", tone="purple"),
    lambda: Cell("x", tone="warning", strength=2),
    lambda: Stat("a", 2**53),
    lambda: Stat("a", Cell(number=-2**53)),
    lambda: Stat("a", True),
    lambda: Stat("a", Cell(number=True)),
    lambda: Cell(price_range=(5, 3)),
    lambda: Cell(price=-1),
    lambda: Outline(1, 2, 3, 4, tone="good", colour="#ffffff"),
    lambda: Label(1, 2, "x", mark="sideways"),
    lambda: Progress("a", 1.5),
    lambda: Table(["A", "B"], [["only one"]]),
    lambda: Chart([Series("s", [(1, float("nan"))])]),
])
def test_a_wrong_field_raises_where_it_is_made(make):
    with pytest.raises(ValueError):
        make()


def test_a_cell_names_its_item():
    assert Cell("Red Potion", item="Red Potion").message() == {"text": "Red Potion", "item": "Red Potion"}
    assert Cell(button=Button("Leaf", print), item=4000011).message() == {"button": {"text": "Leaf", "id": "Leaf"}, "item": 4000011}
    assert "item" not in Cell("Red Potion").message()


@pytest.mark.parametrize("make", [
    lambda: Cell("x", item=True), lambda: Cell("x", item=0), lambda: Cell("x", item=1.5), lambda: Cell(price=5, item=2000000),
    lambda: Stat("a", Cell("x", item=2000000)), lambda: Pairs([("a", Cell("x", item="Red Potion"))])])
def test_an_item_is_only_for_a_table_s_cell(make):
    with pytest.raises(ValueError):
        make()


def test_the_kit_loads_neither_the_icons_nor_opencv():
    """A plugin's program checks its parts with the host's check, and only the host looks icons up."""
    code = ("import sys; from leafpeek.plugin import Cell, Table; Table(['A'], [[Cell('x', item='Leaf')]]); "
            "print([m for m in ('cv2', 'leafpeek.tables.icons') if m in sys.modules])")
    assert subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8", timeout=60, check=True).stdout.strip() == "[]"


def test_numbers_at_the_bound_are_kept():
    assert Stat("a", BIGGEST).message()["value"] == {"number": BIGGEST}
    assert Stat("a", -BIGGEST).message()["value"] == {"number": -BIGGEST}


def test_rows_both_ways():
    assert Row("a", Button("Go", print)).message() == {"parts": [{"text": "a"}, {"button": "Go", "id": "Go"}], "colour": "#ffe060"}
    assert Row("a", colour="#ff5050").message() == {"parts": [{"text": "a"}], "colour": "#ff5050"}
    assert Row("a", Button("Go", print, id="go"), tone="good", mark="none").message() == \
        {"type": "row", "pieces": [{"text": "a"}, {"button": "Go", "id": "go"}], "mark": "none", "tone": "good"}
    assert Row("a", mono=True).message() == {"type": "row", "pieces": [{"text": "a"}], "mono": True}
    with pytest.raises(TypeError):
        Row("a", colour="#ff5050", tone="bad")
    with pytest.raises(TypeError):
        Row("a", colour="#ff5050", wrap=True)
    with pytest.raises(ValueError):
        Row("a", tone="purple")


def test_a_row_asks_to_be_wrapped_only_when_told():
    assert Row("text", wrap=True, tone="good").message() == {"type": "row", "pieces": [{"text": "text"}], "wrap": True, "tone": "good"}
    assert Row("text", wrap=True).message() == {"type": "row", "pieces": [{"text": "text"}], "wrap": True}
    assert "wrap" not in Row("text").message() and "wrap" not in Row("text", tone="good").message()


def test_two_things_with_one_id_are_refused():
    def draw(state):
        return [Row(Button("go", print)), Chips([Choice("go", "Go")])]

    plugin = started(draw)
    assert "two things have the id 'go'" in json.dumps(sent(plugin)[-1]["panel"])


def test_input_page_chips_and_table_rows_reach_their_actions():
    got = []

    def draw(state):
        return [Input("search", "Search", lambda text: got.append(("input", text))),
                Table(["Item"], [TableRow(["Opal"], id="opal", action=lambda: got.append("row")), TableRow(["Topaz"], id="topaz")],
                      id="items", total=100, offset=0, page=lambda offset: got.append(("page", offset))),
                Chips([Choice("ore", "Ore"), Choice("etc", "Etc")], action=lambda chosen: got.append(("chip", chosen))),
                Stat("Buy", Cell(button=Button("Buy", lambda: got.append("buy"), id="buy")))]

    clicked = []
    plugin = started(draw)
    plugin.on_click(clicked.append)
    before = len(sent(plugin))
    plugin.receive({"type": "input", "id": "search", "text": "Opal"})
    plugin.receive({"type": "page", "id": "items", "offset": 50})
    plugin.receive({"type": "click", "id": "opal"})
    plugin.receive({"type": "click", "id": "etc"})
    plugin.receive({"type": "click", "id": "buy"})
    plugin.receive({"type": "click", "id": "topaz"})  # a row without an action: the plugin's own on_click
    plugin.receive({"type": "input", "id": "nothing", "text": "x"})  # an unknown id is ignored
    assert got == [("input", "Opal"), ("page", 50), "row", ("chip", "etc"), "buy"] and clicked == ["topaz"]
    assert len(sent(plugin)) - before == 7  # a new drawing after each, as after a click


def test_the_draw_message_holds_parts_and_shapes_in_order():
    plugin = started(lambda state: [Row("old"), Notice("new"), Outline(1, 2, 3, 4), kit.Box(1, 2, 3, 4)])
    message = sent(plugin)[-1]
    assert message["panel"] == [{"parts": [{"text": "old"}], "colour": "#ffe060"}, {"type": "notice", "text": "new"}]
    assert [s["shape"] for s in message["shapes"]] == ["outline", "box"]


def test_leafpeek_version_comes_from_hello():
    assert started(lambda state: []).leafpeek_version == "9.9.9"
    assert started(lambda state: [], {"type": "hello", "protocol": 1, "data_folder": "."}).leafpeek_version is None


def test_the_part_tones_plugin_names_each_tone_on_each_part_that_draws_one():
    """Whole parts' tones, plan step 7: tests/plugins/part_tones, for looking at every tone. The host takes its drawing whole."""
    plugin = runpy.run_path(str(Path(__file__).parent / "plugins" / "part_tones" / "main.py"), run_name="part_tones")
    panel = ui_parts.check_panel([part.message() for part in plugin["parts"]()])
    read = ui_parts.read({"panel": panel})["panel"]
    named = set()
    for section in read:
        named.add(("section", section["tone"]))
        for part in section["parts"]:
            named.add((part["type"] if part["type"] != "table" or part["title"] else "table without a title", part["tone"]))
            named |= {("a table's row", row["tone"]) for row in part.get("rows", [])}
            if part["type"] == "pairs":
                assert part["pairs"][-1]["label"] == "Own tone" and part["pairs"][-1]["value"]["tone"] == "good"
    kinds = ("pairs", "section", "table", "table without a title", "chart", "input", "stat", "progress", "a table's row")
    assert {(kind, tone) for kind in kinds for tone in kit.TONES} <= named


def test_the_item_table_plugin_shows_each_way_an_item_can_stand_in_a_table():
    """Item icons, plan step 7: tests/plugins/item_table, for looking at icons on the page. The host takes its drawing whole."""
    plugin = runpy.run_path(str(Path(__file__).parent / "plugins" / "item_table" / "main.py"), run_name="item_table")
    panel = ui_parts.check_panel([part.message() for part in plugin["parts"]()])
    shop, toned, folded, plain = ui_parts.read({"panel": panel})["panel"]
    cells = [row["cells"][0] for row in shop["rows"]]
    texts = {cell["text"] or cell["button"]["text"]: cell.get("item") for cell in cells}
    assert texts["Leaf"] is None and texts["Not read"] is None and texts["Fork on a Stick"] == 1432001 and texts["Meat"] == 2010003
    assert any(cell["button"] and "item" in cell for cell in cells) and any(cell["chip"] and "item" in cell for cell in cells)
    assert any(row["tone"] != "neutral" and "item" in row["cells"][0] for row in shop["rows"])
    assert any(row["id"] and ui_parts.items_in(row["detail"]) for row in shop["rows"])
    assert toned["title"] is None and toned["tone"] != "neutral" and ui_parts.items_in([toned])
    assert folded["folded"] and ui_parts.items_in([folded]) - ui_parts.items_in([shop, toned])
    assert plain["rows"] and not ui_parts.items_in([plain])
    assert len(ui_parts.items_in(panel)) <= 10  # each is a download
