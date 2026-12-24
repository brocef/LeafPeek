"""The host's side of the UI parts (UI parts item, plan steps 3 and 4): the shared cases in tests/ui_parts/valid.json and
refused.json, a refused drawing shown in the plugin's problem, today's Kill Counter run unchanged, `input` and `page`, and the
local web page's `/look.css` (spec criteria 1, 2, 4, 6 and 8)."""

from __future__ import annotations

import json
import os
import re
import shutil
import time
import urllib.request
from pathlib import Path

import pytest

import waiting

import leafpeek
from leafpeek import look
from leafpeek.engine.inputs import PushInput
from leafpeek.engine.state import Event
from leafpeek.engine.subscriptions import Subscriptions
from leafpeek.host import plugins as bridge
from leafpeek.host import ui_parts
from leafpeek.host.web_page import serve
from leafpeek.plugin import (Band, Box, Button, Cell, Chart, Chips, Choice, Input, Label, Line, Notice, Outline, Pairs, Plugin, Progress,
                             Reference, Row, Section, Series, Stat, Table, TableRow, Text, TimeRange)

FOLDER = Path(__file__).with_name("ui_parts")
PLUGINS = Path(__file__).with_name("plugins")
VALID = json.loads((FOLDER / "valid.json").read_text(encoding="utf-8"))["cases"]
REFUSED = json.loads((FOLDER / "refused.json").read_text(encoding="utf-8"))["cases"]
STATE = {"time": 1.0, "values": {}, "areas": {}, "scale": 1, "text_size": 1.0}
B = 2**53 - 1
T = 1765807392
nothing = lambda *given: None  # noqa: E731


# --------------------------------------------------------------------------------------------- criterion 1: valid.json


@pytest.mark.parametrize("case", VALID, ids=[c["name"] for c in VALID])
def test_the_host_makes_each_view(case):
    assert json.loads(json.dumps(bridge.Drawing.of(case["message"]).to_json())) == {"web_panel": None, "overview": None, "explains": [], **case["view"]}


VALUES = [("text", "plain"), ("number", Cell(number=1234.5, decimals=1, unit="kg", note="a second line", hint="on hover")),
          ("price", Cell(price=744000, approx=True, tone="good", strength=2, mark="down", chip=True)),
          ("price range", Cell(price_range=(744000, 1380000), approx=True)), ("clock", Cell(time=T)),
          ("age", Cell(time=T, time_form="age", tone="remembered")), ("button", Cell(button=Button("Buy", nothing, id="buy"))),
          ("spark", Cell(spark=[1, 2.5, 3], text="rising")), ("bounds", B), ("lowest", -B),
          ("bad, strength 0", Cell("x", tone="bad", strength=0, mark="up"))]
