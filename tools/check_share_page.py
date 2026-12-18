"""Checks the browser share's page in a separate Chrome, on a made video (the 2026-12-18 work item on the browser share's
picture rate, criteria 1 to 4 and build instruction 3).

It starts LeafPeek's own share (`browser_share.Share`) on a free port of its own, never 8770 or 8772, and a separate Chrome with
`--headless=new` and an empty profile in a temporary folder, at low priority. The page is the real `browser_share.html` with a small
script put in front of it. That script answers the page's `getDisplayMedia` with a made video, 2560 × 1440, drawn 25 times a second
from a worker, so that no screen is ever captured. It also takes this program's orders (press the button, hide the page behind
another tab, show it again, end the sharing as the browser would) from a second small server, also on a free port.

It prints what it measured and whether each check passed, and exits 1 if one failed. It has been tried on Windows only, with
Chrome 159; on a Mac it looks for Chrome in its usual place, untried. It stops only the Chrome it started, and
writes nothing outside its temporary folder. Do not run it while anything else is being measured on this computer.

    .venv/bin/python tools/check_share_page.py [--chrome PATH]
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
  };
  (async () => {
    while (true) {
      let order;
      try { order = await (await fetch(ORDERS.address + "/order")).text(); } catch (error) { await new Promise(r => setTimeout(r, 500)); continue; }
      if (order === "") continue;
      if (order === "reload") { location.reload(); return; }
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
        if order == "reload":
            return {}
        return self.done.get(timeout=seconds)


class Watched:
    """LeafPeek's share, with each picture's arrival and how many sends were under way at once."""

    def __init__(self, port: int = 0) -> None:
        self.share = browser_share.Share(port=port)
        self.arrivals: list[tuple[float, dict]] = []
        self.most_at_once = 0
        self.slow = 0.0  # seconds each send is held before it is answered
        self._at_once = 0
        self._lock = threading.Lock()
        put, watched = self.share.put, self

        def watched_put(png: bytes, told: dict) -> int:
            size = (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big"))  # the PNG's own width and height
            with watched._lock:
                watched.arrivals.append((time.monotonic(), {**told, "size": size}))
            return put(png, told)

        self.share.put = watched_put
        handler = self.share.server.RequestHandlerClass
        post = handler.do_POST

        def watched_post(request) -> None:
            with watched._lock:
                watched._at_once += 1
                watched.most_at_once = max(watched.most_at_once, watched._at_once)
            try:
                if watched.slow:
                    time.sleep(watched.slow)
                post(request)
            finally:
                with watched._lock:
                    watched._at_once -= 1

        handler.do_POST = watched_post
        self.port = self.share.server.server_port
        self.share.start()

    def since(self, start: float) -> list[tuple[float, dict]]:
        with self._lock:
            return [a for a in self.arrivals if a[0] >= start]

    def stop(self) -> None:
        self.share.stop()


def measure(watched: Watched, seconds: float) -> dict:
    start = time.monotonic()
    time.sleep(seconds)
    seen = watched.since(start)
    changed = [about for _, about in seen if not about.get("again")]
    png = [int(about["png_ms"]) for about in changed if "png_ms" in about]
    return {"pictures_a_second": round(len(seen) / seconds, 2), "changed": len(changed),
            "png_ms_median": statistics.median(png) if png else None, "png_ms_most": max(png) if png else None,
            "again": len(seen) - len(changed), "sizes": sorted({about["size"] for _, about in seen}),
            "worker": sorted({about.get("worker") for _, about in seen}, key=str),
            "visible": sorted({about.get("visible") for _, about in seen}, key=str)}


class Check:
    def __init__(self) -> None:
        self.failed = 0

    def __call__(self, what: str, passed: bool, measured: object = "") -> None:
        self.failed += not passed
        print(f"{'pass' if passed else 'FAIL'}  {what}  {measured}", flush=True)


REAL_PAGE = browser_share.PAGE


def page_with(orders: Orders, pace: int | None = None, no_processor: bool = False, failing: bool = False,
              failing_once: bool = False) -> bytes:
    page = REAL_PAGE.read_text(encoding="utf-8")
    if pace is not None:
        assert "const PACE_MS = 500;" in page
        page = page.replace("const PACE_MS = 500;", f"const PACE_MS = {pace};")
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


def run(chrome: str) -> int:
    check = Check()
    orders = Orders()
    folder = Path(tempfile.mkdtemp(prefix="leafpeek-share-page-"))
    page = folder / "browser_share.html"
    browser_share.PAGE = page  # the share reads its page at each request
    page.write_bytes(page_with(orders))
    watched = Watched()
    started = start_chrome(chrome, folder / "profile", f"http://127.0.0.1:{watched.port}/")
    try:
        print(f"The share on port {watched.port}, the orders on {orders.address}.", flush=True)
        orders.give("state", 60)
        orders.give("share")
        time.sleep(3)
        for state in ("in front", "hidden", "shown again"):
            if state == "hidden":
                orders.give("hide")
            elif state == "shown again":
                orders.give("show")
            time.sleep(1)
            got = measure(watched, 8)
            check(f"worker, {state}: 1.8 or more pictures a second, PNG under 300 ms, from the worker",
                  got["pictures_a_second"] >= 1.8 and (got["png_ms_median"] or 999) < 300 and got["worker"] == [True], got)
        check("worker: never two sends at once", watched.most_at_once == 1, f"most at once: {watched.most_at_once}")

        watched.slow = 0.9
        got = measure(watched, 8)
        watched.slow = 0.0
        check("worker, slow sends: one at a time, fewer pictures", watched.most_at_once == 1 and got["pictures_a_second"] < 1.5,
              f"{got}, most at once: {watched.most_at_once}")
        time.sleep(1)

        port = watched.port
        watched.stop()
        time.sleep(1)
        down = orders.give("state")
        time.sleep(3)
        later = orders.give("state")
        tries = int(later["failed"] or 0) - int(down["failed"] or 0)
        check("share started again: the page says it is not answering, and tries at the pace, not in a loop",
              "not answering" in later["status"] and tries <= 10, f"{tries} tries in 3 s; {later['status']!r}")
        watched = Watched(port)
        time.sleep(3)
        got = measure(watched, 4)
        check("share started again: pictures come again, on the same stream", got["pictures_a_second"] >= 1.5, got)

        orders.give("stop")
        time.sleep(1.5)
        got = measure(watched, 3)
        stopped = orders.give("state")
        check("Stop: no picture after it, and the page says so",
              got["pictures_a_second"] == 0 and stopped["status"].startswith("Sharing stopped"), f"{got}, {stopped['status']!r}")

        orders.give("share")
        time.sleep(3)
        got = measure(watched, 4)
        check("sharing again on the same page", got["pictures_a_second"] >= 1.5 and got["worker"] == [True], got)

        orders.give("pause")
        time.sleep(1.5)
        got = measure(watched, 5)
        check("nothing changes: the last picture is sent again about once a second",
              got["changed"] == 0 and 3 <= got["again"] <= 6, got)
        orders.give("resume")
        orders.give("resize")
        time.sleep(1.5)
        got = measure(watched, 4)
        check("the window changes its size: pictures of the new size, at the pace",
              got["sizes"] == [(1920, 1080)] and got["pictures_a_second"] >= 1.5, got)

        orders.give("end")
        time.sleep(1.5)
        got = measure(watched, 3)
        ended = orders.give("state")
        check("the browser ends the sharing: no picture after it, and the page says so",
              got["pictures_a_second"] == 0 and ended["status"].startswith("The browser stopped sharing"), f"{got}, {ended['status']!r}")

        for what, made, expect in (
                ("PACE_MS 1000: about one picture a second", page_with(orders, pace=1000), (0.7, 1.3, True)),
                ("without MediaStreamTrackProcessor: the page's own loop, about two a second",
                 page_with(orders, no_processor=True), (1.0, 2.6, False))):
            page.write_bytes(made)
            orders.give("reload")
            orders.give("state", 60)
            orders.give("share")
            time.sleep(3)
            got = measure(watched, 8)
            low, high, worker = expect
            check(what, low <= got["pictures_a_second"] <= high and got["worker"] == [worker], got)
            orders.give("stop")

        page.write_bytes(page_with(orders, failing_once=True))
        orders.give("reload")
        orders.give("state", 60)
        orders.give("share")
        time.sleep(1)
        told = None
        for _ in range(20):
            state = orders.give("state")
            if "could not be made" in state["status"]:
                told = state["status"]
                break
        time.sleep(2)
        got = measure(watched, 4)
        check("one picture cannot be made: it is told, and pictures go on", told is not None and got["pictures_a_second"] >= 1.5,
              f"{got}, {told!r}")
        orders.give("stop")

        page.write_bytes(page_with(orders, failing=True))
        orders.give("reload")
        orders.give("state", 60)
        orders.give("share")
        time.sleep(2)
        got = measure(watched, 3)
        failed = orders.give("state")
        check("the worker fails after taking the stream: the page says sharing ended, and nothing is sent",
              got["pictures_a_second"] == 0 and failed["status"].startswith("Sharing ended"), f"{got}, {failed['status']!r}")
    finally:
        stop_chrome(started)
        watched.stop()
        orders.server.shutdown()
        shutil.rmtree(folder, ignore_errors=True)
    print("All checks passed." if not check.failed else f"{check.failed} checks failed.")
    return 1 if check.failed else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--chrome", help="the Chrome to start (default: the usual place on Windows or a Mac)")
    args = parser.parse_args()
    chrome = args.chrome or next((c for c in CHROMES if Path(c).exists()), None)
    if chrome is None:
        print("No Chrome found: give --chrome.", file=sys.stderr)
        return 1
    return run(chrome)


if __name__ == "__main__":
    sys.exit(main())
