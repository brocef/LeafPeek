"""`leafpeek overlay --app`: the overlay on the game's computer drawing what `browser-app` on another computer reads (the home
overlay item). Servers are real `web_page` servers, or small ones of this file, at 127.0.0.1 on a port the system picks; every
wait is on an event, with a time limit that fails."""

from __future__ import annotations

import http.client
import io
import json
import logging
import queue
import socket
import threading
import time
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest

import waiting
from fakes import FakeGame, fake_platform
from test_host import Measuring, deep, plugin
from test_settings_window_tools import press
from leafpeek import cli
from leafpeek.desktop import Target
from leafpeek.host import web_page
from leafpeek.host.screen import SENT_KEPT
from leafpeek.host.targets import AppTargets
from leafpeek.overlay import Box, Button, Text
from leafpeek.tools import overlay as overlay_tool
from leafpeek.tools.overlay import Connected
from leafpeek.tools.overlay_sources import AppSource, Source, Trips, app_address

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


def texts_of(shapes):
    return [s.text for s in deep(shapes) if isinstance(s, (Text, Button))]


def boxes_of(shapes):
    """The plugins' boxes on the game: those of `tracker`, 30 by 40."""
    return [s for s in shapes if isinstance(s, Box) and (s.width, s.height) == (30, 40)]


def texts(canvas):
    return texts_of(canvas.shown[1])


def boxes(canvas):
    return boxes_of(canvas.shown[1])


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


# Steps 3 and 4: `AppSource`, views and messages over browser-app's own HTTP (spec D2, D3), lost and found again (D5)


class FakeHost:
    """What `web_page`'s server asks of a host: the view the test sets, and messages, refused with `refusing` when it is set."""

    def __init__(self, current):
        self.current, self.sent, self.refusing = current, queue.SimpleQueue(), None

    def view(self):
        return self.current

    def send(self, message):
        if self.refusing:
            raise ValueError(self.refusing)
        self.sent.put(message)


class Waits:
    """Stands in for `AppSource`'s waits, and records each number of seconds. The next `quick` waits return at once. Otherwise a
    wait of the interval (under a second) passes as it would, ending early at `stop`; a longer one (a wait before asking again),
    and any wait while `pause` holds, lasts until `release` or `stop`."""

    def __init__(self):
        self.seen, self.quick, self.paused = [], 0, False
        self._changed, self._wake, self.stopped = threading.Condition(), threading.Event(), threading.Event()

    def __call__(self, seconds):
        with self._changed:
            self.seen.append(seconds)
            self._changed.notify_all()
            if self.quick > 0:
                self.quick -= 1
                return self.stopped.is_set()
            hold = self.paused or seconds >= 1
        if not hold:
            return self.stopped.wait(seconds)
        if not self._wake.wait(30):  # a safety net: every test releases or stops it
            return True
        self._wake.clear()
        return self.stopped.is_set()

    def reach(self, count):
        """Waits until `count` waits have begun."""
        with self._changed:
            assert self._changed.wait_for(lambda: len(self.seen) >= count, 10), f"{count} waits began (seen: {self.seen})"

    def pause(self):
        """Holds the next wait, and returns once it has begun: the loop is then between two questions."""
        with self._changed:
            self.paused, count = True, len(self.seen) + 1
        self.reach(count)

    def release(self):
        self.paused = False
        self._wake.set()

    def stop(self):
        self.stopped.set()
        self._wake.set()

    def retries(self, after=0):
        """The waits before asking again (a second or more), from the `after`th wait on."""
        return [s for s in self.seen[after:] if s >= 1]


class Handed:
    """Counts the views `Connected` keeps, so that a test can wait for the next one."""

    def __init__(self):
        self.count, self._changed = 0, threading.Condition()

    def __call__(self, _view):
        with self._changed:
            self.count += 1
            self._changed.notify_all()

    def wait_for(self, count, seconds=10):
        """Returns how long it took for `count` views to be kept."""
        began = time.monotonic()
        with self._changed:
            assert self._changed.wait_for(lambda: self.count >= count, seconds), f"view {count} was handed (seen {self.count})"
        return time.monotonic() - began


