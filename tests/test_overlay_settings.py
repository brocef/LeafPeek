"""The overlay's own settings: one file that only the overlay writes, and the earlier choices taken over once (work item
2026-12-23-the-overlay-keeps-its-own-settings)."""

from __future__ import annotations

import io
import json
import os
from dataclasses import replace

import pytest

import leafpeek
from fakes import FakeGame, fake_platform
from leafpeek.engine.inputs import PushInput
from leafpeek.host.overlay_settings import LONGEST_NAME, MOST_TAKEN_OVER, OverlaySettings
from leafpeek.host.screen import Screen
from leafpeek.overlay import Button, Dialog
from leafpeek.tools.overlay import Connected
from test_host import Display, Measuring, find, handle, plugin

NOW = 100.0


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    return tmp_path


def host_in(folder):
    """A host that is not started: its messages are handled when a test says so."""
    return leafpeek.Host(PushInput(), folder, local=True)


def add(folder, owner, lines):
    """Adds names to a settings file that LeafPeek made, as an older LeafPeek had them there."""
    path = folder / "settings" / ("core.yaml" if owner == "core" else f"plugins/{owner}.yaml")
    path.write_text(path.read_text(encoding="utf-8") + lines, encoding="utf-8")


def files(folder):
    return {path.relative_to(folder): path.read_bytes() for path in sorted((folder / "settings").rglob("*")) if path.is_file()}


def kept(folder):
    return json.loads((folder / "overlay.json").read_text(encoding="utf-8"))["settings"]


def press(screen, view, text):
    """A button of the settings window."""
    window = next((s for s in screen.shapes(view) if isinstance(s, Dialog)), None)
    if window is None:
        screen._window.toggle()
        window = next(s for s in screen.shapes(view) if isinstance(s, Dialog))
    next(b for b in window.contents if isinstance(b, Button) and b.text.removeprefix("▸ ") == text).press()


def test_what_the_player_chooses_on_the_overlay_changes_no_file_but_its_own_and_not_the_view(folder):
    """Criteria 1 and 2."""
    host = host_in(folder)
    screen = Screen(host.send, folder / "overlay.json", capture=lambda: None)
    screen.shapes(host.view())
    host._handle_messages()
    before, seen = files(folder), json.dumps(host.view()["plugins"])
    for text in ("Debugger", "Show on game", "Recent events", "+", "▴"):
        press(screen, host.view(), text)
        host._handle_messages()
    assert files(folder) == before and json.dumps(host.view()["plugins"]) == seen
    assert kept(folder) == {"text_size": 1.15, "capture_delay": 1, "shown": {"debugger": False}, "groups": {"debugger": {"recent_events": False}}}
    assert not {"text_size", "capture_delay"} & set(host.view()["settings"])


def test_a_group_that_is_hidden_is_not_drawn_and_the_choice_is_there_after_a_new_start(tmp_path):
    one = {**plugin("One", [[("kept",)], [("list",)]]), "groups": [{"name": "lists", "description": "Lists.", "shown": True}, {"name": "more", "description": "More.", "shown": False}]}
    one["panel"][1]["when"] = {"lists": True}
    one["panel"].append({**one["panel"][0], "pieces": [{"text": "at first hidden"}], "when": {"more": True}})
    screen = Display([one], tmp_path / "overlay.json")

    def words(display):
        return {getattr(s, "text", "") for s in display.now()} & {"kept", "list", "at first hidden"}

    assert words(screen) == {"kept", "list"}
    screen.press("Lists")
    screen.press("More")
    assert words(screen) == words(Display([one], tmp_path / "overlay.json")) == {"kept", "at first hidden"} and screen.sent == []


