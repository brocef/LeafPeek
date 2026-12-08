"""The bridge between the host and its plugins, with real programs, some of which misbehave (tests/plugins)."""

import json
import time
from pathlib import Path

import pytest

from leafpeek.engine.state import Event
from leafpeek.engine.subscriptions import Subscriptions
from leafpeek.host import plugins as host
from leafpeek.overlay import Text

FOLDER = Path(__file__).parent / "plugins"
STATE = {"time": 1.0, "values": {"level": {"value": 41, "read_at": 1.0, "visible": True}}, "areas": {}, "scale": 1, "text_size": 1.0}


@pytest.fixture
def start(tmp_path):
    started = []

    def start(*names):
        events = Subscriptions()
        plugins = host.Plugins([host.Manifest.read(FOLDER / n) for n in names], tmp_path, events.subscribe)
        started.append(plugins)
        return plugins, events

    yield start
    for plugins in started:
        plugins.close()


def until(plugins, true, seconds=10.0):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end, "it did not happen"
        plugins.step(time.monotonic(), STATE)
        time.sleep(0.02)


def exp(amount, sequence=1):
    return Event("exp_received", 1, 1.0, sequence, {"amount": amount, "party_bonus": False})


def row(plugin):
    return [part.text for parts, _ in plugin.drawing.panel for part in parts]


def test_a_plugin_gets_values_events_and_clicks_and_saves_at_the_end(start, tmp_path):
    plugins, events = start("good")
    good = plugins.all[0]
    until(plugins, lambda: good.drawing.shapes == (Text(1, 2, "41"),))
    events.publish([exp(5), exp(7, 2)])
    until(plugins, lambda: row(good) == ["seen 12", "Clear"])
    good.click("Clear")
    until(plugins, lambda: row(good) == ["seen 0", "Clear"])
    events.publish([exp(9)])
    until(plugins, lambda: row(good)[0] == "seen 9")
    plugins.close()
    assert json.loads((tmp_path / "good" / "saved.json").read_text()) == [9]
    assert "this must not get between" in (tmp_path / "good" / "log.txt").read_text()


def test_misbehaving_plugins_do_not_disturb_the_others(start):
    plugins, events = start("crashes", "deaf", "stubborn", "nonsense", "good")
    good = plugins.all[-1]
    until(plugins, lambda: row(good))
    slowest = 0.0
    for i in range(1, 60):
        events.publish([exp(1, 100 * i + n) for n in range(40)])
        before = time.perf_counter()
        plugins.step(time.monotonic(), STATE)
        slowest = max(slowest, time.perf_counter() - before)
        time.sleep(0.02)
    until(plugins, lambda: row(good)[0] == f"seen {59 * 40}")
    assert slowest < 0.25
    assert "stopped" in plugins.all[0].problem and not plugins.all[3].drawing.shapes
    before = time.monotonic()
    plugins.close()
    assert time.monotonic() - before < host.PATIENCE + 1


def test_a_plugin_that_keeps_crashing_is_turned_off_and_can_be_turned_on_again(start):
    plugins, _ = start("crashes")
    crashing, now = plugins.all[0], 1000.0
    for _ in range(400):
        plugins.step(now, STATE)
        now += 0.5
        time.sleep(0.01)
        if not crashing.on:
            break
    assert not crashing.on and "turned off" in crashing.problem
    crashing.turn(True)
    assert crashing.on and not crashing.problem


def test_turning_a_plugin_off_ends_it_and_takes_its_drawing_away(start, tmp_path):
    plugins, _ = start("good")
    good = plugins.all[0]
    until(plugins, lambda: row(good))
    good.turn(False)
    assert not row(good)
    until(plugins, lambda: (tmp_path / "good" / "saved.json").exists())
    good.turn(True)
    until(plugins, lambda: row(good))


