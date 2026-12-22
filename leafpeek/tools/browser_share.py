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
import statistics
import sys
import threading
import time
import webbrowser
from collections import deque
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from leafpeek import look, platform
from leafpeek.engine.inputs import LOST, FrameInput, Observation, PushInput, Stopped, decode_png, system_of
from leafpeek.host import quiet_server
from leafpeek.host.quiet_server import own_host, own_post
from leafpeek.tools import ports

PAGE = Path(__file__).with_name("browser_share.html")
PORT = 8772
LARGEST = 40_000_000  # bytes of one picture, as for the browser check
WAIT = 2.0  # seconds a reader's question waits for a newer picture
FRESH = 5.0  # seconds after which a picture is too old to give: the page has stopped sending
UNTAKEN = 1.0  # seconds a picture's POST is held while no reader takes it, so that with nobody reading the page sends about one a second
HOLDS = "taken"  # the X-Holds header of the answer to a POST: this share answers when a reader takes the picture (faster-share item, D1)
# What the page may tell about a picture. "again": sent again unchanged; "worker": sent from the page's worker; "visible": the page's
# visibilityState; the times in milliseconds: from the frame before to this one, drawing it, encoding it, sending the last picture
# (with the share's hold), and from Chrome giving the frame to the start of its POST ("made_ms"). "upload_ms" is the share's own: from
# the POST's start to the end of its body (the faster-share item, D6).
ABOUT = ("browser", "format", "color_space", "png_ms", "again", "worker", "visible", "frame_gap_ms", "draw_ms", "send_ms", "made_ms",
         "upload_ms")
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
        # The number, when it arrived (on `clock`, and on the monotonic clock, for the hold it tells), the PNG, what the page told.
        self._latest: tuple[int, float, bytes, str, float] | None = None
        # The highest number given to a reader that takes (`after`), under `_changed`; it only grows. The POST of a picture is
        # answered once it reaches that picture's number, or after `UNTAKEN`, or when the share stops (the faster-share item, D1).
        self.taken = 0
        self._stopping = False
        self.given = 0  # pictures given to readers that take, for the share's line (D7)
        self.given_bytes = 0  # bytes of every picture given, to readers and to programs that only look: the network load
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
                    take, asked = parse_qs(where.query).get("watch") != ["1"], time.monotonic()
                    found = share.after(after, WAIT, take=take)
                    if found is None:
                        self._answer(204)
                    else:
                        number, png, about, arrived = found
                        now = time.monotonic()
                        share.gave(len(png), take)
                        self._answer(200, png, "image/png", X_Number=str(number), X_About=about,
                                     X_Held_Ms=str(round((now - arrived) * 1000)), X_Waited_Ms=str(round((now - asked) * 1000)))

            def do_POST(self) -> None:
                begun = time.monotonic()  # the request line and headers were read just now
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
                uploaded = round((time.monotonic() - begun) * 1000)
                if self.path != "/picture" or not body.startswith(b"\x89PNG\r\n\x1a\n"):
                    self._answer(400, b"a PNG picture is needed")
                    return
                try:
                    told = json.loads(self.headers.get("X-About", "{}"))
                except (ValueError, RecursionError):
                    told = {}
                told = told if isinstance(told, dict) else {}
                share.held(share.put(body, {**told, "upload_ms": uploaded}))
                self._answer(204, X_Holds=HOLDS)

        self.server = quiet_server.bound(port, Handler, peers)
        self.server.daemon_threads = True  # a reader killed while it waits must not hold the share up
        self.address = f"127.0.0.1:{self.server.server_port}"

    def put(self, png: bytes, told: dict[str, Any]) -> int:
        """Keeps a picture from the page as the latest; its number."""
        about = json.dumps({k: told[k] is True if k in YES_OR_NO else str(told[k])[:200] for k in ABOUT if k in told})
        with self._changed:
            self.arrived += 1
            self._latest = (self.arrived, self._clock(), png, about, time.monotonic())
            self._changed.notify_all()
            return self.arrived

    def after(self, number: int, wait: float, take: bool = True) -> tuple[int, bytes, str, float] | None:
        """The latest picture if its number is above `number` and it is fresh, waiting up to `wait` seconds for one: its number, the
        PNG, what the page told, and when it arrived (`time.monotonic`); or None. With
        `take` (a reader that reads each picture it is given), the picture given counts as taken, which answers its POST (`held`);
        a program that only looks passes False, so that it never sets the page's pace (the faster-share item, D3)."""
        end = time.monotonic() + wait
        with self._changed:
            while True:
                if self._latest is not None and self._latest[0] > number and self._clock() - self._latest[1] <= FRESH:
                    found, _, png, about, arrived = self._latest
                    if take and found > self.taken:
                        self.taken = found
                        self._changed.notify_all()
                    return found, png, about, arrived
                left = end - time.monotonic()
                if left <= 0:
                    return None
                self._changed.wait(left)

    def held(self, number: int) -> None:
        """Returns once a reader has taken picture `number` or a later one, `UNTAKEN` seconds after it was called (right after the
        picture arrived), or when the share stops: the page makes its next picture only then (the faster-share item, D1)."""
        end = time.monotonic() + UNTAKEN
        with self._changed:
            while self.taken < number and not self._stopping:
                left = end - time.monotonic()
                if left <= 0:
                    return
                self._changed.wait(left)

    def gave(self, size: int, take: bool) -> None:
        """Counts a picture of `size` bytes given to a reader, for the share's line (D7)."""
        with self._changed:
            self.given += take
            self.given_bytes += size

    def start(self) -> None:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        with self._changed:  # a POST held for a reader is answered now
            self._stopping = True
            self._changed.notify_all()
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


