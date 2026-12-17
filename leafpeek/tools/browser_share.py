"""`leafpeek browser-share`: keeps a browser's screen sharing of the game running on this computer, for readers that come and go.

Chrome keeps a shared window only while the page that asked for it stays open. This program serves that page and holds the latest
picture it sent, and nothing else: it reads nothing, so changing LeafPeek never needs it restarted. Readers (`leafpeek browser-check
--shared`, `leafpeek browser-app`, or `SharedInput` in a program of your own) ask it for pictures and can be stopped and started
as often as needed, while the game stays shared. Everything stays on this computer, and the pictures only in memory.
"""

from __future__ import annotations

import argparse
import http.client
import json
import sys
import threading
import time
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from leafpeek import look, platform
from leafpeek.engine.inputs import FrameInput, Observation, PushInput, Stopped
from leafpeek.host.quiet_server import QuietServer, own_host, own_post
from leafpeek.tools import ports

PAGE = Path(__file__).with_name("browser_share.html")
PORT = 8772
LARGEST = 40_000_000  # bytes of one picture, as for the browser check
WAIT = 2.0  # seconds a reader's question waits for a newer picture
FRESH = 5.0  # seconds after which a picture is too old to give: the page has stopped sending
ABOUT = ("browser", "format", "color_space", "png_ms", "again")  # what the page may tell about a picture; "again": sent again unchanged
READER = "reader"  # the X-LeafPeek header that readers send; a web page of another site cannot send it here


class Share:
    """The page and the latest picture, served to this computer only."""

    def __init__(self, port: int = PORT, clock: Callable[[], float] = time.monotonic) -> None:
        self.id = f"{time.time():.6f}"  # tells readers that the share was started again and counts from 1
        self.arrived = 0  # the number of the latest picture
        self._clock = clock
        self._changed = threading.Condition()
        self._latest: tuple[int, float, bytes, str] | None = None  # number, when it arrived, the PNG, what the page told about it
        share = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_) -> None:
                pass

            def _answer(self, status: int, body: bytes = b"", kind: str = "text/plain", **headers: str) -> None:
                self.send_response(status)
                for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store",
                                    "Content-Security-Policy": "frame-ancestors 'none'", "X-Share": share.id, **headers}.items():
                    self.send_header(name.replace("_", "-"), value)
                self.end_headers()
                self.wfile.write(body)

            def _own(self) -> bool:
                return own_host(self.headers.get("Host"), self.server.server_port)

            def do_GET(self) -> None:
                where = urlsplit(self.path)
                if not self._own():
                    self._answer(403)
                elif where.path == "/":
                    self._answer(200, PAGE.read_bytes(), "text/html; charset=utf-8")
                elif where.path == "/look.css":
                    # The page's colours and type. Read at each request, since the share promises never to need a restart when
                    # LeafPeek changes; it needs no X-LeafPeek header, which guards only the pictures.
                    self._answer(200, look.text("look.css").encode("utf-8"), "text/css; charset=utf-8")
                elif where.path != "/latest":
                    self._answer(404)
                elif self.headers.get("X-LeafPeek") != READER:
                    self._answer(403)
                else:
                    try:
                        after = int(parse_qs(where.query).get("after", ["0"])[0])
                    except ValueError:
                        self._answer(400)
                        return
                    found = share.after(after, WAIT)
                    if found is None:
                        self._answer(204)
                    else:
                        number, png, about = found
                        self._answer(200, png, "image/png", X_Number=str(number), X_About=about)

            def do_POST(self) -> None:
                if not own_post(self.headers.get("Host"), self.headers.get("Origin"), self.server.server_port):
                    self._answer(403)
                    return
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    self._answer(411)
                    return
                if not 0 < length <= LARGEST:
                    self._answer(413)
                    return
                body = self.rfile.read(length)
                if self.path != "/picture" or not body.startswith(b"\x89PNG\r\n\x1a\n"):
                    self._answer(400, b"a PNG picture is needed")
                    return
                try:
                    told = json.loads(self.headers.get("X-About", "{}"))
                except (ValueError, RecursionError):
                    told = {}
                share.put(body, told if isinstance(told, dict) else {})
                self._answer(204)

        self.server = QuietServer(("127.0.0.1", port), Handler)
        self.server.daemon_threads = True  # a reader killed while it waits must not hold the share up
        self.address = f"127.0.0.1:{self.server.server_port}"

    def put(self, png: bytes, told: dict[str, Any]) -> int:
        """Keeps a picture from the page as the latest; its number."""
        about = json.dumps({k: told[k] is True if k == "again" else str(told[k])[:200] for k in ABOUT if k in told})
        with self._changed:
            self.arrived += 1
            self._latest = (self.arrived, self._clock(), png, about)
            self._changed.notify_all()
            return self.arrived

    def after(self, number: int, wait: float) -> tuple[int, bytes, str] | None:
        """The latest picture if its number is above `number` and it is fresh, waiting up to `wait` seconds for one; or None."""
        end = time.monotonic() + wait
        with self._changed:
            while True:
                if self._latest is not None and self._latest[0] > number and self._clock() - self._latest[1] <= FRESH:
                    found, _, png, about = self._latest
                    return found, png, about
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self._changed.wait(left)

    def start(self) -> None:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def latest(address: str, after: int, timeout: float = WAIT + 2) -> tuple[str | None, int, bytes, dict[str, Any]] | None:
    """Asks the share at `address` for a picture newer than `after`: (the share's id, the picture's number, the PNG, what the page
    told about it), or (the share's id, 0, b"", {}) when none came. Raises OSError when the share is not running."""
    connection = http.client.HTTPConnection(address, timeout=timeout)
    try:
        connection.request("GET", f"/latest?after={after}", headers={"X-LeafPeek": READER})
        answer = connection.getresponse()
        body = answer.read()
        if answer.status == 204:
            return answer.getheader("X-Share"), 0, b"", {}
        if answer.status != 200:
            raise OSError(f"the share answered {answer.status}")
        about = json.loads(answer.getheader("X-About") or "{}")
        return answer.getheader("X-Share"), int(answer.getheader("X-Number") or 0), body, about if isinstance(about, dict) else {}
    except (ValueError, http.client.HTTPException) as error:
        raise OSError(f"the share's answer could not be read: {error}") from error
    finally:
        connection.close()


