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


@pytest.fixture(autouse=True)
def answered_at_once(monkeypatch):
    """A picture's POST is answered at once even when no reader takes it (`UNTAKEN` 0), as before the faster-share item, so that
    the tests that post and then read go on as they were. The tests of that item's holding set their own `UNTAKEN`."""
    monkeypatch.setattr(browser_share, "UNTAKEN", 0.0)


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

    def after(number, wait, take=True):
        entered.append(threading.current_thread())
        if give is not None and (times is None or len(entered) <= times):
            share.put(give, {})
        came.set()
        return real(number, wait, take)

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
    assert re.fullmatch(r"\d+", about.pop("upload_ms"))  # the share's own (the faster-share item, D6)
    assert about == {"format": "NV12", "browser": "B" * 200}  # parsed, only its known fields, each cut to 200 characters
    post(share, PNG, {"again": True})
    assert json.loads(latest(share, 1)[1]["X-About"]).keys() == {"again", "upload_ms"}
    post(share, PNG, {"again": "False"})
    assert json.loads(latest(share, 2)[1]["X-About"])["again"] is False


def test_the_page_s_timings_are_kept(share):
    """The picture rate item, D4: how the page sent a picture, for reading the pace from a reader."""
    told = {"worker": True, "visible": "hidden", "frame_gap_ms": 40, "draw_ms": 3, "png_ms": 110, "send_ms": 21, "other": 1}
    post(share, PNG, told)
    about = json.loads(latest(share)[1]["X-About"])
    about.pop("upload_ms")
    assert about == {"worker": True, "visible": "hidden", "frame_gap_ms": "40", "draw_ms": "3", "png_ms": "110", "send_ms": "21"}
    post(share, PNG, {"worker": "true"})
    assert json.loads(latest(share, 1)[1]["X-About"])["worker"] is False


def test_a_reader_behind_gets_the_newest_picture(share):
    for shade in range(1, 6):
        post(share, picture(shade))
    status, headers, body = latest(share, after=1)
    assert status == 200 and headers["X-Number"] == "5" and body == picture(5)


def test_a_reader_slower_than_the_share_reads_the_newest_picture(share):
    """The picture rate item, D5, as the faster-share item, D4, changed it: one picture waits for the engine, and the reader asks
    for the next only once the engine took it, so the newest picture at the share is what it is given then."""
    frames = SharedInput(share.address)
    handed, shades = threading.Semaphore(0), []
    submit = frames._frames.submit_numbered

    def handing(pixels, **told):
        shades.append(int(pixels[0, 0, 0]))
        number = submit(pixels, **told)
        handed.release()
        return number

    frames._frames.submit_numbered = handing
    frames.open()
    try:
        post(share, picture(1))
        assert handed.acquire(timeout=10)
        assert int(within(frames).pixels[0, 0, 0]) == 1
        post(share, picture(2))
        assert handed.acquire(timeout=10)
        for shade in (3, 4):  # the engine is busy with picture 1 meanwhile: picture 2 waits for it, and nothing more is asked for
            post(share, picture(shade))
        assert int(within(frames).pixels[0, 0, 0]) == 2
        assert handed.acquire(timeout=10)
        assert int(within(frames).pixels[0, 0, 0]) == 4
        assert shades == [1, 2, 4] and frames._frames._waiting.empty()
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
        patched.setattr(share, "after", lambda number, wait, take=True: waits.append(wait) or after(number, wait, take))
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
        until(lambda: tracker_buttons() == ["Pause", "End"], 20, "the tracker took the click and its session started")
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


# Implement round 4 of the faster-share item: on the Windows PC, twice in five runs of the page check, a connection to the share
# on 127.0.0.1 was not made at all, and the reader's question failed after its whole 4 s. A connection is now tried for `CONNECT_FIRST` and then once
# more, on a new connection, for the rest of the question's limit; the long wait for a newer picture keeps its whole limit.