# Seconds the first try to connect to the share may take before a second try, on a new connection, is given the rest of the
# question's limit (the faster-share item, implement round 4). On the Windows PC, twice in five runs of the page check (some
# thousands of questions), a connection to the share on 127.0.0.1 was never made, and its question failed after its whole
# limit; a new connection, from another port of this computer, is made at once instead.
# - Why half a second: a healthy connection takes one trip there and back, within a millisecond on one computer, and on the
#   home network 9 ms at the 90th percentile and 74 ms at most (the pings of W4 and W5, while the share sent pictures). So it
#   cuts none off, and one cut off is only tried again.
# - Why only two tries: Windows can take more than a second to refuse a connection to a port nothing listens on
#   (`quiet_server.served`), longer than the first try. The second try still sees that refusal, so the reader says "nothing
#   answers on that port" (`why`), not "no answer".
# - What the limit bounds: each try's limit is for one address. `socket.create_connection`, which `http.client` uses, looks the
#   name up first, outside any limit, and then tries each address the name stands for, each with the whole limit of that try.
#   So for an address that is one IP address, as LeafPeek's default (127.0.0.1:8772) and its documented `--share
#   192.168.x.y:8772` are, the two tries together take at most the question's limit. A name with several addresses, such as
#   `localhost` (::1 and 127.0.0.1), can take longer than that, as one try could before this change.
CONNECT_FIRST = 0.5


class Connection(http.client.HTTPConnection):
    """The connection `latest` asks the share on. It connects as `http.client.HTTPConnection` does, but in two tries: the first
    within `CONNECT_FIRST`, then, if that one was not made in time, a new one within the rest of the limit. For an address that
    is one IP address (LeafPeek's default and documented share addresses are), the two together never take longer than the
    limit given. A name with several addresses, such as `localhost`, can take longer, and looking a name up is outside the
    limit: `socket.create_connection` gives each address its own limit (see `CONNECT_FIRST`), as it did for one try before.
    Once connected, every read and write has the whole limit, as before: the share may wait `WAIT` before it answers. Any
    other error (a refusal, a name not found) is raised at once, as before. `cut_off`: when the first try was given up
    (`time.monotonic`), or None."""

    cut_off: float | None = None

    def connect(self) -> None:
        whole = self.timeout
        if not isinstance(whole, (int, float)) or whole <= CONNECT_FIRST:  # no limit, or too short to split: one try
            super().connect()
            return
        end = time.monotonic() + whole
        try:
            self.timeout = CONNECT_FIRST
            try:
                super().connect()
            except TimeoutError:
                self.cut_off = time.monotonic()
                left = end - self.cut_off
                if left <= 0:
                    raise
                self.timeout = left
                super().connect()
        finally:
            self.timeout = whole
        self.sock.settimeout(whole)


def latest(address: str, after: int, timeout: float = WAIT + 2, watch: bool = False) -> tuple[str | None, int, bytes, dict[str, Any]] | None:
    """Asks the share at `address` for a picture newer than `after`: (the share's id, the picture's number, the PNG, what the page
    told about it), or (the share's id, 0, b"", {}) when none came. Raises OSError when the share is not running, and `Answered`
    (an OSError with the status) when it answered something else, such as `REFUSED`. With `watch`, the picture is not taken: a
    program that only looks never sets the page's pace (the faster-share item, D3); only a reader that reads every picture takes.
    Connecting is made in up to two tries (`Connection`), which together take at most `timeout` when `address` is one IP
    address; a name with several addresses can take longer, and its lookup is outside the limit. Each read of the answer then
    has `timeout`."""
    connection = Connection(address, timeout=timeout)
    try:
        connection.request("GET", f"/latest?after={after}{'&watch=1' if watch else ''}", headers={"X-LeafPeek": READER})
        answer = connection.getresponse()
        body = answer.read()
        if answer.status == 204:
            return answer.getheader("X-Share"), 0, b"", {}
        if answer.status != 200:
            raise Answered(answer.status)
        about = json.loads(answer.getheader("X-About") or "{}")
        about = about if isinstance(about, dict) else {}
        for header, name in (("X-Held-Ms", "held_ms"), ("X-Waited-Ms", "waited_ms")):  # a share from before D6 sends neither
            if answer.getheader(header) is not None:
                about[name] = int(answer.getheader(header))
        return answer.getheader("X-Share"), int(answer.getheader("X-Number") or 0), body, about
    except (ValueError, http.client.HTTPException) as error:
        raise OSError(f"the share's answer could not be read: {error}") from error
    finally:
        connection.close()


