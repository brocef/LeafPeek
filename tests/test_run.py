"""`leafpeek run`: which folder each thing comes from, the values taken over from `overlay.json`, and the order of the first log lines."""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import threading
from pathlib import Path

import numpy as np
import pytest

import waiting
import yaml
from conftest import make_window
from fakes import FakeStopRequests

from leafpeek import desktop
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.frames import data, debug
from leafpeek.frames.clips import Clips
from leafpeek.host import early
from leafpeek.host.host import Host
from leafpeek.host.screen import estimate
from leafpeek.tools import run

PLUGINS = Path(__file__).parent / "plugins"


@pytest.fixture
def leafpeek(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.delenv("LEAFPEEK_DEVELOPMENT", raising=False)  # set by the developer's own shell, it would change what is built
    (tmp_path / "leafpeek").mkdir()
    yield tmp_path / "leafpeek"
    early.release(None)  # a test that failed half-way leaves nothing held for the next


def core(folder):
    return yaml.safe_load((folder / "settings" / "core.yaml").read_text(encoding="utf-8"))


def write_core(folder, text):
    (folder / "settings").mkdir(parents=True, exist_ok=True)
    (folder / "settings" / "core.yaml").write_text(text, encoding="utf-8")


def test_the_core_does_not_read_overlay_json(leafpeek):
    """What an older LeafPeek kept there is for the overlay alone (tests/test_overlay_settings.py)."""
    text = json.dumps({"text_size": 0.79, "capture_delay": 2, "places": {}})
    (leafpeek / "overlay.json").write_text(text, encoding="utf-8")
    host, _, _ = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    assert not {"text_size", "capture_delay"} & (set(core(leafpeek)) | set(host.core_settings)) and host.view()["earlier"] == {}
    assert (leafpeek / "overlay.json").read_text(encoding="utf-8") == text


def test_with_another_data_folder_collected_data_goes_there_and_the_rest_stays(leafpeek, tmp_path):
    """Criterion 15, the start half."""
    elsewhere = tmp_path / "elsewhere"
    write_core(leafpeek, f"data_folder: '{elsewhere}'\n")
    shutil.copytree(PLUGINS / "good", leafpeek / "plugins" / "good")
    (leafpeek / "recordings" / "old").mkdir(parents=True)
    clips = Clips(PushInput())
    host, _, screen = run.build(clips, False, data.leafpeek_folder(), data.data_folder())
    assert host.folder == elsewhere and host.settings_folder == leafpeek / "settings"
    assert "good" in [p["name"] for p in host.view()["plugins"]]  # the player's own plugins are still read from the LeafPeek folder
    assert screen._own._file == leafpeek / "overlay.json"  # and so is overlay.json
    assert host._plugins.all[0]._folder.parent == elsewhere / "plugin-data"
    assert host.engine._learner is not None and host.engine._learner.seen._folder == elsewhere / "items"
    seen = Observation(0.0, make_window(), np.zeros((24, 32, 3), np.uint8), None)
    assert debug.save(seen, {"exp_text": "unreadable"}).parent == elsewhere / "debug"
    clips._kept.append(seen)
    clips.capture()
    for thread in clips._capturing:
        waiting.held(thread, 10, "thread ended")
    assert [p.name[:8] for p in (elsewhere / "recordings").iterdir()] == ["capture-"]
    assert (leafpeek / "recordings" / "old").is_dir() and not (leafpeek / "debug").exists()  # nothing already there moves, and nothing new is added


class Recorded(Host):
    """A host whose core's log is a list, as the logs part's file will be."""

    def _open_log(self):
        self.lines = []
        handler = logging.Handler()
        handler.emit = lambda record: self.lines.append(record.getMessage())
        return handler


def test_settings_problems_are_printed_at_once_and_follow_the_first_lines_of_the_core_s_log(leafpeek, tmp_path, capsys):
    """Criterion 16."""
    write_core(leafpeek, 'log_files_kept: 99\n')
    early.hold()
    host = Recorded(PushInput(), tmp_path / "data", settings_folder=leafpeek / "settings", local=True)
    printed = capsys.readouterr().err
    assert "log_files_kept" in printed and "99" in printed  # before the host starts
    host.start()
    try:
        problem = next(i for i, line in enumerate(host.lines) if "log_files_kept" in line)
        assert host.lines[0].startswith("LeafPeek ") and " started, with Python " in host.lines[0]
        assert host.lines[1] == f"settings in {leafpeek / 'settings'}, data in {tmp_path / 'data'}"
        assert problem == 2
        logging.getLogger("leafpeek").warning("a line after the start")
        assert host.lines[problem + 1:].count("a line after the start") == 1  # not always the last one: the plugins' threads tell there that they started
    finally:
        host.stop()
    assert "log_files_kept" not in capsys.readouterr().err  # printed once only
    logging.getLogger("leafpeek").warning("a line after the stop")
    assert host.lines[-1] == "LeafPeek shut down"  # the logs item's last line


def test_the_home_folder_is_written_as_a_tilde():
    shown = Path("~") / "LeafPeekData" / "settings"  # the system's own separator (spec decision 6)
    assert run.Host.where(Path.home() / "LeafPeekData" / "settings", Path("/elsewhere")) == f"settings in {shown}, data in {Path('/elsewhere')}"


def test_held_lines_are_dropped_without_a_log_and_nothing_is_held_afterwards(leafpeek, capsys):
    early.hold(echo=False)
    logging.getLogger("leafpeek").warning("held")
    assert "held" not in capsys.readouterr().err  # without echo, only kept
    early.release(None)
    early.release(None)  # twice does nothing
    assert all(type(h).__name__ != "_Held" for h in logging.getLogger("leafpeek").handlers)


def test_a_clips_from_build_reads_screenshots_kept_from_the_core_s_settings(leafpeek):
    """The screenshot limit's step 6."""
    write_core(leafpeek, "screenshots_kept: 7\n")
    clips = Clips(PushInput())
    run.build(clips, False, leafpeek, data.data_folder())
    assert clips.kept() == 7


def test_what_is_recorded_by_itself_asks_the_engine_what_is_play(leafpeek):
    clips = Clips(PushInput())
    host, _, _ = run.build(clips, False, leafpeek, data.data_folder())
    assert clips.in_play == host.engine.state._in_play


# The screenshot limit at start (its criteria 7, 8, 10 and 12). Capture and picture names are built from parts.

def _fill(folder, captures, pictures):
    from test_keeping import make_capture, make_picture, name, picture_stem

    for n in range(1, captures + 1):
        make_capture(folder / "recordings", name(n))
    for n in range(1, pictures + 1):
        make_picture(folder / "debug", picture_stem(n))


def _counts(folder):
    from leafpeek.frames import keeping

    return len(keeping.counted_captures(folder / "recordings")), len(keeping.counted_pictures(folder / "debug"))


def test_tidy_applies_both_limits_from_the_core_s_settings(leafpeek):
    from test_keeping import _leftover

    write_core(leafpeek, "screenshots_kept: 2\ndebug_pictures_kept: 3\n")
    _fill(leafpeek, 5, 5)
    (leafpeek / "recordings").mkdir(exist_ok=True)
    dot = _leftover(leafpeek / "recordings", 99)  # handled first, and not counted
    host, _, _ = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    run.tidy(host)
    assert _counts(leafpeek) == (2, 3) and not dot.exists()


def test_at_start_at_most_10_of_each_go(leafpeek):
    write_core(leafpeek, "screenshots_kept: 5\ndebug_pictures_kept: 5\n")
    _fill(leafpeek, 25, 25)
    host, _, _ = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    run.tidy(host)
    assert _counts(leafpeek) == (15, 15)
    run.tidy(host)
    assert _counts(leafpeek) == (5, 5)


def test_play_applies_the_limits_before_the_overlay_s_loop(leafpeek, monkeypatch):
    import sys
    import threading

    monkeypatch.setattr(sys, "excepthook", sys.excepthook)  # play sets both, for the core's log
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    write_core(leafpeek, "screenshots_kept: 1\ndebug_pictures_kept: 2\n")
    _fill(leafpeek, 4, 4)
    seen = []

    class Overlay:
        def __init__(self, shapes):
            pass

        measure = staticmethod(estimate)  # the canvas's measure and mouse, which `play` gives its screen

        def pointer(self):
            return None

        def run(self, until):
            seen.append(_counts(leafpeek))

    monkeypatch.setattr(run, "LocalCapture", PushInput)
    monkeypatch.setattr(run, "Overlay", Overlay)
    monkeypatch.setattr(run.platform, "stop_requests", FakeStopRequests)
    assert run.play() == 0
    assert seen == [(1, 2)]


def test_what_tidy_deletes_is_one_line_in_core_log(leafpeek):
    from test_keeping import name

    write_core(leafpeek, "screenshots_kept: 3\n")
    _fill(leafpeek, 5, 0)
    host, _, _ = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    host.start()
    try:
        run.tidy(host)
        run.tidy(host)  # nothing more over the limit: no line
    finally:
        host.stop()
    said = [line for line in (leafpeek / "logs" / "core.log").read_text(encoding="utf-8").splitlines() if "captures" in line]
    assert len(said) == 1 and said[0].endswith(f"kept 3 captures; deleted the oldest: {name(1)}, {name(2)}")


def test_build_s_window_is_local_shuts_down_and_opens_with_the_real_opener(leafpeek, monkeypatch):
    """The settings window's step 8: `leafpeek run` gives its screen `LocalTargets(host)` and `desktop.open`, which is replaced here by a
    recorder before `build`, so that nothing is really opened."""
    from leafpeek import desktop
    from leafpeek.host.targets import LocalTargets
    from leafpeek.overlay import Button, Dialog

    opened = []
    monkeypatch.setattr(desktop, "open", lambda target, report: opened.append(target))
    host, _, screen = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    assert isinstance(screen._targets, LocalTargets) and screen._targets._host is host

    def buttons():
        shapes = screen.shapes({**host.view(), "picture": (1366, 768)})
        return [b for s in shapes for b in (s.contents if isinstance(s, Dialog) else (s,)) if isinstance(b, Button)]

    next(b for b in buttons() if b.text == "Settings").press()
    assert buttons()[-1].text == "Shut down"
    [b for b in buttons() if b.text == "Configure"][-1].press()  # the core's, after the chosen plugin's
    next(b for b in buttons() if b.text == "View screenshots").press()
    assert opened == [desktop.Target("edit", str(host.settings_file("core")), opened[0].missing),
                      desktop.Target("folder", str(host.folder / "recordings"), make=True)]


# Development mode: LEAFPEEK_DEVELOPMENT=1 adds the Development plugin and a collector (design section 12.5).

class _Spied(Host):
    made = []

    def __init__(self, *args, **kwargs):
        _Spied.made.append(kwargs)
        super().__init__(*args, **kwargs)


@pytest.mark.parametrize("value", [None, "", "yes", "1"])
def test_the_development_plugin_is_there_only_with_leafpeek_development_1(leafpeek, monkeypatch, value):
    if value is not None:
        monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", value)
    _Spied.made.clear()
    monkeypatch.setattr(run, "Host", _Spied)
    host, _, _ = run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    (made,) = _Spied.made
    if value == "1":
        assert made["development"] == run.DEVELOPMENT and made["collector"] is not None
    else:
        assert made.get("development") is None and made.get("collector") is None
    on = {p["name"]: p["on"] for p in host.view()["plugins"]}
    assert on == {"debugger": False, "market_analyzer": True, "party_quester": True, "progression_tracker": True} | ({"development": True} if value == "1" else {})


def test_another_value_of_leafpeek_development_is_warned_about(leafpeek, monkeypatch, caplog):
    monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", "yes")
    run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    assert "LEAFPEEK_DEVELOPMENT is 'yes'; only 1 turns development mode on" in [r.getMessage() for r in caplog.records]


def test_development_mode_needs_the_repository_s_tasks_folder(leafpeek, monkeypatch, caplog, tmp_path):
    monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", "1")
    monkeypatch.setattr(run, "TASKS", tmp_path / "no-repository" / "tasks")
    _Spied.made.clear()
    monkeypatch.setattr(run, "Host", _Spied)
    run.build(Clips(PushInput()), False, leafpeek, data.data_folder())
    assert _Spied.made[0].get("collector") is None and _Spied.made[0].get("development") is None
    assert any(r.getMessage().startswith("LEAFPEEK_DEVELOPMENT is 1, but there is no tasks folder at") for r in caplog.records)


def test_development_results_go_to_the_tasks_folder_of_the_data_folder(leafpeek, monkeypatch, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    write_core(leafpeek, f"data_folder: '{elsewhere}'\n")
    monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", "1")
    _Spied.made.clear()
    monkeypatch.setattr(run, "Host", _Spied)
    run.build(Clips(PushInput()), False, data.leafpeek_folder(), data.data_folder())
    assert _Spied.made[0]["collector"].folder == elsewhere / "tasks"


def test_a_shell_s_development_mode_does_not_reach_the_tests():
    """tests/conftest.py removes LEAFPEEK_DEVELOPMENT for every test, so that a shell that exports it changes no test."""
    assert "LEAFPEEK_DEVELOPMENT" not in os.environ


def test_play_stops_when_the_system_asks_and_ignores_requests_once_stopping(leafpeek, monkeypatch):
    """Acceptance criterion 12 (spec decision 9): Ctrl+C or Ctrl+Break in the console, SIGTERM, or another program asking, ends
    the overlay's loop by its `until`, as the Shut down button does, and LeafPeek stops cleanly. Requests are handled only around
    the loop, and ignored once stopping is under way."""
    import sys
    import threading

    from leafpeek.host.host import Host

    monkeypatch.setattr(sys, "excepthook", sys.excepthook)  # play sets both, for the core's log
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    requests, seen = FakeStopRequests(), []
    monkeypatch.setattr(run.platform, "stop_requests", lambda: requests)
    real_stop = Host.stop

    def stop(self):
        seen.append(("host stopped", list(requests.calls)))
        real_stop(self)

    class Overlay:
        def __init__(self, shapes):
            pass

        measure = staticmethod(estimate)  # the canvas's measure and mouse, which `play` gives its screen

        def pointer(self):
            return None

        def run(self, until):
            seen.append(("loop", list(requests.calls)))
            assert not until() and not until()
            requests.ask()  # as Ctrl+C would, between two steps
            seen.append(("asked", until()))

    monkeypatch.setattr(Host, "stop", stop)
    monkeypatch.setattr(run, "LocalCapture", PushInput)
    monkeypatch.setattr(run, "Overlay", Overlay)
    assert run.play() == 0
    assert seen == [("loop", ["handle"]), ("asked", True), ("host stopped", ["handle"])]
    assert requests.calls == ["handle", "ignore"]


# `play(overlay=False)`: the overlay opt-in item's step 2. Nothing is drawn on the game, and the program's own loop steps the Watcher.

class NoOverlay:
    """Stands in for `run.Overlay` where none may be made."""

    def __init__(self, shapes):
        raise AssertionError("an overlay was made")


@pytest.fixture
def without_overlay(leafpeek, monkeypatch):
    """`play` with no real capture, no real stop requests and no overlay. Gives the stop requests; each step of the loop asks
    `steps` (a list the test may fill with functions, called in turn) before the stop is asked, once they are used up."""
    import sys
    import threading

    monkeypatch.setattr(sys, "excepthook", sys.excepthook)  # play sets both, for the core's log
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    requests = FakeStopRequests()
    monkeypatch.setattr(run.platform, "stop_requests", lambda: requests)
    monkeypatch.setattr(run, "LocalCapture", PushInput)
    monkeypatch.setattr(run, "Overlay", NoOverlay)
    requests.steps = []

    def between_steps():
        if requests.steps:
            requests.steps.pop(0)()
        else:
            requests.ask()

    monkeypatch.setattr(run, "between_steps", between_steps)
    return requests


def test_play_without_the_overlay_makes_none_and_starts_every_plugin(without_overlay, capsys):
    """Criteria 1 and 2, the play half."""
    seen = []
    assert run.play(started=lambda host: seen.append([p["name"] for p in host.view()["plugins"] if p["on"]]), overlay=False) == 0
    assert seen and "progression_tracker" in seen[0]
    first = capsys.readouterr().out.splitlines()[0]
    assert first.startswith("Running with Market Analyzer, Party Quester, Progression Tracker. Turned off: Debugger. ") and "Ctrl+C" in first and "Settings" not in first and "Shut down" not in first


def test_play_without_the_overlay_steps_the_watcher_until_asked_to_stop(without_overlay, monkeypatch):
    """Criteria 4 and 5."""
    steps, stopped = [], []
    real_step, real_stop = run.Watcher.step, run.Host.stop
    monkeypatch.setattr(run.Watcher, "step", lambda self: steps.append(1) or real_step(self))
    monkeypatch.setattr(run.Host, "stop", lambda self: stopped.append(list(without_overlay.calls)) or real_stop(self))
    without_overlay.steps = [lambda: None, lambda: None]  # the stop is asked on the third
    assert run.play(overlay=False) == 0
    assert len(steps) >= 3 and stopped == [["handle"]]
    assert without_overlay.calls == ["handle", "ignore"]


def test_play_with_record_and_no_overlay_records(without_overlay, monkeypatch):
    """Criterion 4, `--record`."""
    saved = []
    monkeypatch.setattr(Clips, "save", lambda self, what, until_closed=False: saved.append((what, until_closed)))
    assert run.play(record=True, overlay=False) == 0
    assert ("run", True) in saved


def test_play_without_the_overlay_saves_a_moment(without_overlay, monkeypatch):
    """Criterion 4, moments: `record_moments` is on by default."""
    from leafpeek.host import diagnostics

    saved, answers = [], [["level_up"]]
    monkeypatch.setattr(Clips, "save", lambda self, what, until_closed=False: saved.append(what))
    monkeypatch.setattr(diagnostics.Moments, "of", lambda self, new, areas, now: answers.pop(0) if answers else [])
    assert run.play(overlay=False) == 0
    assert saved == ["level_up"]


def test_without_the_overlay_a_failed_save_is_printed_once(without_overlay, monkeypatch, capsys):
    """Criterion 6."""
    notices = [("", "info"), ("saved capture-1", "info"), ("could not save X", "bad"), ("could not save X", "bad"),
               ("could not save X", "bad"), ("", "info")]
    monkeypatch.setattr(run.Watcher, "notice", property(lambda self: notices.pop(0) if notices else ("", "info")))
    without_overlay.steps = [lambda: None] * 6
    assert run.play(overlay=False) == 0
    err = capsys.readouterr().err
    assert err.count("LeafPeek: could not save X") == 1 and "capture-1" not in err


# The command: `--overlay`, `--port`, the hidden `--page`, and a port in use (the overlay opt-in item's step 3). Each run asks for
# port 0, so that the system picks a free one; none uses 8770.

def _command(*words):
    from leafpeek.cli import build_parser

    return build_parser().parse_args(["run", *words])


def _ask(port, path, data=None, **headers):
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", data, headers), timeout=10) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, b""


def _port(printed):
    import re

    return int(re.search(r"http://127\.0\.0\.1:(\d+)", printed).group(1))


def test_run_shows_the_page_and_its_buttons_work_without_the_overlay(without_overlay, capsys):
    """Criteria 1, 2, 3 and 5 through the command."""
    from test_host import buttons, until

    seen = {}

    def on_the_page():
        printed = capsys.readouterr().out
        seen["printed"] = printed
        port = _port(printed)
        own = f"http://127.0.0.1:{port}"

        def tracker():
            status, body = _ask(port, "/view")
            assert status == 200
            return next(p for p in json.loads(body)["plugins"] if p["name"] == "progression_tracker")

        until(lambda: buttons(tracker()) == ["Start session"])
        click = json.dumps({"type": "click", "plugin": "progression_tracker", "id": "Start session"}).encode()
        assert _ask(port, "/send", click, Origin=own)[0] == 204
        until(lambda: buttons(tracker()) == ["Pause", "End", "Not now"])

    without_overlay.steps = [on_the_page]
    assert run._run(_command("--port", "0")) == 0
    first, address = seen["printed"].splitlines()[:2]
    assert first.endswith("Ctrl+C, or Shut down on the page's Controls, stops it.") and "Settings" not in first
    assert address.startswith("The plugins are at http://127.0.0.1:")
    assert without_overlay.calls == ["handle", "ignore"]


def test_run_with_overlay_draws_it_first_serves_the_page_and_shuts_down_from_the_window(without_overlay, monkeypatch, capsys):
    """Criterion 7."""
    from test_settings_window_tools import last_button, press

    order, real_start = [], run.Host.start
    monkeypatch.setattr(run.Host, "start", lambda self: order.append("host") or real_start(self))

    class Overlay:
        def __init__(self, shapes):
            order.append("overlay")
            self.shapes = shapes

        measure = staticmethod(estimate)

        def pointer(self):
            return None

        def run(self, until):
            assert _ask(_port(capsys.readouterr().out), "/view")[0] == 200
            press(self.shapes(), "Settings")
            last_button(self.shapes()).press()
            last_button(self.shapes()).press()
            assert until()

    monkeypatch.setattr(run, "Overlay", Overlay)
    assert run._run(_command("--overlay", "--port", "0")) == 0
    assert order == ["overlay", "host"]


def test_run_with_overlay_where_none_can_be_drawn_says_so_and_starts_nothing(without_overlay, monkeypatch, capsys):
    """Criterion 8."""
    from leafpeek.host import web_page

    servers, starts, real_listen = [], [], web_page.listen
    monkeypatch.setattr(web_page, "listen", lambda port: servers.append(real_listen(port)) or servers[-1])
    monkeypatch.setattr(run.Host, "start", lambda self: starts.append(self))

    class Overlay:
        def __init__(self, shapes):
            raise RuntimeError("drawing over the game is not supported on this system yet")

    monkeypatch.setattr(run, "Overlay", Overlay)
    assert run._run(_command("--overlay", "--port", "0")) == 1
    assert "drawing over the game is not supported" in capsys.readouterr().err
    assert not starts and servers[0].socket.fileno() == -1  # the page's port is given back


@pytest.mark.parametrize("words, overlay", [(["--page"], False), (["--page", "--overlay"], True)])
def test_page_is_still_accepted_and_changes_nothing(without_overlay, monkeypatch, words, overlay):
    """Criterion 9."""
    made = []

    class Overlay:
        def __init__(self, shapes):
            made.append(1)

        measure = staticmethod(estimate)

        def pointer(self):
            return None

        def run(self, until):
            pass

    monkeypatch.setattr(run, "Overlay", Overlay)
    args = _command(*words, "--port", "0")
    assert args.overlay is overlay
    assert run._run(args) == 0 and len(made) == overlay


def test_run_s_help_lists_overlay_port_and_record_but_not_page(capsys):
    """Criterion 9, the help."""
    with pytest.raises(SystemExit):
        _command("--help")
    shown = capsys.readouterr().out
    assert "--overlay" in shown and "--port" in shown and "--record" in shown and "--page" not in shown


def test_run_s_port_is_the_page_s(without_overlay, monkeypatch):
    """Criterion 10. The spy answers with a server on a port the system picks, so that 8771 is never bound."""
    from leafpeek.host import web_page

    asked, real_listen = [], web_page.listen
    monkeypatch.setattr(web_page, "listen", lambda port: asked.append(port) or real_listen(0))
    assert run._run(_command("--port", "8771")) == 0
    assert asked == [8771]


def test_a_port_in_use_is_one_line_and_starts_nothing(without_overlay, monkeypatch, capsys):
    """Criterion 11."""
    import socket

    starts = []
    monkeypatch.setattr(run.Host, "start", lambda self: starts.append(self))
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        port = other.getsockname()[1]
        assert run._run(_command("--port", str(port))) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "--port" in lines[0] and "Traceback" not in printed.err
    assert not starts and "Running with" not in printed.out


def test_a_port_in_use_at_65535_suggests_a_port_that_exists(without_overlay, monkeypatch, capsys):
    """The port-checks item, criterion 4: the next port up from 65535 does not exist, so the one below is suggested."""
    import errno

    from leafpeek.host import web_page

    def refused(port):
        raise OSError(errno.EADDRINUSE, "Address already in use")

    starts = []
    monkeypatch.setattr(run.Host, "start", lambda self: starts.append(self))
    monkeypatch.setattr(web_page, "listen", refused)
    assert run._run(_command("--port", "65535")) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and "--port 65534" in lines[0] and "65536" not in lines[0]
    assert not starts


@pytest.mark.parametrize("port", ["70000", "65536", "-1"])
def test_a_port_out_of_range_is_one_line_and_starts_nothing(without_overlay, monkeypatch, capsys, port):
    """Review round 1, finding E: a port no system can use is said in one line, as a port in use is, not as a traceback."""
    starts = []
    monkeypatch.setattr(run.Host, "start", lambda self: starts.append(self))
    assert run._run(_command(f"--port={port}")) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and port in lines[0] and "65535" in lines[0] and "Traceback" not in printed.err
    assert not starts and "Running with" not in printed.out


def test_the_overlay_s_open_web_ui_opens_the_page_this_run_serves(leafpeek, monkeypatch, capsys):
    """Criterion 4 of 2026-12-22-the-overlay-s-settings-window-has-a-button-that-opens-the-web-page: the port the server really has, and the address that is printed."""
    from leafpeek.host import web_page
    from leafpeek.overlay import Button, Dialog

    opened, ports = [], []
    listen = web_page.listen
    monkeypatch.setattr(web_page, "listen", lambda port: ports.append(listen(0)) or ports[-1])
    monkeypatch.setattr("leafpeek.desktop.open", lambda target, report: opened.append(target.where))
    monkeypatch.setattr(run, "LocalCapture", PushInput)
    monkeypatch.setattr(run.platform, "stop_requests", FakeStopRequests)

    class Pressing:
        def __init__(self, shapes):
            self.shapes = shapes

        def measure(self, text, size, *, face, weight):
            return len(text) * 0.6 * size

        def pointer(self):
            return None

        def run(self, until):
            for text in ("Settings", "Open web UI"):
                shapes = [b for s in self.shapes() for b in (s.contents if isinstance(s, Dialog) else (s,))]
                next(b for b in shapes if isinstance(b, Button) and b.text == text).press()

    monkeypatch.setattr(run, "Overlay", Pressing)
    parser = argparse.ArgumentParser()
    run._arguments(parser)
    assert run._run(parser.parse_args(["--overlay"])) == 0
    assert opened == [f"http://127.0.0.1:{ports[0].server_port}"] and opened[0] in capsys.readouterr().out


# LeafPeek's own controls on the page (the web controls item, step 4). What opens a place is a stand-in, and the pictures are none or
# the test's own.

@pytest.fixture
def controls(monkeypatch):
    from leafpeek.host import own_controls

    monkeypatch.setattr(own_controls.desktop, "open", lambda *_: pytest.fail("a place was opened"))
    return own_controls.OwnControls("leafpeek run")


SHUT_DOWN = {"type": "control", "do": "shut_down"}


@pytest.fixture
def ending(monkeypatch, controls):
    """What `stopping` was each time the host was stopped."""
    seen, real_stop = [], run.Host.stop
    monkeypatch.setattr(run.Host, "stop", lambda self: seen.append(controls.stopping) or real_stop(self))
    return seen


def test_shut_down_on_the_page_ends_play(without_overlay, controls, ending):
    """Criteria 10 and 11: no stop is asked of the system, and the host stops once, after `stopping` is set."""
    after = []
    without_overlay.steps = [lambda: None, lambda: controls.ask(SHUT_DOWN, True), lambda: after.append("a step after the shutdown")]
    assert run.play(overlay=False, controls=controls) == 0
    assert ending == [True] and after == [] and without_overlay.calls == ["handle", "ignore"]


def test_a_stop_request_sets_stopping_before_the_host_stops(without_overlay, controls, ending):
    """Criterion 11, Ctrl+C."""
    assert run.play(overlay=False, controls=controls) == 0
    assert ending == [True]


@pytest.mark.parametrize("by", ["page", "window"])
def test_with_the_overlay_either_shut_down_ends_play(without_overlay, monkeypatch, controls, ending, by):
    """Criteria 10 and 11."""
    from test_settings_window_tools import last_button, press

    class Overlay:
        def __init__(self, shapes):
            self.shapes = shapes

        measure = staticmethod(estimate)

        def pointer(self):
            return None

        def run(self, until):
            assert not until()
            if by == "page":
                controls.ask(SHUT_DOWN, True)
            else:
                press(self.shapes(), "Settings")
                last_button(self.shapes()).press()
                last_button(self.shapes()).press()
            assert until()

    monkeypatch.setattr(run, "Overlay", Overlay)
    assert run.play(controls=controls) == 0
    assert ending == [True]


def test_a_capture_asked_on_the_page_is_taken_by_the_loop(without_overlay, monkeypatch, controls):
    from leafpeek.frames import keeping

    notes = []
    monkeypatch.setattr(Clips, "capture", lambda self, note=None: notes.append(note))
    seen = []
    without_overlay.steps = [lambda: controls.ask({"type": "control", "do": "capture", "delay": 0}, True), lambda: seen.append(list(notes))]
    assert run.play(overlay=False, controls=controls) == 0
    assert seen == [[keeping.PAGE_CAPTURE_NOTE]]


def test_the_command_s_page_shuts_it_down_and_answers_until_the_host_has_stopped(without_overlay, monkeypatch, capsys):
    """Criteria 10 and 11 through the command and its real server."""
    from leafpeek.host import own_controls

    monkeypatch.setattr(own_controls.desktop, "open", lambda *_: pytest.fail("a place was opened"))
    seen, real_stop, port = [], run.Host.stop, []

    def controls():
        return json.loads(_ask(port[0], "/view")[1])["controls"]

    def stop(self):
        seen.append(controls()["stopping"])  # the server still answers while the host stops
        real_stop(self)

    def on_the_page():
        port.append(_port(capsys.readouterr().out))
        own = f"http://127.0.0.1:{port[0]}"
        before = controls()
        assert before["here"] and before["started_with"] == "leafpeek run" and "capture" in before["can"] and not before["stopping"]
        assert _ask(port[0], "/send", json.dumps(SHUT_DOWN).encode())[0] == 403  # with no Origin
        assert not controls()["stopping"]
        assert _ask(port[0], "/send", json.dumps(SHUT_DOWN).encode(), Origin=own)[0] == 204

    monkeypatch.setattr(run.Host, "stop", stop)
    without_overlay.steps = [on_the_page, lambda: pytest.fail("the loop went on")]
    assert run._run(_command("--port", "0")) == 0
    assert seen == [True]


def test_a_setting_sent_just_before_shut_down_on_the_page_is_saved(without_overlay, monkeypatch, capsys, leafpeek):
    """Review round 1, finding 4. The host's own thread never comes to the message here, so that only its stop can save it."""
    handle = run.Host._handle_messages
    monkeypatch.setattr(run.Host, "_handle_messages", lambda self: threading.current_thread() is not self._thread and handle(self))
    monkeypatch.setattr(desktop, "open", lambda *_: pytest.fail("a place was opened"))

    def on_the_page():
        port = _port(capsys.readouterr().out)
        for message in ({"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 900}, SHUT_DOWN):
            assert _ask(port, "/send", json.dumps(message).encode(), Origin=f"http://127.0.0.1:{port}")[0] == 204

    without_overlay.steps = [on_the_page, lambda: pytest.fail("the loop went on")]
    assert run._run(_command("--port", "0")) == 0
    assert core(leafpeek)["screenshots_kept"] == 900
