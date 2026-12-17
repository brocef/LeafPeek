"""The web server of LeafPeek's pages, `leafpeek browser-check` and `leafpeek browser-share`: quiet about readers that go
away, and keeping its port to itself.

A module of its own, importing neither the host nor the share, so that both can use it.
"""

from __future__ import annotations

import sys
from http.server import ThreadingHTTPServer

from leafpeek import platform


class QuietServer(ThreadingHTTPServer):
    """Three things the standard library's server does not do:

    - A reader that goes away mid-answer (a broken pipe, or on Windows a reset connection) is ordinary: nothing is printed for it.
    - On Windows, `SO_REUSEADDR` would let a second program bind a port another is already listening on, so that two of
      LeafPeek's servers would share it without a word: there the port is taken for this server alone (`platform.bind_alone`),
      and a port is reused only as the system allows (`platform.reuse_closing_ports`).
    - A connection that stops sending for `idle` seconds (a body shorter than its `Content-Length`, or nothing sent at all), or
      one answer that takes longer than that to write, is closed without an answer. The standard library's handler catches the
      `TimeoutError` and logs it through `log_message`, which LeafPeek's handlers silence. A server that holds a connection
      open with no data for longer than 10 seconds (a long poll, a WebSocket) must set a larger `idle`."""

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