class Running:
    """An `AppSource` for `port` at 127.0.0.1 with fake waits, drawn by a `Connected` on a fake canvas, with a fake clock."""

    def __init__(self, port, start=True, **given):
        self.waits, self.handed, self.now = Waits(), Handed(), [1000.0]
        self.source = AppSource(("127.0.0.1", port), wait=self.waits, clock=lambda: self.now[0], **given)
        self.canvas, platform = canvas_and_platform()
        self.opened = []
        self.connected = Connected(self.source, platform=platform, opener=lambda target, report: self.opened.append(target),
                                   clock=lambda: self.now[0])
        self.connected.handed = self.handed
        if start:
            self.connected.start()

    def draw(self):
        self.connected.overlay.step(0)
        return self.canvas.shown[1]

    def press(self, text):
        press(self.draw(), text)

    def close(self):
        self.waits.stop()  # first, so that a wait the test held ends as closing sets in
        self.connected.close()
        if self.connected._thread is not None:
            waiting.held(self.connected._thread, 10, "the source's thread ended")


@pytest.fixture
def app(data):
    """`web_page`'s real server for a fake host, at 127.0.0.1 on a port the system picks."""
    host = FakeHost(view(tracker()))
    server = web_page.listen(0)
    web_page.start(server, host)
    found = SimpleNamespace(host=host, server=server, port=server.server_port, servers=[server])
    yield found
    for one in found.servers:
        one.shutdown()
        one.server_close()


@pytest.fixture
def running():
    made = []

    def run(port, **given):
        made.append(Running(port, **given))
        return made[-1]

    yield run
    for one in made:
        one.close()


def test_the_view_is_asked_for_and_drawn_and_drawn_again_only_when_it_changes(app, running):
    """Criterion 2's first part."""
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    assert "EXP 5" in texts_of(overlay.draw()) and boxes_of(overlay.draw())
    app.host.current = view(tracker("EXP 6"))
    assert overlay.handed.wait_for(2) < 1
    assert "EXP 6" in texts_of(overlay.draw())
    asked = len(overlay.waits.seen)
    overlay.waits.reach(asked + 3)
    assert overlay.handed.count == 2 and set(overlay.waits.seen) == {0.1}  # the same text again is not handed


def test_a_press_is_posted_to_browser_app_as_its_page_posts_it(app, running):
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    overlay.press("Start")
    assert app.host.sent.get(timeout=10) == {"type": "click", "plugin": "Tracker", "id": "start"}


class Small(ThreadingHTTPServer):
    """A server of this file at 127.0.0.1 on a port the system picks, answering as its handler says; `release` ends what waits."""

    daemon_threads = True

    def __init__(self, handler):
        super().__init__(("127.0.0.1", 0), handler)
        self.release, self.posts, self.asked = threading.Event(), queue.SimpleQueue(), 0
        threading.Thread(target=self.serve_forever, daemon=True).start()

    def end(self):
        self.release.set()
        self.shutdown()
        self.server_close()


@pytest.fixture
def small():
    made = []

    def make(handler):
        made.append(Small(handler))
        return made[-1]

    yield make
    for server in made:
        server.end()


def answering(status=200, body=None, post=None):
    """A handler answering `/view` with `status` and `body` (the current view of `current` by default), and each POST as `post` does."""
    current = [json.dumps(view(tracker())).encode()]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self.server.asked += 1
            sent = body if body is not None else current[0]
            self.send_response(status)
            self.send_header("Content-Length", str(len(sent)))
            self.end_headers()
            self.wfile.write(sent)

        def do_POST(self):
            self.server.posts.put((dict(self.headers), self.rfile.read(int(self.headers["Content-Length"]))))
            if post == "never":
                waiting.held(self.server.release, 30, "the test released a message that is never answered")
                return
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()

    Handler.current = current
    return Handler


