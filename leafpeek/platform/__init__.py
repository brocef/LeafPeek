"""The platform layer: everything that differs between operating systems (design section 5)."""

from __future__ import annotations

import functools
import os
import platform as _platform
import re
import shlex
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from leafpeek.platform.base import Canvas, FrameSource, Opener, Permissions, Processes, StopRequests, WindowFinder


class UnsupportedPlatform(RuntimeError):
    pass


@dataclass(frozen=True)
class Platform:
    windows: WindowFinder
    frames: FrameSource
    permissions: Permissions
    overlay: Callable[[], Canvas] | None = None


def here(system: str | None = None) -> str | None:
    """The computer this is running on, as a collection task's `platform` names it: "mac" or "windows", or None for any other
    operating system. `system` is what `platform.system()` says; a test gives it."""
    return {"Darwin": "mac", "Windows": "windows"}.get(system or _platform.system())


def in_a_web_page() -> bool:
    """Whether this runs inside a web page, as LeafPeek's reader there does. Its pictures then come from the browser."""
    return sys.platform == "emscripten"


def current(system: str | None = None) -> Platform:
    """The implementation for the operating system this is running on."""
    system = system or _platform.system()
    if system == "Darwin":
        try:
            from leafpeek.platform import mac
        except ImportError as error:
            raise UnsupportedPlatform(
                f"capture on Mac needs the optional Mac packages: pip install 'leafpeek[mac]' ({error})"
            ) from error
        return mac.platform()
    if system == "Windows":
        try:
            import winrt  # noqa: F401 - only to know now, not at the first grab, that the Windows packages are missing
            from leafpeek.platform import win
        except ImportError as error:
            raise UnsupportedPlatform(
                f'capture on Windows needs the optional Windows packages: pip install -e ".[windows]" ({error})'
            ) from error
        return win.platform()
    raise UnsupportedPlatform(f"capturing the game window on {system} is not supported yet; only macOS and Windows are")


def drawing_in_memory(system: str | None = None):
    """This system's canvas drawing into memory, with no window and no game: a module with `sample_picture(shapes, size, scale)`
    (blue, green, red, alpha rows from the top) and `text_widths([(text, face, weight, size)])` in pixels at scale 1. For the
    canvases' sample sheet; None on another system. `system` is what `platform.system()` says."""
    system = system or _platform.system()
    if system == "Darwin":
        from leafpeek.platform.mac import overlay

        return overlay
    if system == "Windows":
        from leafpeek.platform.win import overlay

        return overlay
    return None


def prepare_process(system: str | None = None, setter: Callable[[], bool] | None = None) -> None:
    """What LeafPeek's own commands set for the whole process before anything else (spec decision 3): on Windows, that every
    size and position it is told is in physical pixels, so that frames have the game's own size. Called only by
    `leafpeek.cli.main()`; a program that embeds LeafPeek keeps its own setting. `setter` is for tests."""
    if (system or _platform.system()) == "Windows":
        from leafpeek.platform.win import dpi

        dpi.set_process_awareness(setter)


def may_not_read(path: Path, last: bool, system: str | None = None) -> bool:
    """Whether a file whose reading was just refused is one that the player may not read, and not one that another program has open. `last`: it was
    the last of several tries. Windows' answer is asked for only then, since it says the same for a moment while a file is being deleted.
    A file that is gone just now is not forbidden: another program may be replacing it. `system` is what `platform.system()` says; a test gives it."""
    if (system or _platform.system()) == "Windows":
        if not last:
            return False
        from leafpeek.platform.win import files

        return files.denied(path)
    if os.access(path, os.R_OK):
        return False
    try:
        os.stat(path)
    except FileNotFoundError:
        return False
    except OSError:  # its folder may not be entered
        return True
    return not os.access(path, os.R_OK)  # asked again, as it may just have come back


