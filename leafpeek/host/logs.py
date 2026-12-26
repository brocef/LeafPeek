"""The logs of the core and of each plugin (design section 12.5; docs/plugins.md says what a log may keep).

Each log is one file in the logs folder, `<the host's folder>/logs`: `core.log` for the core, `plugins/<name>.log` for each plugin,
and `overlay.log` for `leafpeek overlay`. When a file would grow past its size, it becomes `.1` (the older ones move up one, and
any beyond those kept is deleted) and a new one is begun. Every line starts with its local time and its offset from UTC, and the
home folder is written as `~`. Nothing here raises: a log that cannot be written is said once, and its lines are dropped.
"""

from __future__ import annotations

import contextlib
import logging
import logging.handlers
import os
import re
import sys
import threading
import time
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

import leafpeek
from leafpeek.host.hide import Hide
from leafpeek.host.settings import core_setting

log = logging.getLogger("leafpeek")
LONGEST = 2000  # letters in one line of a log; the rest is cut
READ, TRACE = 4 * LONGEST, 20 * LONGEST  # letters read of a long message, and of a long traceback, to clean them (leafpeek.host.hide)
RETRY = 60.0  # seconds between two tries at opening a log, or at beginning a new file, after one failed
ELSEWHERE = "The logs are on the computer that runs LeafPeek's core."
CORE = "core"  # the core's log, as `where` is asked for it (the same name as the core's settings)
PACKAGE = Path(leafpeek.__file__).parent
MOST_KEPT = int(core_setting("log_files_kept").maximum)  # older parts a log can have, so those beyond a lowered setting are found
_told: set[Path] = set()  # logs folders whose failure has been said
_told_lock = threading.Lock()


def sizes(values: Mapping[str, Any]) -> tuple[int, int]:
    """`log_file_kb` and `log_files_kept` from the core's values, or their declared defaults where they are absent: a host that is
    not on the player's own computer has no `local` settings at all."""
    return values.get("log_file_kb", core_setting("log_file_kb").default), values.get("log_files_kept", core_setting("log_files_kept").default)


def shown(path: str | Path) -> str:
    """A path as a log writes it, with the home folder as ~."""
    path = Path(path)
    return str(Path("~") / path.relative_to(Path.home())) if path.is_relative_to(Path.home()) else str(path)


def _home_as_tilde(text: str) -> str:
    home = str(Path.home())
    return re.sub(re.escape(home) + r"(?![\w.-])", "~", text) if len(home) > 1 else text


def stamp(created: float) -> str:
    """`2026-12-08 14:03:12.345 -0500`: local time, with its offset from UTC so that logs of two computers can be put side by side."""
    when = datetime.fromtimestamp(created).astimezone()
    return f"{when:%Y-%m-%d %H:%M:%S}.{when.microsecond // 1000:03d} {when:%z}"


def started_line(what: str = "LeafPeek", short: bool = False) -> str:
    """The first line of a run: LeafPeek's version, Python's, and the operating system's, as `system_details()` describes it. `short`,
    for a player who is not at this computer: LeafPeek's version only."""
    if short:
        return f"{what} {leafpeek.__version__} started"
    from leafpeek import platform as platforms  # LeafPeek's, not Python's module of the same name

    python = ".".join(map(str, sys.version_info[:3]))
    return f"{what} {leafpeek.__version__} started, with Python {python} on {platforms.system_details()}"


class Lines(logging.Formatter):
    """`2026-12-08 14:03:12.345 -0500 WARNING engine.loop: what happened`, then any traceback on the lines after it. The part is the
    file under `leafpeek/` that wrote the line. With `plain` (a plugin's log), only the time and the text. With `hide`,
    what a player may not see of this computer is left out; the record itself stays as it was, for standard error."""

    def __init__(self, plain: bool = False, hide: Hide | None = None) -> None:
        super().__init__()
        self.plain, self.hide = plain, hide

    def format(self, record: logging.LogRecord) -> str:
        text, cut = record.getMessage(), False
        if self.hide is not None:  # before the cut below, so that no half of a path is left
            text, cut = self.hide.start(text, getattr(record, "theirs", False), READ, getattr(record, "cut", False))
        text = " ".join(text.splitlines())
        if cut or len(text) > LONGEST:
            text = text[:LONGEST] + " … (cut)"
        if not self.plain:
            text = f"{record.levelname} {self._part(record)}: {text}"
        text = f"{stamp(record.created)} {text}"
        if self.hide is not None:
            return text + self._hidden_trace(record)
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            text += "\n" + record.exc_text
        if record.stack_info:
            text += "\n" + self.formatStack(record.stack_info)
        return _home_as_tilde(text)

    def _hidden_trace(self, record: logging.LogRecord) -> str:
        """The traceback, cleaned. It is never kept in the record: Python's formatters reuse what is there, and standard error's must be whole."""
        trace = record.exc_text or (self.formatException(record.exc_info) if record.exc_info else "")
        stack = self.formatStack(record.stack_info) if record.stack_info else ""
        return "".join("\n" + self.hide(part, longest=TRACE) for part in (trace, stack) if part)

    @staticmethod
    def _part(record: logging.LogRecord) -> str:
        path = Path(record.pathname)
        return ".".join(path.relative_to(PACKAGE).with_suffix("").parts) if path.is_relative_to(PACKAGE) else record.module


