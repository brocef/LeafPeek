"""A player's files in the browser's own database (web/library/src/reader/store.ts), in a real browser that is killed in the middle of its saves: a save is whole, or it did not happen,
and what was confirmed is there afterwards, unless the browser itself says that it found its database damaged and deleted it. Chromium did so after about one of twenty such kills (2026-12-23).
Without Python in the browser, and without a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

import json
import queue
import random
import sys
import threading
from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip

HERE = Path(__file__).parent
STORE = HERE.parent / "web" / "library" / "dist" / "reader" / "store.js"
sys.path.insert(0, str(HERE.parent / "tools"))

import reader_page  # noqa: E402
from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

KILLS = 20
LIMIT = 60  # seconds for one word of the browser


def test_a_browser_killed_while_it_saves_holds_the_last_confirmed_save_whole_or_says_that_it_deleted_all(tmp_path):
    program = chromium_or_skip()
    if not STORE.is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    files = {"index.html": b'<!doctype html><script type="module" src="/start.js"></script>', "start.js": b'new Worker("/store-worker.js", { type: "module" });',
             "store-worker.js": (HERE / "reader_page/store-worker.js").read_bytes(), "lib/store.js": STORE.read_bytes()}
    said, only = queue.SimpleQueue(), reader_page.handler(files)

    class WithAnswers(only):
        def do_POST(self):
            what = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            said.put((self.path, what))  # before the answer, so that nothing that was confirmed is missed
            self._answer(204, b"", {})

    server = quiet_server.bound(0, WithAnswers)  # one for all starts, since what is kept belongs to its port
    serving = threading.Thread(target=server.serve_forever)
    serving.start()
    chance, confirmed, most, whole = random.Random(9), 0, 0, [[path, True, True] for path in ("a", "folder/b", "folder/c")]
    try:
        for start in range(KILLS + 1):
            log = tmp_path / f"{start}.log"
            with log.open("wb") as messages:
                browser = chromium.start(program, tmp_path / "profile", f"http://127.0.0.1:{server.server_port}/", messages)
            try:
                while (word := said.get(timeout=LIMIT))[0] == "/saved":  # still of the browser before
                    confirmed = max(confirmed, word[1])
                assert word[0] == "/left", word
                left = word[1]
                deleted = b"corrupted (and deleted) database" in log.read_bytes()
                if deleted:
                    confirmed = 0
                if deleted or not start:  # nothing at all: a list without its files would be a fault of ours
                    assert (left["number"], left["files"]) == (0, []), (start, left, deleted)
                else:
                    assert left["number"] >= confirmed and left["files"] == whole, (start, confirmed, left)
                if start == 0:
                    refusals = left["refusals"]
                for _ in range(chance.randint(1, 12)):
                    where, what = said.get(timeout=LIMIT)
                    assert where == "/saved", what
                    confirmed = max(confirmed, what)
                most = max(most, confirmed)
            finally:
                browser.kill()
                browser.wait(20)
    finally:
        server.shutdown()
        serving.join()
        server.server_close()
    assert most > KILLS / 2  # it did save
    first = {"savedAt": 1, "files": [["a", "one"], ["b", "two"]]}
    assert refusals == {"before": first, "why": "DataCloneError", "after": first, "later": {"savedAt": 3, "files": [["b", "two"], ["c", "three"]]},
                        "heldBefore": None, "found": 3, "lost": "deleted", "closed": "InvalidStateError", "none": None, "made": False}
