"""A host that its owner drives step by step (leafpeek/host/driven.py, DrivenHost), with no thread, no program and no wait."""

from __future__ import annotations

import logging
import re
import threading
import time

import numpy as np
import pytest

import driven_walk
import leafpeek
from leafpeek.engine.inputs import PushInput
from leafpeek.host import settings as declared
from leafpeek.host.driven import DrivenHost
from like_a_browser import like_a_browser  # noqa: F401  (a fixture)
from test_status_bar import frame_with


def picture(value=90, width=640, height=360):
    return np.full((height, width, 3), value, np.uint8)


SAYS = """
import os
import leafpeek
from leafpeek.plugin import Button, Plugin, Row
plugin, seen, clicks = Plugin(), [], []
for kind in ("game_window_found", "capture_paused"):
    plugin.on(kind)(lambda event: seen.append(event.kind))
def clicked(id):
    if id == "crash":
        raise SystemExit(3)
    if id == "break":
        try:
            Row(**{"QUARMBY": 1})
        except TypeError as error:
            package = os.path.dirname(leafpeek.__file__)
            lines = [f'  File "{os.path.join(package, name)}", line 3, in x' for name in ("QUARMBY.py", "quarmby.py", "../quarmby.py", "quarmby")]
            raise ValueError("\\n".join(["QUARMBY", *lines])) from error
    if id == "stop":
        raise KeyboardInterrupt
    clicks.append(id)
plugin.on_click(clicked)
@plugin.draw
def draw(state):
    return [Row(f"seen {seen} clicks {len(clicks)} picture {state.picture_time}")]
plugin.run()
"""


@pytest.fixture
def make(tmp_path, monkeypatch):
    """Makes a driven host whose only plugin draws what it saw. `clock` is the pictures' clock."""
    folder = tmp_path / "plugins" / "says"
    folder.mkdir(parents=True)
    (folder / "main.py").write_text(SAYS, encoding="utf-8")
    monkeypatch.setattr(leafpeek.plugins, "__file__", str(tmp_path / "none" / "__init__.py"))
    made = []

    def make(on=True, most_waiting=1, **more):
        (folder / "plugin.yaml").write_text(f"title: Says\ncommand: [python, main.py]\nevents: [game_window_found, capture_paused]\non: {str(on).lower()}\n", encoding="utf-8")
        clock = [100.0]
        host = DrivenHost(PushInput(clock=lambda: clock[0], most_waiting=most_waiting), tmp_path / f"host{len(made)}", [folder.parent], **more)
        host.clock, host.frames = clock, host.engine._frames
        made.append(host)
        return host

    yield make
    for host in made:
        host.stop()


def drawn(host):
    (says,) = host.view()["plugins"]
    return says["panel"][0]["pieces"][0]["text"] if says["panel"] else None


def log_of(host):
    return (host.logs / "core.log").read_text(encoding="utf-8")


# Criterion 1: a whole visit as in a browser.

def test_a_whole_visit_without_threads_programs_or_waits(like_a_browser, tmp_path):  # noqa: F811
    driven_walk.walk(tmp_path / "host", frame_with("level-40").pixels, frame_with("level-41").pixels)
    assert like_a_browser.calls == []


def test_four_damaged_files_are_kept_without_threads_or_os_link(like_a_browser, tmp_path):  # noqa: F811
    kept = driven_walk.damaged(tmp_path / "host", frame_with("level-41").pixels)
    assert kept[0] == "items/seen-damaged.json" and re.fullmatch(r"settings/core\.broken-\d{8}-\d{6}\.yaml", kept[1])
    assert kept[2:] == ["plugin-data/progression_tracker/current-damaged.json", "plugin-data/market_analyzer/scans-damaged.sqlite3"]


def test_the_means_of_these_tests_catch_a_host_with_a_thread(like_a_browser, tmp_path):  # noqa: F811
    host = leafpeek.Host(PushInput(), tmp_path / "host")
    with pytest.raises(RuntimeError, match="not possible in a browser"):
        host.start()
    host._plugins.close()
    if host._detach is not None:
        host._detach()
    assert "start" in like_a_browser.calls[0]
    like_a_browser.calls.clear()


@pytest.mark.parametrize("does", [lambda: threading.Thread(target=print).start(), lambda: threading.Event().wait(0.01), lambda: declared.File.__init__.__defaults__[-1](0),
                                  lambda: threading.Thread(target=print).join()], ids=["a thread", "a wait", "a sleep under another name", "a join"])
def test_the_means_of_these_tests_catch_what_happens_inside_a_step(like_a_browser, make, monkeypatch, does):  # noqa: F811
    """There the host catches the error, so only the list of refused calls shows it."""
    host = make()
    host.start()
    monkeypatch.setattr(host._by_name["says"], "click", lambda id: does())
    host.send({"type": "click", "plugin": "says", "id": "x"})
    host.step()
    assert "a message from a display could not be handled" in log_of(host)
    assert len(like_a_browser.calls) == 1 and "_handle_messages" in like_a_browser.calls[0]
    like_a_browser.calls.clear()