# The parts of a picture's age, in milliseconds, that `SharedInput` keeps (the faster-share item, D6): made in the page, uploaded,
# held at the share, the question's trip less its wait, unpacking, and waiting for the engine to take it.
TIMED = ("made_ms", "upload_ms", "held_ms", "trip_ms", "unpacking_ms", "waiting_ms")
PARTS = ("made", "uploaded", "held at the share", "the trip", "unpacking", "waiting for the engine")
KEPT = 60.0  # seconds of timings a `SharedInput` keeps


def _number(value: Any) -> float | None:
    """A time the page told, as a number, or None when it told none or something else."""
    try:
        found = float(value)
    except (TypeError, ValueError):
        return None
    return found if found == found and found >= 0 else None  # not NaN, not below 0


def _spread(values: list[float], *, words: bool = True) -> str:
    ordered = sorted(values)
    median, ninetieth = statistics.median(ordered), ordered[min(len(ordered) - 1, int(len(ordered) * 0.9))]
    shown = [f"{v:.1f}".rstrip("0").rstrip(".") for v in (median, ninetieth)]
    return f"median {shown[0]}, 90th percentile {shown[1]}" if words else f"{shown[0]} and {shown[1]}"


def timing_line(records: list[dict[str, Any]], seconds: float) -> str:
    """The line `browser-app` prints once a minute in development mode (D6): the pictures LeafPeek took a second, and the median
    and 90th percentile of the age of each new picture and of each of its parts. A picture sent again tells no making time."""
    line = f"In the last {seconds:.0f} s, LeafPeek took {len(records)} pictures, {len(records) / seconds:.2f} a second."
    whole = [r for r in records if all(r.get(name) is not None for name in TIMED)]
    if not whole:
        return line
    ages = _spread([sum(r[name] for name in TIMED) for r in whole])
    parts = "; ".join(f"{part} {_spread([r[name] for r in whole], words=False)}" for name, part in zip(TIMED, PARTS))
    return (f"{line} Age of a new picture, from Chrome giving it to the engine taking it, in ms: {ages}; {parts} "
            f"(median and 90th percentile).")


def _ten_second_line(arrived: int, taken: int, given_bytes: int, seconds: float) -> str:
    """The share's own line every ten seconds (D7): pictures that arrived, those readers took a second, and the megabytes a second
    it gave, which is the network load, measured where it is sent."""
    return (f"{arrived} pictures in the last {seconds:.0f} seconds; readers took {taken / seconds:.1f} a second, and were given "
            f"{given_bytes / seconds / 1_000_000:.1f} MB a second.")


