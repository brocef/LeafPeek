"""The overlay in Rust and a page in the browser, together: what tests/test_overlay_page_in_browser.py asks of the overlay in Python, asked of `leafpeek overlay --page` in Rust. Its canvas is
made up and played line by line (`played_by_lines` in rust/leafpeek/tests/overlay.rs), so no window opens. The browser, the page and the library's end are the real ones.

This needs a Chromium, the built library and cargo, and fetches none of them: where one is missing, the test is skipped and says what to do."""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import socket
import subprocess
import threading
from pathlib import Path

import pytest

pytest.importorskip("websockets", reason="the package websockets (the extras mac and windows of pyproject.toml) is not installed")

from test_overlay_command import MARK  # noqa: E402
from test_overlay_page import FINISH  # noqa: E402
from test_overlay_page_in_browser import browser, sites  # noqa: E402, F401 - fixtures

RUST = Path(__file__).resolve().parents[1] / "rust"
LIMIT = 60  # seconds for one word of the overlay; only a failing test takes that long
VERSION = re.search(r'^version = "([^"]+)"', (RUST / "Cargo.toml").read_text(encoding="utf-8"), re.MULTILINE)[1]


@pytest.fixture(scope="module")
def program():
    """The test program that holds the made-up canvas, built once."""
    cargo = shutil.which("cargo") or str(Path.home() / ".cargo" / "bin" / "cargo")
    if not Path(cargo).is_file():
        pytest.skip("there is no cargo on this computer, which builds the overlay in Rust (CONTRIBUTING.md)")
    said = subprocess.run([cargo, "test", "--locked", "--quiet", "-p", "leafpeek", "--test", "overlay", "--no-run", "--message-format=json"], cwd=RUST, stdout=subprocess.PIPE, check=True, encoding="utf-8")
    made = [json.loads(line) for line in said.stdout.splitlines() if line.startswith("{")]
    return next(one["executable"] for one in made if one.get("target", {}).get("name") == "overlay" and one.get("executable"))


class Overlay:
    """The overlay for this page's address."""

    def __init__(self, program, folder, page):
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            self.port = free.getsockname()[1]
        folder.mkdir()
        self.folder, self.all, self._said = folder, [], {what: queue.SimpleQueue() for what in ("drawn", "opens", "says")}
        self._program = subprocess.Popen([program, "--ignored", "--exact", "played_by_lines", "--nocapture"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                                         env={**os.environ, "LEAFPEEK_PLAYED_FOLDER": str(folder), "LEAFPEEK_PLAYED_PAGE": page, "LEAFPEEK_PLAYED_PORT": str(self.port)})
        self._reading = threading.Thread(target=self._read)
        self._reading.start()

    def _read(self):
        for line in self._program.stdout:
            self.all.append(line)
            if "|" in line:  # the first one stands behind the test's name
                what, _, more = line.split("|", 1)[1].partition(" ")
                self._said[what].put(json.loads(more))
        for said in self._said.values():
            said.put(None)  # the end

    def until(self, wanted, fits=lambda told: True):
        """The next thing of this kind that fits. What of the kind comes before it is passed over."""
        while (told := self._said[wanted].get(timeout=LIMIT)) is not None:
            if fits(told):
                return told
        pytest.fail(f"the overlay ended: {''.join(self.all)}")

    def does(self, line):
        self._program.stdin.write(f"{line}\n")
        self._program.stdin.flush()

    def ends(self):
        self.does("stop")
        assert self._program.wait(LIMIT) == 0, "".join(self.all)

    def close(self):
        self._program.kill()
        self._program.wait()
        self._reading.join()
        self._program.stdin.close()
        self._program.stdout.close()


@pytest.fixture
def overlay(program, tmp_path):
    running = []

    def starts(page):
        running.append(Overlay(program, tmp_path / "leafpeek", page))
        return running[-1]

    yield starts
    for one in running:
        one.close()


def test_a_page_joins_by_the_address_that_the_overlay_opened(overlay, sites, browser):  # noqa: F811
    """Criterion 6, the whole way: the file that leads on, the code, the view, a click, the page loaded again, and the overlay's end."""
    site = sites()
    site.view["plugins"][0]["panel"].append({"type": "row", "pieces": [{"button": "Reset", "id": "reset"}]})
    ours = overlay(site.address)
    site.port = ours.port
    opened, address = ours.until("opens"), ours.until("says", lambda text: "#/overlay/" in text)
    assert opened.startswith("file:")
    code = re.search(r"#/overlay/(\S+)", address)[1]
    ours.until("drawn", lambda words: FINISH in words)
    browser(opened)
    joined = site.next("joined")
    ours.until("drawn", lambda words: MARK in words)
    ours.does("press Reset")
    assert site.next("host")["message"]["type"] == "text_size"  # the overlay says its own at the first view
    assert site.next("host")["message"] == {"type": "click", "plugin": "Tracker", "id": "reset"}
    site.does("nothing")
    without = ours.until("drawn", lambda words: MARK not in words)
    assert f"Share the game on {site.address.removeprefix('http://')} to start." in without
    site.does("reload")
    again = site.told_until("joined")[-1]
    ours.until("drawn", lambda words: MARK in words)
    ours.ends()
    key = json.loads((ours.folder / "overlay-page.json").read_text(encoding="utf-8"))[site.address]
    assert joined["address"] == f"{site.address}/#/overlay" and code not in json.dumps(joined)
    assert joined["permission"] == "prompt" and joined["reached"] and joined["kept"] == key and joined["overlay"] == VERSION
    assert again["stage"] == "joined" and again["reached"]
    # The overlay takes its text size back as it goes, the page does so once more, and then says that it is gone.
    *hosts, apart = site.told_until("apart")
    assert [told["message"] for told in hosts][-2:] == [{"type": "text_size", "size": None}] * 2 and apart["why"] == "lost"
    log = (ours.folder / "logs" / "overlay.log").read_text(encoding="utf-8")
    assert code not in log and key not in log and not re.search("refused|failed", log)


def test_another_site_in_the_same_browser_gets_nothing(overlay, sites, browser):  # noqa: F811
    """The browser itself names the page in `Origin`. This one even has the right code, and loses nothing of it: the overlay's own page can still use it."""
    site, other = sites(), sites()
    ours = overlay(site.address)
    site.port = other.port = ours.port
    address = re.search(r"\S+/#/overlay/\S+", ours.until("says", lambda text: "#/overlay/" in text))[0]
    browser(address.replace(site.address, other.address))
    refused = other.next("apart")
    browser(address)
    site.next("joined")
    ours.ends()
    assert refused["kept"] is None and refused["overlay"] is None and refused["address"] == f"{other.address}/#/overlay"
    assert refused["why"] in ("unanswered", "none") and not refused["reached"]
    assert list(json.loads((ours.folder / "overlay-page.json").read_text(encoding="utf-8"))) == [site.address]
