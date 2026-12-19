"""The web server of LeafPeek's pages, `leafpeek browser-check` and `leafpeek browser-share`: quiet about readers that go
away, keeping its port to itself, and letting in only this computer and the home-network computers the user names.

A module of its own, importing neither the host nor the share, so that both can use it.
"""

from __future__ import annotations

import errno
import os
import socket
import sys
from http.server import ThreadingHTTPServer
from ipaddress import AddressValueError, IPv4Address, IPv4Network

from leafpeek import platform

OWN_NAMES = ("127.0.0.1", "localhost")  # this computer's names a page may be opened at, in any case (the localhost item, D1)
HERE = "127.0.0.1"  # where a server listens without `--network`: this computer only
EVERYWHERE = "0.0.0.0"  # where it listens with `--network`: every IPv4 address of this computer (the home-network item, D2)
LOOPBACK = IPv4Network("127.0.0.0/8")  # a connection from here comes from this computer
# The private networks a home network uses, and link-local (two computers joined by one cable). Not 100.64.0.0/10, which
# internet providers and Tailscale use. The home-network item, D3.
HOME = tuple(IPv4Network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
NOT_FOUND = "this computer's network address (not found: see docs/displays.md)"  # printed when `network_address` finds none
NOT_AN_ADDRESS = ("is not an address on a home network. Give the number address of each computer to let in, such as 192.168.1.30 "
                  "(10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x or 169.254.x.x).")


def _ipv4(text: str) -> IPv4Address | None:
    try:
        return IPv4Address(text)
    except (AddressValueError, ValueError, TypeError):
        return None


def home_address(text: str) -> str | None:
    """`text` in its usual form when it is an IPv4 number address on a home network (`HOME`); None for anything else, including
    names, IPv6, this computer's own addresses and text that is not an address at all (`192.168.1`, `192.168.01.5`)."""
    address = _ipv4(text)
    return str(address) if address is not None and any(address in network for network in HOME) else None


def this_computer(address: str) -> bool:
    """Whether `address` is an IPv4 loopback address: a connection from it comes from this computer."""
    found = _ipv4(address)
    return found is not None and found in LOOPBACK


def network_list(given: list[str], what: str, share: str | None = None) -> tuple[str, ...]:
    """The computers `--network` lets in (the home-network item, D3), in order and each once: the host `share` names, when it
    is an address on a home network, then each address `given`. Raises ValueError with the one line to print, starting with
    `what`, for an address that is not on a home network, or for an empty list."""
    listed: list[str] = []
    host = None
    if share is not None:
        host = share.rpartition(":")[0] if ":" in share else share
        found = home_address(host)
        if found is not None:
            listed.append(found)
    for text in given:
        found = home_address(text)
        if found is None:
            raise ValueError(f"{what}: --network {text or repr('')} {NOT_AN_ADDRESS}")
        if found not in listed:
            listed.append(found)
    if listed:
        return tuple(listed)
    if host is None:
        raise ValueError(f"{what}: --network needs the number address of each computer to let in, such as 192.168.1.30.")
    why = "is this computer" if this_computer(host) or host.lower() == "localhost" else "is not a number address on a home network"
    raise ValueError(f"{what}: --network lets in the computer that --share names, but {host or repr('')} {why}. Give --share the "
                     "number address that browser-share printed, or name the computers to let in: --network 192.168.1.10.")


def who(peers: tuple[str, ...]) -> tuple[str, str]:
    """The listed computers for a printed line: their addresses joined, and "that computer" or "those computers"."""
    return ", ".join(peers), "that computer" if len(peers) == 1 else "those computers"


def network_address() -> str | None:
    """This computer's address on the home network, for printing only, or None when it has none there. A UDP socket "connected"
    to a documentation address (192.0.2.1, which no computer has) is given the address the system would send from: connecting a
    UDP socket sends no packet, and nothing outside this computer is asked."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            found = probe.getsockname()[0]
    except OSError:
        return None
    return home_address(found)


def own_host(host: str | None, port: int, also: tuple[str, ...] = ()) -> bool:
    """Whether a request's `Host` is one of this computer's own names with the server's own port: what keeps other web sites
    from reaching the server through a name of theirs that points at this computer. The name is compared in any case; the
    port exactly. `also` holds the server's other own names: with `--network`, the address the connection arrived at."""
    name, colon, sent_port = (host or "").rpartition(":")
    return bool(colon) and (name.lower() in OWN_NAMES or name.lower() in (extra.lower() for extra in also)) and sent_port == str(port)


def own_post(host: str | None, origin: str | None, port: int, also: tuple[str, ...] = ()) -> bool:
    """Whether a POST comes from one of the server's own pages: its `Host` is the server's own (`own_host`), and its `Origin`
    is the page that same `Host` names. Both are checked here together: an `Origin` that only matches its `Host` would let a
    rebinding pair through (`evil.example:8770` with `http://evil.example:8770`)."""
    return (own_host(host, port, also) and origin is not None and origin.startswith("http://")
            and origin.removeprefix("http://").lower() == host.lower())


ANSWERS_WITHIN = 1.0  # seconds `served` waits; only a port that a program bound without listening on it takes this long on a Mac


def served(address: str, port: int) -> bool:
    """Whether a program already serves `port` at `address`, found by trying to connect to it. A port that is only closing after an
    earlier run refuses the connection. Taken are: a connection accepted; one reset, as a Mac does when a program listens but its queue
    of waiting connections is full; and one not answered in time, as when a program has bound the port and does not listen. Any
    other error says nothing about the port, and is left to the bind."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as asking:
        asking.settimeout(ANSWERS_WITHIN)
        try:
            asking.connect((address, port))
        except (ConnectionResetError, TimeoutError):
            return True
        except OSError:
            return False
        return True


class QuietServer(ThreadingHTTPServer):
    """Five things the standard library's server does not do:

    - A reader that goes away mid-answer (a broken pipe, or on Windows a reset connection) is ordinary: nothing is printed for it.
    - On Windows, `SO_REUSEADDR` would let a second program bind a port another is already listening on, so that two of
      LeafPeek's servers would share it without a word: there the port is taken for this server alone (`platform.bind_alone`),
      and a port is reused only as the system allows (`platform.reuse_closing_ports`).
    - On a Mac, `SO_REUSEADDR` lets one program hold 127.0.0.1 and another all addresses of the same port, and each address then
      reaches only one of them. So where that option is set, a port that another program already serves is refused before it is
      bound, with the error the bind gives for a taken port (the port-in-use item). It is asked at 127.0.0.1 and, for a server on
      every address, at this computer's home-network address. Two servers that start at the same moment can still both find it
      free, and a program on IPv6 addresses only is not looked for.
    - A connection that stops sending for `idle` seconds (a body shorter than its `Content-Length`, or nothing sent at all), or
      one answer that takes longer than that to write, is closed without an answer. The standard library's handler catches the
      `TimeoutError` and logs it through `log_message`, which LeafPeek's handlers silence. A server that waits more than
      `idle` seconds for the other side to send (a WebSocket), or whose one write of an answer can take longer, must set a
      larger `idle`. A handler waiting before it answers (a long poll) is not limited: no read or write is pending then.
    - Only this computer, and the computers in `peers`, may connect (the home-network item, D3). Any other connection is closed
      before anything of it is read, with no answer. `peers` is empty unless `--network` filled it (`bound`); a server bound to
      127.0.0.1 can only be reached from this computer anyway."""

    allow_reuse_address = platform.reuse_closing_ports()
    # Seconds. Each read of a request waits at most this long for data, and each write of an answer has this long in all (a
    # socket's limit on `sendall` is on the whole write). Read at each connection the server accepts.
    idle = 10
    peers: tuple[str, ...] = ()  # the home-network computers let in, as `home_address` writes them

    def get_request(self):  # noqa: ANN201 - as the standard library has it
        connection, address = super().get_request()
        connection.settimeout(self.idle)
        return connection, address

    def server_bind(self) -> None:
        if self.allow_reuse_address:  # never on Windows, which can take longer than `ANSWERS_WITHIN` to refuse a free port
            self._refuse_a_served_port()
        platform.bind_alone(self.socket)
        super().server_bind()

    def _refuse_a_served_port(self) -> None:
        host, port = self.server_address[:2]
        if port == 0:  # the system picks a free one
            return
        own = network_address() if host == EVERYWHERE else None
        if served(HERE, port) or (own is not None and served(own, port)):
            raise OSError(errno.EADDRINUSE, os.strerror(errno.EADDRINUSE))

    def handle_error(self, request, client_address):  # noqa: ANN001 - as the standard library names them
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)

    def peer(self, client_address) -> str:  # noqa: ANN001 - as the standard library has it
        """The address a connection comes from, as the system gave it when the connection was accepted: never from a header."""
        return client_address[0]

    def arrived_at(self, connection) -> str:  # noqa: ANN001 - a socket
        """The address of this computer that a connection arrived at."""
        return connection.getsockname()[0]

    def verify_request(self, request, client_address) -> bool:  # noqa: ANN001 - as the standard library names them
        """Whether to answer a connection at all. The standard library calls this in the serving thread after accepting it and before
        reading any of it, and closes the connection with no answer when it says False (`socketserver`,
        `_handle_request_noblock`). It is called outside the standard library's own error handling, where an error would stop the
        server: so it asks the system nothing more, and anything unexpected is a refusal."""
        try:
            peer = self.peer(client_address)
            return this_computer(peer) or peer in self.peers
        except Exception:
            return False

    def names(self, handler) -> tuple[bool, tuple[str, ...]]:  # noqa: ANN001 - a request handler of this server
        """Whether a request comes from this computer, and the names the server takes in its `Host` besides `OWN_NAMES`: with a list,
        the address the connection arrived at (the home-network item, D4); none without one, or when the system cannot say."""
        local = this_computer(self.peer(handler.client_address))
        if not self.peers:
            return local, ()
        try:
            return local, (self.arrived_at(handler.connection),)
        except OSError:
            return local, ()


def bound(port: int, handler, peers: tuple[str, ...] = ()) -> QuietServer:  # noqa: ANN001 - a request handler class
    """A server for `handler` on `port`, answering nothing until it is served: on this computer only, or with `peers` on every IPv4
    address, letting in those computers as well. Raises `OSError` when the port cannot be used."""
    server = QuietServer((EVERYWHERE if peers else HERE, port), handler)
    server.peers = tuple(peers)
    return server