KIT = {
    "today's rows: colours become tones, or are kept": lambda: [
        Row("a row's default"), Row("bad, in capitals", colour="#FF5050"), Row("good", colour="#40ff80"), Row("good", colour="#60d060"),
        Row("good", colour="#00ff00"), Row("info", colour="#60c0ff"), Row("remembered", colour="#e080ff"), Row("unknown", colour="#c0c0c0"),
        Row("neutral", colour="#ffffff"), Row("kept", colour="#123456"), Row("12 kills", Button("Reset", nothing)), Row()],
    "a row part": lambda: [Row("a", Button("Go", nothing, id="go"), tone="warning", mark="auto", mono=True), Row("b", mono=True)],
    "values in pairs": lambda: [Pairs(VALUES, tone="neutral")],
    "stat, progress and notice": lambda: [
        Stat("Kills", Cell(number=12, unit="today", note="3 in the last minute"), tone="good"),
        Progress("Level", 0.7553, text="75.53%", tone="info"), Progress("Not read", None, tone="unknown"), Progress("Ends", 0),
        Progress("Full", 1), Notice("Read from memory", tone="remembered"), Notice("Info by default")],
    "a paged table": lambda: [
        Table(["Item", "Usual", "Listed"], [TableRow([Cell("Opal", note="Etc"), Cell(price=5000, approx=True), 3], id="opal", tone="good",
                                                     detail=[Notice("A detail")], action=nothing),
                                            TableRow(["Topaz", Cell(spark=[1, 2]), Cell(number=0)])],
              title="Items", sort=1, descending=True, empty="Nothing scanned yet", id="items", total=120, offset=50, page=nothing, tone="neutral"),
        Table(["Only"], [], sort=0), Table(["A"], [], id="empty", total=0, offset=0)],
    "sections, three levels": lambda: [Section("One", [Section("Two", [Notice("the third level, the deepest")]),
                                                       Table(["A"], [TableRow(["x"], id="x", detail=[Stat("s", 1)])])], folded=True, tone="info")],
    "a chart": lambda: [
        Chart([Series("Median", [(T, 744000), (T + 3600, 750000)], style="line", tone="info"),
               Series("Below the range", [(T, 500000)], style="dots", tone="good", mark="down"),
               Series("Above the range", [(T, 2000000)], style="dots", tone="bad", mark="up"),
               Series("Sales", [], style="dots", tone="neutral", mark="none")],
              title="History", kind="price", unit="mesos", tone="neutral", band=Band("Usual range", [(T, 700000, 800000), (T + 3600, 710000, 710000)]),
              references=[Reference("Usual price", 744000, tone="neutral"), Reference("Floor", 0)],
              ranges=[TimeRange("Week", 604800), TimeRange("24 h", 86400), TimeRange("All", None)], range=1, end=T + 3600,
              empty="No sales or listings in this range", clip=(0, 1600000)),
        Chart([], clip=(None, 5))],
    "chips and input": lambda: [Chips([Choice("all", "All", 1240), Choice("ore", "Ore")], chosen="ore", tone="neutral"), Chips([]),
                                Input("search", "Search", nothing, placeholder="An item's name", value="Opal", tone="neutral"), Input("q", "Go", nothing)],
    "items in table cells": lambda: [
        Table(["Item", "Price"], [[cell, Cell(price=50)] for cell in (
            Cell("by ID", item=2000000), Cell("a name whose IDs have one picture: the lowest", item="Red Potion"),
            Cell("one of the IDs of a name", item=4000011), Cell("a name whose IDs have different pictures", item="Leaf"),
            Cell("no item has this name", item="No such item"), Cell("no item has this ID", item=999999999),
            Cell("an address is only a name no item has", item="https://example.com/a.png"), Cell("a path is too", item="../../look/mark.svg"),
            Cell("a shortened name is not completed", item="Horny Mushroo..."),
            Cell(button=Button("Blue Potion", nothing, id="blue"), item="Blue Potion", note="on a button"))]
              + [TableRow(["Not read", ""], id="more", detail=[Table(["Item"], [[Cell("in a detail", item="Red Potion")]])], action=nothing)]),
        Section("S", [Table(["Item"], [[Cell("in a section", item="Leaf")]]), Notice("n")])],
    "new shapes": lambda: [
        Outline(1, 2, 3, 4), Outline(1, 2, 3, 4, tone="remembered", thickness=2), Outline(1, 2, 3, 4, colour="#00ff00"), Label(1, 2, "plain"),
        Label(1, 2, "−29%", tone="good", strength=1, mark="down", style="chip", size=11, anchor="bottom-right"),
        Label(1, 2, "game's colours", style="chip", colour="#000000", background="#ffffff", anchor="bottom-left"),
        Label(1, 2, "top right", tone="warning", anchor="top-right"), Label(1, 2, "", colour="#123456"),
        Line(0, 0, 5, 5, tone="bad", thickness=2), Line(0, 0, 5, 5, "#ff5050")],
    "old and new together, with data": lambda: [Box(1, 2, 3, 4), Outline(1, 2, 3, 4), Row("old"), Notice("new")],
    "letters are code points: 500 letters outside the basic range": lambda: [Notice("\U0001F600" * 500)],
}


@pytest.mark.parametrize("name", list(KIT))
def test_the_kit_makes_each_message_it_can(name):
    case = next(c for c in VALID if c["name"] == name)
    plugin = Plugin()
    plugin.draw(lambda state: KIT[name]())
    plugin.data(lambda: case["message"]["data"])
    assert json.loads(json.dumps(plugin.drawing(None))) == case["message"]


def _walk(value, found):
    if isinstance(value, dict):
        for key, inner in value.items():
            found.add(("key", key))
            if key in ("type", "shape", "tone", "mark") and isinstance(inner, str):
                found.add((key, inner))
            _walk(inner, found)
    elif isinstance(value, list):
        for inner in value:
            _walk(inner, found)
    return found


def test_the_valid_cases_cover_every_part_shape_tone_mark_value_field_and_conversion():
    messages = _walk([c["message"] for c in VALID], set())
    views = _walk([c["view"] for c in VALID], set())
    assert {("type", t) for t in ui_parts.PARTS} <= messages
    assert {("shape", s) for s in (*ui_parts.SHAPES, *ui_parts.OLD_SHAPES)} <= messages
    assert {("tone", t) for t in look.TONES} <= messages and {("mark", m) for m in ui_parts.MARKS} <= messages
    assert {("key", k) for k in ui_parts.VALUE_FIELDS} <= messages
    for kind, fields in (*ui_parts.FIELDS.items(), *ui_parts.SHAPE_FIELDS.items()):
        assert {("key", f) for f in fields} <= messages, kind
    old_colours = {e["colour"].lower() for c in VALID for e in c["message"]["panel"] if "type" not in e}
    assert set(ui_parts.COLOUR_TONES) - {"#ffffff"} <= old_colours | {"#ffffff"}
    # every converted row and label has no mark
    for case in VALID:
        for before, after in zip(case["message"]["panel"], case["view"]["panel"]):
            if "type" not in before:
                assert after["mark"] == "none" and after["mono"] is True
        for before, after in zip(case["message"]["shapes"], case["view"]["shapes"]):
            if before["shape"] == "text":
                assert after["shape"] == "label" and after["mark"] == "none"
    assert ("shape", "box") not in views and ("shape", "text") not in views


