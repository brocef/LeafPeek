"""The page of `leafpeek browser-share` in a real browser, with a made picture in place of the game's window: after a quick stop and start only the new share sends.

This needs a Chromium and fetches none: without one it is skipped. On Windows Edge is always there, so there it fails."""

from __future__ import annotations

import json
import queue
import select
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))

from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402
from leafpeek.tools import browser_share  # noqa: E402

LIMIT = 30  # seconds for one picture; the first waits for the browser to start
# Each share is a canvas that changes all the time. Its number stands where the browser says what kind of share it is, which the page sends with each picture.
SCRIPT = """<script>
let shares = 0;
navigator.mediaDevices.getDisplayMedia = async () => {
  const canvas = document.createElement("canvas"), pen = canvas.getContext("2d");
  let n = 0;
  setInterval(() => { pen.fillStyle = `rgb(${n++ % 256},0,0)`; pen.fillRect(0, 0, 300, 150); }, 50);
  const stream = canvas.captureStream(), number = String(++shares);
  stream.getVideoTracks()[0].getSettings = () => ({displaySurface: number});
  return stream;
};
addEventListener("load", async () => {
  for (let press; (press = await (await fetch("/press")).text()); ) for (const one of press.split(" ")) document.getElementById(one).click();
});
</script>"""
WAYS = {"from a worker": "", "from the page": "<script>window.Worker = undefined;</script>",
        "from the page, through a video": "<script>window.MediaStreamTrackProcessor = undefined;</script>"}


class SharePage:
    """The page in a browser. `press` presses its buttons; `picture` gives the next picture: the number of its share, and of which shares a picture was still under way."""

    def __init__(self, folder, way, held):
        """`held`: how many of the first pictures get no answer until the page gives them up."""
        program = chromium_or_skip()
        self._presses, self._pictures, self._open, self._lock = queue.SimpleQueue(), queue.SimpleQueue(), {}, threading.Lock()
        page = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/press":
                    self._answer(200, page._presses.get().encode())
                else:
                    its_page = browser_share.PAGE.read_text(encoding="utf-8") if self.path == "/" else ""
                    self._answer(200, its_page.replace("<script>", WAYS[way] + SCRIPT + "<script>", 1).encode(), "text/html; charset=utf-8")

            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                nonlocal held
                with page._lock:
                    beside = [share for connection, share in page._open.items() if not given_up(connection, 1)]  # a moment, for its end to come here
                    share = page._open[self.connection] = json.loads(self.headers["X-About"])["surface"]
                    held, waits = held - 1, held > 0
                page._pictures.put((share, beside))
                if waits:
                    given_up(self.connection, LIMIT)
                with page._lock:
                    del page._open[self.connection]
                self._answer(204)

            def _answer(self, status, body=b"", kind="text/plain"):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        self._server = quiet_server.bound(0, Handler)
        self._serving = threading.Thread(target=self._server.serve_forever)
        self._serving.start()
        try:
            self._browser = chromium.start(program, folder / "profile", f"http://127.0.0.1:{self._server.server_port}/")
        except BaseException:
            self._end_server()
            raise

    def press(self, *buttons):
        self._presses.put(" ".join(buttons))

    def picture(self):
        return self._pictures.get(timeout=LIMIT)

    def close(self):
        self.press()
        self._browser.kill()
        self._browser.wait()
        self._end_server()

    def _end_server(self):
        self._server.shutdown()
        self._serving.join()
        self._server.server_close()


def given_up(connection, seconds):
    """Whether the browser has closed this connection, or does so within these seconds."""
    return bool(select.select([connection], [], [], seconds)[0])


def chromium_or_skip():
    if (found := chromium.program()) is None:
        (pytest.fail if sys.platform == "win32" else pytest.skip)("there is no Chromium, Chrome or Edge on this computer. LEAFPEEK_CHROMIUM can name one.")
    return found


@pytest.fixture
def opened(tmp_path):
    pages = []

    def open_page(way, held):
        pages.append(SharePage(tmp_path, way, held))
        return pages[0]

    yield open_page
    for page in pages:
        page.close()


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("held", [0, 1], ids=["between two pictures", "while a picture waits for its answer"])
def test_after_a_quick_stop_and_start_only_the_new_share_sends_and_goes_on(opened, way, held):
    page = opened(way, held)
    page.press("share")
    assert page.picture() == ("1", [])
    page.press("stop", "share")
    sent = [page.picture() for _ in range(15)]
    old = sum(share == "1" for share, _ in sent)  # those that came before the page was told to stop
    assert old < 10 and sent[old:] == [("2", [])] * (15 - old)


def test_a_window_chosen_twice_is_shared_once(opened):
    """The button can be pressed again while the browser's chooser is still open."""
    page = opened("from a worker", 0)
    page.press("share", "share")
    assert [page.picture() for _ in range(5)] == [("1", [])] * 5
