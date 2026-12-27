"""The host with no display, with an overlay that is connected by lines of text, and the overlay's layout."""

from __future__ import annotations

import io
import json
import logging
import os
import runpy
import threading
import time
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import pytest

import login_screens
import waiting
import leafpeek
from leafpeek import look
from fakes import FakeClock, FakeGame, fake_platform
from test_web_page import refused_before_the_body, view_made_for
from unopenable import close_folder
from written_paths import names
from leafpeek.engine.inputs import Observation, PushInput
from leafpeek.engine.loop import FAILING, Looked, StateView
from leafpeek.engine.state import Accepted
from leafpeek.extend import Reading
from leafpeek.desktop import Target
from leafpeek.host import web_page
from leafpeek.host.plugins import Drawing
from leafpeek.plugin import shape_message
from leafpeek.host.screen import Screen
from leafpeek.host.targets import ISSUES, Targets
from leafpeek.overlay import Box, Button, Dialog, RoundedBox, Text
from leafpeek.engine.reading_status import WAITING
from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size
from leafpeek.tools.overlay import Connected
from test_overlay import Remembering
from test_before_play import book
from test_status_bar import frame_with


DRAWN_BOX = Box(1, 2, 3, 4, look.tone("good").colour.hex, 1)  # a plugin's Box(1, 2, 3, 4): today's green is the good tone, 1 u thick


def plugin(title, rows, shapes=()):
    """A plugin's part of the view, made by the host from a plugin's message of today's rows (white, so neutral) and shapes."""
    message = {"shapes": [shape_message(s) for s in shapes],
               "panel": [{"colour": "#ffffff", "parts": [{"text": p[0]} if len(p) == 1 else {"button": p[0], "id": p[1]} for p in row]} for row in rows]}
    return {"name": title, "title": title, "on": True, "problem": "", **Drawing.of(message).to_json()}


class Here(Targets):
    """Targets for a core in the same program, with made-up paths: nothing is opened, since the tests' opener only records."""

    local = True

    def _where(self, what, owner):
        return Target("folder", f"/made/up/{what}/{owner}")


class Display(Screen):
    """A screen with a view of its own, that remembers what it sent and what it asked to open. `chosen` holds what its player chose before:
    `text_size`, `delay`, `shown` and `groups`, as `OverlaySettings` keeps them. It is local unless given other `targets`."""

    def __init__(self, plugins, file=None, scale=1, status_bar=None, capture=None, chosen=None, targets=None, clock=None):
        self.sent, self.opened = [], []
        super().__init__(self.sent.append, file, capture, targets=targets or Here(), opener=lambda target, report: self.opened.append(target),
                         clock=clock or time.monotonic)
        for name, value in (chosen or {}).items():
            setattr(self._own, name, value)
        self.view = {"picture": None, "scale": scale, "status_bar": status_bar, "notice": "", "plugins": plugins, "settings": {}, "earlier": {}}

    def now(self, notice="", picture=None):
        return self.shapes({**self.view, "picture": picture}, notice)

    def press(self, text, picture=None):
        """A button of the overlay, or of the settings window, which is opened first if the button is not found without it."""
        found = [s for s in flat(self.now(picture=picture)) if isinstance(s, Button) and s.text == text]
        if not found and not self.window():
            self.press("Settings", picture)
            found = [s for s in flat(self.now(picture=picture)) if isinstance(s, Button) and s.text == text]
        found[0].press()

    def window(self, picture=None):
        return next((s for s in self.now(picture=picture) if isinstance(s, Dialog)), None)


def flat(shapes):
    """The shapes, with the settings window's own in place of the window."""
    return [inner for s in shapes for inner in (s.contents if isinstance(s, Dialog) else (s,))]


def deep(shapes):
    """The shapes, the settings window's and each button's drawing too."""
    found = []
    for shape in flat(shapes):
        found.append(shape)
        if isinstance(shape, Button):
            found.extend(shape.drawn)
    return found


class Measuring(Remembering):
    """A canvas that measures, as the real ones do: every letter 0.6 of the size."""

    def measure(self, text, size, face, weight, scale):
        return len(text) * 0.6 * size


def test_the_overlay_reads_a_view_it_does_not_fully_know():
    """UI parts criterion 7, since the new overlay layout: an old row, a stat drawn, one "Needs a newer LeafPeek" line (an unknown
    type), a row with an unknown key still drawn, no shape for an unknown kind, and a bad row in the shared look's bad colour with
    its mark."""
    view = {"name": "new", "title": "New", "on": True, "problem": "", "shapes": [
        {"shape": "outline", "x": 1, "y": 2, "width": 3, "height": 4, "tone": "good"}, {"shape": "hexagon", "x": 1}], "panel": [
        {"type": "row", "pieces": [{"text": "today's row"}], "mono": True, "mark": "none", "tone": "neutral"},
        {"type": "stat", "label": "Kills", "value": {"number": 12}},
        {"type": "sparkle", "text": "a part from a later LeafPeek"},
        {"type": "row", "pieces": [{"text": "a key unknown"}], "mono": True, "mark": "none", "tone": "neutral", "glow": 3},
        {"type": "row", "pieces": [{"text": "bad"}], "mono": True, "mark": "up", "tone": "bad"}]}
    shown = flat(Display([view]).now())
    texts = [s for s in shown if isinstance(s, Text)]
    words = [t.text for t in texts]
    assert words.count("Needs a newer LeafPeek") == 1 and "today's row" in words and "a key unknown" in words
    assert "Kills" in words and "12" in words
    newer = next(t for t in texts if t.text == "Needs a newer LeafPeek")
    assert "?" in words and next(t for t in texts if t.text == "?").colour == look.tone("unknown").colour.hex
    bad = next(t for t in texts if t.text == "bad")
    assert bad.colour == look.tone("bad").colour.hex and "▲" in words and newer
    assert [s for s in shown if isinstance(s, Box) and (s.x, s.y, s.width, s.height) == (1, 2, 3, 4)] == [DRAWN_BOX]


def test_shutting_down_takes_two_clicks(monkeypatch):
    """Settings window criterion 12, the screen's half: the button is in the window now."""
    screen, now = Display([]), [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen.press("Shut down")
    now[0] += 5
    assert not screen.shut_down
    screen.press("Shut down")  # the first click was too long ago
    assert not screen.shut_down
    now[0] += 1
    screen.press("Click again to shut down")
    assert screen.shut_down and screen.sent == []


def test_the_text_size_is_changed_in_the_window_whose_buttons_stay_under_the_mouse():
    """The window stays where it opened while the dock grows with the text size (the new overlay layout)."""
    screen = Display([plugin("One", [[("hello",)], [("Go", "go")]], [Box(1, 2, 3, 4)])])
    screen.press("Settings")

    def places():
        return [(s.x, s.y, s.width) for s in screen.window().contents if isinstance(s, Button)]

    window = places()
    for text in ["+"] * 30 + ["−"] * 60:
        screen.press(text)
        assert 5 < next(s for s in screen.now() if isinstance(s, Text)).size < 40
    assert places() == window and screen.sent[-1] == {"type": "text_size", "size": 0.6}
    screen.press("Go")
    screen.press("Stop")
    assert screen.sent[-2:] == [{"type": "click", "plugin": "One", "id": "go"}, {"type": "setting", "owner": "One", "name": "started", "value": False}]
    screen.press("Hide")
    assert [s.text for s in screen.now() if isinstance(s, Button)] == ["", "Show"]  # the mark, which drags the dock, and Show


def items(shapes):
    """The rectangles of what LeafPeek places: the dock, the cards and the notices (their glass surfaces)."""
    glass = look.colour("glass").hex
    return [(s.x, s.y, s.x + s.width, s.y + s.height) for s in shapes if isinstance(s, RoundedBox) and s.fill == glass]


@pytest.mark.parametrize("scale", [1, 2])
def test_cards_do_not_cover_one_another_or_the_status_bar_at_any_text_size(scale):
    screen = Display([plugin("One", [[(f"one {i}",)] for i in range(30)]), plugin("Two", [[("Start", "a"), ("End", "b")], *([(f"two {i}",)] for i in range(5))])],
                     scale=scale, status_bar=740 * scale)
    for _ in range(12):
        screen.press("+")
        screen.press("✕")  # the window closed again, so that only the dock, cards and notices are looked at
        shapes = screen.now("a problem", picture=(1366 * scale, 768 * scale))
        boxes = items(shapes)
        assert len(boxes) == 4 and any(getattr(s, "text", "") == "Start" for s in shapes)
        assert max(b[3] for b in boxes) <= (740 - 24) * scale
        assert not [1 for i, a in enumerate(boxes) for b in boxes[:i] if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]]


