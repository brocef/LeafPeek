"""A player's files in the browser's own database (web/library/src/reader/store.ts), in a real browser that is killed in the middle of its saves: a save is whole, or it did not happen,
and what was confirmed is there afterwards. With one copy that holds unless the browser itself says that it found its database damaged and deleted it. Chromium did so after about one of twenty
such kills (2026-12-23). With the two copies that LeafPeek's reader has (pair.ts) it holds always, since the browser deletes one of them only.
Without Python in the browser, and without a picture.

This needs a Chromium and the built library, and makes or fetches neither: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

import contextlib
import json
import queue
import random
import sys
import threading
from pathlib import Path

import pytest
from test_reader_in_browser import chromium_or_skip
from test_reader_page_in_browser import played

HERE = Path(__file__).parent
READER = HERE.parent / "web" / "library" / "dist" / "reader"
sys.path.insert(0, str(HERE.parent / "tools"))

import reader_page  # noqa: E402
from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

KILLS = 100  # with two copies
LIMIT = 60  # seconds for one word of the browser
DELETED = b"corrupted (and deleted) database"  # what Chromium writes when it has done that
WHOLE = [[path, True, True] for path in ("a", "folder/b", "folder/c")]


@contextlib.contextmanager
def a_page_that_saves(folder, how, worker="store-worker.js"):
    """Gives a function that starts a browser with the page, always with the same profile, and the queue of what the page says. `how` is said in the worker's file."""
    program = chromium_or_skip()
    if not (READER / "pair.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    files = {"index.html": b'<!doctype html><script type="module" src="/start.js"></script>', "start.js": f'new Worker("/{worker}", {{ type: "module", name: "{how}" }});'.encode(),
             **{name: (HERE / "reader_page" / name).read_bytes() for name in (worker, "first-version.js")}, **{f"lib/{path.name}": path.read_bytes() for path in READER.glob("*.js")}}
    said, only = queue.SimpleQueue(), reader_page.handler(files)

    class WithAnswers(only):
        def do_POST(self):
            what = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            said.put((self.path, what))  # before the answer, so that nothing that was confirmed is missed
            self._answer(204, b"", {})

    server = quiet_server.bound(0, WithAnswers)  # one for all starts, since what is kept belongs to its port
    serving = threading.Thread(target=server.serve_forever)
    serving.start()

    @contextlib.contextmanager
    def started(log):
        with log.open("wb") as messages:
            browser = chromium.start(program, folder / "profile", f"http://127.0.0.1:{server.server_port}/", messages)
        try:
            yield browser
        finally:
            browser.kill()
            browser.wait(20)

    try:
        yield started, said
    finally:
        server.shutdown()
        serving.join()
        server.server_close()


def killed_again_and_again(folder, how, kills, check):
    """Kills a browser that saves without a pause, each time after a few saves and at any moment of one. `check` gets what each start found, the last save that was confirmed before it, and whether the browser
    says that it deleted a database, and gives the save that counts as confirmed from there on. The last one is given back."""
    chance, confirmed, most = random.Random(9), 0, 0
    with a_page_that_saves(folder, how) as (started, said):
        for start in range(kills + 1):
            log = folder / f"{start}.log"
            with started(log):
                while (word := said.get(timeout=LIMIT))[0] in ("/saved", "/moment"):  # still of the browser before
                    if word[0] == "/saved":
                        confirmed = max(confirmed, word[1])
                assert word[0] == "/left", word
                confirmed = check(start, word[1], confirmed, DELETED in log.read_bytes())
                saves = chance.randint(1, 12)
                while saves > 0 or where != "/moment":
                    where, what = said.get(timeout=LIMIT)
                    assert where in ("/saved", "/moment"), what
                    if where == "/saved":
                        confirmed, saves = max(confirmed, what), saves - 1
                most = max(most, confirmed)
    assert most > kills / 2  # it did save
    return most


def test_a_browser_killed_while_it_saves_holds_the_last_confirmed_save_whole_or_says_that_it_deleted_all(tmp_path):
    refusals = []

    def check(start, left, confirmed, deleted):
        if deleted:
            confirmed = 0
        if deleted or not start:  # nothing at all: a list without its files would be a fault of ours
            assert (left["number"], left["files"]) == (0, []), (start, left, deleted)
        else:
            assert left["number"] >= confirmed and left["files"] == WHOLE, (start, confirmed, left)
        if start == 0:
            refusals.append(left["refusals"])
        return confirmed

    killed_again_and_again(tmp_path, "one copy", 20, check)
    first = {"savedAt": 1, "files": [["a", "one"], ["b", "two"]]}
    assert refusals == [{"before": first, "why": "DataCloneError", "after": first, "later": {"savedAt": 3, "files": [["b", "two"], ["c", "three"]]},
                         "heldBefore": None, "found": 3, "lost": "deleted", "closed": "InvalidStateError", "none": None, "made": False}]


