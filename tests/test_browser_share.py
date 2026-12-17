"""`leafpeek browser-share` and its readers: the game is shared once, and readers come and go."""

from __future__ import annotations

import http.client
import json
import re
import os
import socket
import struct
import subprocess
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np
import pytest
from test_status_bar import frame_with

import waiting
from leafpeek import look, platform
from leafpeek.engine.inputs import CaptureReason
from leafpeek.tools import browser_app, browser_share
from leafpeek.tools.browser_share import SharedInput, Share

PNG = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()


def picture(shade):
    return cv2.imencode(".png", np.full((40, 60, 3), shade, np.uint8))[1].tobytes()


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def share():
    one = Share(port=0)
    one.start()
    yield one
    one.stop()


def ask(share, method, path, body=b"", host=None, **headers):
    connection = http.client.HTTPConnection(share.address, timeout=10)
    connection.putrequest(method, path, skip_host=True)
    connection.putheader("Host", host or share.address)
    for name, value in {"Content-Length": str(len(body)), **headers}.items():
        connection.putheader(name.replace("_", "-"), value)
    connection.endheaders()
    connection.send(body)
    answer = connection.getresponse()
    return answer.status, dict(answer.getheaders()), answer.read()


def post(share, png, about=None, **headers):
    return ask(share, "POST", "/picture", png, Origin=f"http://{share.address}", X_About=json.dumps(about or {}), **headers)[0]


def latest(share, after=0, **headers):
    return ask(share, "GET", f"/latest?after={after}", X_LeafPeek="reader", **headers)


def free_port():
    """A port free a moment ago. Only `test_a_reader_follows_the_share_through_stops_and_restarts` uses it: its reader opens the
    share's address before the share runs, and the share is started again on the same port, so the system cannot choose the
    port at start. Everywhere else the program binds port 0 and says where (spec D8 of the test speed-up item)."""
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


def within(frames, seconds=10.0):
    """The next observation, or None after `seconds`, so a test fails rather than waiting for ever."""
    stopped = threading.Event()
    timer = threading.Timer(seconds, stopped.set)
    timer.start()
    try:
        return frames.next(stopped)
    finally:
        timer.cancel()


def until(condition, seconds=10.0):
    waiting.until(condition, seconds, "the program answered as waited for (it signals nothing a test could wait on)")
    return True


def readers(share, give=None, times=None):
    """Wraps `share.after`, where each reader's question waits for a newer picture, so that a test knows a reader is waiting:
    the threads answering the questions that came in, and an Event set at each. With `give` (a PNG), a picture is put first,
    as the page would send one, for the first `times` questions (all of them when None)."""
    entered, came, real = [], threading.Event(), share.after

    def after(number, wait):
        entered.append(threading.current_thread())
        if give is not None and (times is None or len(entered) <= times):
            share.put(give, {})
        came.set()
        return real(number, wait)

    share.after = after
    return entered, came


def output_of(child):
    """Reads a program's output to its end on a thread of the test's own, so that it never waits on a full pipe: the lines so far."""
    lines = []

    def read():
        for line in child.stdout:
            lines.append(line.decode("utf-8", "replace"))

    threading.Thread(target=read, daemon=True).start()
    return lines


def address_in(lines, before):
    """The address `host:port` after `before` in the first line holding it, once the program has written it."""
    waiting.until(lambda: any(before in line for line in lines), 30, f"the program wrote its address after {before!r}")
    line = next(line for line in lines if before in line)
    return re.search(re.escape(before) + r"([\d.]+:\d+)", line).group(1)


def test_a_picture_from_the_page_is_given_to_readers(share):
    assert post(share, PNG, {"format": "NV12", "browser": "B" * 500, "secret": "x"}) == 204
    status, headers, body = latest(share)
    about = json.loads(headers["X-About"])
    assert status == 200 and body == PNG and headers["X-Number"] == "1" and headers["X-Share"] == share.id
    assert about == {"format": "NV12", "browser": "B" * 200}  # parsed, only its known fields, each cut to 200 characters
    post(share, PNG, {"again": True})
    assert json.loads(latest(share, 1)[1]["X-About"]) == {"again": True}
    post(share, PNG, {"again": "False"})
    assert json.loads(latest(share, 2)[1]["X-About"]) == {"again": False}


