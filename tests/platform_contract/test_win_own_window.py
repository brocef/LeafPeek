"""Live checks of the Windows platform layer on a window these tests make themselves (spec decision 7, review 6). They need
no game and no one at the computer: design section 2 lets LeafPeek do anything to its own windows. They show a window on
the screen, so they run only on Windows with LEAFPEEK_LIVE=1.

The window is a Tk window with a title bar, its inside 1000 x 700 filled with one colour and a 10 x 10 marker at the inside's
top-left. A small square in the middle blinks while a grab waits, because Windows sends a picture only when a window's
contents change (plan step 1)."""

from __future__ import annotations

import ctypes
import os
import sys
import threading
import time
from ctypes import wintypes

import pytest

from leafpeek.platform.base import CaptureReason

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(sys.platform != "win32" or os.environ.get("LEAFPEEK_LIVE") != "1",
                       reason="needs Windows and LEAFPEEK_LIVE=1 (it shows a window)"),
]

BACKGROUND = (0x99, 0x66, 0x33)  # #336699 in blue-green-red
MARKER = (0x00, 0x00, 0xFF)  # #ff0000


class Own:
    def __init__(self):
        import tkinter as tk

        from leafpeek import platform
        from leafpeek.platform.win.capture import WinFrameSource
        from leafpeek.platform.win.windows import WinWindowFinder

        platform.prepare_process()  # first, so that Tk's sizes are physical pixels
        self.root = tk.Tk()
        self.root.title("LeafPeek own-window test")
        self.root.geometry("1000x700+300+200")
        self.canvas = tk.Canvas(self.root, bg="#336699", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_rectangle(0, 0, 10, 10, fill="#ff0000", outline="")
        self.blink = self.canvas.create_rectangle(500, 300, 520, 320, fill="#ffffff", outline="")
        self.root.update()
        self.finder = WinWindowFinder(window_class="TkTopLevel")
        self.source = WinFrameSource()
        self._n = 0

    @property
    def window(self):
        return self.finder.find_game_window()

    def turn(self, seconds, changing=True):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self._n += 1
            if changing:
                self.canvas.itemconfigure(self.blink, fill="#ffffff" if self._n % 2 else "#000000")
            self.root.update()
            time.sleep(0.01)

    def grab(self, window=None, timeout=2.0, changing=True):
        """A grab on another thread while this one keeps the window's message loop turning."""
        window = window or self.window
        results = []
        grabbing = threading.Thread(target=lambda: results.append(self.source.grab(window, timeout)))
        grabbing.start()
        while grabbing.is_alive():
            self.turn(0.02, changing)
        return results[0]

    def move(self, x, y):
        self.root.geometry(f"+{x}+{y}")
        self.turn(0.3)

    def until_grabs_wait(self):
        """Moves the window, its contents unchanged, until a short grab times out: every picture so far is then older than
        the last move, and Windows sends none for a window that does not change, so the next grab waits. (A move itself
        sometimes brings a picture, so one move is not always enough.) Returns the window as it now is."""
        for step in range(1, 20):
            self.root.geometry(f"+{300 + 10 * step}+200")
            self.turn(0.3, changing=False)
            window = self.window
            if self.grab(window, timeout=0.3, changing=False).reason is CaptureReason.TIMED_OUT:
                return window
        pytest.fail("Windows kept sending pictures of a window that did not change")


def monitors():
    user32 = ctypes.WinDLL("user32")
    found = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def each(_monitor, _dc, rect, _):
        r = rect.contents
        found.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
        return True

    user32.EnumDisplayMonitors(None, None, callback(each), 0)
    return found


@pytest.fixture
def own():
    made = Own()
    yield made
    made.source.close()
    try:
        made.root.destroy()
    except Exception:  # noqa: BLE001 - a test destroyed it already
        pass


def test_a_frame_is_the_inside_in_physical_pixels_with_the_title_bar_and_border_cut_off(own):
    window = own.window
    assert (window.drawing.width, window.drawing.height) == (1000, 700)
    result = own.grab(window)
    assert result.frame is not None, result
    pixels = result.frame.pixels
    assert pixels.shape == (700, 1000, 3)
    assert (pixels[:10, :10] == MARKER).all() and tuple(pixels[10, 10]) == BACKGROUND and tuple(pixels[690, 990]) == BACKGROUND  # Windows 11 rounds the corners


def test_after_a_resize_the_next_frame_has_the_new_size(own):
    assert own.grab().frame is not None
    own.root.geometry("1200x800")
    own.turn(0.5)
    window = own.window
    assert (window.drawing.width, window.drawing.height) == (1200, 800)
    result = own.grab(window)
    assert result.frame is not None, result
    assert result.frame.pixels.shape == (800, 1200, 3) and (result.frame.pixels[:10, :10] == MARKER).all()


def test_moved_to_another_monitor_the_frame_is_the_same(own):
    others = [m for m in monitors() if not (m[0] <= 300 < m[0] + m[2] and m[1] <= 200 < m[1] + m[3])]
    if not others:
        pytest.skip("there is only one monitor")
    before = own.grab()
    assert before.frame is not None
    x, y, _, _ = others[0]
    own.move(x + 100, y + 100)
    after = own.grab()
    assert after.frame is not None, after
    assert after.frame.window.screen.x < 0 or after.frame.window.screen.x >= x
    assert after.frame.pixels.shape == before.frame.pixels.shape and (after.frame.pixels[:10, :10] == MARKER).all()


def test_off_every_monitor_is_off_screen(own):
    right = max(m[0] + m[2] for m in monitors())
    own.move(right + 2000, 200)
    assert own.grab().reason is CaptureReason.OFF_SCREEN


def test_cloaked_by_windows_is_off_screen_hidden_by_windows(own):
    window = own.window
    hidden = wintypes.BOOL(True)
    DWMWA_CLOAK = 13
    result = ctypes.WinDLL("dwmapi").DwmSetWindowAttribute(wintypes.HWND(window.id), DWMWA_CLOAK, ctypes.byref(hidden),
                                                           ctypes.sizeof(hidden))
    if result != 0:
        pytest.skip(f"Windows refused to cloak the test's own window ({result & 0xFFFFFFFF:#x})")
    own.turn(0.2)
    found = own.grab(window)
    assert found.reason is CaptureReason.OFF_SCREEN and found.detail == "hidden by Windows"


def test_minimized_then_restored(own):
    window = own.window
    own.root.iconify()
    own.turn(0.5)
    assert own.grab(window).reason is CaptureReason.MINIMIZED
    own.root.deiconify()
    own.turn(0.5)
    result = own.grab(own.window)
    assert result.frame is not None, result


def test_destroyed_is_window_gone(own):
    window = own.window
    assert own.grab(window).frame is not None
    own.root.destroy()
    assert own.source.grab(window, 1.0).reason is CaptureReason.WINDOW_GONE


def test_destroyed_while_a_grab_waits_is_window_gone_not_timed_out(own):
    assert own.grab().frame is not None
    window = own.until_grabs_wait()
    results = []
    grabbing = threading.Thread(target=lambda: results.append(own.source.grab(window, 5.0)))
    grabbing.start()
    own.turn(0.3, changing=False)
    own.root.destroy()
    grabbing.join(6.0)
    assert results and results[0].reason is CaptureReason.WINDOW_GONE, results


def test_close_returns_within_a_second_while_a_grab_waits(own):
    assert own.grab().frame is not None
    window = own.until_grabs_wait()
    results = []
    grabbing = threading.Thread(target=lambda: results.append(own.source.grab(window, 10.0)))
    grabbing.start()
    own.turn(0.2, changing=False)
    before = time.monotonic()
    own.source.close()
    assert time.monotonic() - before < 1.0
    grabbing.join(1.0)
    assert results and results[0].frame is None and "closed" in results[0].detail


def test_how_often_windows_sends_pictures_of_a_window_that_does_not_change(own):
    """The measurement behind spec decision 1's picture rule (plan step 1): none, once the first has come."""
    from leafpeek.platform.win.wgc import WgcSession

    session = WgcSession(own.window.id)
    try:
        own.turn(0.5, changing=False)
        first = session.last_arrival
        own.turn(3.0, changing=False)
        assert first is not None and session.last_arrival == first
    finally:
        session.stop()