def until(true, seconds=15.0):
    waiting.until(true, seconds, "the host's view, or a file it writes, reached the state waited for (it signals no event a test"
                  " could wait on instead)")


def tracker(host):
    return next(p for p in host.view()["plugins"] if p["name"] == "progression_tracker")


def buttons(shown):
    return [piece["button"] for part in shown["panel"] if part["type"] == "row" for piece in part["pieces"] if "button" in piece]


def test_a_host_without_an_overlay_or_a_game(tmp_path, monkeypatch):
    """Two players, with pictures that were handed over, as on a server."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    monkeypatch.chdir(tmp_path)
    inputs = [PushInput(), PushInput()]
    one, two = (leafpeek.Host(frames, f"players/{i}") for i, frames in enumerate(inputs))  # a relative folder
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    one.send({"type": "turn", "plugin": "debugger", "on": True})

    def ready():
        inputs[0].submit(png)
        return "exp" in one.engine.state.snapshot() and buttons(tracker(one)) == buttons(tracker(two)) == ["Start session"] \
            and any("244913 75.53%" == s.get("text") for s in one.view()["plugins"][0]["shapes"])  # the debugger's

    try:
        one.start()
        two.start()
        until(ready)  # all of it while pictures come: 3 seconds without one count as the game lost
        assert one.view()["picture"] == (1366, 768) and one.view()["status_bar"] and two.view()["picture"] is None
        one.send({"type": "click", "plugin": "progression_tracker", "id": "Start session"})
        until(lambda: buttons(tracker(one)) == ["Pause", "End", "Not now"])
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
                                     {"type": "text_size", "size": float("nan")}, {"type": "text_size", "size": "big"}, {"type": "text_size"}, {"type": "text_size", "size": 10 ** 400}, {"type": "click", "plugin": "debugger", "id": "x" * 10_000}, {"type": "turn", "plugin": ["debugger"], "on": True},
                                     {"type": "setting", "owner": "core", "name": "font_set", "value": 9}, {"type": "setting", "owner": "core", "name": "font_set"},
                                     {"type": "setting", "owner": "core", "name": "text_size", "value": 1}, {"type": "setting", "owner": "debugger", "name": "shown", "value": False},
                                     {"type": "setting", "owner": ["core"], "name": "font_set", "value": "auto"}, {"type": "setting", "owner": "debugger", "name": "started", "value": "yes"},
                                     {"type": "setting", "owner": "core", "name": "data_folder", "value": "/tmp"}])
def test_what_a_display_cannot_send_is_refused(tmp_path, message):
    with pytest.raises(ValueError):
        leafpeek.Host(PushInput(), tmp_path).send(message)


def test_an_overlay_that_is_connected_only_by_lines(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    host, canvas, out = leafpeek.Host(PushInput(), tmp_path), Measuring(), io.StringIO()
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
        size, click = map(json.loads, out.getvalue().splitlines())
        assert size == {"type": "text_size", "size": 1.0}  # said at the first view
        host.send(click)
        until(lambda: buttons(tracker(host)) == ["Pause", "End", "Not now"])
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
        places.add(next((s.x, s.y) for s in screen.now(notice) if getattr(s, "text", "") == "Start"))
    assert len(places) == 1


def find(screen, text, picture=(1366, 768)):
    return next(s for s in flat(screen.now(picture=picture)) if getattr(s, "text", None) == text)


def handle(screen, number, picture=(1366, 768)):
    """What drags: 0 is the dock's mark (a button with no text), 1 onwards the cards' title bars."""
    dragging = [s for s in screen.now(picture=picture) if isinstance(s, Button) and s.drag]
    return ([s for s in dragging if not s.text] + [s for s in dragging if s.text])[number]


def shown(screen, part):
    """Whether some text of the first drawing contains `part`."""
    return any(part in (getattr(s, "text", None) or "") for s in flat(screen.now(picture=(1366, 768))))


def test_the_dock_and_each_card_are_dragged_and_stay_there(tmp_path):
    """The dock by its mark, a card by its title bar (the new overlay layout)."""
    one = plugin("One", [[("Go", "go")], [("hello",)]], [Box(1, 2, 3, 4)])
    screen = Display([one], tmp_path / "overlay.json")
    before = {text: (find(screen, text).x, find(screen, text).y) for text in ("Hide", "Go", "hello")}
    held = handle(screen, 1)
    assert held.text == "One" and held.y + held.height <= before["Go"][1]
    for far, done in ((10, False), (60, False), (100, False), (100, True)):  # always from where it was pressed
        held.dragged(far, far / 2, done)
    after = {text: (find(screen, text).x, find(screen, text).y) for text in before}
    assert after["Hide"] == before["Hide"]
    assert all(after[t] == pytest.approx((before[t][0] + 100, before[t][1] + 50)) for t in ("Go", "hello"))
    handle(screen, 0).dragged(200, 300, True)
    assert (find(screen, "Hide").x, find(screen, "Hide").y) == pytest.approx((before["Hide"][0] + 200, before["Hide"][1] + 300))
    assert (find(screen, "Go").x, find(screen, "Go").y) == after["Go"]
    again = Display([one], tmp_path / "overlay.json")
    assert find(again, "Hide").x == pytest.approx(find(screen, "Hide").x) and find(again, "Go").x == pytest.approx(after["Go"][0])
    assert DRAWN_BOX in screen.now()


def _bottom(shape):
    return shape.y + (shape.height if hasattr(shape, "height") else shape.line or shape.size)


def test_nothing_can_be_dragged_out_of_reach():
    screen = Display([plugin("One", [[("Go", "go")], *([(f"line {i}",)] for i in range(30))])])
    for dx, dy in ((9000, 9000), (-9000, -9000)):
        for number in (0, 1):
            handle(screen, number).dragged(dx, dy, True)
        for picture in ((1366, 768), (800, 600)):  # also after the window became smaller
            for s in screen.now(picture=picture):
                if isinstance(s, (Button, RoundedBox, Text)):
                    assert s.x >= 0 and s.y >= 0 and _bottom(s) <= picture[1] + 1e-9, s
            assert all(s.x + s.width <= picture[0] for s in screen.now(picture=picture) if isinstance(s, Button))


def test_the_places_are_remembered_for_each_size_of_the_picture_with_the_text_size_and_delay_beside_them(tmp_path):
    one, small, large = plugin("One", [[("Go", "go")]]), (1366, 768), (2560, 1440)
    screen = Display([one], tmp_path / "overlay.json", capture=lambda: None)
    screen.press("+")
    screen.press("▴")
    size = screen.text_size
    usual = find(screen, "Go", small).x  # at this text size: a card's padding grows with it
    handle(screen, 1, small).dragged(100, 50, True)
    moved = find(screen, "Go", small).x
    assert moved == pytest.approx(usual + 100) and find(screen, "Go", large).x == pytest.approx(usual)
    handle(screen, 1, large).dragged(300, 50, True)
    saved = json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))
    assert set(saved) == {"places", "folded", "settings"} and saved["settings"] == {"text_size": size, "capture_delay": 1}
    again = Display([one], tmp_path / "overlay.json")
    assert again.text_size == size and again.delay == 1 and find(again, "Go", small).x == moved
    assert handle(again, 1, small).x == pytest.approx(handle(screen, 1, small).x) and handle(again, 1, large).x == pytest.approx(8 + 300)


def test_a_size_of_the_picture_is_kept_only_once_something_was_dragged_at_it():
    """A shared window that is being resized gives a new size with nearly every picture."""
    screen = Display([plugin("One", [[("Go", "go")]])])
    for width in range(1000, 1050):
        screen.now(picture=(width, 768))
    handle(screen, 1, (1000, 768)).dragged(0, 0, True)  # a click alone moves nothing
    assert screen._own.places == {}
    held = handle(screen, 1, (1366, 768))
    held.dragged(50, 20, False)
    screen.now(picture=(1366, 768))  # drawn while it is held, as on the game
    held.dragged(100, 50, True)
    screen.now(picture=(1049, 768))
    assert set(screen._own.places) == {"1366x768"} and handle(screen, 1, (1366, 768)).x == pytest.approx(held.x + 100)


def test_a_card_that_grows_past_its_cap_does_not_move_the_next_one_s_buttons():
    """A long card shows at most 14 lines, so the card below it stays where it is however much more the first one holds."""
    places = set()
    for rows in (40, 90):
        screen = Display([plugin("Long", [[("x" * 40,)]] * rows), plugin("Buttons", [[("Go", "go")]])], status_bar=700)
        places.add((find(screen, "Go").x, find(screen, "Go").y))
    assert len(places) == 1


def test_nothing_is_moved_before_the_first_picture(tmp_path):
    screen = Display([plugin("One", [[("Go", "go")]])], tmp_path / "overlay.json")
    before = find(screen, "Go", None).x
    handle(screen, 1, None).dragged(100, 50, True)
    assert find(screen, "Go", None).x == find(screen, "Go").x == before


@pytest.mark.parametrize("text, damaged", [("", True), ("[]", True), ('{"One": 5}', True),
                                           ('{"text_size": 1, "places": {"1366x768": {"One": ["a", 1]}}}', True),
                                           ('{"text_size": NaN, "places": {}}', False), ('{"text_size": "big", "places": {}}', False),
                                           ('{"places": {"1366x768": {"One": [1' + "0" * 400 + ', 1]}}}', True),  # too large for a float
                                           ('{"places": ' + "[" * 200_000 + "]" * 200_000 + "}", True)],  # nested too deep for Python's JSON reader
                         ids=["empty", "list", "no places", "a place of text", "not a number", "size of text", "huge place", "too deep"])
def test_a_damaged_file_of_places_is_set_aside_and_a_new_one_begun(tmp_path, caplog, text, damaged):
    """Criteria 1 and 5."""
    (tmp_path / "overlay.json").write_text(text, encoding="utf-8")
    screen = Display([plugin("One", [[("hello",)]])], tmp_path / "overlay.json")
    assert find(screen, "hello")
    if not damaged:  # readable places, whatever the text size: never moved
        assert not list(tmp_path.glob("*-damaged*")) and not shown(screen, "could not")
        return
    assert (tmp_path / "overlay-damaged.json").read_text(encoding="utf-8") == text
    assert shown(screen, "overlay-damaged.json") and "kept as overlay-damaged.json" in caplog.text
    handle(screen, 1).dragged(100, 50, True)
    assert "1366x768" in json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))["places"]
    assert (tmp_path / "overlay-damaged.json").read_text(encoding="utf-8") == text


def test_a_second_damaged_file_of_places_does_not_replace_the_first(tmp_path):
    """Criterion 2."""
    (tmp_path / "overlay-damaged.json").write_text("first", encoding="utf-8")
    (tmp_path / "overlay.json").write_text("second", encoding="utf-8")
    Display([plugin("One", [])], tmp_path / "overlay.json")
    assert (tmp_path / "overlay-damaged.json").read_text(encoding="utf-8") == "first" and (tmp_path / "overlay-damaged-2.json").read_text(encoding="utf-8") == "second"


def test_a_file_of_places_that_cannot_be_opened_is_not_written_over(tmp_path, caplog):
    """Criteria 3 and 5. Write-only, so that the old code's read fails and its write succeeds."""
    kept = tmp_path / "overlay.json"
    kept.write_text(json.dumps({"text_size": 1, "capture_delay": 0, "places": {"1366x768": {"One": [5, 5]}}}), encoding="utf-8")
    before = kept.read_bytes()
    kept.chmod(0o200)
    try:
        try:
            kept.read_bytes()
        except PermissionError:
            pass
        else:
            pytest.skip("this user can read a file with no read permission (root), so the error cannot be made")
        screen = Display([plugin("One", [[("Go", "go")]])], kept)
        assert shown(screen, "could not be opened") and "could not be opened" in caplog.text
        handle(screen, 1).dragged(100, 50, True)
        screen.press("+")
    finally:
        kept.chmod(0o600)
    assert kept.read_bytes() == before and not list(tmp_path.glob("*-damaged*"))