def test_a_message_carries_the_host_and_origin_browser_app_lets_in(small, running):
    server = small(answering())
    overlay = running(server.server_port)
    overlay.handed.wait_for(1)
    overlay.press("Start")
    headers, body = server.posts.get(timeout=10)
    port = server.server_port
    assert headers["Host"] == f"127.0.0.1:{port}" and headers["Origin"] == f"http://127.0.0.1:{port}"
    assert headers["Content-Type"] == "application/json" and json.loads(body) == {"type": "click", "plugin": "Tracker", "id": "start"}


def test_a_refused_message_is_logged_and_shown_and_views_keep_coming(app, running, caplog):
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    reported, shown = threading.Event(), overlay.source.report
    overlay.source.report = lambda text, tone: (shown(text, tone), reported.set())
    app.host.refusing = "No such setting."
    overlay.press("Start")
    waiting.held(reported, 10, "the refusal was reported")
    assert "No such setting." in " ".join(texts_of(overlay.draw()))
    assert any(r.levelname == "WARNING" and "No such setting." in r.getMessage() for r in caplog.records)
    app.host.current = view(tracker("EXP 7"))
    overlay.handed.wait_for(2)


def test_a_message_that_is_never_answered_does_not_hold_up_the_views(small, running):
    server = small(answering(post="never"))
    overlay = running(server.server_port)
    overlay.handed.wait_for(1)
    overlay.press("Start")
    server.posts.get(timeout=10)  # the message arrived, and is not answered
    server.RequestHandlerClass.current[0] = json.dumps(view(tracker("EXP 8"))).encode()
    assert overlay.handed.wait_for(2) < 1


def test_only_display_messages_are_sent(app, running, caplog):
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    overlay.source.send({"type": "input", "keys": "a"})
    assert any("input" in r.getMessage() for r in caplog.records)
    overlay.source.send({"type": "click", "plugin": "Tracker", "id": "start"})
    assert app.host.sent.get(timeout=10) == {"type": "click", "plugin": "Tracker", "id": "start"}
    assert app.host.sent.empty()


def card_and_boxes(shapes):
    return "EXP 5" in texts_of(shapes) or "Start" in texts_of(shapes) or bool(boxes_of(shapes))


def test_a_lost_connection_hides_what_would_mark_the_wrong_place_and_comes_back_by_itself(app, running, capsys):
    """Criterion 3."""
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    assert card_and_boxes(overlay.draw())
    overlay.waits.pause()
    app.server.shutdown()
    app.server.server_close()
    app.servers.remove(app.server)
    overlay.waits.quick = 4
    began = len(overlay.waits.seen)
    overlay.waits.release()
    overlay.waits.reach(began + 5)
    assert overlay.waits.retries(began) == [1, 2, 4, 5, 5]
    reason = "nothing answers on that port. Is leafpeek browser-app running?"
    notice = f"Reconnecting to LeafPeek at 127.0.0.1:{app.port}: {reason}"
    assert overlay.source.notices() == [(notice, "warning")]
    shapes = overlay.draw()
    assert not card_and_boxes(shapes) and "Settings" in texts_of(shapes) and "Reconnecting to LeafPeek" in " ".join(texts_of(shapes))
    assert capsys.readouterr().err.count(notice) == 1  # told once, not at each question
    # back on the same port, with the same host: drawn again, with no new overlay
    server = web_page.listen(app.port)
    web_page.start(server, app.host)
    app.servers.append(server)
    overlay.waits.release()
    overlay.handed.wait_for(2)
    assert card_and_boxes(overlay.draw()) and overlay.source.notices() == []
    assert f"LeafPeek at 127.0.0.1:{app.port} answers again." in capsys.readouterr().err
    # the next loss starts again at 1
    overlay.waits.pause()
    server.shutdown()
    server.server_close()
    app.servers.remove(server)
    began = len(overlay.waits.seen)
    overlay.waits.quick = 1
    overlay.waits.release()
    overlay.waits.reach(began + 2)
    assert overlay.waits.retries(began) == [1, 2]


