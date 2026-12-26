"""Why Windows refused to open one of LeafPeek's own files. Python tells only that it did.

Asked with the function that Python's own `open` ends in, for reading, and letting every other program go on with the file."""

from __future__ import annotations

import ctypes
import functools
from ctypes import wintypes
from pathlib import Path

GENERIC_READ, SHARE_ALL, OPEN_EXISTING = 0x80000000, 7, 3
ACCESS_DENIED = 5  # the player may not read it; 32, a sharing violation, says that another program has it open


@functools.cache
def _kernel32():
    lib = ctypes.WinDLL("kernel32", use_last_error=True)
    lib.CreateFileW.restype = wintypes.HANDLE
    lib.CreateFileW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    lib.CloseHandle.restype, lib.CloseHandle.argtypes = wintypes.BOOL, (wintypes.HANDLE,)
    return lib


def denied(path: Path) -> bool:
    """Whether Windows refuses the file because the player may not read it. Also true for a moment while a file is being deleted."""
    lib = _kernel32()
    handle = lib.CreateFileW(str(path), GENERIC_READ, SHARE_ALL, None, OPEN_EXISTING, 0, None)
    if handle != wintypes.HANDLE(-1).value:
        lib.CloseHandle(handle)
        return False
    return ctypes.get_last_error() == ACCESS_DENIED
