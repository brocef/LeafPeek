"""The page's server (leafpeek/host/web_page.py): bound to its port first, answering only once the host has started, and refusing a
port another program already uses, on Windows too (the overlay opt-in item's plan decisions 3 and 4)."""

from __future__ import annotations

import http.client
import json
import os
import socket
import urllib.error
import urllib.request

import pytest

import leafpeek
from leafpeek.engine.inputs import PushInput
from leafpeek.host import web_page


def view_made_for(host, monkeypatch, ask):
    """What `ask()` gives, a question for `/view`, and the view the host made to answer it, as JSON gives it back. A view asked of
    the host before or after the question may differ: the plugins go on drawing."""
    made, view = [], host.view

    def kept():
        seen = view()
        made.append(json.loads(json.dumps(seen)))
        return seen

    with monkeypatch.context() as patched:
        patched.setattr(host, "view", kept)
        answer = ask()
    assert len(made) == 1, "the host was asked for one view"
    return answer, made[0]


def test_a_server_bound_first_answers_the_view_once_started(tmp_path, monkeypatch):
    host = leafpeek.Host(PushInput(), tmp_path)
    host.start()
    server = web_page.listen(0)
    try:
        web_page.start(server, host)
        (status, body, _), view = view_made_for(host, monkeypatch, lambda: ask(server.server_port, "/view"))
        assert status == 200 and json.loads(body) == view and view["plugins"]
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
    message = {"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 0}
    with pytest.raises(ValueError) as refused:
        host.send(message)
    assert str(refused.value) == "core's screenshots_kept must be a whole number from 1 to 100000, not 0"
    assert post(port, json.dumps(message).encode()) == (400, "text/plain; charset=utf-8", str(refused.value).encode())


@pytest.mark.parametrize("body", [b"[1", b"\xff\xfe", '{"type": "turn", "plugin": "café", "on": true}'.encode("latin-1")])
def test_a_body_that_is_not_a_message_is_answered_with_one_sentence(page, body):
    status, kind, text = post(page[1], body)
    assert (status, kind, text) == (400, "text/plain; charset=utf-8", web_page.UNDERSTOOD.encode()) and b"Expecting" not in text


def answer_without_a_body(port, length):
    """The answer to `/send` with this `Content-Length` (none for None) and no body, the connection held open: a server that
    waited for the body would close the connection after 10 seconds without an answer, which fails the test."""
    lines = ["POST /send HTTP/1.1", f"Host: 127.0.0.1:{port}", f"Origin: http://127.0.0.1:{port}"]
    if length is not None:
        lines.append(f"Content-Length: {length}")
    with socket.create_connection(("127.0.0.1", port), timeout=15) as connection:
        connection.sendall(("\r\n".join(lines) + "\r\n\r\n").encode("utf-8"))
        answer = b""
        while b"\r\n\r\n" not in answer or not answer.endswith(web_page.UNDERSTOOD.encode()):
            part = connection.recv(4096)  # a socket.timeout fails the test too
            assert part, f"the server closed the connection having sent {answer!r}"
            answer += part
    return answer


def refused_before_the_body(address, path, host, origin, length):
    """The status of a POST whose headers promise `length` bytes that are never sent. A server that refuses before reading
    answers at once; one that waited for the body would give no answer within 10 seconds, which fails the test. The body is
    not sent because a server that has answered and closed makes Windows abort the connection when it then arrives, and
    throw the answer away."""
    connection = http.client.HTTPConnection(address, timeout=10)
    try:
        connection.putrequest("POST", path, skip_host=True)
        connection.putheader("Host", host)
        if origin is not None:
            connection.putheader("Origin", origin)
        connection.putheader("Content-Length", str(length))
        connection.endheaders()
        return connection.getresponse().status
    finally:
        connection.close()


# Names a server must refuse, and pairs of Host and Origin a POST is refused with (the localhost item, criterion 3).
REFUSED_NAMES = ("localhost", "localhost.:{port}", "app.localhost:{port}", "[::1]:{port}", "localhost:{other}",
                 "elsewhere.example:{port}")
MIXED = (("localhost:{port}", "http://127.0.0.1:{port}"), ("127.0.0.1:{port}", "http://localhost:{port}"), ("localhost:{port}", None))


def named(text, port):
    """One of REFUSED_NAMES or MIXED's texts for a server on `port`."""
    return None if text is None else text.format(port=port, other=port + 1)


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
        assert answer.read() == (Path(web_page.__file__).with_name("web") / "app" / "index.html").read_bytes()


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

import waiting
from unopenable import close_folder
from leafpeek.host import plugins as host_plugins
from leafpeek.host import ui_parts as host_ui_parts
from leafpeek.host.item_icons import ItemIcons

TESTS = Path(__file__).parent
WEB_TESTS = TESTS.parent / "web" / "library" / "test" / "pages"
EVERY_PART = TESTS / "plugins" / "every_part"


def _until(true, seconds=15.0):
    """Waits for `true()` and returns what it gave; the time limit is only a safety net. The host's threads signal nothing a
    test could wait on, so this looks again through tests/waiting.py."""
    found = []
    waiting.until(lambda: found.append(true()) or found[-1], seconds, "it did not happen")
    return found[-1]


def _fake_host(tmp_path, monkeypatch, *names, settings=None):
    """A local host with these test plugins and icons, as `leafpeek run` has, its settings files written first from `settings` ({owner: {name: value}})."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    for name in names:
        shutil.copytree(TESTS / "plugins" / name, tmp_path / "more" / name)
    for owner, values in (settings or {}).items():
        file = tmp_path / "player" / "settings" / ("core.yaml" if owner == "core" else f"plugins/{owner}.yaml")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(yaml.safe_dump(values), encoding="utf-8")
    return leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"], local=True, icons=ItemIcons(tmp_path / "item-icons"))


def _entry(host, name):
    return next(p for p in host.view()["plugins"] if p["name"] == name)


def _file(host, owner):
    """What the file holds; nothing while the host is replacing it, when Windows can refuse to open it for a moment."""
    try:
        return yaml.safe_load(host.settings_file(owner).read_bytes())
    except (FileNotFoundError, PermissionError):
        return {}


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
    """Criterion 28: the numbers fixed in main.py, counted against the real limits. The line the plugin writes stays within
    what the host reads of one message."""
    plugin = runpy.run_path(str(EVERY_PART / "main.py"), run_name="every_part")
    message = {"type": "draw", "shapes": [], "panel": [part.message() for part in plugin["parts"](True)], "data": plugin["many_data"]()}
    host_plugins.Drawing.of(message)  # raises when over a limit, its data's included
    assert len(json.dumps(message)) <= 0.97 * host_plugins.LONGEST
    count = host_ui_parts.Count()
    host_ui_parts.check_panel(message["panel"], count)
    assert 1470 <= count.entries <= host_plugins.MOST_PANEL == 1500
    # review round 2, finding 1: at least 200 letters of room, for a search and later pages
    assert 19_600 <= count.letters <= host_plugins.MOST_LETTERS - 200 == 19_800
    assert 3920 <= count.points <= host_plugins.MOST_POINTS == 4000
    assert 196 <= count.ids <= host_plugins.MOST_IDS == 200


@pytest.mark.parametrize("search, offset", [("Item 11", 50), ("Item 1", 300), ("", 1150), ("Item 12", 0)])
def test_many_rows_stays_under_every_limit_after_a_search_and_paging(search, offset):
    """Review round 2, finding 1: a search adds its notice and the input's value, and later pages have longer names. "Item 11"
    and "Item 1" at these pages, and the last full page with no search, show 50 names of 9 letters ("Item 1xxx"); "Item 12"
    is the search the review counted over the limit."""
    plugin = runpy.run_path(str(EVERY_PART / "main.py"), run_name="every_part")
    if search:
        plugin["searched"](search)
    plugin["page"](offset)
    message = {"type": "draw", "shapes": [], "panel": [part.message() for part in plugin["parts"](True)], "data": plugin["many_data"]()}
    listings = next(part for part in message["panel"] if part.get("id") == "listings")
    assert listings["offset"] == offset
    if search != "Item 12":
        assert len(listings["rows"]) == 50 and all(len(row["cells"][0]) == 9 for row in listings["rows"])
    host_plugins.Drawing.of(message)  # raises when over a limit
    count = host_ui_parts.Count()
    host_ui_parts.check_panel(message["panel"], count)
    assert count.letters <= host_plugins.MOST_LETTERS and count.entries <= host_plugins.MOST_PANEL
    assert count.points <= host_plugins.MOST_POINTS and count.ids <= host_plugins.MOST_IDS


def test_many_rows_is_drawn_with_no_problem(tmp_path, monkeypatch):
    host = _fake_host(tmp_path, monkeypatch, "every_part", settings={"every_part": {"many_rows": True}})
    def drawn():
        found = host.view()
        return found if next(p for p in found["plugins"] if p["name"] == "every_part")["panel"] else None

    host.start()
    try:
        view = _until(drawn)
    finally:
        host.stop()
    entry = next(p for p in view["plugins"] if p["name"] == "every_part")
    assert entry["problem"] == "" and entry["settings"]["many_rows"] is True
    assert any(part["type"] == "table" and part.get("title") == "Many rows" for part in entry["panel"])
    # review round 1, finding 2: the view as /view answers it is near the worst case the parts item measured (992,352 bytes)
    assert len(json.dumps(view).encode()) >= 900_000


def test_the_web_tests_copy_of_the_core_s_declarations_is_the_host_s(tmp_path, monkeypatch):
    """Criterion 30."""
    copy = json.loads((WEB_TESTS / "core-declarations.json").read_text(encoding="utf-8"))
    assert copy == json.loads(json.dumps(_fake_host(tmp_path, monkeypatch).view()["declarations"]["core"]))


def test_the_web_tests_copy_of_the_kill_counter_s_panel_is_what_it_draws(served):
    """Criterion 30."""
    host, _ = served
    panel = _until(lambda: _entry(host, "kill_counter_rows")["panel"])
    assert json.loads((WEB_TESTS / "kill-counter.json").read_text(encoding="utf-8")) == json.loads(json.dumps(panel))


def test_run_reaches_the_plugin_s_file(served):
    """Criterion 13, the Python half: what the page's switch sends."""
    host, port = served
    assert post(port, json.dumps({"type": "turn", "plugin": "settings", "on": False}).encode())[0] == 204
    _until(lambda: _file(host, "settings").get("started") is False)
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
    refused = post(port, json.dumps({"type": "setting", "owner": "core", "name": "screenshots_kept", "value": 0}).encode())
    assert refused[0] == 400 and refused[2] == b"core's screenshots_kept must be a whole number from 1 to 100000, not 0"


def test_what_the_server_gives_in_each_connection_state(tmp_path, monkeypatch):
    """Criterion 19, the Python half (spec Decision 9): reading waits with no pictures; a stopped server refuses the
    connection; a view that is held is not answered within the time the client waits (0.5 s here, 2 s in the web library)."""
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
            waiting.held(released, 10, "the test let the slow page answer")
            return {}

    slow = web_page.serve(Slow(), 0)
    try:
        started = time.monotonic()
        with pytest.raises((TimeoutError, urllib.error.URLError)):
            urllib.request.urlopen(f"http://127.0.0.1:{slow.server_port}/view", timeout=0.5)
        assert time.monotonic() - started < 8  # the client's own 0.5 s, not the view's answer, which waits until it is released
    finally:
        released.set()
        slow.shutdown()
        slow.server_close()


# Serving the app (the local web app's spec, criteria 1, 2, 3, 6 and 7).

import re
import stat
import sys
from html.parser import HTMLParser

from leafpeek.host.host import PANEL

BUILT = Path(web_page.__file__).with_name("web") / "app"
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src 'self'; "
       "frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'")


