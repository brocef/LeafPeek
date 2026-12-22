"""A small server on this computer in place of OSMS, small pictures made here, and a clock the test moves, for the tests of item icons
(leafpeek/host/item_icons.py)."""

from __future__ import annotations

import contextlib
import queue
import socket
import threading
from collections.abc import Callable, Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

from leafpeek.host.item_icons import Clock, ItemIcons

SAFETY = 10  # seconds after which a wait here fails its test


def picture(number: int = 0, across: int = 6, down: int = 5) -> np.ndarray:
    """A block of one colour, another for each number, with a see-through first column and a half see-through second one."""
    pixels = np.full((down, across, 4), (number % 250, 40, 200, 255), np.uint8)
    pixels[:, 0] = 0
    pixels[:, 1:2, 3] = 128
    return pixels


def png(pixels: np.ndarray) -> bytes:
    return cv2.imencode(".png", pixels)[1].tobytes()


class HandClock(Clock):
    """Stands still until the test moves it: a wait here ends only by a change, never by real time."""

    def __init__(self) -> None:
        self.time, self.day = 1000.0, 1_800_000_000.0
        self.waits: queue.SimpleQueue[float] = queue.SimpleQueue()  # the lengths asked for

    def now(self) -> float:
        return self.time

    def today(self) -> float:
        return self.day

    def wait(self, changed: threading.Condition, seconds: float | None) -> None:
        if seconds is not None:
            self.waits.put(seconds)
        changed.wait()


def move(icons: ItemIcons, seconds: float) -> None:
    with icons._changed:
        icons._clock.time += seconds
        icons._changed.notify_all()


def settled(icons: ItemIcons) -> None:
    """Waits until nothing is being looked for or downloaded and nothing can begin before the clock moves or more is asked for."""
    with icons._changed:
        assert icons._changed.wait_for(lambda: not (icons._busy or icons._downloads or icons._look or icons._ready()), SAFETY), "the icons never settled"


class IconServer:
    """Answers `/<ID in 8 digits>.png` with what `answers` holds: bytes, a status, or a function that is given the request's handler and
    does everything itself. An ID without an answer gets its own `picture`. `asked` holds the IDs in the order they came, `most` how
    many were open at once. While `gate` is closed, requests wait before they are answered."""

    def __init__(self) -> None:
        self.answers: dict[int, bytes | int | Callable] = {}
        self.usual: bytes | int | Callable | None = None  # for an ID without an answer of its own
        self.asked: list[int] = []
        self.headers: list[dict[str, str]] = []
        self.gate = threading.Event()
        self.gate.set()
        self.changed = threading.Condition()
        self.open = self.most = 0
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_) -> None:
                pass

            def do_GET(self) -> None:
                item_id = int(self.path.rpartition("/")[2].removesuffix(".png"))
                with outer.changed:
                    outer.asked.append(item_id)
                    outer.headers.append(dict(self.headers))
                    outer.open += 1
                    outer.most = max(outer.most, outer.open)
                    outer.changed.notify_all()
                try:
                    assert outer.gate.wait(60), "the test never opened the gate"
                    with contextlib.suppress(OSError):  # LeafPeek may hang up first
                        outer.answer(self, outer.answers.get(item_id, outer.usual))
                finally:
                    with outer.changed:
                        outer.open -= 1
                        outer.changed.notify_all()

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = f"http://127.0.0.1:{self.server.server_port}/icons/" + "{:08d}.png"
        self.thread = threading.Thread(target=self.server.serve_forever, name="icon server")
        self.thread.start()

    def answer(self, request: BaseHTTPRequestHandler, what: bytes | int | Callable | None) -> None:
        if callable(what):
            what(request)
            return
        body = what if isinstance(what, bytes) else b"" if isinstance(what, int) else png(picture(self.asked[-1]))
        request.send_response(what if isinstance(what, int) else 200)
        request.send_header("Content-Length", str(len(body)))
        request.end_headers()
        request.wfile.write(body)

    def until(self, wanted: Callable[[], bool]) -> None:
        with self.changed:
            assert self.changed.wait_for(wanted, SAFETY), f"the server was asked only for {self.asked}"

    def close(self) -> None:
        self.gate.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(SAFETY)


@contextlib.contextmanager
def icon_server() -> Iterator[IconServer]:
    server = IconServer()
    try:
        yield server
    finally:
        server.close()


class RawServer:
    """Takes connections at `address` and lets `talk` say on each, byte for byte, what it likes. Then it only listens until LeafPeek hangs up, and
    `hung_up` is set. `said` and `more` are for `talk`: it has said its first part, and it may go on."""

    def __init__(self, talk: Callable[[RawServer, socket.socket], socket.socket | None], scheme: str = "http") -> None:
        self.said, self.more, self.hung_up = threading.Event(), threading.Event(), threading.Event()
        self.closing = False
        self.talk = talk
        self.listening = socket.create_server(("127.0.0.1", 0))
        self.port = self.listening.getsockname()[1]
        self.address = f"{scheme}://127.0.0.1:{self.port}/" + "{:08d}.png"
        self.threads = [threading.Thread(target=self._accept, name="raw server")]
        self.threads[0].start()

    def _accept(self) -> None:
        while True:
            connection, _ = self.listening.accept()
            if self.closing:
                connection.close()
                return
            self.threads.append(threading.Thread(target=self._serve, args=(connection,), name="raw server, one connection"))
            self.threads[-1].start()

    def _serve(self, connection: socket.socket) -> None:
        connection.settimeout(SAFETY)
        try:
            connection = self.talk(self, connection) or connection
            while connection.recv(65536):
                pass
            self.hung_up.set()
        except TimeoutError:  # LeafPeek did not hang up
            pass
        except OSError:  # it did, with something unread
            self.hung_up.set()
        finally:
            connection.close()

    def close(self) -> None:
        self.closing = True
        self.more.set()
        with contextlib.suppress(OSError):
            socket.create_connection(("127.0.0.1", self.port), SAFETY).close()  # wakes `accept`
        for thread in self.threads:
            thread.join(SAFETY)
        self.listening.close()


def heard(connection: socket.socket) -> bytes:
    """A request's head."""
    data = b""
    while not data.endswith(b"\r\n\r\n"):
        part = connection.recv(65536)
        if not part:
            raise ConnectionError("hung up before the end of the request")
        data += part
    return data


@contextlib.contextmanager
def raw_server(talk: Callable[[RawServer, socket.socket], socket.socket | None], scheme: str = "http") -> Iterator[RawServer]:
    server = RawServer(talk, scheme)
    try:
        yield server
    finally:
        server.close()
