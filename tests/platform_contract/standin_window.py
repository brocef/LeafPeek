"""A stand-in for the game for the overlay's live checks on Windows (part 3, plan step 1). Run as its own program, so it lives in
another process, as the game does:

    python tests/platform_contract/standin_window.py [--owned]

It makes a 1000 x 700 window of class `LeafPeekStandIn`, its inside one colour, and on request a second "cover" window of class
`LeafPeekStandInCover` of the same program (spec decision 3: the window above the game may be another window of the game's own
program), owned by the main window with `--owned`, as a game's own dialog may be. A third, "top", of class
`LeafPeekStandInTop`, is topmost, as another program's always-on-top window. Every window procedure records every message it
receives, with the time and which window got it, so a test can show that the overlay sends none of them anything.

Two threads. The window thread makes the windows and runs their message loop, so a message another program sends is taken as
soon as it arrives. The reader thread reads one command a line on standard input, hands it to the window thread with a `WM_APP`
message to the main window, waits for the answer and writes it on standard output, one line. Messages the window thread
receives while it carries out a command (the `WM_APP` itself, and everything waiting when the command ends, collected until the
queue is empty) are the stand-in's own doing: they are marked "own" and left out of the log.

It places itself away from the mouse pointer (a question, `GetCursorPos`), so the mouse sends it nothing, and it is never
activated: shown with `SW_SHOWNOACTIVATE`, moved with `SWP_NOACTIVATE`. Everything it changes is its own windows. It never sends
input to anything.

The first line it writes is `{"main": <handle>, "pid": <its process number>}`. Commands, each answered with one line:

    start-log           forget what was logged; log from now on                     -> ok
    log                 collect what is waiting, then the messages since start-log   -> JSON [[seconds, "main"|"cover", number], ...]
                        that were not its own
    minimize, restore   its main window, without activating it                       -> ok
    cloak, uncloak      its main window (DWMWA_CLOAK)                                -> ok, or "refused <code>"
    move <x> <y>        its main window's top-left corner, in physical pixels        -> ok, or "pointer" when the pointer would
                                                                                        be over it there (nothing moves)
    borderless          its main window without a title bar over the whole main       -> ok
                        screen, the pointer included, for the measuring alone
                        (measure_browser_picture.py); only quit comes after it
    cover <x> <y> <w> <h>  shows the cover over that rectangle, above the main window -> ok
    uncover             hides the cover                                              -> ok
    top <x> <y> <w> <h> shows the topmost window over that rectangle                 -> ok
    untop               hides it                                                     -> ok
    capture             SetCapture on its main window                                -> ok
    captured            whether its main window still holds the capture              -> yes or no
    blink               changes the colour of a square in its middle, so that a       -> ok
                        picture of it changes (Windows sends pictures only then)
    quit                destroys both windows and ends                               -> bye
"""

from __future__ import annotations

import ctypes
import itertools
import json
import os
import sys
import threading
import time
from ctypes import wintypes

WIDTH, HEIGHT = 1000, 700  # its inside
BACKGROUND = 0x00336699  # #996633 (red 0x99, green 0x66, blue 0x33) as a COLORREF, 0x00BBGGRR
COVER = 0x00808080
BLINK = (0x00FFFFFF, 0x00000000)

WM_DESTROY, WM_PAINT, WM_QUIT, WM_APP = 0x0002, 0x000F, 0x0012, 0x8000
PM_REMOVE = 0x0001
SW_HIDE, SW_SHOWNOACTIVATE, SW_SHOWMINNOACTIVE = 0, 4, 7
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER, SWP_NOACTIVATE, SWP_FRAMECHANGED, SWP_SHOWWINDOW = 0x0001, 0x0002, 0x0004, 0x0010, 0x0020, 0x0040
GWL_STYLE, WS_VISIBLE = -16, 0x10000000
HWND_TOP, HWND_TOPMOST = 0, -1
WS_OVERLAPPEDWINDOW, WS_POPUP = 0x00CF0000, 0x80000000
WS_EX_TOPMOST, WS_EX_NOACTIVATE = 0x8, 0x08000000
SM_CXSCREEN, SM_CYSCREEN = 0, 1
DWMWA_CLOAK = 13
CS_HREDRAW, CS_VREDRAW = 0x0002, 0x0001

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH), ("lpszMenuName", wintypes.LPCWSTR),
                ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HICON)]


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL), ("rcPaint", wintypes.RECT), ("fRestore", wintypes.BOOL),
                ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_byte * 32)]


