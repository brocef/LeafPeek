"""`leafpeek browser-check`: the page's server reads pictures from the browser, and refuses what is not its own."""

from __future__ import annotations

import http.client
import json
import re
import threading
from pathlib import Path

import cv2
import pytest
from test_status_bar import EXPECTED, frame_with
from test_web_page import MIXED, REFUSED_NAMES, as_peer, closed_without_answer, named, refused_before_the_body, short_post

from leafpeek import look
from leafpeek.tools import browser_check


@pytest.fixture
def check(tmp_path):
    one = browser_check.Check(tmp_path / "kept", port=0)
    one.start()
    yield one
    one.stop()


def post(check, path, body, host=None, origin=None, **headers):
    connection = http.client.HTTPConnection(check.address, timeout=30)
    connection.putrequest("POST", path, skip_host=True)
    connection.putheader("Host", host or check.address)
    connection.putheader("Origin", origin or f"http://{check.address}")
    for name, value in {"Content-Length": str(len(body)), **headers}.items():
        connection.putheader(name.replace("_", "-"), value)
    connection.endheaders()
    connection.send(body)
    answer = connection.getresponse()
    return answer.status, answer.read()


def test_a_picture_is_read_and_kept(check):
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    status, body = post(check, "/picture", png, X_About=json.dumps({"format": "NV12", "browser": "Test 1"}))
    assert status == 200
    found = json.loads(body)
    assert found["level"] == EXPECTED["level-41"]["level"] and found["exp"] == EXPECTED["level-41"]["exp"]
    assert found["format"] == "NV12" and found["size"] == [1366, 768] and found["double_size"] is False
    assert sorted(p.name for p in (check.folder).iterdir()) == ["001.json", "001.png"]
    status, body = post(check, "/done", b"{}")
    assert status == 200 and b"pixel format: NV12" in body and b"level: 41" in body and check.done.is_set()


def test_the_page_is_served_only_to_its_own_address(check):
    connection = http.client.HTTPConnection(check.address, timeout=10)
    connection.request("GET", "/?seconds=5")  # as the command opens it
    page = connection.getresponse()
    assert page.status == 200 and b"getDisplayMedia" in page.read()
    connection.request("GET", "/", headers={"Host": "evil.example"})
    assert connection.getresponse().status == 403


def get(check, path, host=None):
    connection = http.client.HTTPConnection(check.address, timeout=10)
    connection.request("GET", path, headers={"Host": host or check.address})
    answer = connection.getresponse()
    return answer.status, answer.getheader("Content-Type"), answer.read()


def test_the_page_and_a_picture_are_taken_as_localhost(check):
    """The localhost item, criteria 1 and 2."""
    port = check.server.server_port
    for host in (f"localhost:{port}", f"LocalHost:{port}"):
        assert get(check, "/?seconds=5", host=host)[0] == 200
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    status, _ = post(check, "/picture", png, host=f"localhost:{port}", origin=f"http://localhost:{port}",
                     X_About=json.dumps({"format": "NV12", "browser": "Test 1"}))
    assert status == 200 and len(check.results) == 1


@pytest.mark.parametrize("name", REFUSED_NAMES)
def test_every_other_name_is_refused(check, name):
    """The localhost item, criterion 3: a GET, and a POST whose Origin is the same name (a rebinding pair)."""
    name = named(name, check.server.server_port)
    assert get(check, "/", host=name)[0] == 403
    assert refused_before_the_body(check.address, "/picture", name, f"http://{name}", 100) == 403
    assert not check.folder.exists() and not check.results


@pytest.mark.parametrize("host, origin", MIXED)
def test_an_origin_that_is_not_the_page_its_host_names_is_refused(check, host, origin):
    """The localhost item, criterion 3."""
    port = check.server.server_port
    assert refused_before_the_body(check.address, "/picture", named(host, port), named(origin, port), 100) == 403
    assert not check.folder.exists() and not check.results


