"""`leafpeek host-process`: one player's host, driven through standard input and output (docs/displays.md).

Every message, both ways, is 4 bytes with the length of the rest (big-endian), 1 byte for its kind, then its content. In: `P` a PNG picture, `M` a display message
as JSON, `G` a request for a plugin's page. Out: `V` the view as JSON, `G` a page, `E` a problem. It opens no port.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import logging
import math
import os
import signal
import sys
import threading
from pathlib import Path
from typing import Any, BinaryIO

from leafpeek.engine.inputs import PushInput
from leafpeek.host import early, logs
from leafpeek.host.host import Host
from leafpeek.host.settings import core_setting

LONGEST = 64 * 1024 * 1024  # bytes in one message
INTERVAL = 0.1  # seconds between two views at most


class Broken(Exception):
    """What came in can no longer be trusted, so the process ends."""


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


def parse(content: bytes) -> Any:
    """JSON sent in, without NaN or Infinity (which could not be sent back out) and without nesting deep enough to exhaust the stack."""
    try:
        return json.loads(content, parse_constant=_refuse_constant, parse_float=_finite)
    except RecursionError:
        raise ValueError("the JSON is nested too deeply") from None


def message(kind: bytes, content: bytes) -> bytes:
    return (len(content) + 1).to_bytes(4, "big") + kind + content


class Process:
    def __init__(self, host: Host, frames: PushInput, out: BinaryIO) -> None:
        self.host, self.frames, self._out = host, frames, out
        self._lock = threading.Lock()
        self._ended = threading.Event()
        self.reader_gone = False
        self.waiting = False  # for input: the only time a signal may interrupt
        self.signalled = False

    def write(self, kind: bytes, content: Any) -> None:
        self._write(message(kind, json.dumps(content, allow_nan=False).encode()))

    def _write(self, data: bytes) -> None:
        with self._lock:  # views and answers come from two threads
            self._out.write(data)
            self._out.flush()

    def handle(self, kind: bytes, content: bytes) -> None:
        if kind == b"P":
            try:
                self.frames.submit(content)
            except ValueError as error:
                self.write(b"E", {"problem": str(error)})
        elif kind == b"M":
            try:
                self.host.send(parse(content))
            except ValueError as error:  # JSON that cannot be read is a ValueError too
                self.write(b"E", {"problem": str(error)})
        elif kind == b"G":
            asked: Any = None
            try:
                asked = parse(content)
                answer = {"id": asked.get("id"), "plugin": asked["plugin"], "html": self.host.page(asked["plugin"]).read_text(encoding="utf-8")}
            except (ValueError, KeyError, TypeError, AttributeError, OSError) as error:  # not JSON, not an object, no such plugin, or its page unreadable
                known = asked if isinstance(asked, dict) else {}
                answer = {"id": known.get("id"), "plugin": known.get("plugin"), "problem": f"there is no such page: {error}"}
            try:
                self.write(b"G", answer)
            except (ValueError, RecursionError):  # an id or a name that cannot be written back out
                self.write(b"G", {"id": None, "plugin": None, "problem": "the id or the plugin's name cannot be sent back"})
        else:
            raise Broken(f"a message of the unknown kind {kind!r}")

    def views(self) -> None:
        """Writes the view whenever it changes, until the input closes."""
        last = ""
        while not self._ended.wait(INTERVAL):
            view = json.dumps(self.host.view(), allow_nan=False)
            if view != last:
                try:
                    self._write(message(b"V", view.encode()))
                except OSError:  # nobody reads any more: the process ends without waiting for its input to close
                    self.reader_gone = True
                    if hasattr(signal, "pthread_kill"):  # not on Windows, where the process ends when its input closes
                        signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)  # wakes the read that waits for input
                    return
                last = view

    def stop_asked(self, *_: Any) -> None:
        """For SIGINT and SIGTERM, including the SIGINT sent by views()."""
        self.signalled = True
        if self.waiting:
            raise KeyboardInterrupt

    def _next(self, source: BinaryIO) -> tuple[bytes, bytes] | None:
        self.waiting = True
        try:
            if self.signalled or self.reader_gone:
                return None
            return read_message(source)
        finally:
            self.waiting = False

    def run(self, source: BinaryIO) -> int:
        thread = threading.Thread(target=self.views, name="leafpeek views", daemon=True)
        thread.start()
        code = 0
        try:
            while (one := self._next(source)) is not None:
                self.handle(*one)
        except Broken as error:
            code = 2
            with contextlib.suppress(OSError):
                self.write(b"E", {"problem": str(error)})
        except OSError:  # writing an answer failed: nobody reads any more
            code = 2
        except KeyboardInterrupt:  # raised by stop_asked() while waiting for input
            pass
        finally:
            self._ended.set()
            thread.join(1)
        return 2 if self.reader_gone else 130 if self.signalled else code


def _arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("folder", help="where this player's plugins, learned items and logs are kept")
    parser.add_argument("--plugins", action="append", default=[], help="a folder with more plugins (may be given more than once)")
    parser.add_argument("--browser", action="store_true", help="the pictures come through a browser's screen sharing, whose colours are near but not exact")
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


def _run(args: argparse.Namespace) -> int:
    # Standard output carries only messages: whatever else is printed, here or by a program started from here, goes to standard error.
    out = os.fdopen(os.dup(sys.stdout.fileno()), "wb")
    os.dup2(sys.stderr.fileno(), sys.stdout.fileno())
    sys.stdout = sys.stderr
    # Warnings and errors on standard error, for the operator; the player's lines from information up are in FOLDER/logs/core.log.
    logging.basicConfig(level=logging.WARNING, handlers=[logs.ToStandardError()])
    early.hold(echo=False)  # kept for the core's log; the logging set up above already prints each line on standard error
    logs.catch_uncaught()
    frames = PushInput()
    host = Host(frames, Path(args.folder), args.plugins, args.browser, log_file_kb=args.log_file_kb, log_files_kept=args.log_files_kept)
    process = Process(host, frames, out)
    for number in (signal.SIGINT, signal.SIGTERM):  # like closing the input: plugins get their time to save
        signal.signal(number, process.stop_asked)
    host.start()
    try:
        return process.run(sys.stdin.buffer)
    finally:
        host.stop()
        for number in (signal.SIGINT, signal.SIGTERM):  # nothing is left to save; Python's own shutdown would otherwise let them kill it
            signal.signal(number, signal.SIG_IGN)
        with contextlib.suppress(OSError):
            out.close()


COMMAND = ("host-process", "run one player's host, driven through standard input and output (docs/displays.md)", _arguments, _run)
