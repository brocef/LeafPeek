"""Where `leafpeek overlay`'s views come from and where the player's messages go (docs/displays.md, "The overlay for a host
somewhere else"; the home overlay item).

`Lines` reads views on standard input and writes messages on standard output, one JSON object per line. `AppSource` asks
`leafpeek browser-app` on another computer of the home network for its view over plain HTTP, at the address the player typed
(`app_address`), and posts the messages to it. Standard library only: no new package (design section 2's dependency rule).
"""

from __future__ import annotations

import errno
import http.client
import json
import logging
import os
import queue
import socket
import statistics
import sys
import threading
import time
from collections.abc import Callable, Iterable
from ipaddress import AddressValueError, IPv4Address
from typing import Any, TextIO

from leafpeek.host import quiet_server
from leafpeek.host.host import INTERVAL
from leafpeek.host.targets import AppTargets, RemoteTargets, Targets
from leafpeek.tools import ports

log = logging.getLogger("leafpeek")

APP_PORT = 8770  # browser-app's own port, unless its --port changed it
MESSAGES = ("click", "page", "turn", "setting", "text_size")  # the display messages the overlay sends (spec D3); never `input`
BACKOFF = (1, 2, 4, 5)  # seconds before asking again after each failure in a row, the last repeated (spec D5)
ANSWER_WITHIN = 5.0  # seconds a question waits for its answer
REFUSED = 403  # browser-app's answer to a request whose Host it does not go by
CONNECTING, READING, LOST, NOT_ASKED = "connecting", "reading", "lost", "refused"
NOT_LEAFPEEK = "it answered, but not as LeafPeek's page does."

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


class Trips:
    """The overlay's development line (spec D8), once a minute: how long a question for the view took from asking to the end of the
    answer (median and 90th percentile), and how many new views were handed a second. With browser-app's own line, it says where
    the delay between the game and the drawing goes."""

    def __init__(self, clock: Callable[[], float], every: float = 60.0) -> None:
        self._every = every
        self._since = clock()
        self._trips: list[float] = []
        self._views = 0

    def trip(self, seconds: float) -> None:
        self._trips.append(seconds)

    def view(self) -> None:
        self._views += 1

    def line(self, now: float) -> str | None:
        """The line once `every` seconds have passed since the last one (or the start), and then the counts start again; else None."""
        took = now - self._since
        if took < self._every:
            return None
        trips, views = sorted(self._trips), self._views
        self._since, self._trips, self._views = now, [], 0
        per_second = f"{views / took:.1f} views drawn a second"
        if not trips:
            return f"overlay: no question answered; {per_second}"
        ninetieth = statistics.quantiles(trips, n=10, method="inclusive")[8] if len(trips) > 1 else trips[0]
        return (f"overlay: request trip median {statistics.median(trips) * 1000:.0f} ms, 90th percentile {ninetieth * 1000:.0f} ms; "
                f"{per_second}")


class _Closed(Exception):
    """The source was closed before a question could be asked."""


def _one_reason(error: BaseException, there: bool, seconds: float) -> str | None:
    """Why a question to browser-app failed, for one error, worded as `browser_share._reason` words it for the share; None for an
    error of another kind. `there`: browser-app is on another computer."""
    if isinstance(error, ConnectionRefusedError):
        running = "running there, with --network?" if there else "running?"
        return f"nothing answers on that port. Is leafpeek browser-app {running}"
    if isinstance(error, ConnectionError):  # reset, aborted, or closed with no answer (http.client.RemoteDisconnected)
        return ("it closed the connection without answering: it was stopped, or it does not let this computer in (start browser-app "
                "with --network, and this computer's address after it when browser-app's --share names another computer).")
    if isinstance(error, TimeoutError):
        return (f"no answer in {seconds:.0f} seconds. The address may be wrong, or that computer's firewall keeps the connection out "
                "(on Windows the network must be Private and Python allowed; docs/displays.md).")
    if isinstance(error, OSError) and error.errno in (errno.EHOSTUNREACH, errno.ENETUNREACH):
        return ("this computer finds no way to that address. It may be wrong or on another network; on a Mac, allow Local Network "
                "for the terminal (docs/displays.md).")
    if isinstance(error, http.client.HTTPException):  # an answer HTTP cannot read: not a web server's, or not LeafPeek's
        return NOT_LEAFPEEK
    return None


def reason(error: BaseException, there: bool, seconds: float = ANSWER_WITHIN) -> str:
    """Why a question to browser-app failed: the error's own reason, or its cause's, or else its own text."""
    found = _one_reason(error, there, seconds)
    if found is None and error.__cause__ is not None:
        found = _one_reason(error.__cause__, there, seconds)
    return found or f"{error}."


