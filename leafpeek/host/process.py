"""`leafpeek host-process`: one player's host, driven through standard input and output (docs/displays.md).

Every message, both ways, is 4 bytes with the length of the rest (big-endian), 1 byte for its kind, then its content. In: `P` a PNG picture, `R` the last picture again, `M` a display message
as JSON (or one with an `ask` number, to be answered), `S` Start, which ends the checking (`--checking`), `G` a request for a plugin's page,
`B` what the share page says about the player's browser. Out: `V` the view as JSON, `G` a page, `D` the
answer to a message with an `ask`, `E` a problem and the kind it is about. With `--less` also, in: `H` what changed in the picture since
the last one (leafpeek.frames.parts), and out: `W` what it asks for (leafpeek.engine.asking); `P` and `R` then begin with a head that
holds the number of their picture. It opens no port.

It stops, giving its plugins their time to save, when its input closes or when asked to stop (SIGINT or SIGTERM on POSIX; Ctrl+C
or Ctrl+Break on Windows, where a program started in a console process group of its own is sent Ctrl+Break), and by itself
within a few seconds when nobody reads its output any more. Messages are read and handled on a thread of their own, while the
main thread only waits in short steps: Python runs stop handlers only on the main thread, between operations, so a main thread
blocked reading a pipe would never run them on Windows.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import math
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, BinaryIO

import numpy as np

from leafpeek import look, platform
from leafpeek.engine.asking import AGREES, NORMAL_SIZE, UNDECIDED, Asking, check_strip, strip_place
from leafpeek.engine.inputs import PushInput, system_of
from leafpeek.frames import parts
from leafpeek.host import early, logs
from leafpeek.host.host import PANEL, Host
from leafpeek.host.settings import core_setting

LONGEST = 64 * 1024 * 1024  # bytes in one message
INTERVAL = 0.1  # seconds between two views at most
KEEP_ALIVE = 2.0  # seconds after which the view is written again even if unchanged, so that a reader that has gone is noticed
STEP = 0.2  # seconds the main thread waits at a time, between which Python runs stop handlers
HANDLING_WAIT = 5.0  # seconds the host waits, when stopping, for the message being handled
CLOSE_WAIT = 1.0  # seconds to wait for a write in progress before the output is closed
LARGEST_ASK = 2 ** 53 - 1  # the largest whole number that JavaScript holds exactly
LONGEST_REASON = 1000  # letters of a refusal, which may quote what was sent

log = logging.getLogger(__name__)


class Broken(Exception):
    """What came in can no longer be trusted, so the process ends."""


class Refused(Exception):
    """A message that is itself wrong. `ask` is its number, when it had a valid one."""

    def __init__(self, text: str, ask: int | None = None) -> None:
        super().__init__(text)
        self.ask = ask


class _Unreadable(Exception):
    """A plugin's page that cannot be found or read."""


def read_message(source: BinaryIO) -> tuple[bytes, bytes] | None:
    """The next message's kind and content, or None when the input has closed."""
    head = source.read(4)
    if not head:
        return None
    if len(head) < 4:
        raise Broken("the input closed in the middle of a message")
    length = int.from_bytes(head, "big")
    if not 1 <= length <= LONGEST:
        raise Broken(f"a message of {length} bytes is not accepted")
    body = source.read(length)
    if len(body) < length:
        raise Broken("the input closed in the middle of a message")
    return body[:1], body[1:]


def _refuse_constant(name: str) -> Any:
    raise ValueError(f"{name} is not allowed in JSON")


def _finite(text: str) -> float:
    number = float(text)
    if not math.isfinite(number):
        raise ValueError(f"{text} is too large a number")
    return number


DEEPEST = 100  # the deepest nesting of lists and objects accepted in a message; LeafPeek's own messages go three or four deep
_MARKS = re.compile(rb'[\\"\[\]{}]')  # the only bytes that matter for nesting: a single class, so finding them is linear


def _nested_too_deeply(content: bytes) -> bool:
    """Whether brackets outside strings go deeper than DEEPEST. Checked before json.loads, whose C parser recurses once a level:
    on a thread with a small stack (512 KB on macOS, where messages are read on a thread of their own) it could run out of stack
    before Python's recursion limit stops it, and end the process."""
    depth, in_string, escaped = 0, False, -1  # `escaped`: the position of a byte a backslash in a string has escaped
    for found in _MARKS.finditer(content):
        at = found.start()
        if at == escaped:
            continue
        mark = content[at]
        if in_string:
            if mark == 0x5C:  # a backslash: the next byte is part of the string, whatever it is
                escaped = at + 1
            elif mark == 0x22:  # a quote ends the string
                in_string = False
        elif mark == 0x22:
            in_string = True
        elif mark in (0x5B, 0x7B):  # [ {
            depth += 1
            if depth > DEEPEST:
                return True
        elif mark in (0x5D, 0x7D):  # ] }
            depth -= 1
    return False