def test_a_reader_waits_for_a_newer_picture_and_gets_it_as_soon_as_it_arrives(share, monkeypatch):
    """WAIT is lowered to 0.5 s; the second picture is sent once the reader's question is waiting, as it would arrive then."""
    monkeypatch.setattr(browser_share, "WAIT", 0.5)
    post(share, picture(1))
    started = time.monotonic()
    status, headers, _ = latest(share, after=1)
    assert status == 204 and 0.45 < time.monotonic() - started < 0.5 + 1 and headers["X-Share"] == share.id
    _, came = readers(share)
    asked = []
    question = threading.Thread(target=lambda: asked.append((latest(share, after=1), time.monotonic())))
    question.start()
    assert came.wait(10), "the reader's question did not reach the share"
    sent = time.monotonic()
    post(share, picture(2))
    waiting.held(question, 10, "question ended")
    (status, headers, body), answered = asked[0]
    assert status == 200 and headers["X-Number"] == "2" and body == picture(2) and answered - sent < 0.5 - 0.05  # not at WAIT


def test_an_old_picture_is_never_given(monkeypatch):
    monkeypatch.setattr(browser_share, "WAIT", 0.2)  # how long the question waits for a newer one is not what is tested
    clock = Clock()
    share = Share(port=0, clock=clock)
    share.start()
    try:
        post(share, picture(1))
        clock.now += browser_share.FRESH + 0.1
        assert latest(share)[0] == 204
    finally:
        share.stop()


def test_the_page_is_served_only_to_its_own_address(share):
    status, _, page = ask(share, "GET", "/")
    assert status == 200 and b"getDisplayMedia" in page and b"/done" not in page
    assert ask(share, "GET", "/", host="evil.example")[0] == 403


def test_the_look_is_served_to_its_own_address(share):
    status, headers, body = ask(share, "GET", "/look.css")  # with no X-LeafPeek header, as a page's stylesheet link sends
    assert status == 200 and headers["Content-Type"] == "text/css; charset=utf-8"
    assert body == look.text("look.css").encode("utf-8")
    assert body == Path(look.__file__).with_name("look.css").read_bytes().replace(b"\r\n", b"\n")
    assert ask(share, "GET", "/look.css", host="evil.example")[0] == 403


def test_the_look_is_read_at_each_request(share, monkeypatch):
    """Two requests with the look changed between them: a server that kept the first answer would give it again."""
    monkeypatch.setattr(look, "text", lambda name: "/* first */")
    assert ask(share, "GET", "/look.css")[2] == b"/* first */"
    monkeypatch.setattr(look, "text", lambda name: "/* changed */")
    assert ask(share, "GET", "/look.css")[2] == b"/* changed */"


def test_the_page_links_the_look():
    page = browser_share.PAGE.read_text(encoding="utf-8")
    link = '<link rel="stylesheet" href="/look.css">'
    assert page.count(link) == 1 and page.index(link) < page.index("<style>")


def test_the_page_has_no_colour_of_its_own():
    page = browser_share.PAGE.read_text(encoding="utf-8")
    assert not re.findall(r"#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b", page)
    assert not re.findall(r"(?:rgba?|hsla?)\(", page, re.IGNORECASE)
    defined = set(re.findall(r"^\s*(--[\w-]+):", look.text("look.css"), re.MULTILINE))
    named = set(re.findall(r"var\((--[\w-]+)\)", page))
    assert named and named <= defined, named - defined


@pytest.mark.parametrize("change", ["host", "origin", "no_origin", "not_png", "reader_without_header", "options"])
def test_what_is_not_its_own_is_refused(share, change):
    if change == "host":
        status = ask(share, "POST", "/picture", PNG, host="evil.example", Origin=f"http://{share.address}")[0]
    elif change == "origin":
        status = ask(share, "POST", "/picture", PNG, Origin="http://evil.example")[0]
    elif change == "no_origin":
        status = ask(share, "POST", "/picture", PNG)[0]
    elif change == "not_png":
        status = post(share, b"GIF89a" + PNG)
    elif change == "reader_without_header":
        post(share, PNG)
        status = ask(share, "GET", "/latest?after=0")[0]
    else:  # a web page of another site would have to be allowed to send X-LeafPeek first
        status = ask(share, "OPTIONS", "/latest?after=0", Origin="http://evil.example", Access_Control_Request_Headers="x-leafpeek")[0]
    assert 400 <= status < 600 and status != 204
    if change != "reader_without_header":
        assert latest(share)[0] == 204  # nothing was taken


