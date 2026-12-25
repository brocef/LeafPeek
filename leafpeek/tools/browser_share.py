"""`leafpeek browser-share`: keeps a browser's screen sharing of the game running on this computer, for readers that come and go.

Chrome keeps a shared window only while the page that asked for it stays open. This program serves that page and holds the latest
picture it sent, and nothing else: it reads nothing, so changing LeafPeek never needs it restarted. Readers (`leafpeek browser-check
--shared`, `leafpeek browser-app`, or `SharedInput` in a program of your own) ask it for pictures and can be stopped and started
as often as needed, while the game stays shared. Everything stays on this computer, and the pictures only in memory, unless
`--network` names other computers of the home network: those may then read the pictures too, and nothing else (docs/displays.md,
"From another computer on the home network"). The page and the pictures it sends are still taken from this computer only.
"""

from __future__ import annotations

import argparse
import errno
import http.client
import json
import socket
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
from leafpeek.engine.inputs import FrameInput, Observation, PushInput, Stopped, decode_png, system_of
from leafpeek.host import quiet_server
from leafpeek.host.quiet_server import own_host, own_post
from leafpeek.tools import ports

PAGE = Path(__file__).with_name("browser_share.html")
PORT = 8772
LARGEST = 40_000_000  # bytes of one picture, as for the browser check
WAIT = 2.0  # seconds a reader's question waits for a newer picture
FRESH = 5.0  # seconds after which a picture is too old to give: the page has stopped sending
# What the page may tell about a picture. "again": sent again unchanged; "worker": sent from the page's worker; "visible": the page's
# visibilityState; "surface": the kind of share, in the browser's word; the times in milliseconds: from the frame before to this one, drawing it, encoding it, and sending the last picture.
ABOUT = ("browser", "surface", "format", "color_space", "png_ms", "again", "worker", "visible", "frame_gap_ms", "draw_ms", "send_ms")
YES_OR_NO = ("again", "worker")
SYSTEMS = {"mac": "a Mac", "windows": "Windows", None: "a system LeafPeek does not know"}  # as `SharedInput` tells them
REFUSED = 403  # the share's answer to a reader it does not let read: one that named it by a name it does not go by
READER = "reader"  # the X-LeafPeek header that readers send; a web page of another site cannot send it here


class Share:
    """The page and the latest picture, served to this computer only. With `peers` (home-network addresses,
    `quiet_server.network_list`) those computers may also read the latest picture, at `/latest` only (the home-network item, D5):
    the page, the look and every POST stay with this computer, and every other computer's connection is closed unanswered."""

    def __init__(self, port: int = PORT, clock: Callable[[], float] = time.monotonic, peers: tuple[str, ...] = ()) -> None:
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

            def do_GET(self) -> None:
                where = urlsplit(self.path)
                here, also = self.server.names(self)
                if not own_host(self.headers.get("Host"), self.server.server_port, also):
                    self._answer(403)
                elif not here and where.path != "/latest":  # another computer may only read the pictures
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
                here, also = self.server.names(self)  # only this computer may send a picture, whatever Host and Origin say
                if not here or not own_post(self.headers.get("Host"), self.headers.get("Origin"), self.server.server_port, also):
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
                if len(body) < length:  # the page gave it up on its way, as it does when sharing stops
                    self.close_connection = True
                    return
                if self.path != "/picture" or not body.startswith(b"\x89PNG\r\n\x1a\n"):
                    self._answer(400, b"a PNG picture is needed")
                    return
                try:
                    told = json.loads(self.headers.get("X-About", "{}"))
                except (ValueError, RecursionError):
                    told = {}
                share.put(body, told if isinstance(told, dict) else {})
                self._answer(204)

        self.server = quiet_server.bound(port, Handler, peers)
        self.server.daemon_threads = True  # a reader killed while it waits must not hold the share up
        self.address = f"127.0.0.1:{self.server.server_port}"

    def put(self, png: bytes, told: dict[str, Any]) -> int:
        """Keeps a picture from the page as the latest; its number."""
        about = json.dumps({k: told[k] is True if k in YES_OR_NO else str(told[k])[:200] for k in ABOUT if k in told})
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


class Answered(OSError):
    """The share answered with a status other than 200 and 204: an `OSError`, as before, that keeps the status."""

    def __init__(self, status: int) -> None:
        super().__init__(f"the share answered {status}")
        self.status = status