def test_a_damaged_file_of_places_that_cannot_be_moved_aside_is_not_written_over(tmp_path, caplog, monkeypatch):
    """Criteria 4 and 5."""
    def refuse(path):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr("leafpeek.host.overlay_settings.set_aside", refuse)
    (tmp_path / "overlay.json").write_text("not json", encoding="utf-8")
    screen = Display([plugin("One", [[("Go", "go")]])], tmp_path / "overlay.json")
    assert shown(screen, "could not be read or moved aside") and "could not be read or moved aside" in caplog.text
    handle(screen, 1).dragged(100, 50, True)
    assert (tmp_path / "overlay.json").read_text(encoding="utf-8") == "not json"


def test_a_plugin_can_bring_its_own_page(tmp_path):
    (tmp_path / "more/charts/web").mkdir(parents=True)
    (tmp_path / "more/charts/plugin.yaml").write_text("title: Charts\ncommand: [python, main.py]", encoding="utf-8")
    (tmp_path / "more/charts/web/index.html").write_text("hello", encoding="utf-8")
    host = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"])
    assert host.page("charts").read_text(encoding="utf-8") == "hello" and "postMessage" in host.page("debugger").read_text(encoding="utf-8")


def test_a_picture_that_was_unpacked_too_late_is_dropped(monkeypatch):
    frames, unpack, slow = PushInput(), cv2.imdecode, threading.Event()
    old, new = (cv2.imencode(".png", np.full((10, 20 + i, 3), i, np.uint8))[1].tobytes() for i in (1, 2))
    started = threading.Event()

    def imdecode(data, how):
        if bytes(data) == old:
            started.set()
            waiting.held(slow, 30, "slow was set")
        return unpack(data, how)

    monkeypatch.setattr(cv2, "imdecode", imdecode)
    late = threading.Thread(target=frames.submit, args=(old,))
    late.start()
    assert started.wait(10), "started was not set in time"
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
        until(lambda: buttons(tracker(host)) == ["Pause", "End", "Not now"])
        for _ in range(3000):
            host.send({"type": "click", "plugin": "progression_tracker", "id": "nothing"})
    finally:
        before = time.monotonic()
        host.stop()
    from leafpeek.host import host as hosting
    # It did not wait out STOP_WAIT working through the clicks before the plugins saved.
    assert time.monotonic() - before < hosting.STOP_WAIT / 2 and (tmp_path / "plugin-data/progression_tracker/current.json").exists()


def test_the_example_web_page(tmp_path, monkeypatch):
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
        assert ask("/")[1] == (Path(web_page.__file__).with_name("web") / "app" / "index.html").read_bytes()
        assert ask("/plugins/progression_tracker")[0] == 404
        (status, body), view = view_made_for(host, monkeypatch, lambda: ask("/view"))
        assert status == 200 and json.loads(body) == view and view["plugins"]
        assert [ask(p)[0] for p in ("/plugins/nobody", "/plugins/../../plugin.yaml", "/x")] == [404] * 3
        page = f"127.0.0.1:{server.server_port}"  # the refused posts send no body: it would race the server's close
        assert refused_before_the_body(page, "/send", page, None, len(click)) \
            == refused_before_the_body(page, "/send", page, "http://elsewhere.example", len(click)) \
            == ask("/view", Host="elsewhere.example")[0] == 403
        assert ask("/send", b"[1", Origin=own)[0] == 400 and buttons(tracker(host)) == ["Start session"]
        assert ask("/send", click, Origin=own)[0] == 204
        until(lambda: buttons(tracker(host)) == ["Pause", "End", "Not now"])
    finally:
        server.shutdown()
        server.server_close()
        host.stop()


def test_capture_and_its_delay_are_in_the_window_only_where_pictures_are_at_hand():
    """Settings window criterion 10: with a delay of 0 the picture is taken at once, and the window stays open."""
    asked = []
    screen = Display([plugin("One", [])])
    screen.press("Settings")
    assert not {"Capture", "View screenshots"} & {s.text for s in flat(screen.now()) if isinstance(s, Button)}
    screen = Display([plugin("One", [])], capture=lambda: asked.append(1))
    screen.press("Settings")
    texts = [s.text for s in screen.window().contents if isinstance(s, Button)]
    assert texts[texts.index("Capture"):texts.index("Capture") + 5] == ["Capture", "▾", "0 s", "▴", "View screenshots"]
    screen.press("Capture")
    assert asked == [1] and screen.window()


