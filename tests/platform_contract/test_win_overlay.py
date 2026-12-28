"""Live checks of the Windows overlay with a stand-in for the game (part 3, plan step 6; acceptance criterion 6).

They need no game and no one at the computer, and send no input to anything: the stand-in is a program of LeafPeek's own in
another process (tests/platform_contract/standin_window.py), and buttons are pressed by calling the canvas's window procedure
with made-up messages. They show windows on the screen, so they run only on Windows with LEAFPEEK_LIVE=1, and every test is
skipped when a window of the game's class is open: tests that make windows topmost, cover and uncover, and cloak have no
business running beside the real game (review 1, finding 1).
"""

from __future__ import annotations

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

import numpy as np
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
HWND_BOTTOM = 1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010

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


def _user32():
    lib = ctypes.WinDLL("user32")
    lib.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    lib.GetWindow.argtypes, lib.GetWindow.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    lib.GetWindowLongPtrW.argtypes, lib.GetWindowLongPtrW.restype = [wintypes.HWND, ctypes.c_int], ctypes.c_ssize_t
    lib.IsWindowVisible.argtypes = [wintypes.HWND]
    lib.GetForegroundWindow.restype = wintypes.HWND
    lib.WindowFromPoint.argtypes, lib.WindowFromPoint.restype = [wintypes.POINT], wintypes.HWND
    lib.FindWindowW.argtypes, lib.FindWindowW.restype = [wintypes.LPCWSTR, wintypes.LPCWSTR], wintypes.HWND
    lib.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT]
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

    def __init__(self, owned=False):
        self.process = subprocess.Popen([sys.executable, str(STANDIN), *(["--owned"] if owned else [])], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, text=True, encoding="utf-8", creationflags=subprocess.CREATE_NO_WINDOW)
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
        """Its answer. Meanwhile, while a canvas lives, this thread's messages are taken, as `leafpeek run`'s main thread takes
        them between drawings. (Once, early in step 6, the stand-in's `quit` went unanswered without this; it was never seen
        again, and nothing was ever sent to this thread's windows meanwhile: the implement record, step 6.)"""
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
    """The nearest visible windows above this one, at most `count`. Hidden ones may lie between: Windows puts its own for text input directly above a window
    of another program, and ours cannot be placed beneath those (design 12.8)."""
    found, user32 = [], _user32()
    while len(found) < count and (handle := user32.GetWindow(handle, GW_HWNDPREV)):
        if user32.IsWindowVisible(handle):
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


def test_a_browser_s_picture_of_the_window_puts_a_box_on_the_corner_of_its_inside_to_the_pixel(standin, canvas):
    """"The game's place", criterion 11. The stand-in has a title bar, which a browser's picture holds. Whether Chrome's picture really is the visible frame is
    measured by measure_browser_picture.py; here the picture is one of that size."""
    from leafpeek.host.placing import place
    from leafpeek.overlay import RoundedBox

    window = standin.refreshed()
    frame, inside = window.frame, window.screen
    assert frame is not None and frame.y < inside.y and frame.height > inside.height
    across, down = int(inside.x - frame.x), int(inside.y - frame.y)  # the title bar and the border, as the picture holds them
    view = {"picture": [int(frame.width), int(frame.height)], "share": {"surface": "window"}}
    placed = place(window, standin.finder.backing_scale(window), view)
    assert placed.notice == ""
    canvas.show(placed.window, [RoundedBox(across, down, 100, 50, "#00ff00")])
    left, top, width, height = rect(canvas._drawing.handle)
    assert (left, top, width, height) == (frame.x, frame.y, frame.width, frame.height) and visible(canvas)
    drawn_at = np.argwhere(canvas._drawing.surface.pixels[..., 3] > 0)
    (first_row, first_column), (last_row, last_column) = drawn_at.min(0), drawn_at.max(0)
    assert (left + first_column, top + first_row) == (inside.x, inside.y)
    assert (last_column - first_column + 1, last_row - first_row + 1) == (100, 50)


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


