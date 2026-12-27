"""What an opened row of a table shows fits the part of the table in view, measured in a real browser: LeafPeek's page server gives out the built page, a stand-in for the
host shows one drawing of the Market Analyzer's page (tests/data/market-page.json, all made up), and a page of the test's own (tests/opened_row_page/) opens a row in it.

This needs a Chromium and fetches none: without one it is skipped. On Windows Edge is always there, so there it fails."""

from __future__ import annotations

import json
import queue
import threading
from pathlib import Path

import pytest
from test_overview_in_browser import LIMIT, browser_or_skip, chromium, plugin, view

from leafpeek.host import quiet_server, web_page

HERE = Path(__file__).parent
WIDTHS = (360, 700, 1280)
PADDING = 12  # of the opened row's cell, on each side
DRAWN = json.loads((HERE / "data" / "market-page.json").read_text(encoding="utf-8"))["equipment is opened"]


@pytest.fixture(scope="module")
def measured(tmp_path_factory):
    """What each width's frame measured, from one browser, which has ended before the first test looks at it."""
    program, told = browser_or_skip(), queue.SimpleQueue()
    given = {"/measure/measure.html": "text/html; charset=utf-8", "/measure/measure.js": "text/javascript; charset=utf-8"}
    shown = {**view(0, None, None), "plugins": [plugin("market_analyzer", "Market Analyzer", web_panel=DRAWN)]}

    class Handler(web_page.Handler):
        def do_GET(self):
            if self.path in given:
                self._answer(200, (HERE / "opened_row_page" / self.path.rsplit("/", 1)[1]).read_bytes(), given[self.path])
            elif self.path == "/measure/how":
                self._answer(200, json.dumps({"widths": WIDTHS, "route": "#/plugin/market_analyzer"}).encode(), "application/json")
            else:
                super().do_GET()

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")
            if self.path.startswith("/measure/"):
                told.put((self.path == "/measure/told", body))
            self._answer(204)

    class Host:
        def view(self):
            return shown

    with pytest.MonkeyPatch.context() as changes:
        changes.setattr(web_page, "CSP", web_page.CSP.replace("frame-ancestors 'none'", "frame-ancestors 'self'"))  # only so that the test's own page can hold it
        server = quiet_server.bound(0, Handler)
        server.host = Host()
        server.controls = None
        serving = threading.Thread(target=server.serve_forever)
        serving.start()
        browser = chromium.start(program, tmp_path_factory.mktemp("opened") / "profile", f"http://127.0.0.1:{server.server_port}/measure/measure.html")
        watching = threading.Thread(target=lambda: told.put((False, f"the browser ended with exit code {browser.wait()}")))
        watching.start()
        try:
            well, said = told.get(timeout=LIMIT)
        finally:
            browser.kill()
            watching.join()
            server.shutdown()
            serving.join()
            server.server_close()
    assert well, said
    return {frame["width"]: frame for frame in json.loads(said)}


def beside(ends):
    """The room left and right of every part, at both ends of the scroll, to the nearest pixel."""
    assert all(ends), "nothing is shown under the row"
    return {round(room) for parts in ends for part in parts for room in part}


@pytest.mark.parametrize("width", WIDTHS)
def test_what_an_opened_row_shows_is_in_view_at_both_ends_of_the_scroll(measured, width):
    found = measured[width]
    assert (found["whole"] > found["view"]) is (width < 1280)  # the table is wider than what is in view of it, or the test proves nothing
    assert beside(found["ends"]) == {PADDING}, found


@pytest.mark.parametrize("width", WIDTHS)
def test_a_table_in_a_place_as_wide_as_its_content_keeps_a_width_when_a_row_is_opened(measured, width):
    """As in a page of a developer's own. Without a width the row could not be clicked again."""
    found = measured[width]["alone"]
    assert found["shut"] > 0 and found["open"] >= min(found["shut"], 256), found
    assert beside(found["ends"]) == {PADDING}, found