def test_the_look_is_served_to_its_own_address(check):
    status, kind, body = get(check, "/look.css")
    assert status == 200 and kind == "text/css; charset=utf-8"
    assert body == look.text("look.css").encode("utf-8")
    assert body == Path(look.__file__).with_name("look.css").read_bytes().replace(b"\r\n", b"\n")
    assert get(check, "/look.css", host="evil.example")[0] == 403


def test_the_look_is_read_at_each_request(check, monkeypatch):
    """Two requests with the look changed between them: a server that kept the first answer would give it again."""
    monkeypatch.setattr(look, "text", lambda name: "/* first */")
    assert get(check, "/look.css")[2] == b"/* first */"
    monkeypatch.setattr(look, "text", lambda name: "/* changed */")
    assert get(check, "/look.css")[2] == b"/* changed */"


def test_the_page_links_the_look():
    page = browser_check.PAGE.read_text(encoding="utf-8")
    link = '<link rel="stylesheet" href="/look.css">'
    assert page.count(link) == 1 and page.index(link) < page.index("<style>")


def test_the_page_has_no_colour_of_its_own():
    page = browser_check.PAGE.read_text(encoding="utf-8")
    assert not re.findall(r"#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})\b", page)
    assert not re.findall(r"(?:rgba?|hsla?)\(", page, re.IGNORECASE)
    defined = set(re.findall(r"^\s*(--[\w-]+):", look.text("look.css"), re.MULTILINE))
    named = set(re.findall(r"var\((--[\w-]+)\)", page))
    assert named and named <= defined, named - defined


@pytest.mark.parametrize("change", ["origin", "host", "too_large", "not_png", "too_many_pixels"])
def test_what_is_not_its_own_is_refused(check, change):
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    if change == "too_large":  # only declared: the server must refuse before reading it
        status = refused_before_the_body(check.address, "/picture", check.address, f"http://{check.address}", browser_check.LARGEST + 1)
    elif change in ("origin", "host"):  # refused before the body is read, so none is sent (it would race the server's close)
        status = refused_before_the_body(check.address, "/picture", "evil.example" if change == "host" else check.address,
                                         "http://evil.example" if change == "origin" else f"http://{check.address}", len(png))
    else:
        if change == "too_many_pixels":  # a header that claims 40000 x 40000
            png = png[:16] + (40000).to_bytes(4, "big") * 2 + png[24:]
        status, _ = post(check, "/picture", b"GIF89a" + png if change == "not_png" else png)
    assert 400 <= status < 500 and not check.folder.exists() and not check.results
    if change == "too_many_pixels":  # refused by the size check, not by the broken checksum after it
        assert b"too large" in _


def test_the_inventory_s_items_and_the_shop_s_rows_are_listed():
    from chrome_like import through_browser
    from test_inventory import CONTENTS, with_items
    png = cv2.imencode(".png", through_browser(with_items(CONTENTS)))[1].tobytes()
    found = browser_check.read(png)
    assert found["inventory"] == ("use tab, 7 filled slots, 0 left unnamed: Mokbi Throwing Stars 700, Red Potion 63, Pumpkin Pie 552, Magic Potion 28, "
                                  "Warrior Potion 9, Return Scroll to Lith Harbor 4, Blue Potion 150")
    assert found["shop"] == "not read: not_open"


def test_runs_of_the_same_text_are_written_once():
    assert browser_check._grouped(["a 1", "a 1", "b", "a 1"]) == "a 1 x2, b, a 1"


def test_the_check_reads_from_a_kept_share_and_opens_no_port_of_its_own(tmp_path, monkeypatch, capsys):
    from leafpeek.tools import browser_share
    from leafpeek.tools.browser_share import Share
    monkeypatch.setattr(browser_share, "WAIT", 0.2)  # the check's last question waits this long for a picture that never comes
    share = Share(port=0)
    share.start()
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    served = []
    monkeypatch.setattr(browser_check, "QuietServer", lambda *a, **k: served.append(a))
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    real = share.after

    def after(number, wait):  # the page sends a picture when the check first asks, as it would while the check runs
        if share.arrived == 0:
            share.put(png, {"format": "NV12", "browser": "Test 1"})
        return real(number, wait)

    share.after = after
    try:
        code = browser_check.main(["--shared", "--share", share.address, "--seconds", "1"])
    finally:
        share.stop()
    out = capsys.readouterr().out
    assert code == 0 and served == [] and "level: 41" in out and "pixel format: NV12" in out
    assert list((tmp_path / "browser-check").glob("*/001.png"))