def line(text: str, theirs: bool = False, cut: bool = False) -> logging.LogRecord:
    """A line for a plugin's log, which writes it after the time as it is. `theirs`: the plugin wrote it, not LeafPeek. `cut`: it was
    longer, and this is its start."""
    record = logging.LogRecord("leafpeek.plugin", logging.INFO, __file__, 0, text, None, None)
    record.theirs, record.cut = theirs, cut
    return record


class LogFile(logging.handlers.RotatingFileHandler):
    """One log, written through one lock, so that two threads never write into each other's lines and only one begins a new file.

    When renaming the full file or an older one fails (on Windows, while another program has it open), it keeps writing to the
    current file, tries again at most once a minute, and past twice the size drops lines, with one line saying so. Any other failure to write is said
    once, on standard error and in the core's log, and the lines are dropped; opening is tried again at most once a minute.
    Once closed it writes nothing more and never opens its file again, so a thread that outlives what it was writing for cannot."""

    def __init__(self, path: Path, file_kb: int, files_kept: int, plain: bool = False, group: Path | None = None, hide: Hide | None = None) -> None:
        """`group` is the logs folder it is in: a failure is said once for all the logs of one folder. `hide` cleans each line (Lines)."""
        super().__init__(path, maxBytes=file_kb * 1024, backupCount=files_kept, encoding="utf-8", errors="replace", delay=True)
        self.setFormatter(Lines(plain, hide))
        self.path = Path(path)
        self.group = group or self.path.parent
        self.clock: Callable[[], float] = time.monotonic
        self._next_try = -float("inf")  # when opening, or beginning a new file, may be tried again
        self._stuck = False  # beginning a new file failed: the current file grows on, up to twice the size
        self._dropping = False  # past twice the size: said once in the file
        self._shut = False  # closed on purpose: nothing more is written (not the standard library's own `_closed`)

    def rename(self, source: str, target: str) -> None:
        os.replace(source, target)

    def close(self) -> None:
        with self.lock:  # the lock `handle` holds around `emit`, so no line is half written when it closes
            self._shut = True
            super().close()

    def emit(self, record: logging.LogRecord) -> None:
        if self._shut:
            return
        try:
            text = self.format(record) + "\n"
        except Exception:  # a wrong message: the standard way of saying so
            self.handleError(record)
            return
        size, now = len(text.encode("utf-8", "replace")), self.clock()
        try:
            if self.stream is None:
                if now < self._next_try:
                    return
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.stream = self._open()
            if self.stream.tell() and self.stream.tell() + size > self.maxBytes and (not self._stuck or now >= self._next_try):
                self._begin(now)
            if self._stuck and self.stream.tell() + size > 2 * self.maxBytes:
                if not self._dropping:
                    self._dropping = True
                    self.stream.write(f"{stamp(time.time())} LeafPeek: this log cannot begin a new file, so its lines are dropped until it can\n")
                    self.stream.flush()
                return
            self.stream.write(text)
            self.stream.flush()
        except Exception as error:
            if self.stream is not None:
                with contextlib.suppress(Exception):
                    self.stream.close()
            self.stream, self._next_try = None, now + RETRY
            self._say_once(f"the log {shown(self.path)} cannot be written ({type(error).__name__}: {error}); its lines are dropped until it can")

    def _begin(self, now: float) -> None:
        """The current file becomes `.1`, and a new one is begun; or, with no older files kept, the current one is emptied."""
        self.stream.close()
        self.stream = None
        try:
            if self.backupCount:
                self._move_along()
        except OSError as error:
            self._stuck, self._next_try = True, now + RETRY
            self.stream = self._open()
            self._say_once(f"the log {shown(self.path)} cannot begin a new file ({type(error).__name__}: {error}); it grows to twice its size, "
                           "then its lines are dropped until it can")
            return
        self._stuck = self._dropping = False
        self.stream = open(self.baseFilename, "w" if not self.backupCount else "a", encoding="utf-8", errors="replace")

    def _move_along(self) -> None:
        """The current file becomes `.1`, by way of `.moving`. A failure partway through puts `.moving` back as the current file, so
        that no line is lost and writing goes on in it; if even that fails, `.moving` is left, and the next move finishes it first."""
        base = self.baseFilename
        moving = base + ".moving"
        if os.path.exists(moving):  # left by a move that stopped partway: its lines are older, and it is never written over
            self._move_up(moving)
        self.rename(base, moving)  # first, so that nothing else moves when the current file cannot
        try:
            self._move_up(moving)
        except OSError:
            with contextlib.suppress(OSError):
                self.rename(moving, base)
            raise

    def _move_up(self, moving: str) -> None:
        """The older files move up one, and `moving` becomes `.1`."""
        base = self.baseFilename
        for number in range(MOST_KEPT, self.backupCount, -1):  # any beyond those kept, after the setting was lowered
            with contextlib.suppress(FileNotFoundError):
                os.remove(f"{base}.{number}")
        for number in range(self.backupCount - 1, 0, -1):
            if os.path.exists(f"{base}.{number}"):
                self.rename(f"{base}.{number}", f"{base}.{number + 1}")  # over the oldest
        self.rename(moving, base + ".1")

    def _say_once(self, text: str) -> None:
        with _told_lock:
            if self.group in _told:
                return
            _told.add(self.group)
        with contextlib.suppress(Exception):
            print(text, file=sys.stderr, flush=True)
        if log.hasHandlers():  # with no handler at all, Python's last-resort handler would print it a second time
            log.warning("%s", text, extra={"printed": True})  # in the core's log, if that still works; not printed a second time


