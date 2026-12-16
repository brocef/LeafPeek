"""The web server of LeafPeek's pages, `leafpeek browser-check` and `leafpeek browser-share`: quiet about readers that go
away, and keeping its port to itself.

A module of its own, importing neither the host nor the share, so that both can use it.
"""

from __future__ import annotations

import sys
from http.server import ThreadingHTTPServer

from leafpeek import platform


class QuietServer(ThreadingHTTPServer):
    """Two things the standard library's server does not do:

    - A reader that goes away mid-answer (a broken pipe, or on Windows a reset connection) is ordinary: nothing is printed for it.
    - On Windows, `SO_REUSEADDR` would let a second program bind a port another is already listening on, so that two of
      LeafPeek's servers would share it without a word: there the port is taken for this server alone (`platform.bind_alone`),
      and a port is reused only as the system allows (`platform.reuse_closing_ports`)."""

    allow_reuse_address = platform.reuse_closing_ports()

    def server_bind(self) -> None:
        platform.bind_alone(self.socket)
        super().server_bind()

    def handle_error(self, request, client_address):  # noqa: ANN001 - as the standard library names them
        if isinstance(sys.exc_info()[1], ConnectionError):
            return
        super().handle_error(request, client_address)