class SharedInput(FrameInput):
    """Pictures from `leafpeek browser-share`, as a browser sends them. It follows the share when the share is stopped and started
    again, and tells a lost share as any program that hands pictures over does (`PushInput`). With `tell`, it also says why it cannot
    read the share: the first time, again when the reason changes, and once when it reads again (`why`); and which system the
    browser runs on, at the first picture and whenever it changes. A share that refuses it (`REFUSED`) is not asked again until the
    input is opened again, since the same address would be refused again. `pictures_from` is that system for the newest picture
    handed on (`system_of`), so that `font_set: auto` reads it with that system's letters."""

    retry = 1.0  # seconds to wait after a question that failed

    def __init__(self, address: str = f"127.0.0.1:{PORT}", clock: Callable[[], float] = time.monotonic,
                 tell: Callable[[str], object] | None = None) -> None:
        self.address = address
        self._tell = tell
        self._frames = PushInput(clock, most_waiting=1)  # an engine slower than the share reads the newest picture (picture rate, D5)
        self._closed = threading.Event()
        self._from: str | None = None
        self._told_from: tuple[str | None] | None = None  # the system last told, once one has been
        self._timings: deque[dict[str, Any]] = deque()  # each picture the engine took in the last `KEPT` seconds, with its age's parts
        self._timings_lock = threading.Lock()

    @property
    def pictures_from(self) -> str | None:
        return self._from

    def open(self) -> None:
        self._closed.clear()
        self._frames.open()
        threading.Thread(target=self._follow, name="leafpeek-shared-input", daemon=True).start()

    def next(self, stopped: Stopped) -> Observation | None:
        return self._frames.next(stopped)

    def now(self) -> float:
        return self._frames.now()

    def close(self) -> None:
        self._closed.set()  # the thread ends after its question; nobody waits for it
        self._frames.close()  # and ends its wait for the engine (`wait_used`)

    def timings(self, seconds: float = KEPT) -> list[dict[str, Any]]:
        """The timings of the pictures the engine took in the last `seconds` (at most `KEPT`): each a dict of `TIMED`, None for a
        part not told, and "at", when it was taken."""
        since = time.monotonic() - seconds
        with self._timings_lock:
            return [dict(record) for record in self._timings if record["at"] >= since]

    def _keep(self, record: dict[str, Any]) -> None:
        with self._timings_lock:
            self._timings.append(record)
            while self._timings and self._timings[0]["at"] < record["at"] - KEPT:
                self._timings.popleft()

    def _say(self, line: Callable[[], str]) -> bool:
        """Tells the line `line` makes; whether it was told. Nothing in it may end the thread."""
        if self._tell is None:
            return False
        try:
            self._tell(line())
        except Exception:
            pass
        return True

    def _follow(self) -> None:
        share, number = None, 0
        told = None  # the reason last told, until the share answers again
        handed = None  # the PNG handed on last, to know a picture the page sends again (`again`)
        while not self._closed.is_set():
            asked = time.monotonic()
            try:
                found = latest(self.address, number)
            except Exception as error:  # the share is not running (yet, or any more), or answered something unexpected
                try:
                    line = why(error, self.address, WAIT + 2)
                except Exception:
                    line = None
                if self._closed.is_set():  # closing cut the question off, or it failed after closing: nothing to tell
                    break
                if isinstance(error, Answered) and error.status == REFUSED:  # the same address would be refused again
                    self._say(lambda: f"{line} It is not asked again until this program is started again.")
                    break
                if line is not None and line != told and self._say(lambda: line):
                    told = line
                self._closed.wait(self.retry)
                continue
            if found is None or self._closed.is_set():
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
            answered = time.monotonic()
            try:
                pixels = decode_png(png)  # first, so that a picture that cannot be read changes nothing
                if pixels is None:
                    raise ValueError("this is not a picture that can be read")
                system = system_of(about.get("browser"))
                self._from = system  # before the picture is handed on: it is read with its own system's letters
                # Sent again, and the very picture handed on last. A picture this reader skipped may lie between, so the
                # page's mark alone is not enough; when in doubt it counts as new. Whether the engine read the picture it
                # repeats is for PushInput to tell.
                queued = self._frames.submit_numbered(pixels, again=about.get("again") is True and png == handed)
                handed = png
                unpacked = time.monotonic()
            except Exception:  # not a picture that can be read; the next one may be. The thread must never end on its own
                self._closed.wait(self.retry)
                continue
            if self._told_from != (system,):
                browser = str(about.get("browser") or "not told")
                if self._say(lambda: f"The shared pictures come from a browser on {SYSTEMS[system]} ({browser})."):
                    self._told_from = (system,)
            if queued is not None:
                # The next question waits until the engine took this picture: a slower engine is sent no picture it would only
                # drop, and the share answers the page later, so the page makes fewer (the faster-share item, D4). `LOST` is
                # only a safety net; the input's `close` ends the wait.
                if self._frames.wait_used(queued, LOST):
                    waited = _number(about.get("waited_ms"))
                    self._keep({"at": time.monotonic(), "made_ms": _number(about.get("made_ms")),
                                "upload_ms": _number(about.get("upload_ms")), "held_ms": _number(about.get("held_ms")),
                                "trip_ms": None if waited is None else max(0.0, (answered - asked) * 1000 - waited),
                                "unpacking_ms": (unpacked - answered) * 1000, "waiting_ms": (time.monotonic() - unpacked) * 1000})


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
    told, arriving, counted, given, given_bytes = 0, False, time.monotonic(), 0, 0
    try:
        while not asked:
            time.sleep(1.0)
            now, seen = time.monotonic(), share.after(0, 0, take=False)
            fresh = seen is not None
            if fresh != arriving:
                print("Pictures are arriving." if fresh else "No pictures are arriving: the page was closed, or the game's window is not shared.", flush=True)
                arriving = fresh
            if arriving and now - counted >= 10:
                print(_ten_second_line(share.arrived - told, share.given - given, share.given_bytes - given_bytes, now - counted), flush=True)
                told, counted, given, given_bytes = share.arrived, now, share.given, share.given_bytes
    finally:
        share.stop()
        stops.ignore()
    return 0


COMMAND = ("browser-share", "share the game from your browser once, for LeafPeek's readers to come and go (docs/displays.md)", _arguments, _run)
