"""Live checks of the Windows overlay with a stand-in for the game (part 3, plan step 6; acceptance criterion 6).

They need no game and no one at the computer, and send no input to anything: the stand-in is a program of LeafPeek's own in
another process (tests/platform_contract/standin_window.py), and buttons are pressed by calling the canvas's window procedure
with made-up messages. They show windows on the screen, so they run only on Windows with LEAFPEEK_LIVE=1, and every test is
skipped when a window of the game's class is open: tests that make windows topmost, cover and uncover, and cloak have no
business running beside the real game (review 1, finding 1).
"""

import ctypes
import json
import os
import queue
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

import pytest

from leafpeek.overlay import Box, Button

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(sys.platform != "win32" or os.environ.get("LEAFPEEK_LIVE") != "1",
                       reason="needs Windows and LEAFPEEK_LIVE=1 (it shows windows)"),
]

STANDIN = Path(__file__).with_name("standin_window.py")
GW_HWNDNEXT, GW_HWNDPREV = 2, 3
GWL_EXSTYLE, WS_EX_TOPMOST = -20, 0x8

# Messages that must never reach either stand-in window while the canvas runs beside it (spec decision 3).
FAILING = {
    0x0046: "WM_WINDOWPOSCHANGING", 0x0047: "WM_WINDOWPOSCHANGED", 0x0003: "WM_MOVE", 0x0005: "WM_SIZE",
    0x0022: "WM_CHILDACTIVATE",
    0x0006: "WM_ACTIVATE", 0x001C: "WM_ACTIVATEAPP", 0x0086: "WM_NCACTIVATE", 0x0007: "WM_SETFOCUS", 0x0008: "WM_KILLFOCUS",
    0x0021: "WM_MOUSEACTIVATE",
    0x0215: "WM_CAPTURECHANGED",
    **{number: f"mouse message {number:#06x}" for number in range(0x0200, 0x020F)},
    **{number: f"non-client mouse message {number:#06x}" for number in range(0x00A0, 0x00AE)},
    0x02A1: "WM_MOUSEHOVER", 0x02A3: "WM_MOUSELEAVE", 0x0020: "WM_SETCURSOR", 0x0084: "WM_NCHITTEST",
    0x0100: "WM_KEYDOWN", 0x0101: "WM_KEYUP", 0x0102: "WM_CHAR", 0x0104: "WM_SYSKEYDOWN", 0x0105: "WM_SYSKEYUP",
    0x000F: "WM_PAINT", 0x0085: "WM_NCPAINT", 0x0014: "WM_ERASEBKGND",
}
KNOWN = {0x0024: "WM_GETMINMAXINFO", 0x007C: "WM_STYLECHANGING", 0x007D: "WM_STYLECHANGED", 0x031F: "WM_DWMNCRENDERINGCHANGED",
         0x0281: "WM_IME_SETCONTEXT", 0x0282: "WM_IME_NOTIFY", 0x001A: "WM_SETTINGCHANGE", 0x0018: "WM_SHOWWINDOW"}


def _user32():
    lib = ctypes.WinDLL("user32")
    lib.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    lib.GetWindow.argtypes, lib.GetWindow.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    lib.GetWindowLongPtrW.argtypes, lib.GetWindowLongPtrW.restype = [wintypes.HWND, ctypes.c_int], ctypes.c_ssize_t
    lib.IsWindowVisible.argtypes = [wintypes.HWND]
    lib.GetForegroundWindow.restype = wintypes.HWND
    lib.WindowFromPoint.argtypes, lib.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    return lib


def game_is_open():
    from leafpeek.platform.win import windows

    return any(windows.window_class_of(h) == windows.GAME_CLASS for h in windows.top_level_windows())


@pytest.fixture(autouse=True)
def no_game_and_the_same_foreground():
    """The guard, before every test; and the foreground window the same before and after it."""
    if game_is_open():
        pytest.skip("a window of the game's class is open: the stand-in checks never run beside the game")
    from leafpeek import platform

    platform.prepare_process()  # every size and place this test reads in physical pixels, like the canvas
    user32 = _user32()
    before = user32.GetForegroundWindow()
    yield
    assert user32.GetForegroundWindow() == before, "the foreground window changed"