# Criterion 5: the calls, the order of a step, and what a plugin gets when it starts.

def test_the_calls_at_the_wrong_time(make, tmp_path):
    host = make()
    with pytest.raises(RuntimeError, match="start"):
        host.step()
    host.start()
    with pytest.raises(RuntimeError, match="once"):
        host.start()
    host.step()
    host.stop()
    host.stop()
    assert log_of(host).count("LeafPeek shut down") == 1
    for call in (host.step, host.start):
        with pytest.raises(RuntimeError):
            call()
    unstarted = make()
    unstarted.stop()
    with pytest.raises(RuntimeError):
        unstarted.start()


def test_what_needs_threads_or_waits_is_refused(tmp_path):
    for name in ("icons", "collector", "development"):
        with pytest.raises(ValueError, match=name):
            DrivenHost(PushInput(), tmp_path / "host", **{name: tmp_path})
    with pytest.raises(TypeError, match="PushInput"):
        DrivenHost(leafpeek.Replay(tmp_path / "nothing"), tmp_path / "host")
    assert not (tmp_path / "host").exists()


def test_it_is_not_one_of_the_package_s_names_yet():
    assert not hasattr(leafpeek, "DrivenHost")


def test_a_step_goes_in_the_order_that_is_told(make, monkeypatch):
    host, order = make(), []
    host.start()

    def told(owner, name, what):
        real = getattr(owner, name)
        monkeypatch.setattr(owner, name, lambda *args, **more: (order.append(what), real(*args, **more))[1])

    told(host.engine, "process", "picture")
    told(host, "_change", "message")
    told(host._files["core"], "check", "settings")
    told(host._events, "poll", "news")
    told(host._plugins, "step", "plugins")
    host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
    host.frames.submit(picture())
    host.step()
    assert order == ["picture", "message", "settings", "news", "plugins"]


def test_a_step_reads_one_picture_at_most_and_starts_reading_none(make):
    host = make(most_waiting=3)
    host.frames.submit(picture(1))
    host.frames.submit(picture(2, 800, 600))
    host.start()
    assert host.view()["picture"] is None
    host.step()
    assert host.view()["picture"] == (640, 360)
    host.step()
    assert host.view()["picture"] == (800, 600)


def test_pictures_that_stop_are_noticed_by_steps_without_one(make):
    host = make()
    host.start()
    host.frames.submit(picture())
    host.step()
    host.clock[0] += 3.0
    host.step()
    assert host.view()["reading"]["state"] == "no_picture" and drawn(host).startswith("seen ['game_window_found', 'capture_paused']")


def test_a_click_for_a_plugin_that_has_not_started_is_lost_and_one_a_step_later_is_not(make):
    """As in a host with threads: a plugin is started at the end of a step, after the step's messages."""
    click = {"type": "click", "plugin": "says", "id": "x"}
    checked, off = make(checking=True), make(on=False)
    for host, turn_on in ((checked, checked.begin), (off, lambda: off.send({"type": "turn", "plugin": "says", "on": True}))):
        host.start()
        turn_on()
        host.send(click)
        host.step()
        assert "clicks 0" in drawn(host)
        host.send(click)
        host.step()
        assert "clicks 1" in drawn(host)


def test_after_begin_a_plugin_s_first_events_are_those_of_a_later_step(make):
    """The picture of the same step it sees in the state only. Without the checking it gets the events of the first picture."""
    checked, plain = make(checking=True), make()
    for host in (checked, plain):
        host.start()
        if host is checked:
            host.begin()
        host.frames.submit(picture())
        host.step()
    assert drawn(checked) == "seen [] clicks 0 picture 100.0"
    assert drawn(plain) == "seen ['game_window_found'] clicks 0 picture 100.0"
    checked.clock[0] += 3.0
    checked.step()
    assert drawn(checked).startswith("seen ['capture_paused']")


def test_after_the_stop_messages_and_pictures_are_checked_and_not_handled(make):
    host = make()
    host.start()
    host.step()
    host.frames.submit(picture())  # waits, and is not read any more
    host.stop()
    before = host.view()["text_size"]
    host.send({"type": "text_size", "size": 1.5})
    host.frames.submit(picture())
    assert host.view()["picture"] is None and host.view()["text_size"] == before
    with pytest.raises(ValueError):
        host.send({"type": "text_size", "size": "big"})
    with pytest.raises(ValueError):
        host.frames.submit(b"no picture")


def test_a_message_just_before_the_stop_is_kept(make):
    host = make()
    host.start()
    host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
    host.stop()
    assert "font_set: windows" in host.settings_file("core").read_text(encoding="utf-8")


# Criterion 5: after an error.

