"""The page's server (leafpeek/host/web_page.py): bound to its port first, answering only once the host has started, and refusing a
port another program already uses, on Windows too (the overlay opt-in item's plan decisions 3 and 4)."""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

import pytest

import leafpeek
from leafpeek.engine.inputs import PushInput
from leafpeek.host import web_page


def test_a_server_bound_first_answers_the_view_once_started(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path)
    host.start()
    server = web_page.listen(0)
    try:
        web_page.start(server, host)
        with urllib.request.urlopen(f"http://127.0.0.1:{server.server_port}/view", timeout=10) as answer:
            assert answer.status == 200
            assert json.loads(answer.read()) == json.loads(json.dumps(host.view()))
    finally:
        server.shutdown()
        server.server_close()
        host.stop()


def test_start_says_where_the_page_is(tmp_path, capsys):
    host = leafpeek.Host(PushInput(), tmp_path)
    server = web_page.listen(0)
    try:
        web_page.start(server, host)
        assert capsys.readouterr().out == f"The plugins are at http://127.0.0.1:{server.server_port}\n"
    finally:
        server.shutdown()
        server.server_close()


def test_a_second_server_on_the_same_port_is_refused():
    """On Windows, where `SO_REUSEADDR` would let the second share the port, this checks plan decision 4."""
    first = web_page.listen(0)
    try:
        with pytest.raises(OSError):
            web_page.listen(first.server_port).server_close()
    finally:
        first.server_close()


def test_a_port_another_program_listens_on_is_refused():
    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        with pytest.raises(OSError):
            web_page.listen(other.getsockname()[1]).server_close()


def test_only_windows_keeps_a_port_to_itself():
    """Plan decision 4, from the platform layer. The Windows half of `bind_alone` is run only on Windows, by the test above."""
    from leafpeek import platform

    assert platform.reuse_closing_ports("Darwin") and not platform.reuse_closing_ports("Windows")

    class Socket:
        def setsockopt(self, *_):
            raise AssertionError("set on a Mac")

    platform.bind_alone(Socket(), "Darwin")


def test_every_leafpeek_server_keeps_its_port_to_itself(tmp_path):
    """The port-checks item: the page, the browser check and the share all bind as the page's server does (on Windows,
    without SO_REUSEADDR and for themselves alone)."""
    from leafpeek import platform
    from leafpeek.host.quiet_server import QuietServer
    from leafpeek.tools import browser_check
    from leafpeek.tools.browser_share import Share

    servers = [web_page.listen(0), browser_check.Check(tmp_path, 0).server, Share(port=0).server]
    try:
        assert all(isinstance(server, QuietServer) for server in servers)
        assert QuietServer.allow_reuse_address == platform.reuse_closing_ports()
    finally:
        for server in servers:
            server.server_close()


# `/send` answers a refusal with the host's reason (the view's additions for the web app, criteria 14 to 16).

@pytest.fixture
def page(tmp_path):
    host = leafpeek.Host(PushInput(), tmp_path, local=True)  # not started: `send` checks a message before it queues it
    server = web_page.listen(0)
    web_page.start(server, host)
    yield host, server.server_port
    server.shutdown()
    server.server_close()


