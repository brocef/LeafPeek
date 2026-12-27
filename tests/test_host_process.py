"""`leafpeek host-process`: one player's host behind standard input and output, as a server of a developer's own runs it."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from queue import Empty, Queue

import cv2
import pytest

import waiting
from debugger_on import debugger_on
import yaml
from test_status_bar import frame_with

from leafpeek import look, platform
from leafpeek.engine.inputs import PushInput
from leafpeek.host import process as host_process
from leafpeek.host.process import message, read_message


def start(folder, stderr=subprocess.DEVNULL, more=(), program=("-m", "leafpeek")):
    """host-process, started as a program that can be asked to stop (Ctrl+Break on Windows, SIGTERM on POSIX)."""
    environment = {**os.environ, "LEAFPEEK_DATA": str(folder / "data")}
    return platform.processes().start([sys.executable, *program, "host-process", str(folder / "player"), *more],
                                      stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=stderr, env=environment, stoppable=True)


def end(program):
    """Ends what is left, whatever happened in the test; nothing once it has ended."""
    program.end_all()
    program.wait(10)


class Running:
    """The process, with a thread that collects what it writes."""

    def __init__(self, folder, stderr=subprocess.DEVNULL, more=()):
        self.program = start(folder, stderr, more)
        self.messages: Queue = Queue()
        threading.Thread(target=self._collect, daemon=True).start()

    def _collect(self):
        while (one := read_message(self.program.stdout)) is not None:
            self.messages.put((one[0], json.loads(one[1])))

    def send(self, kind, content):
        self.program.stdin.write(message(kind, content if isinstance(content, bytes) else json.dumps(content).encode()))
        self.program.stdin.flush()

    def wait_for(self, kind, true=lambda content: True, seconds=15.0):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            try:
                got, content = self.messages.get(timeout=0.2)
            except Empty:
                continue
            if got == kind and true(content):
                return content
        raise AssertionError(f"no {kind!r} message as wanted within {seconds} s")


def tracker(view):
    return next(p for p in view["plugins"] if p["name"] == "progression_tracker")


def buttons(view):
    return [piece["button"] for part in tracker(view)["panel"] if part["type"] == "row" for piece in part["pieces"] if "button" in piece]


ITEMS = """
from leafpeek.plugin import Cell, Plugin, Table

plugin = Plugin()

@plugin.draw
def draw(state):
    return [Table(["Item"], [[Cell("Red Potion", item="Red Potion")]])]

plugin.run()
"""


def test_a_table_of_items_shows_names_alone_and_a_display_that_asks_for_icons_gets_no_error(tmp_path):
    """The item-icons item's criterion 18: this program has no network, so it fetches no icon."""
    (tmp_path / "more" / "items").mkdir(parents=True)
    (tmp_path / "more" / "items" / "main.py").write_text(ITEMS, encoding="utf-8")
    (tmp_path / "more" / "items" / "plugin.yaml").write_text("title: Items\ncommand: [python, main.py]\n", encoding="utf-8")
    running = Running(tmp_path, more=("--plugins", str(tmp_path / "more")))
    try:
        drawn = lambda view: next(p for p in view["plugins"] if p["name"] == "items")["panel"]  # noqa: E731
        view = running.wait_for(b"V", drawn)
        assert drawn(view)[0]["rows"][0]["cells"][0]["item"] == 2000000 and view["icons"] is None
        assert "item_icons" not in view["settings"] and "item_icons" not in {d["name"] for d in view["declarations"]["core"]}
        running.send(b"M", {"type": "icons", "ids": [2000000]})
        running.send(b"M", {"type": "click", "plugin": "nobody", "id": "x"})
        assert "nobody" in running.wait_for(b"E")["problem"]  # the first error is about the second message
    finally:
        end(running.program)


def test_it_reads_only_what_the_plugins_that_are_on_need(tmp_path):
    running = Running(tmp_path)
    try:
        assert running.wait_for(b"V")["not_needed"] == []
        running.send(b"M", {"type": "turn", "plugin": "market_analyzer", "on": False})
        assert running.wait_for(b"V", lambda view: view["not_needed"])["not_needed"] == ["player_shop"]
    finally:
        end(running.program)


