"""Opens a place on this computer when the player clicks a button of the settings window: a file shown in the file browser, a
folder, a file in a text editor, or a web address in the browser.

It starts the player's own programs (Finder, Explorer, a text editor, the browser), on the player's click, and touches neither the
game nor its files (design section 2). It never stops the overlay: a program is started and left, and a thread waits a little for
its answer. Nothing a program prints reaches the overlay's own streams, which carry views and messages for `leafpeek overlay`.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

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


def _start(command: list[str] | str) -> Any:
    """Starts a program with no shell, its standard input empty and its output kept from the overlay's own."""
    return subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


_startfile = getattr(os, "startfile", None)  # Windows only


def open(target: Target, report: Callable[[str], object], system: str | None = None) -> None:  # noqa: A001 - the module's verb
    """Opens the target, and returns at once. What went wrong is logged and given to `report`, from this thread or a waiting one,
    so `report` must be safe to call from any thread (a queue's `put`). Success says nothing: the program opened is the answer."""
    try:
        problem = _open(target, report, sys.platform if system is None else system)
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


def _open(target: Target, report: Callable[[str], object], system: str) -> str:
    """Starts the program, and answers what to report at once (empty when nothing)."""
    if system not in ("darwin", "win32"):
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
    if system == "darwin":
        command = {"show": ["open", "-R", where], "folder": ["open", where], "edit": ["open", "-t", where], "web": ["open", where]}[target.kind]
        return _run(command, report, checked=True)
    if target.kind == "show":
        # Explorer does not read its arguments the standard way: one command line, with the path in quotes, which a Windows path
        # cannot contain. Its exit code is 1 even when it worked.
        return _run(f'explorer /select,"{where}"', report, checked=False)
    if _startfile is None:
        return UNSUPPORTED
    try:
        _startfile(where)
        return ""
    except OSError as error:
        if target.kind == "edit":  # no program is set for .yaml
            return _run(["notepad.exe", where], report, checked=False)
        return f"{_shown(target)} could not be opened: {error.strerror or error}"


def _run(command: list[str] | str, report: Callable[[str], object], checked: bool) -> str:
    try:
        process = _start(command)
    except OSError as error:
        name = command[0] if isinstance(command, list) else command.split()[0]
        return f"{name} could not be started: {error.strerror or error}"
    threading.Thread(target=_wait, args=(process, report, checked), name=THREAD, daemon=True).start()
    return ""


def _wait(process: Any, report: Callable[[str], object], checked: bool) -> None:
    """On its own thread. A program still running after `WAIT` seconds is left running, and nothing is said."""
    try:
        output, _ = process.communicate(timeout=WAIT)
    except subprocess.TimeoutExpired:
        return
    except Exception:  # nothing here may reach the overlay
        log.exception("waiting for a program that was opened failed")
        return
    if checked and process.returncode != 0:
        lines = (output or b"").decode("utf-8", "replace").strip().splitlines()
        _tell(lines[0].strip() if lines else f"open stopped with code {process.returncode}", report)
