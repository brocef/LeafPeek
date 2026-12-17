"""The web server of LeafPeek's pages, `leafpeek browser-check` and `leafpeek browser-share`: quiet about readers that go
away, and keeping its port to itself.

A module of its own, importing neither the host nor the share, so that both can use it.
"""

from __future__ import annotations

import sys
from http.server import ThreadingHTTPServer

from leafpeek import platform

OWN_NAMES = ("127.0.0.1", "localhost")  # this computer's names a page may be opened at, in any case (the localhost item, D1)


def own_host(host: str | None, port: int) -> bool:
    """Whether a request's `Host` is one of this computer's own names with the server's own port: what keeps other web sites
    from reaching the server through a name of theirs that points at this computer. The name is compared in any case; the
    port exactly."""
    name, colon, sent_port = (host or "").rpartition(":")
    return bool(colon) and name.lower() in OWN_NAMES and sent_port == str(port)


def own_post(host: str | None, origin: str | None, port: int) -> bool:
    """Whether a POST comes from one of the server's own pages: its `Host` is the server's own (`own_host`), and its `Origin`
    is the page that same `Host` names. Both are checked here together: an `Origin` that only matches its `Host` would let a
    rebinding pair through (`evil.example:8770` with `http://evil.example:8770`)."""
    return (own_host(host, port) and origin is not None and origin.startswith("http://")
            and origin.removeprefix("http://").lower() == host.lower())


class QuietServer(ThreadingHTTPServer):
    """Three things the standard library's server does not do:

    - A reader that goes away mid-answer (a broken pipe, or on Windows a reset connection) is ordinary: nothing is printed for it.
    - On Windows, `SO_REUSEADDR` would let a second program bind a port another is already listening on, so that two of
      LeafPeek's servers would share it without a word: there the port is taken for this server alone (`platform.bind_alone`),
      and a port is reused only as the system allows (`platform.reuse_closing_ports`).
    - A connection that stops sending for `idle` seconds (a body shorter than its `Content-Length`, or nothing sent at all), or
      one answer that takes longer than that to write, is closed without an answer. The standard library's handler catches the
      `TimeoutError` and logs it through `log_message`, which LeafPeek's handlers silence. A server that waits more than
      `idle` seconds for the other side to send (a WebSocket), or whose one write of an answer can take longer, must set a
      larger `idle`. A handler waiting before it answers (a long poll) is not limited: no read or write is pending then."""

    allow_reuse_address = platform.reuse_closing_ports()
    # Seconds. Each read of a request waits at most this long for data, and each write of an answer has this long in all (a
    # socket's limit on `sendall` is on the whole write). Read at each connection the server accepts.
    idle = 10

    def get_request(self):  # noqa: ANN201 - as the standard library has it
        connection, address = super().get_request()
        connection.settimeout(self.idle)
        return connection, address

    def server_bind(self) -> None:
        platform.bind_alone(self.socket)
        super().server_bind()

    def handle_error(self, request, client_address):  # noqa: ANN001 - as the standard library names them
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)