def ask(port: int, path: str, **headers: str) -> tuple[int, bytes, dict]:
    """A GET with this server's own Host header unless one is given; the status, body and headers, for an error answer too."""
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", headers={"Host": f"127.0.0.1:{port}", **headers})
    try:
        with urllib.request.urlopen(request, timeout=10) as answer:
            return answer.status, answer.read(), dict(answer.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers)


def _raw(port: int, path: str) -> int:
    """The status of a GET sent with `path` exactly as written (urllib would leave `..` alone, but this says so plainly)."""
    with socket.create_connection(("127.0.0.1", port), timeout=10) as connection:
        connection.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode())
        answer = b""
        while chunk := connection.recv(65536):
            answer += chunk
    return int(answer.split(b" ", 2)[1])


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.inline_scripts, self.styles = [], 0, 0

    def handle_starttag(self, tag, attributes):
        found = dict(attributes)
        self.links += [found[name] for name in ("src", "href") if found.get(name)]
        self.inline_scripts += tag == "script" and not found.get("src")
        self.styles += tag == "style" or "style" in found


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A served fake host, with two plugins of its own: `plain` (no page of its own) and `own page` (one, in a folder with a
    space); gives the host and the port."""
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    for name, own in (("plain", False), ("own page", True)):
        folder = tmp_path / "more" / name
        folder.mkdir(parents=True)
        (folder / "plugin.yaml").write_text(f"title: {name.title()}\ncommand: [python, main.py]\non: false\n", encoding="utf-8")
        if own:
            (folder / "web").mkdir()
            (folder / "web" / "index.html").write_text("<p>its own page</p>", encoding="utf-8")
    host = leafpeek.Host(PushInput(), tmp_path / "player", [tmp_path / "more"], local=True)
    server = web_page.serve(host, 0)
    yield host, server.server_port
    server.shutdown()
    server.server_close()


def test_the_app_is_served_with_no_node(tmp_path, monkeypatch):
    """Criterion 1: a `node` and an `npm` on PATH that each write a file when run are never run."""
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("node", "npm"):
        tool = tools / name
        tool.write_text(f"#!/bin/sh\necho ran > '{tmp_path / name}.ran'\n", encoding="utf-8")
        tool.chmod(tool.stat().st_mode | stat.S_IXUSR)
        (tools / f"{name}.cmd").write_text(f"@echo ran > \"{tmp_path / name}.ran\"\r\n", encoding="utf-8")
    monkeypatch.setenv("PATH", f"{tools}{os.pathsep}{os.environ['PATH']}")
    host = leafpeek.Host(PushInput(), tmp_path / "player", local=True)
    server = web_page.serve(host, 0)
    try:
        status, body, _ = ask(server.server_port, "/")
        assert status == 200 and body == (BUILT / "index.html").read_bytes()
        links = _Links()
        links.feed(body.decode("utf-8"))
        assert links.links and [(link, ask(server.server_port, link)[0]) for link in links.links] == [(link, 200) for link in links.links]
    finally:
        server.shutdown()
        server.server_close()
    assert not list(tmp_path.glob("*.ran"))


def test_only_a_plugin_s_own_page_is_served(app):
    """Criterion 2."""
    host, port = app
    assert not hasattr(web_page, "PAGE")
    own = ask(port, "/plugins/own%20page")
    assert own[:2] == (200, b"<p>its own page</p>") and own[2]["Content-Security-Policy"] == "sandbox allow-scripts"
    assert [ask(port, path)[0] for path in ("/plugins/plain", "/plugins/nobody", "/plugins/own page".replace(" ", "%2"),
                                            "/plugins/%ff", "/plugins/")] == [404] * 5
    assert host.page("plain") == PANEL


def test_nothing_else_names_a_file(app):
    """Criterion 3."""
    _, port = app
    paths = ("/x", "/built-from.json", "/assets/../index.html", "/%2e%2e/web_page.py", "/plugins/../plugin.yaml")
    assert [_raw(port, path) for path in paths] == [404] * 5
    assert ask(port, "/", Host="elsewhere.example")[0] == ask(port, "/view", Host="localhost")[0] == 403
    no_origin = urllib.request.Request(f"http://127.0.0.1:{port}/send", b'{"type": "turn", "plugin": "plain", "on": true}')
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(no_origin, timeout=10)
    assert refused.value.code == 403


def test_the_page_opens_as_localhost_too(app, monkeypatch):
    """The localhost item, criteria 1 and 2: the page, its view and the look answer to localhost in any case, and a message
    posted from a page opened as localhost is taken."""
    host, port = app
    for path in ("/", "/view", "/look.css"):
        assert ask(port, path, Host=f"localhost:{port}")[0] == 200
    assert ask(port, "/", Host=f"LocalHost:{port}")[0] == 200
    sent = []
    monkeypatch.setattr(host, "send", sent.append)
    message = {"type": "turn", "plugin": "plain", "on": True}
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.request("POST", "/send", json.dumps(message).encode(),
                           headers={"Host": f"localhost:{port}", "Origin": f"http://localhost:{port}"})
        assert connection.getresponse().status == 204
    finally:
        connection.close()
    assert sent == [message]


@pytest.mark.parametrize("name", REFUSED_NAMES)
def test_every_other_name_is_refused(app, name):
    """The localhost item, criterion 3: a GET, and a POST whose Origin is the same name (a rebinding pair)."""
    _, port = app
    name = named(name, port)
    assert ask(port, "/", Host=name)[0] == 403
    assert refused_before_the_body(f"127.0.0.1:{port}", "/send", name, f"http://{name}", 2) == 403


@pytest.mark.parametrize("host, origin", MIXED)
def test_an_origin_that_is_not_the_page_its_host_names_is_refused(app, host, origin):
    """The localhost item, criterion 3."""
    _, port = app
    assert refused_before_the_body(f"127.0.0.1:{port}", "/send", named(host, port), named(origin, port), 2) == 403


def test_every_app_file_has_the_policy_and_the_page_nothing_inline(app):
    """Criterion 6."""
    _, port = app
    outputs = json.loads((BUILT / "built-from.json").read_text(encoding="utf-8"))["outputs"]
    for path in ["/", *(f"/{name}" for name in outputs)]:
        status, _, headers = ask(port, path)
        assert (path, status, headers["Content-Security-Policy"]) == (path, 200, CSP)
    kinds = {name.rsplit(".", 1)[1]: ask(port, f"/{name}")[2]["Content-Type"] for name in outputs}
    assert kinds == {"html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8", "css": "text/css; charset=utf-8",
                     "png": "image/png"}
    page = _Links()
    page.feed((BUILT / "index.html").read_text(encoding="utf-8"))
    assert page.inline_scripts == page.styles == 0 and "style=" not in (BUILT / "index.html").read_text(encoding="utf-8")


def test_the_list_of_the_build_is_read_on_every_request(app, tmp_path, monkeypatch):
    """Criterion 7, in order on one running server."""
    _, port = app
    copy = tmp_path / "app"
    shutil.copytree(BUILT, copy)
    monkeypatch.setattr(web_page, "APP", copy)
    record = copy / "built-from.json"
    kept = record.read_bytes()
    missing = (500, web_page.MISSING.encode())
    assert ask(port, "/")[0] == 200
    record.unlink()
    assert ask(port, "/")[:2] == missing and ask(port, "/view")[0] == 200
    record.write_bytes(kept)
    assert ask(port, "/")[0] == 200
    for wrong in (b"not json", b"null", b'{"outputs": null}', b'{"outputs": {"index.html": 1}}', b"[" * 100_000):
        record.write_bytes(wrong)
        assert ask(port, "/")[:2] == missing, wrong[:20]
    record.write_bytes(b'{"outputs": {}}')  # a list naming no index.html
    assert ask(port, "/")[:2] == missing
    (tmp_path / "outside.js").write_text("// not the app's", encoding="utf-8")  # a listed path that climbs out is never served
    record.write_text(json.dumps({"outputs": {"index.html": "", "../outside.js": ""}}), encoding="utf-8")
    assert _raw(port, "/../outside.js") == 404 and ask(port, "/")[0] == 200
    record.write_bytes(kept)
    script = next(name for name in json.loads(kept)["outputs"] if name.endswith(".js"))
    (copy / script).unlink()
    assert ask(port, f"/{script}")[:2] == missing and ask(port, "/view")[0] == 200 and ask(port, "/")[0] == 200


def test_a_listed_path_with_a_colon_or_leading_out_through_a_link_is_never_served(app, tmp_path, monkeypatch):
    """Review round 1, finding 6: on Windows `C:` names a drive and `name:stream` a file's hidden stream, so a listed path with a
    colon is refused; and a listed path whose real place is outside the app's folder (here through a link) is refused too.

    On Windows `a:b.js` is on drive A, outside the app's folder, so it would be refused even without the colon check;
    `colon.js:stream` is a stream of a file inside it, which only the colon check refuses. On the Mac both are plain files."""
    _, port = app
    copy = tmp_path / "app"
    shutil.copytree(BUILT, copy)
    monkeypatch.setattr(web_page, "APP", copy)
    outputs = json.loads((copy / "built-from.json").read_text(encoding="utf-8"))["outputs"]
    try:
        (copy / "a:b.js").write_text("// a colon", encoding="utf-8")
    except OSError:  # Windows, where `a:` names a drive: only listed, since the server refuses it before reading
        pass
    (copy / "colon.js:stream").write_text("// a stream", encoding="utf-8")  # on Windows a hidden stream of colon.js
    (tmp_path / "outside.js").write_text("// not the app's", encoding="utf-8")
    listed = {**outputs, "a:b.js": "", "colon.js:stream": ""}
    try:
        (copy / "link.js").symlink_to(tmp_path / "outside.js")
        listed["link.js"] = ""
    except OSError:  # Windows without the right to make links: the colon case is still checked
        pass
    (copy / "built-from.json").write_text(json.dumps({"outputs": listed}), encoding="utf-8")
    assert [_raw(port, f"/{path}") for path in listed if path not in outputs] == [404] * (len(listed) - len(outputs))
    assert ask(port, "/")[0] == 200


def test_an_own_page_that_cannot_be_read_is_404(app, tmp_path, monkeypatch):
    """Review round 1, finding 8: the page removed, or made unreadable, between the host's check and the read."""
    host, port = app
    monkeypatch.setattr(host, "page", lambda name: tmp_path / "gone" / "index.html")
    assert ask(port, "/plugins/own%20page")[0] == 404
    monkeypatch.setattr(host, "page", lambda name: tmp_path)  # a folder, which cannot be read as a file
    assert ask(port, "/plugins/own%20page")[0] == 404