def _reason(error: BaseException, there: bool, seconds: float) -> str | None:
    """D9's reason for one error, or None when it is not one of the kinds it names. `there`: the share is on another computer."""
    if isinstance(error, Answered):
        if error.status == REFUSED:
            return "it refused this reader (403). Give --share the number address that browser-share printed, not a name."
        return f"it answered {error.status}."
    if isinstance(error, ConnectionRefusedError):
        if there:
            return "nothing answers on that port. Is leafpeek browser-share running there, with --network naming this computer?"
        return "nothing answers on that port. Is leafpeek browser-share running?"
    if isinstance(error, ConnectionError):  # reset, aborted, or closed with no answer (http.client.RemoteDisconnected)
        if there:
            return ("the share closed the connection without answering: it was stopped, or it does not let this computer in (start it "
                    "with --network and this computer's address).")
        return "the share closed the connection without answering: it was stopped."
    if isinstance(error, TimeoutError):
        return (f"no answer in {seconds:.0f} seconds. The address may be wrong, or that computer's firewall keeps the connection out "
                "(on Windows the network must be Private and Python allowed; docs/displays.md).")
    if isinstance(error, socket.gaierror):
        return "the name could not be found. Give the number address that browser-share printed."
    if isinstance(error, OSError) and error.errno in (errno.EHOSTUNREACH, errno.ENETUNREACH):
        return ("this computer finds no way to that address. It may be wrong or on another network; on a Mac, allow Local Network "
                "for the terminal (docs/displays.md).")
    return None


def why(error: BaseException, address: str, seconds: float) -> str:
    """The line that says why reading the share at `address` failed with `error` (the home-network item, D9). An error `latest`
    wrapped is looked at through its cause. `seconds`: how long a question waits for its answer."""
    host = address.rpartition(":")[0] if ":" in address else address
    there = not (quiet_server.this_computer(host) or host.lower() == "localhost")
    reason = _reason(error, there, seconds)
    if reason is None and error.__cause__ is not None:
        reason = _reason(error.__cause__, there, seconds)
    return f"Reading the share at {address}: {reason or f'{error}.'}"


def latest(address: str, after: int, timeout: float = WAIT + 2) -> tuple[str | None, int, bytes, dict[str, Any]] | None:
    """Asks the share at `address` for a picture newer than `after`: (the share's id, the picture's number, the PNG, what the page
    told about it), or (the share's id, 0, b"", {}) when none came. Raises OSError when the share is not running, and `Answered`
    (an OSError with the status) when it answered something else, such as `REFUSED`."""
    connection = http.client.HTTPConnection(address, timeout=timeout)
    try:
        connection.request("GET", f"/latest?after={after}", headers={"X-LeafPeek": READER})
        answer = connection.getresponse()
        body = answer.read()
        if answer.status == 204:
            return answer.getheader("X-Share"), 0, b"", {}
        if answer.status != 200:
            raise Answered(answer.status)
        about = json.loads(answer.getheader("X-About") or "{}")
        return answer.getheader("X-Share"), int(answer.getheader("X-Number") or 0), body, about if isinstance(about, dict) else {}
    except (ValueError, http.client.HTTPException) as error:
        raise OSError(f"the share's answer could not be read: {error}") from error
    finally:
        connection.close()


