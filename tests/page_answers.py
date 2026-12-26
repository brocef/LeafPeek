"""Waits for what a page in a real browser tells its test, and says how far things had come when no answer comes: which visit it was, the last step that the page told and when,
whether the browser still ran, and the end of what the browser itself wrote. A browser that ends, and an error in the page that nobody catches, fail the test at once.

    with given_out(files) as page:
        with page.visit(program, profile):
            where, what = page.get(timeout=60)

The page answers with a POST of JSON to any address; "/failed" is for an error that it caught itself. A page that has `<script src="/tells.js"></script>` before its own script
can call `step("what it does next")`, and its uncaught errors are heard (tests/reader_page/tells.js)."""

from __future__ import annotations

import contextlib
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "tools"))

import reader_page  # noqa: E402
from browser_reading import chromium  # noqa: E402
from leafpeek.host import quiet_server  # noqa: E402

TELLS = (HERE / "reader_page" / "tells.js").read_text(encoding="utf-8")
BEFORE = 10  # steps that are named besides the last one
END = 2000  # characters of what the browser wrote


class Page:
    """What `given_out` gives. The visits come one after the other."""

    def __init__(self, files, server, said, steps):
        self.address = f"http://127.0.0.1:{server.server_port}/"
        self._files, self._said, self._steps = files, said, steps
        self._visit, self._browser, self._ended, self._log, self._began = 0, None, None, None, 0.0

    @contextlib.contextmanager
    def visit(self, program, profile, log=None, gently=False):
        """A browser with the page, which is killed at the end, or `gently` asked to end. What it writes goes into `log`, or else into browser-<number of the visit>.log beside the profile."""
        self._visit = number = self._visit + 1
        self._files["tells.js"] = f"const VISIT = {number};\n{TELLS}".encode()
        self._log = log or profile.with_name(f"browser-{number}.log")
        with self._log.open("wb") as messages:
            self._began = time.monotonic()
            self._browser = browser = chromium.start(program, profile, self.address, messages)
        watching = threading.Thread(target=lambda: self._said.put(("ended", number, browser.wait())))
        watching.start()
        try:
            yield browser
        finally:
            hung = gently
            if gently:
                with contextlib.suppress(subprocess.TimeoutExpired):  # told below, unless the test failed already and says why
                    browser.terminate()
                    hung = browser.wait(20) is None
            browser.kill()
            browser.wait(20)
            watching.join()
            self._ended, self._browser = browser.returncode, None  # on Windows the programs that a browser started end only once nobody holds it any more
        if hung:
            pytest.fail(f"Visit {number}: the browser did not end within 20 seconds after it was asked to")

    def get(self, timeout):
        """The page's next answer: its address and what it holds. Fails the test when none comes within `timeout` seconds."""
        __tracebackhide__ = True
        end = time.monotonic() + timeout
        while True:
            try:
                kind, whose, what = self._said.get(timeout=max(0.0, end - time.monotonic()))
            except queue.Empty:
                self._fail(f"the page gave no answer within {timeout:g} seconds.")
            if kind == "answer":
                if whose == "/failed":
                    self._fail(f"the page failed: {what}")
                return whose, what
            if whose == self._visit:  # and not a late word of the visit before
                self._fail("the browser ended before the page's answer." if kind == "ended" else f"nobody in the page caught this: {what}")

    def _fail(self, why):
        __tracebackhide__ = True
        steps = sorted((number, at - self._began, what) for visit, number, at, what in list(self._steps) if visit == self._visit)
        lines = [f"Visit {self._visit}: {why}"]
        if steps:
            number, at, what = steps[-1]
            lines.append(f"Its last step: {what} (number {number}, {at:.1f} s after the browser's start)")
            if steps[:-1]:
                lines += ["Before it:", *(f"  {at:.1f} s {what}" for _, at, what in steps[-1 - BEFORE:-1])]
        else:
            lines.append("It told no step.")
        code = self._ended if self._browser is None else self._browser.poll()
        lines.append(f"The browser: still ran, {time.monotonic() - self._began:.1f} s after its start" if code is None else f"The browser: ended with exit code {code}")
        wrote = self._log.read_text(encoding="utf-8", errors="replace").strip()
        lines.append(f"The end of what it wrote, from {self._log}:\n{wrote[-END:]}" if wrote else "It wrote nothing.")
        pytest.fail("\n".join(lines))


@contextlib.contextmanager
def given_out(files):
    """Gives these files out on this computer, at one address for all visits, since what a browser keeps belongs to it. A file that is changed in `files` is given out changed."""
    said, steps, only = queue.SimpleQueue(), [], reader_page.handler(files)

    class WithAnswers(only):
        def do_POST(self):
            what = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/step":
                steps.append((what["visit"], what["number"], time.monotonic(), what["what"]))
            elif self.path == "/uncaught":
                said.put(("uncaught", what["visit"], what["what"]))
            else:
                said.put(("answer", self.path, what))  # before the answer, so that nothing that was confirmed is missed
            self._answer(204, b"", {})

    server = quiet_server.bound(0, WithAnswers)
    serving = threading.Thread(target=server.serve_forever)
    serving.start()
    try:
        yield Page(files, server, said, steps)
    finally:
        server.shutdown()
        serving.join()
        server.server_close()