def test_a_web_folder_that_cannot_be_opened_leaves_the_view_answered_and_the_page_404(app, tmp_path, monkeypatch):
    host, port = app
    close_folder(monkeypatch, tmp_path / "more" / "own page" / "web")
    status, body = ask(port, "/view")[:2]
    assert status == 200 and {p["name"]: p["own_page"] for p in json.loads(body)["plugins"]}["own page"] is False
    assert ask(port, "/plugins/own%20page")[0] == 404


# A request that stops sending is closed without an answer (the short-body item).

def closed_without_answer(port: int, data: bytes) -> bytes:
    """Sends `data` (nothing, when empty) and reads until the server closes the connection; returns what came. A close in order
    and a reset both count as closed, also when they come before `data` is sent (a server that closes a connection as soon as
    it accepts it, as for a computer not let in). A `TimeoutError` after 5 seconds, from a server that never closed it, fails
    the test."""
    came = b""
    with socket.create_connection(("127.0.0.1", port), timeout=5) as connection:
        try:
            if data:
                connection.sendall(data)
            while part := connection.recv(4096):
                came += part
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
    return came


def short_post(port: int, path: str, body: bytes) -> bytes:
    """A `POST` to `path` that says its body is 100 bytes long, and sends `body`, which is shorter."""
    assert len(body) < 100
    head = [f"POST {path} HTTP/1.1", f"Host: 127.0.0.1:{port}", f"Origin: http://127.0.0.1:{port}", "Content-Length: 100"]
    return ("\r\n".join(head) + "\r\n\r\n").encode("utf-8") + body