class Connects:
    """Stands in for the system's connect (`socket.create_connection`, which `http.client` uses). Each try is recorded with the
    time limit it was given (`tries`). What each try does is in `ways`, the first for the first try: "stall", a connect whose
    first packet nobody answers, which waits out the limit it was given and fails as the system would; a number, a refusal that
    takes that many seconds, as on Windows; "real", or no entry, the system's own connect."""

    def __init__(self, real):
        self.real, self.tries, self.ways = real, [], []
        self._never = threading.Event()  # never set: a stalled try is never made

    def __call__(self, address, timeout=None, *more, **named):
        self.tries.append(timeout)
        way = self.ways[len(self.tries) - 1] if len(self.tries) <= len(self.ways) else "real"
        if way == "real":
            return self.real(address, timeout, *more, **named)
        # The stand-in for a connect that takes this long, cut off at the limit the code under test gives.
        if way == "stall":
            self._never.wait(timeout)
            raise TimeoutError("timed out")
        self._never.wait(min(way, timeout))
        if timeout < way:
            raise TimeoutError("timed out")
        raise ConnectionRefusedError(errno.ECONNREFUSED, "Connection refused")


@pytest.fixture
def connects(monkeypatch):
    stand_in = Connects(socket.create_connection)
    monkeypatch.setattr(socket, "create_connection", stand_in)
    return stand_in


def test_a_connection_that_is_not_made_is_tried_again_at_once(share, connects):
    """The PC's stall: the first try is never made. The question is answered all the same, well within the 4 s a stalled try
    took before, and its picture is taken."""
    connects.ways.append("stall")
    share.put(PNG, {})
    begun = time.monotonic()
    run, number, png, _ = browser_share.latest(share.address, 0)
    took = time.monotonic() - begun
    assert (run, number, png) == (share.id, 1, PNG) and share.taken == 1
    assert len(connects.tries) == 2 and connects.tries[0] == browser_share.CONNECT_FIRST <= 0.5
    assert took < 0.9, f"answered after {took:.2f} s"


def test_the_wait_for_a_newer_picture_keeps_its_whole_limit(share, connects, monkeypatch):
    """Only the connecting is short: a question that waits longer than `CONNECT_FIRST` for a picture is answered, not cut off."""
    monkeypatch.setattr(browser_share, "WAIT", browser_share.CONNECT_FIRST + 0.3)
    assert browser_share.latest(share.address, 0) == (share.id, 0, b"", {})
    assert connects.tries == [browser_share.CONNECT_FIRST]


def test_a_share_that_never_connects_fails_after_the_whole_limit_and_says_so(connects, monkeypatch):
    """Every try stalls: there are two, together no longer than the question's limit, and the error is the timeout that `why`
    tells as "no answer in N seconds"."""
    monkeypatch.setattr(browser_share, "CONNECT_FIRST", 0.05)
    connects.ways.extend(["stall", "stall"])
    with pytest.raises(TimeoutError) as failed:
        browser_share.latest("127.0.0.1:9", 0, timeout=0.35)
    assert len(connects.tries) == 2 and connects.tries[0] == 0.05 and 0.25 <= connects.tries[1] <= 0.3
    assert browser_share.why(failed.value, ELSEWHERE, browser_share.WAIT + 2) == TIMED_OUT


def test_a_refusal_slower_than_the_first_try_is_still_told_as_a_refusal(connects, monkeypatch):
    """On Windows a connection to a port nothing listens on can be refused only after more than a second, longer than the
    first try. The
    second try has the rest of the limit, so the reader still says "nothing answers on that port", not "no answer in 4 s"."""
    monkeypatch.setattr(browser_share, "CONNECT_FIRST", 0.05)
    connects.ways.extend([0.15, 0.15])
    with pytest.raises(ConnectionRefusedError) as failed:
        browser_share.latest("127.0.0.1:9", 0, timeout=1.0)
    assert len(connects.tries) == 2
    assert browser_share.why(failed.value, ELSEWHERE, browser_share.WAIT + 2) == REFUSED_THERE


def test_a_refused_connection_is_told_at_once(connects):
    """Nothing listening is told as before, through the system's own connect. On a Mac it is refused at once, so the first
    try tells it; Windows may take longer than the first try to refuse (the test above)."""
    with pytest.raises(ConnectionRefusedError):
        browser_share.latest(f"127.0.0.1:{free_port()}", 0)
    if sys.platform == "darwin":
        assert len(connects.tries) == 1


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


class _AppClock:
    """A stand-in for `browser_app`'s `time`: its loop's half-second pauses move this clock on at once, instead of waiting. Once
    `until` seconds have passed it asks the app to stop, through the stop handler `handle` was given (as `_StopsAtOnce` does,
    later). `told` keeps each line the app tells, with the seconds passed when it told it."""

    def __init__(self, until: float):
        self.now, self.start, self.until = 1000.0, 1000.0, until
        self.on_stop = None
        self.told: list[tuple[float, str]] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        if self.now - self.start >= self.until and self.on_stop is not None:
            self.on_stop()

    def handle(self, on_stop) -> None:  # platform.stop_requests()'s handler
        self.on_stop = on_stop

    def ignore(self) -> None:
        pass

    def tell(self, line: str) -> None:
        self.told.append((self.now - self.start, line))


