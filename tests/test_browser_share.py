"""`leafpeek browser-share` and its readers: the game is shared once, and readers come and go."""

from __future__ import annotations

import http.client
import json
import queue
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
from test_host import buttons
from test_status_bar import frame_with
from test_web_page import MIXED, REFUSED_NAMES, as_peer, closed_without_answer, named, refused_before_the_body, short_post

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


@pytest.fixture
def short_questions(monkeypatch):
    """A reader's question waits 0.1 s for a newer picture instead of 2 s. For tests that only wait such a question out: one asked
    after the fact to show that nothing was taken, or the one a closed reader leaves behind, whose thread ends with it."""
    monkeypatch.setattr(browser_share, "WAIT", 0.1)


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


def until(condition, seconds=10.0, what="the program answered as waited for"):
    """`what` says what is waited for, so that a failure of a test with several waits says which one it was."""
    waiting.until(condition, seconds, f"{what} (it signals nothing a test could wait on)")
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


def test_the_page_s_timings_are_kept(share):
    """The picture rate item, D4: how the page sent a picture, for reading the pace from a reader."""
    told = {"worker": True, "visible": "hidden", "frame_gap_ms": 40, "draw_ms": 3, "png_ms": 110, "send_ms": 21, "other": 1}
    post(share, PNG, told)
    assert json.loads(latest(share)[1]["X-About"]) == {"worker": True, "visible": "hidden", "frame_gap_ms": "40", "draw_ms": "3",
                                                        "png_ms": "110", "send_ms": "21"}
    post(share, PNG, {"worker": "true"})
    assert json.loads(latest(share, 1)[1]["X-About"]) == {"worker": False}


def test_a_reader_behind_gets_the_newest_picture(share):
    for shade in range(1, 6):
        post(share, picture(shade))
    status, headers, body = latest(share, after=1)
    assert status == 200 and headers["X-Number"] == "5" and body == picture(5)


def test_a_reader_slower_than_the_share_reads_the_newest_picture(share):
    """The picture rate item, D5: pictures that arrive while the engine reads wait one deep, the newest replacing the older."""
    frames = SharedInput(share.address)
    handed = threading.Semaphore(0)
    submit = frames._frames.submit
    frames._frames.submit = lambda pixels, **told: (submit(pixels, **told), handed.release())
    frames.open()
    try:
        post(share, picture(1))
        assert handed.acquire(timeout=10)
        assert int(within(frames).pixels[0, 0, 0]) == 1
        for shade in (2, 3, 4):  # the engine is busy with picture 1 meanwhile: it asks for no picture
            post(share, picture(shade))
            assert handed.acquire(timeout=10)
        assert int(within(frames).pixels[0, 0, 0]) == 4
        assert frames._frames._waiting.empty()
    finally:
        frames.close()


def test_a_picture_is_handed_on_as_sent_again_only_when_it_is_the_one_handed_on_last(share, short_questions):
    """The repeated-picture item: the page's "again" mark, and the very PNG this reader handed on last. A picture sent again after
    one this reader skipped, or a new picture with the same pixels, is a new look at the game."""
    post(share, picture(1))
    post(share, picture(1), {"again": True})  # the reader was not reading yet: it never saw the first
    frames = SharedInput(share.address)
    frames.open()
    try:
        assert not within(frames).again
        post(share, picture(1), {"again": True})
        assert within(frames).again
        post(share, picture(1))  # a new picture from the page that happens to be alike
        assert not within(frames).again
        post(share, picture(2), {"again": True})  # marked, but not the picture handed on last
        assert not within(frames).again
    finally:
        frames.close()


def test_a_reader_waits_for_a_newer_picture_and_gets_it_as_soon_as_it_arrives(share, monkeypatch):
    """The second picture is sent once the reader's question is waiting, as it would arrive then. WAIT is 0.5 s for the question
    that gets no picture: the share must give it that wait and no other, and a busy computer has 4.5 s more to answer. It is 6 s
    for the one that gets the second: a busy computer then has 3 s to answer, and an answer that came only at the end of WAIT is
    still told from one that came with the picture."""
    monkeypatch.setattr(browser_share, "WAIT", 0.5)
    post(share, picture(1))
    waits, after = [], share.after
    with monkeypatch.context() as patched:
        patched.setattr(share, "after", lambda number, wait: waits.append(wait) or after(number, wait))
        started = time.monotonic()
        status, headers, _ = latest(share, after=1)
        took = time.monotonic() - started
    assert status == 204 and waits == [0.5] and 0.45 < took < 5 and headers["X-Share"] == share.id
    monkeypatch.setattr(browser_share, "WAIT", 6.0)
    _, came = readers(share)
    asked = []
    question = threading.Thread(target=lambda: asked.append((latest(share, after=1), time.monotonic())))
    question.start()
    assert came.wait(10), "the reader's question did not reach the share"
    sent = time.monotonic()
    post(share, picture(2))
    waiting.held(question, 10, "question ended")
    (status, headers, body), answered = asked[0]
    assert status == 200 and headers["X-Number"] == "2" and body == picture(2) and answered - sent < 6 / 2  # not at WAIT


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


def test_the_page_and_a_picture_are_taken_as_localhost(share):
    """The localhost item, criteria 1 and 2. The picture is then read through 127.0.0.1, the readers' address."""
    port = share.server.server_port
    for host in (f"localhost:{port}", f"LocalHost:{port}"):
        assert ask(share, "GET", "/", host=host)[0] == 200
    assert ask(share, "POST", "/picture", PNG, host=f"localhost:{port}", Origin=f"http://localhost:{port}", X_About="{}")[0] == 204
    status, _, body = latest(share)
    assert status == 200 and body == PNG


@pytest.mark.parametrize("name", REFUSED_NAMES)
def test_every_other_name_is_refused(share, name, monkeypatch):
    """The localhost item, criterion 3: a GET, and a POST whose Origin is the same name (a rebinding pair)."""
    monkeypatch.setattr(browser_share, "WAIT", 0.1)  # how long `latest` waits for a picture before its 204 is not what is tested
    name = named(name, share.server.server_port)
    assert ask(share, "GET", "/", host=name)[0] == 403
    assert refused_before_the_body(share.address, "/picture", name, f"http://{name}", len(PNG)) == 403
    assert latest(share)[0] == 204  # nothing was taken


