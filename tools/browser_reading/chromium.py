"""Reads pictures in a Chromium on this computer, with the files that a web page gets. No driver such as Playwright is needed: the page asks a small server
in this program for the next picture, and sends back what was read."""

from __future__ import annotations

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import weakref
from collections.abc import Mapping, Sequence
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import IO

HERE = Path(__file__).resolve().parent
LIMIT = 120.0  # seconds for one answer; the first one waits for the browser and for Python to start
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".json": "application/json", ".wasm": "application/wasm"}


class Failed(Exception):
    """The browser did not read a picture, and why."""


def _playwright_s() -> list[Path]:
    """The browsers that Playwright keeps on this computer: those that never have a window first, and of each kind the newest first."""
    home = Path.home()
    usual = {"darwin": home / "Library" / "Caches", "win32": Path(os.environ.get("LOCALAPPDATA") or home / "AppData" / "Local")}.get(sys.platform, home / ".cache")
    folder = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or usual / "ms-playwright")
    found = []
    for kind, programs in (("chromium_headless_shell", ("chrome-headless-shell", "headless_shell")), ("chromium", ("chrome", "Chromium", "Google Chrome for Testing"))):
        versions = [path for path in folder.glob(f"{kind}-*") if re.fullmatch(rf"{kind}-\d+", path.name)]
        for version in sorted(versions, key=lambda path: int(path.name.rsplit("-", 1)[1]), reverse=True):
            found += [path for program in programs for pattern in (f"*/{program}", f"*/{program}.exe", f"*/*.app/Contents/MacOS/{program}") for path in version.glob(pattern)]
    return found