def post(port, body: bytes):
    """The status, the content type and the body of the answer to `body` posted to `/send` as LeafPeek's own page would."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}/send", body, method="POST",
                                     headers={"Origin": f"http://127.0.0.1:{port}"})
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            return answer.status, answer.headers["Content-Type"], answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers["Content-Type"], error.read()


def test_a_refused_message_is_answered_with_the_host_s_reason(page):
    host, port = page
    message = {"type": "setting", "owner": "core", "name": "capture_delay", "value": 99}
    with pytest.raises(ValueError) as refused:
        host.send(message)
    assert str(refused.value) == "core's capture_delay must be a whole number from 0 to 30, not 99"
    assert post(port, json.dumps(message).encode()) == (400, "text/plain; charset=utf-8", str(refused.value).encode())


@pytest.mark.parametrize("body", [b"[1", b"\xff\xfe", '{"type": "turn", "plugin": "café", "on": true}'.encode("latin-1")])
def test_a_body_that_is_not_a_message_is_answered_with_one_sentence(page, body):
    status, kind, text = post(page[1], body)
    assert (status, kind, text) == (400, "text/plain; charset=utf-8", web_page.UNDERSTOOD.encode()) and b"Expecting" not in text


def answer_without_a_body(port, length):
    """The answer to `/send` with this `Content-Length` (none for None) and no body, the connection held open: a server that
    waited for the body would never answer, and the 2-second time limit fails the test."""
    lines = ["POST /send HTTP/1.1", f"Host: 127.0.0.1:{port}", f"Origin: http://127.0.0.1:{port}"]
    if length is not None:
        lines.append(f"Content-Length: {length}")
    with socket.create_connection(("127.0.0.1", port), timeout=2) as connection:
        connection.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8"))
        answer = b""
        while b"\r\n\r\n" not in answer or not answer.endswith(web_page.UNDERSTOOD.encode()):
            part = connection.recv(4096)  # a socket.timeout after 2 seconds fails the test
            assert part, f"the server closed the connection having sent {answer!r}"
            answer += part
    return answer


@pytest.mark.parametrize("length", [None, "abc", "-1", "+5", "5 "])
def test_a_length_that_is_not_plain_digits_is_answered_at_once_without_reading(page, length):
    """The client keeps its connection open and sends no body: the answer must not wait for one. `int()` would take "+5" and
    "5 " (and digits of other scripts, which cannot arrive here: headers are read as Latin-1), so the server does not use it alone."""
    answer = answer_without_a_body(page[1], length)
    assert answer.startswith(b"HTTP/1.0 400") or answer.startswith(b"HTTP/1.1 400")


@pytest.mark.parametrize("length", ["10001", "99999999999999999999", "9" * 5000, "0" * 5000 + "1"])
def test_a_length_above_ten_thousand_is_refused_without_reading(page, length):
    """Review round 1, finding 1: such a body was read only to 10,000 bytes, so a message padded with spaces past the limit was
    carried out. Nothing is read, so the answer comes with no body sent. Review round 2, finding 1: a length of more than 4300
    digits is more than `int()` will convert, and once got no answer at all. A length written with more digits than 10,000 has
    is refused whatever its value, so "0" * 5000 + "1" is refused too: no real client pads a length with zeros."""
    answer = answer_without_a_body(page[1], length)
    assert answer.startswith(b"HTTP/1.0 400") or answer.startswith(b"HTTP/1.1 400")


def test_a_message_of_exactly_ten_thousand_bytes_is_still_taken(page):
    body = json.dumps({"type": "turn", "plugin": "debugger", "on": False}).encode()
    assert post(page[1], body.ljust(10_000))[0] == 204


def test_a_message_the_host_takes_and_the_page_itself_are_unchanged(page):
    port = page[1]
    assert post(port, json.dumps({"type": "turn", "plugin": "debugger", "on": False}).encode())[0] == 204
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=10) as answer:
        assert answer.read() == web_page.PAGE.encode()


def test_a_reason_holding_half_a_letter_is_still_answered(page):
    """Plan decision 8: a lone surrogate from `\\ud800` in the JSON is written as `\\ud800`, not left to fail."""
    status, _, text = post(page[1], b'{"type": "setting", "owner": "\\ud800", "name": "x", "value": 1}')
    assert status == 400 and text == "there are no settings of '\\ud800'".encode()


# The local web app (its spec's criteria 13, 18, 19, 28 and 30): what the app sends reaches the files, what the server gives in
# each connection state, the test plugin with every part, and the web tests' hand copies held to their sources.

import runpy
import shutil
import threading
import time
from pathlib import Path

import yaml

from leafpeek.host import plugins as host_plugins
from leafpeek.host import ui_parts as host_ui_parts

TESTS = Path(__file__).parent
WEB_TESTS = TESTS.parent / "web" / "library" / "test" / "pages"
EVERY_PART = TESTS / "plugins" / "every_part"


def _until(true, seconds=15.0):
    """Waits for `true()`; the time limit is only a safety net."""
    end = time.monotonic() + seconds
    while not (found := true()):
        assert time.monotonic() < end, "it did not happen"
        time.sleep(0.05)
    return found


def _fake_host(tmp_path, monkeypatch, *names, settings=None):
    """A local host with these test plugins, its settings files written first from `settings` ({owner: {name: value}})."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    for name in names:
        shutil.copytree(TESTS / "plugins" / name, tmp_path / "more" / name)
    for owner, values in (settings or {}).items():
        file = tmp_path / "player" / "settings" / ("core.yaml" if owner == "core" else f"plugins/{owner}.yaml")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(yaml.safe_dump(values), encoding="utf-8")
    return leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"], local=True)