def test_with_two_copies_nothing_that_was_confirmed_is_lost_though_the_browser_deletes_one_of_them(tmp_path):
    lost = [0, 0]

    def check(start, left, confirmed, deleted):
        if not start:
            assert (left["number"], left["files"]) == (0, []), left
        else:
            assert left["number"] >= confirmed and left["files"] == WHOLE, (start, confirmed, left, deleted)
            for n, number in enumerate(left["copies"]):
                lost[n] += number is None
        return confirmed

    saves = killed_again_and_again(tmp_path, "two copies", KILLS, check)
    print(f"{KILLS} kills, {saves} saves. The browser deleted the first copy {lost[0]} times and the second one {lost[1]} times.")


def test_when_one_copy_s_files_are_damaged_the_other_one_is_taken_and_makes_it_good(tmp_path):
    """The damage is done by hand here, since a kill does it only once in about 70 times."""
    with a_page_that_saves(tmp_path, "two copies, 3 saves") as (started, said):
        for start, damaged in enumerate([None, "IndexedDB/*.leveldb", "WebStorage/*/IndexedDB/*.leveldb", "IndexedDB/*.leveldb"]):
            if damaged:
                logs = list((tmp_path / "profile" / "Default").glob(f"{damaged}/*.log"))
                assert logs, sorted(str(path.relative_to(tmp_path)) for path in (tmp_path / "profile").rglob("*.leveldb"))
                for path in logs:
                    data = bytearray(path.read_bytes())
                    data[len(data) // 2] ^= 0xFF
                    path.write_bytes(data)
            log = tmp_path / f"{start}.log"
            with started(log) as browser:
                where, left = said.get(timeout=LIMIT)
                assert where == "/left", left
                kept = [3 * start or None] * 2
                if damaged:
                    kept[damaged.startswith("Web")] = None
                assert (left["number"], left["files"], left["copies"]) == (3 * start, WHOLE if start else [], kept), log.read_text(encoding="utf-8", errors="replace")[-2000:]
                assert [said.get(timeout=LIMIT) for _ in range(3)] == [("/saved", 3 * start + n) for n in (1, 2, 3)]
                browser.terminate()  # and not killed, which could damage the other one too
                browser.wait(20)


def test_a_page_that_goes_on_saving_never_gets_stuck(tmp_path):
    """30 saves of 6 MB. When the bucket's object is not held (`held` in store.ts), the tenth save into it is never settled."""
    with a_page_that_saves(tmp_path, "two copies, 30 saves") as (started, said), started(tmp_path / "log"):
        assert said.get(timeout=LIMIT)[0] == "/left"
        assert [said.get(timeout=LIMIT) for _ in range(30)] == [("/saved", n) for n in range(1, 31)]


def test_what_the_first_version_kept_in_one_copy_is_taken_over_whole_and_also_what_a_tab_with_it_saves_later(tmp_path):
    program = chromium_or_skip()
    if not (READER / "pair.js").is_file():
        pytest.skip("the library is not built: npm ci, then npm run build")
    seen = played(program, {"index.html": b'<!doctype html><script type="module" src="/one-copy.js"></script>', **{name: (HERE / "reader_page" / name).read_bytes() for name in ("one-copy.js", "first-version.js")},
                            **{f"lib/{path.name}": path.read_bytes() for path in READER.glob("*.js")}}, tmp_path / "profile")
    old, new = ({"plugin-data/scans.sqlite3": rows, "settings/core.yaml": font} for rows, font in (("rows", "font: auto"), ("more rows", "font: mac")))
    assert seen["before"] == [{"count": None, "files": old}, None]
    assert seen["update"] == {"taken": {"count": None, "files": old}, "behind": True, "copies": [{"count": 1, "files": old}] * 2}
    assert seen["quiet"] == {"taken": {"count": 1, "files": old}, "behind": False, "copies": [{"count": 2, "files": old}] * 2}
    assert seen["back"] == {"taken": {"count": None, "files": new}, "behind": True, "copies": [{"count": 3, "files": new}] * 2}
    # Then a page of that version deletes what is kept: the first copy, and the page's mark.
    kept, empty = {"count": 3, "files": new}, {"count": None, "files": {}}
    taken = {"taken": 2, "copies": [empty, kept], "remembered": True}
    assert seen["deleted"] == {"left": [None, kept], "marked": taken, "unknown": taken, "gone": {"taken": None, "copies": [empty, empty], "remembered": False}}
    assert seen["damaged"] == {"taken": 0, "copies": [empty, {"count": 1, "files": {}}], "remembered": False}


@pytest.mark.parametrize("moment", ["before the second", "during the second", "before the first", "during the first"])
def test_a_browser_killed_in_the_very_first_save_after_the_update_loses_nothing_of_the_one_copy(tmp_path, moment):
    """The second copy is written first, so "before the first" is the moment between the two."""
    with a_page_that_saves(tmp_path, moment, "first-save-worker.js") as (started, said):
        with started(tmp_path / "log"):
            assert said.get(timeout=LIMIT) == ("/kill", moment.split()[-1])
        with started(tmp_path / "later.log"):
            where, left = said.get(timeout=LIMIT)
            while where == "/saved":  # the kill came a moment after its end
                where, left = said.get(timeout=LIMIT)
    assert where == "/left" and left["listed"] == ["a", "folder/b"], left
    assert left["files"] in ([1, 1], [2, 1]), left  # the old save whole, or the new one whole
    if moment == "before the second":
        assert left["files"] == [1, 1]