@pytest.mark.parametrize("host, origin", MIXED)
def test_an_origin_that_is_not_the_page_its_host_names_is_refused(share, host, origin, monkeypatch):
    """The localhost item, criterion 3."""
    monkeypatch.setattr(browser_share, "WAIT", 0.1)  # how long `latest` waits for a picture before its 204 is not what is tested
    port = share.server.server_port
    assert refused_before_the_body(share.address, "/picture", named(host, port), named(origin, port), len(PNG)) == 403
    assert latest(share)[0] == 204  # nothing was taken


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
def test_what_is_not_its_own_is_refused(share, short_questions, change):
    if change in ("host", "origin", "no_origin"):  # refused before the body is read, so none is sent (it would race the close)
        status = refused_before_the_body(share.address, "/picture", "evil.example" if change == "host" else share.address,
                                         {"host": f"http://{share.address}", "origin": "http://evil.example", "no_origin": None}[change],
                                         len(PNG))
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


def test_the_app_reads_the_share_s_pictures_as_a_browser_s(share, short_questions, tmp_path):
    host = browser_app.host_for(tmp_path, tmp_path, share.address)
    host.start()
    try:
        post(share, PNG)
        until(lambda: host.engine.state.areas())
        assert all(area.browser for area in host.engine.state.areas().values())
        assert host.view()["picture"]  # what the plugins page shows
    finally:
        host.stop()


@pytest.mark.parametrize("damaged", [False, True], ids=["whole", "damaged"])
def test_the_app_names_what_leafpeek_run_learned_and_changes_nothing_in_its_folder(share, short_questions, tmp_path, damaged):
    from chrome_like import through_browser
    from test_learning import inventory_with, made
    from leafpeek.builtin import slots
    from leafpeek.tables.seen import SeenItems

    learned, seen = tmp_path / "items", SeenItems(tmp_path / "items")
    seen.picture(slots.fingerprint(made(1)), made(1), "Odd Leaf")
    seen.save()
    if damaged:
        (learned / "seen.json").write_text('{"names": {"Half', encoding="utf-8")
    files = lambda: {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in learned.iterdir()}  # noqa: E731
    before = files()
    png = cv2.imencode(".png", through_browser(inventory_with(made(1))))[1].tobytes()
    host = browser_app.host_for(tmp_path, tmp_path, share.address)
    host.start()
    try:
        post(share, png)
        until(lambda: "inventory" in host.engine.state.snapshot())
        post(share, png)
        (slot,) = [s for s in host.engine.state.snapshot()["inventory"].value.slots if not s.empty]
        assert (slot.name, slot.covered) == ((None, False) if damaged else ("Odd Leaf", None))
    finally:
        host.stop()
    assert files() == before
    assert not list((tmp_path / "browser-app").rglob("*.png"))  # nothing is learned from a browser's picture


def test_a_reader_follows_the_share_through_stops_and_restarts(short_questions, monkeypatch):
    clock = Clock()
    port = free_port()
    frames = SharedInput(f"127.0.0.1:{port}", clock=clock)
    frames.retry = 0.05  # seconds between questions while the share is stopped: 1 outside the tests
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
        monkeypatch.setattr(browser_share, "WAIT", 6.0)
        _, came = readers(share)
        assert came.wait(10), "the reader asked no further question"
        started = time.monotonic()
        frames.close()
        assert time.monotonic() - started < browser_share.WAIT / 2  # it did not wait out its reader's question
        share.put(picture(10), {})  # ends that question, and with it the reader's thread
        share.stop()
    finally:
        frames.close()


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
                connection = http.client.HTTPConnection(own, timeout=10)
                connection.request("GET", "/view")
                answer = connection.getresponse()
                return answer.status == 200 and json.loads(answer.read())
            except OSError:
                return False

        def tracker_buttons():
            return next((buttons(p) for p in (view() or {}).get("plugins", ()) if p["name"] == "progression_tracker"), [])

        until(lambda: (view() or {}).get("picture"), 20, "the app's page had the first picture")
        # As a person would: a click on a button the plugin has not drawn yet is taken (204) and then does nothing.
        until(lambda: tracker_buttons() == ["Start session"], 20, "the app's page showed the tracker's Start session button")
        connection = http.client.HTTPConnection(own, timeout=10)
        connection.request("POST", "/send", json.dumps({"type": "click", "plugin": "progression_tracker", "id": "Start session"}),
                           {"Origin": f"http://{own}"})
        assert connection.getresponse().status == 204
        until(lambda: tracker_buttons() == ["Pause", "End", "Not now"], 20, "the tracker took the click and its session started")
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
    reader = socket.create_connection((host, int(port)), timeout=10)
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

    assert browser_share._run(argparse.Namespace(port=port, network=None)) == 1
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
        assert browser_share._run(argparse.Namespace(port=port, network=None)) == 1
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
    assert browser_app._run(argparse.Namespace(port=port, share="127.0.0.1:1", network=None)) == 1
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
        assert browser_app._run(argparse.Namespace(port=port, share="127.0.0.1:1", network=None)) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "--port" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not starts and _app_untouched(data_folder)


def test_a_picture_shorter_than_its_length_is_closed_without_an_answer(share):
    """Criterion 4 of the short-body item: closed with nothing sent back, no picture taken, and the page still answers."""
    share.server.idle = 0.5  # read at each connection the server accepts
    port = share.server.server_port
    assert closed_without_answer(port, short_post(port, "/picture", b"\x89PNG\r\n\x1a\n")) == b""
    share.server.idle = 10
    assert ask(share, "GET", "/")[0] == 200
    assert share.arrived == 0


# The home-network item, D9: browser-app says why it cannot read the share.

import errno

ELSEWHERE = "192.168.1.10:8772"
REFUSED_THERE = (f"Reading the share at {ELSEWHERE}: nothing answers on that port. Is leafpeek browser-share running there, with "
                 "--network naming this computer?")
TIMED_OUT = (f"Reading the share at {ELSEWHERE}: no answer in 4 seconds. The address may be wrong, or that computer's firewall keeps "
             "the connection out (on Windows the network must be Private and Python allowed; docs/displays.md).")
AGAIN = f"Reading the share at {ELSEWHERE}: it answers again."
CLOSED_THERE = (f"Reading the share at {ELSEWHERE}: the share closed the connection without answering: it was stopped, or it does not "
                "let this computer in (start it with --network and this computer's address).")