def test_the_text_size_reaches_the_plugins_and_reaches_a_new_host_without_a_click(folder):
    """Criterion 10."""
    first, now = host_in(folder), [NOW]
    host = [first]
    screen = Screen(lambda message: host[0].send(message), folder / "overlay.json", clock=lambda: now[0])
    screen._own.text_size = 1.4

    def told():
        """The text size in the state that the host gives the plugins at its next step."""
        states = []
        host[0]._plugins.step = lambda at, state: states.append(state["text_size"])
        host[0]._step(now[0])
        return states[-1]

    assert told() == 1.0 and host[0].view()["text_size"] is None
    screen.shapes(host[0].view())
    assert told() == 1.4 == host[0].view()["text_size"]
    host[0] = host_in(folder / "another")
    screen.shapes(host[0].view())  # at most once a second
    assert told() == 1.0
    now[0] += 1
    screen.shapes(host[0].view())
    assert told() == 1.4
    host[0].send({"type": "text_size", "size": 9})
    assert told() == 2.5
    now[0] += 5
    sent = []
    screen._send = sent.append
    screen.shapes(host[0].view())
    assert sent == []  # another overlay said its own: the last one counts


def test_the_text_size_of_an_overlay_that_went_gives_way_to_that_of_the_one_that_stays(folder):
    host, now, sent = host_in(folder / "host"), [NOW], []

    def overlay(name, size):
        screen = Screen(lambda message: (sent.append((name, message["size"])), host.send(message)), folder / name, clock=lambda: now[0])
        screen._own.text_size = size
        return screen

    def seconds(count, *screens):
        for _ in range(count):
            for screen in screens:
                screen.shapes(host.view())
                host._handle_messages()
            now[0] += 1

    stays, goes = overlay("stays", 1.2), overlay("goes", 2.5)
    seconds(100, stays, goes)
    assert sent == [("stays", 1.2), ("goes", 2.5)] and host.view()["text_size"] == 2.5  # neither talks against the other
    goes.leave()
    host._handle_messages()
    assert host.view()["text_size"] is None
    seconds(100, stays)
    assert sent[2:] == [("goes", None), ("stays", 1.2)] and host.view()["text_size"] == 1.2


def test_an_overlay_that_never_said_its_text_size_says_nothing_when_it_goes():
    screen = Display([plugin("One", [])])  # its view is an older host's, which does not know the text size
    screen.now()
    screen.leave()
    assert screen.sent == []


# Earlier choices (criterion 6)

EARLIER = {"text_size": 1.3, "capture_delay": 5, "shown": {"progression_tracker": False}, "groups": {"debugger": {"shops": False}}}


def with_earlier_choices(folder):
    host_in(folder)  # makes the files
    add(folder, "core", "text_size: 1.3\ncapture_delay: 5\n")
    add(folder, "progression_tracker", "shown: false\n")
    add(folder, "debugger", "show_shops: false\nshow_nothing_known: false\n")


def through_run(folder, host):
    screen = Screen(host.send, folder / "overlay.json", capture=lambda: None)
    screen.shapes(host.view())
    return screen


def through_overlay(folder, host):
    """`leafpeek overlay`: the view comes as a line, and what it sends goes out as lines."""
    connected = Connected([json.dumps(host.view())], io.StringIO(), replace(fake_platform(FakeGame()), overlay=lambda: Measuring()))
    connected.read()
    connected.overlay.step(0)
    return connected._screen


@pytest.mark.parametrize("start", [through_run, through_overlay])
def test_earlier_choices_are_taken_over_once_and_the_settings_files_stay(folder, monkeypatch, start):
    monkeypatch.setattr("leafpeek.frames.data.leafpeek_folder", lambda: folder)
    with_earlier_choices(folder)
    before, host = files(folder), host_in(folder)
    assert host.view()["earlier"] == {"core": {"text_size": 1.3, "capture_delay": 5}, "progression_tracker": {"shown": False}, "debugger": {"show_shops": False}}
    screen = start(folder, host)
    assert kept(folder) == EARLIER and (screen.text_size, screen.delay) == (1.3, 5)
    assert {p.name: p.shown for p in screen._plugins}["progression_tracker"] is False
    screen._show("progression_tracker", None, True)
    screen._show("debugger", "shops", True)
    screen._set_delay(None)
    screen._resize(1 / 1.3)
    again = start(folder, host_in(folder))  # the files still hold the earlier ones
    assert kept(folder) == {"text_size": 1.0, "capture_delay": 0, "shown": {"progression_tracker": True}, "groups": {"debugger": {"shops": True}}}
    assert (again.text_size, again.delay) == (1.0, 0) and files(folder) == before