def test_covered_by_an_ordinary_window_they_return_from_beneath_the_stand_in_to_directly_above_it(standin, canvas):
    """The usual case with the real game (review 2, fix 4): the window above it is an ordinary one (another program's, or its
    own hidden IME window). Ours, put at the bottom, which changes only our own windows and leaves the order a click on the game
    leaves, are placed directly above the stand-in again at the next drawing: placing beneath an ordinary window lifts them,
    from a program that is not in the foreground."""
    screen = standin.window.screen
    assert standin.ask(f"cover {screen.x} {screen.y} {screen.width // 2} {screen.height}") == "ok"
    drawn(canvas, standin)
    ours = [canvas._drawing.handle, canvas._controls.handle]
    assert above(standin.main, 2) == ours and not topmost(ours[0]) and not topmost(ours[1])
    user32 = _user32()
    for handle in ours:  # our own windows only
        assert user32.SetWindowPos(handle, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    assert ours[1] not in above(standin.main, 1000)
    drawn(canvas, standin)
    assert above(standin.main, 2) == ours and not topmost(ours[0]) and not topmost(ours[1])


def test_beneath_a_topmost_window_they_lie_above_the_stand_in_and_return_there_from_beneath_it(standin, canvas, monkeypatch):
    """Another program's always-on-top window over part of the game (review 1, fix 1). Ours lie directly above the stand-in, not
    topmost, beneath the topmost window.

    Then the case the fix is for: the first window above the game is topmost, and the game has risen above ours, as a click on
    it does (activating it). A test may not activate anything, and other programs' windows lie above the stand-in, so the
    placement is fixed to that case (`stacking.NotTopmost`) and ours are put at the bottom, where the game's rising leaves them.
    At the next drawing they are above the stand-in again, not topmost, still beneath the topmost window. `HWND_NOTOPMOST` alone
    would leave them at the bottom, since it does nothing to a window that is already not topmost; so would `HWND_TOP`, which
    did not move a window of this program, not in the foreground (implement round 2)."""
    from leafpeek.platform.win import stacking

    screen = standin.window.screen
    assert standin.ask(f"top {screen.x + 50} {screen.y + 50} 300 200") == "ok"
    drawn(canvas, standin)
    ours = [canvas._drawing.handle, canvas._controls.handle]
    top = _user32().FindWindowW("LeafPeekStandInTop", None)
    assert above(standin.main, 2) == ours and not topmost(ours[0]) and not topmost(ours[1])
    assert top and topmost(top) and top in above(ours[1], 1000)  # the topmost window covers ours too

    monkeypatch.setattr(stacking, "placement", lambda *given: stacking.NotTopmost(top))
    user32 = _user32()
    for handle in ours:  # our own windows only
        assert user32.SetWindowPos(handle, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
    assert ours[1] not in above(standin.main, 1000)  # the stand-in lies above both of ours
    drawn(canvas, standin)
    found = above(standin.main, 1000)
    assert ours[0] in found and ours[1] in found and found.index(ours[0]) < found.index(ours[1])
    assert not topmost(ours[0]) and not topmost(ours[1]) and top in above(ours[1], 1000)
    monkeypatch.undo()
    assert standin.ask("untop") == "ok"
    drawn(canvas, standin)
    assert topmost(ours[0]) and topmost(ours[1])


def test_two_overlays_over_one_game_come_to_rest(standin, canvas):
    """As `leafpeek run --overlay` and `leafpeek overlay` on one computer. Without knowing each other, each placed itself beneath the other at every drawing."""
    from leafpeek.platform.win.overlay import WinCanvas

    second = WinCanvas()
    both, moved = (canvas, second), []
    try:
        for each in both:
            act = each._act
            each._act = lambda verb, *given, act=act: (moved.append(verb) if verb == "place" else None, act(verb, *given))[1]

        def at_rest(covered):
            for each in both * 2:  # each finds its place
                drawn(each, standin)
            moved.clear()
            before = above(standin.main, 1000)
            for each in both * 5:
                drawn(each, standin)
            ours = [handle for each in both for handle in (each._drawing.handle, each._controls.handle)]
            assert moved == [] and [h for h in above(standin.main, 1000) if h in ours] == [h for h in before if h in ours]
            assert all(topmost(handle) != covered and handle in before for handle in ours) and visible(canvas) and visible(second)

        at_rest(covered=False)
        screen = standin.window.screen
        assert standin.ask(f"cover {screen.x} {screen.y} {screen.width // 2} {screen.height}") == "ok"
        at_rest(covered=True)
        assert standin.ask("uncover") == "ok"
        at_rest(covered=False)
    finally:
        second.close()


def _covered_and_uncovered(standin, each_step):
    """What the stand-in's windows receive over 20 steps, its cover and its topmost window shown and hidden between them:
    (window, message) pairs."""
    screen = standin.window.screen
    assert standin.ask("start-log") == "ok"
    for step in range(20):
        if step % 5 == 1:
            assert standin.ask(f"cover {screen.x + 100} {screen.y + 100} 400 300") == "ok"
        if step % 5 == 3:
            assert standin.ask("uncover") == "ok"
        if step == 10:
            assert standin.ask(f"top {screen.x + 600} {screen.y + 100} 200 200") == "ok"

        if step == 16:
            assert standin.ask("untop") == "ok"
        each_step(step)
    return standin.log()


@pytest.mark.parametrize("owned", [False, True], ids=["cover-of-its-own", "cover-owned-by-the-main-window"])
def test_the_stand_in_receives_no_message_with_the_canvas_that_it_does_not_receive_without_it(owned, capsys):
    """The rules check of spec decision 3, beside a program in another process. The same steps run first with no canvas at all,
    then with one drawing at each step: any message number the stand-in's windows receive only with the canvas fails, and so
    does any message of a failing kind at all, wherever it appears. What both runs share (Windows' own, for a newly shown
    window) is printed for the rules review. A second time with the cover owned by the stand-in's main window, as a game's
    own dialog may be (review 1, fix 12)."""
    from leafpeek.platform.win.overlay import WinCanvas

    standin = StandIn(owned=owned)
    try:
        _no_new_message(standin, WinCanvas, capsys)
    finally:
        standin.stop()


def _no_new_message(standin, WinCanvas, capsys):
    without = _covered_and_uncovered(standin, lambda step: time.sleep(0.1))
    canvas = WinCanvas()
    standin.pump = canvas.wait
    try:
        button = Button(20, 20, 80, 24, "b", lambda: None)
        seen = _covered_and_uncovered(standin, lambda step: drawn(canvas, standin, (Box(10, 10 + step, 100, 50, "#00ff00"), button)))
    finally:
        standin.pump = None
        canvas.close()
    # Message numbers, whichever of the stand-in's windows received them: the shell's messages about a newly shown window land on
    # one window or the other by chance.
    baseline = {number for _, _, number in without}
    only_with = sorted({(window, f"{number:#06x}") for _, window, number in seen if number not in baseline})
    failing = [(when, window, FAILING[number]) for when, window, number in seen + without if number in FAILING]
    with capsys.disabled():
        print(f"\nmessages to the stand-in in both runs: {sorted(f'{n:#06x}' for n in baseline) or 'none'}")
    assert not only_with, f"received only with the canvas: {only_with}"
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

    def overlays():
        return {h for h in windows.top_level_windows() if windows.window_class_of(h) == "LeafPeekOverlay"}

    before = overlays()  # of a LeafPeek that the player runs
    made = WinCanvas()
    try:
        drawn(made, standin)
        start = time.monotonic()
        made.wait(0.5)
        assert 0.45 <= time.monotonic() - start < 0.6
    finally:
        made.close()
    assert not overlays() - before


def test_the_overlay_end_to_end_over_the_stand_in_draws_the_toolbar_a_panel_and_the_settings_window(standin):
    """Plan step 7: `Overlay`, with the platform's finder looking for the stand-in, and `Screen`'s shapes for a made-up view (as
    tests/test_host.py builds them), run for 3 seconds. The controls window shows the Settings button and the open settings
    window and nothing else, the drawing window shows the plugin's panel, and the run ends with no window of ours left."""
    import dataclasses

    from leafpeek import platform
    from leafpeek.overlay import Dialog, Overlay, Text
    from leafpeek.platform.win import windows
    from leafpeek.platform.win.drawing import MARGIN, rect_of
    from test_host import Display, plugin

    screen = Display([plugin("One", [[("Level", "a"), ("12", "b")]], shapes=[Box(10, 300, 200, 40, "#00ff00"), Text(15, 310, "Level 12")])])
    screen.press("Settings")  # opens the settings window
    overlay = Overlay(screen.now, platform=dataclasses.replace(platform.current(), windows=standin.finder))
    canvas, seen = overlay._canvas, {}
    standin.pump = canvas.wait
    end = time.monotonic() + 3

    def until():
        if canvas._visible:
            seen.update(controls=canvas._controls.surface.pixels[..., 3].copy(), drawing=canvas._drawing.surface.pixels[..., 3].copy(),
                        shapes=canvas._shapes, scale=canvas._scale)
        return time.monotonic() > end

    try:
        overlay.run(until=until)
    finally:
        standin.pump = None
    assert seen, "the overlay was never shown"
    shapes, scale, controls = seen["shapes"], seen["scale"], seen["controls"]
    dialog = next(s for s in shapes if isinstance(s, Dialog))
    settings = next(s for s in shapes if isinstance(s, Button) and s.text == "Settings")
    covered = np.zeros(controls.shape, dtype=bool)
    for shape in [s for s in shapes if isinstance(s, Button)] + [dialog]:
        left, top, right, bottom = rect_of(shape, scale)
        covered[max(0, top - MARGIN):bottom + MARGIN, max(0, left - MARGIN):right + MARGIN] = True
        if shape is dialog or shape is settings:
            assert controls[(top + bottom) // 2, (left + right) // 2] > 0, shape
    assert not controls[~covered].any(), "the controls window is not see-through outside its buttons and the settings window"
    assert controls[covered].any()
    box = next(s for s in shapes if isinstance(s, Box) and s.y == 300)  # the plugin's own drawing, in the drawing window
    assert [s for s in shapes if isinstance(s, Text) and s.text == "Level 12"]
    left, top = round(box.x * scale), round(box.y * scale)
    assert seen["drawing"][top:round((box.y + box.height) * scale), left:round((box.x + box.width) * scale)].any()  # an outline
    assert not [h for h in windows.top_level_windows() if windows.window_class_of(h) == "LeafPeekOverlay"]


def test_a_drawing_handed_to_windows_in_part_shows_there_and_leaves_the_rest(standin, canvas):
    """Only the changed part is drawn again and handed to Windows (`prcDirty`): a button moved between two drawings takes the
    mouse at its new place, and no longer at its old one, while an unchanged button keeps it."""
    user32 = _user32()
    still = Button(600, 400, 80, 30, "still", lambda: None)
    drawn(canvas, standin, (Button(100, 100, 80, 30, "moved", lambda: None), still))
    screen = standin.window.screen

    def owner(x, y):
        return user32.WindowFromPoint(wintypes.POINT(screen.x + x, screen.y + y))

    assert owner(140, 115) == canvas._controls.handle and owner(340, 315) == standin.main
    drawn(canvas, standin, (Button(300, 300, 80, 30, "moved", lambda: None), still))
    assert owner(340, 315) == canvas._controls.handle and owner(140, 115) == standin.main
    assert owner(640, 415) == canvas._controls.handle