def test_a_body_shorter_than_its_length_is_closed_without_an_answer(tmp_path, capfd, monkeypatch):
    """Criterion 1: the request is closed with nothing sent back and no message carried out, nothing is printed, and the page
    still answers afterwards."""
    host = leafpeek.Host(PushInput(), tmp_path, local=True)
    sent = []
    monkeypatch.setattr(host, "send", sent.append)
    server = web_page.listen(0)
    server.idle = 0.5
    try:
        web_page.start(server, host)
        port = server.server_port
        assert closed_without_answer(port, short_post(port, "/send", b"{}")) == b""
        server.idle = 10
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/view", timeout=10) as answer:
            assert answer.status == 200
        assert sent == []
        out, err = capfd.readouterr()
        assert err == "" and out == f"The plugins are at http://127.0.0.1:{port}\n"
    finally:
        server.shutdown()
        server.server_close()


def test_a_connection_that_sends_nothing_is_closed(tmp_path):
    """Criterion 2."""
    server = web_page.listen(0)
    server.idle = 0.5
    try:
        web_page.start(server, leafpeek.Host(PushInput(), tmp_path, local=True))
        assert closed_without_answer(server.server_port, b"") == b""
    finally:
        server.shutdown()
        server.server_close()


def test_every_leafpeek_server_limits_each_connection_to_ten_seconds(tmp_path):
    """Criterion 5: the page's server, the browser check's and the share's give each connection they accept a 10-second limit.
    No server thread runs: the test accepts the connection itself and reads the limit of the socket a handler would get."""
    from leafpeek.host.quiet_server import QuietServer
    from leafpeek.tools import browser_check
    from leafpeek.tools.browser_share import Share

    assert QuietServer.idle == 10
    for make in (lambda: web_page.listen(0), lambda: browser_check.Check(tmp_path, 0).server, lambda: Share(port=0).server):
        server = make()  # one at a time, so that a server that cannot be made leaves none of the others open
        try:
            with socket.create_connection(server.server_address, timeout=15):
                server.socket.settimeout(15)  # not 10: the limit read below must be the server's own
                connection, _ = server.get_request()
                try:
                    assert connection.gettimeout() == 10
                finally:
                    connection.close()
        finally:
            server.server_close()


