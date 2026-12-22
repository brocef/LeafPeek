"""Checks the browser share's page in a separate Chrome, on a made video (the 2026-12-18 work item on the browser share's
picture rate, criteria 1 to 4 and build instruction 3; the 2026-12-21 faster-share item, criteria 10 to 15 and M2).

It starts LeafPeek's own share (`browser_share.Share`) on a free port of its own, never 8770 or 8772, and a separate Chrome with
`--headless=new` and an empty profile in a temporary folder, at low priority. The page is the real `browser_share.html` with a small
script put in front of it. That script answers the page's `getDisplayMedia` with a made video, 2560 × 1440, drawn 25 times a second
from a worker, so that no screen is ever captured. It also takes this program's orders (press the button, hide the page behind
another tab, show it again, end the sharing as the browser would) from a second small server, also on a free port.

For each picture no reader took (criterion 12) it prints a record, lines that begin with "record:", to tell whether the share,
the page or the check's own reader stalled (`record`).

A simulated reader takes each picture through `browser_share.latest`, as `SharedInput` does, and asks again `--reader-ms` after
each (150 by default): that wait stands in for the engine's reading. Each case also prints the processor time, in seconds a second,
of the processes whose command line holds this check's own profile folder (its Chrome; M2), and of no other process.

It prints what it measured and whether each check passed, and exits 1 if one failed. It was first tried on Windows, with Chrome 159;
on a Mac it looks for Chrome in its usual place. It stops only the Chrome it started, and writes nothing outside its temporary
folder. Do not run it while anything else is being measured on this computer.

    .venv/bin/python tools/check_share_page.py [--chrome PATH] [--reader-ms 150]
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from leafpeek.tools import browser_share

CHROMES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
)

# Put in front of the page's own script. The made video, and the orders this program gives.
MADE = r"""<script>
(() => {
  const painter = `let ctx, canvas, n = 0, paused = false;
    onmessage = e => {
      if (e.data === "pause") { paused = true; return; }
      if (e.data === "resume") { paused = false; return; }
      if (e.data === "resize") { canvas.width = 1920; canvas.height = 1080; return; }
      canvas = e.data; ctx = canvas.getContext("2d"); setInterval(() => {
      if (paused) return;
      const g = ctx.createLinearGradient(0, 0, 2560, 1440); g.addColorStop(0, "#203040"); g.addColorStop(1, "#80a0c0");
      ctx.fillStyle = g; ctx.fillRect(0, 0, 2560, 1440);
      ctx.fillStyle = "#fff"; ctx.font = "40px sans-serif";
      for (let row = 0; row < 30; row++) ctx.fillText("A made picture, line " + row + ", " + n, 40, 60 + row * 46);
      ctx.fillRect((n++ * 37) % 2400, 700, 80, 80); }, 40); };`;
  let stream = null, painting = null;
  navigator.mediaDevices.getDisplayMedia = async () => {
    const canvas = document.createElement("canvas");
    canvas.width = 2560; canvas.height = 1440;
    stream = canvas.captureStream(25);
    const off = canvas.transferControlToOffscreen();
    painting = new Worker(URL.createObjectURL(new Blob([painter], {type: "text/javascript"})));
    painting.postMessage(off, [off]);
    await new Promise(r => setTimeout(r, 300));
    return stream;
  };
  if (ORDERS.no_processor) window.MediaStreamTrackProcessor = undefined;
  let other = null;
  const status = () => document.getElementById("status");
  const orders = {
    share: () => document.getElementById("share").click(),
    stop: () => document.getElementById("stop").click(),
    hide: () => { other = window.open("about:blank", "_blank"); },
    show: () => { if (other) other.close(); other = null; },
    end: () => { const track = stream.getVideoTracks()[0]; track.stop(); track.dispatchEvent(new Event("ended")); },
    pause: () => painting.postMessage("pause"),
    resume: () => painting.postMessage("resume"),
    resize: () => painting.postMessage("resize"),
    state: () => null,
    most2: () => { location.href = "/?most=2"; },
  };
  (async () => {
    while (true) {
      let order;
      try { order = await (await fetch(ORDERS.address + "/order")).text(); } catch (error) { await new Promise(r => setTimeout(r, 500)); continue; }
      if (order === "") continue;
      if (order === "reload") { location.href = "/"; return; }
      if (order === "most2") { orders.most2(); return; }
      try { orders[order](); } catch (error) { console.log(error); }
      await new Promise(r => setTimeout(r, 200));
      const s = status();
      await fetch(ORDERS.address + "/done", {method: "POST", body: JSON.stringify({
        order, visible: document.visibilityState, status: s ? s.textContent : "", sent: s ? s.dataset.sent : null,
        failed: s ? s.dataset.failed : null})});
    }
  })();
})();
</script>
"""


class Orders:
    """The second server: the page asks it for its next order and tells it what the order left."""

    def __init__(self) -> None:
        self.waiting: queue.Queue[str] = queue.Queue()
        self.done: queue.Queue[dict] = queue.Queue()
        orders = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_) -> None:
                pass

            def _answer(self, body: bytes) -> None:
                self.send_response(200)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                try:
                    order = orders.waiting.get(timeout=5)
                except queue.Empty:
                    order = ""
                self._answer(order.encode())

            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                orders.done.put(json.loads(body))
                self._answer(b"")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def give(self, order: str, seconds: float = 20) -> dict:
        while not self.done.empty():
            self.done.get_nowait()
        self.waiting.put(order)
        if order in ("reload", "most2"):
            return {}
        return self.done.get(timeout=seconds)


class Watched:
    """LeafPeek's share, with each picture's arrival and how many sends were under way at once. With `holds` False it stands in for
    a share from before the faster-share item: each POST is answered at once, without `X-Holds` (criterion 14)."""

    def __init__(self, port: int = 0, holds: bool = True) -> None:
        self.share = browser_share.Share(port=port)
        self.arrivals: list[tuple[float, int, dict]] = []  # when, the picture's number, what the page told
        self.most_at_once = 0
        self._at_once = 0
        self._changed = threading.Condition()
        put, watched = self.share.put, self

        def watched_put(png: bytes, told: dict) -> int:
            size = (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big"))  # the PNG's own width and height
            number = put(png, told)
            with watched._changed:
                watched.arrivals.append((time.monotonic(), number, {**told, "size": size}))
                watched._changed.notify_all()
            return number

        self.share.put = watched_put
        # The record, for each picture no reader took (criterion 12): when each POST's hold ended and why, and each question of a
        # reader that takes, as the share saw it: when it came, when it was answered, after which number, and what it was given.
        self.holds: list[tuple[int, float, float, str]] = []  # the picture's number, hold begun, POST answered, why
        # Came, answered (None while it still waits), after, the number given (0 for none). Kept when it comes, so that a
        # question still waiting when the record is printed shows too (implement round 3).
        self.questions: list[list] = []
        # Implement round 3: where a reader's question was on its way in. Each connection the share's server accepted, and each GET
        # its handler began to answer once it had read it: when, and the port the connection came from (the reader's own port).
        self.accepted: list[tuple[float, int]] = []
        self.gets: list[tuple[float, int]] = []
        after, share = self.share.after, self.share

        def watched_after(number: int, wait: float, take: bool = True):
            question = [time.monotonic(), None, number, 0]
            if take:
                with watched._changed:
                    watched.questions.append(question)
            found = after(number, wait, take=take)
            with watched._changed:
                question[1], question[3] = time.monotonic(), found[0] if found else 0
            return found

        self.share.after = watched_after
        server = self.share.server
        get_request = server.get_request

        def watched_get_request():
            connection, address = get_request()
            with watched._changed:
                watched.accepted.append((time.monotonic(), address[1]))
            return connection, address

        server.get_request = watched_get_request  # the serving thread looks it up on the server at each connection
        handler = server.RequestHandlerClass
        get, post, answer = handler.do_GET, handler.do_POST, handler._answer

        def watched_get(request) -> None:
            with watched._changed:
                watched.gets.append((time.monotonic(), request.client_address[1]))
            get(request)

        handler.do_GET = watched_get

        def watched_post(request) -> None:
            with watched._changed:
                watched._at_once += 1
                watched.most_at_once = max(watched.most_at_once, watched._at_once)
            try:
                post(request)
            finally:
                with watched._changed:
                    watched._at_once -= 1
                    watched._changed.notify_all()

        handler.do_POST = watched_post
        held = self.share.held
        if not holds:
            def held(number: int) -> None:
                pass

            handler._answer = lambda request, status, body=b"", kind="text/plain", **headers: answer(
                request, status, body, kind, **{k: v for k, v in headers.items() if k != "X_Holds"})

        def watched_held(number: int) -> None:
            begun = time.monotonic()
            held(number)
            ended = time.monotonic()
            with share._changed:  # an end that is none of the three is a fault in the share's hold, and is told as one
                why = ("at once (no hold)" if not holds else "taken" if share.taken >= number else
                       "the share stopping" if share._stopping else f"untaken after {browser_share.UNTAKEN:g} s"
                       if ended - begun >= browser_share.UNTAKEN - 0.01 else "early: neither taken nor timed out")
            with watched._changed:
                watched.holds.append((number, begun, time.monotonic(), why))

        self.share.held = watched_held
        self.port = self.share.server.server_port
        self.address = f"127.0.0.1:{self.port}"
        self.share.start()

    def since(self, start: float) -> list[tuple[float, int, dict]]:
        with self._changed:
            return [a for a in self.arrivals if a[0] >= start]

    def wait_for(self, more: int, seconds: float = 30) -> bool:
        """Waits until `more` pictures have arrived after now; whether they did within `seconds` (a limit only to fail)."""
        with self._changed:
            goal = len(self.arrivals) + more
            return self._changed.wait_for(lambda: len(self.arrivals) >= goal, seconds)

    def wait_idle(self, seconds: float = 10) -> bool:
        """Waits until no send is under way."""
        with self._changed:
            return self._changed.wait_for(lambda: self._at_once == 0, seconds)

    def stop(self) -> None:
        self.share.stop()


_TRACED = threading.local()  # the dict the reader's thread fills for its question under way (`Traced`)


class Traced(browser_share.Connection):
    """The connection `browser_share.latest` makes, which also says, to the check's reader thread only, when it was made and from
    which port of this computer (implement round 3), and when its first try was given up and a new one made (implement round 4,
    "cut_off"). Other threads, and what the connection does, are as before: it connects through the product's own two tries. Put
    in place of `browser_share.Connection` while the check runs (`run`): `latest` looks that name up at each question."""

    def connect(self) -> None:
        out = getattr(_TRACED, "out", None)
        try:
            super().connect()
        finally:
            if out is not None and self.cut_off is not None:
                out["cut_off"] = self.cut_off
        if out is not None:
            out["connected"], out["port"] = time.monotonic(), self.sock.getsockname()[1]


class Reader:
    """A reader that takes each picture, as `SharedInput` does, and asks again `ms` after it got one. It follows the share when it
    is started again on the same address. `off` parks it, once its question under way is answered."""

    def __init__(self, ms: float) -> None:
        self.ms = ms
        self.address: str | None = None
        self.taken: list[tuple[float, str | None, int, dict]] = []  # when, the share's id, the picture's number, what `latest` told
        # Each question, for the record: sent, answered (or failed), after which number, the number given (0 for none, -1 failed),
        # and how its connection went: when it was made and from which port ("connected", "port"), and the error that ended it
        # ("error"), each only when known (`Traced`).
        self.asks: list[tuple[float, float, int, int, dict]] = []
        self._on, self._parked, self._ended = threading.Event(), threading.Event(), threading.Event()
        self._changed = threading.Condition()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def on(self, address: str, ms: float | None = None) -> None:
        self.address, self.ms = address, self.ms if ms is None else ms
        self._parked.clear()
        self._on.set()

    def off(self, seconds: float = 10) -> bool:
        """Parks the reader; whether it parked within `seconds`. Its question under way may still take one picture first."""
        self._on.clear()
        return self._parked.wait(seconds)

    def end(self) -> None:
        self._ended.set()
        self._on.set()
        self._thread.join(10)

    def wait_for(self, more: int, seconds: float = 30) -> bool:
        with self._changed:
            goal = len(self.taken) + more
            return self._changed.wait_for(lambda: len(self.taken) >= goal, seconds)

    def numbers_since(self, start: float, share_id: str) -> set[int]:
        with self._changed:
            return {number for at, run, number, _ in self.taken if at >= start and run == share_id}

    def since(self, start: float) -> list[tuple[float, str | None, int, dict]]:
        with self._changed:
            return [t for t in self.taken if t[0] >= start]

    def _run(self) -> None:
        share, number = None, 0
        while not self._ended.is_set():
            if not self._on.is_set():
                self._parked.set()
                self._on.wait()
                continue
            sent, trace = time.monotonic(), {}
            _TRACED.out = trace
            try:
                run, arrived, _, about = browser_share.latest(self.address, number)
            except OSError as error:  # the share is being started again: ask again soon
                trace["error"] = f"{type(error).__name__}: {error}"
                with self._changed:
                    self.asks.append((sent, time.monotonic(), number, -1, trace))
                self._ended.wait(0.5)
                continue
            finally:
                _TRACED.out = None
            with self._changed:
                self.asks.append((sent, time.monotonic(), number, arrived, trace))
            if run != share or (arrived and arrived < number):
                share, number = run, 0
            if not arrived:
                continue
            number = arrived
            with self._changed:
                self.taken.append((time.monotonic(), run, arrived, about))
                self._changed.notify_all()
            self._ended.wait(self.ms / 1000)  # the engine's reading, simulated: the workload, not a wait for an event


def _processor_seconds(profile: Path) -> float | None:
    """The processor time so far, in seconds, of every process whose command line holds `profile` (this check's own Chrome); None
    when it cannot be told. Processes that ended meanwhile are not counted."""
    needle = str(profile)
    try:
        if os.name == "nt":
            quoted = needle.replace("'", "''")
            script = ("$t = 0; Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -and "
                      f"$_.CommandLine.Contains('{quoted}') }} | ForEach-Object {{ $t += [double]$_.UserModeTime + [double]$_.KernelModeTime }}; $t")
            out = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True, timeout=60).stdout
            return float(out.strip()) / 10_000_000  # hundreds of nanoseconds
        out = subprocess.run(["ps", "-A", "-o", "time=,command="], capture_output=True, text=True, timeout=60).stdout
        total = 0.0
        for line in out.splitlines():
            line = line.strip()
            if needle not in line:
                continue
            clock = line.split(None, 1)[0]
            days, _, clock = clock.rpartition("-")
            seconds = 0.0
            for part in clock.split(":"):
                seconds = seconds * 60 + float(part)
            total += seconds + (int(days) * 86400 if days else 0)
        return total
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def measure(watched: Watched, seconds: float, profile: Path, reader: Reader | None = None) -> dict:
    """What arrived at the share during `seconds` (the measuring window: the workload, not a wait for an event), the processor time
    of this check's Chrome a second, and with `reader`, the pictures it took a second and the pictures that arrived and were not
    taken (criterion 12, counted by picture once the reader has asked again after the window)."""
    before, start = _processor_seconds(profile), time.monotonic()
    threading.Event().wait(seconds)
    end, after = time.monotonic(), _processor_seconds(profile)
    seen = [a for a in watched.since(start) if a[0] < end]
    changed = [about for _, _, about in seen if not about.get("again")]
    png = [int(about["png_ms"]) for about in changed if "png_ms" in about]
    got = {"pictures_a_second": round(len(seen) / seconds, 2), "changed": len(changed),
           "png_ms_median": statistics.median(png) if png else None, "png_ms_most": max(png) if png else None,
           "again": len(seen) - len(changed), "sizes": sorted({about["size"] for _, _, about in seen}),
           "worker": sorted({about.get("worker") for _, _, about in seen}, key=str),
           "visible": sorted({about.get("visible") for _, _, about in seen}, key=str),
           "processor_a_second": None if before is None or after is None else round((after - before) / (end - start), 2)}
    if reader is not None:
        reader.wait_for(1, 10)  # a picture that arrived at the window's end is taken by the reader's next question
        taken = reader.numbers_since(start, watched.share.id)
        took = [t for t in reader.since(start) if t[0] < end]
        got["taken_a_second"] = round(len(took) / seconds, 2)
        untaken = [(at, number, about) for at, number, about in seen if number not in taken]
        got["untaken_a_second"] = round(len(untaken) / seconds, 2)
        for line in record(watched, reader, untaken, start):
            print(line, flush=True)
        # Implement round 4: questions whose first try to connect was given up and a new connection made. They lose no picture,
        # so they would not show in the record above; each is told here, as the reader saw it.
        with reader._changed:
            again = [ask for ask in reader.asks if "cut_off" in ask[4] and start <= ask[0] < end]
        got["connects_tried_again"] = len(again)
        for sent, got_at, after, given, trace in again[:SHOWN]:
            print(f"record: reader: asked after {after} at {(sent - start) * 1000:+.0f}, first try to connect given up "
                  f"{(trace['cut_off'] - start) * 1000:+.0f}, then "
                  + (f"connected {(trace['connected'] - start) * 1000:+.0f} from port {trace['port']}" if "port" in trace
                     else f"not connected ({trace.get('error', 'no error told')})")
                  + f", answered {(got_at - start) * 1000:+.0f} with {'a failure' if given < 0 else given or 'nothing'}", flush=True)
        held = [int(about["made_ms"]) + int(about["upload_ms"]) + int(about["held_ms"]) for _, _, _, about in took
                if all(name in about for name in ("made_ms", "upload_ms", "held_ms"))]
        got["made_upload_held_ms_median"] = statistics.median(held) if held else None
    return got


SHOWN = 5  # untaken pictures recorded in full in one case


def record(watched: Watched, reader: Reader, untaken: list[tuple[float, int, dict]], start: float) -> list[str]:
    """The record of each picture no reader took (criterion 12), in ms from the measuring window's start: when it arrived and what the
    page told of it, when and why the share answered its POST, and every question that overlaps one second before its arrival to
    one and a half after, as the share saw it ("share") and as the reader saw it ("reader").

    How to read it. A POST answered "untaken after 1 s" means no taking question reached the share in that second. Then:
    - the reader's ask sent well over `--reader-ms` after its last answer: the check's own reader thread was late;
    - the reader's ask sent in time but the share's "came" much later, or never: the question was late reaching the share (the
      check's own process: its connection or the share's server thread, which run in this same program). The reader's line then
      says where it stopped (implement round 3): "its connection was not made" (the system did not connect it), "the share
      accepted it never by now" (connected, but the share's serving thread never took it), or accepted but "read its GET" late or
      never (the thread that answers it). Since implement round 4 a connection not made within half a second is given up and a
      new one made (`browser_share.Connection`); the line then also says when its first try was given up, and each such question
      is also recorded after the case's untaken pictures, even when it lost none;
    - the share's question came in time but was answered with an older number or late while the picture was there: the share.
    A POST answered "early: neither taken nor timed out" is a fault in the share's hold. A page that stalls makes fewer pictures,
    but loses none, so it shows as a lower rate, not here."""
    def ms(at: float) -> str:
        return f"{(at - start) * 1000:+.0f}"

    def way_in(sent: float, got: float, trace: dict) -> str:
        """How a reader's question got in (implement round 3): its connection made, and the share's server accepting it and
        reading its GET, matched by the reader's port, from the question's start on."""
        port = trace.get("port")
        again = ("" if "cut_off" not in trace else
                 f"; its first try to connect was given up {ms(trace['cut_off'])} and a new one made")
        if port is None:
            return f"{again}; its connection was not made ({trace.get('error', 'no error told')})"
        took = next((at for at, p in accepted if p == port and at >= sent - 0.05), None)
        read = next((at for at, p in gets if p == port and at >= sent - 0.05), None)
        line = (f"{again}; connected {ms(trace['connected'])} from port {port}, the share accepted it "
                f"{'never by now' if took is None else ms(took)}, read its GET {'never by now' if read is None else ms(read)}")
        if "error" in trace:  # whether the share's serving thread took other connections meanwhile, such as the page's
            others = sum(1 for at, p in accepted if p != port and sent <= at <= got)
            line += f" ({trace['error']}; meanwhile the share accepted {others} other connections)"
        return line

    lines = []
    with watched._changed:
        holds, arrivals = list(watched.holds), list(watched.arrivals)
        questions = [tuple(question) for question in watched.questions]
        accepted, gets = list(watched.accepted), list(watched.gets)
    with reader._changed:
        asks = list(reader.asks)
    for at, number, about in untaken[:SHOWN]:
        told = {k: about[k] for k in ("made_ms", "upload_ms", "send_ms", "png_ms", "again") if k in about}
        answered = [f"{ms(end)} ({why}, held {(end - begun) * 1000:.0f})" for n, begun, end, why in holds if n == number]
        following = next((a for a in arrivals if a[1] == number + 1), None)
        then = ("" if following is None else f"; the next arrived {ms(following[0])}, telling this POST took "
                f"{following[2].get('send_ms', '?')} ms at the page")
        lines.append(f"record: untaken picture {number}: arrived {ms(at)}, page told {told}; its POST answered "
                     f"{', '.join(answered) or 'not yet'}{then}")
        low, high = at - 1.0, at + 1.5
        for came, gone, after, given in questions:
            if (gone is None or gone >= low) and came <= high:
                lines.append(f"record:   share: question after {after} came {ms(came)}, "
                             + ("not answered yet" if gone is None else f"answered {ms(gone)} with {given or 'nothing'}"))
        for sent, got, after, given, trace in asks:
            if got >= low and sent <= high:
                lines.append(f"record:   reader: asked after {after} at {ms(sent)}, answered {ms(got)} with "
                             f"{'a failure' if given < 0 else given or 'nothing'}{way_in(sent, got, trace)}")
    if len(untaken) > SHOWN:
        lines.append(f"record: and {len(untaken) - SHOWN} more untaken pictures in this case, not shown")
    return lines


class Check:
    def __init__(self) -> None:
        self.failed = 0

    def __call__(self, what: str, passed: bool, measured: object = "") -> None:
        self.failed += not passed
        print(f"{'pass' if passed else 'FAIL'}  {what}  {measured}", flush=True)


REAL_PAGE = browser_share.PAGE
CEILING = "const MOST_PER_SECOND = 4;"


def page_with(orders: Orders, most: int | None = None, no_processor: bool = False, failing: bool = False,
              failing_once: bool = False, text: str | None = None) -> bytes:
    """The page with the check's script in front, from the real page or `text` (the page from main, criterion 14)."""
    page = REAL_PAGE.read_text(encoding="utf-8") if text is None else text
    if most is not None:
        assert CEILING in page
        page = page.replace(CEILING, f"const MOST_PER_SECOND = {most};")
    if failing:  # the worker fails after it took the stream
        assert "reader = m.readable.getReader();" in page
        page = page.replace("reader = m.readable.getReader();", 'reader = m.readable.getReader(); throw new Error("made to fail");')
    if failing_once:  # the third picture cannot be encoded
        made = 'const png = await canvas.convertToBlob({type: "image/png"});'
        assert made in page
        page = page.replace(made, 'self.made = (self.made || 0) + 1; if (self.made === 3) throw new Error("made to fail once"); ' + made)
    settings = json.dumps({"address": orders.address, "no_processor": no_processor})
    made = MADE.replace("ORDERS", "SETTINGS").replace("<script>\n", f"<script>\nconst SETTINGS = {settings};\n", 1)
    return page.replace("<script>\n", made + "<script>\n", 1).encode("utf-8")


def main_page() -> str | None:
    """The page from the main branch, before the faster-share item; None when Git cannot give it."""
    try:
        done = subprocess.run(["git", "show", "main:leafpeek/tools/browser_share.html"], capture_output=True, text=True,
                              encoding="utf-8", cwd=Path(__file__).resolve().parent.parent, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 and "<script>" in done.stdout else None


def start_chrome(chrome: str, profile: Path, url: str) -> subprocess.Popen:
    arguments = [chrome, "--headless=new", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check",
                 "--disable-extensions", "--disable-popup-blocking", url]
    if os.name == "nt":
        return subprocess.Popen(arguments, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS | subprocess.CREATE_NEW_PROCESS_GROUP,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return subprocess.Popen(["nice", "-n", "10", *arguments], start_new_session=True,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def stop_chrome(started: subprocess.Popen) -> None:
    """Stops the Chrome this program started, and the programs it started, and no other."""
    if started.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(started.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(started.pid, signal.SIGTERM)
    try:
        started.wait(10)
    except subprocess.TimeoutExpired:
        started.kill()


def expected(reader_ms: float) -> tuple[float, float]:
    """The pictures a second criteria 10 and 11 expect with a reader that waits `reader_ms` after each picture."""
    return {150: (3.6, 4.05), 400: (2.2, 2.6)}.get(int(reader_ms), (0.0, 4.05))


def run(chrome: str, reader_ms: float) -> int:
    check = Check()
    plain = browser_share.Connection
    browser_share.Connection = Traced  # the reader's questions tell how their connections went (implement rounds 3 and 4)
    orders = Orders()
    folder = Path(tempfile.mkdtemp(prefix="leafpeek-share-page-"))
    profile = folder / "profile"
    page = folder / "browser_share.html"
    browser_share.PAGE = page  # the share reads its page at each request
    page.write_bytes(page_with(orders))
    watched = Watched()
    reader = Reader(reader_ms)
    started = start_chrome(chrome, profile, f"http://127.0.0.1:{watched.port}/")
    low, high = expected(reader_ms)
    most_held = 300 if int(reader_ms) == 150 else 550 if int(reader_ms) == 400 else None

    def shared(settle: int = 6) -> None:
        """Shares, and waits for the first pictures: the pace has settled once a few have come."""
        orders.give("share")
        if not watched.wait_for(settle, 30):
            print("No pictures came within 30 seconds of sharing.", flush=True)

    def opened(made: bytes | None = None, order: str = "reload") -> None:
        if made is not None:
            page.write_bytes(made)
        orders.give(order)
        orders.give("state", 60)

    def with_reader(what: str, accepted: Callable[[dict], bool], seconds: float = 8) -> dict:
        """Criterion 12 in each case with a reader: arrivals exceed takes by at most 0.1 a second, and never two sends at once."""
        watched.most_at_once = 0
        got = measure(watched, seconds, profile, reader)
        check(what, accepted(got), got)
        check(f"{what}: every picture taken (criterion 12), never two sends at once",
              got["untaken_a_second"] <= 0.1 and watched.most_at_once == 1, f"most at once: {watched.most_at_once}")
        return got

    try:
        print(f"The share on port {watched.port}, the orders on {orders.address}; the reader asks again {reader_ms:g} ms after each picture.",
              flush=True)
        orders.give("state", 60)
        reader.on(watched.address)
        shared()
        for state in ("in front", "hidden", "shown again"):  # criteria 10 and 11 (the reader's pace), 12 and 13
            if state == "hidden":
                orders.give("hide")
            elif state == "shown again":
                orders.give("show")
            watched.wait_for(3)
            got = with_reader(f"worker, {state}: {low} to {high} pictures a second, PNG under 300 ms, from the worker",
                              lambda got: low <= got["pictures_a_second"] <= high and (got["png_ms_median"] or 999) < 300
                              and got["worker"] == [True])
            if most_held is not None:
                check(f"worker, {state}: made, uploaded and held, median under {most_held} ms (criterion 13)",
                      (got["made_upload_held_ms_median"] or 9999) < most_held, got["made_upload_held_ms_median"])

        reader.off()  # criterion 11: nobody reads
        watched.wait_for(2)
        got = measure(watched, 10, profile)
        check("no reader, the window changing: 0.8 to 1.2 pictures a second", 0.8 <= got["pictures_a_second"] <= 1.2, got)
        orders.give("pause")
        watched.wait_for(2)
        got = measure(watched, 10, profile)
        check("no reader, the window still: 0.8 to 1.2 pictures a second, all sent again",
              0.8 <= got["pictures_a_second"] <= 1.2 and got["changed"] == 0, got)
        reader.on(watched.address)
        watched.wait_for(3)
        got = measure(watched, 5, profile, reader)
        check("nothing changes, with a reader: the last picture is sent again about once a second",
              got["changed"] == 0 and 3 <= got["again"] <= 6, got)
        orders.give("resume")

        port = watched.port
        watched.stop()
        orders.give("state")
        down = orders.give("state")
        threading.Event().wait(3)  # the window in which the tries are counted: the workload, not a wait for an event
        later = orders.give("state")
        tries = int(later["failed"] or 0) - int(down["failed"] or 0)
        check("share started again: the page says it is not answering, and tries at the pace, not in a loop",
              "not answering" in later["status"] and tries <= 10, f"{tries} tries in 3 s; {later['status']!r}")
        watched = Watched(port)
        reader.on(watched.address)
        watched.wait_for(3)
        got = measure(watched, 4, profile, reader)
        check("share started again: pictures come again, on the same stream", got["pictures_a_second"] >= 1.5, got)

        orders.give("stop")
        watched.wait_idle()
        got = measure(watched, 3, profile)
        stopped = orders.give("state")
        check("Stop: no picture after it, and the page says so",
              got["pictures_a_second"] == 0 and stopped["status"].startswith("Sharing stopped"), f"{got}, {stopped['status']!r}")

        shared()
        got = measure(watched, 4, profile, reader)
        # The reader took at least one picture of the new sharing (implement round 3): a question that waits across the new
        # sharing is answered by its pictures.
        check("sharing again on the same page", got["pictures_a_second"] >= 1.5 and got["worker"] == [True]
              and got["taken_a_second"] > 0, got)

        orders.give("resize")
        watched.wait_for(3)
        got = measure(watched, 4, profile, reader)
        check("the window changes its size: pictures of the new size, at the pace",
              got["sizes"] == [(1920, 1080)] and got["pictures_a_second"] >= 1.5, got)

        orders.give("end")
        watched.wait_idle()
        got = measure(watched, 3, profile)
        ended = orders.give("state")
        check("the browser ends the sharing: no picture after it, and the page says so",
              got["pictures_a_second"] == 0 and ended["status"].startswith("The browser stopped sharing"), f"{got}, {ended['status']!r}")

        opened(order="most2")  # criterion 11: ?most=2 lowers the ceiling
        shared()
        with_reader("?most=2, with the reader: at most 2.05 pictures a second", lambda got: got["pictures_a_second"] <= 2.05)
        orders.give("stop")

        opened(page_with(orders, most=10))  # criterion 10: the reader, not the ceiling, sets the pace
        shared()
        with_reader("MOST_PER_SECOND 10: 4.5 or more pictures a second" if int(reader_ms) == 150 else
                    f"MOST_PER_SECOND 10: {low} to {high} pictures a second, the reader's pace",
                    lambda got: got["pictures_a_second"] >= 4.5 if int(reader_ms) == 150 else low <= got["pictures_a_second"] <= high)
        orders.give("stop")

        reader.off()  # criterion 14: a share that answers at once, without X-Holds
        watched.stop()
        watched = Watched(port, holds=False)
        reader.on(watched.address)
        opened(page_with(orders))
        shared()
        with_reader("a share from before (no X-Holds), with the reader: at most 2.05 pictures a second",
                    lambda got: got["pictures_a_second"] <= 2.05)
        orders.give("stop")
        reader.off()
        watched.stop()
        watched = Watched(port)
        reader.on(watched.address)

        old = main_page()  # criterion 14: the page from main, served by this share
        if old is None:
            check("the page from main: git show main:leafpeek/tools/browser_share.html gave it", False)
        else:
            opened(page_with(orders, text=old))
            shared()
            with_reader("the page from main, with the reader: at most 2.05 pictures a second", lambda got: got["pictures_a_second"] <= 2.05)
            reader.off()
            watched.wait_for(2)
            got = measure(watched, 8, profile)
            check("the page from main, no reader: it keeps sending", got["pictures_a_second"] >= 0.5, got)
            reader.on(watched.address)
            orders.give("stop")

        # Criterion 15: without MediaStreamTrackProcessor, the page's own loop follows the same answers.
        opened(page_with(orders, no_processor=True))
        reader.off()
        shared(3)
        got = measure(watched, 10, profile)
        check("without MediaStreamTrackProcessor, no reader, the window changing: 0.8 to 1.2 pictures a second, from the page",
              0.8 <= got["pictures_a_second"] <= 1.2 and got["worker"] == [False], got)
        orders.give("pause")
        watched.wait_for(2)
        got = measure(watched, 10, profile)
        check("without MediaStreamTrackProcessor, no reader, the window still: 0.8 to 1.2 pictures a second",
              0.8 <= got["pictures_a_second"] <= 1.2, got)
        orders.give("resume")
        orders.give("stop")
        opened(order="most2")
        reader.on(watched.address)
        shared()
        with_reader("without MediaStreamTrackProcessor, ?most=2, with the reader: at most 2.05 pictures a second",
                    lambda got: got["pictures_a_second"] <= 2.05 and got["worker"] == [False])
        orders.give("stop")

        opened(page_with(orders, failing_once=True))
        orders.give("share")
        told = None
        for _ in range(20):
            state = orders.give("state")
            if "could not be made" in state["status"]:
                told = state["status"]
                break
        watched.wait_for(3)
        got = measure(watched, 4, profile, reader)
        check("one picture cannot be made: it is told, and pictures go on", told is not None and got["pictures_a_second"] >= 1.5,
              f"{got}, {told!r}")
        orders.give("stop")

        opened(page_with(orders, failing=True))
        orders.give("share")
        watched.wait_idle()
        got = measure(watched, 3, profile)
        failed = orders.give("state")
        check("the worker fails after taking the stream: the page says sharing ended, and nothing is sent",
              got["pictures_a_second"] == 0 and failed["status"].startswith("Sharing ended"), f"{got}, {failed['status']!r}")
    finally:
        reader.end()
        browser_share.Connection = plain
        stop_chrome(started)
        watched.stop()
        orders.server.shutdown()
        shutil.rmtree(folder, ignore_errors=True)
    print("All checks passed." if not check.failed else f"{check.failed} checks failed.")
    return 1 if check.failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--chrome", help="the Chrome to start (default: the usual place on Windows or a Mac)")
    parser.add_argument("--reader-ms", type=float, default=150,
                        help="how long the simulated reader takes over each picture before it asks again, in ms (default 150)")
    args = parser.parse_args()
    chrome = args.chrome or next((c for c in CHROMES if Path(c).exists()), None)
    if chrome is None:
        print("No Chrome found: give --chrome.", file=sys.stderr)
        return 1
    return run(chrome, args.reader_ms)


if __name__ == "__main__":
    sys.exit(main())
