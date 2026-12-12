"""Opens a place on this computer when the player clicks a button of the settings window: a file shown in the file browser, a
folder, a file in a text editor, or a web address in the browser.

It starts the player's own programs (Finder, Explorer, a text editor, the browser), on the player's click, and touches neither the
game nor its files (design section 2). It never stops the overlay: a program is started and left, and a thread waits a little for
its answer. Nothing a program prints reaches the overlay's own streams, which carry views and messages for `leafpeek overlay`.
"""

from __future__ import annotations

import logging
import subprocess
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from leafpeek import platform
from leafpeek.host import logs

log = logging.getLogger("leafpeek")
KINDS = ("show", "folder", "edit", "web")
WAIT = 10.0  # seconds a thread waits for a program's answer; after that it stops waiting and says nothing
THREAD = "leafpeek opening"  # the waiting threads' name
UNSUPPORTED = "Opening files is not supported on this system yet."


@dataclass(frozen=True)
class Target:
    """What a button opens. `kind` is "show" (a file, selected in the file browser), "folder", "edit" (a file, in a text editor) or
    "web" (an address in the browser); `where` is an absolute path as text, or the address. `missing` is what to say when the file
    or folder does not exist (empty: "<path> does not exist"); `make` lets a folder of LeafPeek's own be made first."""

    kind: str
    where: str
    missing: str = ""
    make: bool = False

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"a target is one of {', '.join(KINDS)}, not {self.kind!r}")


class CouldNotStart(Exception):
    """A program could not be started. Not an OSError, so that it passes through an `Opener` untouched and is told apart from
    the system failing to open the place."""

    def __init__(self, name: str, reason: object) -> None:
        super().__init__(f"{name} could not be started: {reason}")
        self.name, self.reason = name, reason


def _start(command: Sequence[str] | str) -> Any:
    """Starts a program with no shell, its standard input empty and its output kept from the overlay's own. It is the player's:
    detached, so ending LeafPeek never closes it (an editor with unsaved changes). On Windows, if the job LeafPeek itself
    was started in does not let programs leave it, the program stays in that job and ends with it, if that job ends its
    programs (a warning in the log says so)."""
    try:
        return platform.processes().start(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                          detached=True)
    except OSError as error:
        name = command.split()[0] if isinstance(command, str) else command[0]
        raise CouldNotStart(name, error.strerror or error) from error


def open(target: Target, report: Callable[[str], object], system: str | None = None) -> None:  # noqa: A001 - the module's verb
    """Opens the target, and returns at once. What went wrong is logged and given to `report`, from this thread or a waiting one,
    so `report` must be safe to call from any thread (a queue's `put`). Success says nothing: the program opened is the answer.
    `system` is what `platform.system()` says ("Darwin", "Windows"); a test gives it."""
    try:
        problem = _open(target, report, system)
    except Exception as error:  # nothing here may end the overlay
        log.exception("opening a place failed")
        problem = f"{_shown(target)} could not be opened: {error}"
    if problem:
        _tell(problem, report)


def _tell(text: str, report: Callable[[str], object]) -> None:
    log.warning("could not open a place: %s", text)
    report(text)


def _shown(target: Target) -> str:
    return target.where if target.kind == "web" else logs.shown(target.where)


def _exists(target: Target) -> bool:
    path = Path(target.where)
    return path.is_dir() if target.kind == "folder" else path.is_file()


def _open(target: Target, report: Callable[[str], object], system: str | None) -> str:
    """Starts the program, and answers what to report at once (empty when nothing)."""
    opener = platform.opener(system)
    if opener is None:
        return UNSUPPORTED
    where = target.where
    if target.kind != "web":
        if target.kind == "folder" and target.make:
            try:
                Path(where).mkdir(parents=True, exist_ok=True)
            except OSError as error:
                return f"{_shown(target)} could not be made: {error.strerror or error}"
        if not _exists(target):
            return target.missing or f"{_shown(target)} does not exist"
    try:
        started = opener.open(target.kind, where, _start)
    except CouldNotStart as error:
        return str(error)
    except OSError as error:
        return f"{_shown(target)} could not be opened: {error.strerror or error}"
    if started is not None:
        threading.Thread(target=_wait, args=(started.process, report, started.checked), name=THREAD, daemon=True).start()
    return ""


def _read(process: Any, output: list[bytes]) -> None:
    """On a thread of its own: the program's output until it closes it. A program that keeps it open while it runs (Notepad
    holds it) keeps only this thread, which ends with it."""
    try:
        output.append(process.stdout.read())
        process.stdout.close()
    except Exception:  # nothing here may reach the overlay
        log.exception("reading what a program that was opened printed failed")


def _wait(process: Any, report: Callable[[str], object], checked: bool) -> None:
    """On its own thread. A program still running after `WAIT` seconds is left running, and nothing is said."""
    output: list[bytes] = []
    try:
        begun = time.monotonic()
        reader = threading.Thread(target=_read, args=(process, output), name=THREAD, daemon=True)
        reader.start()
        reader.join(WAIT)
        code = process.wait(max(0.0, WAIT - (time.monotonic() - begun)))
    except Exception:  # nothing here may reach the overlay
        log.exception("waiting for a program that was opened failed")
        return
    if code is None:
        return
    if checked and code != 0:
        lines = (output[0] if output else b"").decode("utf-8", "replace").strip().splitlines()
        _tell(lines[0].strip() if lines else f"open stopped with code {code}", report)