def parse(content: bytes) -> Any:
    """JSON sent in, without NaN or Infinity (which could not be sent back out) and without nesting deeper than DEEPEST."""
    if _nested_too_deeply(content):
        raise ValueError(f"the JSON is nested too deeply (more than {DEEPEST} levels)")
    try:
        return json.loads(content, parse_constant=_refuse_constant, parse_float=_finite)
    except RecursionError:  # not expected after the check above; kept so that nothing else can end the reader thread
        raise ValueError("the JSON is nested too deeply") from None


def asked(found: Any, keys: set[str]) -> int:
    """The `ask` number of a JSON message that is to be answered and has exactly these keys. Refused for any other."""
    ask = found.get("ask") if isinstance(found, dict) else None
    if type(ask) is not int or not 0 <= ask <= LARGEST_ASK:  # not true, which Python counts as 1, and not 5.0
        raise Refused(f"its `ask` must be a whole number from 0 to {LARGEST_ASK}")
    if set(found) != keys:
        raise Refused(f"it must have exactly these keys: {', '.join(sorted(keys))}", ask)
    return ask


def _cut(text: str) -> str:
    return text if len(text) <= LONGEST_REASON else text[:LONGEST_REASON] + " … (cut)"


LOOK_LINK = '<link rel="stylesheet" href="/look.css">'  # panel.html's, which a program elsewhere cannot fetch


def standalone(page: Path) -> str:
    """A plugin's page as a program that shows it elsewhere gets it: its own page unchanged, and `panel.html` with the shared
    look's `look.css` put inside it in place of its link to `/look.css`."""
    html = page.read_text(encoding="utf-8")
    if page != PANEL:
        return html
    return html.replace(LOOK_LINK, f"<style>\n{look.text('look.css')}</style>")


def message(kind: bytes, content: bytes) -> bytes:
    return (len(content) + 1).to_bytes(4, "big") + kind + content