@pytest.mark.parametrize("development", [True, False])
def test_the_app_tells_its_timing_line_once_a_minute_only_in_development_mode(monkeypatch, data_folder, capsys, development):
    """Review round 1 of the faster-share item: with LEAFPEEK_DEVELOPMENT=1, `browser-app` tells `timing_line` each time `KEPT`
    has passed, and never before; without it, never. The loop's time is the stand-in clock's, so no test time passes."""
    clock = _AppClock(until=2 * browser_app.KEPT + 1)
    if development:
        monkeypatch.setenv("LEAFPEEK_DEVELOPMENT", "1")
    monkeypatch.setattr(browser_app, "time", clock)
    monkeypatch.setattr(browser_app, "tell", clock.tell)
    monkeypatch.setattr(browser_app.platform, "stop_requests", lambda: clock)
    monkeypatch.setattr(browser_app.Host, "start", lambda self: None)
    monkeypatch.setattr(browser_app.Host, "stop", lambda self: None)
    assert browser_app._run(argparse.Namespace(port=0, share="127.0.0.1:8772", network=None)) == 0
    assert clock.now - clock.start >= 2 * browser_app.KEPT + 1  # the loop ran past two minutes of the clock
    minute = f"In the last {browser_app.KEPT:.0f} s, LeafPeek took 0 pictures, 0.00 a second."
    expected = [(browser_app.KEPT, minute), (2 * browser_app.KEPT, minute)] if development else []
    assert clock.told == expected
    assert "In the last" not in capsys.readouterr().out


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


# The faster-share item: the share answers a picture's POST when a reader takes it (D1, D3, D5; criteria 1 to 6).

@pytest.fixture
def holding(monkeypatch):
    """`UNTAKEN` long enough that only a take or a stop answers a POST within a test."""
    monkeypatch.setattr(browser_share, "UNTAKEN", 60.0)


class Posting:
    """A POST of a picture from a thread of its own, as the page sends one, with an Event set once the share holds it."""

    def __init__(self, share, png):
        self.share, self.answer = share, []
        self.waits = threading.Event()
        real = share.held

        def held(number):  # the share's own `held`, telling when the POST waits in it
            self.number = number
            self.waits.set()
            return real(number)

        share.held = held
        def send():
            try:
                self.answer.append(ask(share, "POST", "/picture", png, Origin=f"http://{share.address}"))
            except OSError as error:  # a share that stopped may close the connection instead
                self.answer.append(error)

        self.thread = threading.Thread(target=send)
        self.thread.start()
        assert self.waits.wait(10), "the POST did not reach the share"
        share.held = real

    def answered(self, seconds=10.0):
        waiting.held(self.thread, seconds, "the POST was answered")
        status, headers, _ = self.answer[0]
        return status, headers

    def still_held(self):
        return self.thread.is_alive() and self.share.taken < self.number


def test_a_picture_s_post_waits_until_a_reader_takes_it(share, holding):
    """Criterion 1."""
    first = Posting(share, picture(1))
    assert first.number == 1 and first.still_held()
    status, headers, _ = latest(share)
    assert status == 200 and headers["X-Number"] == "1"
    status, headers = first.answered()
    assert status == 204 and headers["X-Holds"] == "taken" and share.taken == 1


def test_a_later_picture_taken_answers_an_earlier_post(share, holding):
    """Criterion 1: picture 1's POST waits; picture 2 arrives (the page's worker never does this, a page from before might);
    a reader given picture 2 answers both."""
    first = Posting(share, picture(1))
    share.put(picture(2), {})
    assert first.still_held()
    assert latest(share)[1]["X-Number"] == "2"
    assert first.answered()[0] == 204


def test_a_take_chosen_before_a_picture_arrived_does_not_answer_its_post(share, holding):
    """Criterion 2: a take of picture 1 leaves picture 2's POST held."""
    share.put(picture(1), {})
    assert share.after(0, 0)[0] == 1 and share.taken == 1
    second = Posting(share, picture(2))
    assert second.number == 2 and second.still_held()
    assert share.after(1, 0)[0] == 2
    assert second.answered()[0] == 204