user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")


def _declare():
    H, U, W, L, B, I = wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.BOOL, ctypes.c_int
    for function, arguments, result in [
        (user32.SetProcessDpiAwarenessContext, [wintypes.HANDLE], B),
        (user32.RegisterClassExW, [ctypes.POINTER(WNDCLASSEXW)], wintypes.ATOM),
        (user32.CreateWindowExW, [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, I, I, I, I, H,
                                  wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID], H),
        (user32.DefWindowProcW, [H, U, W, L], LRESULT),
        (user32.DestroyWindow, [H], B),
        (user32.ShowWindow, [H, I], B),
        (user32.SetWindowPos, [H, H, I, I, I, I, U], B),
        (user32.SetWindowLongPtrW, [H, I, ctypes.c_ssize_t], ctypes.c_ssize_t),
        (user32.GetMessageW, [ctypes.POINTER(wintypes.MSG), H, U, U], B),
        (user32.PeekMessageW, [ctypes.POINTER(wintypes.MSG), H, U, U, U], B),
        (user32.TranslateMessage, [ctypes.POINTER(wintypes.MSG)], B),
        (user32.DispatchMessageW, [ctypes.POINTER(wintypes.MSG)], LRESULT),
        (user32.PostMessageW, [H, U, W, L], B),
        (user32.PostQuitMessage, [I], None),
        (user32.BeginPaint, [H, ctypes.POINTER(PAINTSTRUCT)], wintypes.HDC),
        (user32.EndPaint, [H, ctypes.POINTER(PAINTSTRUCT)], B),
        (user32.FillRect, [wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.HBRUSH], I),
        (user32.GetClientRect, [H, ctypes.POINTER(wintypes.RECT)], B),
        (user32.GetWindowRect, [H, ctypes.POINTER(wintypes.RECT)], B),
        (user32.InvalidateRect, [H, ctypes.POINTER(wintypes.RECT), B], B),
        (user32.UpdateWindow, [H], B),
        (user32.GetCursorPos, [ctypes.POINTER(wintypes.POINT)], B),
        (user32.GetSystemMetrics, [I], I),
        (user32.SetCapture, [H], H),
        (user32.GetCapture, [], H),
        (user32.ReleaseCapture, [], B),
        (user32.AdjustWindowRectEx, [ctypes.POINTER(wintypes.RECT), wintypes.DWORD, B, wintypes.DWORD], B),
        (gdi32.CreateSolidBrush, [wintypes.COLORREF], wintypes.HBRUSH),
        (gdi32.DeleteObject, [wintypes.HGDIOBJ], B),
        (kernel32.GetModuleHandleW, [wintypes.LPCWSTR], wintypes.HMODULE),
        (dwmapi.DwmSetWindowAttribute, [H, wintypes.DWORD, wintypes.LPCVOID, wintypes.DWORD], ctypes.c_long),
    ]:
        function.argtypes, function.restype = arguments, result