def test_the_app_reads_the_share_s_pictures_as_a_browser_s(share, tmp_path):
    host = browser_app.host_for(tmp_path, tmp_path, share.address)
    host.start()
    try:
        post(share, PNG)
        until(lambda: host.engine.state.areas())
        assert all(area.browser for area in host.engine.state.areas().values())
        assert host.view()["picture"]  # what the plugins page shows
    finally:
        host.stop()


def test_a_reader_follows_the_share_through_stops_and_restarts():
    clock = Clock()
    port = free_port()
    frames = SharedInput(f"127.0.0.1:{port}", clock=clock)
    frames.open()  # before the share runs
    try:
        share = Share(port=port)
        share.start()
        for shade in range(1, 4):
            post(share, picture(shade))
            seen = within(frames)
            assert int(seen.pixels[0, 0, 0]) == shade
        share.stop()
        clock.now += 4
        assert within(frames).reason is CaptureReason.STREAM_LOST
        share = Share(port=port)  # numbers from 1 again
        share.start()
        post(share, picture(9))
        seen = within(frames)
        assert seen is not None and seen.pixels is not None and int(seen.pixels[0, 0, 0]) == 9
        share.stop()
    finally:
        started = time.monotonic()
        frames.close()
        assert time.monotonic() - started < (browser_share.WAIT + 2) / 2  # it did not wait out its reader's question


def test_a_reader_stopped_or_killed_does_not_trouble_the_share(share, monkeypatch):
    monkeypatch.setattr(browser_share, "WAIT", 0.2)  # the killed reader's question is answered, into nothing, after WAIT
    post(share, picture(1))
    first = SharedInput(share.address)
    first.open()
    assert int(within(first).pixels[0, 0, 0]) == 1
    first.close()
    _, came = readers(share)
    killed = subprocess.Popen([sys.executable, "-c", f"""
import http.client
c = http.client.HTTPConnection("{share.address}")
c.request("GET", "/latest?after=1", headers={{"X-LeafPeek": "reader"}})
c.getresponse()"""])
    assert came.wait(10), "the reader's question did not reach the share"  # waiting for a newer picture
    killed.kill()
    killed.wait(10)
    post(share, picture(2))
    second = SharedInput(share.address)
    second.open()
    try:
        assert int(within(second).pixels[0, 0, 0]) == 2
    finally:
        second.close()


def test_the_app_writes_only_in_its_own_folder_and_saves_when_asked_to_stop(share, tmp_path):
    (tmp_path / "plugins").mkdir()
    (tmp_path / "mine.txt").write_text("the owner's", encoding="utf-8")
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    readers(share, PNG)  # as the page does: a picture for each question
    app = platform.processes().start([sys.executable, "-m", "leafpeek", "browser-app", "--port", "0", "--share", share.address],
                                     env={**os.environ, "LEAFPEEK_DATA": str(tmp_path)}, stdout=subprocess.PIPE,
                                     stderr=subprocess.DEVNULL, stoppable=True)
    try:
        own = address_in(output_of(app), "The plugins are at http://")  # the system chose the port

        def view():
            try:
                connection = http.client.HTTPConnection(own, timeout=2)
                connection.request("GET", "/view")
                answer = connection.getresponse()
                return answer.status == 200 and json.loads(answer.read())
            except OSError:
                return False

        until(lambda: (view() or {}).get("picture"), 20)
        connection = http.client.HTTPConnection(own, timeout=5)
        connection.request("POST", "/send", json.dumps({"type": "click", "plugin": "progression_tracker", "id": "Start session"}),
                           {"Origin": f"http://{own}"})
        assert connection.getresponse().status == 204
        until(lambda: "Pause" in json.dumps(view() or {}), 20)  # the plugin took the click: its session has started
        app.ask_to_stop()
        assert app.wait(10) == 0
    finally:
        app.end_all()
        app.wait(10)
    after = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*"))
    assert [p for p in after if p not in before and p.parts[0] != "browser-app"] == []
    assert (tmp_path / "mine.txt").read_text(encoding="utf-8") == "the owner's"
    assert (tmp_path / "browser-app/plugin-data/progression_tracker/current.json").exists()  # the plugins had their time to save