class StandIn:
    """The stand-in program, asked one command at a time. Its answers are read on a thread of their own, so a stuck stand-in
    fails the test instead of holding it."""

    def __init__(self):
        self.process = subprocess.Popen([sys.executable, str(STANDIN)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                        encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW)
        self.lines = queue.Queue()
        self.reader = threading.Thread(target=self._read, name="stand-in answers", daemon=True)
        self.reader.start()
        self.hello = json.loads(self.lines.get(timeout=10))
        self.main = self.hello["main"]
        from leafpeek.platform.win.windows import WinWindowFinder

        self.finder = WinWindowFinder(window_class="LeafPeekStandIn")
        self.window = self.finder.find_game_window()
        assert self.window is not None and self.window.id == self.main

    def _read(self):
        for line in self.process.stdout:
            self.lines.put(line.strip())

    pump = None  # the canvas's wait, while a canvas lives: a thread with windows must keep taking its messages

    def ask(self, command):
        """Its answer. Meanwhile this thread's messages are taken: when the stand-in destroys its windows, Windows waits until
        this thread (which has windows of its own) has taken a message it sends it, and the stand-in answers only after."""
        self.process.stdin.write(command + "\n")
        self.process.stdin.flush()
        end = time.monotonic() + 10
        while True:
            try:
                return self.lines.get(timeout=0.02)
            except queue.Empty:
                if time.monotonic() > end:
                    raise
                if self.pump is not None:
                    self.pump(0.02)

    def log(self):
        return json.loads(self.ask("log"))

    def refreshed(self):
        self.window = self.finder.refresh(self.window) or self.window
        return self.window

    def stop(self):
        try:
            if self.process.poll() is None:
                self.ask("quit")
                self.process.wait(2)
        except (OSError, ValueError, queue.Empty, subprocess.TimeoutExpired):
            self.process.kill()  # our own stand-in, started by this test
            self.process.wait(5)
        self.reader.join(5)


@pytest.fixture
def standin():
    made = StandIn()
    yield made
    made.stop()


@pytest.fixture
def canvas(standin):
    from leafpeek.platform.win.overlay import WinCanvas

    made = WinCanvas()
    standin.pump = made.wait
    yield made
    standin.pump = None
    made.close()


def rect(handle):
    found = wintypes.RECT()
    _user32().GetWindowRect(handle, ctypes.byref(found))
    return found.left, found.top, found.right - found.left, found.bottom - found.top


def topmost(handle):
    return bool(_user32().GetWindowLongPtrW(handle, GWL_EXSTYLE) & WS_EX_TOPMOST)


def above(handle, count):
    found, user32 = [], _user32()
    for _ in range(count):
        handle = user32.GetWindow(handle, GW_HWNDPREV)
        if not handle:
            break
        found.append(handle)
    return found


def visible(canvas):
    user32 = _user32()
    return bool(user32.IsWindowVisible(canvas._drawing.handle)) and bool(user32.IsWindowVisible(canvas._controls.handle))


def drawn(canvas, standin, shapes=(Box(10, 10, 100, 50, "#00ff00"),)):
    canvas.show(standin.refreshed(), list(shapes))
    canvas.wait(0.1)


def test_its_windows_lie_on_the_stand_in_s_inside_topmost_controls_above_drawing(standin, canvas):
    drawn(canvas, standin)
    screen = standin.window.screen
    inside = (screen.x, screen.y, screen.width, screen.height)
    assert rect(canvas._drawing.handle) == inside and rect(canvas._controls.handle) == inside
    assert topmost(canvas._drawing.handle) and topmost(canvas._controls.handle)
    assert _user32().GetWindow(canvas._controls.handle, GW_HWNDNEXT) == canvas._drawing.handle
    assert visible(canvas)


def test_covered_by_another_window_of_the_stand_in_s_program_they_lie_between_and_are_topmost_again_after(standin, canvas):
    screen = standin.window.screen
    assert standin.ask(f"cover {screen.x} {screen.y} {screen.width // 2} {screen.height}") == "ok"
    drawn(canvas, standin)
    assert above(standin.main, 2) == [canvas._drawing.handle, canvas._controls.handle]
    assert not topmost(canvas._controls.handle) and not topmost(canvas._drawing.handle)
    nearest = above(canvas._controls.handle, 1)
    assert nearest and nearest[0] not in (canvas._drawing.handle, standin.main)  # the cover, directly above ours
    assert standin.ask("uncover") == "ok"
    drawn(canvas, standin)
    assert topmost(canvas._drawing.handle) and topmost(canvas._controls.handle)


def test_the_stand_in_receives_no_message_of_a_failing_kind(standin, canvas, capsys):
    """The rules check of spec decision 3, beside a program in another process. Any other message is printed by name for the
    rules review (the implement record quotes it)."""
    screen = standin.window.screen
    button = Button(20, 20, 80, 24, "b", lambda: None)
    assert standin.ask("start-log") == "ok"
    for step in range(20):
        if step % 5 == 1:
            assert standin.ask(f"cover {screen.x + 100} {screen.y + 100} 400 300") == "ok"
        if step % 5 == 3:
            assert standin.ask("uncover") == "ok"
        drawn(canvas, standin, (Box(10, 10 + step, 100, 50, "#00ff00"), button))
    seen = standin.log()
    failing = [(when, window, FAILING[number]) for when, window, number in seen if number in FAILING]
    others = sorted({(window, KNOWN.get(number, f"{number:#06x}")) for _, window, number in seen if number not in FAILING})
    with capsys.disabled():
        print(f"\nmessages to the stand-in that are not of a failing kind: {others or 'none'}")
    assert not failing, failing


def test_our_mouse_capture_leaves_the_stand_in_holding_its_own(standin, canvas):
    from leafpeek.platform.win import controls as mouse

    pressed = []
    drawn(canvas, standin, (Button(20, 20, 80, 24, "b", lambda: pressed.append(1), drag=lambda *given: None),))
    assert standin.ask("start-log") == "ok" and standin.ask("capture") == "ok"
    canvas._procedure(canvas._controls.handle, mouse.WM_LBUTTONDOWN, mouse.MK_LBUTTON, 40 | (30 << 16))
    assert pressed == [1] and canvas._drag.active
    canvas.wait(0.1)
    assert standin.ask("captured") == "yes"
    canvas._procedure(canvas._controls.handle, mouse.WM_LBUTTONUP, 0, 40 | (30 << 16))
    assert not [m for m in standin.log() if m[2] == 0x0215], "the stand-in lost its capture"


def test_minimized_or_cloaked_it_hides_both_and_restored_or_uncloaked_shows_them(standin, canvas):
    drawn(canvas, standin)
    for away, back in (("minimize", "restore"), ("cloak", "uncloak")):
        assert standin.ask(away) == "ok"
        drawn(canvas, standin)
        assert not visible(canvas), away
        assert standin.ask(back) == "ok"
        time.sleep(0.3)
        drawn(canvas, standin)
        assert visible(canvas), back


def test_a_stand_in_that_quit_hides_both():
    from leafpeek.platform.win.overlay import WinCanvas

    standin, canvas = StandIn(), WinCanvas()
    standin.pump = canvas.wait
    try:
        drawn(canvas, standin)
        window = standin.window
        assert standin.ask("quit") == "bye"
        standin.process.wait(5)
        canvas.show(window, [Box(10, 10, 100, 50)])
        assert not visible(canvas)
    finally:
        standin.stop()
        canvas.close()


def monitors():
    user32 = ctypes.WinDLL("user32")
    found = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def each(_monitor, _dc, area, _):
        r = area.contents
        found.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    user32.EnumDisplayMonitors(None, None, callback(each), 0)
    return found


def test_moved_to_another_monitor_both_follow_at_the_next_drawing(standin, canvas):
    drawn(canvas, standin)
    screen = standin.window.screen
    others = [m for m in monitors() if not (m[0] <= screen.x < m[0] + m[2] and m[1] <= screen.y < m[1] + m[3])]
    if not others:
        pytest.skip("there is only one monitor")
    x, y, width, height = others[0]
    for spot in ((x + 100, y + 100), (x + width - 1200, y + height - 900)):
        if standin.ask(f"move {spot[0]} {spot[1]}") == "ok":
            break
    else:
        pytest.skip("the pointer was in the way on the other monitor")
    time.sleep(0.3)
    drawn(canvas, standin)
    moved = standin.window.screen
    assert x <= moved.x < x + width
    assert rect(canvas._drawing.handle) == rect(canvas._controls.handle) == (moved.x, moved.y, moved.width, moved.height)


def test_a_picture_of_the_stand_in_has_none_of_the_overlay(standin, canvas):
    from leafpeek.platform.win.capture import WinFrameSource

    drawn(canvas, standin, (Box(400, 250, 200, 200, "#ff00ff"),))
    source, results = WinFrameSource(), []
    try:
        grabbing = threading.Thread(target=lambda: results.append(source.grab(standin.refreshed(), 5.0)), name="grab")
        grabbing.start()
        while grabbing.is_alive():
            standin.ask("blink")  # Windows sends a picture only when the window changes
            canvas.wait(0.05)
        grabbing.join(5)
    finally:
        source.close()
    assert results and results[0].frame is not None, results
    pixels = results[0].frame.pixels
    magenta = (pixels[..., 0] == 255) & (pixels[..., 1] == 0) & (pixels[..., 2] == 255)
    assert not magenta.any()
    assert tuple(pixels[100, 100]) == (0x33, 0x66, 0x99)  # the stand-in's own colour, #996633


def test_the_drag_floor_gives_our_window_the_whole_game_area_only_while_a_drag_is_under_way(standin, canvas):
    from leafpeek.platform.win import controls as mouse

    drawn(canvas, standin, (Button(20, 20, 80, 24, "handle", lambda: None, drag=lambda *given: None),))
    screen = standin.window.screen
    point = wintypes.POINT(screen.x + 800, screen.y + 600)  # far from the button
    user32 = _user32()
    assert user32.WindowFromPoint(point) == standin.main
    canvas._procedure(canvas._controls.handle, mouse.WM_LBUTTONDOWN, mouse.MK_LBUTTON, 40 | (30 << 16))
    canvas.wait(0.05)
    assert user32.WindowFromPoint(point) == canvas._controls.handle
    canvas._procedure(canvas._controls.handle, mouse.WM_LBUTTONUP, 0, 40 | (30 << 16))
    canvas.wait(0.05)
    assert user32.WindowFromPoint(point) == standin.main


def test_wait_keeps_its_time_and_close_leaves_no_window_of_ours(standin):
    from leafpeek.platform.win import windows
    from leafpeek.platform.win.overlay import WinCanvas

    made = WinCanvas()
    try:
        drawn(made, standin)
        start = time.monotonic()
        made.wait(0.5)
        assert 0.45 <= time.monotonic() - start < 0.6
    finally:
        made.close()
    assert not [h for h in windows.top_level_windows() if windows.window_class_of(h) == "LeafPeekOverlay"]