def _entry(host, name):
    return next(p for p in host.view()["plugins"] if p["name"] == name)


def _file(host, owner):
    path = host.settings_file(owner)
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


@pytest.fixture
def served(tmp_path, monkeypatch):
    """A started fake host with the settings plugin, served; gives the host and the port."""
    host = _fake_host(tmp_path, monkeypatch, "settings", "kill_counter_rows")
    host.start()
    server = web_page.serve(host, 0)
    yield host, server.server_port
    server.shutdown()
    server.server_close()
    host.stop()


def _types(parts):
    for part in parts:
        yield part["type"]
        yield from _types(part.get("parts", []))
        for row in part.get("rows", []):
            yield from _types(row.get("detail", []))


def test_the_every_part_plugin_draws_all_ten_types(tmp_path, monkeypatch):
    host = _fake_host(tmp_path, monkeypatch, "every_part")
    host.start()
    try:
        panel = _until(lambda: _entry(host, "every_part")["panel"])
    finally:
        host.stop()
    read = host_ui_parts.read({"panel": panel})["panel"]
    assert set(_types(read)) == {"row", "pairs", "stat", "progress", "notice", "table", "section", "chart", "chips", "input"}
    paged = next(p for p in read if p["type"] == "table" and p["id"] == "listings")
    assert (paged["total"], paged["offset"], len(paged["rows"])) == (1240, 50, 50)
    assert any(row["detail"] and row["id"] for p in read if p["type"] == "table" for row in p["rows"])
    chart = next(p for p in read if p["type"] == "chart")
    assert chart["ranges"] and chart["clip"] is not None
    chips = next(p for p in read if p["type"] == "chips")
    assert chips["chosen"] == "all" and next(p for p in read if p["type"] == "input")["id"] == "search"


def test_many_rows_fills_the_drawing_to_just_under_every_limit():
    """Criterion 28: the numbers fixed in main.py, counted against the real limits."""
    parts = runpy.run_path(str(EVERY_PART / "main.py"), run_name="every_part")["parts"]
    message = {"type": "draw", "shapes": [], "panel": [part.message() for part in parts(True)], "data": None}
    host_plugins.Drawing.of(message)  # raises when over a limit
    count = host_ui_parts.Count()
    host_ui_parts.check_panel(message["panel"], count)
    assert 1470 <= count.entries <= host_plugins.MOST_PANEL == 1500
    assert 19_600 <= count.letters <= host_plugins.MOST_LETTERS == 20_000
    assert 3920 <= count.points <= host_plugins.MOST_POINTS == 4000
    assert 196 <= count.ids <= host_plugins.MOST_IDS == 200