def test_a_setting_changed_while_lost_is_not_sent_and_the_window_shows_the_host_s_value_again(app, running, caplog):
    caplog.set_level(logging.INFO, logger="leafpeek")
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    overlay.waits.pause()
    app.server.shutdown()
    app.server.server_close()
    app.servers.remove(app.server)
    overlay.waits.release()
    overlay.waits.reach(len(overlay.waits.seen) + 1)  # waiting to ask again, lost
    overlay.press("Settings")
    overlay.press("+")
    assert any("dropped" in r.getMessage() for r in caplog.records)
    server = web_page.listen(app.port)
    web_page.start(server, app.host)
    app.servers.append(server)
    overlay.waits.release()
    overlay.handed.wait_for(2)
    overlay.now[0] += SENT_KEPT + 1
    overlay.draw()
    assert overlay.connected._screen.text_size == 1.0 and app.host.sent.empty()


def test_a_refusal_is_not_asked_again(small, running):
    """Criterion 4: 403."""
    server = small(answering(status=403, body=b""))
    overlay = running(server.server_port)
    waiting.held(overlay.connected._thread, 10, "the source stopped asking")
    assert server.asked == 1 and overlay.waits.seen == []
    port = server.server_port
    assert overlay.source.notices() == [(f"LeafPeek at 127.0.0.1:{port} refused this overlay (403). Give --app the number address "
                                         "browser-app printed. It is not asked again until the overlay is started again.", "warning")]


@pytest.mark.parametrize("body", [b"hello", b'{"scale": 1}', b"[1, 2]", b'{"scale": true, "plugins": []}'])
def test_an_answer_that_is_not_a_view_is_not_leafpeek_s_page(small, running, body):
    """Criterion 4: 200 with text that is not a view."""
    overlay = running(small(answering(body=body)).server_port)
    overlay.waits.reach(1)
    assert overlay.source.notices()[0][0].endswith(": it answered, but not as LeafPeek's page does.")
    assert overlay.handed.count == 0


def test_a_server_that_closes_without_answering(small, running):
    """Criterion 4: a connection accepted and closed with no answer."""

    class Closing(BaseHTTPRequestHandler):
        def handle(self):
            pass

    overlay = running(small(Closing).server_port)
    overlay.waits.reach(1)
    assert "it closed the connection without answering: it was stopped, or it does not let this computer in" in overlay.source.notices()[0][0]


def test_before_the_first_view_the_dock_and_connecting_are_drawn(data, running):
    """Criterion 5's first part: the source is not started."""
    overlay = running(9, start=False)
    shapes = overlay.draw()
    assert "Settings" in texts_of(shapes) and overlay.source.notices() == [("Connecting to LeafPeek at 127.0.0.1:9", "info")]
    assert "Connecting to LeafPeek at 127.0.0.1:9" in " ".join(texts_of(shapes))


def test_without_pictures_the_cards_are_drawn_without_their_shapes_from_browser_app_only(app, running):
    """Criterion 5's second part."""
    app.host.current = view(tracker(), state="no_picture")
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    shapes = overlay.draw()
    assert "EXP 5" in texts_of(shapes) and not boxes_of(shapes)
    canvas, platform = canvas_and_platform()
    lines = Connected([json.dumps(view(tracker(), state="no_picture"))], io.StringIO(), platform)
    lines.read()
    lines.overlay.step(0)
    assert boxes_of(canvas.shown[1])


# Step 5: Configure opens browser-app's settings page (spec D7)


def test_configure_opens_browser_app_s_settings_page_in_this_computer_s_browser(data, running):
    """Criterion 6, through the overlay."""
    overlay = running(8770, start=False)
    overlay.press("Settings")
    overlay.press("Configure")
    assert overlay.opened == [Target("web", "http://127.0.0.1:8770/#/settings/core")]
    assert isinstance(overlay.source.targets(), AppTargets)


# Step 6: the `--app` option (spec D1, criterion 1, end to end)


