"""A start on a port that another program already serves is refused, also on the Mac, where `SO_REUSEADDR` lets one program
hold 127.0.0.1 and another all addresses of one port (the port-in-use item)."""

from __future__ import annotations

import argparse
import errno
import socket
import threading
from http.server import BaseHTTPRequestHandler
from types import SimpleNamespace

import pytest

import waiting
from leafpeek import platform
from leafpeek.host import quiet_server
from leafpeek.tools import browser_app, browser_check, browser_share, run

PEER = "192.168.1.30"  # a home-network address to let in; nothing is ever sent to it
checked_here = pytest.mark.skipif(not platform.reuse_closing_ports(), reason="on Windows the port is taken for one program alone instead")


class Started(Exception):
    """A command went past opening its port."""


@pytest.fixture
def commands(monkeypatch, tmp_path):
    """The commands, which raise `Started` where they would go on after opening their port: nothing of them ever runs."""
    def stopped(*_, **__):
        raise Started

    def closed(one):
        one.server.server_close()
        raise Started

    monkeypatch.setenv("LEAFPEEK_DATA", str(tmp_path / "leafpeek"))
    monkeypatch.setattr(run, "play", stopped)
    monkeypatch.setattr(browser_app, "host_for", stopped)
    monkeypatch.setattr(browser_share.Share, "start", closed)
    monkeypatch.setattr(browser_check.Check, "start", closed)
    monkeypatch.setattr(browser_share.platform, "stop_requests", lambda: SimpleNamespace(handle=lambda on_stop: None, ignore=lambda: None))
    for tool in (browser_share, browser_check):
        monkeypatch.setattr(tool.webbrowser, "open", stopped)


def start(tool, *words):
    parser = argparse.ArgumentParser()
    tool._arguments(parser)
    return tool._run(parser.parse_args(words))


def listening(address):
    """A listener on `address`, on a port the system picks; `::` takes IPv4 as well."""
    if address != "::":
        return socket.create_server((address, 0))
    if not socket.has_dualstack_ipv6():
        pytest.skip("this computer has no IPv6 socket that takes IPv4 too")
    return socket.create_server((address, 0), family=socket.AF_INET6, dualstack_ipv6=True)


def refused_in_one_line(capsys, port):
    printed = capsys.readouterr()
    lines = printed.err.strip().splitlines()
    assert len(lines) == 1 and f"on port {port}: " in lines[0] and "is using it" in lines[0] and "--port" in lines[0]
    assert printed.out == ""


@checked_here
@pytest.mark.parametrize("address", ["0.0.0.0", "::"])
@pytest.mark.parametrize("tool", [run, browser_app, browser_share, browser_check], ids=lambda tool: tool.__name__.rpartition(".")[2])
def test_a_program_on_all_addresses_of_the_port_stops_a_start(commands, capsys, tool, address):
    """Criterion 1."""
    with listening(address) as other:
        port = other.getsockname()[1]
        assert start(tool, "--port", str(port)) == 1
    refused_in_one_line(capsys, port)


@checked_here
@pytest.mark.parametrize("tool", [browser_app, browser_share], ids=["browser_app", "browser_share"])
def test_a_program_on_this_computer_s_own_address_stops_a_start_on_all_addresses(commands, capsys, tool):
    """Criterion 2."""
    with listening("127.0.0.1") as other:
        port = other.getsockname()[1]
        assert start(tool, "--port", str(port), "--network", PEER) == 1
    refused_in_one_line(capsys, port)


def free_port():
    """A port free a moment ago. The two tests that use it need a port other than 0, since the check is skipped for port 0. The
    one on criterion 3 binds nothing (the check refuses first); the one "as on Windows" binds it at once, and another test
    worker taking the same port within that moment is the only way it could fail."""
    with socket.socket() as one:
        one.bind(("127.0.0.1", 0))
        return one.getsockname()[1]


@checked_here
@pytest.mark.parametrize("own, peers, asked", [("192.168.1.20", (PEER,), ["127.0.0.1", "192.168.1.20"]), (None, (PEER,), ["127.0.0.1"]),
                                               ("192.168.1.20", (), ["127.0.0.1"])])
