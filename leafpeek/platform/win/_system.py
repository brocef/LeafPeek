"""The Windows system functions the platform layer calls, declared through ctypes (spec decisions 2 to 4).

Each library's declarations are built on the first call of its function and kept, so importing this module touches nothing
on any computer. Every function here asks about a window or the screen; none sends anything to a window.
"""

from __future__ import annotations

import ctypes
import functools
from ctypes import wintypes

# DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2: every size and position the thread is told is in physical pixels.
PER_MONITOR_AWARE_V2 = -4
DWMWA_EXTENDED_FRAME_BOUNDS = 9  # the visible window, without its invisible resize border
DWMWA_CLOAKED = 14  # non-zero when Windows keeps the window but draws it on no screen
MONITOR_DEFAULTTONULL = 0


@functools.cache
def enum_windows_proc():
    """The callback type EnumWindows takes. Built on first use: ctypes.WINFUNCTYPE exists only on Windows."""
    return ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _declare(function, result, *arguments):
    function.restype = result
    function.argtypes = list(arguments)
    return function


@functools.cache
def user32():
    lib = ctypes.WinDLL("user32", use_last_error=True)
    handle, rect_p, point_p = wintypes.HWND, ctypes.POINTER(wintypes.RECT), ctypes.POINTER(wintypes.POINT)
    _declare(lib.SetProcessDpiAwarenessContext, wintypes.BOOL, ctypes.c_void_p)
    _declare(lib.SetThreadDpiAwarenessContext, ctypes.c_void_p, ctypes.c_void_p)
    _declare(lib.EnumWindows, wintypes.BOOL, enum_windows_proc(), wintypes.LPARAM)
    _declare(lib.GetClassNameW, ctypes.c_int, handle, wintypes.LPWSTR, ctypes.c_int)
    # Reads the title Windows keeps for the window. It never sends the window a message, unlike the usual function for a
    # window's title, which may send another program's window WM_GETTEXT and is on the rules check's list.
    _declare(lib.InternalGetWindowText, ctypes.c_int, handle, wintypes.LPWSTR, ctypes.c_int)
    _declare(lib.IsWindow, wintypes.BOOL, handle)
    _declare(lib.IsWindowVisible, wintypes.BOOL, handle)
    _declare(lib.IsIconic, wintypes.BOOL, handle)
    _declare(lib.GetClientRect, wintypes.BOOL, handle, rect_p)
    _declare(lib.ClientToScreen, wintypes.BOOL, handle, point_p)
    _declare(lib.MonitorFromRect, wintypes.HMONITOR, rect_p, wintypes.DWORD)
    # The window above or below another in the z-order, and a window's extended style (part 3, the overlay's stacking): both
    # read the window manager's own records of a window. Neither sends the window anything.
    _declare(lib.GetWindow, handle, handle, wintypes.UINT)
    _declare(lib.GetWindowLongPtrW, ctypes.c_ssize_t, handle, ctypes.c_int)
    # Where the mouse pointer is on the screen (the new overlay layout, "Dimming and the pointer"): it reads the pointer's place
    # and nothing else. It moves nothing and sends nothing to any window; the call that moves the pointer is on the rules check's list.
    _declare(lib.GetCursorPos, wintypes.BOOL, point_p)
    return lib


@functools.cache
def dwmapi():
    lib = ctypes.WinDLL("dwmapi")
    # The result is declared a plain number, so that a failure is a code to check, not an exception.
    _declare(lib.DwmGetWindowAttribute, ctypes.c_long, wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD)
    return lib