@pytest.mark.parametrize("line", ["text_size: big", "text_size: .nan", "text_size: 9", "text_size: true", "text_size: [1]", "text_size: 1" + "0" * 400])
def test_an_earlier_value_that_cannot_be_used_gives_way_to_what_overlay_json_kept(folder, line):
    host_in(folder)
    add(folder, "core", line + "\n")
    (folder / "overlay.json").write_text('{"text_size": 0.8, "capture_delay": 2, "places": {"800x600": {"debugger": [5, 6]}}, "folded": ["debugger"]}', encoding="utf-8")
    host = host_in(folder)
    json.dumps(host.view(), allow_nan=False)
    screen = through_run(folder, host)
    assert (screen.text_size, screen.delay, screen.folded) == (0.8, 2, {"debugger"}) and kept(folder) == {"text_size": 0.8, "capture_delay": 2}
    assert json.loads((folder / "overlay.json").read_text(encoding="utf-8"))["places"] == {"800x600": {"debugger": [5, 6]}}


def test_an_older_host_s_settings_are_taken_over_from_its_view(tmp_path):
    screen = Display([{**plugin("One", []), "shown": False}, {**plugin("Two", []), "shown": True}], tmp_path / "overlay.json")
    del screen.view["earlier"]
    screen.view["settings"] = {"text_size": 1.2, "capture_delay": 3}
    screen.now()
    assert kept(tmp_path) == {"text_size": 1.2, "capture_delay": 3, "shown": {"One": False, "Two": True}} and screen.sent == []
    screen._show("One", None, True)
    screen.now()
    assert kept(tmp_path)["shown"]["One"] is True  # its view goes on saying false


def test_only_choices_for_the_view_s_own_plugins_are_taken_over(tmp_path):
    screen = Display([plugin("One", [])], tmp_path / "overlay.json")
    screen.view["earlier"] = {"core": {"text_size": 1.2}, "One": {"shown": False, "show_a": False}, "Two": {"shown": False, "show_a": False}}
    screen.now()
    assert kept(tmp_path) == {"text_size": 1.2, "shown": {"One": False}, "groups": {"One": {"a": False}}}


def test_no_more_than_a_fixed_number_of_choices_is_taken_over(tmp_path):
    own = OverlaySettings(tmp_path / "overlay.json", lambda text: pytest.fail(text))
    for at in range(4):  # in several views as well
        names = [f"p{at}-{number}" for number in range(200)]
        own.take_over({"plugins": [{"name": name} for name in names], "earlier": {name: {"shown": False, "show_a": True, "show_b": True} for name in names}})
    assert len(own.shown) + sum(map(len, own.groups.values())) == MOST_TAKEN_OVER
    assert not own.take_over({"plugins": [{"name": "late"}], "earlier": {"late": {"shown": False}}})
    own.shown["late"] = False  # what the player chooses is always kept
    long = "x" * (LONGEST_NAME + 1)
    own = OverlaySettings(None, lambda text: None)
    assert not own.take_over({"plugins": [{"name": long}, {"name": "One"}], "earlier": {long: {"shown": False}, "One": {f"show_{long}": False}}})


def test_with_nothing_to_take_over_no_file_is_written(tmp_path):
    screen = Display([plugin("One", [])], tmp_path / "overlay.json")
    screen.now()
    assert not (tmp_path / "overlay.json").exists() and (screen.text_size, screen.delay) == (1.0, 0)


# The file (criterion 7)

@pytest.mark.parametrize("settings, left, said", [
    ("[]", {}, "settings"), ('{"text_size": 9, "capture_delay": 4}', {"capture_delay": 4}, "text_size"), ('{"text_size": 1.2, "capture_delay": 1.5}', {"text_size": 1.2}, "capture_delay"),
    ('{"text_size": 1.2, "shown": {"a": false, "b": 1}}', {"text_size": 1.2, "shown": {"a": False}}, "shown: b"),
    ('{"groups": {"a": {"x": false, "y": null}, "b": 5}}', {"groups": {"a": {"x": False}}}, "groups of b"), ('{"shown": 5, "groups": 5, "capture_delay": 1}', {"capture_delay": 1}, "groups")])
