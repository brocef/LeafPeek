"""Finding the game's window on Windows (spec decision 2), with made-up window records modelled on the survey: the game
borderless in full screen at (0, 0, 2560 x 1440) on the primary monitor, and a second monitor at x -2560.

The pure choice and reason logic runs on any computer; the last test needs Windows."""

from __future__ import annotations

import sys

import pytest

from leafpeek.platform.base import CaptureReason, GameWindow, Rect, Size
from leafpeek.platform.win.windows import GAME_CLASS, Seen, WinWindowFinder, choose, reason, refreshed, window_from


def seen(handle=0x207BC, window_class=GAME_CLASS, title="MapleStory", visible=True, minimized=False, cloaked=False,
         inside=Rect(0, 0, 2560, 1440), on_monitor=True, frame=None):
    return Seen(handle, window_class, title, visible, minimized, cloaked, inside, on_monitor, frame)


def test_only_a_visible_unminimized_game_class_window_of_at_least_800_by_600_is_chosen():
    game = seen()
    assert choose([game]) is game
    assert choose([seen(visible=False)]) is None
    assert choose([seen(minimized=True)]) is None
    assert choose([seen(inside=Rect(0, 0, 799, 600))]) is None
    assert choose([seen(inside=Rect(0, 0, 800, 599))]) is None
    assert choose([seen(inside=Rect(0, 0, 800, 600))]) is not None
    assert choose([]) is None


def test_the_largest_of_two_game_windows_wins():
    small, large = seen(handle=1, inside=Rect(-2560, 0, 1366, 768)), seen(handle=2, inside=Rect(0, 0, 2560, 1440))
    assert choose([small, large]) is large and choose([large, small]) is large


def test_a_window_titled_maplestory_of_another_class_is_never_chosen():
    discord = seen(handle=9, window_class="Chrome_WidgetWin_1", title="MapleStory Classic World - Discord")
    assert choose([discord]) is None
    assert choose([discord, seen()]).window_class == GAME_CLASS


def test_the_class_can_be_given_so_tests_can_find_their_own_window():
    own = seen(window_class="TkTopLevel", title="LeafPeek test", inside=Rect(200, 230, 1000, 700))
    assert choose([own]) is None
    assert choose([own], window_class="TkTopLevel") is own


def test_the_game_window_is_built_from_the_drawing_area():
    window = window_from(seen(inside=Rect(-2560, 31, 1366, 768)))
    assert window == GameWindow(id=0x207BC, owner=GAME_CLASS, title="MapleStory", screen=Rect(-2560, 31, 1366, 768),
                                drawing=Size(1366, 768))


def test_the_frame_is_the_visible_window_and_stays_the_last_one_while_minimized():
    """A browser's picture of the window holds its title bar, so the overlay needs where all of it stands."""
    whole = Rect(99, 69, 1368, 800)
    window = window_from(seen(inside=Rect(100, 100, 1366, 768), frame=whole))
    assert window.frame == whole and window.screen == Rect(100, 100, 1366, 768)
    minimized = seen(minimized=True, inside=Rect(0, 0, 0, 0), frame=Rect(-32000, -32000, 160, 28))
    assert refreshed(window, minimized).frame == whole
    moved = Rect(199, 69, 1368, 800)
    assert refreshed(window, seen(inside=Rect(200, 100, 1366, 768), frame=moved)).frame == moved
    assert window_from(seen()).frame is None  # Windows did not say


def test_each_reason_without_a_picture_in_the_table_s_order():
    assert reason(None) == (CaptureReason.WINDOW_GONE, "")
    assert reason(seen(window_class="SomethingElse")) == (CaptureReason.WINDOW_GONE, "")  # Windows reused the handle
    assert reason(seen(minimized=True, cloaked=True, on_monitor=False)) == (CaptureReason.MINIMIZED, "")
    assert reason(seen(cloaked=True, on_monitor=False)) == (CaptureReason.OFF_SCREEN, "hidden by Windows")
    assert reason(seen(on_monitor=False)) == (CaptureReason.OFF_SCREEN, "")
    assert reason(seen()) is None
    assert reason(seen(window_class="TkTopLevel"), window_class="TkTopLevel") is None


def test_refresh_keeps_the_last_geometry_while_minimized_and_loses_a_window_whose_class_changed():
    before = window_from(seen())
    assert refreshed(before, None) is None
    assert refreshed(before, seen(window_class="Notepad")) is None
    assert refreshed(before, seen(minimized=True, inside=Rect(0, 0, 0, 0))) == before
    moved = refreshed(before, seen(inside=Rect(-2560, 0, 2560, 1440)))
    assert moved.screen == Rect(-2560, 0, 2560, 1440) and moved.drawing == Size(2560, 1440)


def test_backing_scale_is_one_because_screen_units_are_physical_pixels():
    assert WinWindowFinder().backing_scale(window_from(seen())) == 1.0


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_on_windows_the_finder_gives_a_window_of_the_game_s_class():
    window = WinWindowFinder().find_game_window()
    if window is None:
        pytest.skip("the game is not open")  # the finder on a window of the tests' own is in platform_contract/test_win_own_window.py
    assert window.owner == GAME_CLASS and window.drawing.width >= 800 and window.drawing.height >= 600


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_every_system_function_has_its_result_and_argument_types_declared():
    # Review round 2, fix 1: a declaration once ended up inside a comment and never ran; this would have caught it.
    import ctypes

    from leafpeek.platform.win import _system

    dwm = _system.dwmapi().DwmGetWindowAttribute
    assert dwm.restype is ctypes.c_long and len(dwm.argtypes) == 4
    user32 = _system.user32()
    for name in ("SetProcessDpiAwarenessContext", "SetThreadDpiAwarenessContext", "EnumWindows", "GetClassNameW",
                 "InternalGetWindowText", "IsWindow", "IsWindowVisible", "IsIconic", "GetClientRect", "ClientToScreen",
                 "MonitorFromRect", "GetWindow", "GetWindowLongPtrW"):
        function = getattr(user32, name)
        assert function.argtypes, name
    from leafpeek.platform.win import _own_windows  # part 3: the overlay's own windows

    own = _own_windows.own_windows()
    for name in ("RegisterClassExW", "UnregisterClassW", "CreateWindowExW", "DestroyWindow", "DefWindowProcW", "ShowWindow",
                 "SetWindowPos", "UpdateLayeredWindowIndirect", "SetCapture", "GetMessagePos", "MsgWaitForMultipleObjects",
                 "PeekMessageW", "TranslateMessage", "DispatchMessageW", "LoadCursorW"):
        function = getattr(own, name)
        assert function.restype is not None and function.argtypes is not None, name  # GetMessagePos takes none
    assert own.ReleaseCapture.argtypes is not None and own.PostQuitMessage.argtypes
    gdi = _own_windows.gdi32()
    for name in ("CreateCompatibleDC", "DeleteDC", "CreateDIBSection", "SelectObject", "DeleteObject", "CreateFontW",
                 "SetTextColor", "SetBkMode", "TextOutW", "GetTextExtentPoint32W"):
        function = getattr(gdi, name)
        assert function.restype is not None and function.argtypes, name
    assert _own_windows.kernel32().GetModuleHandleW.argtypes
    assert own is not _system.user32()  # declaring the overlay's functions changes none of _system's
    from leafpeek.platform.win import _jobs

    kernel32 = _jobs.kernel32()
    for name in ("CreateJobObjectW", "SetInformationJobObject", "AssignProcessToJobObject", "TerminateJobObject", "CloseHandle"):
        function = getattr(kernel32, name)
        assert function.restype is not None and function.argtypes, name
