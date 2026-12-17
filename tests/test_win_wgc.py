"""The real Windows.Graphics.Capture session, on a Tk window this test makes itself (spec decision 1, plan step 6). It needs
no game. It shows a window on the screen, so it runs only on Windows with LEAFPEEK_LIVE=1."""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

import waiting
pytestmark = pytest.mark.skipif(sys.platform != "win32" or os.environ.get("LEAFPEEK_LIVE") != "1",
                                reason="needs Windows and LEAFPEEK_LIVE=1 (it shows a window)")


@pytest.fixture
def own_window():
    import tkinter as tk

    from leafpeek import platform
    from leafpeek.platform.win.windows import WinWindowFinder

    platform.prepare_process()
    root = tk.Tk()
    root.title("LeafPeek capture test")
    root.geometry("1000x700+300+200")
    canvas = tk.Canvas(root, bg="#336699", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    blink = canvas.create_rectangle(500, 300, 520, 320, fill="#ffffff", outline="")
    root.update()
    window = WinWindowFinder(window_class="TkTopLevel").find_game_window()
    assert window is not None and window.title == "LeafPeek capture test"

    def turn(seconds, changing=True):
        """Keeps the window's message loop turning, changing its contents so that Windows sends pictures."""
        end, n = time.monotonic() + seconds, 0
        while time.monotonic() < end:
            n += 1
            if changing:
                canvas.itemconfigure(blink, fill="#ffffff" if n % 2 else "#000000")
            root.update()
            time.sleep(0.01)

    yield window, turn
    root.destroy()


def own_window_root(window):
    import tkinter

    return tkinter._default_root


def window_at(window):
    from leafpeek.platform.win.windows import WinWindowFinder

    return WinWindowFinder(window_class="TkTopLevel").refresh(window)


def grab_while_turning(source, window, turn, timeout=2.0):
    results = []
    grabbing = threading.Thread(target=lambda: results.append(source.grab(window, timeout)))
    grabbing.start()
    while grabbing.is_alive():
        turn(0.02)
    return results[0]


def test_three_frame_sources_one_after_another_each_grab_twenty_frames(own_window):
    from leafpeek.platform.win.capture import WinFrameSource

    window, turn = own_window
    for _ in range(3):
        source = WinFrameSource()
        try:
            for _ in range(20):
                result = grab_while_turning(source, window, turn)
                assert result.frame is not None, result
                assert result.frame.pixels.shape == (700, 1000, 3)
                assert tuple(result.frame.pixels[10, 10]) == (0x99, 0x66, 0x33)  # blue-green-red of #336699
        finally:
            source.close()


def test_close_returns_within_a_second_while_a_grab_waits(own_window):
    from leafpeek.platform.win.capture import WinFrameSource

    window, turn = own_window
    source = WinFrameSource()
    assert grab_while_turning(source, window, turn).frame is not None
    root = own_window_root(window)
    # Moved, with nothing changing, until a short grab times out: every picture so far is then older than the last move, and
    # Windows sends none for a window whose contents stay the same, so the next grab waits. (A move itself sometimes brings
    # a picture, so one move is not always enough.)
    from leafpeek.platform.base import CaptureReason

    for step in range(1, 20):
        root.geometry(f"+{300 + 10 * step}+200")
        turn(0.3, changing=False)
        moved = window_at(window)
        if grab_while_turning(source, moved, lambda s: turn(s, changing=False), timeout=0.3).reason is CaptureReason.TIMED_OUT:
            break
    else:
        pytest.fail("Windows kept sending pictures of a window that did not change")
    results = []
    grabbing = threading.Thread(target=lambda: results.append(source.grab(moved, 10.0)))
    grabbing.start()
    time.sleep(0.2)
    before = time.monotonic()
    source.close()
    assert time.monotonic() - before < 1.0
    waiting.held(grabbing, 1.0, "grabbing ended")
    assert results and results[0].frame is None and "closed" in results[0].detail
