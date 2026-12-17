"""The page's server (leafpeek/host/web_page.py): bound to its port first, answering only once the host has started, and refusing a
port another program already uses, on Windows too (the overlay opt-in item's plan decisions 3 and 4)."""

from __future__ import annotations

import http.client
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