class SharedInput(FrameInput):
    """Pictures from `leafpeek browser-share`, as a browser sends them. It follows the share when the share is stopped and started
    again, and tells a lost share as any program that hands pictures over does (`PushInput`)."""

    def __init__(self, address: str = f"127.0.0.1:{PORT}", clock: Callable[[], float] = time.monotonic) -> None:
        self.address = address
        self._frames = PushInput(clock)
        self._closed = threading.Event()

    def open(self) -> None:
        self._closed.clear()
        threading.Thread(target=self._follow, name="leafpeek-shared-input", daemon=True).start()

    def next(self, stopped: Stopped) -> Observation | None:
        return self._frames.next(stopped)

    def now(self) -> float:
        return self._frames.now()

    def close(self) -> None:
        self._closed.set()  # the thread ends after its question; nobody waits for it

    def _follow(self) -> None:
        share, number = None, 0
        while not self._closed.is_set():
            try:
                found = latest(self.address, number)
            except Exception:  # the share is not running (yet, or any more), or answered something unexpected
                self._closed.wait(1.0)
                continue
            if found is None or self._closed.is_set():
                continue
            run, arrived, png, _ = found
            if run != share or (arrived and arrived < number):  # a share started again counts from 1
                share, number = run, 0
                if not arrived:
                    continue
            if not arrived:
                continue
            number = arrived
            try:
                self._frames.submit(png)
            except Exception:  # not a picture that can be read; the next one may be. The thread must never end on its own
                self._closed.wait(1.0)


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=PORT, help=f"the port of the page on this computer (default {PORT})")


def _run(args: argparse.Namespace) -> int:
    what = "browser-share cannot show its page"
    refused = ports.out_of_range(args.port, what, PORT)
    if refused:  # binding such a port raises OverflowError, not OSError
        print(refused, file=sys.stderr)
        return 1
    try:
        share = Share(args.port)  # bound first, answering nobody until `start`: nothing has started when the port cannot be used
    except OSError as error:
        print(ports.in_use(args.port, what, error), file=sys.stderr)
        return 1
    asked = []  # a stop request's handler takes no lock (platform.base.StopRequests.handle): it only adds to this list
    stops = platform.stop_requests()
    stops.handle(lambda: asked.append(True))  # before the share answers, so a reader that sees it can also stop it
    share.start()
    url = f"http://{share.address}/"
    print(f"Open {url} in the browser, if it did not open by itself, press the button there and choose the game's window.")
    print("Keep that page open. Readers: leafpeek browser-check --shared, leafpeek browser-app. Ctrl+C stops sharing.")
    webbrowser.open(url)
    told, arriving, counted = 0, False, time.monotonic()
    try:
        while not asked:
            time.sleep(1.0)
            now, seen = time.monotonic(), share.after(0, 0)
            fresh = seen is not None
            if fresh != arriving:
                print("Pictures are arriving." if fresh else "No pictures are arriving: the page was closed, or the game's window is not shared.", flush=True)
                arriving = fresh
            if arriving and now - counted >= 10:
                print(f"{share.arrived - told} pictures in the last {now - counted:.0f} seconds.", flush=True)
                told, counted = share.arrived, now
    finally:
        share.stop()
        stops.ignore()
    return 0


COMMAND = ("browser-share", "share the game from your browser once, for LeafPeek's readers to come and go (docs/displays.md)", _arguments, _run)