def test_many_rows_is_drawn_with_no_problem(tmp_path, monkeypatch):
    host = _fake_host(tmp_path, monkeypatch, "every_part", settings={"every_part": {"many_rows": True}})
    host.start()
    try:
        entry = _until(lambda: (found := _entry(host, "every_part"))["panel"] and found)
    finally:
        host.stop()
    assert entry["problem"] == "" and entry["settings"]["many_rows"] is True
    assert any(part["type"] == "table" and part.get("title") == "Many rows" for part in entry["panel"])


def test_the_web_tests_copy_of_the_core_s_declarations_is_the_host_s(tmp_path, monkeypatch):
    """Criterion 30."""
    copy = json.loads((WEB_TESTS / "core-declarations.json").read_text(encoding="utf-8"))
    assert copy == json.loads(json.dumps(_fake_host(tmp_path, monkeypatch).view()["declarations"]["core"]))


def test_the_web_tests_copy_of_the_kill_counter_s_panel_is_what_it_draws(served):
    """Criterion 30."""
    host, _ = served
    panel = _until(lambda: _entry(host, "kill_counter_rows")["panel"])
    assert json.loads((WEB_TESTS / "kill-counter.json").read_text(encoding="utf-8")) == json.loads(json.dumps(panel))


def test_run_and_show_on_game_reach_the_plugin_s_file(served):
    """Criterion 13, the Python half: what the page's two switches send."""
    host, port = served
    for message in ({"type": "turn", "plugin": "settings", "on": False},
                    {"type": "setting", "owner": "settings", "name": "shown", "value": False}):
        assert post(port, json.dumps(message).encode())[0] == 204
    _until(lambda: _file(host, "settings").get("started") is False and _file(host, "settings").get("shown") is False)
    assert host.settings_file("settings") == host.settings_folder / "plugins" / "settings.yaml"


def test_each_kind_of_setting_the_form_sends_reaches_its_file(served):
    """Criterion 18, the Python half."""
    host, port = served
    sent = [("settings", "rows_shown", 12), ("settings", "scale", 2.5), ("settings", "enabled", False),
            ("settings", "greeting", "hi there"), ("core", "font_set", "windows")]
    for owner, name, value in sent:
        message = {"type": "setting", "owner": owner, "name": name, "value": value}
        assert post(port, json.dumps(message).encode())[0] == 204
    _until(lambda: all(_file(host, owner).get(name) == value for owner, name, value in sent))
    refused = post(port, json.dumps({"type": "setting", "owner": "core", "name": "capture_delay", "value": 99}).encode())
    assert refused[0] == 400 and refused[2] == b"core's capture_delay must be a whole number from 0 to 30, not 99"


def test_what_the_server_gives_in_each_connection_state(tmp_path, monkeypatch):
    """Criterion 19, the Python half (spec Decision 9): reading waits with no pictures; a stopped server refuses the
    connection; a view held 3 seconds is not answered within the connection's 2 seconds."""
    host = _fake_host(tmp_path, monkeypatch)
    host.start()
    server = web_page.serve(host, 0)
    address = f"http://127.0.0.1:{server.server_port}/view"
    try:
        with urllib.request.urlopen(address, timeout=10) as answer:
            assert json.loads(answer.read())["reading"]["state"] == "waiting"
    finally:
        server.shutdown()
        server.server_close()
        host.stop()
    with pytest.raises(urllib.error.URLError) as refused:
        urllib.request.urlopen(address, timeout=10)
    assert isinstance(refused.value.reason, ConnectionRefusedError)

    released = threading.Event()

    class Slow:
        def view(self):
            released.wait(3)
            return {}

    slow = web_page.serve(Slow(), 0)
    try:
        started = time.monotonic()
        with pytest.raises((TimeoutError, urllib.error.URLError)):
            urllib.request.urlopen(f"http://127.0.0.1:{slow.server_port}/view", timeout=2)
        assert time.monotonic() - started < 2.9
    finally:
        released.set()
        slow.shutdown()
        slow.server_close()