@pytest.fixture
def short_question(monkeypatch):
    """The check's question to a share that does not answer gives up after 0.3 s, not 3.5 s. A port that is bound but not listening
    refuses the question on Windows, after about 2 s, and leaves it unanswered on the Mac; the check takes both the same way."""
    from leafpeek.tools import browser_share
    real = browser_share.latest
    monkeypatch.setattr(browser_share, "latest", lambda address, after, timeout: real(address, after, timeout=0.3))


def test_the_check_says_when_no_share_is_running(capsys, short_question):
    import socket
    with socket.socket() as one:  # bound, not listening, until the check is done: no answer, and no other test can take it
        one.bind(("127.0.0.1", 0))
        port = one.getsockname()[1]
        assert browser_check.main(["--shared", "--share", f"127.0.0.1:{port}", "--seconds", "1"]) == 1
    assert f"Nothing answers at 127.0.0.1:{port}. Start leafpeek browser-share" in capsys.readouterr().out


def test_a_second_check_on_the_same_port_is_refused(tmp_path):
    """The port-checks item, criterion 6: on Windows SO_REUSEADDR would let a second check share the port without a word."""
    first = browser_check.Check(tmp_path / "one", 0)
    try:
        with pytest.raises(OSError):
            second = browser_check.Check(tmp_path / "two", first.server.server_port)
            second.server.server_close()
    finally:
        first.server.server_close()


@pytest.fixture
def opened(monkeypatch, tmp_path):
    """What the command asks the browser to open (nothing ever opens), with the data folder in tmp_path."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    found = []
    monkeypatch.setattr(browser_check.webbrowser, "open", lambda url, *a, **k: found.append(url))
    return found


@pytest.mark.parametrize("port", ["70000", "65536", "-1"])
def test_a_port_out_of_range_is_one_line_and_opens_nothing(opened, capsys, port):
    """The port-checks item, criteria 1 and 3."""
    assert browser_check.main([f"--port={port}"]) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and port in lines[0] and "65535" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not opened


def test_a_port_in_use_is_one_line_and_opens_nothing(opened, capsys):
    """The port-checks item, criteria 2 and 3."""
    import socket

    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        port = other.getsockname()[1]
        assert browser_check.main(["--port", str(port)]) == 1
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and str(port) in lines[0] and "--port" in lines[0] and "Traceback" not in printed.err
    assert printed.out == "" and not opened


def test_a_shared_check_ignores_the_port(capsys, short_question):
    """The port-checks item, criterion 5: with --shared it opens no port, so --port is not checked."""
    import socket
    with socket.socket() as one:  # bound, not listening, until the check is done: no answer, and no other test can take it
        one.bind(("127.0.0.1", 0))
        port = one.getsockname()[1]
        assert browser_check.main(["--shared", "--share", f"127.0.0.1:{port}", "--seconds", "1", "--port", "70000"]) == 1
    printed = capsys.readouterr()
    assert f"Nothing answers at 127.0.0.1:{port}." in printed.out and "65535" not in printed.err and "Traceback" not in printed.err


def test_a_picture_shorter_than_its_length_is_closed_without_an_answer(check):
    """Criterion 3 of the short-body item: closed with nothing sent back, nothing kept, and the page still answers."""
    check.server.idle = 0.5  # read at each connection the server accepts
    port = check.server.server_port
    assert closed_without_answer(port, short_post(port, "/picture", b"\x89PNG\r\n\x1a\n")) == b""
    check.server.idle = 10
    connection = http.client.HTTPConnection(check.address, timeout=10)
    try:
        connection.request("GET", "/", headers={"Host": check.address})
        assert connection.getresponse().status == 200
    finally:
        connection.close()
    assert check.results == []


@pytest.mark.parametrize("method", ["GET", "POST", "HEAD", "OPTIONS"])
def test_a_network_peer_is_closed_without_an_answer(check, method):
    """The home-network item, criterion 1: browser-check has no list, so another computer's connection is closed unanswered."""
    port = check.server.server_port
    assert check.server.server_address[0] == "127.0.0.1" and check.server.peers == ()
    as_peer(check.server, "192.168.1.30")
    request = f"{method} / HTTP/1.1\r\nHost: 192.168.1.20:{port}\r\nOrigin: http://192.168.1.20:{port}\r\nContent-Length: 0\r\n\r\n"
    assert closed_without_answer(port, request.encode()) == b""