def test_an_item_s_name_counts_among_the_letters_and_what_was_sent_is_not_changed():
    message = next(c for c in VALID if c["name"] == "items in table cells")["message"]
    before, count = json.dumps(message), ui_parts.Count()
    ui_parts.check_panel([{"type": "table", "columns": [""], "rows": [{"cells": [{"text": "a", "item": "Red Potion"}]}]}], count)
    bridge.Drawing.of(message)
    assert count.letters == 1 + len("Red Potion") and json.dumps(message) == before


# --------------------------------------------------------------------------------------------- criterion 2: refused.json


@pytest.mark.parametrize("case", REFUSED, ids=[c["name"] for c in REFUSED])
def test_the_host_refuses_each_by_position_never_quoting(case):
    with pytest.raises(bridge.Wrong) as refused:
        bridge.Drawing.of(case["message"])
    said = str(refused.value)
    assert said.startswith(f"{case['place']}: " if case["place"] else "") and case["marker"] not in said


@pytest.mark.parametrize("case", REFUSED, ids=[c["name"] for c in REFUSED])
def test_each_refused_case_s_marker_is_in_its_message_once(case):
    """refused.json is kept by hand, so its own rules are checked here: the full marker, found once, so that a marker cut short
    ("MARKER-1" inside "MARKER-10") or repeated elsewhere in the message cannot make the check above pass by chance."""
    assert case["marker"] and json.dumps(case["message"], ensure_ascii=False).count(case["marker"]) == 1


def test_where_the_fault_is_a_text_the_marker_is_that_text():
    by_name = {c["name"]: c for c in REFUSED}
    for name, field in (("an unknown part type", "type"), ("an unknown tone", "tone"), ("an unknown mark", "mark"),
                        ("an unknown label style", "style"), ("an unknown anchor", "anchor"), ("an unknown time form", "time_form"),
                        ("an unknown series style", "style"), ("an unknown chart kind", "kind"), ("an unknown shape", "shape"),
                        ("a colour that is not a colour", "colour"), ("today's row with a colour that is not one", "colour"),
                        ("chosen is not one of the chips", "chosen"), ("text is not a number", "fraction")):
        found = []
        _values(by_name[name]["message"], field, found)
        assert by_name[name]["marker"] in found, name


def _values(value, field, found):
    if isinstance(value, dict):
        for key, inner in value.items():
            if key == field:
                found.append(inner)
            _values(inner, field, found)
    elif isinstance(value, list):
        for inner in value:
            _values(inner, field, found)


def test_the_refused_cases_cover_the_number_bounds_and_surrogates():
    text = (FOLDER / "refused.json").read_text(encoding="utf-8")
    assert "9007199254740992" in text and "1e400" in text and "1" + "0" * 400 in text and "\\udc00" in text and "\\ud800" in text


def _plugin_folder(tmp_path, drawings, every_message=True):
    """A plugin, written as plain JSON (as a plugin in another language would be), that sends the drawing named in its `mode`
    file after each message from the host; with `every_message` false, only when the mode differs from the one it last sent."""
    folder = tmp_path / "plugins" / "author"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: Author's Plugin\ncommand: [python, main.py]\n", encoding="utf-8")
    (folder / "drawings.json").write_text(json.dumps(drawings), encoding="utf-8")
    _mode(folder, "good")
    (folder / "main.py").write_text(
        "import json, pathlib, sys\n"
        "drawings = json.loads(pathlib.Path('drawings.json').read_text(encoding='utf-8'))\n"
        "last = None\n"
        "for line in sys.stdin:\n"
        "    if json.loads(line)['type'] == 'goodbye':\n"
        "        break\n"
        "    mode = pathlib.Path('mode').read_text(encoding='utf-8')\n"
        f"    if mode == last and not {every_message}:\n"
        "        continue\n"
        "    last = mode\n"
        "    print(drawings[mode] if isinstance(drawings[mode], str) else json.dumps(drawings[mode]), flush=True)\n", encoding="utf-8")
    return folder


def _mode(folder, mode):
    """Which drawing the plugin sends next. Written whole and then put in place, so the plugin never reads a half-written file
    (an empty one would end it with a KeyError)."""
    (folder / "mode.new").write_text(mode, encoding="utf-8")
    os.replace(folder / "mode.new", folder / "mode")


