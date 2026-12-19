"""The names LeafPeek's servers answer to (the localhost item, spec D1 and D2), with given strings."""

from __future__ import annotations

import pytest

from leafpeek.host.quiet_server import own_host, own_post

PORT = 8770
REFUSED = [None, "", "localhost", "localhost:8771", "localhost:08770", "localhost.:8770", "app.localhost:8770", "[::1]:8770",
           "127.0.0.1", "elsewhere.example:8770", "localhost:8770 ", "localhost:8770:8770"]


@pytest.mark.parametrize("host", ["127.0.0.1:8770", "localhost:8770", "LocalHost:8770", "LOCALHOST:8770"])
def test_this_computer_s_two_names_with_the_server_s_port_are_its_own(host):
    assert own_host(host, PORT)


@pytest.mark.parametrize("host", REFUSED)
def test_every_other_host_is_refused(host):
    assert not own_host(host, PORT)


@pytest.mark.parametrize("host, origin", [("localhost:8770", "http://localhost:8770"), ("127.0.0.1:8770", "http://127.0.0.1:8770"),
                                          ("LocalHost:8770", "http://localhost:8770")])
def test_a_post_from_the_page_its_own_host_names_is_taken(host, origin):
    assert own_post(host, origin, PORT)


@pytest.mark.parametrize("host", [host for host in REFUSED if host])
def test_a_rebinding_pair_is_refused(host):
    """An Origin that only matches its Host is not enough: the Host must be the server's own too (plan review, finding 1)."""
    assert not own_post(host, "http://" + host, PORT)


@pytest.mark.parametrize("host, origin", [("localhost:8770", "http://127.0.0.1:8770"), ("127.0.0.1:8770", "http://localhost:8770")] +
                         [("localhost:8770", origin) for origin in (None, "null", "localhost:8770", "https://localhost:8770", "HTTP://localhost:8770",
                                                                     "http://localhost:8770/", "http://localhost:8771")])
def test_an_origin_that_is_not_the_page_its_host_names_is_refused(host, origin):
    assert not own_post(host, origin, PORT)


# The home-network item (its spec, D3, D4 and D7): who may connect, which addresses `--network` takes, and the bind.

import socket
import threading
from http.server import BaseHTTPRequestHandler
from types import SimpleNamespace

from test_web_page import as_peer, closed_without_answer

from leafpeek.host import quiet_server
from leafpeek.host.quiet_server import home_address, network_list, this_computer, who

TAKEN = ["10.1.2.3", "172.16.0.1", "172.31.255.255", "192.168.0.1", "169.254.1.1"]
NOT_TAKEN = ["127.0.0.1", "0.0.0.0", "172.32.0.1", "100.64.0.1", "8.8.8.8", "203.0.113.5", "192.168.1", "192.168.01.5",
             "pc.local", "::1", "", " 192.168.1.3"]
SHARE = "browser-share cannot start"
APP = "browser-app cannot start"


@pytest.mark.parametrize("text", TAKEN)
def test_an_address_on_a_home_network_is_taken(text):
    assert home_address(text) == text


@pytest.mark.parametrize("text", NOT_TAKEN)
def test_every_other_address_is_not_taken(text):
    assert home_address(text) is None


@pytest.mark.parametrize("text", NOT_TAKEN)
def test_a_list_with_an_address_not_taken_is_refused_with_one_line_naming_it(text):
    with pytest.raises(ValueError) as refused:
        network_list(["192.168.1.30", text], SHARE)
    line = str(refused.value)
    assert line == (f"{SHARE}: --network {text or repr('')} is not an address on a home network. Give the number address of each "
                    "computer to let in, such as 192.168.1.30 (10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x or 169.254.x.x).")
    assert "\n" not in line


def test_the_list_keeps_the_order_given_and_each_address_once():
    assert network_list(TAKEN + ["10.1.2.3"], SHARE) == tuple(TAKEN)


def test_the_app_s_list_starts_with_the_share_s_computer():
    assert network_list([], APP, share="192.168.1.10:8772") == ("192.168.1.10",)
    assert network_list(["192.168.1.11"], APP, share="192.168.1.10:8772") == ("192.168.1.10", "192.168.1.11")
    assert network_list(["192.168.1.10", "192.168.1.11"], APP, share="192.168.1.10:8772") == ("192.168.1.10", "192.168.1.11")
    assert network_list([], APP, share="192.168.1.10") == ("192.168.1.10",)  # no port: all of it is the host
    assert network_list(["192.168.1.11"], APP, share="pc.local:8772") == ("192.168.1.11",)  # a name is simply not added
    assert network_list(["192.168.1.11"], APP, share="127.0.0.1:8772") == ("192.168.1.11",)