def test_a_time_out_is_ordinary_and_prints_nothing(capsys):
    """Criterion 6."""
    server = web_page.listen(0)
    try:
        try:
            raise TimeoutError("timed out")
        except TimeoutError:
            server.handle_error(None, ("127.0.0.1", 0))
        assert capsys.readouterr().err == ""
    finally:
        server.server_close()


# The home-network item: the plugins' page with a list of computers let in (its spec, D3, D4, D6 and D7). No test binds
# 0.0.0.0: a server with a list is bound to 127.0.0.1, and told that each connection comes from another computer.

from leafpeek.host import quiet_server

LISTED, ARRIVED_AT = "192.168.1.30", "192.168.1.20"


def as_peer(server, peer, arrived_at=ARRIVED_AT):
    """Makes the server see each connection as coming from `peer` and arriving at `arrived_at` (the tests use no network)."""
    server.peer = lambda client_address: peer
    server.arrived_at = lambda connection: arrived_at


def sent_post(port, path, host, origin, body):
    """The status of a POST of `body` to `path` with these `Host` and `Origin` (none for None)."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        connection.putrequest("POST", path, skip_host=True)
        connection.putheader("Host", host)
        if origin is not None:
            connection.putheader("Origin", origin)
        connection.putheader("Content-Length", str(len(body)))
        connection.endheaders()
        connection.send(body)
        return connection.getresponse().status
    finally:
        connection.close()


@pytest.fixture
def listed(tmp_path, monkeypatch):
    """The plugins' page with 192.168.1.30 let in, bound to 127.0.0.1; gives the host, the server and the messages it took."""
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host = leafpeek.Host(PushInput(), tmp_path / "player", local=True)
    sent = []
    monkeypatch.setattr(host, "send", sent.append)
    server = web_page.listen(0, (LISTED,))
    web_page.start(server, host)
    yield host, server, sent
    server.shutdown()
    server.server_close()


