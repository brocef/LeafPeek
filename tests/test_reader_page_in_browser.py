"""LeafPeek's reader in a web page, whole: the small page (web/local-app/reader/), given out as tools/reader_page.py does it, in a browser without a window.
A canvas with a made picture stands in for the game's window, so nothing of a screen is taken.

This needs a Chromium, the reader's downloads and the built page, and makes or fetches none of them: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

import json
import queue
import re
import sys
import threading
from pathlib import Path

import pytest
from chrome_like import SENDERS
from parts_pictures import WITH_A_PLAYER_SHOP, scene
from test_reader_in_browser import chromium_or_skip, files_or_skip, png

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))

import reader_page  # noqa: E402
from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

LIMIT = 120  # seconds, in which the browser starts and loads Python


def played(program, files, profile):
    """What the script on the page told, given out with these files. A browser that ends, and a script that failed, are told at once."""
    told, only = queue.SimpleQueue(), reader_page.handler(files)

    class WithAnswers(only):
        def do_POST(self):
            said = self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")
            self._answer(204, b"", {})
            told.put((self.path == "/told", said))

    server = quiet_server.bound(0, WithAnswers)
    serving = threading.Thread(target=server.serve_forever)
    serving.start()
    try:
        browser = chromium.start(program, profile, f"http://127.0.0.1:{server.server_port}/")
        watching = threading.Thread(target=lambda: told.put((False, f"the browser ended with exit code {browser.wait()}")))
        watching.start()
        try:
            well, said = told.get(timeout=LIMIT)
        finally:
            browser.terminate()
            browser.wait(20)
            watching.join()
    finally:
        server.shutdown()
        serving.join()
        server.server_close()
    assert well, said
    return json.loads(said)


def test_the_small_page_reads_a_canvas_and_shows_what_it_read(tmp_path):
    """The parent's criterion 29: the level, a plugin's page, the end of a share, and another reader."""
    (version, reader), program = files_or_skip(), chromium_or_skip()
    if not (reader_page.PAGE / "index.html").is_file():
        pytest.skip("the small page is not built: npm run build:reader-page")
    files = reader_page.everything(reader_page.PAGE, version, reader)
    picture = SENDERS["mac"](scene(WITH_A_PLAYER_SHOP, exp="244,913[75.53%]").repeat(2, 0).repeat(2, 1))
    page = files["index.html"].decode("utf-8")
    assert "</body>" in page
    files |= {"index.html": page.replace("</body>", '<script type="module" src="/try.js"></script></body>').encode(), "picture.png": png(picture),
              "try.js": (HERE / "reader_page/try.js").read_bytes()}
    seen = played(program, files, tmp_path / "profile")
    assert re.search(r"41", seen["overview"]) and seen["troubles"] == []
    # Only what a plugin that is on needs is read (work item 2026-12-24-leafpeek-reads-only-what-a-running-plugin-…, criterion 11)
    left_out = "not read, since no plugin that is on needs it"
    assert len(seen["needed"]) == 7 and left_out not in seen["needed"].values()
    assert {panel for panel, said in seen["unneeded"].items() if said == left_out} == {"Gain messages", "Inventory", "NPC shop"}
    assert "Blue Moon" in seen["debuggerPage"] and "Kerning City" in seen["debuggerPage"]
    assert re.match(r"\d\.\d pictures a second · \d+ ms for the last · 2560 × 1440", seen["numbers"])
    assert seen["links"] == {"the list": ["packages.json", reader["packages.json"].decode()], "the texts of their licences": ["licences.txt", reader["licences.txt"].decode()]}
    assert seen["after"] == "Ready." and seen["shares"] == 2
    assert seen["share"] == {"surface": "window"}  # "The game's place", criterion 1: from the share kit through the worker into Python, and back in the view


def test_the_reader_s_worker_reaches_nothing_but_what_lies_beside_it(tmp_path):
    """The parent's criterion 26, for the reader. The browser's policy is that of the file that a worker was loaded from, so another worker beside the reader's shows it."""
    program = chromium_or_skip()
    other = quiet_server.bound(0, reader_page.handler({"open": b"open"}))
    answering = threading.Thread(target=other.serve_forever)
    answering.start()
    try:
        ways = ["/index.html", "/reader.json", "/reader/2-0/worker.js", "/reader/1-0/../2-0/worker.js", f"http://127.0.0.1:{other.server_port}/open", "https://example.invalid/", f"ws://127.0.0.1:{other.server_port}/open"]
        files = {"index.html": b'<!doctype html><script type="module" src="/doors-page.js"></script>', "doors-page.js": (HERE / "reader_page/doors-page.js").read_bytes(), "reader.json": b"{}",
                 "doors.json": json.dumps({"worker": "/reader/1-0/doors.js", "beside": "/reader/1-0/packages.json", "ways": ways}).encode(),
                 "reader/1-0/doors.js": (HERE / "reader_page/doors.js").read_bytes(), "reader/1-0/packages.json": b"[]", "reader/2-0/worker.js": b"// another version"}
        found = played(program, files, tmp_path / "profile")
    finally:
        other.shutdown()
        answering.join()
        other.server_close()
    assert found.pop("beside") == "open"
    assert set(found) == {*ways, "script"} and "open" not in found.values(), found