def _until(plugins, true, seconds=10.0, why=lambda: ""):
    def stepped():
        if true():
            return True
        plugins.step(time.monotonic(), STATE)
        return False

    try:
        waiting.until(stepped, seconds, "the plugin, stepped as the host steps it, reached the state waited for")
    except BaseException as missed:
        raise AssertionError(f"it did not happen {why()}") from missed


def test_a_refused_drawing_keeps_the_last_good_one_and_says_why_once(tmp_path, caplog, monkeypatch):
    """Criterion 2 through a running plugin, and the final check's too long and not readable. Each check of a drawing is
    counted, so that the test waits for the same mistake to come again instead of a fixed time."""
    checks, real_of = [], bridge.Drawing.of.__func__
    monkeypatch.setattr(bridge.Drawing, "of", classmethod(lambda cls, message, *groups: (checks.append(1), real_of(cls, message, *groups))[1]))
    marked = next(c for c in REFUSED if c["name"] == "a price below 0")
    good = {"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": "fine"}]}
    folder = _plugin_folder(tmp_path, {"good": good, "bad": marked["message"], "long": "x" * (bridge.LONGEST + 10), "garbled": "{not json"})
    plugins = bridge.Plugins([bridge.Manifest.read(folder)], tmp_path / "data", Subscriptions().subscribe)
    author = plugins.all[0]
    refusals = lambda: [r for r in caplog.records if "drawing was refused" in r.getMessage()]  # noqa: E731
    try:
        _until(plugins, lambda: author.drawing.panel == ({"type": "notice", "text": "fine"},))
        _mode(folder, "bad")
        _until(plugins, lambda: author.shown_problem)
        checked = len(checks)  # the same mistake again and again, five more drawings checked: one line in the core's log
        _until(plugins, lambda: len(checks) >= checked + 5)
        version = leafpeek.__version__
        assert author.shown_problem == f"Author's Plugin's drawing was refused: panel 1, table, row 1, cell 2: a price below 0 (LeafPeek {version})"
        assert marked["marker"] not in author.shown_problem and author.drawing.panel == ({"type": "notice", "text": "fine"},)
        assert len(refusals()) == 1 and author.shown_problem in refusals()[0].getMessage()
        _mode(folder, "good")
        _until(plugins, lambda: not author.shown_problem)
        for mode, why in (("long", "the drawing was too long"), ("garbled", "the drawing was not readable")):
            _mode(folder, mode)
            _until(plugins, lambda: author.shown_problem == f"Author's Plugin's drawing was refused: {why} (LeafPeek {version})")
            _mode(folder, "good")
            _until(plugins, lambda: not author.shown_problem)
        assert len(refusals()) == 3  # once for each change from accepted to refused
        author.crashed(time.monotonic(), "stopped")  # a crash's problem is shown instead
        assert author.shown_problem == "Author's Plugin stopped"
    finally:
        plugins.close()


def _taker():
    """A plugin's run as far as reading its lines and checking its drawings goes: the code that turns each line it writes into its
    drawing or its refusal (`_Process._read_line` and `_check_once`), without a program behind it."""
    run = object.__new__(bridge._Process)
    run._name, run._title = "author", "Author's Plugin"
    run._on_collect = lambda message: None
    run._fresh_state()
    return run


def _take(run, line, now):
    """One line as the plugin wrote it, read and, if it is a drawing, checked at once, after a step at `now`."""
    run.stepped(now)
    run._read_line(line)
    run._check_once()


def test_every_refused_case_is_the_plugin_s_problem_never_quoting():
    """Each case of refused.json, as a line the plugin wrote: the plugin's problem, which the view shows (`Running.shown_problem`
    is a run's `refused` when it has not crashed), is the host's refusal, with its place, and never holds the marker; the last good
    drawing stays. Taken directly, so that 77 cases need no running program: one case through a running plugin is in
    test_a_refused_drawing_keeps_the_last_good_one_and_says_why_once."""
    run = _taker()
    fine = ({"type": "notice", "text": "fine"},)
    for number, case in enumerate(REFUSED):
        with pytest.raises(bridge.Wrong) as refused:
            bridge.Drawing.of(case["message"])
        _take(run, json.dumps({"type": "draw", "shapes": [], "panel": [{"type": "notice", "text": "fine"}]}).encode(), 1000.0 * number)
        assert run.refused == "" and run.drawing.panel == fine
        _take(run, json.dumps(case["message"]).encode(), 1000.0 * number + 500)
        assert run.refused == f"Author's Plugin's drawing was refused: {refused.value} (LeafPeek {leafpeek.__version__})", case["name"]
        assert case["marker"] not in run.refused and run.drawing.panel == fine, case["name"]


SLICES = 4  # the cases are sent in this many runs, so that no one test takes long


