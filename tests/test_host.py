"""The host with no display, with an overlay that is connected by lines of text, and the overlay's layout."""

import io
import json
import runpy
import threading
import time
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np
import pytest

import leafpeek
from fakes import FakeClock, FakeGame, fake_platform
from leafpeek.engine.inputs import PushInput
from leafpeek.host.plugins import Drawing, Part
from leafpeek.host.screen import Screen
from leafpeek.overlay import Box, Button, Text
from leafpeek.platform.base import CaptureReason, Size
from leafpeek.tools.overlay import Connected
from test_overlay import Remembering
from test_status_bar import frame_with


def plugin(title, rows, shapes=()):
    return {"name": title, "title": title, "on": True, "problem": "", **Drawing(tuple(shapes), tuple((tuple(Part(*p) for p in row), "#ffffff") for row in rows)).to_json()}


class Display(Screen):
    """A screen with a view of its own, that remembers what it sent."""

    def __init__(self, plugins, file=None, scale=1, status_bar=None, capture=None):
        self.sent = []
        super().__init__(self.sent.append, file, capture)
        self.view = {"picture": None, "scale": scale, "status_bar": status_bar, "notice": "", "plugins": plugins}

    def now(self, notice="", picture=None):
        return self.shapes({**self.view, "picture": picture}, notice)

    def press(self, text):
        next(s for s in self.now() if isinstance(s, Button) and s.text == text).press()