class Recorded:
    """Stands in for `Connected`: records what it was made with and whether it ran."""

    made = []

    def __init__(self, *args, **kwargs):
        self.args, self.ran = args, False
        Recorded.made.append(self)

    def run(self):
        self.ran = True


@pytest.fixture
def no_connections(monkeypatch):
    """`Connected` and every way to open a connection, recorded and never used."""
    Recorded.made = []
    opened = []
    monkeypatch.setattr(overlay_tool, "Connected", Recorded)
    monkeypatch.setattr(socket, "create_connection", lambda *args, **kwargs: opened.append(args))
    monkeypatch.setattr(http.client.HTTPConnection, "connect", lambda self: opened.append(self.host))
    return opened


@pytest.mark.parametrize("text", ["pc.local:8770", "8.8.8.8", "[::1]:8770", "https://192.168.1.20:8770", "192.168.1.20:0",
                                  "192.168.1.20:70000", "", "192.168.1.20/view"])
def test_a_refused_address_stops_the_command_before_anything_opens(no_connections, capsys, text):
    assert cli.main(["overlay", "--app", text]) == 1
    out, err = capsys.readouterr()
    assert out == "" and err.count("\n") == 1 and err.startswith(f"leafpeek overlay cannot start: --app {text} ")
    assert Recorded.made == [] and no_connections == []


def test_an_address_starts_the_overlay_on_browser_app_there(no_connections, data):
    assert cli.main(["overlay", "--app", "http://192.168.1.20:8770/"]) == 0
    made = Recorded.made[0]
    assert made.ran and isinstance(made.args[0], AppSource) and made.args[0].address == ("192.168.1.20", 8770)
    assert no_connections == []  # nothing is asked until the overlay runs


def test_without_app_the_views_come_on_standard_input(no_connections, data, monkeypatch):
    stdin, stdout = io.StringIO(), io.StringIO()
    monkeypatch.setattr("sys.stdin", stdin)
    monkeypatch.setattr("sys.stdout", stdout)
    assert cli.main(["overlay"]) == 0
    assert Recorded.made[0].ran and Recorded.made[0].args[:2] == (stdin, stdout)


def test_the_help_names_app(capsys):
    with pytest.raises(SystemExit):
        cli.main(["overlay", "--help"])
    assert "--app ADDRESS" in capsys.readouterr().out


# Step 7: the development line (spec D8, criterion 7)


def test_the_minute_line_gives_the_trips_and_the_views_drawn_a_second():
    now = [500.0]
    trips = Trips(lambda: now[0])
    for ms in range(10, 101, 10):
        trips.trip(ms / 1000)
    for _ in range(25):
        trips.view()
    now[0] += 59.9
    assert trips.line(now[0]) is None  # nothing before the minute
    now[0] += 0.1
    assert trips.line(now[0]) == "overlay: request trip median 55 ms, 90th percentile 91 ms; 0.4 views drawn a second"
    trips.trip(0.02)
    now[0] += 60
    assert trips.line(now[0]) == "overlay: request trip median 20 ms, 90th percentile 20 ms; 0.0 views drawn a second"  # counted afresh
    now[0] += 60
    assert trips.line(now[0]) == "overlay: no question answered; 0.0 views drawn a second"


@pytest.mark.parametrize("development, printed", [("1", True), (None, False), ("0", False)])
def test_in_development_mode_the_overlay_prints_its_minute_line(app, running, monkeypatch, capsys, caplog, development, printed):
    caplog.set_level(logging.INFO, logger="leafpeek")
    if development is None:
        monkeypatch.delenv("LEAFPEEK_DEVELOPMENT", raising=False)
    else:
        monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", development)
    overlay = running(app.port)
    overlay.handed.wait_for(1)
    overlay.now[0] += 60
    overlay.waits.reach(len(overlay.waits.seen) + 2)  # a question asked after the minute, and its line told
    err = capsys.readouterr().err
    assert ("overlay: request trip median" in err) == printed
    assert any("overlay: request trip median" in r.getMessage() for r in caplog.records) == printed