def _remote_disconnected():
    """What the real `latest` raises when the share reads the question and closes the connection without answering."""
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        listener.listen()

        def close_unanswered():
            connection, _ = listener.accept()
            with connection:
                connection.settimeout(10)
                came = b""
                while b"\r\n\r\n" not in came and (part := connection.recv(4096)):
                    came += part

        closer = threading.Thread(target=close_unanswered)
        closer.start()
        try:
            browser_share.latest(f"127.0.0.1:{listener.getsockname()[1]}", 0, timeout=10)
        except OSError as error:
            return error
        finally:
            waiting.held(closer, 10, "the thread that closed the question unanswered ended")
    raise AssertionError("the share's question was answered")


def test_a_closed_connection_is_wrapped_as_the_standard_library_has_it():
    error = _remote_disconnected()
    assert type(error) is OSError and isinstance(error.__cause__, http.client.RemoteDisconnected)


@pytest.mark.parametrize("make, reason", [
    (lambda: browser_share.Answered(403), "it refused this reader (403). Give --share the number address that browser-share printed, not a name."),
    (lambda: browser_share.Answered(500), "it answered 500."),
    (lambda: ConnectionRefusedError(errno.ECONNREFUSED, "refused"), REFUSED_THERE.split(": ", 1)[1]),
    (_remote_disconnected, CLOSED_THERE.split(": ", 1)[1]),
    (lambda: ConnectionResetError(errno.ECONNRESET, "reset"), CLOSED_THERE.split(": ", 1)[1]),
    (lambda: TimeoutError("timed out"), TIMED_OUT.split(": ", 1)[1]),
    (lambda: OSError(errno.EHOSTUNREACH, "No route to host"), "this computer finds no way to that address. It may be wrong or on "
     "another network; on a Mac, allow Local Network for the terminal (docs/displays.md)."),
    (lambda: OSError(errno.ENETUNREACH, "Network is unreachable"), "this computer finds no way to that address. It may be wrong or on "
     "another network; on a Mac, allow Local Network for the terminal (docs/displays.md)."),
    (lambda: socket.gaierror(socket.EAI_NONAME, "nodename nor servname provided"), "the name could not be found. Give the number "
     "address that browser-share printed."),
    (lambda: ValueError("odd"), "odd."),
])
def test_each_reason_reading_fails_has_its_line(make, reason):
    assert browser_share.why(make(), ELSEWHERE, browser_share.WAIT + 2) == f"Reading the share at {ELSEWHERE}: {reason}"


def test_on_this_computer_the_lines_do_not_ask_for_network():
    """Build instruction 2 of plan review round 2: --network is named only when the share is on another computer."""
    for here in ("127.0.0.1:8772", "localhost:8772"):
        assert (browser_share.why(ConnectionRefusedError(), here, 4.0) ==
                f"Reading the share at {here}: nothing answers on that port. Is leafpeek browser-share running?")
        assert (browser_share.why(ConnectionResetError(), here, 4.0) ==
                f"Reading the share at {here}: the share closed the connection without answering: it was stopped.")


def test_the_share_s_refusal_is_an_os_error_as_before():
    refused = browser_share.Answered(403)
    assert isinstance(refused, OSError) and refused.status == 403 and str(refused) == "the share answered 403"


class _Answers:
    """A stand-in for `latest`: raises or answers from `steps` in turn; on the call after the last, it sets `done` and waits until
    the input is closed (so the reader neither spins nor is read before it has dealt with the last step)."""

    def __init__(self, steps):
        self.steps, self.done, self.frames = list(steps), threading.Event(), None

    def __call__(self, address, after, timeout=None):
        if self.steps:
            step = self.steps.pop(0)
            if isinstance(step, BaseException):
                raise step
            return step
        self.done.set()
        waiting.held(self.frames._closed, 10, "the input was closed")
        raise ConnectionRefusedError("closed")


SEQUENCE = [ConnectionRefusedError(), ConnectionRefusedError(), TimeoutError(), ("share", 0, b"", {}), ConnectionRefusedError()]


def _follow(monkeypatch, tell):
    answers = _Answers(SEQUENCE)
    monkeypatch.setattr(browser_share, "latest", answers)
    monkeypatch.setattr(SharedInput, "retry", 0)
    frames = SharedInput(ELSEWHERE, tell=tell)
    answers.frames = frames
    frames.open()
    try:
        assert answers.done.wait(10)
    finally:
        frames.close()


def test_the_reader_tells_each_new_reason_once_and_when_it_reads_again(monkeypatch):
    """Criterion 10."""
    told = []
    _follow(monkeypatch, told.append)
    assert told == [REFUSED_THERE, TIMED_OUT, AGAIN, REFUSED_THERE]


def test_without_tell_the_reader_says_nothing(monkeypatch, capfd):
    _follow(monkeypatch, None)
    assert capfd.readouterr() == ("", "")


def test_an_error_in_tell_does_not_end_the_reader(monkeypatch):
    calls = []

    def broken(line):
        calls.append(line)
        raise RuntimeError("broken")

    _follow(monkeypatch, broken)
    assert calls == [REFUSED_THERE, TIMED_OUT, AGAIN, REFUSED_THERE]


def test_a_failure_after_closing_tells_nothing(monkeypatch):
    """Implement round 2: a question that fails once the input is closed (closing cut it off, or the share went away just then)
    is not a reason to tell. The stand-in waits until the input is closed, then fails with a reason not told before."""
    asked, threads, told = threading.Event(), [], []
    frames = None

    def answers(address, after, timeout=None):
        threads.append(threading.current_thread())
        asked.set()
        waiting.held(frames._closed, 10, "the input was closed")
        raise TimeoutError()

    monkeypatch.setattr(browser_share, "latest", answers)
    monkeypatch.setattr(SharedInput, "retry", 0)
    frames = SharedInput(ELSEWHERE, tell=told.append)
    frames.open()
    assert asked.wait(10)
    frames.close()
    waiting.held(threads[0], 10, "the reader's thread ended")
    assert told == [] and len(threads) == 1