def test_a_picture_that_cannot_be_read_does_not_stop_the_step(make, monkeypatch):
    host = make()
    host.start()
    host.step()
    real, tried = host.engine.process, []

    def process(seen):
        tried.append(seen)
        if len(tried) < 3:
            raise ValueError("a bad picture")
        return real(seen)

    monkeypatch.setattr(host.engine, "process", process)
    for number in range(3):
        host.frames.submit(picture(number))
        host.send({"type": "click", "plugin": "says", "id": "x"})
        host.step()
        assert f"clicks {number + 1}" in drawn(host)
        assert "a bad picture" in host.view()["notice"]
    assert len(tried) == 3 and log_of(host).count("the engine could not handle a picture") == 1
    assert host.view()["picture"] == (640, 360)


def test_a_message_that_fails_is_logged_and_the_others_are_handled(make, monkeypatch):
    host = make()
    host.start()
    host.step()
    monkeypatch.setattr(host._by_name["says"], "input", lambda *_: 1 / 0)
    host.send({"type": "input", "plugin": "says", "id": "x", "text": "y"})
    host.send({"type": "click", "plugin": "says", "id": "x"})
    host.step()
    host.step()
    assert "clicks 1" in drawn(host) and log_of(host).count("a message from a display could not be handled") == 1


def test_a_plugin_that_would_end_is_told_at_the_next_step(make):
    host = make()
    host.start()
    host.step()
    host.send({"type": "click", "plugin": "says", "id": "crash"})
    host.step()
    host.step()
    (says,) = host.view()["plugins"]
    assert says["problem"] == "Says stopped" and says["on"] and not says["panel"]


def test_the_log_names_the_places_in_leafpeek_where_a_plugin_broke_and_nothing_that_it_read(make):
    host = make()
    host.start()
    host.step()
    host.send({"type": "click", "plugin": "says", "id": "break"})
    host.step()
    (line,) = [line for line in log_of(host).splitlines() if " broke at " in line]
    # The form that official-web-app/shared/feedback.ts looks for.
    assert re.search(r" WARNING host\.driven: the plugin says broke at plugin\.py:\d+( [a-z0-9_/]+\.py:\d+)*$", line)
    assert "quarmby" not in log_of(host).lower()


def test_after_any_other_error_the_next_step_does_what_was_left(make, monkeypatch):
    host = make()
    host.start()
    monkeypatch.setattr(host._files["core"], "check", lambda now, times=[]: times.append(now) or (1 / 0 if len(times) == 1 else ({}, [])))
    host.frames.submit(picture())
    host.step()
    assert "the host failed" in log_of(host) and drawn(host) is None
    host.step()
    assert drawn(host) == "seen ['game_window_found'] clicks 0 picture 100.0" and "the game's window was found" in log_of(host)
    assert log_of(host).count("the host failed") == 1


def test_what_is_no_exception_leaves_the_step_and_the_next_one_is_tried(make):
    host = make()
    host.start()
    host.step()
    host.send({"type": "click", "plugin": "says", "id": "stop"})
    host.send({"type": "click", "plugin": "says", "id": "x"})
    with pytest.raises(KeyboardInterrupt):
        host.step()
    host.step()
    assert "clicks 1" in drawn(host)


ENDS = """
from leafpeek.plugin import Plugin
plugin = Plugin()
def clicked(id):
    raise KeyboardInterrupt(id)
plugin.on_click(clicked)
@plugin.on_end
def end():
    (plugin.data_folder / "saved").touch()
    if plugin.data_folder.name == "first":
        raise KeyboardInterrupt("at the end")
plugin.run()
"""


@pytest.mark.parametrize("clicks, raised", [((), "at the end"), (("first", "second"), "a click")], ids=["in on_end", "in a click before it"])
def test_ctrl_c_during_the_stop_is_raised_once_every_plugin_has_saved(tmp_path, monkeypatch, clicks, raised):
    monkeypatch.setattr(leafpeek.plugins, "__file__", str(tmp_path / "none" / "__init__.py"))
    for name in ("first", "second"):
        folder = tmp_path / "plugins" / name
        folder.mkdir(parents=True)
        (folder / "main.py").write_text(ENDS, encoding="utf-8")
        (folder / "plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]\nevents: []\non: true\n", encoding="utf-8")
    host = DrivenHost(PushInput(), tmp_path / "host", [tmp_path / "plugins"])
    host.start()
    host.step()
    for name in clicks:
        host.send({"type": "click", "plugin": name, "id": "a click"})
    with pytest.raises(KeyboardInterrupt, match=raised):
        host.stop()
    assert [(host.folder / "plugin-data" / name / "saved").exists() for name in ("first", "second")] == [True, True]
    assert log_of(host).count("LeafPeek shut down") == 1 and not logging.getLogger("leafpeek").handlers
    host.stop()  # nothing is left to do