class StandIn:
    def __init__(self, owned: bool = False) -> None:
        self.started = time.monotonic()
        self.logging = False
        self.own = False  # set while a command is carried out: what arrives then is the stand-in's own doing
        self.seen: list[tuple[float, str, int]] = []
        self.command: str | None = None
        self.answer = ""
        self.answered = threading.Event()
        self.blinked = 0
        self.brushes = {colour: gdi32.CreateSolidBrush(colour) for colour in (BACKGROUND, COVER, *BLINK)}
        self.procedure = WNDPROC(self._procedure)  # kept, so that it is not collected while Windows holds it
        instance = kernel32.GetModuleHandleW(None)
        for name in ("LeafPeekStandIn", "LeafPeekStandInCover", "LeafPeekStandInTop"):
            kind = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), style=CS_HREDRAW | CS_VREDRAW, lpfnWndProc=self.procedure,
                               hInstance=instance, lpszClassName=name)
            if not user32.RegisterClassExW(ctypes.byref(kind)):
                raise ctypes.WinError(ctypes.get_last_error())
        frame = wintypes.RECT(0, 0, WIDTH, HEIGHT)
        user32.AdjustWindowRectEx(ctypes.byref(frame), WS_OVERLAPPEDWINDOW, False, 0)
        self.outer = (frame.right - frame.left, frame.bottom - frame.top)
        x, y = self._away_from_pointer()
        self.main = user32.CreateWindowExW(0, "LeafPeekStandIn", "LeafPeek stand-in", WS_OVERLAPPEDWINDOW, x, y, *self.outer,
                                           None, None, instance, None)
        self.cover = user32.CreateWindowExW(0, "LeafPeekStandInCover", "LeafPeek stand-in cover", WS_POPUP, 0, 0, 10, 10,
                                            self.main if owned else None, None, instance, None)
        self.top = user32.CreateWindowExW(WS_EX_TOPMOST | WS_EX_NOACTIVATE, "LeafPeekStandInTop", "LeafPeek stand-in top", WS_POPUP,
                                          0, 0, 10, 10, None, None, instance, None)
        self.names = {self.main: "main", self.cover: "cover", self.top: "top"}
        if not self.main or not self.cover or not self.top:
            raise ctypes.WinError(ctypes.get_last_error())
        user32.ShowWindow(self.main, SW_SHOWNOACTIVATE)
        # At the top of the windows that are not topmost, so that no other program's window covers it unless a test asks.
        user32.SetWindowPos(self.main, HWND_TOP, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        user32.UpdateWindow(self.main)


    # Where it may be

    def _pointer(self) -> tuple[int, int]:
        point = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(point))
        return point.x, point.y

    def _over(self, x: int, y: int) -> bool:
        """Whether the pointer would be over its main window with the top-left corner at (x, y). The overlay lies over its
        inside, which is within that."""
        px, py = self._pointer()
        width, height = self.outer
        return x <= px < x + width and y <= py < y + height

    def _away_from_pointer(self) -> tuple[int, int]:
        screen = user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN)
        width, height = self.outer
        for x, y in ((60, 60), (screen[0] - width - 60, 60), (60, screen[1] - height - 60),
                     (screen[0] - width - 60, screen[1] - height - 60)):
            if not self._over(x, y):
                return x, y
        return 60, 60  # a screen too small for any other place: the pointer's moves would be its own to blame

    # The window procedure of both windows

    def _procedure(self, window, message, wparam, lparam):
        try:
            if self.logging and not self.own and message != WM_APP:
                self.seen.append((round(time.monotonic() - self.started, 4), self.names.get(window, "other"), message))
            if message == WM_APP and window == self.main:
                self._carry_out()
                return 0
            if message == WM_PAINT:
                self._paint(window)
                return 0
            if message == WM_DESTROY and window == self.main:
                user32.PostQuitMessage(0)
                return 0
        except BaseException as error:  # noqa: BLE001 - nothing may cross back through Windows
            print(f"the stand-in failed: {error!r}", file=sys.stderr, flush=True)
            return 0
        return user32.DefWindowProcW(window, message, wparam, lparam)

    def _paint(self, window) -> None:
        paint = PAINTSTRUCT()
        dc = user32.BeginPaint(window, ctypes.byref(paint))
        inside = wintypes.RECT()
        user32.GetClientRect(window, ctypes.byref(inside))
        user32.FillRect(dc, ctypes.byref(inside), self.brushes[BACKGROUND if window == self.main else COVER])
        if window == self.main:
            middle = wintypes.RECT(WIDTH // 2 - 10, HEIGHT // 2 - 10, WIDTH // 2 + 10, HEIGHT // 2 + 10)
            user32.FillRect(dc, ctypes.byref(middle), self.brushes[BLINK[self.blinked % 2]])
        user32.EndPaint(window, ctypes.byref(paint))

    def _carry_out(self) -> None:
        self.own = True
        try:
            self.answer = self._do(self.command or "")
        except Exception as error:  # noqa: BLE001 - a wrong command is answered, never fatal
            self.answer = f"error {error!r}"
        message = wintypes.MSG()
        while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_REMOVE):  # what its command caused is its own too
            if message.message == WM_QUIT:  # after quit: put it back for the message loop, which ends on it
                user32.PostQuitMessage(0)
                break
            if message.message == WM_APP:  # never another command here: the reader waits for this answer
                continue
            user32.TranslateMessage(ctypes.byref(message))
            user32.DispatchMessageW(ctypes.byref(message))
        self.own = False
        self.answered.set()

    def _do(self, line: str) -> str:
        word, *rest = line.split()
        numbers = [int(n) for n in rest]
        if word == "start-log":
            self.seen, self.logging = [], True
        elif word == "log":
            return json.dumps(self.seen)
        elif word == "minimize":
            user32.ShowWindow(self.main, SW_SHOWMINNOACTIVE)
        elif word == "restore":
            user32.ShowWindow(self.main, SW_SHOWNOACTIVATE)
        elif word in ("cloak", "uncloak"):
            value = wintypes.BOOL(word == "cloak")
            code = dwmapi.DwmSetWindowAttribute(self.main, DWMWA_CLOAK, ctypes.byref(value), ctypes.sizeof(value))
            if code != 0:
                return f"refused {code & 0xFFFFFFFF:#x}"
        elif word == "move":
            x, y = numbers
            if self._over(x, y):
                return "pointer"
            user32.SetWindowPos(self.main, None, x, y, 0, 0, SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE)
        elif word == "borderless":
            user32.SetWindowLongPtrW(self.main, GWL_STYLE, WS_POPUP | WS_VISIBLE)
            user32.SetWindowPos(self.main, HWND_TOP, 0, 0, user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN),
                                SWP_NOACTIVATE | SWP_FRAMECHANGED)
        elif word == "cover":
            x, y, width, height = numbers
            user32.SetWindowPos(self.cover, HWND_TOP, x, y, width, height, SWP_NOACTIVATE)
            user32.ShowWindow(self.cover, SW_SHOWNOACTIVATE)
        elif word == "uncover":
            user32.ShowWindow(self.cover, SW_HIDE)
        elif word == "top":
            x, y, width, height = numbers
            user32.SetWindowPos(self.top, HWND_TOPMOST, x, y, width, height, SWP_NOACTIVATE)
            user32.ShowWindow(self.top, SW_SHOWNOACTIVATE)
        elif word == "untop":
            user32.ShowWindow(self.top, SW_HIDE)

        elif word == "capture":
            user32.SetCapture(self.main)
        elif word == "captured":
            return "yes" if user32.GetCapture() == self.main else "no"
        elif word == "blink":
            self.blinked += 1
            user32.InvalidateRect(self.main, None, False)
            user32.UpdateWindow(self.main)

        elif word == "quit":
            user32.ReleaseCapture()
            user32.DestroyWindow(self.top)
            user32.DestroyWindow(self.cover)
            user32.DestroyWindow(self.main)
            return "bye"
        else:
            return f"error unknown command {word!r}"
        return "ok"

    # The two threads

    def read(self) -> None:
        """The reader thread: one command a line, each answered before the next is read."""
        for line in itertools.chain(sys.stdin, ["quit"]):  # standard input closed without quit (the test ended): quit all the same
            if not line.strip():
                continue
            self.command, self.answered = line.strip(), threading.Event()
            if not user32.PostMessageW(self.main, WM_APP, 0, 0):  # to its own window
                print("error the window is gone", flush=True)
                return
            self.answered.wait()
            print(self.answer, flush=True)
            if self.answer == "bye":
                return

    def run(self) -> None:
        print(json.dumps({"main": self.main, "pid": os.getpid()}), flush=True)
        reader = threading.Thread(target=self.read, name="stand-in reader", daemon=True)
        reader.start()
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(message))
            user32.DispatchMessageW(ctypes.byref(message))
        for brush in self.brushes.values():
            gdi32.DeleteObject(brush)


def main() -> None:
    _declare()

    user32.SetProcessDpiAwarenessContext(wintypes.HANDLE(-4))  # per-monitor v2: every size and place in physical pixels
    StandIn(owned="--owned" in sys.argv[1:]).run()


if __name__ == "__main__":
    main()