def test_a_picture_that_was_cut_off_is_not_kept(share):
    """The page gives up a picture on its way when sharing stops."""
    share.put(PNG, {})
    with socket.create_connection(("127.0.0.1", share.server.server_port), 10) as connection:
        host = f"127.0.0.1:{share.server.server_port}"
        connection.sendall(f"POST /picture HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\nContent-Length: {len(PNG)}\r\n\r\n".encode() + PNG[:len(PNG) // 2])
        connection.shutdown(socket.SHUT_WR)
        assert connection.recv(100) == b""
    assert share.after(0, 0)[:2] == (1, PNG)


class _Questions:
    """A stand-in for `latest`, whose questions wait until the test answers them: `asked` gives each one as it is asked."""

    def __init__(self, monkeypatch):
        self.asked, self._last = queue.SimpleQueue(), []
        monkeypatch.setattr(browser_share, "latest", self)

    def __call__(self, address, after, timeout=None):
        answer = queue.SimpleQueue()
        self._last.append(answer)
        self.asked.put((threading.current_thread(), answer))
        if (found := answer.get(timeout=20)) is None:
            raise ConnectionRefusedError
        return found

    def end(self):
        for answer in self._last:
            answer.put(None)


@pytest.mark.parametrize("closed", [True, False], ids=["closed and opened again", "opened twice"])
def test_a_question_from_before_the_input_was_opened_again_hands_nothing_on(monkeypatch, closed):
    """Else two threads would hand pictures to the engine for as long as the input is open."""
    questions, told = _Questions(monkeypatch), []
    frames = SharedInput(ELSEWHERE, tell=told.append)
    frames.open()
    try:
        old, its = questions.asked.get(timeout=10)
        if closed:
            frames.close()
        frames.open()
        new, the_new_one_s = questions.asked.get(timeout=10)
        its.put(("share", 7, picture(70), {"browser": "Chrome on MacIntel"}))
        assert old is not new and _ended(old, 10), "the thread from before still reads the share"
        assert frames._frames.poll() is None and frames.pictures_from is None and told == []
        the_new_one_s.put(("share", 8, picture(80), {"browser": "Chrome on Win32"}))
        assert questions.asked.get(timeout=10)[0] is new
        assert frames._frames.poll().pixels[0, 0, 0] == 80 and frames.pictures_from == "windows"
    finally:
        frames.close()
        questions.end()


def test_a_picture_that_is_just_handed_on_when_the_input_closes_is_not_mixed_with_the_next_one_s(monkeypatch):
    """`close` ends while no picture is half handed on: its system, its kind of share and its pixels belong together."""
    questions, handing, go_on, closing = _Questions(monkeypatch), threading.Event(), threading.Event(), None
    frames = SharedInput(ELSEWHERE)
    submit = frames._frames.submit

    def slow(pixels, again):
        handing.set()
        waiting.held(go_on, 10, "the test went on")
        return submit(pixels, again=again)

    monkeypatch.setattr(frames._frames, "submit", slow)
    frames.open()
    try:
        questions.asked.get(timeout=10)[1].put(("share", 7, picture(70), {"browser": "Chrome on Win32"}))
        assert handing.wait(10)
        closing = threading.Thread(target=frames.close)
        closing.start()
        assert frames._closed.wait(10) and not _ended(closing, 0.2)
        go_on.set()
        assert _ended(closing, 10) and frames._frames.poll().pixels[0, 0, 0] == 70
    finally:
        go_on.set()
        frames.close()
        questions.end()


def _ended(thread, seconds):
    thread.join(seconds)
    return not thread.is_alive()


def test_a_refused_reader_tells_it_once_and_asks_no_more(monkeypatch):
    """The refused-reader item, criteria 2 and 3: asking again with the same address is refused again, so the thread ends; opening
    the input again asks again. An answer such as 500 is still asked again."""
    asked, told = [], []  # `asked`: the thread of each question

    def answers(address, after, timeout=None):
        asked.append(threading.current_thread())
        first.set()
        raise browser_share.Answered(500 if len(asked) == 1 else 403)

    monkeypatch.setattr(browser_share, "latest", answers)
    monkeypatch.setattr(SharedInput, "retry", 0)
    frames, first = SharedInput(ELSEWHERE, tell=told.append), threading.Event()
    refused = (f"Reading the share at {ELSEWHERE}: it refused this reader (403). Give --share the number address that browser-share "
               "printed, not a name. It is not asked again until this program is started again.")
    try:
        for times in (1, 2):
            first.clear()
            frames.open()
            assert first.wait(10)
            assert _ended(asked[-1], 10), "the reader still asks a share that refused it"
            assert len(asked) == times + 1 and told[1:] == [refused] * times
    finally:
        frames.close()


# The home-network item: `browser-app --network` (its spec, D3 and D7; criteria 2, 3 and 9).

import argparse

from leafpeek.host import quiet_server, web_page

APP_REFUSED_DEFAULT = ("browser-app cannot start: --network lets in the computer that --share names, but 127.0.0.1 is this computer. "
                       "Give --share the number address that browser-share printed, or name the computers to let in: --network 192.168.1.10.")
APP_REFUSED_NAME = ("browser-app cannot start: --network lets in the computer that --share names, but pc.local is not a number address "
                    "on a home network. Give --share the number address that browser-share printed, or name the computers to let in: "
                    "--network 192.168.1.10.")


class _StopsAtOnce:
    """A stand-in for platform.stop_requests() that asks to stop as soon as a handler is set, so a command's waiting loop never runs
    (build instruction 7 of plan review round 2)."""

    def handle(self, on_stop):
        on_stop()

    def ignore(self):
        pass


def parsed(arguments, command):
    parser = argparse.ArgumentParser()
    command._arguments(parser)
    return parser.parse_args(arguments)


def test_the_app_s_network_option():
    """Criterion 2, and build instruction 4: a repeated option adds to the list."""
    assert parsed([], browser_app).network is None
    assert parsed(["--network"], browser_app).network == []
    assert parsed(["--network", "192.168.1.11", "--port", "8770"], browser_app).network == ["192.168.1.11"]
    assert parsed(["--network", "192.168.1.11", "--network", "192.168.1.12"], browser_app).network == ["192.168.1.11", "192.168.1.12"]


@pytest.fixture
def app_listens(monkeypatch, data_folder):
    """`web_page.listen` replaced by a stand-in that records what it was asked and then fails as a port in use does."""
    asked = []

    def listen(port, peers=()):
        asked.append((port, peers))
        raise OSError(48, "Address already in use")

    monkeypatch.setattr(browser_app.web_page, "listen", listen)
    return asked


@pytest.mark.parametrize("share, network, peers", [
    ("192.168.1.10:8772", None, ()),
    ("192.168.1.10:8772", [], ("192.168.1.10",)),
    ("192.168.1.10:8772", ["192.168.1.11"], ("192.168.1.10", "192.168.1.11")),
    ("pc.local:8772", ["192.168.1.11"], ("192.168.1.11",)),
])
def test_the_app_asks_for_its_list(app_listens, capsys, share, network, peers):
    """Criteria 2 and 3: the list the page's server is asked for (which binds 0.0.0.0 when it is not empty, test_quiet_server)."""
    assert browser_app._run(argparse.Namespace(port=8770, share=share, network=network)) == 1
    assert app_listens == [(8770, peers)]


@pytest.mark.parametrize("share, network, line", [
    ("127.0.0.1:8772", [], APP_REFUSED_DEFAULT),
    ("pc.local:8772", [], APP_REFUSED_NAME),
    ("192.168.1.10:8772", ["8.8.8.8"], "browser-app cannot start: --network 8.8.8.8 " + quiet_server.NOT_AN_ADDRESS),
])
def test_the_app_with_an_address_it_cannot_let_in_is_one_line_and_starts_nothing(app_listens, data_folder, capsys, share, network, line):
    """Criterion 3."""
    assert browser_app._run(argparse.Namespace(port=8770, share=share, network=network)) == 1
    printed = capsys.readouterr()
    assert printed.err == line + "\n" and printed.out == "" and app_listens == [] and _app_untouched(data_folder)


def test_the_app_says_who_else_its_page_is_for_and_tells_why_reading_fails(monkeypatch, data_folder, capsys):
    """Criterion 9 through `_run`, and D9: the reader is given a `tell` that prints."""
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setattr(quiet_server, "network_address", lambda: "192.168.1.20")
    monkeypatch.setattr(browser_app.platform, "stop_requests", _StopsAtOnce)
    monkeypatch.setattr(browser_app.Host, "start", lambda self: None)
    monkeypatch.setattr(browser_app.Host, "stop", lambda self: None)
    tells = []
    monkeypatch.setattr(browser_app, "SharedInput", lambda address, tell=None: tells.append(tell) or SharedInput(address, tell=tell))
    assert browser_app._run(argparse.Namespace(port=0, share="192.168.1.10:8772", network=["192.168.1.11"])) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("The plugins are at http://127.0.0.1:")
    port = lines[0].rsplit(":", 1)[1]
    assert lines[1:] == [
        f"Also on the home network, with no password, at http://192.168.1.20:{port} for 192.168.1.10, 192.168.1.11 only: anyone using "
        "those computers can open the plugins' pages and use them, including turning plugins on or off and changing settings.",
        "Reading the game from leafpeek browser-share at 192.168.1.10:8772. Ctrl+C stops; start it again at any time."]
    assert tells == [browser_app.tell]


def test_without_the_option_the_app_says_nothing_more(monkeypatch, data_folder, capsys):
    monkeypatch.setattr(browser_app.platform, "stop_requests", _StopsAtOnce)
    monkeypatch.setattr(browser_app.Host, "start", lambda self: None)
    monkeypatch.setattr(browser_app.Host, "stop", lambda self: None)
    assert browser_app._run(argparse.Namespace(port=0, share="127.0.0.1:8772", network=None)) == 0
    assert "home network" not in capsys.readouterr().out


def test_the_app_tells_a_reason_in_one_write(monkeypatch):
    """Build instruction 8: one write and a flush, so that another thread's output cannot land inside the line."""
    calls = []

    class Out:
        def write(self, text):
            calls.append(("write", text))

        def flush(self):
            calls.append("flush")

    monkeypatch.setattr(browser_app.sys, "stdout", Out())
    browser_app.tell("Reading the share at 192.168.1.10:8772: it answers again.")
    assert calls == [("write", "Reading the share at 192.168.1.10:8772: it answers again.\n"), "flush"]


# The home-network item: `browser-share --network` (its spec, D3, D5 and D7; criteria 1 to 6 and 9). No test binds 0.0.0.0: the share
# with a list is bound to 127.0.0.1 and told that each connection comes from another computer.

LISTED, ARRIVED_AT = "192.168.1.30", "192.168.1.20"


@pytest.fixture
def listed_share(monkeypatch):
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setattr(browser_share, "WAIT", 0.1)  # how long `latest` waits for a picture before its 204 is not what is tested
    one = Share(port=0, peers=(LISTED,))
    one.start()
    yield one
    one.stop()


def test_without_a_list_the_share_is_on_this_computer_only_and_closes_a_network_peer(share):
    """Criterion 1. EVERYWHERE is not changed here: the address is the one the share really binds."""
    assert share.server.server_address[0] == "127.0.0.1" and share.server.peers == ()
    post(share, PNG)
    port = share.server.server_port
    as_peer(share.server, LISTED)
    for request in (f"GET /latest?after=0 HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\nX-LeafPeek: reader\r\n\r\n",
                    f"GET / HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\n\r\n",
                    f"POST /picture HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\nOrigin: http://{ARRIVED_AT}:{port}\r\nContent-Length: 8\r\n\r\n"
                    "\x89PNG\r\n\x1a\n"):
        assert closed_without_answer(port, request.encode("latin-1")) == b""


def test_a_listed_computer_reads_the_latest_picture(listed_share):
    """Criterion 5."""
    assert post(listed_share, PNG) == 204
    port = listed_share.server.server_port
    as_peer(listed_share.server, LISTED)
    status, headers, body = latest(listed_share, host=f"{ARRIVED_AT}:{port}")
    assert status == 200 and headers["X-Number"] == "1" and body == PNG
    assert ask(listed_share, "GET", "/latest?after=0", host=f"{ARRIVED_AT}:{port}")[0] == 403  # without the reader header
    for host in (f"192.168.1.99:{port}", f"evil.example:{port}", f"0.0.0.0:{port}"):
        assert latest(listed_share, host=host)[0] == 403


def test_a_listed_computer_cannot_open_the_page_or_send_a_picture(listed_share):
    """Criterion 6: the page, the look, any other path and every POST stay with this computer, whatever Host and Origin say."""
    port = listed_share.server.server_port
    as_peer(listed_share.server, LISTED)
    for host in (f"{ARRIVED_AT}:{port}", f"127.0.0.1:{port}"):
        for path in ("/", "/look.css", "/elsewhere"):
            assert ask(listed_share, "GET", path, host=host)[0] == 403
        assert refused_before_the_body(listed_share.address, "/picture", host, f"http://{host}", len(PNG)) == 403
    as_peer(listed_share.server, "127.0.0.1")
    assert latest(listed_share)[0] == 204  # nothing was taken
    assert ask(listed_share, "GET", "/")[0] == 200 and ask(listed_share, "GET", "/look.css")[0] == 200
    assert post(listed_share, PNG) == 204 and latest(listed_share)[0] == 200  # this computer still shares as before


@pytest.mark.parametrize("peer", ["203.0.113.5", "192.168.1.31"])
@pytest.mark.parametrize("method", ["GET", "POST", "HEAD", "OPTIONS"])
def test_a_computer_not_listed_is_closed_without_an_answer(listed_share, peer, method):
    """Criterion 4 for the share. Only the POST carries a body: on Windows, closing a connection with data still unread
    resets it, and a reset can throw away an answer already sent, so a body with the other methods could hide one."""
    post(listed_share, PNG)
    port = listed_share.server.server_port
    as_peer(listed_share.server, peer)
    path = "/picture" if method == "POST" else "/latest?after=0"
    body = "Content-Length: 8\r\n\r\n\x89PNG\r\n\x1a\n" if method == "POST" else "\r\n"
    request = (f"{method} {path} HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\nOrigin: http://{ARRIVED_AT}:{port}\r\nX-LeafPeek: reader\r\n"
               f"{body}")
    assert closed_without_answer(port, request.encode("latin-1")) == b""
    assert listed_share.arrived == 1


@pytest.mark.parametrize("name", REFUSED_NAMES)
def test_every_other_name_is_refused_with_a_list(listed_share, name):
    """The localhost item's names, on a share with a list, from this computer."""
    name = named(name, listed_share.server.server_port)
    assert ask(listed_share, "GET", "/", host=name)[0] == 403
    assert refused_before_the_body(listed_share.address, "/picture", name, f"http://{name}", len(PNG)) == 403
    assert latest(listed_share)[0] == 204


@pytest.mark.parametrize("host, origin", MIXED)
def test_an_origin_that_is_not_the_page_its_host_names_is_refused_with_a_list(listed_share, host, origin):
    port = listed_share.server.server_port
    assert refused_before_the_body(listed_share.address, "/picture", named(host, port), named(origin, port), len(PNG)) == 403
    assert latest(listed_share)[0] == 204


def test_the_share_s_network_option():
    """Criterion 2, and build instruction 4."""
    assert parsed([], browser_share).network is None
    with pytest.raises(SystemExit) as refused:
        parsed(["--network"], browser_share)
    assert refused.value.code == 2
    assert parsed(["--network", "192.168.1.30", "192.168.1.31"], browser_share).network == ["192.168.1.30", "192.168.1.31"]
    assert parsed(["--network", "192.168.1.30", "--network", "192.168.1.31"], browser_share).network == ["192.168.1.30", "192.168.1.31"]
    assert parsed(["--network", "192.168.1.30", "--port", "9000"], browser_share).network == ["192.168.1.30"]


@pytest.fixture
def share_made(monkeypatch, started):
    """`Share` replaced by a stand-in that records what it was asked and then fails as a port in use does."""
    asked = []

    def made(port, peers=()):
        asked.append((port, peers))
        raise OSError(48, "Address already in use")

    monkeypatch.setattr(browser_share, "Share", made)
    return asked


@pytest.mark.parametrize("network, peers", [(None, ()), (["192.168.1.30", "192.168.1.31"], ("192.168.1.30", "192.168.1.31"))])
def test_the_share_asks_for_its_list(share_made, network, peers):
    """Criterion 2: the list the share's server is asked for (which binds 0.0.0.0 when it is not empty, test_quiet_server)."""
    assert browser_share._run(argparse.Namespace(port=8772, network=network)) == 1
    assert share_made == [(8772, peers)]


@pytest.mark.parametrize("given", [["8.8.8.8"], ["192.168.1.30", "127.0.0.1"], ["pc.local"], [""]])
def test_the_share_with_an_address_it_cannot_let_in_is_one_line_and_starts_nothing(share_made, started, capsys, given):
    """Criterion 3."""
    assert browser_share._run(argparse.Namespace(port=8772, network=given)) == 1
    printed = capsys.readouterr()
    wrong = next(text for text in given if quiet_server.home_address(text) is None)
    assert printed.err == f"browser-share cannot start: --network {wrong or repr('')} {quiet_server.NOT_AN_ADDRESS}\n"
    assert printed.out == "" and share_made == [] and not started


@pytest.mark.parametrize("network, found, line", [
    (["192.168.1.30"], "192.168.1.20", "Also on the home network, with no password, for 192.168.1.30 only: any program on that computer "
     "can read the game's pictures. There, run: leafpeek browser-app --share 192.168.1.20:{port} --network. The share page still opens "
     "only at http://127.0.0.1:{port}/ on this computer."),
    (["192.168.1.30", "192.168.1.31"], "192.168.1.20", "Also on the home network, with no password, for 192.168.1.30, 192.168.1.31 "
     "only: any program on those computers can read the game's pictures. There, run: leafpeek browser-app --share "
     "192.168.1.20:{port} --network. The share page still opens only at http://127.0.0.1:{port}/ on this computer."),
    (["192.168.1.30"], None, "Also on the home network, with no password, for 192.168.1.30 only: any program on that computer can "
     "read the game's pictures. There, run: leafpeek browser-app --share ADDRESS:{port} --network, with this computer's network "
     "address (not found: see docs/displays.md) as ADDRESS. The share page still opens only at http://127.0.0.1:{port}/ on this computer."),
    (None, "192.168.1.20", None),
])
def test_the_share_says_who_else_it_is_for(monkeypatch, started, capsys, network, found, line):
    """Criterion 9 through `_run`."""
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setattr(quiet_server, "network_address", lambda: found)
    monkeypatch.setattr(browser_share.platform, "stop_requests", _StopsAtOnce)
    assert browser_share._run(argparse.Namespace(port=0, network=network)) == 0
    lines = capsys.readouterr().out.splitlines()
    port = lines[0].split("http://127.0.0.1:", 1)[1].split("/", 1)[0]
    assert lines[1] == "Keep that page open. Readers: leafpeek browser-check --shared, leafpeek browser-app. Ctrl+C stops sharing."
    assert lines[2:] == ([] if line is None else [line.format(port=port)])
    assert "home network" not in "".join(lines[:2])


# The system the browser runs on, as the share page tells it (work item 2026-12-18 on font_set auto for a browser's pictures).

WINDOWS_CHROME, MAC_CHROME = "Google Chrome 159 on Win32", "Google Chrome 158 on MacIntel"


@pytest.mark.parametrize("browser, system", [
    (WINDOWS_CHROME, "windows"), (MAC_CHROME, "mac"), ("Google Chrome 159 on Linux x86_64", None), ("Safari 18 on iPhone", None),
    ("", None), (None, None), (5, None), ("Google Chrome 159 o", None), ("Google Chrome 159 on ", None),
    ("Mozilla/5.0 (made on a Mac) Firefox/140.0 on Win32", "windows"),  # a user agent with " on " of its own: the last is taken
])
def test_the_system_is_the_end_of_what_the_page_says_about_the_browser(browser, system):
    """Criterion 1."""
    assert browser_share.system_of(browser) == system


def told_lines():
    told = []
    return told, lambda line: told.append(line) if "come from a browser" in line else None


def test_the_reader_says_which_system_each_picture_comes_from(share):
    """Criteria 2 and 5: set before the picture reaches `next()`, and told once per change of system."""
    told, tell = told_lines()
    frames = SharedInput(share.address, tell=tell)
    assert frames.pictures_from is None
    frames.open()
    try:
        for shade, browser, system in ((1, WINDOWS_CHROME, "windows"), (2, WINDOWS_CHROME, "windows"), (3, MAC_CHROME, "mac"),
                                       (4, MAC_CHROME, "mac"), (5, None, None)):
            share.put(picture(shade), {} if browser is None else {"browser": browser})
            seen = within(frames)
            assert int(seen.pixels[0, 0, 0]) == shade and frames.pictures_from == system
    finally:
        frames.close()
    assert told == ["The shared pictures come from a browser on Windows (Google Chrome 159 on Win32).",
                    "The shared pictures come from a browser on a Mac (Google Chrome 158 on MacIntel).",
                    "The shared pictures come from a browser on a system LeafPeek does not know (not told)."]


def test_the_reader_says_what_kind_of_share_each_picture_comes_from(share):
    """"The game's place", criterion 1, for `browser-app`: each picture has its own, also one that is read after the next share began."""
    frames = SharedInput(share.address)
    frames.open()
    try:
        for shade, about, surface in ((1, {"surface": "window"}, "window"), (2, {"surface": "monitor"}, "monitor"), (3, {}, None)):
            assert post(share, picture(shade), about) == 204
            seen = within(frames)
            assert int(seen.pixels[0, 0, 0]) == shade and seen.surface == surface
    finally:
        frames.close()


def test_the_app_s_view_says_what_is_shared(share, short_questions, tmp_path):
    host = browser_app.host_for(tmp_path, tmp_path, share.address)
    host.start()
    try:
        share.put(PNG, {"surface": "browser"})
        waiting.until(lambda: host.view()["share"] == {"surface": "browser"}, 10, "the view named the kind of share")
    finally:
        host.stop()


def test_the_page_sends_the_kind_of_share_and_asks_for_a_large_picture():
    """"The game's place", criterion 3: as the browser says it, by both ways of sending; and Chrome makes no large window smaller."""
    page = browser_share.PAGE.read_text(encoding="utf-8")
    assert 'getDisplayMedia({video: {displaySurface: "window", width: {max: 8192}, height: {max: 8192}}, audio: false})' in page
    assert "const surface = track.getSettings().displaySurface;" in page
    assert "browser, surface, worker: true" in page and "about.surface = surface;" in page
    assert "surface, pace: PACE_MS" in page and "({origin, browser, surface, pace, again, visible} = m);" in page  # the worker is told


def test_a_picture_that_cannot_be_read_leaves_the_system_as_it_was(share, short_questions, monkeypatch):
    """Build instruction 3: Win32, a broken picture said to come from a Mac, then Win32 again."""
    broken = b"\x89PNG\r\n\x1a\nnot a picture"
    decoded = threading.Event()  # set once the reader has tried to unpack the broken picture

    def decode_png(png):
        try:
            return browser_share.decode_png.__wrapped__(png)
        finally:
            if png == broken:
                decoded.set()

    decode_png.__wrapped__ = browser_share.decode_png
    monkeypatch.setattr(browser_share, "decode_png", decode_png)
    told, tell = told_lines()
    frames = SharedInput(share.address, tell=tell)
    frames.retry = 0.05  # seconds before the question after the broken picture: 1 outside the tests
    frames.open()
    try:
        share.put(picture(1), {"browser": WINDOWS_CHROME})
        assert int(within(frames).pixels[0, 0, 0]) == 1
        share.put(broken, {"browser": MAC_CHROME})
        assert decoded.wait(10)
        assert frames.pictures_from == "windows"
        share.put(picture(3), {"browser": WINDOWS_CHROME})
        assert int(within(frames).pixels[0, 0, 0]) == 3
    finally:
        frames.close()
    assert told == ["The shared pictures come from a browser on Windows (Google Chrome 159 on Win32)."]
    assert frames.pictures_from == "windows"


def gain_picture():
    """A 1366 x 768 game picture with an EXP message drawn with the Windows letters, at double size as a browser shares it."""
    from leafpeek import extend
    from test_gain_messages import AREA, write

    pixels = frame_with("level-41").pixels.copy()
    x, y = 1366 - 6 - AREA.width, 768 - 24 + AREA.y
    letters = extend._FONT_SET.set("windows")
    try:
        pixels[y:y + AREA.height, x:x + AREA.width] = write(pixels[y:y + AREA.height, x:x + AREA.width], 0, "You received EXP (+18)")
    finally:
        extend._FONT_SET.reset(letters)
    return cv2.imencode(".png", np.repeat(np.repeat(pixels, 2, 0), 2, 1))[1].tobytes()


@pytest.mark.parametrize("setting, letters, read", [("auto", "windows", True), ("crossover", "crossover", False)])
def test_the_engine_reads_a_shared_windows_picture_with_the_letters_the_setting_leads_to(share, short_questions, setting, letters, read):
    """Criterion 3 and build instruction 2: a gain message only the Windows letters read, read through the engine."""
    from leafpeek.engine.loop import Engine

    frames = SharedInput(share.address)
    engine = Engine(frames=frames, browser=True, font_set=setting, keep_last_picture=True)
    frames.open()
    try:
        share.put(gain_picture(), {"browser": WINDOWS_CHROME})
        engine.process(within(frames))
    finally:
        frames.close()
    kept = engine._kept_picture()
    assert (kept.font_set, kept.pictures_from) == (letters, "windows")
    lines = [line for line in kept.readings["gain_lines"].value if line is not None]
    assert [(line.kind, line.amount) for line in lines] == ([("exp", 18)] if read else [])


def test_the_app_reads_a_shared_windows_picture_with_windows_letters_when_left_on_auto(share, short_questions, tmp_path):
    """Criterion 4: `browser-app`'s host, with its settings as they start."""
    host = browser_app.host_for(tmp_path, tmp_path, share.address)
    host.start()
    try:
        share.put(gain_picture(), {"browser": WINDOWS_CHROME})
        until(lambda: host.engine.font_set() == "windows" and host.engine.state.areas())
        until(lambda: "gain_lines" in host.engine.state.snapshot())
        lines = host.engine.state.snapshot()["gain_lines"].value
        assert [(line.kind, line.amount) for line in lines if line is not None] == [("exp", 18)]
    finally:
        host.stop()


# LeafPeek's own controls on `browser-app`'s page (the web controls item, step 5). Nothing is opened: `desktop.open` is a stand-in.

class _NeverStops:
    """A stand-in for platform.stop_requests() through which the system never asks."""

    def handle(self, on_stop):
        pass

    def ignore(self):
        pass


@pytest.fixture
def app_steps(monkeypatch, data_folder, capsys):
    """`browser_app._run` with no real capture or stop request. Gives (steps, opened, ask): `steps` are called in turn between the steps
    of its loop, `opened` holds the places it asked to open, and `ask` is a request to its real page, as that page would send it."""
    from leafpeek.host import own_controls

    steps, opened, port = [], [], []
    monkeypatch.setattr(own_controls.desktop, "open", lambda target, report: opened.append(target))
    monkeypatch.setattr(browser_app.platform, "stop_requests", _NeverStops)
    monkeypatch.setattr(browser_app, "between_steps", lambda: steps.pop(0)() if steps else pytest.fail("the loop went on"))

    def ask(path, message=None):
        if not port:
            port.append(int(re.search(r"The plugins are at http://127\.0\.0\.1:(\d+)", capsys.readouterr().out).group(1)))
        own = f"127.0.0.1:{port[0]}"
        connection = http.client.HTTPConnection(own, timeout=10)
        try:
            if message is None:
                connection.request("GET", path)
            else:
                connection.request("POST", path, json.dumps(message), {"Origin": f"http://{own}"})
            answer = connection.getresponse()
            return answer.status, answer.read()
        finally:
            connection.close()

    return steps, opened, ask


def _run_the_app():
    return browser_app._run(argparse.Namespace(port=0, share="127.0.0.1:1", network=None))


def test_the_app_s_page_shuts_it_down_and_answers_until_the_host_has_stopped(app_steps, monkeypatch):
    """Criterion 10 and the review's finding 2: the server used to close first, so that a page could not learn of it."""
    steps, _, ask = app_steps
    seen, real_stop = [], browser_app.Host.stop

    def controls():
        return json.loads(ask("/view")[1])["controls"]

    def stop(self):
        seen.append(controls()["stopping"])
        real_stop(self)

    def on_the_page():
        before = controls()
        assert before["can"] == ["configure", "logs", "shut_down"] and before["started_with"] == "leafpeek browser-app"
        assert before["captures_in"] is None and not before["stopping"]
        assert ask("/send", {"type": "control", "do": "capture", "delay": 0}) == (400, b"This LeafPeek cannot do that.")
        assert ask("/send", {"type": "control", "do": "shut_down"})[0] == 204

    monkeypatch.setattr(browser_app.Host, "stop", stop)
    steps.append(on_the_page)
    assert _run_the_app() == 0
    assert seen == [True]


def test_a_stop_request_tells_the_app_s_page_before_the_host_stops(app_steps, monkeypatch):
    """Criterion 11, Ctrl+C: the page was not asked, and still says that LeafPeek is stopping. The request comes between two steps."""
    steps, _, ask = app_steps
    seen, asks, real_stop = [], [], browser_app.Host.stop

    class Asked(_NeverStops):
        def handle(self, on_stop):
            asks.append(on_stop)

    def stopping():
        return json.loads(ask("/view")[1])["controls"]["stopping"]

    def stop(self):
        seen.append(stopping())
        real_stop(self)

    monkeypatch.setattr(browser_app.platform, "stop_requests", Asked)
    monkeypatch.setattr(browser_app.Host, "stop", stop)
    steps += [lambda: seen.append(stopping()), lambda: asks[0]()]
    assert _run_the_app() == 0
    assert seen == [False, True]


def test_the_app_s_page_opens_its_own_log_and_settings(app_steps, data_folder):
    steps, opened, ask = app_steps

    def press():
        for what in ("logs", "configure"):
            assert ask("/send", {"type": "control", "do": "open", "what": what, "owner": "core"})[0] == 204

    steps += [press, lambda: ask("/send", {"type": "control", "do": "shut_down"})]
    assert _run_the_app() == 0
    assert len(opened) == 2 and all((data_folder / "browser-app") in Path(target.where).parents for target in opened)


def test_the_app_s_server_is_closed_even_when_the_host_s_stop_fails(app_steps, monkeypatch):
    steps, _, ask = app_steps
    real_stop = browser_app.Host.stop

    def stop(self):
        real_stop(self)
        raise RuntimeError("a plugin could not be ended")

    monkeypatch.setattr(browser_app.Host, "stop", stop)
    steps.append(lambda: ask("/send", {"type": "control", "do": "shut_down"}))
    with pytest.raises(RuntimeError):
        _run_the_app()
    with pytest.raises(OSError):
        ask("/view")