def test_a_start_on_all_addresses_also_asks_the_network_address(monkeypatch, own, peers, asked):
    """Criterion 3: refused when only the last address asked has a program. No network is used, and nothing is bound."""
    seen = []
    monkeypatch.setattr(quiet_server, "network_address", lambda: own)
    monkeypatch.setattr(quiet_server, "served", lambda address, port: seen.append(address) or address == asked[-1])
    with pytest.raises(OSError) as refused:
        quiet_server.bound(free_port(), BaseHTTPRequestHandler, peers).server_close()
    assert refused.value.errno == errno.EADDRINUSE and seen == asked


class Answers(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()


def test_a_port_that_is_only_closing_is_used_again_at_once():
    """Criterion 4: the server closed one connection first, and the other side still holds a second one open."""
    first = quiet_server.bound(0, Answers)
    port = first.server_port
    threading.Thread(target=first.serve_forever, daemon=True).start()
    with socket.create_connection(("127.0.0.1", port), timeout=5) as left_open:
        with socket.create_connection(("127.0.0.1", port), timeout=5) as asked:
            asked.sendall(b"GET / HTTP/1.0\r\n\r\n")
            while asked.recv(4096):  # until the server has closed it
                pass
        first.shutdown()
        first.server_close()
        again = quiet_server.bound(port, Answers)
        again.server_close()
        assert again.server_port == port and left_open.fileno() != -1


class Asking:
    """A stand-in for the check's socket, whose `connect` ends as a test says."""

    def __init__(self, outcome):
        self.outcome, self.limit, self.closed = outcome, None, False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.closed = True

    def settimeout(self, seconds):
        self.limit = seconds

    def connect(self, address):
        assert self.limit == quiet_server.ANSWERS_WITHIN  # never without a limit
        if self.outcome is not None:
            raise self.outcome


@pytest.mark.parametrize("outcome, taken", [
    (None, True), (ConnectionResetError(errno.ECONNRESET, "reset"), True), (TimeoutError("timed out"), True),
    (ConnectionRefusedError(errno.ECONNREFUSED, "refused"), False), (OSError(errno.EHOSTUNREACH, "no way there"), False)])
def test_what_counts_as_served(monkeypatch, outcome, taken):
    """Criterion 5; and the check's own socket is closed whatever happens."""
    asking = Asking(outcome)
    monkeypatch.setattr(quiet_server, "socket", SimpleNamespace(socket=lambda *_: asking, AF_INET=socket.AF_INET, SOCK_STREAM=socket.SOCK_STREAM))
    assert quiet_server.served("127.0.0.1", 8770) is taken
    assert asking.closed


@pytest.mark.parametrize("option, port", [pytest.param(False, None, id="as on Windows"), pytest.param(True, 0, id="port 0", marks=checked_here)])
def test_no_connection_is_tried_where_it_says_nothing(monkeypatch, option, port):
    """Criterion 6."""
    asked = []
    monkeypatch.setattr(quiet_server.QuietServer, "allow_reuse_address", option)
    monkeypatch.setattr(quiet_server, "served", lambda *where: asked.append(where) or True)
    quiet_server.bound(free_port() if port is None else port, Answers).server_close()
    assert asked == []


@checked_here
def test_a_leafpeek_server_that_is_asked_ends_that_connection_at_once():
    """The connection sends nothing. Its handler must not wait `idle` seconds for a request (here far past the test's own limit)."""
    began, ended = threading.Event(), threading.Event()

    class Watched(Answers):
        def setup(self):
            began.set()
            super().setup()

        def finish(self):
            super().finish()
            ended.set()

    first = quiet_server.bound(0, Watched)
    first.idle = 600
    serving = threading.Thread(target=first.serve_forever, daemon=True)
    serving.start()
    try:
        with pytest.raises(OSError) as refused:
            quiet_server.bound(first.server_port, Watched).server_close()
        assert refused.value.errno == errno.EADDRINUSE
        assert began.wait(5) and ended.wait(5)
    finally:
        first.shutdown()
        first.server_close()
    waiting.held(serving, 5, "the server's thread ended once it was shut down")