def test_a_delayed_capture_closes_the_window_counts_down_in_the_toolbar_and_can_be_cancelled(monkeypatch, tmp_path):
    asked, now = [], [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    screen = Display([plugin("One", [])], file=tmp_path / "overlay.json", capture=lambda: asked.append(now[0]))
    screen.press("▾")  # never below 0
    assert screen.delay == 0
    for _ in range(3):
        screen.press("▴")
    assert screen.delay == 3 and screen.sent == []  # nobody but the overlay needs to know
    texts = lambda: [s.text for s in screen.now() if isinstance(s, (Button, Text))]  # noqa: E731 - the toolbar's own
    assert "3 s" in [s.text for s in flat(screen.now()) if isinstance(s, Button)]
    screen.press("Capture")
    assert asked == [] and screen.window() is None and "Capture in 3" in texts()
    now[0] += 1.5
    assert "Capture in 2" in texts() and asked == []
    now[0] += 1.6
    screen.now()  # the overlay draws often; the capture is taken on the first drawing after the delay
    assert asked == [103.1] and not any(t.startswith("Capture in") for t in texts())
    screen.press("Settings")
    screen.press("Capture")
    screen.press("Settings")
    screen.press("Cancel capture")
    now[0] += 10
    assert asked == [103.1] and "Capture" in [s.text for s in flat(screen.now()) if isinstance(s, Button)]
    assert json.loads((tmp_path / "overlay.json").read_text(encoding="utf-8"))["settings"]["capture_delay"] == 3
    screen.press("3 s")
    assert screen.delay == 0 and screen.sent == []
    for _ in range(40):
        screen.press("▴")
    assert screen.delay == 30


def test_a_plugin_that_is_not_shown_draws_nothing_but_keeps_its_row_in_the_window():
    """Configuration criterion 13; in the settings window, its row reads `on, hidden`, and Show on game brings it back."""
    screen = Display([plugin("One", [[("hello",)]], [Box(1, 2, 3, 4)]), plugin("Two", [[("there",)]])], chosen={"shown": {"One": False}})
    screen.press("Settings")
    shapes = flat(screen.now())
    assert not any(isinstance(s, Box) or getattr(s, "text", "") == "hello" for s in shapes)
    assert any(getattr(s, "text", "") == "there" for s in shapes)
    row = next(s for s in shapes if isinstance(s, Button) and s.text == "▸ One")
    assert row.detail == "on, hidden"
    screen.press("Show on game")
    assert any(getattr(s, "text", "") == "hello" for s in flat(screen.now())) and screen.sent == []


@pytest.mark.parametrize("started", [False, True])
def test_a_setting_sent_just_before_stopping_is_written(tmp_path, started):
    """Settings window criterion 13: `stop` handles the display messages still queued before the plugins are asked to end."""
    import yaml
    host = leafpeek.Host(PushInput(), tmp_path)
    if started:
        host.start()
    try:
        host.send({"type": "setting", "owner": "debugger", "name": "started", "value": True})  # the Debugger is off by default
        host.send({"type": "setting", "owner": "core", "name": "font_set", "value": "windows"})
    finally:
        host.stop()
    assert yaml.safe_load((tmp_path / "settings/plugins/debugger.yaml").read_text(encoding="utf-8"))["started"] is True
    assert yaml.safe_load((tmp_path / "settings/core.yaml").read_text(encoding="utf-8"))["font_set"] == "windows"


def test_one_queued_message_that_fails_does_not_keep_the_rest_from_being_handled(tmp_path, monkeypatch, caplog):
    import yaml
    host = leafpeek.Host(PushInput(), tmp_path)
    host.send({"type": "click", "plugin": "debugger", "id": "x"})
    host.send({"type": "setting", "owner": "debugger", "name": "started", "value": True})
    monkeypatch.setattr(host._by_name["debugger"], "click", lambda id: 1 / 0)
    host.stop()
    assert yaml.safe_load((tmp_path / "settings/plugins/debugger.yaml").read_text(encoding="utf-8"))["started"] is True and "ZeroDivisionError" in caplog.text


# The development folder (design section 12.5): only a plugin found there may collect, and only when the host has a collector.

class _Collector:
    def __init__(self, folder):
        self.folder = folder

    def ask(self, message, answer):
        pass


def _development(tmp_path):
    import shutil

    folder = tmp_path / "devtools"
    shutil.copytree(Path(__file__).parent / "plugins" / "collector", folder / "collector")
    return folder


def test_only_plugins_in_the_development_folder_may_collect(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host = leafpeek.Host(PushInput(), tmp_path / "data", development=_development(tmp_path), collector=_Collector(tmp_path / "tasks"))
    allowed = {name for name, plugin in host._by_name.items() if plugin.manifest.collects}
    assert allowed == {"collector"} and len(host._by_name) > 1


def test_without_a_collector_no_plugin_may_collect(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host = leafpeek.Host(PushInput(), tmp_path / "data", development=_development(tmp_path))
    assert "collector" in host._by_name and not any(p.manifest.collects for p in host._by_name.values())


def test_a_development_folder_without_a_plugin_says_so_in_the_log(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    (tmp_path / "devtools").mkdir()
    leafpeek.Host(PushInput(), tmp_path / "data", development=tmp_path / "devtools", collector=_Collector(tmp_path / "tasks"))
    assert "development mode is on, but this copy of LeafPeek has no Development plugin" in [r.getMessage() for r in caplog.records]


def test_a_development_plugin_that_cannot_be_opened_does_not_stop_the_start(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    folder = _development(tmp_path)
    close_folder(monkeypatch, folder / "collector")
    host = leafpeek.Host(PushInput(), tmp_path / "data", development=folder, collector=_Collector(tmp_path / "tasks"))
    assert "debugger" in host._by_name and "collector" not in host._by_name
    (told,) = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert str(folder / "collector") in told and "PermissionError: " in told


def test_a_plugin_of_the_same_name_found_first_is_named_in_the_log(tmp_path, monkeypatch, caplog):
    import shutil

    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    shutil.copytree(Path(__file__).parent / "plugins" / "collector", tmp_path / "mine" / "collector")
    host = leafpeek.Host(PushInput(), tmp_path / "data", [tmp_path / "mine"], development=_development(tmp_path), collector=_Collector(tmp_path / "tasks"))
    assert not host._by_name["collector"].manifest.collects
    said = [r.getMessage() for r in caplog.records if "development" in r.getMessage()]
    assert said == [f"development mode is on, but the plugin collector in {tmp_path / 'mine' / 'collector'} was found first, so the one in "
                    f"{tmp_path / 'devtools' / 'collector'} is not used"]


def test_stop_waits_for_a_stuck_step_only_so_long(tmp_path, monkeypatch, caplog):
    """Review round 1, fix 16: a step that never ends holds up stopping by at most STOP_WAIT seconds, with a warning."""
    from leafpeek.host import host as hosting

    monkeypatch.setattr(hosting, "STOP_WAIT", 0.5)
    caplog.set_level("WARNING", "leafpeek")
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    stuck, release = threading.Event(), threading.Event()

    def step(now):
        stuck.set()
        waiting.held(release, 30, "release was set")

    monkeypatch.setattr(host, "_step", step)
    host.start()
    try:
        assert stuck.wait(10)
        started = time.monotonic()
        host.stop()
        # It did not wait for the step, held for 30 seconds: 0.5 s (STOP_WAIT above), then the plugins' 2 seconds to save at most.
        # 8 s leaves a busy computer room, and still fails when one of these limits grows to many seconds.
        assert time.monotonic() - started < 8
        assert "the host's own thread was still busy 0.5 seconds after it was asked to stop; stopping anyway" in caplog.text
    finally:
        release.set()


def test_a_step_released_after_the_plugins_were_closed_starts_and_ends_nothing(tmp_path, monkeypatch, caplog):
    """Review round 2: a step held past STOP_WAIT goes on after `close` has ended the plugins. It must leave them as they are:
    no plugin started again, none said to have crashed, none ended a second time."""
    from leafpeek.host import host as hosting

    monkeypatch.setattr(hosting, "STOP_WAIT", 0.5)
    caplog.set_level("INFO", "leafpeek")
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    real = host._step
    held, release, done = threading.Event(), threading.Event(), threading.Event()

    def step(now):
        started = [p for p in host._plugins.all if p.on]
        if started and all(p._process for p in started) and not held.is_set():  # every plugin running: hold this step
            held.set()
            waiting.held(release, 30, "release was set")
            real(time.monotonic())
            done.set()
            return
        real(now)

    monkeypatch.setattr(host, "_step", step)
    host.start()
    try:
        assert held.wait(20)
        host.stop()  # waits 0.5 s for the held step, then ends the plugins
        before = {p.manifest.name: p._process for p in host._plugins.all}
        caplog.clear()
    finally:
        release.set()
    assert done.wait(10)
    assert {p.manifest.name: p._process for p in host._plugins.all} == before
    assert not [r.getMessage() for r in caplog.records if any(w in r.getMessage() for w in ("crashed", "started", "failed"))]


class _Reading(_Collector):
    def __init__(self, folder):
        super().__init__(folder)
        self.engines = []

    def read_from(self, engine):
        self.engines.append(engine)


def test_a_development_host_keeps_the_last_picture_and_gives_the_collector_its_engine(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    collector = _Reading(tmp_path / "tasks")
    host = leafpeek.Host(PushInput(), tmp_path / "data", development=_development(tmp_path), collector=collector)
    assert collector.engines == [host.engine] and collector.engines[0] is host.engine and host.engine._keep is True
    assert leafpeek.Host(PushInput(), tmp_path / "player").engine._keep is False
    assert leafpeek.Host(PushInput(), tmp_path / "old", development=_development(tmp_path / "o"),
                         collector=_Collector(tmp_path / "tasks")).engine._keep is True  # a collector without read_from still works


def test_a_renamed_copy_of_the_development_plugin_among_the_player_s_plugins_gets_no_leave(tmp_path, monkeypatch):
    import shutil
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    devtools = Path(leafpeek.__file__).parent / "devtools"
    copy = tmp_path / "plugins" / "devcopy"
    shutil.copytree(devtools / "development", copy, ignore=shutil.ignore_patterns("__pycache__"))
    (copy / "plugin.yaml").write_text((copy / "plugin.yaml").read_text(encoding="utf-8").replace("title: Development", "title: Tools"),
                                      encoding="utf-8")
    host = leafpeek.Host(PushInput(), tmp_path / "data", [tmp_path / "plugins"], development=devtools, collector=_Reading(tmp_path / "tasks"))
    assert host._by_name["devcopy"].manifest.title == "Tools"
    assert (host._by_name["devcopy"].manifest.collects, host._by_name["development"].manifest.collects) == (False, True)


def test_stopping_leafpeek_waits_for_a_report_being_saved_before_closing_the_plugins(tmp_path, monkeypatch):
    """A report whose countdown ended just before quitting is still finished, and its answer reaches the plugin first."""
    from leafpeek.host import collecting
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    said = []

    class Joining(_Reading):
        def close(self):
            said.append(("closing",))

        def join(self, timeout):
            said.append(("join", timeout))

    host = leafpeek.Host(PushInput(), tmp_path / "data", development=_development(tmp_path), collector=Joining(tmp_path / "tasks"))
    real = host._plugins.close
    monkeypatch.setattr(host._plugins, "close", lambda: (said.append(("close",)), real())[1])
    host.stop()
    assert said == [("closing",), ("join", collecting.REPORT_WAIT), ("close",)]
    leafpeek.Host(PushInput(), tmp_path / "player").stop()  # without a collector there is nothing to wait for


class _State:
    """An engine's state with the areas, the values and the newest picture's time a test gives."""

    def __init__(self, areas, values=None, picture=(1366, 768), picture_time=None):
        self._areas, self._values, self.picture, self.picture_time = areas, values or {}, picture, picture_time
        self.new_picture_time = picture_time
        self._looked = Looked(areas, picture)
        self.reading = WAITING

    def areas(self):
        return self._areas

    def snapshot(self):
        return self._values

    def _of_one_picture(self):
        return self._values, self._looked


def test_the_dock_stands_beside_the_minimap_during_an_announcement_too(tmp_path):
    """The overlay puts its dock at `minimap_right`, which was missing for as long as an announcement ran across the top."""
    from conftest import make_window
    from test_minimap import announced, full

    pixels, found = full("Dungeon", "Ant Tunnel IV"), []
    for number, one in enumerate((pixels, announced(pixels), announced(pixels))):
        host = leafpeek.Host(PushInput(), tmp_path / str(number // 2))  # the last one sees nothing but the announcement
        host.engine.process(Observation(100.0, make_window(one.shape[1], one.shape[0]), one, None))
        found.append((host.view()["minimap_right"], host.view()["areas"]["minimap"]))
    assert found[0][0] is not None and found[0] == found[1] == found[2]


def test_the_view_holds_areas_the_minimap_s_right_edge_and_notices_with_tones(tmp_path):
    """The new overlay layout's criterion 15: `areas` are the engine's rectangles, `minimap_right` the minimap area's x plus its
    edge times its scale (none without either), and `notices` each with a tone; `notice` stays for older displays."""
    from leafpeek.engine.analysis import ReadArea
    from leafpeek.engine.state import Accepted

    host = leafpeek.Host(PushInput(), tmp_path)
    minimap, exp = ReadArea(0, 0, 560, 66, ""), ReadArea(747, 737, 106, 12, "")
    host.engine.state = _State({"minimap": minimap, "exp_text": exp}, {"minimap_edge": Accepted(172, 1.0, True)})
    view = host.view()
    assert view["areas"] == {"minimap": [0, 0, 560, 66], "exp_text": [747, 737, 106, 12]} and view["minimap_right"] == 172
    host.engine.state = _State({"minimap": ReadArea(100, 0, 560, 66, "", scale=2)}, {"minimap_edge": Accepted(560, 1.0, True)})
    assert host.view()["minimap_right"] == 100 + 560 * 2
    assert json.loads(json.dumps(host.view()))["areas"] == {"minimap": [100, 0, 560, 66]}
    # A missed edge: the engine keeps its last accepted number, no longer visible, so the dock does not jump for one picture.
    host.engine.state = _State({"minimap": minimap}, {"minimap_edge": Accepted(172, 1.0, False)})
    assert host.view()["minimap_right"] == 172
    host.engine.state = _State({"minimap": minimap}, {})  # never read: the engine has no value for it
    assert host.view()["minimap_right"] is None
    host.engine.state = _State({}, {"minimap_edge": Accepted(172, 1.0, True)})
    assert host.view()["minimap_right"] is None and host.view()["areas"] == {}
    host._notice = "the game's window is covered"
    host._report(["settings/core.yaml: a problem"])
    host._report(["settings/core.yaml: font_set applies when LeafPeek next starts"], logging.INFO)
    view = host.view()
    assert view["notices"] == [{"text": "the game's window is covered", "tone": "warning"},
                               {"text": "settings/core.yaml: a problem", "tone": "warning"},
                               {"text": "settings/core.yaml: font_set applies when LeafPeek next starts", "tone": "info"}]
    assert "the game's window is covered" in view["notice"] and "a problem" in view["notice"] and "next starts" in view["notice"]
    assert {p["name"]: p["short_title"] for p in view["plugins"]} == {"progression_tracker": "Tracker", "market_analyzer": "Market",
                                                                        "debugger": "Debugger", "party_quester": "Party"}


def test_the_view_says_where_the_minimap_ends_below(tmp_path):
    """`minimap_bottom` is the minimap area's y plus the reader's lower edge times the area's scale; none without either."""
    from leafpeek.engine.analysis import ReadArea
    from leafpeek.engine.state import Accepted

    host = leafpeek.Host(PushInput(), tmp_path)
    minimap = ReadArea(0, 2, 560, 66, "")

    def given(areas, values):
        host.engine.state = _State(areas, values)
        return json.loads(json.dumps(host.view()))["minimap_bottom"]

    assert given({"minimap": minimap}, {"minimap_bottom": Accepted(224, 1.0, True)}) == 226
    assert given({"minimap": ReadArea(0, 160, 1120, 132, "", scale=2)}, {"minimap_bottom": Accepted(224, 1.0, True)}) == 160 + 224 * 2
    assert given({"minimap": minimap}, {"minimap_bottom": Accepted(224, 1.0, False)}) == 226  # not sure now: the last one stands
    assert given({"minimap": minimap}, {"minimap_edge": Accepted(172, 1.0, True)}) is None  # never read
    assert given({"minimap": minimap}, {"minimap_bottom": Accepted(None, 1.0, True)}) is None
    assert given({}, {"minimap_bottom": Accepted(224, 1.0, True)}) is None


# The view's additions for the web app: how reading goes, and which plugins have a page of their own.

OLD_KEYS = {"picture", "scale", "status_bar", "areas", "minimap_right", "notices", "notice", "settings", "plugins"}
OLD_PLUGIN_KEYS = {"name", "title", "short_title", "on", "problem", "started", "shapes", "panel", "data"}


def test_the_view_says_how_reading_goes(tmp_path):
    """Criteria 5 and 6, and 13's keys: observations go straight to the engine, so no thread and no real time is involved."""
    host = leafpeek.Host(PushInput(), tmp_path / "player", [], local=True)
    view = host.view()
    assert set(view) == OLD_KEYS | {"minimap_bottom", "reading", "declarations", "values", "unsaved", "icons", "text_size", "earlier", "share", "now", "not_needed", "silent", "before_play"}
    assert {key for p in view["plugins"] for key in p} == OLD_PLUGIN_KEYS | {"settings", "own_page", "web_panel", "overview", "groups", "explains"}
    assert view["reading"] == {"state": "waiting", "reason": None, "per_second": None, "missed": False}
    assert json.dumps(host.view(), allow_nan=False) == json.dumps(host.view(), allow_nan=False)
    blank, window = np.zeros((48, 64, 3), np.uint8), GameWindow(1, "MapleStory Worlds", "MapleStory Worlds", Rect(0, 0, 64, 48), Size(64, 48))
    for i in range(26):  # pictures at 4 a second, from 0 to 6.25
        host.engine.process(Observation(i / 4, window, blank, None))
        if i / 4 == 6.0:
            at_six = json.dumps(host.view()["reading"])
    assert json.dumps(host.view()["reading"]) == at_six and host.view()["reading"] == {"state": "reading", "reason": None, "per_second": 4, "missed": False}
    host.engine.process(Observation(7.0, None, None, CaptureReason.WINDOW_GONE))
    assert host.view()["reading"] == {"state": "no_picture", "reason": "window_gone", "per_second": None, "missed": False}
    json.dumps(host.view(), allow_nan=False)


@pytest.mark.parametrize("said, surface, line", [
    ("window", "window", None), ("monitor", "monitor", None), ("browser", "browser", None),
    (None, "unknown", "the browser did not say whether it shares a window"),
    ("unknown", "unknown", "the browser did not say whether it shares a window"),  # as the share kit puts it
    ("application", "unknown", "the browser shares something that LeafPeek does not know: 'application'"),
    ("window\n" + "x" * 100, "unknown", "the browser shares something that LeafPeek does not know: 'window\\n" + "x" * 33 + "'"),
])
def test_the_view_says_what_kind_of_share_its_pictures_come_from(tmp_path, caplog, said, surface, line):
    """"The game's place", criterion 1. What a page says is logged once, cut, on one line, and only once a picture came: before, nobody can have said anything."""
    caplog.set_level(logging.INFO)
    host = leafpeek.Host(frames := PushInput(), tmp_path, browser=True)
    frames.surface = said
    assert host.view()["share"] == {"surface": "unknown"} and "the browser" not in caplog.text
    _reads(host, frames)
    assert host.view()["share"] == host.view()["share"] == {"surface": surface}
    assert [r.getMessage() for r in caplog.records if r.getMessage().startswith("the browser")] == ([line] if line else [])


def test_the_view_says_whether_the_game_is_before_play(tmp_path):
    host = leafpeek.Host(frames := PushInput(), tmp_path)
    assert host.view()["before_play"] is False
    for pixels, before in ((book(), True), (frame_with("level-41").pixels, False)):
        frames.submit(pixels)
        host.engine.process(frames.poll())
        assert host.view()["before_play"] is before


def test_the_view_has_the_world_and_the_channel_that_were_chosen(tmp_path):
    host = leafpeek.Host(frames := PushInput(), tmp_path)
    for pixels in (login_screens.channels(27), login_screens.channels(27, box=True), login_screens.characters(), frame_with("level-41").pixels):
        frames.submit(pixels)
        host.engine.process(frames.poll())
    values = host.view()["values"]
    assert values["server"] == {"value": "Windia", "age": 0} and values["channel"] == {"value": 27, "age": 0} and values["level"]["value"] == 41
    for _ in range(2):  # black, and the game again on a map without a name: the player can be on another channel
        frames.submit(np.zeros((768, 1366, 3), np.uint8))
        host.engine.process(frames.poll())
    frames.submit(frame_with("level-41").pixels)
    host.engine.process(frames.poll())
    assert "channel" not in host.view()["values"] and host.view()["values"]["server"]["value"] == "Windia"


def _reads(host, frames, width=64):
    """One picture is handed over, and the engine reads it."""
    frames.submit(np.zeros((48, width, 3), np.uint8))
    host.engine.process(frames.poll())


def test_pictures_that_come_from_no_browser_are_no_share(tmp_path):
    host = leafpeek.Host(frames := PushInput(), tmp_path)
    frames.surface = "window"
    _reads(host, frames)
    assert host.view()["share"] is None


def test_the_kind_of_share_is_that_of_the_picture_that_was_read(tmp_path):
    """A share of a screen, then of the game's window at the same size: until a picture of the window is read, the areas are still the screen's."""
    host = leafpeek.Host(frames := PushInput(), tmp_path, browser=True)
    kind = lambda: host.view()["share"]["surface"]  # noqa: E731
    frames.surface = "monitor"
    _reads(host, frames)
    frames.submit(np.zeros((48, 64, 3), np.uint8))  # a last one of the screen, which still waits when the next share begins
    frames.surface = "window"
    assert kind() == "monitor"
    host.engine.process(frames.poll())
    assert kind() == "monitor"
    frames.submit(np.zeros((48, 64, 3), np.uint8))
    assert kind() == "monitor"
    host.engine.process(frames.poll())
    assert kind() == "window"
    host.engine.process(Observation(9.0, None, None, CaptureReason.STREAM_LOST))  # the view's `picture` is still the last one's
    assert kind() == "window"


def test_a_picture_read_while_a_view_is_made_is_not_half_in_it(tmp_path, monkeypatch):
    """The engine reads on a thread of its own: a view holds the size and the kind of one picture, the one that its areas come from."""
    host = leafpeek.Host(frames := PushInput(), tmp_path, browser=True)
    frames.surface = "monitor"
    _reads(host, frames, 64)
    frames.surface, usual = "window", host._minimap_right

    def and_then_one_is_read(areas):
        _reads(host, frames, 80)
        return usual(areas)

    monkeypatch.setattr(host, "_minimap_right", and_then_one_is_read)
    view = host.view()
    assert (view["picture"], view["share"]) == ((64, 48), {"surface": "monitor"})
    monkeypatch.undo()
    assert (host.view()["picture"], host.view()["share"]) == ((80, 48), {"surface": "window"})


def test_only_a_few_unknown_kinds_of_share_are_logged_and_kept(tmp_path, caplog):
    """A page can say another one with each picture."""
    caplog.set_level(logging.INFO)
    host = leafpeek.Host(frames := PushInput(), tmp_path, browser=True)
    for i in range(20):
        frames.surface = f"kind {i}"
        _reads(host, frames)
        assert host.view()["share"] == {"surface": "unknown"}
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("the browser shares something")]
    assert len(lines) == len(host._odd_surfaces) == 5 and lines[0].endswith("'kind 0'")


def test_the_view_says_which_plugins_have_a_page_of_their_own(tmp_path):
    """Criterion 12: the same test `Host.page` uses, so the two never disagree."""
    for name, own in (("charts", True), ("plain", False)):
        (tmp_path / f"more/{name}/web").mkdir(parents=True)
        (tmp_path / f"more/{name}/plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]", encoding="utf-8")
        if own:
            (tmp_path / f"more/{name}/web/index.html").write_text("hello", encoding="utf-8")
    host = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"])
    pages = {p["name"]: p["own_page"] for p in host.view()["plugins"]}
    assert pages == {"debugger": False, "progression_tracker": False, "market_analyzer": False, "party_quester": False, "charts": True, "plain": False}


def _with_two_pages(folder):
    """A host with two plugins that have a page of their own, `charts` and `maps`; gives it and the `web` folder of `charts`."""
    for name in ("charts", "maps"):
        (folder / f"more/{name}/web").mkdir(parents=True)
        (folder / f"more/{name}/plugin.yaml").write_text(f"title: {name}\ncommand: [python, main.py]", encoding="utf-8")
        (folder / f"more/{name}/web/index.html").write_text("hello", encoding="utf-8")
    return leafpeek.Host(PushInput(), folder / "player", [folder / "more"]), folder / "more/charts/web"


def _shown_without_its_page_and_told_once(host, web, caplog):
    for _ in range(3):
        pages = {p["name"]: p["own_page"] for p in host.view()["plugins"]}
        assert pages == {"debugger": False, "progression_tracker": False, "market_analyzer": False, "party_quester": False, "charts": False, "maps": True}
    (told,) = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert "the plugin charts" in told and "PermissionError: " in told and names(told, web / "index.html")


def test_a_web_folder_that_cannot_be_opened_does_not_stop_the_views(tmp_path, monkeypatch, caplog):
    """The question raises on Python 3.13. The plugin is shown as one without a page of its own, and the log says why, once."""
    host, web = _with_two_pages(tmp_path)
    close_folder(monkeypatch, web)
    _shown_without_its_page_and_told_once(host, web, caplog)


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs a folder that its permissions close to this user")
def test_a_web_folder_without_permissions_is_told_by_every_python(tmp_path, caplog):
    host, web = _with_two_pages(tmp_path)
    web.chmod(0)
    try:
        _shown_without_its_page_and_told_once(host, web, caplog)
    finally:
        web.chmod(0o700)


# The status bar's values in the view (`values`): each with its age, or None when it was accepted from the newest picture.

WINDOW = GameWindow(1, "MapleStory Worlds", "MapleStory Worlds", Rect(0, 0, 64, 48), Size(64, 48))
SEEN = {"level": 41, "exp": 244913, "exp_percent": 75.53, "exp_format": "western", "hp": 1381, "hp_max": 1381, "mp": 985, "mp_max": 1140,
        "character_name": "Fernmoss", "character_name_folded": "Fernmoss", "job": "Bandit"}  # an invented character
SHOWN = set(SEEN) - {"exp_format"}
APART = 1.1  # seconds between pictures, as from a browser


class _Pictures:
    """A host whose engine is given made-up readings at fixed times. `now` is the time its view is made at; nothing waits."""

    def __init__(self, tmp_path, monkeypatch):
        self.now, self.readings = 0.0, {}
        monkeypatch.setattr("leafpeek.engine.loop.analyse", lambda *_: {name: Reading.of(value) for name, value in self.readings.items()})
        monkeypatch.setattr("leafpeek.host.host.time", SimpleNamespace(monotonic=lambda: self.now))
        self.host = leafpeek.Host(PushInput(), tmp_path / "player")

    def picture(self, at, without=(), **changed):
        """The view's values just before the next picture is due, when an age is greatest."""
        self.readings = {n: v for n, v in {**SEEN, **changed}.items() if n not in without}
        self.host.engine.process(Observation(at, WINDOW, np.zeros((48, 64, 3), np.uint8), None))
        return self.view(at + APART - 0.01)

    def none(self, at, reason):
        self.host.engine.process(Observation(at, WINDOW, None, reason))
        return self.view(at)

    def view(self, now):
        self.now = now
        return self.host.view()["values"]


@pytest.fixture
def pictures(tmp_path, monkeypatch):
    return _Pictures(tmp_path, monkeypatch)


def ages(values):
    return {name: entry["age"] for name, entry in values.items()}


def test_the_view_holds_the_status_bar_s_values(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    assert host.view()["values"] == {}  # before any picture
    frame = frame_with("level-41", at=time.monotonic())
    host.engine.process(Observation(frame.time, frame.window, frame.pixels, None))
    view = host.view()
    assert view["values"] == {name: {"value": value, "age": None} for name, value in SEEN.items()
                              if name not in ("exp_format", "character_name", "character_name_folded")}  # its name is not read
    json.dumps(view, allow_nan=False)


@pytest.mark.parametrize("visible", [True, False])
def test_a_value_s_age_goes_by_when_it_was_accepted_not_by_whether_it_was_visible(tmp_path, monkeypatch, visible):
    monkeypatch.setattr("leafpeek.host.host.time", SimpleNamespace(monotonic=lambda: 100.0))
    host = leafpeek.Host(PushInput(), tmp_path / "player")
    values = {"level": Accepted(41, 99.0, visible), "hp": Accepted(5, 99.5, visible), "mp": Accepted(6, 87.3, visible),
              "job": Accepted("Bandit", 98.9, visible), "character_name": Accepted("Fernmoss", 102.5, visible),
              "inventory": Accepted(("Potion",), 99.0, visible), "exp_format": Accepted("western", 99.0, visible)}
    host.engine.state = _State({}, values, picture_time=99.0)
    assert ages(host.view()["values"]) == {"level": None, "hp": None, "mp": 12, "job": 1, "character_name": None}
    host.engine.state = _State({}, values)  # no picture arrives
    assert ages(host.view()["values"]) == {"level": 1, "hp": 0, "mp": 12, "job": 1, "character_name": 0}


@pytest.mark.parametrize("read_at", [10.0, 11.1])
def test_a_picture_handled_while_the_view_is_made_makes_no_new_value_old(tmp_path, monkeypatch, read_at):
    """The engine moves from the picture at 10 to the one at 11.1 between the view's two looks at its state. A value of either
    picture is current for this one view."""
    monkeypatch.setattr("leafpeek.host.host.time", SimpleNamespace(monotonic=lambda: 11.2))

    class Moving(_State):
        def snapshot(self):
            self.picture_time = 11.1
            return super().snapshot()

    host = leafpeek.Host(PushInput(), tmp_path / "player")
    host.engine.state = Moving({}, {"hp": Accepted(5, read_at, True)}, picture_time=10.0)
    assert host._status_bar_values(11.2) == {"hp": {"value": 5, "age": None}}


def test_plugins_are_told_when_the_newest_new_picture_was_taken(tmp_path, monkeypatch):
    """It is earlier than the newest picture's time while a browser's share sends its last picture again."""
    told, host = [], leafpeek.Host(PushInput(), tmp_path / "player")
    monkeypatch.setattr(host._plugins, "step", lambda now, state: told.append(state))
    host.engine.state = _State({}, {}, picture_time=11.0)
    host.engine.state.new_picture_time = 10.0
    host._step(11.2)
    assert [(state["picture_time"], state["new_picture_time"]) for state in told] == [(11.0, 10.0)]


def test_the_engine_sets_the_values_before_the_picture_s_time(pictures):
    """The engine's half of the rule above: a view made after any one of the assignments it makes for a picture shows no value as
    old. With the time set first, the last picture's values would be compared with the new picture's time."""
    watching, seen = [], []

    class Watched(StateView):
        def __setattr__(self, name, value):
            super().__setattr__(name, value)
            if watching:
                seen.append((name, ages(pictures.host._status_bar_values(pictures.now))))

    pictures.host.engine.state = Watched()
    pictures.picture(0.0)
    watching.append(True)
    pictures.picture(APART, hp=1200)
    assert {"_values", "picture_time"} <= {name for name, _ in seen}
    assert [(name, found) for name, found in seen if found != dict.fromkeys(SHOWN)] == []


def test_an_exp_that_is_read_but_not_accepted_gets_an_age(pictures):
    """A lower level is misread in every picture, beside the same name: neither it nor the EXP read with it is accepted."""
    assert ages(pictures.picture(0.0)) == dict.fromkeys(SHOWN)
    before = 0
    for i in range(1, 31):
        values = pictures.picture(i * APART, level=31, exp=244913 + i)
        assert (values["level"]["value"], values["exp"]["value"], values["exp_percent"]["value"]) == (41, 244913, 75.53)
        found = {values[name]["age"] for name in ("level", "exp", "exp_percent")}
        assert found == {int(i * APART + APART - 0.01)} and min(found) > before
        before = min(found)
        assert all(values[name]["age"] is None for name in SHOWN - {"level", "exp", "exp_percent"})
    assert before >= 33


def test_a_level_worked_out_from_the_exp_does_not_turn_old_between_pictures(pictures):
    pictures.picture(0.0)
    for i in range(1, 31):
        values = pictures.picture(i * APART, without=["level"], exp=244913 + i)
        assert not pictures.host.engine.state.snapshot()["level"].visible  # it was worked out, not read
        assert values["level"] == {"value": 41, "age": None} and values["exp"] == {"value": 244913 + i, "age": None}
        assert ages(values) == dict.fromkeys(SHOWN)  # also those read in every picture


def test_the_exp_is_shown_without_a_level_until_the_level_is_read_twice(pictures):
    for i in range(3):
        values = pictures.picture(i * APART, without=["level"], exp=244913 + i)
        assert ages(values) == dict.fromkeys(SHOWN - {"level"}) and values["exp"]["value"] == 244913 + i
    assert "level" not in pictures.picture(3 * APART, exp=244916)  # the first level read waits to be read again
    values = pictures.picture(4 * APART, exp=244917)
    assert values["level"] == {"value": 41, "age": None} and values["exp"] == {"value": 244917, "age": None}


def test_an_exp_that_does_not_go_with_the_known_level_is_not_shown(pictures):
    """With the level read before and covered now, an EXP that needs neither level 41 nor 42 is never accepted, so the old
    values stay, with their age."""
    pictures.picture(0.0)
    for i in range(1, 5):
        values = pictures.picture(i * APART, without=["level"], exp=3_000_000)
        assert values["level"]["value"] == 41 and values["exp"]["value"] == 244913
        assert values["level"]["age"] == values["exp"]["age"] == int((i + 1) * APART - 0.01)


def test_a_level_held_until_the_next_picture_shows_the_old_one_with_an_age(pictures):
    pictures.picture(0.0)
    new = {"level": 42, "exp": 100, "exp_percent": 0.03}
    values = pictures.picture(APART, **new)
    assert values["level"] == {"value": 41, "age": 2} and values["exp"] == {"value": 244913, "age": 2}
    values = pictures.picture(2 * APART, **new)
    assert values["level"] == {"value": 42, "age": None} and values["exp"] == {"value": 100, "age": None}


FOLDED = ["character_name"]  # what is not read when the name has an I or an l


def test_a_character_with_a_lower_level_leaves_no_old_value_looking_current(pictures):
    """Only the folded names can be read, and they tell the two characters apart: one picture shows the old values, with their
    age, and the next only the new ones."""
    pictures.picture(0.0, without=FOLDED, character_name_folded="lvy")
    new = {"level": 12, "exp": 300, "exp_percent": 9.5, "hp": 210, "hp_max": 300, "mp": 80, "mp_max": 90, "job": "Magician",
           "character_name_folded": "Willow"}
    values = pictures.picture(APART, without=FOLDED, **new)
    assert {n: e["value"] for n, e in values.items()} == {n: {**SEEN, "character_name_folded": "lvy"}[n] for n in SHOWN - {"character_name"}}
    assert set(ages(values).values()) == {2}
    values = pictures.picture(2 * APART, without=FOLDED, **new)
    assert values == {n: {"value": new[n], "age": None} for n in SHOWN - {"character_name"}}


def test_a_character_with_a_higher_level_replaces_the_old_values_without_an_old_one_looking_current(pictures):
    """The old character's name could be read and the new one's only folded. No value of the old one stays, not even its name or
    its job, which is covered in the new one's pictures."""
    pictures.picture(0.0)
    new = {"level": 60, "exp": 5000, "exp_percent": 1.25, "hp": 2000, "hp_max": 2100, "mp": 300, "mp_max": 310, "character_name_folded": "Willow"}
    values = pictures.picture(APART, without=[*FOLDED, "job"], **new)
    assert values == {n: {"value": SEEN[n], "age": 2} for n in SHOWN}
    values = pictures.picture(2 * APART, without=[*FOLDED, "job"], **new)
    assert values == {n: {"value": new[n], "age": None} for n in SHOWN - {"character_name", "job"}}


def test_a_short_failure_makes_no_value_old_but_a_longer_one_does(pictures):
    """Local capture: the next capture starts 0.25 seconds after the picture, and takes a whole second to time out."""
    pictures.picture(0.0)
    assert ages(pictures.none(1.25, CaptureReason.TIMED_OUT)) == dict.fromkeys(SHOWN)
    assert ages(pictures.none(1.25 + FAILING - 0.5, CaptureReason.TIMED_OUT)) == dict.fromkeys(SHOWN)
    assert ages(pictures.none(1.25 + FAILING, CaptureReason.TIMED_OUT)) == dict.fromkeys(SHOWN, 4)
    assert ages(pictures.picture(5.0)) == dict.fromkeys(SHOWN)


@pytest.mark.parametrize("reason", [CaptureReason.MINIMIZED, CaptureReason.STREAM_LOST])
def test_every_value_has_an_age_at_once_when_no_picture_can_arrive(pictures, reason):
    pictures.picture(0.0)
    assert ages(pictures.none(3.2, reason)) == dict.fromkeys(SHOWN, 3)
    assert ages(pictures.picture(4.0)) == dict.fromkeys(SHOWN)


# Checking mode (server part 1, section 3): the pictures are read, and no plugin runs until `begin()`.

PLUGINS = Path(__file__).parent / "plugins"


def _with_counters(folder, *names):
    """A folder with copies of the plugin `counter`, by these names."""
    import shutil
    for name in names:
        shutil.copytree(PLUGINS / "counter", folder / name)
    return folder


def _checking(tmp_path, *names, **more):
    """A host that is checking, not started: each test takes its steps itself. Its own plugins are off, so that few programs start."""
    settings = tmp_path / "player" / "settings" / "plugins"
    settings.mkdir(parents=True)
    for own in ("debugger", "market_analyzer", "party_quester", "progression_tracker"):
        (settings / f"{own}.yaml").write_text("started: false\n", encoding="utf-8")
    return leafpeek.Host(PushInput(), tmp_path / "player", [_with_counters(tmp_path / "more", *names)], **{"checking": True, **more})


def _on(host):
    return {p["name"] for p in host.view()["plugins"] if p["on"]}


def _programs(host):
    return [p.manifest.name for p in host._plugins.all if p._process is not None]


def test_while_checking_no_plugin_runs_whatever_is_sent_or_changed_in_its_file(tmp_path):
    host = _checking(tmp_path, "one", "two")
    try:
        assert _on(host) == set() and all(p._events is None for p in host._plugins.all)
        assert next(p for p in host.view()["plugins"] if p["name"] == "one")["started"] is True  # as saved
        host.send({"type": "turn", "plugin": "one", "on": False})
        host.send({"type": "click", "plugin": "two", "id": "Count"})
        host._step(1.0)
        host.send({"type": "turn", "plugin": "one", "on": True})
        host.send({"type": "setting", "owner": "debugger", "name": "started", "value": True})
        host._step(2.0)
        file = host.settings_file("progression_tracker")
        file.write_text(file.read_text(encoding="utf-8").replace("started: false", "started: true"), encoding="utf-8")
        for now in (4.0, 6.0, 8.0):  # a change in a file is taken in once it is the same at two looks
            host._step(now)
        started = {p["name"]: p["started"] for p in host.view()["plugins"]}
        assert started["one"] and started["debugger"] and started["progression_tracker"]
        assert _on(host) == set() and _programs(host) == [] and all(p._events is None for p in host._plugins.all)
        assert not (tmp_path / "player" / "plugin-data").exists() and not (tmp_path / "player" / "logs" / "plugins").exists()
    finally:
        host._plugins.close()


def test_begin_starts_those_saved_as_started_after_what_was_sent_before_it(tmp_path):
    host = _checking(tmp_path, "one", "two")
    try:
        host.send({"type": "turn", "plugin": "one", "on": False})
        host.begin()
        assert _on(host) == set()  # begun on the host's own thread, in order
        host._step(1.0)
        assert _on(host) == {"two"} == set(_programs(host))
        host.send({"type": "turn", "plugin": "one", "on": True})  # from now on a plugin is turned on as ever
        host._step(2.0)
        assert _on(host) == {"one", "two"} == set(_programs(host))
        with pytest.raises(ValueError, match="checking"):
            host.begin()
    finally:
        host._plugins.close()


def test_all_plugins_are_subscribed_before_the_first_program_starts(tmp_path, monkeypatch):
    """Starting a program takes time; the others would miss the events of that time (the review's finding 7)."""
    from leafpeek.host import plugins as bridge
    host = _checking(tmp_path, "one", "two", "three")
    subscribed = []
    real = bridge._Process

    def starting(*args, **more):
        subscribed.append(sum(p._events is not None for p in host._plugins.all))
        return real(*args, **more)

    monkeypatch.setattr(bridge, "_Process", starting)
    try:
        host.begin()
        host._step(1.0)
        assert subscribed == [3, 3, 3]
    finally:
        host._plugins.close()


def test_a_plugin_that_cannot_be_let_go_does_not_hold_the_others(tmp_path, monkeypatch, caplog):
    host = _checking(tmp_path, "one", "two")
    monkeypatch.setattr(host._by_name["one"], "release", lambda: 1 / 0)
    try:
        host.begin()
        host._step(1.0)
        assert _on(host) == {"two"} and "one" in caplog.text
    finally:
        host._plugins.close()


def test_only_a_checking_host_can_begin_and_no_display_can_ask_for_it(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path / "a")
    try:
        with pytest.raises(ValueError, match="checking"):
            host.begin()
        assert _on(host) == {"market_analyzer", "party_quester", "progression_tracker"}
    finally:
        host._plugins.close()
    checking = _checking(tmp_path / "b", "one")
    for message in ({"type": "start"}, {"type": "begin"}, {"type": None}):
        with pytest.raises(ValueError):
            checking.send(message)
    checking._step(1.0)
    assert _on(checking) == set()


def test_begin_and_stop_at_once_leave_no_program_running(tmp_path):
    host = _checking(tmp_path, "one", "two")
    host.start()
    host.begin()
    host.stop()
    assert all(p._process is None or not p._process.running for p in host._plugins.all)
