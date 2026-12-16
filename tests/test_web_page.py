"""The page's server (leafpeek/host/web_page.py): bound to its port first, answering only once the host has started, and refusing a
port another program already uses, on Windows too (the overlay opt-in item's plan decisions 3 and 4)."""

from __future__ import annotations

import json
import socket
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