def test_shutting_down_takes_two_clicks(monkeypatch):
    screen, now = Display([]), [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen.press("Shut down")
    now[0] += 5
    assert not screen.shut_down
    screen.press("Shut down")  # the first click was too long ago
    assert not screen.shut_down
    now[0] += 1
    screen.press("Click again to shut down")
    assert screen.shut_down


def test_hide_text_size_and_turning_plugins_off():
    screen = Display([plugin("One", [[("hello",)], [("Go", "go")]], [Box(1, 2, 3, 4)])])

    def places():
        return [(s.x, s.y, s.width) for s in screen.now() if isinstance(s, Button) and s.text != "Go" and not s.drag]

    toolbar = places()
    for text in ["+"] * 30 + ["−"] * 60:
        screen.press(text)
        assert 5 < next(s for s in screen.now() if isinstance(s, Text)).size < 40
    assert places() == toolbar and screen.sent[-1] == {"type": "text_size", "size": 0.6}
    screen.press("Go")
    screen.press("One: on")
    assert screen.sent[-2:] == [{"type": "click", "plugin": "One", "id": "go"}, {"type": "turn", "plugin": "One", "on": False}]
    screen.press("Hide")
    assert [s.text for s in screen.now()] == ["Show"]


@pytest.mark.parametrize("scale", [1, 2])
def test_panels_do_not_cover_one_another_or_the_status_bar_at_any_text_size(scale):
    screen = Display([plugin("One", [[(f"one {i}",)] for i in range(30)]), plugin("Two", [[("Start", "a"), ("End", "b")], *([(f"two {i}",)] for i in range(5))])],
                     scale=scale, status_bar=740 * scale)
    for _ in range(12):
        screen.press("+")
        shown = [s for s in screen.now("a problem") if isinstance(s, Text) or s.text in ("Start", "End")]
        assert len(shown) == 38
        boxes = [(s.x, s.y, s.x + (s.width if isinstance(s, Button) else len(s.text) * s.size * 0.6), s.y + (s.height if isinstance(s, Button) else s.size)) for s in shown]
        assert max(b[3] for b in boxes) < 740 * scale
        assert not [1 for i, a in enumerate(boxes) for b in boxes[:i] if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]


def until(true, seconds=15.0):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end, "it did not happen"
        time.sleep(0.05)


def tracker(host):
    return next(p for p in host.view()["plugins"] if p["name"] == "progression_tracker")


def buttons(shown):
    return [part["button"] for row in shown["panel"] for part in row["parts"] if "button" in part]


def test_a_host_without_an_overlay_or_a_game(tmp_path, monkeypatch):
    """Two players, with pictures that were handed over, as on a server."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    monkeypatch.chdir(tmp_path)
    inputs = [PushInput(), PushInput()]
    one, two = (leafpeek.Host(frames, f"players/{i}") for i, frames in enumerate(inputs))  # a relative folder
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()

    def ready():
        inputs[0].submit(png)
        return "exp" in one.engine.state.snapshot() and buttons(tracker(one)) == buttons(tracker(two)) == ["Start session"]

    try:
        one.start()
        two.start()
        until(ready)
        until(lambda: any("244913 75.53%" == s.get("text") for s in one.view()["plugins"][0]["shapes"]))  # the debugger's
        assert one.view()["picture"] == (1366, 768) and one.view()["status_bar"] and two.view()["picture"] is None
        one.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        until(lambda: buttons(tracker(one)) == ["Pause", "End"])
        assert buttons(tracker(two)) == ["Start session"]
        assert tracker(one)["data"]["status"] == "running" and json.dumps(one.view(), allow_nan=False)
        one.send({"type": "turn", "plugin": "debugger", "on": False})
        until(lambda: not one.view()["plugins"][0]["on"])
        assert one.page("debugger").name == "panel.html" and one.page("debugger").exists()
    finally:
        one.stop()
        two.stop()
    kept = [(tmp_path / f"players/{i}/plugin-data/progression_tracker/current.json").exists() for i in (0, 1)]
    assert kept == [True, False] and {p.name for p in tmp_path.iterdir()} == {"players"}


@pytest.mark.parametrize("message", [None, [], {}, {"type": "click", "plugin": "nobody", "id": "x"}, {"type": "click", "plugin": "debugger"}, {"type": "turn", "plugin": "debugger", "on": 1},
                                     {"type": "text_size", "size": float("nan")}, {"type": "text_size", "size": "big"}, {"type": "text_size", "size": 10 ** 400}, {"type": "click", "plugin": "debugger", "id": "x" * 10_000}, {"type": "turn", "plugin": ["debugger"], "on": True}])
def test_what_a_display_cannot_send_is_refused(tmp_path, message):
    with pytest.raises(ValueError):
        leafpeek.Host(PushInput(), tmp_path).send(message)


def test_an_overlay_that_is_connected_only_by_lines(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    host, canvas, out = leafpeek.Host(PushInput(), tmp_path), Remembering(), io.StringIO()
    host.start()
    try:
        until(lambda: buttons(tracker(host)))
        line = json.dumps({**host.view(), "picture": [2732, 1536]})
        connected = Connected([line], out, replace(fake_platform(FakeGame()), overlay=lambda: canvas))
        connected.read()
        connected.overlay.step(0)
        window, shapes = canvas.shown
        assert window.drawing == Size(2732, 1536)  # the shapes are placed in the host's picture
        next(s for s in shapes if isinstance(s, Button) and s.text == "Start session").press()
        host.send(json.loads(out.getvalue()))
        until(lambda: buttons(tracker(host)) == ["Pause", "End"])
    finally:
        host.stop()


def test_pictures_that_are_handed_over():
    clock = FakeClock()
    frames, stopped = PushInput(clock), threading.Event()
    for i in range(20):
        clock.now += 1
        frames.submit(np.full((10, 20, 3), i, np.uint8))
    seen = [frames.next(stopped) for _ in range(4)]
    assert [int(s.pixels[0, 0, 0]) for s in seen] == list(range(16, 20)) and seen[-1].time == clock.now  # the oldest were dropped
    clock.now += 4
    assert frames.next(stopped).reason is CaptureReason.STREAM_LOST
    jpeg = cv2.imencode(".jpg", np.zeros((10, 20, 3), np.uint8))[1].tobytes()
    huge = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + (5000).to_bytes(4, "big") * 2
    for wrong in (jpeg, b"", huge, b"\x89PNG\r\n\x1a\n", np.zeros((10, 20), np.uint8)):
        with pytest.raises(ValueError):
            frames.submit(wrong)
    stopped.set()
    assert frames.next(stopped) is None


def test_buttons_do_not_move_when_a_panel_beside_them_or_a_notice_changes():
    screen, places = Display([]), set()
    for rows, notice in (([[("a long line of text",)]], ""), ([[("short",)]], "saving a recording")):
        screen.view["plugins"] = [plugin("One", rows), plugin("Two", [[("Start", "a")]])]
        places.add(next((s.x, s.y) for s in screen.now(notice) if s.text == "Start"))
    assert len(places) == 1


def find(screen, text, picture=(1366, 768)):
    return next(s for s in screen.now(picture=picture) if not isinstance(s, Box) and s.text == text)


def handle(screen, number, picture=(1366, 768)):
    return [s for s in screen.now(picture=picture) if isinstance(s, Button) and s.drag][number]


def test_each_group_is_dragged_by_its_handle_and_stays_there(tmp_path):
    one = plugin("One", [[("Go", "go")], [("hello",)]], [Box(1, 2, 3, 4)])
    screen = Display([one], tmp_path / "overlay.json")
    before = {text: (find(screen, text).x, find(screen, text).y) for text in ("Hide", "Go", "hello")}
    held = handle(screen, 1)
    assert held.x + held.width <= before["Go"][0] and held.y == before["Go"][1]
    for far, done in ((10, False), (60, False), (100, False), (100, True)):  # always from where it was pressed
        held.dragged(far, far / 2, done)
    after = {text: (find(screen, text).x, find(screen, text).y) for text in before}
    assert after == {"Hide": before["Hide"], **{t: (before[t][0] + 100, before[t][1] + 50) for t in ("Go", "hello")}}
    handle(screen, 0).dragged(-200, 300, True)
    assert (find(screen, "Hide").x, find(screen, "Hide").y) == (before["Hide"][0] - 200, before["Hide"][1] + 300) and (find(screen, "Go").x, find(screen, "Go").y) == after["Go"]
    again = Display([one], tmp_path / "overlay.json")
    assert again.now(picture=(1366, 768))[1].x == find(screen, "Hide").x and find(again, "Go").x == after["Go"][0]
    assert Box(1, 2, 3, 4) in screen.now()


def test_nothing_can_be_dragged_out_of_reach():
    screen = Display([plugin("One", [[("Go", "go")], *([(f"line {i}",)] for i in range(30))])])
    for dx, dy in ((9000, 9000), (-9000, -9000)):
        for number in (0, 1):
            handle(screen, number).dragged(dx, dy, True)
        for picture in ((1366, 768), (800, 600)):  # also after the window became smaller
            for s in screen.now(picture=picture):
                assert s.x >= 0 and s.y >= 0 and s.y + (s.height if isinstance(s, Button) else s.size) <= picture[1]
            assert all(s.x + s.width <= picture[0] for s in screen.now(picture=picture) if isinstance(s, Button))


def test_the_text_size_is_remembered_and_the_places_for_each_size_of_the_picture(tmp_path):
    one, small, large = plugin("One", [[("Go", "go")]]), (1366, 768), (2560, 1440)
    screen = Display([one], tmp_path / "overlay.json")
    usual = find(screen, "Go", small).x
    screen.press("+")
    size = screen.text_size
    handle(screen, 1, small).dragged(100, 50, True)
    moved = find(screen, "Go", small).x
    assert moved == pytest.approx(usual + 100) and find(screen, "Go", large).x == pytest.approx(usual)
    handle(screen, 1, large).dragged(300, 50, True)
    again = Display([one], tmp_path / "overlay.json")
    assert again.text_size == size > 1 and again.sent == [{"type": "text_size", "size": size}]
    assert find(again, "Go", small).x == pytest.approx(moved) and find(again, "Go", large).x == pytest.approx(usual + 300)


def test_a_panel_that_grows_does_not_move_another_ones_buttons():
    places = set()
    for rows in (0, 5, 40, 90):
        screen = Display([plugin("Long", [[("x" * 40,)]] * rows), plugin("Buttons", [[("Go", "go")]])], status_bar=700)
        places.add((find(screen, "Go").x, find(screen, "Go").y))
    assert len(places) == 1


def test_nothing_is_moved_before_the_first_picture(tmp_path):
    screen = Display([plugin("One", [[("Go", "go")]])], tmp_path / "overlay.json")
    before = find(screen, "Go", None).x
    handle(screen, 1, None).dragged(100, 50, True)
    assert find(screen, "Go", None).x == find(screen, "Go").x == before


@pytest.mark.parametrize("text", ["", "[]", '{"One": 5}', '{"text_size": 1, "places": {"1366x768": {"One": ["a", 1]}}}', '{"text_size": NaN, "places": {}}', '{"text_size": "big", "places": {}}'])
def test_a_damaged_file_of_places_is_ignored(tmp_path, text):
    (tmp_path / "overlay.json").write_text(text)
    assert find(Display([plugin("One", [[("hello",)]])], tmp_path / "overlay.json"), "hello")


def test_a_plugin_can_bring_its_own_page(tmp_path):
    (tmp_path / "more/charts/web").mkdir(parents=True)
    (tmp_path / "more/charts/plugin.yaml").write_text("title: Charts\ncommand: [python, main.py]")
    (tmp_path / "more/charts/web/index.html").write_text("hello")
    host = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"])
    assert host.page("charts").read_text() == "hello" and "postMessage" in host.page("debugger").read_text()


def test_a_picture_that_was_unpacked_too_late_is_dropped(monkeypatch):
    frames, unpack, slow = PushInput(), cv2.imdecode, threading.Event()
    old, new = (cv2.imencode(".png", np.full((10, 20 + i, 3), i, np.uint8))[1].tobytes() for i in (1, 2))
    started = threading.Event()

    def imdecode(data, how):
        if bytes(data) == old:
            started.set()
            slow.wait(5)
        return unpack(data, how)

    monkeypatch.setattr(cv2, "imdecode", imdecode)
    late = threading.Thread(target=frames.submit, args=(old,))
    late.start()
    started.wait(5)
    frames.submit(new)
    slow.set()
    late.join()
    assert frames.next(threading.Event()).pixels[0, 0, 0] == 2 and frames._waiting.empty()


def test_a_flood_of_clicks_does_not_keep_a_plugin_from_saving(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path)
    host.start()
    try:
        until(lambda: buttons(tracker(host)))
        host.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        until(lambda: buttons(tracker(host)) == ["Pause", "End"])
        for _ in range(3000):
            host.send({"type": "click", "plugin": "progression_tracker", "id": "nothing"})
    finally:
        before = time.monotonic()
        host.stop()
    assert time.monotonic() - before < 2 and (tmp_path / "plugin-data/progression_tracker/current.json").exists()


def test_the_example_web_page(tmp_path):
    serve = runpy.run_path(str(Path(__file__).parent.parent / "examples/web_page.py"))["serve"]
    host = leafpeek.Host(PushInput(), tmp_path)
    host.start()
    server = serve(host, 0)
    own = f"http://127.0.0.1:{server.server_port}"

    def ask(path, data=None, **headers):
        try:
            with urllib.request.urlopen(urllib.request.Request(own + path, data, headers)) as answer:
                return answer.status, answer.read()
        except urllib.error.HTTPError as error:
            return error.code, b""

    click = json.dumps({"type": "click", "plugin": "progression_tracker", "id": "Start session"}).encode()
    try:
        until(lambda: buttons(tracker(host)))
        assert b"iframe" in ask("/")[1] and b"postMessage" in ask("/plugins/progression_tracker")[1] and json.loads(ask("/view")[1]) == json.loads(json.dumps(host.view()))
        assert [ask(p)[0] for p in ("/plugins/nobody", "/plugins/../../plugin.yaml", "/x")] == [404] * 3
        assert ask("/send", click)[0] == ask("/send", click, Origin="http://elsewhere.example")[0] == ask("/view", Host="elsewhere.example")[0] == 403
        assert ask("/send", b"[1", Origin=own)[0] == 400 and buttons(tracker(host)) == ["Start session"]
        assert ask("/send", click, Origin=own)[0] == 204
        until(lambda: buttons(tracker(host)) == ["Pause", "End"])
    finally:
        server.shutdown()
        server.server_close()
        host.stop()


def test_the_capture_button_comes_before_shut_down_and_only_when_pictures_are_at_hand():
    asked = []
    screen = Display([plugin("One", [])])
    assert "Capture" not in [s.text for s in screen.now() if isinstance(s, Button)]
    screen = Display([plugin("One", [])], capture=lambda: asked.append(1))
    texts = [s.text for s in screen.now() if isinstance(s, Button) and not s.drag]
    assert texts[-6:] == ["One: on", "Capture", "▾", "0 s", "▴", "Shut down"]
    screen.press("Capture")
    assert asked == [1]


def test_a_delayed_capture_counts_down_on_the_overlay_and_can_be_cancelled(monkeypatch, tmp_path):
    asked, now = [], [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen = Display([plugin("One", [])], file=tmp_path / "overlay.json", capture=lambda: asked.append(now[0]))
    screen.press("▾")  # never below 0
    for _ in range(3):
        screen.press("▴")
    texts = lambda: [s.text for s in screen.now() if isinstance(s, (Button, Text))]
    assert "3 s" in texts()
    screen.press("Capture")
    assert asked == [] and "Capture in 3" in texts() and "Cancel capture" in texts()
    now[0] += 1.5
    assert "Capture in 2" in texts() and asked == []
    now[0] += 1.6
    screen.now()  # the overlay draws often; the capture is taken on the first drawing after the delay
    assert asked == [103.1] and "Capture" in texts() and not any(t.startswith("Capture in") for t in texts())
    screen.press("Capture")
    screen.press("Cancel capture")
    now[0] += 10
    assert asked == [103.1] and "Capture" in texts()
    assert Display([], file=tmp_path / "overlay.json", capture=lambda: None).delay == 3  # remembered
    screen.press("3 s")
    assert screen.delay == 0