@pytest.mark.parametrize("part", range(SLICES))
def test_every_refused_case_from_a_running_plugin(tmp_path, part):
    """Criterion 3 of the plugin output item: each case of refused.json, sent by a running plugin that writes only when its mode
    changes, becomes its problem with the place, never holding the case's marker, and the last good drawing stays. A good drawing
    goes between two cases only when they would be refused with the same text, which would otherwise show no change."""
    fine = ({"type": "notice", "text": "fine"},)
    drawings = {"good": {"type": "draw", "shapes": [], "panel": list(fine)}}
    expected = []
    cases = REFUSED[part::SLICES]
    for number, case in enumerate(cases):
        with pytest.raises(bridge.Wrong) as refused:
            bridge.Drawing.of(case["message"])
        drawings[f"case {number}"] = case["message"]
        expected.append(f"Author's Plugin's drawing was refused: {refused.value} (LeafPeek {leafpeek.__version__})")
    folder = _plugin_folder(tmp_path, drawings, every_message=False)
    plugins = bridge.Plugins([bridge.Manifest.read(folder)], tmp_path / "data", Subscriptions().subscribe)
    author = plugins.all[0]
    try:
        _until(plugins, lambda: author.drawing.panel == fine)
        for number, case in enumerate(cases):
            if number and expected[number] == expected[number - 1]:
                _mode(folder, "good")
                _until(plugins, lambda: not author.shown_problem, why=lambda: case["name"])
            _mode(folder, f"case {number}")
            _until(plugins, lambda: author.shown_problem == expected[number], why=lambda: f"{case['name']}: {author.shown_problem}")
            assert case["marker"] not in author.shown_problem and author.drawing.panel == fine, case["name"]
    finally:
        plugins.close()


# --------------------------------------------------------------------------------------------- criteria 4 and 6, and hello


def _host(tmp_path, monkeypatch, *names):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    more = tmp_path / "more"
    for name in names:
        shutil.copytree(PLUGINS / name, more / name)
    return leafpeek.Host(PushInput(), tmp_path / "player", [more])


def _entry(host, name):
    return next(p for p in host.view()["plugins"] if p["name"] == name)


def _wait(true, seconds=15.0):
    found = []
    waiting.until(lambda: found.append(true()) or found[-1], seconds, "the host's view reached the state waited for (it signals"
                  " no event a test could wait on)")
    return found[-1]


def _exp(host, amount, sequence):
    host.engine._subscriptions.publish([Event("exp_received", 1, 1.0, sequence, {"amount": amount, "party_bonus": False})])


