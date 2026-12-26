"""A file that another program has open for a moment, as Windows refuses it then, made up on any system or held by Windows itself."""

from __future__ import annotations

import contextlib
import errno
import os
from collections.abc import Iterator
from pathlib import Path


class Held:
    """While `on`, each reading of `file` through `Path` is refused; with `times`, only that many. `asked` counts the readings refused."""

    def __init__(self, monkeypatch, file: Path, times: float = float("inf")) -> None:
        self.on, self.asked, self.times = True, 0, times
        for name in ("read_bytes", "read_text"):
            monkeypatch.setattr(Path, name, self._refusing(getattr(Path, name), file))

    def _refusing(self, real, file: Path):
        def read(path, *given, **more):
            if path == file and self.on and self.asked < self.times:
                self.asked += 1
                raise PermissionError(errno.EACCES, "Permission denied", str(path))
            return real(path, *given, **more)
        return read


@contextlib.contextmanager
def held_by_windows(file: Path) -> Iterator[None]:
    """Opens the file so that nobody else can open it, move it or write over it. Only on Windows."""
    assert os.name == "nt"
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateFileW.restype, kernel32.CloseHandle.argtypes = wintypes.HANDLE, (wintypes.HANDLE,)
    read, nobody_else, existing = 0x80000000, 0, 3
    handle = kernel32.CreateFileW(str(file), wintypes.DWORD(read), nobody_else, None, existing, 0, None)
    assert handle != wintypes.HANDLE(-1).value, ctypes.get_last_error()
    try:
        yield
    finally:
        kernel32.CloseHandle(handle)
