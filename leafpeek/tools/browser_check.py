"""`leafpeek browser-check`: what the core reads from a browser's screen sharing of the game.

Browsers send shared windows as video frames, which may lose the exact colours that the readers need (design section 18, question 13). This shows a page in the
player's own browser, reads the pictures it sends, and says what came through. Everything stays on this computer; the pictures are kept in the data folder.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import webbrowser
from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import Any


from leafpeek import look
from leafpeek.builtin.status_bar import DisplayModeCount
from leafpeek.engine import inputs
from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.host.quiet_server import QuietServer, own_host, own_post
from leafpeek.tools import ports
from leafpeek.frames import data

PAGE = Path(__file__).with_name("browser_check.html")
LARGEST = 40_000_000  # bytes of one picture
KEPT_EVERY = 5  # the first picture and every fifth one are kept
ABOUT = ("browser", "format", "color_space", "png_ms", "again")  # what the page tells about a picture; "again": sent again unchanged
VALUES = ("level", "exp", "exp_percent", "hp", "hp_max", "mp", "mp_max", "character_name", "job")


def read(png: bytes) -> dict[str, Any]:
    """What the core reads from one picture, as JSON can hold it: each value, or why it was not read."""
    pixels = inputs.decode_png(png)
    if pixels is None:
        raise ValueError("this is not a picture that can be read")
    areas: dict[str, ReadArea] = {}
    # One picture alone: a status bar at a scale LeafPeek does not read says only `display_mode_unknown` (design 6.2's count needs
    # 20 in a row).
    readings = DisplayModeCount("").seen(analyse(pixels, BUILT_IN_EXTENSIONS, areas, browser=True), pixels).readings
    found: dict[str, Any] = {"size": [int(pixels.shape[1]), int(pixels.shape[0])],
                             "double_size": max((a.scale for a in areas.values()), default=None) == 2 if areas else None}
    for name in VALUES:
        reading = readings.get(name)
        found[name] = reading.value if reading is not None and reading.value is not None else f"not read: {reading.reason if reading else 'unknown'}"
    inventory, shop = readings["inventory"], readings["shop"]
    if inventory.value is not None:
        slots = [s for s in inventory.value.slots if not s.empty]
        named = [s for s in slots if s.name]
        found["inventory"] = (f"{inventory.value.tab or 'tab not read'} tab, {len(slots)} filled slots, {len(slots) - len(named)} left unnamed"
                              + (f": {_grouped((s.name if s.count is None else f'{s.name} {s.count}') for s in named)}" if named else ""))
    else:
        found["inventory"] = f"not read: {inventory.reason}"
    if shop.value is not None:
        rows = [row for row in (*shop.value.stock, *shop.value.own)]
        found["shop"] = (f"{sum(row is not None for row in rows)} of {len(rows)} rows read, {shop.value.own_tab or 'tab not read'} tab, "
                         f"buy-back {shop.value.buy_back}: " + _grouped(f"{row.name} {row.price:,}" if row else "(not read)" for row in rows))
    else:
        found["shop"] = f"not read: {shop.reason}"
    mesos = next((v.mesos for v in (inventory.value, shop.value) if v is not None and v.mesos is not None), None)
    found["mesos"] = mesos if mesos is not None else "not read"
    return found


def _grouped(texts: Iterable[str]) -> str:
    """The texts in order, with a run of the same one written once with how many there are."""
    runs: list[list] = []
    for text in texts:
        if runs and runs[-1][0] == text:
            runs[-1][1] += 1
        else:
            runs.append([text, 1])
    return ", ".join(text if count == 1 else f"{text} x{count}" for text, count in runs)


def summary(results: list[dict[str, Any]]) -> str:
    """A short text to send back: what the browser delivered, and how often each value was read."""
    if not results:
        return "No pictures arrived from the browser."
    first = results[0]
    lines = [f"LeafPeek browser check, {datetime.now().astimezone().isoformat(timespec='minutes')}",
             f"browser: {first.get('browser', 'unknown')}",
             f"pixel format: {', '.join(sorted({str(r.get('format') or 'not told by this browser') for r in results}))}",
             f"colour space: {first.get('color_space') or 'not told by this browser'}",
             f"picture size: {', '.join(sorted({'x'.join(map(str, r['size'])) for r in results}))}",
             f"pictures read: {len(results)}" + (f" ({again} of them sent again because the game's window did not change)"
                                                 if (again := sum(1 for r in results if r.get("again") == "True")) else ""),
             f"double-size interface recognised: {sum(1 for r in results if r['double_size'])} of {len(results)}"]
    for name in (*VALUES, "mesos", "inventory", "shop"):
        values = Counter(str(r[name]) for r in results)
        shown = "; ".join(f"{value} ({count})" if len(values) > 1 else value for value, count in values.most_common(3))
        lines.append(f"{name}: {shown}")
    return "\n".join(lines)


class Results:
    """The readings of the pictures so far, with the first and every fifth picture kept in `folder`."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.results: list[dict[str, Any]] = []
        self._lock = threading.Lock()

    def add(self, png: bytes, about: dict[str, Any]) -> dict[str, Any]:
        found = read(png)
        found.update({k: str(about[k])[:200] for k in ABOUT if k in about})
        with self._lock:
            self.results.append(found)
            number = len(self.results)
        if number == 1 or number % KEPT_EVERY == 0:
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / f"{number:03}.png").write_bytes(png)
            (self.folder / f"{number:03}.json").write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
        return found