def test_without_a_list_the_page_is_on_this_computer_only_and_closes_a_network_peer(tmp_path):
    """Criterion 1. EVERYWHERE is not changed here: the address is the one the page really binds."""
    host = leafpeek.Host(PushInput(), tmp_path, local=True)
    server = web_page.listen(0)
    try:
        web_page.start(server, host)
        assert server.server_address[0] == "127.0.0.1" and server.peers == ()
        port = server.server_port
        as_peer(server, LISTED)
        assert closed_without_answer(port, f"GET / HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\n\r\n".encode()) == b""
        assert closed_without_answer(port, f"POST /send HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\nOrigin: http://{ARRIVED_AT}:{port}\r\n"
                                           f"Content-Length: 2\r\n\r\n{{}}".encode()) == b""
    finally:
        server.shutdown()
        server.server_close()


def test_a_listed_computer_gets_the_whole_page_at_this_computer_s_address(listed):
    """Criterion 7, what is taken."""
    _, server, sent = listed
    port = server.server_port
    as_peer(server, LISTED)
    own = f"{ARRIVED_AT}:{port}"
    assert ask(port, "/", Host=own)[0] == 200 and ask(port, "/view", Host=own)[0] == 200
    message = {"type": "turn", "plugin": "debugger", "on": False}
    assert sent_post(port, "/send", own, f"http://{own}", json.dumps(message).encode()) == 204
    assert sent == [message]


def test_a_listed_computer_is_still_held_to_the_page_s_own_names(listed):
    """Criterion 7, what is refused: a POST whose Origin is not the page its Host names, or a rebinding pair, and a GET at a
    name or address that is not this server's."""
    _, server, sent = listed
    port = server.server_port
    as_peer(server, LISTED)
    own = f"{ARRIVED_AT}:{port}"
    for origin in (f"http://127.0.0.1:{port}", None):
        assert refused_before_the_body(f"127.0.0.1:{port}", "/send", own, origin, 2) == 403
    assert refused_before_the_body(f"127.0.0.1:{port}", "/send", f"evil.example:{port}", f"http://evil.example:{port}", 2) == 403
    for host in (f"evil.example:{port}", f"0.0.0.0:{port}", f"192.168.1.99:{port}", ARRIVED_AT):
        assert ask(port, "/view", Host=host)[0] == 403
    assert sent == []


@pytest.mark.parametrize("peer", ["127.0.0.1", LISTED])
@pytest.mark.parametrize("name", REFUSED_NAMES)
def test_every_other_name_is_refused_with_a_list(listed, peer, name):
    """Criterion 7: the localhost item's names, from this computer and from the listed one."""
    _, server, sent = listed
    port = server.server_port
    as_peer(server, peer)
    name = named(name, port)
    assert ask(port, "/", Host=name)[0] == 403
    assert refused_before_the_body(f"127.0.0.1:{port}", "/send", name, f"http://{name}", 2) == 403
    assert sent == []


@pytest.mark.parametrize("peer", ["127.0.0.1", LISTED])
@pytest.mark.parametrize("host, origin", MIXED)
def test_an_origin_that_is_not_the_page_its_host_names_is_refused_with_a_list(listed, peer, host, origin):
    """Criterion 7."""
    _, server, sent = listed
    port = server.server_port
    as_peer(server, peer)
    assert refused_before_the_body(f"127.0.0.1:{port}", "/send", named(host, port), named(origin, port), 2) == 403
    assert sent == []


@pytest.mark.parametrize("peer", ["203.0.113.5", "192.168.1.31"])
@pytest.mark.parametrize("method", ["GET", "POST", "HEAD", "OPTIONS"])
def test_a_computer_not_listed_is_closed_without_an_answer(listed, peer, method):
    """Criterion 4 for the plugins' page. Only the POST carries a body: on Windows, closing a connection with data still
    unread resets it, and a reset can throw away an answer already sent, so a body with the other methods could hide one."""
    _, server, sent = listed
    port = server.server_port
    as_peer(server, peer)
    path = "/send" if method == "POST" else "/"
    body = "Content-Length: 2\r\n\r\n{}" if method == "POST" else "\r\n"
    request = f"{method} {path} HTTP/1.1\r\nHost: {ARRIVED_AT}:{port}\r\nOrigin: http://{ARRIVED_AT}:{port}\r\n{body}".encode()
    assert closed_without_answer(port, request) == b""
    assert sent == []


