"""Both ends of the connection between the overlay and a page, together: `leafpeek overlay --page` on a made-up canvas, and the library's own end
(web/library/src/overlay/) in a real browser without a window. Everything stays on 127.0.0.1. The numbers of the criteria are those of the spec of "The overlay
beside the web app on the same computer".

This needs a Chromium, the built library and the package `websockets`, and makes or fetches none of them: where one is missing, the test is skipped and says what to do.
A page on 127.0.0.1 is not asked whether it may reach this computer, so nothing here shows the browser's question."""

from __future__ import annotations

import json
import queue
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler
from pathlib import Path

import pytest

import leafpeek

pytest.importorskip("websockets", reason="the package websockets (the extras mac and windows of pyproject.toml) is not installed")

from leafpeek.host import quiet_server  # noqa: E402
from leafpeek.host.page_link import written  # noqa: E402
from leafpeek.overlay import Button  # noqa: E402
from test_host import flat  # noqa: E402
from test_overlay_command import MARK, view, words  # noqa: E402
from test_overlay_page import FINISH, again, command, folder, notice  # noqa: E402, F401 - `command` and `folder` are fixtures
from test_reader_in_browser import chromium_or_skip  # noqa: E402

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))

from browser_reading import chromium  # noqa: E402

BUILT = HERE.parent / "web" / "library" / "dist"
LIMIT = 60  # seconds, in which the browser starts; only a failing test takes that long


class Site:
    """The page's own server. `next()` gives what the page told, and `does(...)` has it do something."""

    def __init__(self):
        self._told, self._todo, self.port, self.view = queue.Queue(), queue.Queue(), 0, view()
        site = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path == "/":
                    self._answer("text/html; charset=utf-8", (HERE / "overlay_link" / "page.html").read_bytes())
                elif self.path == "/given.json":
                    self._answer("application/json", json.dumps({"port": site.port, "view": site.view}).encode())
                elif self.path == "/next":
                    what = site._todo.get()
                    if what == "":  # the end, for every page that waits
                        site._todo.put("")
                    self._answer("text/plain", what.encode())
                elif self.path.startswith("/library/") and (file := BUILT / self.path.removeprefix("/library/")).is_file():
                    self._answer("text/javascript; charset=utf-8", file.read_bytes())
                else:
                    self._answer("text/plain", b"", 404)

            def do_POST(self):
                site._told.put(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self._answer("text/plain", b"")

            def _answer(self, kind, body, status=200):
                self.send_response(status)
                for name, value in {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store"}.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        self._server = quiet_server.bound(0, Handler)
        self.address = f"http://127.0.0.1:{self._server.server_port}"
        self._serving = threading.Thread(target=self._server.serve_forever)
        self._serving.start()

    def next(self, what):
        """The next thing the page tells, which must be this."""
        told = self._told.get(timeout=LIMIT)
        assert told.pop("what") == what, told
        return told

    def told_until(self, what):
        """All that the page tells, up to this."""
        found = []
        while not found or found[-1]["what"] != what:
            found.append(self._told.get(timeout=LIMIT))
        return found

    def does(self, what):
        self._todo.put(what)

    def close(self):
        self._todo.put("")  # the page waits for what to do next
        self._server.shutdown()
        self._serving.join()
        self._server.server_close()


@pytest.fixture
def sites():
    """Makes the servers of a test, and closes them after its browsers."""
    if not (BUILT / "overlay" / "index.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    made = []

    def site():
        made.append(Site())
        return made[-1]

    yield site
    for one in made:
        one.close()


@pytest.fixture
def browser(sites, tmp_path):
    """Opens an address in a browser with a new profile of its own, and closes it after the test."""
    program, running = chromium_or_skip(), []

    def opens(address):
        running.append(chromium.start(program, tmp_path / f"profile-{len(running)}", address))

    yield opens
    for one in running:
        one.terminate()
    for one in running:
        assert one.wait(20) is not None


def test_a_page_joins_by_the_address_that_the_overlay_opened(command, folder, sites, browser):  # noqa: F811
    """Criterion 6, the whole way: the file that leads on, the code, the view, a click, the page loaded again, and the overlay's end.
    The browser says "prompt" here and asks nobody, so the page connects by itself after the reload only because it kept what the link said of that."""
    site, seen = sites(), {}
    site.view["plugins"][0]["panel"].append({"type": "row", "pieces": [{"button": "Reset", "id": "reset"}]})

    def opens(canvas):
        seen["first"] = notice(canvas.shown[1])
        site.port = command.link.port
        (kind, where), = command.opened
        assert kind == "web" and where.startswith("file:")
        browser(where)
        seen["code"] = site.next("joined")

    def until_drawn(canvas):
        return None if MARK in words(canvas.shown[1]) else again

    def clicks(canvas):
        next(s for s in flat(canvas.shown[1]) if isinstance(s, Button) and s.text == "Reset").press()
        assert site.next("host")["message"]["type"] == "text_size"  # the overlay says its own at the first view
        seen["click"] = site.next("host")["message"]

    def shares_nothing(canvas):
        site.does("nothing")

    def until_empty(canvas):
        return again if MARK in words(canvas.shown[1]) else seen.update(nothing=words(canvas.shown[1]))

    def loads_again(canvas):
        site.does("reload")
        seen["key"] = site.told_until("joined")[-1]

    assert command("--page", site.address, "--port", "0", steps=[opens, until_drawn, clicks, shares_nothing, until_empty, loads_again, until_drawn]) == 0
    code, key = written(command.code.secret), json.loads((folder / "overlay-page.json").read_text(encoding="utf-8"))[site.address]
    assert seen["first"] == FINISH and f"Share the game on {site.address.removeprefix('http://')} to start." in seen["nothing"]
    assert seen["code"]["address"] == f"{site.address}/#/overlay" and code not in json.dumps(seen["code"])
    assert seen["code"]["permission"] == "prompt" and seen["code"]["reached"]
    assert seen["code"]["kept"] == key and seen["code"]["overlay"] == leafpeek.__version__
    assert seen["click"] == {"type": "click", "plugin": "Tracker", "id": "reset"}
    assert seen["key"]["stage"] == "joined" and seen["key"]["reached"]
    # The overlay takes its text size back as it goes, the page does so once more, and then says that it is gone.
    *hosts, apart = site.told_until("apart")
    assert [told["message"] for told in hosts][-2:] == [{"type": "text_size", "size": None}] * 2 and apart["why"] == "lost"
    log = (folder / "logs" / "overlay.log").read_text(encoding="utf-8")
    assert code not in log and key not in log and not re.search("refused|failed", log)


def test_another_site_in_the_same_browser_gets_nothing(command, folder, sites, browser):  # noqa: F811
    """The browser itself names the page in `Origin`. This one even has the right code, and loses nothing of it: the overlay's own page can still use it."""
    site, other, seen = sites(), sites(), {}

    def tries(canvas):
        site.port = other.port = command.link.port
        address = command.code.address(other.address)
        browser(address)
        seen["other"] = other.next("apart")
        browser(command.code.address(site.address))
        seen["own"] = site.next("joined")

    assert command("--page", site.address, "--port", "0", steps=[tries]) == 0
    assert seen["other"]["kept"] is None and seen["other"]["overlay"] is None and seen["other"]["address"] == f"{other.address}/#/overlay"
    assert seen["other"]["why"] in ("unanswered", "none") and not seen["other"]["reached"]
    assert list(json.loads((folder / "overlay-page.json").read_text(encoding="utf-8"))) == [site.address]