class Check(Results):
    """The page and the reading, served to this computer only."""

    def __init__(self, folder: Path, port: int = 8771) -> None:
        super().__init__(folder)
        self.done = threading.Event()
        check = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_) -> None:
                pass

            def _answer(self, status: int, body: bytes = b"", kind: str = "text/plain") -> None:
                self.send_response(status)
                self.send_header("Content-Type", f"{kind}; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)

            def _own(self) -> bool:
                return own_host(self.headers.get("Host"), self.server.server_port)

            def do_GET(self) -> None:
                if not self._own():
                    self._answer(403)
                elif self.path.split("?")[0] == "/":  # the page is opened with ?seconds=
                    self._answer(200, PAGE.read_bytes(), "text/html")
                elif self.path.split("?")[0] == "/look.css":
                    # The page's colours and type, read at each request so that a change to the look shows without a restart.
                    self._answer(200, look.text("look.css").encode("utf-8"), "text/css")
                else:
                    self._answer(404)

            def do_POST(self) -> None:
                if not own_post(self.headers.get("Host"), self.headers.get("Origin"), self.server.server_port):
                    self._answer(403)
                    return
                try:
                    length = int(self.headers.get("Content-Length", ""))
                except ValueError:
                    self._answer(411)
                    return
                if not 0 < length <= LARGEST:
                    self._answer(413)
                    return
                body = self.rfile.read(length)
                if self.path == "/done":
                    check.done.set()
                    self._answer(200, summary(check.results).encode())
                    return
                if self.path != "/picture" or not body.startswith(b"\x89PNG\r\n\x1a\n"):
                    self._answer(400, b"a PNG picture is needed")
                    return
                try:
                    about = json.loads(self.headers.get("X-About", "{}"))
                    found = check.add(body, about if isinstance(about, dict) else {})
                except (ValueError, RecursionError) as error:
                    self._answer(400, str(error).encode())
                    return
                except Exception as error:  # such as a full disk: the page must still get an answer
                    self._answer(500, f"the picture could not be read or kept: {error}".encode())
                    return
                self._answer(200, json.dumps(found).encode(), "application/json")

        self.server = QuietServer(("127.0.0.1", port), Handler)
        self.address = f"127.0.0.1:{self.server.server_port}"

    def start(self) -> None:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--port", type=int, default=8771, help="the port of the page on this computer (default 8771)")
    parser.add_argument("--seconds", type=int, default=20, help="how long to take pictures (default 20)")
    parser.add_argument("--shared", action="store_true", help="read from leafpeek browser-share, which keeps the game shared, instead of asking for a new share")
    parser.add_argument("--share", default="127.0.0.1:8772", help="where leafpeek browser-share runs (default 127.0.0.1:8772)")


def _from_share(results: Results, address: str, seconds: int) -> bool:
    """Reads the share's pictures for `seconds`; False when the share is not running. Raises `Answered` when the share refuses
    this reader, whenever that is (`results` keeps what was read before), or when its first answer is another status that gives no
    pictures. Any other error after a first answer is waited out: the share may be started again."""
    from leafpeek.tools.browser_share import REFUSED, Answered, latest  # the share imports nothing from here

    share, number, end = None, 0, time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            found = latest(address, number, timeout=min(4.0, max(0.5, end - time.monotonic() + 2.5)))
        except OSError as error:
            if isinstance(error, Answered) and (share is None or error.status == REFUSED):
                raise  # a refusal: the same address would be refused again
            if share is None:
                return False
            time.sleep(1.0)  # started again: wait for it
            continue
        run, arrived, png, about = found
        if run != share or (arrived and arrived < number):
            share, number = run, 0
        if arrived and time.monotonic() < end:
            number = arrived
            try:
                results.add(png, about)
            except ValueError as error:
                print(f"A picture could not be read: {error}")
    return True


def _run(args: argparse.Namespace) -> int:
    folder = data.data_folder() / "browser-check" / datetime.now().strftime("%Y%m%d-%H%M%S")
    if args.shared:
        from leafpeek.tools.browser_share import WAIT, Answered, why  # the share imports nothing from here

        results = Results(folder)
        print(f"Reading the game from leafpeek browser-share at {args.share} for {max(1, args.seconds)} seconds.", flush=True)
        try:
            running = _from_share(results, args.share, max(1, args.seconds))
        except Answered as error:
            print(why(error, args.share, WAIT + 2))
            if not results.results:
                return 1
            running = True  # refused after some pictures: what they gave is still told
        if not running:
            print(f"Nothing answers at {args.share}. Start leafpeek browser-share first, and share the game's window on its page.")
            return 1
        print()
        print(summary(results.results))
        if results.results:
            print(f"\nPictures and readings kept in {folder}. They show other players' names and chat: share them only with care.")
        return 0 if results.results else 1
    what = "browser-check cannot show its page"
    refused = ports.out_of_range(args.port, what, 8771)
    if refused:  # binding such a port raises OverflowError, not OSError
        print(refused, file=sys.stderr)
        return 1
    try:
        check = Check(folder, args.port)  # before anything else: nothing has started when the port cannot be used
    except OSError as error:
        print(ports.in_use(args.port, what, error), file=sys.stderr)
        return 1
    check.start()
    url = f"http://{check.address}/?seconds={max(1, args.seconds)}"
    print(f"Open {url} in the browser to check, if it did not open by itself.")
    print("Then press the button there and choose the game's window. Ctrl+C stops.")
    webbrowser.open(url)
    try:
        while not check.done.wait(0.5):
            pass
        time.sleep(0.2)  # the page's last answer
    except KeyboardInterrupt:
        pass
    finally:
        check.stop()
    print()
    print(summary(check.results))
    if check.results:
        print(f"\nPictures and readings kept in {folder}. They show other players' names and chat: share them only with care.")
    return 0 if check.results else 1


def main(argv: list[str]) -> int:
    """The command, with these arguments; for tests."""
    parser = argparse.ArgumentParser(prog="leafpeek browser-check")
    _arguments(parser)
    return _run(parser.parse_args(argv))


COMMAND = ("browser-check", "check what LeafPeek reads from your browser's screen sharing of the game", _arguments, _run)
