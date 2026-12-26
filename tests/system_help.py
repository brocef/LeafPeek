"""Helpers the tests need that differ by system (spec decisions 3 and 5 of "LeafPeek's tests pass on Windows").

`alive` exists only for programs the tests themselves started, known by the number they wrote in a file: LeafPeek's own
`Child.running()` answers for programs LeafPeek started. It is not in leafpeek/, because a framework function that asks about any
process by number is what the rules of design section 2 keep out. This is the one file under tests/ that may use `os.kill`.
"""

from __future__ import annotations

import contextlib
import functools
import os
import stat
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest


def alive(pid: int) -> bool:
    """Whether the process with this number still runs. On POSIX it is only asked, never signalled (signal 0). On Windows signal 0
    would be Ctrl+C to the whole console, so `tasklist` is asked instead; every program the tests start this way is Python, so a
    number Windows has since given to another program reads as not running."""
    if os.name == "nt":
        listed = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FI", "IMAGENAME eq python.exe", "/FO", "CSV", "/NH"],
                                capture_output=True, timeout=30).stdout.decode("utf-8", "replace")
        return f'"{pid}"' in listed
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:  # it runs, as another user
        return True
    return True


@functools.cache
def _user_sid() -> str:
    """The Windows security identifier of the user running the tests, as `whoami` gives it."""
    line = subprocess.run(["whoami", "/user", "/fo", "csv", "/nh"], capture_output=True, timeout=30, check=True).stdout
    return line.decode("utf-8", "replace").strip().split(",")[-1].strip('"')


@contextlib.contextmanager
def unreadable(path: Path) -> Iterator[Path]:
    """The player may not read this file while the block runs; it can still be renamed."""
    path = Path(path)
    if os.name == "nt":
        sid = _user_sid()
        subprocess.run(["icacls", str(path), "/deny", f"*{sid}:(RD)"], capture_output=True, timeout=30, check=True)
        try:
            yield path
        finally:
            subprocess.run(["icacls", str(path), "/remove:d", f"*{sid}"], capture_output=True, timeout=30, check=True)
        return
    if os.geteuid() == 0:
        pytest.skip("run as root, who may read anything")
    before = path.stat().st_mode
    path.chmod(0)
    try:
        yield path
    finally:
        path.chmod(stat.S_IMODE(before))


@contextlib.contextmanager
def unwritable(path: Path) -> Iterator[Path]:
    """Makes an existing folder or file unwritable while the block runs, then puts it back (spec decision 5, E).

    On POSIX, with `chmod`: a folder can then be read and entered but nothing made in it, a file only read; skipped when the tests
    run as root, who may write anyway. On Windows, where `chmod` sets only the read-only flag and does not stop writing into a
    folder: an access-control entry denying the user only the rights writing needs (WD: write data or add a file; AD: append
    data or add a folder), for the place itself only, so files already inside a folder can still be read and rewritten. A deny
    entry stops administrators too."""
    path = Path(path)
    if os.name == "nt":
        sid = _user_sid()
        subprocess.run(["icacls", str(path), "/deny", f"*{sid}:(WD,AD)"], capture_output=True, timeout=30, check=True)
        try:
            yield path
        finally:
            subprocess.run(["icacls", str(path), "/remove:d", f"*{sid}"], capture_output=True, timeout=30, check=True)
        return
    if os.geteuid() == 0:
        pytest.skip("run as root, who may write anywhere")
    before = path.stat().st_mode
    path.chmod(stat.S_IRUSR | stat.S_IXUSR if path.is_dir() else stat.S_IRUSR)
    try:
        yield path
    finally:
        path.chmod(stat.S_IMODE(before))