def test_a_plugin_with_a_wrong_manifest_is_left_out(tmp_path):
    for name, text in (("fine", "title: Fine\ncommand: [python, main.py]"), ("wrong", "title: Wrong"), ("broken", "a: ["), ("empty", "title: Empty\ncommand: []")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text(text)
    assert [m.title for m in host.find([tmp_path, tmp_path / "missing"])] == ["Fine"]


def test_a_plugin_that_hangs_is_started_again_and_its_drawing_goes_away(start, monkeypatch):
    monkeypatch.setattr(host, "STUCK", 0.3)
    plugins, _ = start("deaf")
    plugins.all[0].step(time.monotonic(), b"")
    big = {**STATE, "values": {"filler": {"value": "x" * 200_000, "read_at": 0.0, "visible": True}}}  # more than fits on the way
    end = time.monotonic() + 10
    while "hangs" not in plugins.all[0].problem:
        assert time.monotonic() < end
        plugins.step(time.monotonic(), big)
        time.sleep(0.02)
    assert plugins.all[0].drawing == host.Drawing()


@pytest.mark.parametrize("shape", [{"x": float("nan")}, {"x": float("inf")}, {"y": 1e9}, {"text": "\ud800"}, {"text": "x" * 10_000}, {"size": None}, {"shape": "button"}])
def test_what_could_not_be_drawn_is_refused(shape):
    sound = {"shape": "text", "x": 1, "y": 2, "text": "hello", "colour": "#ffffff", "size": 12, "right": False}
    assert host.Drawing.of({"shapes": [sound], "panel": []}).shapes
    with pytest.raises(Exception):
        host.Drawing.of({"shapes": [{**sound, **shape}], "panel": []})


def test_a_command_that_cannot_run_turns_off_only_its_plugin(start):
    plugins, _ = start("good", "crashes")
    plugins.all[1].manifest = host.Manifest("bad", "Bad", ("a\0b",), FOLDER)
    until(plugins, lambda: row(plugins.all[0]))
    assert "could not start" in plugins.all[1].problem


def test_a_failure_in_the_bridge_itself_counts_as_a_crash_of_that_plugin(start, monkeypatch):
    plugins, _ = start("good", "deaf")
    until(plugins, lambda: row(plugins.all[0]))
    monkeypatch.setattr(plugins.all[1], "step", lambda *_: 1 / 0)
    plugins.step(time.monotonic(), STATE)
    assert "failed" in plugins.all[1].problem and row(plugins.all[0])


def test_drawings_sent_without_a_pause_are_held_back(start, monkeypatch):
    read = []
    monkeypatch.setattr(host.Drawing, "of", lambda message: read.append(1) or host.Drawing())
    plugins, _ = start("flood")
    until(plugins, lambda: read)
    before = len(read)
    time.sleep(0.5)
    assert len(read) - before <= 26


def test_a_plugin_that_runs_well_again_has_no_problem(start, monkeypatch):
    monkeypatch.setattr(host, "STEADY", 0.2)
    plugins, _ = start("good")
    until(plugins, lambda: row(plugins.all[0]))
    plugins.all[0].crashed(time.monotonic(), "stopped")
    assert plugins.all[0].problem
    until(plugins, lambda: not plugins.all[0].problem)
    until(plugins, lambda: row(plugins.all[0]))


def test_too_many_buttons_or_letters_are_refused():
    def panel(part, count):
        return {"shapes": [], "panel": [{"colour": "#ffffff", "parts": [part] * count}]}

    for part, most in (({"button": "Go", "id": "go"}, host.MOST_BUTTONS), ({"text": "x" * 500}, host.MOST_LETTERS // 500)):
        host.Drawing.of(panel(part, most))
        with pytest.raises(ValueError):
            host.Drawing.of(panel(part, most + 1))


def test_a_drawing_stays_the_same_on_its_way_to_a_display():
    message = {"shapes": [{"shape": "text", "x": 1, "y": 2, "text": "hello", "colour": "#ffffff", "size": 12, "right": False}], "data": {"exp": [1, 2.5, None]},
               "panel": [{"colour": "#ffe060", "parts": [{"text": "12 kills"}, {"button": "Reset", "id": "r"}]}]}
    drawing = host.Drawing.of(message)
    assert drawing.to_json() == message and host.Drawing.of(json.loads(json.dumps(drawing.to_json()))) == drawing


@pytest.mark.parametrize("data", [float("nan"), {"a": [float("inf")]}, "x" * host.MOST_DATA, {"\ud800": 1}])
def test_data_that_a_browser_could_not_read_is_refused(data):
    with pytest.raises(ValueError):
        host.Drawing.of({"shapes": [], "panel": [], "data": data})


def test_a_click_that_is_not_a_button_goes_to_on_click_and_a_button_wins():
    from leafpeek.plugin import Button, Plugin, Row
    plugin, pressed, asked = Plugin(), [], []
    plugin.draw(lambda state: [Row(Button("search Opal", lambda: pressed.append(1)))])
    plugin.on_click(asked.append)
    plugin._out = open("/dev/null", "w")
    plugin.receive({"type": "state", "time": 0.0, "values": {}, "areas": {}, "scale": 1.0, "text_size": 1.0})
    plugin.receive({"type": "click", "id": "search Opal"})
    plugin.receive({"type": "click", "id": "search Blue Potion"})
    assert pressed == [1] and asked == ["search Blue Potion"]


def test_the_manifest_s_on_is_read_although_yaml_turns_the_key_into_true(tmp_path):
    assert host.Manifest.read(FOLDER / "off").on is False and host.Manifest.read(FOLDER / "good").on is True
    (tmp_path / "quoted").mkdir()
    (tmp_path / "quoted" / "plugin.yaml").write_text('title: Quoted\ncommand: [python, main.py]\n"on": false')
    assert host.Manifest.read(tmp_path / "quoted").on is False
    (tmp_path / "wrong").mkdir()
    (tmp_path / "wrong" / "plugin.yaml").write_text("title: Wrong\ncommand: [python, main.py]\non: sometimes")
    assert [m.name for m in host.find([tmp_path])] == ["quoted"]


def test_a_plugin_in_a_folder_named_core_is_not_started(tmp_path, caplog):
    for name in ("core", "fine"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]")
    assert [m.name for m in host.find([tmp_path])] == ["fine"]
    assert "`core` names the core's settings" in caplog.text and str(tmp_path / "core") in caplog.text


def test_a_plugin_reads_its_settings_and_is_told_when_they_change():
    from leafpeek.plugin import Plugin
    plugin, seen, told = Plugin(), [], []
    plugin.on_start(lambda: seen.append(dict(plugin.settings)))
    plugin.on_settings(told.append)
    assert dict(plugin.settings) == {}
    plugin.receive({"type": "hello", "protocol": 1, "data_folder": ".", "settings": {"lookback_days": 7}})
    assert seen == [{"lookback_days": 7}] and told == []
    plugin.receive({"type": "settings", "settings": {"lookback_days": 3}})
    assert plugin.settings["lookback_days"] == 3 and len(told) == 1 and told[0]["lookback_days"] == 3
    with pytest.raises(TypeError):
        plugin.settings["lookback_days"] = 1
    plugin.receive({"type": "something_new", "anything": 1})  # a message it does not know is ignored
    old = Plugin()
    old.receive({"type": "hello", "protocol": 1, "data_folder": "."})  # from a host without settings
    assert dict(old.settings) == {}