@pytest.mark.parametrize("share, middle", [("pc.local:8772", "pc.local is not a number address on a home network"),
                                           ("8.8.8.8:8772", "8.8.8.8 is not a number address on a home network"),
                                           ("127.0.0.1:8772", "127.0.0.1 is this computer"),
                                           ("127.4.5.6:8772", "127.4.5.6 is this computer"),
                                           ("localhost:8772", "localhost is this computer")])
def test_the_app_with_no_address_and_a_share_it_cannot_let_in_is_refused(share, middle):
    with pytest.raises(ValueError) as refused:
        network_list([], APP, share=share)
    assert str(refused.value) == (f"{APP}: --network lets in the computer that --share names, but {middle}. Give --share the "
                                  "number address that browser-share printed, or name the computers to let in: --network 192.168.1.10.")


def test_a_list_with_nothing_in_it_is_refused():
    with pytest.raises(ValueError):
        network_list([], SHARE)


@pytest.mark.parametrize("address, expected", [("127.0.0.1", True), ("127.1.2.3", True), ("192.168.1.20", False), ("", False),
                                               ("localhost", False)])
def test_this_computer_is_any_loopback_address(address, expected):
    assert this_computer(address) is expected


def test_who_names_the_list():
    assert who(("192.168.1.30",)) == ("192.168.1.30", "that computer")
    assert who(("192.168.1.30", "192.168.1.31")) == ("192.168.1.30, 192.168.1.31", "those computers")


# Criterion 8: the address a connection arrived at is the server's own name only when it is given.

@pytest.mark.parametrize("host", ["192.168.1.20:8770"])
def test_the_arrived_at_address_is_own_only_when_given(host):
    assert own_host(host, PORT, also=("192.168.1.20",))
    assert not own_host(host, PORT)
    assert not own_host(host, PORT, also=("192.168.1.21",))
    assert own_post(host, f"http://{host}", PORT, also=("192.168.1.20",))
    assert not own_post(host, f"http://{host}", PORT)
    assert not own_post(host, "http://127.0.0.1:8770", PORT, also=("192.168.1.20",))
    assert not own_post("127.0.0.1:8770", f"http://{host}", PORT, also=("192.168.1.20",))


@pytest.mark.parametrize("host", ["192.168.1.20", "192.168.1.20:8771", "192.168.1.20:08770", "0.0.0.0:8770", "evil.example:8770"])
def test_the_arrived_at_address_without_the_port_or_with_another_is_refused(host):
    assert not own_host(host, PORT, also=("192.168.1.20",))
    assert not own_post(host, f"http://{host}", PORT, also=("192.168.1.20",))


@pytest.mark.parametrize("host", REFUSED)
def test_every_host_refused_before_is_refused_with_an_extra_name(host):
    assert not own_host(host, PORT, also=("192.168.1.20",))


# D7: this computer's address, for printing only.

class _Probe:
    def __init__(self, found=None, fails=False):
        self.found, self.fails = found, fails

    def __call__(self, *_):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def connect(self, address):
        if self.fails:
            raise OSError("no network")

    def getsockname(self):
        return (self.found, 50000)


@pytest.mark.parametrize("probe, expected", [(_Probe("192.168.1.20"), "192.168.1.20"), (_Probe(fails=True), None),
                                             (_Probe("8.8.8.8"), None), (_Probe("100.64.0.1"), None), (_Probe("127.0.0.1"), None)])
def test_this_computer_s_network_address_is_printed_only_when_it_is_on_a_home_network(monkeypatch, probe, expected):
    monkeypatch.setattr(quiet_server, "socket", SimpleNamespace(socket=probe, AF_INET=socket.AF_INET, SOCK_DGRAM=socket.SOCK_DGRAM))
    assert quiet_server.network_address() == expected


def test_the_network_address_is_found_without_sending_anything():
    """On this computer for real: whatever it finds is either None or an address a list could hold."""
    found = quiet_server.network_address()
    assert found is None or home_address(found) == found


# The bind (build instruction 5 of plan review round 2) and the peer check (criteria 1 and 4).

class _Counted(BaseHTTPRequestHandler):
    calls = []

    def log_message(self, *_):
        pass

    def _ok(self):
        _Counted.calls.append(self.command)
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_GET = do_POST = do_HEAD = do_OPTIONS = _ok


def test_without_a_list_the_server_is_bound_to_this_computer_only():
    server = quiet_server.bound(0, _Counted)
    try:
        assert server.server_address[0] == "127.0.0.1" and server.peers == ()
    finally:
        server.server_close()