def test_pictures_in_views_out_and_a_clean_end(tmp_path):
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    running = Running(tmp_path)
    try:
        def shown(view):
            running.send(b"P", png)
            return view["picture"] == [1366, 768] and buttons(view) == ["Start session"]

        running.send(b"P", png)
        running.wait_for(b"V", shown)
        running.send(b"M", {"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        running.wait_for(b"V", lambda view: buttons(view) == ["Pause", "End", "Not now"])
        running.send(b"G", {"plugin": "debugger", "id": 7})
        page = running.wait_for(b"G")
        assert page["id"] == 7 and page["plugin"] == "debugger" and page["html"].lower().startswith("<!doctype html>")
        # the Debugger has no page of its own: panel.html, with the shared look inside it, since a program elsewhere cannot fetch it
        assert look.text("look.css") in page["html"] and host_process.LOOK_LINK not in page["html"] and 'href="/look.css"' not in page["html"]
        running.send(b"G", {"plugin": "nobody", "id": 8})
        assert "problem" in running.wait_for(b"G", lambda answer: answer["id"] == 8)
        running.send(b"P", b"GIF89a not a png")
        assert "PNG" in running.wait_for(b"E")["problem"]
        running.send(b"M", {"type": "click", "plugin": "nobody", "id": "x"})
        assert "nobody" in running.wait_for(b"E")["problem"]
        # LeafPeek's own controls belong to the page's server on the player's computer (the web controls item, criterion 4).
        running.send(b"M", {"type": "control", "do": "shut_down"})
        assert "a display cannot send" in running.wait_for(b"E")["problem"]
        assert "controls" not in running.wait_for(b"V")
        running.send(b"P", png)  # it goes on after refusing
        running.program.stdin.close()
        started = time.monotonic()
        assert running.program.wait(10) == 0 and time.monotonic() - started < 3
    finally:
        end(running.program)
    assert (tmp_path / "player/plugin-data/progression_tracker/current.json").exists()


def test_a_player_s_host_never_uses_the_items_learned_on_the_computer_it_runs_on(tmp_path):
    """Nor another player's: a server starts one such process for each. The computer's own are in `data/items`."""
    from chrome_like import through_browser
    from test_learning import inventory_with, made
    from leafpeek.builtin import slots
    from leafpeek.tables.seen import SeenItems

    for folder in (tmp_path / "data/items", tmp_path / "other-player/items", tmp_path / "items"):
        seen = SeenItems(folder)
        seen.picture(slots.fingerprint(made(1)), made(1), "Odd Leaf")
        seen.save()
    png = cv2.imencode(".png", through_browser(inventory_with(made(1))))[1].tobytes()
    debugger_on(tmp_path / "player")  # which shows what the items are
    running = Running(tmp_path, more=["--browser"])
    try:
        rows = []

        def shown(view):
            running.send(b"P", png)
            rows[:] = [text for text in re.findall(r'"text": "([^"]*)"', json.dumps(view, ensure_ascii=False)) if text.startswith(" 13. ")]
            return bool(rows)

        running.send(b"P", png)
        running.wait_for(b"V", shown)
        assert rows == [" 13. unknown"]
    finally:
        end(running.program)


@pytest.mark.parametrize("more, share", [(["--browser"], {"surface": "unknown"}), ([], None)])
def test_no_message_says_the_kind_of_share(tmp_path, more, share):
    """"The game's place", criterion 1. A server that knows it writes `share` into the view itself (docs/displays.md)."""
    running = Running(tmp_path, more=more)
    try:
        running.send(b"B", {"browser": "Google Chrome 159 on Win32", "surface": "window", "ask": 1})  # an unknown key is ignored, as ever
        assert running.wait_for(b"D") == {"ask": 1, "taken": True}
        assert running.wait_for(b"V")["share"] == share
    finally:
        end(running.program)


def test_a_message_too_large_ends_it(tmp_path):
    running = Running(tmp_path)
    try:
        running.program.stdin.write((100 * 1024 * 1024).to_bytes(4, "big") + b"P")
        running.program.stdin.flush()
        assert "not accepted" in running.wait_for(b"E")["problem"]
        assert running.program.wait(10) == 2
    finally:
        end(running.program)


def test_input_that_cannot_be_answered_is_refused_and_it_goes_on(tmp_path):
    running = Running(tmp_path)
    try:
        running.send(b"G", b'{"plugin": "debugger", "id": NaN}')
        assert "NaN" in running.wait_for(b"G")["problem"]
        running.send(b"G", b'{"plugin": "debugger", "id": 1e999}')
        assert "too large" in running.wait_for(b"G")["problem"]
        running.send(b"M", b"[" * 100_000 + b"]" * 100_000)
        assert "nested" in running.wait_for(b"E")["problem"]
        running.send(b"G", {"plugin": "debugger", "id": 1})
        assert running.wait_for(b"G")["id"] == 1
        running.program.stdin.close()
        assert running.program.wait(10) == 0
    finally:
        end(running.program)


# `python -m leafpeek` (leafpeek/__main__.py), with the view written again every 0.2 s instead of every 2
SOONER = """
from leafpeek.cli import limit_threads, main
limit_threads(["host-process"])  # before NumPy is imported, as `main` does
from leafpeek.host import process
process.KEEP_ALIVE = 0.2
raise SystemExit(main())
"""


def test_it_ends_with_2_when_nobody_reads_its_output(tmp_path):
    """Even while its view does not change and its input stays open: the view is written again every KEEP_ALIVE seconds."""
    program = start(tmp_path, program=("-c", SOONER))
    try:
        repeated = []

        def watch():  # until the same view comes twice in a row: it no longer changes
            last = None
            while (one := read_message(program.stdout)) is not None:
                kind, content = one
                if kind == b"V" and content == last:
                    repeated.append(True)
                    return
                last = content if kind == b"V" else last

        # On a thread of its own, waited for with a limit (review round 1, fix 11): a view that never comes again fails the
        # test rather than hold it up; ending the program in `finally` ends the thread's read.
        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()
        waiting.held(watcher, 30, "watcher ended")
        assert repeated, "the same view did not come twice within 30 s"
        program.stdout.close()
        assert program.wait(10) == 2  # while its input is still open
    finally:
        end(program)
    assert (tmp_path / "player/plugin-data/progression_tracker").exists()


def test_a_request_to_stop_ends_it_cleanly(tmp_path):
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    running = Running(tmp_path)
    try:
        def shown(view):
            running.send(b"P", png)
            return buttons(view) == ["Start session"]

        running.send(b"P", png)
        running.wait_for(b"V", shown)
        running.send(b"M", {"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        running.wait_for(b"V", lambda view: buttons(view) == ["Pause", "End", "Not now"])
        running.program.ask_to_stop()
        assert running.program.wait(10) == 130
    finally:
        end(running.program)
    assert (tmp_path / "player/plugin-data/progression_tracker/current.json").exists()


def test_a_request_to_stop_while_a_picture_is_being_handled_still_saves(tmp_path):
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    running = Running(tmp_path)
    try:
        def shown(view):
            running.send(b"P", png)
            return buttons(view) == ["Start session"]

        running.send(b"P", png)
        running.wait_for(b"V", shown)
        running.send(b"M", {"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        running.wait_for(b"V", lambda view: buttons(view) == ["Pause", "End", "Not now"])
        running.send(b"P", png)
        running.program.ask_to_stop()
        assert running.program.wait(15) == 130
    finally:
        end(running.program)
    assert (tmp_path / "player/plugin-data/progression_tracker/current.json").exists()


def test_a_request_to_stop_while_stopping_does_not_cut_it_short(tmp_path):
    """The delays place the request at different moments of a stop already under way (the input closed). Nothing outside the
    program signals each stage of its stopping, so the sweep of real delays stays (a named exception in
    tests/test_no_fixed_sleeps.py): 0.77 s in all."""
    for delay in (0, 0.02, 0.05, 0.1, 0.2, 0.4):
        running = Running(tmp_path / str(delay))
        try:
            running.wait_for(b"V")
            running.program.stdin.close()
            time.sleep(delay)
            running.program.ask_to_stop()
            assert running.program.wait(10) in (0, 130)  # never ended by the request itself
        finally:
            end(running.program)


def test_each_player_s_settings_are_in_their_folder_without_the_local_ones(tmp_path):
    """Criterion 19, and the held start-up lines printed once."""
    settings = tmp_path / "player" / "settings"
    settings.mkdir(parents=True)
    (settings / "core.yaml").write_text("font_set: 5\n", encoding="utf-8")  # complete, so not rewritten at start
    core = lambda: yaml.safe_load((settings / "core.yaml").read_text(encoding="utf-8"))  # noqa: E731
    with open(tmp_path / "errors.txt", "wb") as errors:
        running = Running(tmp_path, errors)
        try:
            view = running.wait_for(b"V")
            assert view["settings"] == {"font_set": "auto"} and core() == {"font_set": 5}  # a value it cannot use is left in the file
            assert {p.name for p in (settings / "plugins").iterdir()} >= {"debugger.yaml", "progression_tracker.yaml"}
            running.send(b"M", {"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
            running.wait_for(b"V", lambda view: view["settings"]["font_set"] == "windows")
            assert core() == {"font_set": "windows"}
            for name in ("screenshots_kept", "data_folder", "record_moments", "debug_pictures", "log_file_kb", "log_files_kept"):
                running.send(b"M", {"type": "setting", "owner": "core", "name": name, "value": 3})
                assert name in running.wait_for(b"E")["problem"]
            assert core() == {"font_set": "windows"}
            running.program.stdin.close()
            assert running.program.wait(10) == 0
        finally:
            end(running.program)
    assert (tmp_path / "errors.txt").read_text(encoding="utf-8").count("font_set must be text, not 5") == 1  # printed when found, and not again when the host started


def test_each_player_s_logs_are_in_their_folder_within_the_sizes_given(tmp_path):
    """Criterion 14: the core's log and the plugins' logs in FOLDER/logs, with --log-file-kb and --log-files-kept."""
    more = tmp_path / "more"
    shutil.copytree(Path(__file__).parent / "plugins" / "loud", more / "loud")
    debugger_on(tmp_path / "player")
    running = Running(tmp_path, more=["--plugins", str(more), "--log-file-kb", "10", "--log-files-kept", "1"])
    try:
        running.wait_for(b"V", lambda view: any(part.get("pieces") == [{"text": "loud and done"}] for p in view["plugins"] for part in p["panel"]), 60)
        running.program.stdin.close()
        assert running.program.wait(10) == 0
    finally:
        end(running.program)
    logs = tmp_path / "player" / "logs"
    assert (logs / "core.log").exists() and "started" in (logs / "core.log").read_text(encoding="utf-8").splitlines()[0]
    assert {p.name for p in (logs / "plugins").iterdir()} == {"debugger.log", "progression_tracker.log", "market_analyzer.log", "party_quester.log", "loud.log", "loud.log.1"}
    assert all(p.stat().st_size <= 10 * 1024 + 1100 for p in [*logs.iterdir(), *(logs / "plugins").iterdir()] if p.is_file())
    assert (logs / "plugins" / "debugger.log").read_text(encoding="utf-8").splitlines()[-1].endswith("LeafPeek: ended (shut down)")
    assert not (tmp_path / "data").exists()  # nothing in the LeafPeek folder of the computer


def test_log_sizes_outside_the_settings_limits_are_refused(tmp_path):
    for flag, value in (("--log-file-kb", "9"), ("--log-files-kept", "21"), ("--log-file-kb", "big")):
        done = subprocess.run([sys.executable, "-m", "leafpeek", "host-process", str(tmp_path / "player"), flag, value], capture_output=True, text=True,
                              env={**os.environ, "LEAFPEEK_DATA": str(tmp_path / "data")}, stdin=subprocess.DEVNULL, timeout=30, encoding="utf-8")
        assert done.returncode == 2 and "must be a whole number from" in done.stderr
    assert not (tmp_path / "player").exists()


class _StillHost:
    """A host whose view never changes, for the process run inside the test."""

    def view(self):
        return {"plugins": []}

    def send(self, content):
        pass


def _pipe_with(*messages):
    """A pipe holding these messages, whose writing end stays open: the input does not close. Both ends, to close after."""
    reading, writing = os.pipe()
    for one in messages:
        os.write(writing, one)
    return os.fdopen(reading, "rb"), writing


class _Collected:
    """An output that keeps what is written. With `views`, `enough` is set once that many views have been written."""

    def __init__(self, views=None):
        self.data, self.views, self.enough = bytearray(), views, threading.Event()

    def write(self, data):
        self.data += bytes(data)
        if self.views is not None and self.data.count(b"V{") >= self.views:
            self.enough.set()
        return len(data)

    def flush(self):
        pass


def test_the_view_is_written_again_when_it_has_not_changed(monkeypatch):
    """The view never changes, so the second view written is the keep-alive; KEEP_ALIVE is lowered so it comes soon."""
    monkeypatch.setattr(host_process, "KEEP_ALIVE", 0.2)
    out, (source, writing) = _Collected(views=2), _pipe_with()
    process = host_process.Process(_StillHost(), PushInput(), out)
    result = []
    thread = threading.Thread(target=lambda: result.append(process.run(source)))
    thread.start()
    try:
        assert out.enough.wait(10), "the same view was not written a second time"
    finally:
        process.stop_asked()
        waiting.held(thread, 10, "thread ended")
        os.close(writing)
        source.close()
    assert result == [130]


def test_a_message_still_being_handled_after_the_wait_is_left_with_a_warning(monkeypatch, caplog):
    monkeypatch.setattr(host_process, "HANDLING_WAIT", 0.5)
    caplog.set_level("WARNING", "leafpeek")
    out, (source, writing) = _Collected(), _pipe_with(message(b"M", b"{}"))
    process = host_process.Process(_StillHost(), PushInput(), out)
    handling, release = threading.Event(), threading.Event()

    def stuck(kind, content):
        handling.set()
        waiting.held(release, 30, "release was set")

    monkeypatch.setattr(process, "handle", stuck)
    result = []
    thread = threading.Thread(target=lambda: result.append(process.run(source)))
    thread.start()
    try:
        assert handling.wait(10)
        started = time.monotonic()
        process.stop_asked()
        waiting.held(thread, 10, "thread ended")
        # Less than the 5 s it waits outside the tests, and far less than the 30 s for which the message is held.
        assert result == [130] and time.monotonic() - started < host_process.HANDLING_WAIT + 4
        assert [r.getMessage() for r in caplog.records] == ["a message was still being handled after 0.5 seconds; stopping anyway"]
    finally:
        release.set()
        os.close(writing)
        source.close()


# Deep nesting is refused before json.loads, whatever the stack of the thread that reads (lp-mac's Mac run of step 4: on macOS a
# thread's stack is 512 KB, and the nested message ended host-process with no answer).

def test_nesting_is_counted_outside_strings_and_refused_only_past_the_limit():
    hosted = host_process
    deepest = b"[" * hosted.DEEPEST + b"]" * hosted.DEEPEST
    assert hosted.parse(deepest) is not None
    assert hosted.parse(b'{"a": "' + b"[" * 1000 + b'\\" {{"}') == {"a": "[" * 1000 + '" {{'}
    with pytest.raises(ValueError, match="nested too deeply"):
        hosted.parse(b"[" + deepest + b"]")
    with pytest.raises(ValueError, match="nested too deeply"):
        hosted.parse(b'{"a":' * 101 + b"1" + b"}" * 101)


def test_a_closed_string_is_left_by_its_quote_even_after_an_escaped_backslash():
    """The string ends at the quote after `\\`, so the brackets after it count."""
    deep = b'["\\\\",' + b"[" * host_process.DEEPEST + b"]" * host_process.DEEPEST + b"]"
    with pytest.raises(ValueError, match="nested too deeply"):
        host_process.parse(deep)
    assert host_process.parse(b'["\\\\", [1]]') == ["\\", [1]]


@pytest.mark.timing
def test_a_long_unclosed_string_of_escaped_quotes_is_checked_in_linear_time():
    """Review round 1, fix 6: the check runs before json.loads on every message, so it may never take long. The fastest of
    five checks after one unmeasured one, so that a busy machine does not fail it."""
    message = b'["' + b'\\"' * 200_000
    with pytest.raises(ValueError):
        host_process.parse(message)
    fastest = float("inf")
    for _ in range(5):
        started = time.perf_counter()
        with pytest.raises(ValueError):
            host_process.parse(message)
        fastest = min(fastest, time.perf_counter() - started)
    assert fastest < 2


def test_a_stop_request_takes_no_lock():
    """Review round 1, fix 5: `stop_asked` runs as a signal handler, possibly while the main thread holds the lock of the Event it
    waits on. Here a thread holds that lock: `stop_asked` must still return."""
    process = host_process.Process(_StillHost(), PushInput(), _Collected())
    with process._ended._cond:
        asking = threading.Thread(target=process.stop_asked, daemon=True)
        asking.start()
        waiting.held(asking, 10, "stop_asked returned while the Event's lock was held")
    assert process.signalled
