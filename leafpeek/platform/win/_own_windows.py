"""The Windows functions that make or change a window, or draw into memory, declared through ctypes (part 3, spec decision 1;
review 1, finding 9).

Kept apart from `_system.py`, whose promise is that every function there only asks about a window or the screen. Every function
here that changes a window is called only with windows the overlay's canvas made itself, and only through `WinCanvas._act`, which
refuses any other window and the game's in any argument (tests/test_win_act_only.py keeps it so). Declarations are built on the
first call and kept, so importing this module touches nothing on any computer.
"""

from __future__ import annotations

import ctypes
import functools
from ctypes import wintypes

LRESULT = ctypes.c_ssize_t


def _declare(function, result, *arguments):
    function.restype = result
    function.argtypes = list(arguments)
    return function


@functools.cache
def window_procedure():
    """The callback type of a window procedure. Built on first use: ctypes.WINFUNCTYPE exists only on Windows."""
    return ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


@functools.cache
def structures():
    """WNDCLASSEXW (which holds a window procedure, so it is built on first use too), BLENDFUNCTION, BITMAPINFOHEADER and
    TEXTMETRICW."""

    class WNDCLASSEXW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("style", wintypes.UINT), ("lpfnWndProc", window_procedure()),
                    ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE),
                    ("hIcon", wintypes.HICON), ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                    ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HICON)]

    return WNDCLASSEXW, BLENDFUNCTION, BITMAPINFOHEADER, TEXTMETRICW


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte), ("SourceConstantAlpha", ctypes.c_ubyte),
                ("AlphaFormat", ctypes.c_ubyte)]


class BITMAPINFOHEADER(ctypes.Structure):
    """A 32-bit bitmap needs no colour table, so this header alone is the BITMAPINFO that CreateDIBSection takes."""

    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


class TEXTMETRICW(ctypes.Structure):
    """A font's measures, as GetTextMetricsW gives them: its ascent and descent place letters of two fonts on one baseline."""

    _fields_ = [("tmHeight", wintypes.LONG), ("tmAscent", wintypes.LONG), ("tmDescent", wintypes.LONG),
                ("tmInternalLeading", wintypes.LONG), ("tmExternalLeading", wintypes.LONG), ("tmAveCharWidth", wintypes.LONG),
                ("tmMaxCharWidth", wintypes.LONG), ("tmWeight", wintypes.LONG), ("tmOverhang", wintypes.LONG),
                ("tmDigitizedAspectX", wintypes.LONG), ("tmDigitizedAspectY", wintypes.LONG), ("tmFirstChar", wintypes.WCHAR),
                ("tmLastChar", wintypes.WCHAR), ("tmDefaultChar", wintypes.WCHAR), ("tmBreakChar", wintypes.WCHAR),
                ("tmItalic", ctypes.c_ubyte), ("tmUnderlined", ctypes.c_ubyte), ("tmStruckOut", ctypes.c_ubyte),
                ("tmPitchAndFamily", ctypes.c_ubyte), ("tmCharSet", ctypes.c_ubyte)]


class UPDATELAYEREDWINDOWINFO(ctypes.Structure):
    """UpdateLayeredWindow's arguments, with `prcDirty`: the part of the bitmap that changed, which alone Windows takes."""

    _fields_ = [("cbSize", wintypes.DWORD), ("hdcDst", wintypes.HDC), ("pptDst", ctypes.POINTER(wintypes.POINT)),
                ("psize", ctypes.POINTER(wintypes.SIZE)), ("hdcSrc", wintypes.HDC), ("pptSrc", ctypes.POINTER(wintypes.POINT)),
                ("crKey", wintypes.COLORREF), ("pblend", ctypes.POINTER(BLENDFUNCTION)), ("dwFlags", wintypes.DWORD),
                ("prcDirty", ctypes.POINTER(wintypes.RECT))]