def test_with_a_list_the_server_is_bound_everywhere(monkeypatch):
    """HERE is an address no computer has, so only a server bound to EVERYWHERE (here 127.0.0.1) can be made."""
    monkeypatch.setattr(quiet_server, "HERE", "192.0.2.1")
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    server = quiet_server.bound(0, _Counted, ("192.168.1.30",))
    try:
        assert server.server_address[0] == "127.0.0.1" and server.peers == ("192.168.1.30",)
    finally:
        server.server_close()
    with pytest.raises(OSError):
        quiet_server.bound(0, _Counted).server_close()


def test_everywhere_is_every_ipv4_address():
    assert quiet_server.EVERYWHERE == "0.0.0.0" and quiet_server.HERE == "127.0.0.1"


@pytest.fixture
def counted(monkeypatch):
    """A server with 192.168.1.30 listed, bound to 127.0.0.1, whose peer a test sets; gives the server."""
    monkeypatch.setattr(quiet_server, "EVERYWHERE", "127.0.0.1")
    monkeypatch.setattr(_Counted, "calls", [])
    server = quiet_server.bound(0, _Counted, ("192.168.1.30",))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


def _request(method, port):
    return f"{method} / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Length: 0\r\n\r\n".encode()


def _status(port, method="GET"):
    with socket.create_connection(("127.0.0.1", port), timeout=10) as connection:
        connection.sendall(_request(method, port))
        return connection.recv(4096).split(b"\r\n")[0]


def test_a_listed_peer_and_this_computer_are_answered(counted):
    port = counted.server_port
    assert _status(port).endswith(b"200 OK")
    as_peer(counted, "192.168.1.30")
    assert _status(port).endswith(b"200 OK")
    as_peer(counted, "127.4.5.6")
    assert _status(port).endswith(b"200 OK")
    assert _Counted.calls == ["GET"] * 3


@pytest.mark.parametrize("peer", ["192.168.1.31", "203.0.113.5", "100.64.0.1"])
@pytest.mark.parametrize("method", ["GET", "POST", "HEAD", "OPTIONS"])
def test_a_peer_not_listed_is_closed_without_an_answer(counted, peer, method):
    as_peer(counted, peer)
    assert closed_without_answer(counted.server_port, _request(method, counted.server_port)) == b""
    assert _Counted.calls == []  # the handler never ran


def test_without_a_list_a_network_peer_is_closed_without_an_answer():
    server = quiet_server.bound(0, _Counted)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        _Counted.calls = []
        as_peer(server, "192.168.1.30")
        assert closed_without_answer(server.server_port, _request("GET", server.server_port)) == b""
        assert _Counted.calls == []
    finally:
        server.shutdown()
        server.server_close()


def test_the_peer_check_never_raises(counted):
    """Build instruction 1: the standard library calls it outside its own error handling, so an error there would stop the server."""
    def broken(client_address):
        raise RuntimeError("broken")

    counted.peer = broken
    assert counted.verify_request(None, ("192.168.1.30", 1)) is False
    assert closed_without_answer(counted.server_port, _request("GET", counted.server_port)) == b""
    del counted.peer
    assert _status(counted.server_port).endswith(b"200 OK")  # still serving


def test_the_peer_comes_from_the_connection_not_from_a_header():
    server = quiet_server.bound(0, _Counted)
    try:
        assert server.peer(("192.168.1.30", 50000)) == "192.168.1.30"
        assert server.verify_request(None, ("127.0.0.1", 50000)) and not server.verify_request(None, ("192.168.1.30", 50000))
        server.peers = ("192.168.1.30",)
        assert server.verify_request(None, ("192.168.1.30", 50000)) and not server.verify_request(None, ("192.168.1.31", 50000))
    finally:
        server.server_close()


def test_the_extra_name_is_asked_only_with_a_list_and_a_failure_gives_none():
    server = quiet_server.bound(0, _Counted)
    handler = SimpleNamespace(client_address=("127.0.0.1", 1), connection=None)
    try:
        server.arrived_at = lambda connection: (_ for _ in ()).throw(AssertionError("asked without a list"))
        assert server.names(handler) == (True, ())
        server.peers = ("192.168.1.30",)
        server.arrived_at = lambda connection: "192.168.1.20"
        assert server.names(handler) == (True, ("192.168.1.20",))
        server.arrived_at = lambda connection: (_ for _ in ()).throw(OSError("reset"))
        assert server.names(SimpleNamespace(client_address=("192.168.1.30", 1), connection=None)) == (False, ())
    finally:
        server.server_close()