@pytest.mark.parametrize("peers, found, line", [
    (("192.168.1.10",), "192.168.1.20", "Also on the home network, with no password, at http://192.168.1.20:{port} for 192.168.1.10 only: "
     "anyone using that computer can open the plugins' pages and use them, including turning plugins on or off and changing settings."),
    (("192.168.1.10", "192.168.1.11"), "192.168.1.20", "Also on the home network, with no password, at http://192.168.1.20:{port} for "
     "192.168.1.10, 192.168.1.11 only: anyone using those computers can open the plugins' pages and use them, including turning "
     "plugins on or off and changing settings."),
    (("192.168.1.10",), None, "Also on the home network, with no password, at this computer's network address (not found: see "
     "docs/displays.md) on port {port}, for 192.168.1.10 only: anyone using that computer can open the plugins' pages and use "
     "them, including turning plugins on or off and changing settings."),
])
def test_start_says_who_else_the_page_is_for(tmp_path, capsys, monkeypatch, peers, found, line):
    """Criterion 9, the plugins' page."""
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setattr(quiet_server, "network_address", lambda: found)
    server = web_page.listen(0, peers)
    try:
        web_page.start(server, leafpeek.Host(PushInput(), tmp_path, local=True))
        port = server.server_port
        assert capsys.readouterr().out == f"The plugins are at http://127.0.0.1:{port}\n{line.format(port=port)}\n"
    finally:
        server.shutdown()
        server.server_close()


# LeafPeek's own controls through the real server on a port the system picks (the web controls item, criteria 1 to 5 and 11). The opener,
# the captures and the clock are stand-ins: nothing on this computer is opened, captured or stopped.

from leafpeek.host.own_controls import OwnControls
from leafpeek.host.targets import LocalTargets
from test_own_controls import CANCEL, CAPTURE, OPEN_LOG, SHUT_DOWN, WRONG, Clock, FakeClips, Opener

CONTROLS = [CAPTURE, {**CAPTURE, "delay": 5}, CANCEL, OPEN_LOG, {**OPEN_LOG, "what": "configure", "owner": "debugger"},
            {**OPEN_LOG, "what": "screenshots"}, SHUT_DOWN]
ELSEWHERE = b"Only a page on the computer that runs LeafPeek can do this."


class Controlled:
    """The page's server with `OwnControls`, a listed computer, and what came of each message."""

    def __init__(self, server, host, controls, clips, opener, sent):
        self.server, self.port, self.host, self.controls = server, server.server_port, host, controls
        self.clips, self.opener, self.sent = clips, opener, sent

    def post(self, message, address="127.0.0.1", origin=None):
        """The status and body of `message` sent as the page at `address` would send it."""
        own = f"{address}:{self.port}"
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request("POST", "/send", json.dumps(message), {"Host": own, "Origin": origin or f"http://{own}"})
            answer = connection.getresponse()
            return answer.status, answer.read()
        finally:
            connection.close()

    def nothing_done(self):
        self.controls._clock.now += 60
        self.controls.step()
        return self.clips.notes == [] and self.opener.opened == [] and not self.controls.stopping and self.sent == []


@pytest.fixture
def controlled(tmp_path, monkeypatch):
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "unused"))
    host = leafpeek.Host(PushInput(), tmp_path / "player", local=True)
    sent, clips, opener = [], FakeClips(), Opener()
    monkeypatch.setattr(host, "send", sent.append)
    controls = OwnControls("leafpeek run", Clock())
    controls.attach(host, LocalTargets(host), clips, opener)
    server = web_page.listen(0, (LISTED,))
    web_page.start(server, host, controls)
    yield Controlled(server, host, controls, clips, opener, sent)
    server.shutdown()
    server.server_close()


FOREIGN = [("127.0.0.1:{port}", None), ("127.0.0.1:{port}", "null"), ("127.0.0.1:{port}", "https://evil.example"),
           ("127.0.0.1:{port}", "http://evil.example:{port}"), ("127.0.0.1:{port}", "http://127.0.0.1:{other}"),
           ("127.0.0.1:{port}", "https://127.0.0.1:{port}"), ("127.0.0.1:{port}", "http://localhost:{port}"),
           ("evil.example:{port}", "http://evil.example:{port}"), ("evil.example:{port}", "http://127.0.0.1:{port}"),
           ("0.0.0.0:{port}", "http://0.0.0.0:{port}"), ("[::1]:{port}", "http://[::1]:{port}"), ("127.0.0.1", "http://127.0.0.1")]


@pytest.mark.parametrize("peer", ["127.0.0.1", LISTED])
@pytest.mark.parametrize("host, origin", FOREIGN)
def test_no_other_site_can_use_a_control(controlled, peer, host, origin):
    """Criterion 1. Each message is sent whole, so that one acted on would show; its answer can be lost on Windows, where the server
    closes with the body unread, so the status comes from a request without its body."""
    as_peer(controlled.server, peer)
    host, origin = named(host, controlled.port), named(origin, controlled.port)
    assert refused_before_the_body(f"127.0.0.1:{controlled.port}", "/send", host, origin, 2) == 403
    for message in CONTROLS:
        try:
            assert sent_post(controlled.port, "/send", host, origin, json.dumps(message).encode()) == 403
        except ConnectionError:
            assert os.name == "nt"
    assert controlled.nothing_done()