class Process:
    def __init__(self, host: Host, frames: PushInput, out: BinaryIO, asking: Asking | None = None) -> None:
        """`asking`, the same as the host's, is for a program that sends only what changed (`--less`): it can then send `H`, and is told in `W`
        what is needed."""
        self.host, self.frames, self._out, self.asking = host, frames, out, asking
        self._held = parts.Held()  # what the next `H` builds on
        self._lock = threading.Lock()  # one message is written at a time
        self._handling = threading.Lock()  # held while a message is handled
        self._ended = threading.Event()  # the main thread stops waiting: the input closed or broke, nobody reads, or asked to stop
        self._stopping = threading.Event()  # nothing more is handled; errors met after this are dropped
        # The last `P` or `H`, if it was taken: its pixels, and how an `H`'s were made. It is what `R` repeats.
        self._last: tuple[np.ndarray, parts.Parts | None] | None = None
        self._picture: int | None = None  # with `--less`, the number of the last picture the engine was given, by its sender
        self.reader_gone = False
        self.signalled = False
        self.code = 0  # 2 when what came in is broken or an answer could not be written
        self._failure: BaseException | None = None  # an unexpected error on the reader thread, raised again by `run`

    def write(self, kind: bytes, content: Any) -> None:
        self._write(message(kind, json.dumps(content, allow_nan=False).encode()))

    def _write(self, data: bytes) -> None:
        with self._lock:  # views and answers come from two threads
            rest = memoryview(data)
            while rest:  # an unbuffered output may take part of it at a time
                rest = rest[self._out.write(rest) or 0:]
            self._out.flush()

    def close_output(self, descriptor: int) -> None:
        """Closes the output's descriptor, unless a write is stuck on it (the reader neither reads nor closes): then it is left
        to the operating system, which closes it when the process ends, and so ends the stuck write too."""
        if self._lock.acquire(timeout=CLOSE_WAIT):
            try:
                os.close(descriptor)
            finally:
                self._lock.release()

    def handle(self, kind: bytes, content: bytes) -> None:
        if kind == b"P":
            self._last = None  # when this one is refused, an older picture is not the one its sender would mean by "again"
            try:
                self._full_picture(content)
            except (ValueError, parts.Refused) as error:
                if self.asking is not None:
                    self.asking.refused("P", self.frames.now())
                self._refuse(kind, error)
        elif kind == b"H" and self.asking is not None:
            self._last = None
            try:
                self._difference(content, self.asking)
            except parts.Refused as error:
                self._held.empty()  # also when it was the head that was wrong
                self.asking.refused("H", self.frames.now())
                self._refuse(kind, error)
        elif kind == b"R" and self.asking is not None:
            try:
                self._again(content)
            except parts.Refused as error:
                self._last = None
                self._held.empty()
                self.asking.refused("R", self.frames.now())
                self._refuse(kind, error)
        elif kind == b"R":
            if content or self._last is None:
                self._refuse(kind, Refused("it must be empty" if content else "there is no picture to repeat: none was sent, or the last one was refused"))
            else:
                self.frames.submit(self._last[0], again=True, parts=self._last[1])
        elif kind == b"M":
            try:
                self._display_message(parse(content))
            except (Refused, ValueError) as error:  # JSON that cannot be read is a ValueError too
                self._refuse(kind, error)
        elif kind == b"S":
            try:
                self._start(parse(content))
            except (Refused, ValueError) as error:
                self._refuse(kind, error)
        elif kind == b"B":
            try:
                self._browser(parse(content))
            except (Refused, ValueError) as error:
                self._refuse(kind, error)
        elif kind == b"G":
            wanted: Any = None
            try:
                wanted = parse(content)
                found = {"html": self._page(wanted["plugin"])}
            except _Unreadable as error:  # often a file's error, which names the file
                found = {"problem": self.host.for_player(f"there is no such page: {error}")}
            except (ValueError, KeyError, TypeError) as error:  # not JSON, not an object, or no such plugin: only what was sent, of any length
                found = {"problem": _cut(f"there is no such page: {error}")}
            known = wanted if isinstance(wanted, dict) else {}
            answer = {"id": known.get("id"), "plugin": known.get("plugin")} | found
            try:
                self.write(b"G", answer)
            except (ValueError, RecursionError):  # an id or a name that cannot be written back out
                self.write(b"G", {"id": None, "plugin": None, "problem": "the id or the plugin's name cannot be sent back"})
        else:
            raise Broken(f"a message of the unknown kind {kind!r}")

    def _full_picture(self, content: bytes) -> None:
        if self.asking is None:
            self._last = self.frames.submit(content), None
            return
        self._held.empty()
        number, png = parts.numbered(content)
        with self.asking.still():
            pixels = self.frames.submit(png, again=number == self._picture)
            self.asking.taken("P", (pixels.shape[1], pixels.shape[0]))
        self._held.full(pixels)
        self._last, self._picture = (pixels, None), number

    def _again(self, content: bytes) -> None:
        """The picture taken last, once more, for a sender that names it. One that means another picture sent it, and it was lost on the way:
        repeating the last one would then show old values as read now."""
        number, rest = parts.numbered(content)
        if rest:
            raise parts.Refused("nothing may follow its head")
        if self._last is None or number != self._picture:
            raise parts.Refused("it is not about the last picture taken" if self._last else "there is no picture to repeat: none was sent, or the last one was refused")
        self.frames.submit(self._last[0], again=True, parts=self._last[1])

    def _difference(self, content: bytes, asking: Asking) -> None:
        """What changed since the last picture: the engine gets the picture it makes."""
        head, png, strip_png = parts.Head.read(content)
        places, scale, size = None if head.places is None else asking.named(head.places), asking.scale, self._held.size
        strip = None
        if strip_png and size is not None and scale is not None:  # else the picture is refused, whatever the strip is
            try:
                strip = parts.pixels_of(strip_png, *strip_place(size)[2:])
            except parts.Refused as error:
                raise parts.Refused(f"its check strip cannot be used: {error}") from None
        pixels, made = self._held.take(head, png, places, scale)
        if strip is not None:
            found = check_strip(strip, self._held.pixels, head.start, head.exact, size)
            if found == NORMAL_SIZE and asking.resized(self.frames.now()):
                raise parts.Refused(f"its check strip shows {found}: a full-size picture is needed")
            if found == AGREES:
                asking.agreed()
            elif found != UNDECIDED:
                asking.disagreed(self.frames.now())
                log.warning("the check strip of a halved picture shows %s; only full-size pictures are asked for from now on", found)
                raise parts.Refused(f"its check strip shows {found}")
        with asking.still():
            self.frames.submit(pixels, again=head.picture == self._picture, parts=made)
            asking.taken("first" if head.on is None else "whole" if places is None else "part")
        self._last, self._picture = (pixels, made), head.picture

    def _page(self, plugin: Any) -> str:
        """The plugin's page. Whatever goes wrong while it is found or read may not end the process. It is a warning, for the operator, once
        until it changes (`Host.page_unread`, which the views share). A name that no plugin has is a KeyError, and no warning."""
        if not self.host.knows(plugin):
            raise KeyError(plugin)
        page = None
        try:
            page = self.host.page(plugin)
            html = standalone(page)
        except Exception as error:
            self.host.page_unread(plugin, error, page)
            raise _Unreadable(str(error)) from error
        self.host.page_read(plugin)
        return html

    def _display_message(self, found: Any) -> None:
        """What somebody did at a display. One with a `type` is the message itself, as ever, and only a refusal is answered. One without that has
        an `ask` or a `message` asks for an answer, and gets one whether the host takes its message or not."""
        if not isinstance(found, dict) or "type" in found or not {"ask", "message"} & found.keys():
            self.host.send(found)
            return
        ask = asked(found, {"ask", "message"})
        try:
            self.host.send(found["message"])
        except ValueError as error:
            self._answer(ask, str(error))
        else:
            self._answer(ask)

    def _start(self, found: Any) -> None:
        """Ends the checking. The answer says that this was taken, in order; the plugins then start on the host's own thread."""
        ask = asked(found, {"ask"})
        try:
            self.host.begin()
        except ValueError as error:
            raise Refused(str(error), ask) from None
        self._answer(ask)

    def _browser(self, found: Any) -> None:
        """What the share page says about the player's browser: the pictures come from the system it runs on (`system_of`), or from none that is
        known. Each message replaces the last one whole, and keys that are not known are ignored. The browser's text comes from a stranger, so
        no answer and no log quotes it."""
        if not isinstance(found, dict):
            raise Refused("it must be a JSON object")
        ask = asked(found, set(found)) if "ask" in found else None  # any keys may stand beside it
        browser = found.get("browser", "")
        if not isinstance(browser, str):
            raise Refused("its `browser` must be text", ask)
        self.frames.pictures_from = system_of(browser)
        if ask is not None:
            self._answer(ask)

    def _answer(self, ask: int, reason: str | None = None) -> None:
        """`D`: the message with this `ask` was taken, or refused for a reason."""
        self.write(b"D", {"ask": ask, "taken": True} if reason is None else {"ask": ask, "taken": False, "reason": _cut(reason)})

    def _refuse(self, kind: bytes, error: Exception) -> None:
        """`E`: a message of this kind was wrong, or not taken, and nothing changed."""
        ask = getattr(error, "ask", None)
        self.write(b"E", {"problem": _cut(str(error)), "about": kind.decode()} | ({} if ask is None else {"ask": ask}))

    def ask(self) -> None:
        """Writes what is asked for (`W`), when that has changed."""
        found = None if self.asking is None else self.asking.current(self.frames.now())
        if found is not None:
            self.write(b"W", found)

    def views(self) -> None:
        """Writes the view whenever it changes, and at least every KEEP_ALIVE seconds, until the process ends. A write that fails
        means nobody reads any more (on Windows an OSError with errno EINVAL, not a broken pipe): the process then ends without
        waiting for its input to close."""
        last, written = "", -math.inf
        while not self._ended.wait(INTERVAL):
            view = json.dumps(self.host.view(), allow_nan=False)
            now = time.monotonic()
            try:
                self.ask()
                if view != last or now - written >= KEEP_ALIVE:
                    self._write(message(b"V", view.encode()))
                    last, written = view, now
            except OSError:
                self.reader_gone = True
                self._ended.set()
                return

    def stop_asked(self) -> None:
        """For every way the system asks this program to stop. It runs as a signal handler, on the main thread in the middle of
        `run`'s wait, so it takes no lock: it only sets a flag, which `run` reads at each step."""
        self.signalled = True

    def read(self, source: BinaryIO) -> None:
        """Reads and handles messages until the input closes or breaks, or the host stops. On a thread of its own."""
        try:
            while (one := read_message(source)) is not None:
                with self._handling:
                    if self._stopping.is_set():
                        return  # read after the host began to stop: dropped
                    self.handle(*one)
        except Broken as error:
            if not self._stopping.is_set():
                self.code = 2
                with contextlib.suppress(OSError):
                    self.write(b"E", {"problem": str(error)})
        except OSError:  # the input broke, or writing an answer failed because nobody reads any more
            if not self._stopping.is_set():
                self.code = 2
        except BaseException as error:  # noqa: BLE001 - raised again by `run`, unless the host is already stopping
            if not self._stopping.is_set():
                self._failure = error
        finally:
            self._ended.set()

    def run(self, source: BinaryIO) -> int:
        views = threading.Thread(target=self.views, name="leafpeek views", daemon=True)
        reader = threading.Thread(target=self.read, args=(source,), name="leafpeek input", daemon=True)
        try:
            self.ask()  # before any picture is read
        except OSError:  # nobody reads
            self.reader_gone = True
            self._ended.set()
        views.start()
        reader.start()
        try:
            while not self.signalled and not self._ended.wait(STEP):
                pass
        finally:
            self._stopping.set()
            self._ended.set()
            if self._handling.acquire(timeout=HANDLING_WAIT):  # no message is being handled when the host stops
                self._handling.release()
            else:
                log.warning("a message was still being handled after %g seconds; stopping anyway", HANDLING_WAIT)
            views.join(1)
        if self._failure is not None:
            raise self._failure
        return 2 if self.reader_gone else 130 if self.signalled else self.code


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", help="where this player's plugins, learned items and logs are kept")
    parser.add_argument("--plugins", action="append", default=[], help="a folder with more plugins (may be given more than once)")
    parser.add_argument("--browser", action="store_true", help="the pictures come through a browser's screen sharing, whose colours are near but not exact")
    parser.add_argument("--checking", action="store_true", help="read the pictures and start no plugin until the message `S` comes")
    parser.add_argument("--less", action="store_true", help="take pictures that hold only what changed (`H`), and say what is needed (`W`)")
    for name, flag, what in (("log_file_kb", "--log-file-kb", "kilobytes a log may grow to before a new file is begun"),
                             ("log_files_kept", "--log-files-kept", "older parts kept for each log")):
        setting = core_setting(name)
        parser.add_argument(flag, type=_within(setting), default=None, metavar="N", help=f"{what} ({setting.allowed()}; default: {setting.default})")