def opener(system: str | None = None) -> Opener | None:
    """How this system opens a file or folder for the player, or None where LeafPeek does not know how. `system` is what
    `platform.system()` says; a test gives it. Needs no capture package."""
    system = system or _platform.system()
    if system == "Darwin":
        from leafpeek.platform.mac.desktop import MacOpener

        return MacOpener()
    if system == "Windows":
        from leafpeek.platform.win.desktop import WinOpener

        return WinOpener()
    return None


@functools.cache
def processes() -> Processes:
    """Starting programs, each with everything it starts (design section 5). Needs no capture package, so host-process can start
    plugins on a computer without the game, a Linux server included."""
    if os.name == "nt":
        from leafpeek.platform.win.processes import WinProcesses

        return WinProcesses()
    from leafpeek.platform.posix import PosixProcesses

    return PosixProcesses()


@functools.cache
def stop_requests() -> StopRequests:
    """Every way this system asks this program to stop (design section 5)."""
    if os.name == "nt":
        from leafpeek.platform.win.processes import WinStopRequests

        return WinStopRequests()
    from leafpeek.platform.posix import PosixStopRequests

    return PosixStopRequests()


def system_name(system: str | None = None) -> str:
    """The system's short name: `here()` ("mac" or "windows"), or the system's own name in lower case ("linux")."""
    system = system or _platform.system()
    return here(system) or system.lower()


def system_details(system: str | None = None) -> str:
    """The system's name, version and processor as a person reads them: "macOS 26.1 (arm64)" on a Mac, "Windows-11 (AMD64)" on
    Windows. The one way LeafPeek describes the system, in its log and in recordings."""
    if (system or _platform.system()) == "Darwin":
        return f"macOS {_platform.mac_ver()[0]} ({_platform.machine()})"
    return f"{_platform.platform(terse=True)} ({_platform.machine()})"


def command_line(words: Sequence[str], system: str | None = None, **variables: str) -> str:
    """These words as one line a person can copy into this system's terminal (PowerShell on Windows), quoted as it reads them.
    `variables` are environment variables the line sets for that command alone. `system` is what `platform.system()` says; a test
    gives it.

    Not handled: Windows PowerShell 5.1 gives a program a wrong word, however it is quoted, when the word holds a double quote,
    or holds a space and ends in a backslash; and it leaves out an empty word."""
    if (system or _platform.system()) != "Windows":
        return " ".join([*(f"{name}={shlex.quote(value)}" for name, value in variables.items()), shlex.join(words)])

    def quoted(text: str) -> str:  # nothing is expanded between single quotes; PowerShell takes the curly ones for them too
        return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", text) + "'"

    # A plain word stays as it is. "&" runs a program whose path is quoted.
    line = " ".join(["&", *(word if re.fullmatch("-{0,2}[A-Za-z][A-Za-z0-9_-]*", word) else quoted(word) for word in words)])
    if not variables:
        return line
    # PowerShell sets a variable for the whole window, so the line puts back what was there ($null, when there was none, takes it
    # away), also when the command is stopped with Ctrl+C.
    kept = "".join(f"$old_{name} = $env:{name}; " for name in variables)
    given = "".join(f"$env:{name} = {quoted(value)}; " for name, value in variables.items())
    back = "; ".join(f"$env:{name} = $old_{name}" for name in variables)
    return f"{kept}try {{ {given}{line} }} finally {{ {back} }}"


def reuse_closing_ports(system: str | None = None) -> bool:
    """Whether a server on this computer may set `SO_REUSEADDR`. On a Mac it only lets a port left closing by an earlier run be
    used again, which is wanted. On Windows it would let a second program bind a port another is already listening on, so that
    two LeafPeeks share one without a word: there it is not set, and `bind_alone` is used instead. `system` is what
    `platform.system()` says; a test gives it."""
    return (system or _platform.system()) != "Windows"


def bind_alone(sock, system: str | None = None) -> None:  # noqa: ANN001 - a socket.socket, imported only on Windows
    """Before `sock` is bound: on Windows, takes its port for this socket alone (`SO_EXCLUSIVEADDRUSE`), so that binding fails
    while another program listens on it. Elsewhere it does nothing, since binding fails there anyway."""
    if (system or _platform.system()) == "Windows":
        import socket

        sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
