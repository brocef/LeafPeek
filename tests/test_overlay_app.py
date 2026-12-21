"""`leafpeek overlay --app`: the overlay on the game's computer drawing what `browser-app` on another computer reads (the home
overlay item). Servers are real `web_page` servers, or small ones of this file, at 127.0.0.1 on a port the system picks; every
wait is on an event, with a time limit that fails."""

from __future__ import annotations

import io
import json
import threading
from dataclasses import replace

import pytest

from fakes import FakeGame, fake_platform
from test_host import Measuring, deep, plugin
from test_settings_window_tools import press
from leafpeek.overlay import Box, Button, Text
from leafpeek.tools.overlay import Connected
from leafpeek.tools.overlay_sources import Source, app_address

# Step 1: the address (spec D1, criterion 1)


@pytest.mark.parametrize("text, expected", [
    ("192.168.1.20", ("192.168.1.20", 8770)),
    ("192.168.1.20:8770", ("192.168.1.20", 8770)),
    ("http://192.168.1.20:8770/", ("192.168.1.20", 8770)),
    ("HTTP://192.168.1.20:8770", ("192.168.1.20", 8770)),
    (" 10.0.0.5:8771 ", ("10.0.0.5", 8771)),
    ("127.0.0.1:9000", ("127.0.0.1", 9000)),
    ("localhost", ("127.0.0.1", 8770)),
    ("LOCALHOST:8770", ("127.0.0.1", 8770)),
])
def test_an_address_browser_app_printed_is_taken(text, expected):
    assert app_address(text) == expected


NAME = "is not a number address"
NOT_HOME = "is not this computer (127.0.0.1) or an address on a home network"
IPV6 = "is an IPv6 address"
HTTPS = "uses https://"
PORT = "has no usable port"
MORE = "holds more than an address"


@pytest.mark.parametrize("text, why", [
    ("pc.local:8770", NAME), ("", NAME), ("192.168.1", NAME),
    ("8.8.8.8", NOT_HOME), ("127.0.0.2", NOT_HOME),
    ("[::1]:8770", IPV6), ("fe80::1", IPV6),
    ("https://192.168.1.20:8770", HTTPS),
    ("192.168.1.20:0", PORT), ("192.168.1.20:70000", PORT), ("192.168.1.20:80a", PORT), ("192.168.1.20:", PORT),
    ("192.168.1.20:٨٧٧٠", PORT),  # digits, but not ASCII ones
    ("http://192.168.1.20:8770/#/settings", MORE), ("192.168.1.20/view", MORE), ("user@192.168.1.20", MORE),
])
def test_any_other_address_is_refused_with_one_line_saying_why(text, why):
    with pytest.raises(ValueError) as refused:
        app_address(text)
    line = str(refused.value)
    assert line.startswith(f"leafpeek overlay cannot start: --app {text} ") and why in line and "\n" not in line


# Step 2: `Connected` through a `Source`


def view(*plugins, state="reading", picture=(1366, 768)):
    """A view as `Host.view` gives it, with the keys the overlay reads."""
    return {"picture": list(picture) if picture else None, "scale": 1, "status_bar": None, "areas": {}, "minimap_right": None,
            "notices": [], "notice": "", "settings": {"text_size": 1.0, "capture_delay": 0}, "values": {},
            "reading": {"state": state, "reason": None, "per_second": 2.0}, "declarations": {"core": []},
            "plugins": list(plugins), "unsaved": {}}


def tracker(row="EXP 5"):
    """A plugin with a card (a row and a Start button) and one box on the game."""
    return plugin("Tracker", [[(row,)], [("Start", "start")]], [Box(10, 20, 30, 40)])


def canvas_and_platform():
    canvas = Measuring()
    return canvas, replace(fake_platform(FakeGame()), overlay=lambda: canvas)


def texts(canvas):
    return [s.text for s in deep(canvas.shown[1]) if isinstance(s, (Text, Button))]


def boxes(canvas):
    """The plugins' boxes on the game: those of `tracker`, 30 by 40."""
    return [s for s in canvas.shown[1] if isinstance(s, Box) and (s.width, s.height) == (30, 40)]


class Handing(Source):
    """A source that hands the views it is given, then ends, and remembers what it was sent."""

    def __init__(self, *views):
        self.views, self.sent = views, []

    def run(self, handed):
        for one in self.views:
            handed(one)
        self.ended = True

    def send(self, message):
        self.sent.append(message)


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    return tmp_path


def test_connected_draws_what_its_source_hands_and_sends_it_what_the_player_presses(data):
    source = Handing(view(tracker("EXP 1")), view(tracker("EXP 2")))
    canvas, platform = canvas_and_platform()
    connected = Connected(source, platform=platform)
    connected.read()
    connected.overlay.step(0)
    assert "EXP 2" in texts(canvas) and "EXP 1" not in texts(canvas) and boxes(canvas)
    press(canvas.shown[1], "Start")
    assert source.sent == [{"type": "click", "plugin": "Tracker", "id": "start"}]


def test_connected_still_reads_lines_and_writes_lines(data):
    out = io.StringIO()
    canvas, platform = canvas_and_platform()
    connected = Connected([json.dumps(view(tracker()))], out, platform)
    connected.read()
    connected.overlay.step(0)
    press(canvas.shown[1], "Start")
    assert json.loads(out.getvalue()) == {"type": "click", "plugin": "Tracker", "id": "start"}


def test_a_report_from_any_thread_is_shown_as_a_notice(data):
    canvas, platform = canvas_and_platform()
    connected = Connected(Handing(view(tracker())), platform=platform)
    connected.read()
    reporting = threading.Thread(target=connected._screen.report, args=("No such setting.",))
    reporting.start()
    reporting.join()
    connected.overlay.step(0)
    assert "No such setting." in texts(canvas)