class SharedInput(FrameInput):
    """Pictures from `leafpeek browser-share`, as a browser sends them. It follows the share when the share is stopped and started
    again, and tells a lost share as any program that hands pictures over does (`PushInput`). With `tell`, it also says why it cannot
    read the share: the first time, again when the reason changes, and once when it reads again (`why`); and which system the
    browser runs on, at the first picture and whenever it changes. A share that refuses it (`REFUSED`) is not asked again until the
    input is opened again, since the same address would be refused again. `pictures_from` is that system for the newest picture
    handed on (`system_of`), so that `font_set: auto` reads it with that system's letters. Each picture has its kind of share (`Observation.surface`).

    Each opening has a thread and an Event of its own. A thread whose question is still out when the input is closed ends after it, and hands nothing on, also
    when the input was opened again meanwhile. A picture handed on before the closing may still wait for the engine, with the time it came. Open and close it
    from one thread at a time."""

    retry = 1.0  # seconds to wait after a question that failed

    def __init__(self, address: str = f"127.0.0.1:{PORT}", clock: Callable[[], float] = time.monotonic,
                 tell: Callable[[str], object] | None = None) -> None:
        self.address = address
        self._tell = tell
        self._frames = PushInput(clock, most_waiting=1)  # an engine slower than the share reads the newest picture (picture rate, D5)
        self._closed = threading.Event()  # the newest opening's
        self._handing = threading.Lock()  # held while a picture is handed on, and to close
        self._from: str | None = None
        self._told_from: tuple[str | None] | None = None  # the system last told, once one has been

    @property
    def pictures_from(self) -> str | None:
        return self._from

    def open(self) -> None:
        self.close()  # an input opened twice has one thread too
        self._closed = threading.Event()
        threading.Thread(target=self._follow, args=(self._closed,), name="leafpeek-shared-input", daemon=True).start()

    def next(self, stopped: Stopped) -> Observation | None:
        return self._frames.next(stopped)

    def now(self) -> float:
        return self._frames.now()

    def close(self) -> None:
        self._closed.set()  # the thread ends after its question; nobody waits for it
        with self._handing:  # but for a picture that it is just handing on
            pass

    def _say(self, line: Callable[[], str]) -> bool:
        """Tells the line `line` makes; whether it was told. Nothing in it may end the thread."""
        if self._tell is None:
            return False
        try:
            self._tell(line())
        except Exception:
            pass
        return True

    def _follow(self, closed: threading.Event) -> None:
        share, number = None, 0
        told = None  # the reason last told, until the share answers again
        handed = None  # the PNG handed on last, to know a picture the page sends again (`again`)
        while not closed.is_set():
            try:
                found = latest(self.address, number)
            except Exception as error:  # the share is not running (yet, or any more), or answered something unexpected
                try:
                    line = why(error, self.address, WAIT + 2)
                except Exception:
                    line = None
                if closed.is_set():  # closing cut the question off, or it failed after closing: nothing to tell
                    break
                if isinstance(error, Answered) and error.status == REFUSED:  # the same address would be refused again
                    self._say(lambda: f"{line} It is not asked again until this program is started again.")
                    break
                if line is not None and line != told and self._say(lambda: line):
                    told = line
                closed.wait(self.retry)
                continue
            if found is None or closed.is_set():
                continue
            if told is not None:
                self._say(lambda: f"Reading the share at {self.address}: it answers again.")
                told = None
            run, arrived, png, about = found
            if run != share or (arrived and arrived < number):  # a share started again counts from 1
                share, number, handed = run, 0, None
                if not arrived:
                    continue
            if not arrived:
                continue
            number = arrived
            try:
                pixels = decode_png(png)  # first, so that a picture that cannot be read changes nothing
                if pixels is None:
                    raise ValueError("this is not a picture that can be read")
                system = system_of(about.get("browser"))
                with self._handing:
                    if closed.is_set():
                        break
                    self._from = system  # before the picture is handed on: it is read with its own system's letters
                    self._frames.surface = about.get("surface")
                    # Sent again, and the very picture handed on last. A picture this reader skipped may lie between, so the
                    # page's mark alone is not enough; when in doubt it counts as new. Whether the engine read the picture it
                    # repeats is for PushInput to tell.
                    self._frames.submit(pixels, again=about.get("again") is True and png == handed)
                handed = png
            except Exception:  # not a picture that can be read; the next one may be. The thread must never end on its own
                closed.wait(self.retry)
                continue
            if self._told_from != (system,):
                browser = str(about.get("browser") or "not told")
                if self._say(lambda: f"The shared pictures come from a browser on {SYSTEMS[system]} ({browser})."):
                    self._told_from = (system,)


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=PORT, help=f"the port of the page on this computer (default {PORT})")
    parser.add_argument("--network", nargs="+", action="extend", default=None, metavar="ADDRESS",
                        help="also let these computers on the home network read the game's pictures, with no password (docs/displays.md)")


def _network_line(peers: tuple[str, ...], port: int) -> str:
    """What `--network` adds to the printout (the home-network item, D7)."""
    listed, them = quiet_server.who(peers)
    found = quiet_server.network_address()
    run = (f"leafpeek browser-app --share {found}:{port} --network." if found else
           f"leafpeek browser-app --share ADDRESS:{port} --network, with {quiet_server.NOT_FOUND} as ADDRESS.")
    return (f"Also on the home network, with no password, for {listed} only: any program on {them} can read the game's pictures. "
            f"There, run: {run} The share page still opens only at http://127.0.0.1:{port}/ on this computer.")


def _run(args: argparse.Namespace) -> int:
    what = "browser-share cannot show its page"
    refused = ports.out_of_range(args.port, what, PORT)
    if refused:  # binding such a port raises OverflowError, not OSError
        print(refused, file=sys.stderr)
        return 1
    peers: tuple[str, ...] = ()
    if args.network is not None:
        try:
            peers = quiet_server.network_list(args.network, "browser-share cannot start")
        except ValueError as wrong:
            print(wrong, file=sys.stderr)
            return 1
    try:
        share = Share(args.port, peers=peers)  # bound first, answering nobody until `start`: nothing has started when the port cannot be used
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
    if peers:
        print(_network_line(peers, share.server.server_port))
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