def test_a_wrong_value_costs_only_itself(tmp_path, caplog, settings, left, said):
    (tmp_path / "overlay.json").write_text('{"places": {"1366x768": {"One": [5, 5]}}, "folded": ["One"], "settings": %s}' % settings, encoding="utf-8")
    own = OverlaySettings(tmp_path / "overlay.json", lambda text: pytest.fail(text))
    assert f"overlay.json: {said} is not" in caplog.text and own.places == {"1366x768": {"One": (5, 5)}} and own.folded == {"One"}
    own.save(NOW)
    assert kept(tmp_path) == left and not list(tmp_path.glob("*damaged*"))


def test_choices_for_a_plugin_that_is_not_there_are_kept(tmp_path):
    given = {"places": {}, "folded": [], "settings": {"shown": {"gone": False}, "groups": {"gone": {"x": False}}}}
    (tmp_path / "overlay.json").write_text(json.dumps(given), encoding="utf-8")
    Display([plugin("One", [])], tmp_path / "overlay.json").press("+")
    assert kept(tmp_path) == {**given["settings"], "text_size": 1.15}


def test_names_that_this_version_does_not_know_are_kept(tmp_path):
    later = {"from_later": {"a": [1, None]}, "another": False}
    (tmp_path / "overlay.json").write_text(json.dumps({"places": {}, "settings": {**later, "text_size": 1.0}}), encoding="utf-8")
    Display([plugin("One", [])], tmp_path / "overlay.json").press("+")
    assert kept(tmp_path) == {**later, "text_size": 1.15}


def test_two_overlays_that_save_at_the_same_moment_each_write_a_whole_file(tmp_path, monkeypatch):
    first, second = (OverlaySettings(tmp_path / "overlay.json", lambda text: pytest.fail(text)) for _ in range(2))
    first.text_size, second.text_size, real, between = 1.2, 1.4, os.replace, [True]

    def replace_after_the_other(source, target):
        if between:
            between.clear()
            second.save(NOW)  # the other one writes and replaces the file while this one's is written and not yet in its place
            assert kept(tmp_path) == {"text_size": 1.4}
        real(source, target)

    monkeypatch.setattr(os, "replace", replace_after_the_other)
    first.save(NOW)
    assert kept(tmp_path) == {"text_size": 1.2} and first._failed is None and [p.name for p in tmp_path.iterdir()] == ["overlay.json"]


def test_a_folder_that_cannot_be_written_is_told_and_logged_once_for_each_run_of_failures(tmp_path, monkeypatch, caplog):
    told, real = [], os.replace
    own = OverlaySettings(tmp_path / "overlay.json", told.append)

    def refuse(source, target):
        raise PermissionError(13, "in use")

    def a_minute_of_failures(start):
        monkeypatch.setattr(os, "replace", refuse)
        for second in range(60):
            own.save(start + second)  # the player goes on choosing
            own.keep_trying(start + second + 1)

    a_minute_of_failures(NOW)
    assert len(told) == 1 and caplog.text.count("could not be saved") == 1 and not list(tmp_path.iterdir())  # nor is anything left of the tries
    monkeypatch.setattr(os, "replace", real)
    own.keep_trying(NOW + 61)
    assert (tmp_path / "overlay.json").exists()
    a_minute_of_failures(NOW + 100)
    assert len(told) == 2 and caplog.text.count("could not be saved") == 2


def test_a_file_that_cannot_be_written_keeps_the_old_one_whole_and_is_tried_again(tmp_path, monkeypatch):
    now, real = [NOW], os.replace
    screen = Display([plugin("One", [[("Go", "go")]])], tmp_path / "overlay.json", clock=lambda: now[0])
    screen.press("+")
    before = (tmp_path / "overlay.json").read_bytes()

    def refuse(source, target):
        raise PermissionError(13, "in use")

    monkeypatch.setattr(os, "replace", refuse)
    handle(screen, 1).dragged(100, 50, True)

    def said():
        return any("could not be saved" in getattr(s, "text", "") for s in screen.now())

    assert (tmp_path / "overlay.json").read_bytes() == before and not said()  # another program may hold it for a moment
    now[0] += 1
    assert said() and find(screen, "Go")
    monkeypatch.setattr(os, "replace", real)
    now[0] += 1
    screen.now()
    assert json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))["places"]["1366x768"]
    now[0] += 11
    assert not said() and [p.name for p in tmp_path.iterdir()] == ["overlay.json"]