def _installed() -> list[Path]:
    if sys.platform == "darwin":
        return [Path(f"/Applications/{name}.app/Contents/MacOS/{name}") for name in ("Chromium", "Google Chrome", "Microsoft Edge")]
    if sys.platform == "win32":
        roots = [Path(os.environ[name]) for name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA") if os.environ.get(name)]
        return [root / program for program in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe") for root in roots]
    return [Path(found) for name in ("chromium", "chromium-browser", "google-chrome", "microsoft-edge") if (found := shutil.which(name))]


def program() -> Path | None:
    """The Chromium to use, or None when there is none. Nothing is ever fetched."""
    if named := os.environ.get("LEAFPEEK_CHROMIUM"):
        if not Path(named).is_file():
            raise Failed(f"LEAFPEEK_CHROMIUM names {named}, which does not exist.")
        return Path(named)
    return next((path for path in (*_playwright_s(), *_installed()) if path.is_file()), None)


def start(chromium: Path, profile: Path, address: str, log: IO[bytes] | None = None, more: Sequence[str] = ()) -> subprocess.Popen[bytes]:
    """A browser without a window at this address, with a new and empty `profile`. It reaches this computer only. Its own messages go into `log`. `more`: other options.
    On Windows it ends with this program, however that ends: a worker of a parallel test run can be killed, and then no `finally` ends its browser.
    Elsewhere the one who starts it has to end it."""
    browser = subprocess.Popen([
        str(chromium), "--headless", f"--user-data-dir={profile}", "--no-first-run", "--no-default-browser-check", "--disable-background-networking", "--disable-sync",
        "--use-mock-keychain", "--password-store=basic",  # the profile is thrown away, so the system's store of passwords is not asked
        "--no-proxy-server", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", *(["--enable-logging=stderr"] if log else []), *more, address],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=log or subprocess.DEVNULL)
    if sys.platform == "win32":
        _tied(browser)
    return browser


def _tied(browser: subprocess.Popen[bytes]) -> None:
    """Windows ends all of the browser's programs when the last handle of their job closes: with `browser`, or with this program."""
    from leafpeek.platform.win import _jobs

    job = _jobs.new_job()
    weakref.finalize(browser, _jobs.close, job)
    try:
        _jobs.assign(job, int(browser._handle))  # type: ignore[attr-defined]  # the handle that subprocess keeps
    except OSError:
        browser.kill()
        browser.wait()
        raise


class _Server(ThreadingHTTPServer):
    def handle_error(self, request: object, client_address: object) -> None:
        """A browser that ends in the middle of an answer is no error of this program; `_watch` tells of it."""


class Browser:
    """A browser that has loaded LeafPeek's engine from `files`, given out as a web page gets them: under /reader/<version>/, where the worker may
    reach nothing else. Use it with `with`. `profile` is a new, empty folder; the browser of the person at this computer is never touched."""

    def __init__(self, chromium: Path, version: str, files: Mapping[str, bytes], profile: Path, limit: float = LIMIT) -> None:
        self._limit = limit
        self._pictures: queue.SimpleQueue[tuple[bytes, str] | None] = queue.SimpleQueue()
        self._told: queue.SimpleQueue[tuple[bool, str]] = queue.SimpleQueue()  # whether it went well, and what was told
        self._server = _Server(("127.0.0.1", 0), self._handler(version, files))
        self._serving = threading.Thread(target=self._server.serve_forever)
        self._serving.start()
        address = f"http://127.0.0.1:{self._server.server_port}/?worker=/reader/{version}/worker.js"
        try:
            self._program = start(chromium, profile, address)
        except BaseException:
            self._end_server()
            raise
        self._watching = threading.Thread(target=self._watch)
        self._watching.start()
        try:
            self.versions, self.plugins = json.loads(self._answer())  # as `reading` gives them there
        except BaseException:
            self.close()
            raise

    def _watch(self) -> None:
        self._told.put((False, f"the browser ended with exit code {self._program.wait()}"))

    def _answer(self) -> str:
        try:
            well, told = self._told.get(timeout=self._limit)
        except queue.Empty:
            raise Failed(f"The browser did not answer within {self._limit:g} seconds.") from None
        if not well:
            raise Failed(f"The browser did not read: {told}")
        return told

    def read(self, png: bytes, browser: bool, computer: str, new: bool) -> dict[str, str]:
        """What `reading.Reader` gives for this picture. `new`: it is the first one for a new engine."""
        self._pictures.put((png, json.dumps({"new": new, "browser": browser, "computer": computer})))
        return json.loads(self._answer())

    def seconds(self, png: bytes, browser: bool, computer: str, times: int) -> list[float]:
        """What `reading.seconds` gives there."""
        self._pictures.put((png, json.dumps({"times": times, "browser": browser, "computer": computer})))
        return json.loads(self._answer())

    def _handler(self, version: str, files: Mapping[str, bytes]) -> type[BaseHTTPRequestHandler]:
        given = {f"/reader/{version}/{name}": data for name, data in files.items()} | {f"/reader/{version}/worker.js": (HERE / "worker.js").read_bytes()}
        pictures, told = self._pictures, self._told

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                path = self.path.split("?")[0]
                if path in given:
                    only = f"127.0.0.1:{self.server.server_port}/reader/{version}/"
                    self._send(200, given[path], Path(path).suffix, {"Content-Security-Policy": f"default-src 'none'; script-src {only} 'wasm-unsafe-eval'; connect-src {only}"})
                elif path in ("/", "/reading.py"):
                    self._send(200, (HERE / ("page.html" if path == "/" else "reading.py")).read_bytes(), ".html" if path == "/" else "")
                elif path == "/next":
                    picture = pictures.get()
                    self._send(*((204, b"", "") if picture is None else (200, picture[0], "", {"X-How": picture[1]})))
                else:
                    self._send(404, b"", "")

            def do_POST(self) -> None:
                told.put((self.path == "/told", self.rfile.read(int(self.headers["Content-Length"])).decode("utf-8")))
                self._send(204, b"", "")

            def _send(self, status: int, body: bytes, suffix: str, more: Mapping[str, str] = {}) -> None:
                self.send_response(status)
                for name, value in {"Content-Type": TYPES.get(suffix, "application/octet-stream"), "Content-Length": str(len(body)), "Cache-Control": "no-store", **more}.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_: object) -> None:
                pass

        return Handler

    def _end_server(self) -> None:
        self._pictures.put(None)  # the page may still wait for a picture
        self._server.shutdown()
        self._serving.join()
        self._server.server_close()  # waits for the requests under way

    def close(self) -> None:
        self._program.terminate()
        try:
            self._program.wait(20)
        except subprocess.TimeoutExpired:
            self._program.kill()
        self._watching.join()
        self._end_server()

    def __enter__(self) -> Browser:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