def is_view(found: Any) -> bool:
    """Whether `found` is a view: a JSON object whose `scale` is a number and whose `plugins` is a list."""
    return (isinstance(found, dict) and type(found.get("scale")) in (int, float) and isinstance(found.get("plugins"), list))


def empty_view() -> dict[str, Any]:
    """What is drawn before the first view: every key `Host.view` gives, at interface scale 1, with no picture and no plugins."""
    return {"picture": None, "scale": 1, "status_bar": None, "areas": {}, "minimap_right": None, "notices": [], "notice": "",
            "settings": {}, "values": {}, "reading": {"state": "no_picture", "reason": None, "per_second": 0},
            "declarations": {}, "plugins": [], "unsaved": {}}


def _emptied(view: dict[str, Any], *keys: str) -> dict[str, Any]:
    """A copy of `view` with each plugin's `keys` (its panel, its shapes) empty; the view given is not changed."""
    found = dict(view)
    found["plugins"] = [{**plugin, **{key: [] for key in keys}} if isinstance(plugin, dict) else plugin for plugin in view["plugins"]]
    return found


class AppSource(Source):
    """The view of `leafpeek browser-app` at `address`, asked for over plain HTTP (spec D2): a plain `GET /view` every `INTERVAL`,
    the next question that long after each answer, a view handed only when its text changed. The player's messages are posted to
    `/send` in order, from a thread of their own, with the `Host` and `Origin` browser-app's page would send. Nothing is added to
    browser-app, and no package to LeafPeek.

    When a question fails, the drawing keeps only the dock, a notice says why, and the source asks again after `BACKOFF`; the first
    view resets it. A refusal (403) is not asked again (spec D5). `wait(seconds)` waits between questions and is True once the
    source is closing (tests give their own); `clock` times the questions. In development mode (LEAFPEEK_DEVELOPMENT=1, read once
    here, as `leafpeek run` reads it) it prints and logs `Trips`' line once a minute."""

    stops = True

    def __init__(self, address: tuple[str, int], *, wait: Callable[[float], bool] | None = None,
                 clock: Callable[[], float] = time.monotonic, answer_within: float = ANSWER_WITHIN) -> None:
        super().__init__()
        self.address = address
        self.where = f"{address[0]}:{address[1]}"
        self._there = address[0] != "127.0.0.1"
        self._closing = threading.Event()
        self._wait = wait if wait is not None else self._closing.wait
        self._clock, self._answer_within = clock, answer_within
        self._lock = threading.Lock()  # guards the state and the connections under way
        self._state, self._reason = CONNECTING, ""
        self._told: str | None = None  # the notice last printed
        self._open: set[http.client.HTTPConnection] = set()
        self._messages: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self._failed_kinds: set[str] = set()  # each kind of failed message is logged once
        self._trips = Trips(clock) if os.environ.get("LEAFPEEK_DEVELOPMENT", "") == "1" else None

    # what is drawn

    def notices(self) -> list[tuple[str, str]]:
        with self._lock:  # the state and its reason together
            state, why = self._state, self._reason
        if state == CONNECTING:
            return [(f"Connecting to LeafPeek at {self.where}", "info")]
        if state == LOST:
            return [(f"Reconnecting to LeafPeek at {self.where}: {why}", "warning")]
        if state == NOT_ASKED:
            return [(f"LeafPeek at {self.where} refused this overlay (403). Give --app the number address browser-app printed. "
                     "It is not asked again until the overlay is started again.", "warning")]
        return []

    def drawable(self, view: dict[str, Any] | None) -> dict[str, Any] | None:
        """Before any view, `empty_view`. While lost or refused, the last view without the plugins' cards and shapes: they would
        mark where things were. With pictures not arriving (`reading.state` other than `reading`), the cards without the shapes."""
        if view is None:
            return empty_view()
        if self._state in (LOST, NOT_ASKED):
            return _emptied(view, "panel", "shapes")
        reading = view.get("reading")
        if isinstance(reading, dict) and reading.get("state") != "reading":
            return _emptied(view, "shapes")
        return view

    def targets(self) -> Targets:
        """Configure opens browser-app's settings page here; Open logs and the captures say they are on the core's computer."""
        return AppTargets(self.address)

    # the questions

    def _ask(self, method: str, path: str, body: bytes | None = None, headers: dict[str, str] | None = None) -> tuple[int, bytes]:
        """One question on a connection of its own, which `close` can cut off. `Host` is always written with the port, which
        browser-app's `own_host` needs."""
        host, port = self.address
        connection = http.client.HTTPConnection(host, port, timeout=self._answer_within)
        with self._lock:
            if self._closing.is_set():
                raise _Closed
            self._open.add(connection)
        try:
            connection.request(method, path, body=body, headers={"Host": self.where, **(headers or {})})
            answer = connection.getresponse()
            return answer.status, answer.read()
        finally:
            with self._lock:
                self._open.discard(connection)
            connection.close()

    def _tell(self, line: str, level: int) -> None:
        print(line, file=sys.stderr, flush=True)
        log.log(level, "%s", line)

    def _lost(self, why: str) -> None:
        with self._lock:
            self._state, self._reason = LOST, why
        line = self.notices()[0][0]
        if line != self._told:
            self._told = line
            self._tell(line, logging.WARNING)

    def _found(self) -> None:
        with self._lock:
            was, self._state, self._reason = self._state, READING, ""
        if was == LOST:
            self._tell(f"LeafPeek at {self.where} answers again.", logging.INFO)
        self._told = None

    def run(self, handed: Callable[[dict[str, Any]], None]) -> None:
        sender = threading.Thread(target=self._send_each, name="overlay-messages", daemon=True)
        sender.start()
        self._tell(f"Connecting to LeafPeek at {self.where}", logging.INFO)
        try:
            self._views(handed)
        finally:
            self._messages.put(None)  # the sender's end
            sender.join(self._answer_within + 1)

    def _views(self, handed: Callable[[dict[str, Any]], None]) -> None:
        failures, last = 0, None
        while not self._closing.is_set():
            asked = self._clock()
            try:
                status, body = self._ask("GET", "/view")
            except _Closed:
                return
            except Exception as error:  # not running, not reachable, or an answer that cannot be read
                if self._closing.is_set():  # closing cut the question off
                    return
                self._lost(reason(error, self._there, self._answer_within))
                found = None
            else:
                if self._trips is not None:
                    self._trips.trip(self._clock() - asked)
                if status == REFUSED:  # the same address would be refused again
                    with self._lock:
                        self._state = NOT_ASKED
                    self._tell(self.notices()[0][0], logging.WARNING)
                    return
                try:
                    found = json.loads(body) if status == 200 else None
                except (ValueError, RecursionError):
                    found = None
                if not is_view(found):
                    found = None
                    self._lost(NOT_LEAFPEEK)
            if found is None:
                pause, failures, last = BACKOFF[min(failures, len(BACKOFF) - 1)], failures + 1, None
            else:
                failures, pause = 0, INTERVAL
                self._found()
                if body != last:  # the first view after a loss is always handed
                    last = body
                    handed(found)
                    if self._trips is not None:
                        self._trips.view()
            if self._trips is not None and (line := self._trips.line(self._clock())) is not None:
                self._tell(line, logging.INFO)
            if self._wait(pause):
                return

    # the messages

    def send(self, message: Any) -> None:
        kind = message.get("type") if isinstance(message, dict) else None
        if kind not in MESSAGES:
            log.warning("the overlay sends no message of type %r to LeafPeek; it was dropped", kind)
            return
        if self._state != READING:
            log.info("a %s message was dropped: the connection to LeafPeek at %s is lost", kind, self.where)
            return
        self._messages.put(message)

    def _send_each(self) -> None:
        while (message := self._messages.get()) is not None:
            if self._closing.is_set():
                return
            if self._state != READING:
                log.info("a %s message was dropped: the connection to LeafPeek at %s is lost", message["type"], self.where)
                continue
            try:
                status, body = self._ask("POST", "/send", json.dumps(message).encode("utf-8"),
                                         {"Origin": f"http://{self.where}", "Content-Type": "application/json"})
            except _Closed:
                return
            except Exception as error:
                if self._closing.is_set():
                    return
                self._failed_once(type(error).__name__, f"{error}")
                continue
            if status == 400:  # the host's own sentence
                text = body.decode("utf-8", "replace")
                log.warning("LeafPeek at %s refused a message: %s", self.where, text)
                self.report(text, "warning")
            elif status != 204:
                self._failed_once(f"answer {status}", f"it answered {status}")

    def _failed_once(self, kind: str, text: str) -> None:
        if kind not in self._failed_kinds:
            self._failed_kinds.add(kind)
            log.warning("a message to LeafPeek at %s was not taken: %s", self.where, text)

    def close(self) -> None:
        """Stops asking, and cuts off the questions under way."""
        self._closing.set()
        self._messages.put(None)
        with self._lock:
            under_way = [connection.sock for connection in self._open]
        for sock in under_way:
            if sock is not None:
                try:
                    sock.shutdown(socket.SHUT_RDWR)
                except OSError:  # closed meanwhile
                    pass