@functools.cache
def own_windows():
    """user32's functions for the canvas's own windows: register their class, make, place, show, update and destroy them, take
    and release the mouse, and the message pump that hands their messages to their window procedure."""
    lib = ctypes.WinDLL("user32", use_last_error=True)  # an object of its own: _system's declarations stay as they are
    window, point_p, msg_p = wintypes.HWND, ctypes.POINTER(wintypes.POINT), ctypes.POINTER(wintypes.MSG)
    window_class = structures()[0]
    _declare(lib.RegisterClassExW, wintypes.ATOM, ctypes.POINTER(window_class))
    _declare(lib.UnregisterClassW, wintypes.BOOL, wintypes.LPCWSTR, wintypes.HINSTANCE)
    _declare(lib.CreateWindowExW, window, wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int,
             ctypes.c_int, ctypes.c_int, ctypes.c_int, window, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID)
    _declare(lib.DestroyWindow, wintypes.BOOL, window)
    _declare(lib.DefWindowProcW, LRESULT, window, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    _declare(lib.ShowWindow, wintypes.BOOL, window, ctypes.c_int)
    _declare(lib.SetWindowPos, wintypes.BOOL, window, window, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT)
    _declare(lib.UpdateLayeredWindowIndirect, wintypes.BOOL, window, ctypes.POINTER(UPDATELAYEREDWINDOWINFO))
    _declare(lib.SetCapture, window, window)
    _declare(lib.ReleaseCapture, wintypes.BOOL)
    _declare(lib.GetMessagePos, wintypes.DWORD)
    _declare(lib.MsgWaitForMultipleObjects, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD,
             wintypes.DWORD)
    _declare(lib.PeekMessageW, wintypes.BOOL, msg_p, window, wintypes.UINT, wintypes.UINT, wintypes.UINT)
    _declare(lib.TranslateMessage, wintypes.BOOL, msg_p)
    _declare(lib.DispatchMessageW, LRESULT, msg_p)
    # Only to put back a quit the pump took from its own thread's queue. It posts to the calling thread's own queue alone, so it
    # never reaches another program.
    _declare(lib.PostQuitMessage, None, ctypes.c_int)
    _declare(lib.LoadCursorW, wintypes.HANDLE, wintypes.HINSTANCE, ctypes.c_void_p)
    return lib


@functools.cache
def gdi32():
    """GDI's functions for drawing text into memory: fonts, drawing contexts and DIB sections (bitmaps NumPy can read). Each works on
    a drawing context of LeafPeek's own in memory, never on a window."""
    lib = ctypes.WinDLL("gdi32", use_last_error=True)
    dc, dword = wintypes.HDC, wintypes.DWORD
    _declare(lib.CreateCompatibleDC, dc, dc)
    _declare(lib.DeleteDC, wintypes.BOOL, dc)
    _declare(lib.CreateDIBSection, wintypes.HBITMAP, dc, ctypes.POINTER(BITMAPINFOHEADER), wintypes.UINT,
             ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, dword)
    _declare(lib.SelectObject, wintypes.HGDIOBJ, dc, wintypes.HGDIOBJ)
    _declare(lib.DeleteObject, wintypes.BOOL, wintypes.HGDIOBJ)
    _declare(lib.CreateFontW, wintypes.HFONT, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, dword, dword,
             dword, dword, dword, dword, dword, dword, wintypes.LPCWSTR)
    _declare(lib.SetTextColor, wintypes.COLORREF, dc, wintypes.COLORREF)
    _declare(lib.SetBkMode, ctypes.c_int, dc, ctypes.c_int)
    _declare(lib.TextOutW, wintypes.BOOL, dc, ctypes.c_int, ctypes.c_int, wintypes.LPCWSTR, ctypes.c_int)
    _declare(lib.GetTextExtentPoint32W, wintypes.BOOL, dc, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.SIZE))
    # Which letters the selected font itself has (not those GDI's font linking borrows), its ascent and descent, and which face
    # GDI chose for it (asked only by tests/test_win_text.py).
    _declare(lib.GetGlyphIndicesW, dword, dc, wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.WORD), dword)
    _declare(lib.GetTextMetricsW, wintypes.BOOL, dc, ctypes.POINTER(TEXTMETRICW))
    _declare(lib.GetTextFaceW, ctypes.c_int, dc, ctypes.c_int, wintypes.LPWSTR)
    return lib


@functools.cache
def kernel32():
    lib = ctypes.WinDLL("kernel32", use_last_error=True)
    _declare(lib.GetModuleHandleW, wintypes.HMODULE, wintypes.LPCWSTR)
    return lib