def _within(setting: Any) -> Any:
    """A whole number within the setting's limits, for argparse: the same limits as the setting's, written in settings.yaml only."""
    def check(text: str) -> int:
        try:
            value = int(text)
        except ValueError:
            raise argparse.ArgumentTypeError(f"must be {setting.allowed()}, not {text!r}") from None
        if not setting.fit(value)[0]:
            raise argparse.ArgumentTypeError(f"must be {setting.allowed()}, not {value}")
        return value
    return check


def _time_zone_problem() -> str:
    """Why the local time cannot be told, or nothing. Asked for now and each of the next 12 months, since a time zone (`TZ`) can be wrong in
    summer only. Python refuses one a day or more from UTC, and then no line of a log could be written."""
    now = time.time()
    try:
        for month in range(13):
            logs.stamp(now + month * 30.5 * 86400)
    except (ValueError, OverflowError, OSError) as error:
        return f"the time zone cannot be used ({error}); set TZ to a name such as Asia/Tokyo"
    return ""


def _run(args: argparse.Namespace) -> int:
    if problem := _time_zone_problem():  # before anything is made in the player's folder
        print(f"host-process: {problem}", file=sys.stderr, flush=True)
        return 2
    # Standard output carries only messages: whatever else is printed, here or by a program started from here, goes to standard error.
    # Unbuffered and not closed by Python's shutdown, so that closing it can never wait behind a write stuck on a full pipe.
    descriptor = os.dup(sys.stdout.fileno())
    out = os.fdopen(descriptor, "wb", buffering=0, closefd=False)
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    sys.stdout = sys.stderr
    # Warnings and errors on standard error, whole, for the operator; the player's lines from information up are in FOLDER/logs/core.log, which
    # says nothing of this computer (leafpeek.host.hide).
    logging.basicConfig(level=logging.WARNING, handlers=[logs.ToStandardError()])
    early.hold(echo=False)  # kept for the core's log; the logging set up above already prints each line on standard error
    logs.catch_uncaught()
    frames, asking = PushInput(), Asking() if args.less else None
    host = Host(frames, Path(args.folder), args.plugins, args.browser, log_file_kb=args.log_file_kb, log_files_kept=args.log_files_kept,
                checking=args.checking, hide_computer=True, asking=asking, reads=())
    process = Process(host, frames, out, asking)
    stops = platform.stop_requests()
    stops.handle(process.stop_asked)  # like closing the input: plugins get their time to save
    host.start()
    try:
        # Its own file object over a copy of standard input, used only by the reader thread: a daemon thread still reading
        # sys.stdin at exit could hold up Python's shutdown.
        return process.run(os.fdopen(os.dup(sys.stdin.fileno()), "rb"))
    finally:
        host.stop()
        stops.ignore()  # nothing is left to save; Python's own shutdown would otherwise let them kill it
        process.close_output(descriptor)


COMMAND = ("host-process", "run one player's host, driven through standard input and output (docs/displays.md)", _arguments, _run)