def test_a_take_made_before_the_post_waits_answers_it_at_once(share, holding, monkeypatch):
    """Criterion 2: the picture is taken between its arrival and the POST's wait."""
    real = share.put

    def put(png, told):
        number = real(png, told)
        assert share.after(number - 1, 0)[0] == number  # a reader is given it before the POST begins to wait
        return number

    monkeypatch.setattr(share, "put", put)
    assert post(share, picture(1)) == 204 and share.taken == 1


def test_a_reader_given_nothing_answers_no_post(share, holding, short_questions):
    """Criterion 2: a 204 to a reader (nothing newer than it has) sets nothing."""
    share.put(picture(1), {})
    second = Posting(share, picture(2))
    assert latest(share, after=2)[0] == 204
    assert second.still_held() and share.taken == 0
    assert latest(share, after=1)[0] == 200
    assert second.answered()[0] == 204


def test_with_nobody_taking_a_post_is_answered_once_untaken_has_passed(share, monkeypatch):
    """Criterion 3: a short `UNTAKEN` answers; a long one keeps the answer back while a watcher is given the picture."""
    monkeypatch.setattr(browser_share, "UNTAKEN", 0.2)
    started = time.monotonic()
    status, headers, _ = ask(share, "POST", "/picture", picture(1), Origin=f"http://{share.address}")
    assert status == 204 and headers["X-Holds"] == "taken" and time.monotonic() - started >= 0.2 and share.taken == 0
    monkeypatch.setattr(browser_share, "UNTAKEN", 60.0)
    second = Posting(share, picture(2))
    assert ask(share, "GET", "/latest?after=1&watch=1", X_LeafPeek="reader")[0] == 200
    assert second.still_held()
    assert latest(share, after=1)[0] == 200
    assert second.answered()[0] == 204


def test_a_watcher_is_given_the_picture_and_answers_no_post(share, holding):
    """Criterion 4: `watch=1` over HTTP, and `Share.after(..., take=False)`."""
    first = Posting(share, picture(1))
    status, headers, body = ask(share, "GET", "/latest?after=0&watch=1", X_LeafPeek="reader")
    assert status == 200 and headers["X-Number"] == "1" and body == picture(1)
    assert share.after(0, 0, take=False)[0] == 1
    assert first.still_held() and share.taken == 0
    assert latest(share)[0] == 200
    assert first.answered()[0] == 204


def test_latest_asks_as_a_watcher_when_told_to(share, holding):
    """Criterion 4: `latest(..., watch=True)` sends watch=1; by default it takes."""
    first = Posting(share, picture(1))
    assert browser_share.latest(share.address, 0, watch=True)[1] == 1
    assert first.still_held()
    assert browser_share.latest(share.address, 0)[1] == 1
    assert first.answered()[0] == 204


def test_with_two_readers_the_first_given_a_picture_answers_its_post(share, holding):
    """Criterion 5: the second reader, asking later, is given the newest picture."""
    first = Posting(share, picture(1))
    assert latest(share)[1]["X-Number"] == "1"
    assert first.answered()[0] == 204
    second = Posting(share, picture(2))
    assert latest(share, after=0)[1]["X-Number"] == "2"  # the second reader, which never read picture 1
    assert second.answered()[0] == 204


def test_stopping_the_share_ends_a_held_post(holding):
    """Criterion 6: the POST is answered or its connection closed, and its thread ends, within the test's limit."""
    share = Share(port=0)
    share.start()
    try:
        first = Posting(share, picture(1))
    finally:
        share.stop()
    waiting.held(first.thread, 10, "the held POST ended once the share stopped")
    assert first.answer and (isinstance(first.answer[0], OSError) or first.answer[0][0] == 204)