class ToStandardError(logging.StreamHandler):
    """Warnings and errors on standard error, as it is at each line, as Python prints them when a program sets up no logging. A line
    that was already printed (`printed`) is not printed again."""

    def __init__(self) -> None:
        super().__init__()
        self.setLevel(logging.WARNING)
        self.addFilter(lambda record: not getattr(record, "printed", False))

    @property
    def stream(self) -> Any:
        return sys.stderr

    @stream.setter
    def stream(self, value: Any) -> None:
        pass


_STANDARD_ERROR = ToStandardError()
_attached = 0
_level = logging.NOTSET
_attach_lock = threading.Lock()


def _prints_warnings() -> bool:
    """Whether the program's own logging already prints on standard error, as `leafpeek host-process`'s does."""
    return any(isinstance(h, logging.StreamHandler) and h.stream in (sys.stderr, sys.__stderr__) for h in logging.getLogger().handlers)


def attach(handler: logging.Handler) -> Callable[[], None]:
    """Sends what is logged to the `leafpeek` logger, from information up, to `handler`, and warnings and errors to standard error as
    before. Returns what undoes it and closes the handler."""
    global _attached, _level
    logger = logging.getLogger("leafpeek")
    with _attach_lock:
        if _attached == 0:
            _level = logger.level
            logger.setLevel(logging.INFO)
            if not _prints_warnings():
                logger.addHandler(_STANDARD_ERROR)
        _attached += 1
        logger.addHandler(handler)

    def detach() -> None:
        global _attached
        with _attach_lock:
            if handler not in logger.handlers:
                return
            logger.removeHandler(handler)
            _attached -= 1
            if _attached == 0:
                logger.removeHandler(_STANDARD_ERROR)
                logger.setLevel(_level)
        handler.close()

    return detach


def catch_uncaught() -> None:
    """Logs an error that nothing caught, in the main program or in a thread, with its traceback. The `leafpeek` logger prints it on
    standard error too, so the previous hook is called only for Ctrl+C."""
    if getattr(sys.excepthook, "leafpeek", False):
        return
    before = sys.excepthook

    def in_main(kind: type[BaseException], error: BaseException, trace: Any) -> None:
        if issubclass(kind, KeyboardInterrupt):
            before(kind, error, trace)
        else:
            log.critical("an error was not caught", exc_info=(kind, error, trace))

    def in_thread(args: threading.ExceptHookArgs) -> None:
        if args.exc_type is not SystemExit:
            name = args.thread.name if args.thread is not None else "a thread"
            log.critical("an error was not caught in %s", name, exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    in_main.leafpeek = True  # type: ignore[attr-defined]
    sys.excepthook, threading.excepthook = in_main, in_thread


def where(owner: str, host: Any = None) -> tuple[Path | None, str]:
    """What "Open logs" shows for the core (`owner` "core") or a plugin (its name). With a host in the same program: the log, or the
    logs folder while the log does not exist yet, and no text. With none (the core runs somewhere else): no path, and the text to show.
    ValueError for a name that is not a plain one: it becomes part of a path, and `../../other` would lead out of the logs folder.
    A colon misleads on Windows: joined to a folder on drive C, `c:x` is only `x`, and `x:y` names a second content of the file `x`."""
    if host is None:
        return None, ELSEWHERE
    folder = Path(host.folder) / "logs"
    plugins = folder / "plugins"
    file = folder / "core.log" if owner == CORE else plugins / f"{owner}.log"
    if owner != CORE and (owner in ("", ".", "..") or ":" in owner or file.parent != plugins):
        raise ValueError(f"{owner!r} is not the name of a plugin")
    return (file if file.exists() else folder), ""