def test_the_check_says_when_the_share_refused_it(share_named_otherwise, capsys):
    """The refused-reader item, criterion 1: a share that answers 403 is running, so "Nothing answers" would be wrong."""
    assert browser_check.main(["--shared", "--share", share_named_otherwise, "--seconds", "1"]) == 1
    printed = capsys.readouterr().out
    assert f"Reading the share at {share_named_otherwise}: it refused this reader (403)." in printed and "Nothing answers" not in printed


def answers(monkeypatch, *given):
    """The share's answers to the check's questions, in order; an error is raised. A question after the last one fails the test."""
    from leafpeek.tools import browser_share
    left = list(given)

    def latest(address, after, timeout):
        assert left, "the share was asked again"
        answer = left.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(browser_share, "latest", latest)
    return left


def test_a_refusal_after_pictures_ends_the_check_and_keeps_what_was_read(monkeypatch, tmp_path, capsys):
    """The refused-reader item, criterion 5: another error is waited out, a refusal is not, and the pictures read are reported."""
    from leafpeek.tools.browser_share import REFUSED, Answered
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    png = cv2.imencode(".png", frame_with("level-41").pixels)[1].tobytes()
    left = answers(monkeypatch, ("one", 1, png, {}), Answered(500), ("one", 2, png, {}), Answered(REFUSED))
    paused = []
    monkeypatch.setattr(browser_check.time, "sleep", paused.append)
    assert browser_check.main(["--shared", "--share", "127.0.0.1:1", "--seconds", "600"]) == 0
    assert paused == [1.0]  # after the 500 only
    printed = capsys.readouterr().out
    assert left == [] and "Reading the share at 127.0.0.1:1: it refused this reader (403)." in printed
    assert "pictures read: 2" in printed and "level: 41" in printed and "Pictures and readings kept in" in printed
    assert list((tmp_path / "browser-check").glob("*/001.png"))


def test_a_refusal_after_an_answer_without_a_picture_gives_only_the_reason(monkeypatch, tmp_path, capsys):
    """The refused-reader item, criterion 5: nothing was read, so there is nothing to report but the refusal."""
    from leafpeek.tools.browser_share import REFUSED, Answered
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    left = answers(monkeypatch, ("one", 0, b"", {}), Answered(REFUSED))
    assert browser_check.main(["--shared", "--share", "127.0.0.1:1", "--seconds", "600"]) == 1
    printed = capsys.readouterr().out
    assert left == [] and "it refused this reader (403)." in printed and "No pictures arrived" not in printed


@pytest.fixture
def share_named_otherwise(monkeypatch, tmp_path):
    """A real share, asked by a name it refuses: the address, whose name leads to 127.0.0.1 in this test only."""
    import socket

    from leafpeek.tools.browser_share import Share
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path))
    find = socket.getaddrinfo
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, *a, **k: find("127.0.0.1" if host == "pc.local" else host, *a, **k))
    share = Share(port=0)
    share.start()
    yield f"pc.local:{share.server.server_port}"
    share.stop()


def test_one_picture_at_another_scale_says_only_that_the_display_mode_is_unknown():
    """Work item 2026-12-18-tell-a-covered-status-bar-from-an-unsupported-display-setting: one picture cannot make 20 in a row."""
    from test_status_bar import _default_window
    ok, png = cv2.imencode(".png", _default_window())
    found = browser_check.read(png.tobytes())
    assert found["level"] == "not read: display_mode_unknown" and found["exp"] == "not read: display_mode_unknown"