def test_a_reader_that_drops_its_connection_mid_answer_prints_nothing(share, capsys):
    """Windows reports it as a reset connection (WinError 10054), POSIX as a broken pipe or a reset: both are ordinary."""
    post(share, picture(1))
    entered, came = readers(share)
    host, port = share.address.split(":")
    reader = socket.create_connection((host, int(port)), timeout=5)
    reader.sendall(f"GET /latest?after=1 HTTP/1.1\r\nHost: {share.address}\r\nX-LeafPeek: reader\r\n\r\n".encode())
    assert came.wait(10), "the reader's question did not reach the share"  # waiting for a newer picture
    reader.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("HH" if os.name == "nt" else "ii", 1, 0))  # gone at once, with a reset
    reader.close()
    post(share, picture(2))  # the share now answers the reader that went
    waiting.held(entered[0], 10, "the thread that answered the reader that went ended")  # whatever it printed, it has printed
    assert "Traceback" not in capsys.readouterr().err


def test_the_share_stops_cleanly_when_asked_to_stop(tmp_path):
    """Review round 1, fix 3: browser-share's own stop, through StopRequests. BROWSER names a program that opens nothing."""
    browser = "cmd /c rem %s" if os.name == "nt" else "true %s"
    share = platform.processes().start([sys.executable, "-m", "leafpeek", "browser-share", "--port", "0"],
                                       env={**os.environ, "BROWSER": browser, "LEAFPEEK_DATA": str(tmp_path), "PYTHONUNBUFFERED": "1"},
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stoppable=True)
    try:
        address = address_in(output_of(share), "Open http://")  # written once its stop handler is in place and it answers
        connection = http.client.HTTPConnection(address, timeout=10)
        connection.request("GET", "/")
        assert connection.getresponse().status == 200
        share.ask_to_stop()
        assert share.wait(10) == 0
    finally:
        share.end_all()
        share.wait(10)


def test_a_second_share_on_the_same_port_is_refused():
    """The port-checks item, criterion 6: on Windows SO_REUSEADDR would let a second share take the port without a word."""
    first = Share(port=0)
    try:
        with pytest.raises(OSError):
            Share(port=first.server.server_port).server.server_close()
    finally:
        first.server.server_close()


class _Stops:
    """A stand-in for platform.stop_requests(), recording its calls."""

    def __init__(self, calls):
        self.calls = calls

    def handle(self, on_stop):
        self.calls.append("handle")

    def ignore(self):
        self.calls.append("ignore")


@pytest.fixture
def started(monkeypatch):
    """What browser-share starts: the browser it opens and its stop handler (neither real here)."""
    calls = []
    monkeypatch.setattr(browser_share.webbrowser, "open", lambda url, *a, **k: calls.append(("open", url)))
    monkeypatch.setattr(browser_share.platform, "stop_requests", lambda: calls.append("stop_requests") or _Stops(calls))
    return calls


@pytest.mark.parametrize("port", [70000, 65536, -1])
def test_a_port_out_of_range_is_one_line_and_starts_nothing(started, capsys, port):
    """The port-checks item, criteria 1 and 3."""
    import argparse

    assert browser_share._run(argparse.Namespace(port=port)) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "65535" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not started


def test_a_port_in_use_is_one_line_and_starts_nothing(started, capsys):
    """The port-checks item, criteria 2 and 3."""
    import argparse

    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        port = other.getsockname()[1]
        assert browser_share._run(argparse.Namespace(port=port)) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "--port" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not started


def _app_untouched(data_folder):
    return not data_folder.exists() or not any(data_folder.iterdir())


@pytest.mark.parametrize("port", [70000, 65536, -1])
def test_the_app_s_port_out_of_range_is_one_line_and_starts_nothing(data_folder, monkeypatch, capsys, port):
    """The port-checks item, criteria 1 and 3: no host starts, and nothing is written in the data folder."""
    import argparse

    starts = []
    monkeypatch.setattr(browser_app.Host, "start", lambda self: starts.append(self))
    assert browser_app._run(argparse.Namespace(port=port, share="127.0.0.1:1")) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "65535" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not starts and _app_untouched(data_folder)


def test_the_app_s_port_in_use_is_one_line_and_starts_nothing(data_folder, monkeypatch, capsys):
    """The port-checks item, criteria 2 and 3."""
    import argparse

    starts = []
    monkeypatch.setattr(browser_app.Host, "start", lambda self: starts.append(self))
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        port = other.getsockname()[1]
        assert browser_app._run(argparse.Namespace(port=port, share="127.0.0.1:1")) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "--port" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not starts and _app_untouched(data_folder)