@pytest.mark.parametrize("stale", [False, True], ids=["a short stop", "a stop longer than FRESH"])
def test_a_question_waiting_while_the_page_shares_again_takes_the_new_sharing_s_first_picture(monkeypatch, stale):
    """Implement round 3: the page stops sharing and shares again while a reader's question waits. The share has no state of a
    sharing of its own (it only sees pictures arrive, numbered on), so the first picture of the new sharing must answer the
    question at once, and its POST must be answered as taken, well before `UNTAKEN`. "A stop longer than FRESH": the last picture
    of the old sharing has become too old to give by then."""
    monkeypatch.setattr(browser_share, "UNTAKEN", 1.0)  # the real hold: a POST answered "untaken" would take this long
    monkeypatch.setattr(browser_share, "WAIT", 6.0)  # the question still waits when the new sharing's first picture comes
    clock = Clock()
    share = Share(port=0, clock=clock)
    share.start()
    try:
        old = Posting(share, picture(1))  # the old sharing's last picture, taken by the reader
        assert browser_share.latest(share.address, 0)[1] == 1
        assert old.answered()[0] == 204 and share.taken == 1
        _, came = readers(share)
        asked = []

        def ask_after_1():
            try:
                asked.append((browser_share.latest(share.address, 1, timeout=10), time.monotonic()))
            except OSError as error:
                asked.append((error, time.monotonic()))

        question = threading.Thread(target=ask_after_1)
        question.start()
        assert came.wait(10), "the reader's question did not reach the share"
        if stale:  # the page stopped sharing for longer than FRESH
            clock.now += browser_share.FRESH + 1
        sent = time.monotonic()
        first = Posting(share, picture(2))  # the new sharing's first picture
        status, headers = first.answered()
        posted = time.monotonic() - sent
        waiting.held(question, 10, "the question ended")
        found, answered = asked[0]
        assert not isinstance(found, OSError), f"the question failed: {found!r}"
        _, number, png, _ = found
        assert number == 2 and png == picture(2) and share.taken == 2
        assert status == 204 and posted < browser_share.UNTAKEN / 2 and answered - sent < browser_share.UNTAKEN / 2
    finally:
        share.stop()


# The faster-share item: `SharedInput` asks for the next picture once the engine took the last one it handed on (D4; criterion 7).

def _waits_for_the_engine(frames):
    """Wraps the input's `wait_used`: an Event set each time `SharedInput` begins to wait for the engine, and the numbers waited for."""
    entered, waits, real = threading.Event(), [], frames._frames.wait_used

    def wait_used(number, seconds):
        waits.append((number, seconds))
        entered.set()
        return real(number, seconds)

    frames._frames.wait_used = wait_used
    return entered, waits


def test_the_reader_asks_again_only_once_the_engine_took_its_picture(share):
    """Criterion 7: one question, then none while the engine has not taken the picture, then the next as soon as it has."""
    asked, came = readers(share)
    frames = SharedInput(share.address)
    entered, waits = _waits_for_the_engine(frames)
    frames.open()
    try:
        post(share, picture(1))
        assert entered.wait(10), "the reader did not wait for the engine"
        assert len(asked) == 1 and waits == [(1, browser_share.LOST)]
        came.clear()
        assert int(within(frames).pixels[0, 0, 0]) == 1
        assert came.wait(10), "the reader did not ask again once the engine took its picture"
        assert len(asked) == 2
    finally:
        frames.close()


def test_closing_the_reader_ends_its_wait_for_the_engine(share):
    """Criterion 7: `SharedInput.close` ends the wait, and with it the reader's thread, without the engine taking anything."""
    frames = SharedInput(share.address)
    entered, _ = _waits_for_the_engine(frames)
    frames.open()
    post(share, picture(1))
    assert entered.wait(10), "the reader did not wait for the engine"
    thread = next(t for t in threading.enumerate() if t.name == "leafpeek-shared-input")
    frames.close()
    waiting.held(thread, 10, "the reader's thread ended once it was closed")


def test_stopping_the_engine_ends_the_reader_s_wait(share):
    """Criterion 7: `Engine.stop` closes its input, which ends the wait."""
    from leafpeek import Engine
    frames = SharedInput(share.address)
    entered, _ = _waits_for_the_engine(frames)
    engine = Engine(frames=frames, extensions=[], browser=True)
    taken = threading.Event()
    real = frames.next
    frames.next = lambda stopped: (taken.wait(), real(stopped))[1]  # the engine is busy until the test says
    engine.start()
    try:
        post(share, picture(1))
        assert entered.wait(10), "the reader did not wait for the engine"
        thread = next(t for t in threading.enumerate() if t.name == "leafpeek-shared-input")
    finally:
        taken.set()
        engine.stop()
    waiting.held(thread, 10, "the reader's thread ended once the engine stopped")


def test_a_picture_that_cannot_be_read_starts_no_wait(share, short_questions):
    """Criterion 7: a `submit` that raised starts no wait for the engine; the reader goes on to the next picture."""
    frames = SharedInput(share.address)
    entered, waits = _waits_for_the_engine(frames)
    frames.retry = 0.0
    frames.open()
    try:
        post(share, picture(1)[:60] + b"broken" * 10)  # a PNG's start, and nothing that can be unpacked
        post(share, picture(2))
        assert int(within(frames).pixels[0, 0, 0]) == 2
        assert entered.wait(10)
        assert [number for number, _ in waits] == [1]  # the input numbers what it queued: picture 1 never was
    finally:
        frames.close()