def test_a_listed_computer_can_use_no_control_but_everything_else(controlled):
    """Criterion 2: from the right page at the right address, told from the connection alone."""
    as_peer(controlled.server, LISTED)
    for message in [*CONTROLS, *WRONG]:
        assert controlled.post(message, ARRIVED_AT) == (400, ELSEWHERE)
        assert controlled.post(message, "127.0.0.1") == (400, ELSEWHERE)  # naming this computer's own address does not help
    assert controlled.nothing_done()
    turn = {"type": "turn", "plugin": "debugger", "on": False}
    assert controlled.post(turn, ARRIVED_AT)[0] == 204 and controlled.sent == [turn]


@pytest.mark.parametrize("name", ["X-Forwarded-For", "Forwarded", "X-Real-IP", "Client-IP"])
def test_no_header_makes_a_listed_computer_this_one(controlled, name):
    as_peer(controlled.server, LISTED)
    own = f"{ARRIVED_AT}:{controlled.port}"
    connection = http.client.HTTPConnection("127.0.0.1", controlled.port, timeout=10)
    connection.request("POST", "/send", json.dumps(SHUT_DOWN), {"Host": own, "Origin": f"http://{own}", name: "127.0.0.1"})
    answer = connection.getresponse()
    assert (answer.status, answer.read()) == (400, ELSEWHERE)
    connection.close()
    assert controlled.nothing_done()


def test_a_wrong_control_message_is_answered_with_one_sentence_and_does_nothing(controlled):
    """Criterion 3."""
    for message in [*WRONG, {**CAPTURE, "delay": 31}, {**CAPTURE, "delay": True}, {**OPEN_LOG, "what": "screenshots", "owner": "debugger"}]:
        assert controlled.post(message) == (400, web_page.UNDERSTOOD.encode())
    assert controlled.nothing_done()


@pytest.mark.parametrize("what", ["logs", "configure"])
@pytest.mark.parametrize("owner", ["x", "../../../other", "..", ""])
def test_an_owner_that_is_no_plugin_opens_nothing(controlled, tmp_path, what, owner):
    """Criterion 3 and the review's finding 1, with the file it would have reached there."""
    (tmp_path / "player" / "logs" / "plugins").mkdir(parents=True)
    (tmp_path / "other.log").write_text("not LeafPeek's", encoding="utf-8")
    assert controlled.post({**OPEN_LOG, "what": what, "owner": owner}) == (400, f"There is no plugin {owner!r}.".encode())
    assert controlled.nothing_done()


def test_an_owner_holding_half_a_letter_is_still_answered(controlled):
    status, body = controlled.post({**OPEN_LOG, "owner": "\ud800"})
    assert status == 400 and body.startswith(b"There is no plugin")
    assert controlled.nothing_done()


@pytest.mark.parametrize("address", ["127.0.0.1", "localhost"])
def test_the_page_here_can_use_each_control(controlled, address):
    assert controlled.post(OPEN_LOG, address) == (204, b"") and controlled.post(CAPTURE, address) == (204, b"")
    assert controlled.opener.opened == [] and controlled.clips.notes == []  # done by the program's loop, not by the server
    controlled.controls.step()
    assert len(controlled.opener.opened) == 1 and len(controlled.clips.notes) == 1
    assert controlled.sent == []


def test_the_view_says_what_the_page_may_do_here_and_elsewhere(controlled, tmp_path):
    """Criterion 5."""
    status, body, _ = ask(controlled.port, "/view")
    seen = json.loads(body)["controls"]
    assert status == 200 and seen == json.loads(json.dumps(controlled.controls.view(True))) and seen["here"] is True and "capture" in seen["can"]
    as_peer(controlled.server, LISTED)
    seen = json.loads(ask(controlled.port, "/view", Host=f"{ARRIVED_AT}:{controlled.port}")[1])["controls"]
    assert seen["here"] is False and seen["can"] == [] and seen["captures_in"] is None and seen["told"] == []
    assert str(tmp_path) not in json.dumps(seen) and str(Path.home()) not in json.dumps(seen)


def test_once_shutting_down_nothing_more_is_taken_and_the_view_says_so(controlled):
    """Criterion 11 and the review's finding 4: a message answered 204 now would be lost."""
    assert controlled.post(SHUT_DOWN) == (204, b"")
    assert json.loads(ask(controlled.port, "/view")[1])["controls"]["stopping"] is True
    for message in ({"type": "turn", "plugin": "debugger", "on": False}, {"type": "click", "plugin": "debugger", "id": "x"},
                    {"type": "setting", "owner": "core", "name": "pictures_per_second", "value": 2}, CAPTURE, SHUT_DOWN):
        assert controlled.post(message) == (400, b"LeafPeek is shutting down.")
    assert controlled.sent == []


def test_a_server_with_no_controls_has_none_of_this(page):
    """Criterion 4: the hosted server, the examples and any other program that shows a host."""
    host, port = page
    assert "controls" not in json.loads(ask(port, "/view")[1]) and "controls" not in host.view()
    for message in CONTROLS:
        with pytest.raises(ValueError) as refused:
            host.send(message)
        assert post(port, json.dumps(message).encode())[::2] == (400, str(refused.value).encode())
