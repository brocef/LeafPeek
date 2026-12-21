"""Where `leafpeek overlay`'s views come from and where the player's messages go (docs/displays.md, "The overlay for a host
somewhere else"; the home overlay item).

`Lines` reads views on standard input and writes messages on standard output, one JSON object per line. `AppSource` asks
`leafpeek browser-app` on another computer of the home network for its view over plain HTTP, at the address the player typed
(`app_address`), and posts the messages to it. Standard library only: no new package (design section 2's dependency rule).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from ipaddress import AddressValueError, IPv4Address
from typing import Any, TextIO

from leafpeek.host import quiet_server
from leafpeek.host.targets import RemoteTargets, Targets
from leafpeek.tools import ports

APP_PORT = 8770  # browser-app's own port, unless its --port changed it

_START = "leafpeek overlay cannot start: --app"
_NAME = "is not a number address. Give the address browser-app printed, such as http://192.168.1.20:8770 (it refuses names)."
_NOT_HOME = ("is not this computer (127.0.0.1) or an address on a home network (10.x.x.x, 172.16.x.x to 172.31.x.x, 192.168.x.x "
             "or 169.254.x.x).")
_IPV6 = "is an IPv6 address. Give the IPv4 address browser-app printed, such as 192.168.1.20:8770."
_HTTPS = "uses https://, which LeafPeek's page does not serve yet. Give the http:// address browser-app printed."
_PORT = ("has no usable port: a port is a number from 1 to 65535; browser-app prints its own, 8770 unless --port changed it.")
_MORE = "holds more than an address. Give only the address and port browser-app printed, such as http://192.168.1.20:8770."


def app_address(text: str) -> tuple[str, int]:
    """The address and port of `browser-app` that `--app` names: `A.B.C.D[:PORT]`, with or without `http://` before it and one `/`
    after it, so that the line browser-app prints can be pasted. `A.B.C.D` is 127.0.0.1, `localhost` (made 127.0.0.1, so that no
    name is looked up), or an address on a home network (`quiet_server.home_address`). The port is 8770 when none is given.
    Raises ValueError with the one line to print for anything else (spec D1)."""

    def refused(why: str) -> ValueError:
        return ValueError(f"{_START} {text} {why}")

    rest = text.strip()
    if rest.lower().startswith("https://"):
        raise refused(_HTTPS)
    if rest.lower().startswith("http://"):
        rest = rest[len("http://"):]
    rest = rest.removesuffix("/")
    if any(mark in rest for mark in "/#?@"):
        raise refused(_MORE)
    if "[" in rest or rest.count(":") > 1:
        raise refused(_IPV6)
    name, colon, port_text = rest.rpartition(":")
    if not colon:
        name, port = rest, APP_PORT
    elif port_text.isascii() and port_text.isdigit() and 1 <= int(port_text) <= ports.HIGHEST:
        port = int(port_text)
    else:
        raise refused(_PORT)
    if name.lower() == "localhost":
        return "127.0.0.1", port
    if name == "127.0.0.1":
        return name, port
    if (home := quiet_server.home_address(name)) is not None:
        return home, port
    try:
        IPv4Address(name)
    except (AddressValueError, ValueError):
        raise refused(_NAME) from None
    raise refused(_NOT_HOME)


class Source:
    """Where an overlay's views come from and where its messages go: what `leafpeek.tools.overlay.Connected` draws through, so that
    a new way to reach a core (part C's WebSocket) needs no change to the drawing."""

    ended = False  # True once no more views will come, which ends the overlay
    stops = False  # whether `close` ends `run` soon (standard input cannot be cut off)

    def __init__(self) -> None:
        self.report: Callable[[str, str], object] = lambda text, tone: None  # shows (text, tone) on the overlay for a while

    def run(self, handed: Callable[[dict[str, Any]], None]) -> None:
        """Blocks, handing each new view, until the views end or `close` is called."""
        raise NotImplementedError

    def send(self, message: Any) -> None:
        """Passes a message of the player's on to the core."""
        raise NotImplementedError

    def notices(self) -> list[tuple[str, str]]:
        """The source's own notices, as (text, tone) pairs."""
        return []

    def drawable(self, view: dict[str, Any] | None) -> dict[str, Any] | None:
        """The view as it is to be drawn now, or None for nothing at all."""
        return view

    def targets(self) -> Targets:
        """What the settings window's buttons open: by default what is safe with the core elsewhere."""
        return RemoteTargets()

    def close(self) -> None:
        """Asks `run` to end."""


class Lines(Source):
    """Views read as lines of JSON from `views` (standard input), and messages written as lines of JSON to `out` (standard output)."""

    def __init__(self, views: Iterable[str], out: TextIO | None) -> None:
        super().__init__()
        self._views, self._out = views, out

    def run(self, handed: Callable[[dict[str, Any]], None]) -> None:
        try:
            for line in self._views:
                handed(json.loads(line))
        finally:
            self.ended = True

    def send(self, message: Any) -> None:
        print(json.dumps(message), file=self._out, flush=True)