def test_today_s_kill_counter_runs_unchanged(tmp_path, monkeypatch):
    """Criterion 4: the Kill Counter of the previous docs/plugins.md, as it was, through a host."""
    host = _host(tmp_path, monkeypatch, "kill_counter_rows")
    host.start()
    try:
        panel = lambda: _entry(host, "kill_counter_rows")["panel"]  # noqa: E731
        _wait(lambda: panel())
        assert all(part["type"] == "row" and part["mono"] is True and part["mark"] == "none" and part["tone"] == "neutral" for part in panel())
        _exp(host, 5, 1)
        _exp(host, 7, 2)
        _wait(lambda: panel()[0]["pieces"] == [{"text": "2 kills, 12 EXP from the last ones"}])
        host.send({"type": "click", "plugin": "kill_counter_rows", "id": "Reset"})
        _wait(lambda: panel()[0]["pieces"] == [{"text": "0 kills, 0 EXP from the last ones"}])
    finally:
        host.stop()
    box = bridge.Drawing.of({"shapes": [{"shape": "box", "x": 1, "y": 2, "width": 3, "height": 4, "colour": "#00ff00"}], "panel": [
        {"parts": [{"text": "a"}], "colour": "#ff5050"}, {"parts": [{"text": "b"}], "colour": "#123456"}]}).to_json()
    assert box["shapes"] == [{"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "good"}]
    assert box["panel"][0]["tone"] == "bad" and box["panel"][1]["colour"] == "#123456" and "tone" not in box["panel"][1]


def test_the_kill_counter_in_parts_end_to_end(tmp_path, monkeypatch):
    """Plan step 4, and criterion 6 through a host: its view holds the parts, and an input, a page and a click reach it."""
    host = _host(tmp_path, monkeypatch, "parts_example")
    host.start()
    try:
        entry = lambda: _entry(host, "parts_example")  # noqa: E731
        _wait(lambda: entry()["panel"])
        assert [part["type"] for part in entry()["panel"]] == ["stat", "row", "table", "input", "notice"] and not entry()["problem"]
        for sequence in range(1, 8):
            _exp(host, 10 * sequence, sequence)
        table = lambda: entry()["panel"][2]  # noqa: E731
        _wait(lambda: table()["total"] == 7)
        assert table()["rows"] == [{"cells": [{"number": 7 - n}, {"number": 70 - 10 * n}]} for n in range(5)] and table()["offset"] == 0
        host.send({"type": "page", "plugin": "parts_example", "id": "latest", "offset": 5})
        _wait(lambda: table()["offset"] == 5)
        assert table()["rows"] == [{"cells": [{"number": 2}, {"number": 20}]}, {"cells": [{"number": 1}, {"number": 10}]}]
        host.send({"type": "input", "plugin": "parts_example", "id": "note", "text": "Opal"})
        _wait(lambda: entry()["panel"][4] == {"type": "notice", "text": "Note: Opal"})
        host.send({"type": "click", "plugin": "parts_example", "id": "Reset"})
        _wait(lambda: table()["total"] == 0)
        assert entry()["panel"][0]["value"] == {"number": 0, "note": "0 EXP from the last ones"}
    finally:
        host.stop()


def test_hello_tells_a_plugin_leafpeek_s_version(tmp_path):
    folder = tmp_path / "plugins" / "version"
    folder.mkdir(parents=True)
    (folder / "plugin.yaml").write_text("title: Version\ncommand: [python, main.py]\n", encoding="utf-8")
    (folder / "main.py").write_text("from leafpeek.plugin import Plugin, Row\nplugin = Plugin()\n"
                                    "plugin.draw(lambda state: [Row(str(plugin.leafpeek_version))])\nplugin.run()\n", encoding="utf-8")
    plugins = bridge.Plugins([bridge.Manifest.read(folder)], tmp_path / "data", Subscriptions().subscribe)
    try:
        _until(plugins, lambda: plugins.all[0].drawing.panel)
        assert plugins.all[0].drawing.panel[0]["pieces"] == [{"text": leafpeek.__version__}]
    finally:
        plugins.close()


@pytest.mark.parametrize("message", [
    {"type": "input", "plugin": "nobody", "id": "search", "text": "Opal"},
    {"type": "input", "plugin": "parts_example", "id": 5, "text": "Opal"},
    {"type": "input", "plugin": "parts_example", "id": "search", "text": None},
    {"type": "input", "plugin": "parts_example", "id": "search", "text": "x" * 201},
    {"type": "input", "plugin": "parts_example", "id": "x" * 501, "text": "Opal"},
    {"type": "input", "plugin": "parts_example", "id": "search", "text": "half \ud800"},
    {"type": "input", "plugin": "parts_example", "id": "\udc00", "text": "Opal"},
    {"type": "click", "plugin": "parts_example", "id": "\ud800"},
    {"type": "page", "plugin": "parts_example", "id": "\ud800", "offset": 5},
    {"type": "page", "plugin": "parts_example", "id": "latest", "offset": -1},
    {"type": "page", "plugin": "parts_example", "id": "latest", "offset": 1.5},
    {"type": "page", "plugin": "parts_example", "id": "latest", "offset": True},
    {"type": "page", "plugin": "parts_example", "id": "latest", "offset": 2**53},
    {"type": "page", "plugin": "parts_example", "id": "latest"},
    {"type": "page", "plugin": "nobody", "id": "latest", "offset": 0},
])
def test_a_display_cannot_send_a_wrong_input_page_or_click(tmp_path, monkeypatch, message):
    host = _host(tmp_path, monkeypatch, "parts_example")
    with pytest.raises(ValueError):
        host.send(message)


def test_input_and_page_reach_the_plugin_as_the_spec_says(tmp_path, monkeypatch):
    """Criterion 6: what the plugin receives, exactly, with 200 letters and the largest offset allowed."""
    host = _host(tmp_path, monkeypatch, "parts_example")
    sent = []
    plugin = host._by_name["parts_example"]
    plugin._pass = sent.append
    host.send({"type": "input", "plugin": "parts_example", "id": "search", "text": "Opal"})
    host.send({"type": "page", "plugin": "parts_example", "id": "items", "offset": 50})
    host.send({"type": "input", "plugin": "parts_example", "id": "search", "text": "x" * 200})
    host.send({"type": "page", "plugin": "parts_example", "id": "items", "offset": B})
    host._handle_messages()
    assert sent == [{"type": "input", "id": "search", "text": "Opal"}, {"type": "page", "id": "items", "offset": 50},
                    {"type": "input", "id": "search", "text": "x" * 200}, {"type": "page", "id": "items", "offset": B}]


# --------------------------------------------------------------------------------------------- criterion 8


def test_the_local_web_page_serves_look_css_and_panel_html_names_no_colour(tmp_path, monkeypatch):
    panel = (Path(leafpeek.__file__).parent / "host" / "web" / "panel.html").read_text(encoding="utf-8")
    assert not re.search("#[0-9a-fA-F]{6}", panel) and '<link rel="stylesheet" href="/look.css">' in panel
    host = _host(tmp_path, monkeypatch)
    server = serve(host, 0)
    try:
        port = server.server_port
        asked = urllib.request.Request(f"http://127.0.0.1:{port}/look.css", headers={"Host": f"127.0.0.1:{port}"})
        with urllib.request.urlopen(asked, timeout=10) as answer:
            assert answer.read().decode("utf-8") == (Path(look.__file__).parent / "look.css").read_text(encoding="utf-8")
            assert answer.headers["Content-Type"].startswith("text/css")
    finally:
        server.shutdown()
        server.server_close()


def test_the_web_panel_breaks_a_wrapped_row_at_the_page_s_width_and_no_other():
    """Spec criterion 24: a row with `wrap` is drawn with `white-space: pre-wrap`, every other row with `white-space: pre`. This
    reads the page's text; it cannot show the page breaking a line."""
    panel = (Path(leafpeek.__file__).parent / "host" / "web" / "panel.html").read_text(encoding="utf-8")
    assert re.search(r"\.row \{ white-space: pre;", panel) and re.search(r"\.row\.wrap \{ white-space: pre-wrap;", panel)
    assert "wrap: part.wrap === true" in panel and '"wrap"' in panel


def test_a_shape_s_colour_on_the_overlay_comes_from_the_look():
    """The overlay's side of the new shapes: tones as the shared look's colours, a chip's strength, a colour the plugin named, an
    outline's thickness times the interface scale (the new overlay layout)."""
    from leafpeek.host.screen import drawn
    from leafpeek.overlay import Box as Drawn, Line as DrawnLine, RoundedBox
    read = ui_parts.read({"shapes": [Outline(1, 2, 3, 4, tone="bad").message(), Label(5, 6, "x", tone="good", strength=1, style="chip").message(),
                                     Label(5, 6, "y", tone="info", anchor="top-right").message(), Line(0, 0, 1, 1, "#123456").message(),
                                     Label(5, 30, "z", anchor="bottom-left", size=12).message(), Outline(1, 2, 3, 4, thickness=2).message()]})
    shapes = [drawn(s, scale=2) for s in read["shapes"]]
    assert shapes[0] == [Drawn(1, 2, 3, 4, look.tone("bad").colour.hex, 2)]
    chip_box, chip_text = shapes[1]
    assert isinstance(chip_box, RoundedBox) and chip_box.fill == look.tone("good", 1).fill.hex
    assert chip_text.colour == look.tone("good", 1).text.hex and chip_text.text == "✓ x"
    box, text = shapes[2]
    assert text.colour == look.tone("info").colour.hex and text.text == "y" and box.x + box.width == 5
    assert shapes[3] == [DrawnLine(0, 0, 1, 1, "#123456", 2)]
    assert shapes[4][0].y + shapes[4][0].height == 30
    assert shapes[5][0].thickness == 4


# --------------------------------------------------------------------------------------------- the limits, at their edges


def _at(limit, extra):
    """A drawing holding exactly `limit` (plus `extra`) of one thing that is counted, and as little else as can be."""
    n = limit + extra
    return {
        "shapes": lambda: {"shapes": [{"shape": "outline", "x": 0, "y": 0, "width": 1, "height": 1}] * n, "panel": []},
        "panel entries": lambda: {"shapes": [], "panel": [{"type": "row", "pieces": []}] * n},
        "chart points": lambda: {"shapes": [], "panel": [{"type": "chart", "series": [{"name": "", "points": [[0, 0]] * n}]}]},
        "letters": lambda: {"shapes": [], "panel": [{"type": "row", "pieces": [{"text": "x" * min(500, n - start)} for start in range(0, n, 500)]}]},
        "ids": lambda: {"shapes": [], "panel": [{"type": "input", "id": str(i), "button": ""} for i in range(n)]},
        "buttons in rows": lambda: {"shapes": [], "panel": [{"type": "row", "pieces": [{"button": "", "id": str(i)} for i in range(n)]}]},
    }


LIMITS = {"shapes": bridge.MOST_DRAWN, "panel entries": bridge.MOST_PANEL, "chart points": bridge.MOST_POINTS,
          "letters": bridge.MOST_LETTERS, "ids": bridge.MOST_IDS, "buttons in rows": bridge.MOST_BUTTONS}


@pytest.mark.parametrize("what", list(LIMITS))
def test_each_limit_is_reached_but_not_passed(what):
    bridge.Drawing.of(_at(LIMITS[what], 0)[what]())
    with pytest.raises(bridge.Wrong, match=f"too much to draw: more than {LIMITS[what]:,} {what}"):
        bridge.Drawing.of(_at(LIMITS[what], 1)[what]())


def _old_rows(rows, pieces):
    return [{"parts": [{"text": "x"}] * pieces, "colour": "#ffe060"}] * rows


@pytest.mark.parametrize("rows, pieces, shapes", [(1_000, 1, 0), (1, 2_000, 0), (2_000, 1, 0), (1_000, 1, 1_000)])
def test_today_s_drawings_at_today_s_limits_are_still_taken(rows, pieces, shapes):
    """Goal 4: today's rows are counted as before parts, by their pieces and together with the shapes, never among the panel's
    entries, so every drawing the host took before is still taken: 1,000 rows of one piece, or one row of 2,000 pieces."""
    line = {"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1}
    drawing = bridge.Drawing.of({"shapes": [line] * shapes, "panel": _old_rows(rows, pieces)})
    assert len(drawing.panel) == rows and sum(len(row["pieces"]) for row in drawing.panel) == rows * pieces


def test_today_s_rows_and_shapes_together_are_limited_as_before():
    line = {"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1}
    for message in ({"shapes": [line] * 1_000, "panel": _old_rows(1_001, 1)}, {"shapes": [], "panel": _old_rows(1, 2_001)},
                    {"shapes": [line], "panel": _old_rows(2_000, 0)}):  # a row without pieces counts as one
        with pytest.raises(bridge.Wrong, match="too much to draw: more than 2,000 shapes and pieces of today's rows together"):
            bridge.Drawing.of(message)
    # parts are counted on their own: 1,500 entries beside 2,000 of today's pieces
    bridge.Drawing.of({"shapes": [], "panel": [*_old_rows(1, 2_000), *[{"type": "notice", "text": ""}] * 1_500]})


def test_today_s_line_without_a_colour_is_still_green():
    drawing = bridge.Drawing.of({"shapes": [{"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1}], "panel": []})
    assert drawing.shapes == ({"shape": "line", "x1": 0, "y1": 0, "x2": 1, "y2": 1, "tone": "good"},)
    assert bridge.Drawing.of({"shapes": [Line(0, 0, 1, 1).message()], "panel": []}).shapes == drawing.shapes
    assert bridge.Drawing.of({"shapes": [Line(0, 0, 1, 1, tone="info").message()], "panel": []}).shapes[0]["tone"] == "info"


@pytest.mark.parametrize("time, taken", [(-62_135_596_800, True), (253_402_300_799, True), (-62_135_596_801, False), (253_402_300_800, False)])
def test_a_time_is_in_the_years_1_to_9999(time, taken):
    message = {"shapes": [], "panel": [{"type": "stat", "label": "When", "value": {"time": time}}]}
    if taken:
        bridge.Drawing.of(message)
        ui_parts.clock_text(time)  # the computer's own zone: never raises
    else:
        with pytest.raises(bridge.Wrong, match="time is not in the years 1 to 9999"):
            bridge.Drawing.of(message)


# --------------------------------------------------------------------------------------------- docs/plugins.md (criterion 10)


def test_docs_show_the_kill_counter_both_ways_as_the_tests_run_it():
    docs = (Path(__file__).parents[1] / "docs" / "plugins.md").read_text(encoding="utf-8")
    for name in ("parts_example", "kill_counter_rows"):
        assert f"```python\n{(PLUGINS / name / 'main.py').read_text(encoding='utf-8')}```" in docs, name
        assert (PLUGINS / name / "plugin.yaml").read_text(encoding="utf-8") in docs, name
    example = docs[docs.index('```json\n{"type": "draw"') + len("```json\n"):]
    bridge.Drawing.of(json.loads(example[:example.index("```")]))
    for name in ("Pairs", "Stat", "Progress", "Notice", "Table", "TableRow", "Cell", "Section", "Chart", "Series", "Band", "Reference",
                 "TimeRange", "Chips", "Choice", "Input", "Outline", "Label", "TONES"):
        assert f"`{name}`" in docs, name
    for word in (*ui_parts.PARTS, *ui_parts.SHAPES, *look.TONES, *ui_parts.MARKS, *ui_parts.VALUE_FIELDS):
        assert f"`{word}`" in docs, word
    for most in (bridge.MOST_DRAWN, bridge.MOST_PANEL, bridge.MOST_POINTS, bridge.MOST_LETTERS, bridge.MOST_IDS, bridge.MOST_BUTTONS):
        assert f"| {most:,}" in docs, most


def test_the_local_web_app_serves_the_look_s_three_files(tmp_path, monkeypatch):
    """The local web app's spec, criterion 5: each with its type, as `leafpeek.look.text(name)` gives it, in UTF-8."""
    host = _host(tmp_path, monkeypatch)
    server = serve(host, 0)
    try:
        port = server.server_port
        for name, kind in (("look.css", "text/css"), ("look.json", "application/json"), ("mark.svg", "image/svg+xml")):
            asked = urllib.request.Request(f"http://127.0.0.1:{port}/{name}", headers={"Host": f"127.0.0.1:{port}"})
            with urllib.request.urlopen(asked, timeout=10) as answer:
                assert answer.status == 200 and answer.read() == look.text(name).encode("utf-8")
                assert answer.headers["Content-Type"] == f"{kind}; charset=utf-8"
    finally:
        server.shutdown()
        server.server_close()