# The faster-share item: what each picture tells, for the delay (D6, D7; criterion 9).

def test_a_picture_tells_how_it_was_made_uploaded_held_and_waited_for(share):
    """Criterion 9: `made_ms` from the page and `upload_ms` from the share in X-About; X-Held-Ms and X-Waited-Ms on the answer."""
    post(share, PNG, {"made_ms": 120, "upload_ms": "from the page, replaced"})
    status, headers, _ = latest(share)
    about = json.loads(headers["X-About"])
    assert status == 200 and about["made_ms"] == "120" and re.fullmatch(r"\d+", about["upload_ms"])
    assert re.fullmatch(r"\d+", headers["X-Held-Ms"]) and re.fullmatch(r"\d+", headers["X-Waited-Ms"])
    _, number, _, told = browser_share.latest(share.address, 0)
    assert number == 1 and isinstance(told["held_ms"], int) and isinstance(told["waited_ms"], int) and told["made_ms"] == "120"


def test_a_question_that_waited_says_how_long(share, monkeypatch):
    """Criterion 9: the question waits for picture 2, which is held for no time at all before it is given."""
    monkeypatch.setattr(browser_share, "WAIT", 6.0)
    post(share, picture(1))
    _, came = readers(share)
    asked, began = [], time.monotonic()
    question = threading.Thread(target=lambda: asked.append(browser_share.latest(share.address, 1)))
    question.start()
    assert came.wait(10), "the reader's question did not reach the share"
    seen = time.monotonic()  # no earlier than the question began to wait
    sent = time.monotonic()
    post(share, picture(2))  # the question waited at least from `seen` to `sent`, and at most from `began` to its end
    waiting.held(question, 10, "question ended")
    told = asked[0][3]
    assert int((sent - seen) * 1000) - 1 <= told["waited_ms"] <= (time.monotonic() - began) * 1000 + 1 and told["held_ms"] < 1000


def test_the_timing_line_tells_the_rate_and_each_part_of_the_age():
    """D6: the minute line of `browser-app` in development mode, from made records."""
    records = [{"made_ms": 100 + i, "upload_ms": 10, "held_ms": 40, "trip_ms": 150, "unpacking_ms": 30, "waiting_ms": 5 * i}
               for i in range(10)] + [{"made_ms": None, "upload_ms": 9, "held_ms": 1, "trip_ms": 140, "unpacking_ms": 30, "waiting_ms": 0}]
    assert browser_share.timing_line(records, 60) == (
        "In the last 60 s, LeafPeek took 11 pictures, 0.18 a second. Age of a new picture, from Chrome giving it to the engine "
        "taking it, in ms: median 357, 90th percentile 384; made 104.5 and 109; uploaded 10 and 10; held at the share 40 and 40; "
        "the trip 150 and 150; unpacking 30 and 30; waiting for the engine 22.5 and 45 (median and 90th percentile).")
    assert browser_share.timing_line([], 60) == "In the last 60 s, LeafPeek took 0 pictures, 0.00 a second."


def test_the_share_s_ten_second_line_tells_what_readers_took():
    """D7: pictures taken a second and megabytes given a second, the network load where it is sent."""
    assert browser_share._ten_second_line(40, 38, 190_000_000, 10) == (
        "40 pictures in the last 10 seconds; readers took 3.8 a second, and were given 19.0 MB a second.")


def test_the_share_counts_what_it_gives(share):
    """D7: pictures given to readers that take, and the bytes of every picture given."""
    post(share, PNG)
    latest(share)
    ask(share, "GET", "/latest?after=0&watch=1", X_LeafPeek="reader")
    assert (share.given, share.given_bytes) == (1, 2 * len(PNG))


def test_the_reader_keeps_every_part_of_each_picture_s_age(share):
    """D6: one picture read from the real share by `SharedInput`; every part told, none below 0."""
    frames = SharedInput(share.address)
    kept, real = threading.Event(), frames._keep
    frames._keep = lambda record: (real(record), kept.set())
    frames.open()
    try:
        post(share, picture(1), {"made_ms": 120})
        within(frames)
        assert kept.wait(10), "the reader kept no timing"
        (record,) = frames.timings(60)
        assert record["made_ms"] == 120 and all(record[name] is not None and record[name] >= 0 for name in browser_share.TIMED)
    finally:
        frames.close()
