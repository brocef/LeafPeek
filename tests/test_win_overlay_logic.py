"""The Windows canvas's logic with fake Windows libraries that record every call (part 3, acceptance criterion 5). Runs on any
computer: no window is made. The game's window is a number the fakes know; nothing here is ever sent anywhere."""

from __future__ import annotations

import contextlib
import ctypes
import logging

import numpy as np
import pytest

from leafpeek.overlay import Box, Button, Dialog, Dot, Picture, RoundedBox, Text
from leafpeek.platform.base import GameWindow, Rect, Size
from leafpeek.platform.win import _own_windows
from leafpeek.platform.win import controls as mouse
from leafpeek.platform.win import overlay
from leafpeek.platform.win.overlay import HWND_NOTOPMOST, HWND_TOPMOST, WinCanvas
from leafpeek.platform.win.windows import Seen

GAME, COVER, OTHER = 7000, 7100, 7200
AREA = Rect(100, 50, 400, 300)
CHANGING = {"SetWindowPos", "ShowWindow", "UpdateLayeredWindowIndirect", "DestroyWindow", "SetCapture"}
QUESTIONS = {"GetWindow", "GetWindowLongPtrW", "IsIconic", "IsWindow", "IsWindowVisible", "DwmGetWindowAttribute", "GetClassNameW", "look"}


class WindowClass(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("lpfnWndProc", ctypes.py_object), ("hInstance", ctypes.c_void_p),
                ("hCursor", ctypes.c_void_p), ("lpszClassName", ctypes.c_wchar_p)]


def handle_of(value):
    return overlay._number(value)


class Calls(list):
    def named(self, *names):
        return [c for c in self if c[0] in names]


class FakeOwn:
    """user32's window-changing functions and the message pump."""

    def __init__(self, calls, system_ref):
        self.calls, self._system = calls, system_ref
        self.next_handle, self.queue, self.pointer, self.quit_put_back = 1001, [], (0, 0), None
        self.refused_after, self.unregister, self.waits = set(), 1, []  # SetWindowPos fails after these; UnregisterClassW's answer

    def _record(self, name, *arguments):
        self.calls.append((name, *arguments))

    def RegisterClassExW(self, kind):
        self._record("RegisterClassExW")
        return 1

    def UnregisterClassW(self, name, instance):
        self._record("UnregisterClassW", name)
        return self.unregister

    def LoadCursorW(self, instance, name):
        return 0

    def CreateWindowExW(self, ex_style, name, title, style, *rest):
        handle, self.next_handle = self.next_handle, self.next_handle + 1
        self._record("CreateWindowExW", handle, ex_style)
        return handle

    def DefWindowProcW(self, window, message, wparam, lparam):
        self._record("DefWindowProcW", handle_of(window), message)
        return 0

    def SetWindowPos(self, window, after, x, y, width, height, flags):
        self._record("SetWindowPos", handle_of(window), handle_of(after), flags)
        return 0 if handle_of(after) in self.refused_after else 1

    def ShowWindow(self, window, how):
        self._record("ShowWindow", handle_of(window), how)
        return 1

    def UpdateLayeredWindowIndirect(self, window, info_ref):
        info = info_ref._obj
        dirty = info.prcDirty.contents if info.prcDirty else None
        self._record("UpdateLayeredWindowIndirect", handle_of(window),
                     (dirty.left, dirty.top, dirty.right, dirty.bottom) if dirty is not None else None,
                     (info.pptDst.contents.x, info.pptDst.contents.y, info.psize.contents.cx, info.psize.contents.cy))
        return 1

    def DestroyWindow(self, window):
        self._record("DestroyWindow", handle_of(window))
        return 1

    def SetCapture(self, window):
        self._record("SetCapture", handle_of(window))
        return 0

    def ReleaseCapture(self):
        self._record("ReleaseCapture")
        return 1

    def GetMessagePos(self):
        x, y = self.pointer
        return (x & 0xFFFF) | ((y & 0xFFFF) << 16)

    def MsgWaitForMultipleObjects(self, count, handles, wait_all, milliseconds, mask):
        self.waits.append(milliseconds)
        return 0

    def PeekMessageW(self, message_ref, window, low, high, remove):
        if not self.queue:
            return 0
        target, number, wparam, lparam = self.queue.pop(0)
        message = message_ref._obj
        message.hWnd, message.message, message.wParam, message.lParam = target, number, wparam, lparam
        return 1

    def TranslateMessage(self, message_ref):
        return 0

    def DispatchMessageW(self, message_ref):
        message = message_ref._obj
        self._record("DispatchMessageW", message.message)
        return self._system[0].route(handle_of(message.hWnd), message.message, message.wParam, message.lParam)

    def PostQuitMessage(self, code):
        self.quit_put_back = code


SYMBOL_HAS = set("✓✕▲▼▸▾−")  # the fake Segoe UI Symbol's letters; the fake main fonts have every letter below U+2000


class FakeGdi:
    """Drawing contexts, DIB sections and fonts, counted so that the test can see every one is freed. A main font's letters are
    8 pixels wide, 14 high (ascent 11, descent 3); Segoe UI Symbol's 10 wide, 16 high (ascent 12, descent 4)."""

    def __init__(self):
        self.live, self.next, self.buffers, self.selected = set(), 1, {}, {}
        self.fonts, self.font_of, self.texts, self.extents = {}, {}, [], 0  # each font's (face, weight, height); TextOutW calls

    def _face(self, dc):
        return self.fonts[self.font_of[dc]][0] if dc in self.font_of else "Segoe UI"

    def GetGlyphIndicesW(self, dc, text, count, indices, flags):
        symbol = self._face(dc) == "Segoe UI Symbol"
        for i, letter in enumerate(text[:count]):
            has = letter in SYMBOL_HAS if symbol else ord(letter) < 0x2000
            indices[i] = 7 if has else 0xFFFF
        return count

    def GetTextMetricsW(self, dc, metrics_ref):
        metrics = metrics_ref._obj
        metrics.tmAscent, metrics.tmDescent = (12, 4) if self._face(dc) == "Segoe UI Symbol" else (11, 3)
        metrics.tmHeight = metrics.tmAscent + metrics.tmDescent
        return 1

    def _new(self, kind):
        self.next += 1
        self.live.add((kind, self.next))
        return self.next

    def CreateCompatibleDC(self, dc):
        return self._new("dc")

    def DeleteDC(self, dc):
        self.live.discard(("dc", dc))
        return 1

    def CreateDIBSection(self, dc, header_ref, usage, bits_ref, section, offset):
        header = header_ref._obj
        buffer = (ctypes.c_ubyte * (header.biWidth * -header.biHeight * 4))()
        handle = self._new("bitmap")
        self.buffers[handle] = (buffer, header.biWidth, -header.biHeight)
        bits_ref._obj.value = ctypes.addressof(buffer)
        return handle

    def SelectObject(self, dc, thing):
        """A drawing context holds a bitmap and a font at once; selecting one keeps the other."""
        if thing in self.fonts:
            previous, self.font_of[dc] = self.font_of.get(dc, 1), thing
            return previous
        if thing in self.buffers or thing == 1:
            previous, self.selected[dc] = self.selected.get(dc, 1), thing
            return previous
        return 1

    def DeleteObject(self, thing):
        self.live.discard(("bitmap", thing))
        self.live.discard(("font", thing))
        self.buffers.pop(thing, None)
        return 1

    def CreateFontW(self, height, width, escapement, orientation, weight, *rest):
        handle = self._new("font")
        self.fonts[handle] = (rest[-1], weight, height)
        return handle

    def GetTextExtentPoint32W(self, dc, text, count, size_ref):
        self.extents += 1
        symbol = self._face(dc) == "Segoe UI Symbol"
        size_ref._obj.cx, size_ref._obj.cy = (10 if symbol else 8) * count, 16 if symbol else 14
        return 1

    def SetTextColor(self, dc, colour):
        return 0

    def SetBkMode(self, dc, mode):
        return 0

    def TextOutW(self, dc, x, y, text, count):
        self.texts.append((self._face(dc), x, y, text[:count]))
        buffer, width, height = self.buffers[self.selected[dc]]
        for i in range(0, width * height * 4, 4):  # letters cover every pixel
            buffer[i] = buffer[i + 1] = buffer[i + 2] = 255
        return 1


class FakeUser:
    """Questions about windows: the z-order above the game and each window's style."""

    def __init__(self, calls):
        self.calls, self.above, self.records = calls, {}, {}

    def chain(self, *handles):
        """Windows above the game, nearest first."""
        self.above = dict(zip((GAME, *handles), handles))

    def GetWindow(self, handle, command):
        self.calls.append(("GetWindow", handle_of(handle)))
        return self.above.get(handle_of(handle), 0)

    def IsWindow(self, handle):
        self.calls.append(("IsWindow", handle_of(handle)))
        return self.records.get(handle_of(handle), {}).get("exists", True)

    def IsWindowVisible(self, handle):
        self.calls.append(("IsWindowVisible", handle_of(handle)))
        return self.records.get(handle_of(handle), {}).get("visible", True)

    def IsIconic(self, handle):
        self.calls.append(("IsIconic", handle_of(handle)))
        return False

    def GetWindowLongPtrW(self, handle, index):
        self.calls.append(("GetWindowLongPtrW", handle_of(handle)))
        return self.records.get(handle_of(handle), {}).get("style", 0)

    def GetClassNameW(self, handle, buffer, size):
        self.calls.append(("GetClassNameW", handle_of(handle)))
        buffer.value = self.records.get(handle_of(handle), {}).get("class", "Another")[:size - 1]
        return len(buffer.value)


class FakeDwm:
    def __init__(self, calls, user):
        self.calls, self.user = calls, user

    def DwmGetWindowAttribute(self, handle, attribute, value_ref, size):
        self.calls.append(("DwmGetWindowAttribute", handle_of(handle)))
        value = value_ref._obj
        if attribute == 9:
            left, top, width, height = self.user.records.get(handle_of(handle), {}).get("rect", (150, 100, 200, 200))
            value.left, value.top, value.right, value.bottom = left, top, left + width, top + height
        else:
            value.value = 0
        return 0


class Kernel:
    def GetModuleHandleW(self, name):
        return 0


@pytest.fixture(autouse=True)
def as_on_a_mac(monkeypatch):
    """Windows-only parts of ctypes taken away, so that a call to one fails here as it would on a Mac: these tests run anywhere."""
    for name in ("get_last_error", "set_last_error", "WinDLL", "windll", "WinError", "FormatError"):
        monkeypatch.delattr(ctypes, name, raising=False)


@pytest.fixture
def made():
    calls, holder = Calls(), []
    state = {"minimized": False}

    def look(handle):
        calls.append(("look", handle))
        return Seen(handle, "MapleStoryClass", "", True, state["minimized"], False, AREA, True)

    user = FakeUser(calls)
    system = overlay.System(own=FakeOwn(calls, holder), gdi=FakeGdi(), kernel=Kernel(), user=user, dwm=FakeDwm(calls, user),
                            look=look, physical=contextlib.nullcontext, procedure_type=lambda function: function,
                            structures=(WindowClass, _own_windows.BLENDFUNCTION, _own_windows.BITMAPINFOHEADER,
                                        _own_windows.TEXTMETRICW))
    holder.append(system)
    canvas = WinCanvas(system)
    canvas.calls, canvas.system, canvas.state = calls, system, state
    canvas.drawing_window, canvas.controls_window = canvas._drawing.handle, canvas._controls.handle
    yield canvas
    canvas.close()


GAME_WINDOW = GameWindow(id=GAME, owner="MapleStoryClass", title="", screen=AREA, drawing=Size(400, 300))


def placements(canvas):
    return [(c[1], c[2]) for c in canvas.calls.named("SetWindowPos")]


def test_its_two_windows_are_layered_never_activated_and_only_the_drawing_lets_every_click_through(made):
    styles = {c[1]: c[2] for c in made.calls.named("CreateWindowExW")}
    base = overlay.WS_EX_LAYERED | overlay.WS_EX_NOACTIVATE | overlay.WS_EX_TOOLWINDOW
    assert styles == {made.drawing_window: base | overlay.WS_EX_TRANSPARENT, made.controls_window: base}


def test_not_covered_both_are_topmost_controls_above_drawing_and_shown_without_activating(made):
    made.show(GAME_WINDOW, [Box(1, 1, 5, 5)])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]
    assert [c[1:] for c in made.calls.named("ShowWindow")] == [(made.drawing_window, 4), (made.controls_window, 4)]


def test_covered_they_lie_beneath_the_window_above_the_game_and_never_name_the_game(made):
    made.system.user.chain(COVER)
    made.show(GAME_WINDOW, [])
    # a topmost window of ours placed beneath an ordinary one becomes ordinary: nothing is needed first (implement round 3)
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]
    assert all(GAME not in c[1:] for c in made.calls.named(*CHANGING))


def test_covered_by_a_topmost_window_they_go_beneath_it_then_to_the_top_of_the_windows_that_are_not(made):
    made.system.user.chain(COVER)
    made.system.user.records[COVER] = {"style": overlay.WS_EX_TOPMOST}
    made.show(GAME_WINDOW, [])
    # Beneath the topmost cover they became topmost; not topmost then puts them at the top of the windows that are not, which
    # brings them back above a game that was clicked (not topmost alone does nothing to a window already not topmost).
    assert placements(made) == [(made.controls_window, COVER), (made.controls_window, HWND_NOTOPMOST),
                                (made.drawing_window, made.controls_window)]


def test_over_a_topmost_game_they_lie_beneath_the_topmost_cover_and_are_never_made_not_topmost(made):
    made.system.user.chain(COVER)
    made.system.user.records[COVER] = {"style": overlay.WS_EX_TOPMOST}
    made.system.user.records[GAME] = {"style": overlay.WS_EX_TOPMOST}
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_directly_above_the_game_but_topmost_when_they_should_not_be_they_are_placed_again(made):
    made.system.user.chain(made.drawing_window, made.controls_window, COVER)
    made.system.user.records[made.controls_window] = {"style": overlay.WS_EX_TOPMOST}
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_beneath_a_topmost_cover_and_already_directly_above_the_game_nothing_moves(made):
    made.system.user.chain(made.drawing_window, made.controls_window, COVER)
    made.system.user.records[COVER] = {"style": overlay.WS_EX_TOPMOST}
    made.show(GAME_WINDOW, [])
    assert placements(made) == []


def test_a_hidden_window_first_above_the_game_is_passed_over(made):
    # The real game's own hidden text-input windows lie directly above it, and Windows refuses a place beneath them.
    made.system.user.chain(OTHER, COVER)
    made.system.user.records[OTHER] = {"visible": False, "style": overlay.WS_EX_TOPMOST}
    made.system.own.refused_after.add(OTHER)
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_in_place_with_a_hidden_window_between_them_and_the_covered_game_nothing_moves(made):
    made.system.user.chain(OTHER, made.drawing_window, made.controls_window, COVER)
    made.system.user.records[OTHER] = {"visible": False}
    made.show(GAME_WINDOW, [])
    assert placements(made) == []


THEIRS = 7300, 7301  # another LeafPeek's overlay: its window for drawing, which lets every click through, and the one for controls


def beside_another_overlay(made, *chain, topmost=()):
    """The windows above the game, nearest first, with another LeafPeek's among them."""
    made.system.user.chain(*chain)
    drawing, controls = THEIRS
    made.system.user.records.update({drawing: {"class": "LeafPeekOverlay", "style": overlay.WS_EX_TRANSPARENT}, controls: {"class": "LeafPeekOverlay"}})
    for handle in topmost:
        known = made.system.user.records.setdefault(handle, {})
        known["style"] = known.get("style", 0) | overlay.WS_EX_TOPMOST


def test_another_leafpeek_s_overlay_does_not_cover_the_game(made):
    beside_another_overlay(made, *THEIRS, topmost=THEIRS)
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]


@pytest.mark.parametrize("ours_first", [True, False])
def test_topmost_beside_another_overlay_nothing_moves(made, ours_first):
    """Else each would place itself above the other at every drawing."""
    made.show(GAME_WINDOW, [])
    made.calls.clear()
    ours = made.drawing_window, made.controls_window
    beside_another_overlay(made, *(ours + THEIRS if ours_first else THEIRS + ours), topmost=ours + THEIRS)
    made.show(GAME_WINDOW, [])
    assert placements(made) == []


@pytest.mark.parametrize("wrong", ["not topmost", "drawing above controls", "beneath the game"])
def test_beside_another_overlay_they_are_made_topmost_again_when_they_are_not_in_place(made, wrong):
    made.show(GAME_WINDOW, [])
    made.calls.clear()
    ours = made.drawing_window, made.controls_window
    order = {"not topmost": ours, "drawing above controls": ours[::-1], "beneath the game": ()}[wrong]
    beside_another_overlay(made, *order, *THEIRS, topmost=THEIRS if wrong == "not topmost" else ours + THEIRS)
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]


def test_beside_another_overlay_and_a_window_that_does_not_cover_the_game_they_are_topmost(made):
    beside_another_overlay(made, *THEIRS, COVER, topmost=THEIRS)
    made.system.user.records[COVER] = {"rect": (900, 50, 100, 100)}
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]


def test_alone_they_are_made_topmost_at_every_drawing_even_in_place(made):
    """So they rise again above another program's topmost window that does not cover the game."""
    ours = made.drawing_window, made.controls_window
    made.system.user.chain(*ours)
    made.system.user.records.update({handle: {"style": overlay.WS_EX_TOPMOST} for handle in ours})
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]


@pytest.mark.parametrize("name", ["LeafPeekOverlay2", "LeafPeekOverlayOther", "LeafPeekOverla"])
def test_a_window_whose_class_is_only_like_the_overlay_s_covers_the_game(made, name):
    made.system.user.chain(COVER)
    made.system.user.records[COVER] = {"class": name}
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_covered_beside_another_overlay_they_go_beneath_the_cover_and_never_beneath_the_other(made):
    beside_another_overlay(made, *THEIRS, COVER)
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_covered_nothing_moves_wherever_another_overlay_lies(made):
    drawing, controls = made.drawing_window, made.controls_window
    for order in ((drawing, controls, *THEIRS), (*THEIRS, drawing, controls), (THEIRS[0], drawing, THEIRS[1], controls)):
        beside_another_overlay(made, *order, COVER)
        made.show(GAME_WINDOW, [])
        assert placements(made) == []


def test_a_walk_cut_short_keeps_the_placement_before_it(made):
    made.show(GAME_WINDOW, [])
    made.calls.clear()
    made.system.user.above = {GAME: COVER, COVER: OTHER, OTHER: COVER}  # a window met twice: the top was not reached
    made.show(GAME_WINDOW, [])
    assert placements(made) == []
    made.system.user.above = {GAME + i: GAME + i + 1 for i in range(2000)}  # longer than the walk's limit
    made.show(GAME_WINDOW, [])
    assert placements(made) == []
    made.system.user.above = {GAME: COVER}
    made.system.user.records[COVER] = {"exists": False}  # gone during the walk: GetWindow gives 0, as at the top
    made.show(GAME_WINDOW, [])
    assert placements(made) == []


def test_a_walk_cut_short_is_logged_once(made, caplog):
    made.system.user.above = {GAME: COVER, COVER: OTHER, OTHER: COVER}
    with caplog.at_level(logging.INFO, "leafpeek"):
        for _ in range(3):
            made.show(GAME_WINDOW, [])
    assert caplog.text.count("could not all be read") == 1


def test_a_reference_gone_before_it_is_used_moves_nothing_more_and_is_placed_again_next_time(made, caplog):
    made.system.user.chain(COVER)
    made.system.own.refused_after.add(COVER)
    with caplog.at_level(logging.DEBUG, "leafpeek"):
        made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER)]
    assert "placed again at the next drawing" in caplog.text
    made.calls.clear()
    made.system.own.refused_after.clear()
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.controls_window, COVER), (made.drawing_window, made.controls_window)]


def test_a_click_through_or_small_window_above_does_not_cover_the_game(made):
    made.system.user.chain(COVER, OTHER)
    made.system.user.records[COVER] = {"style": overlay.WS_EX_TRANSPARENT}
    made.system.user.records[OTHER] = {"rect": (100 + 396, 50, 100, 100)}  # 4 pixels over the game's right edge
    made.show(GAME_WINDOW, [])
    assert placements(made) == [(made.drawing_window, HWND_TOPMOST), (made.controls_window, HWND_TOPMOST)]


def test_already_in_place_above_the_covered_game_nothing_moves(made):
    made.system.user.chain(made.drawing_window, made.controls_window, COVER)
    made.show(GAME_WINDOW, [])
    assert placements(made) == []


def test_a_minimized_game_hides_both_windows(made):
    made.show(GAME_WINDOW, [Box(1, 1, 5, 5)])
    made.calls.clear()
    made.state["minimized"] = True
    made.show(GAME_WINDOW, [Box(1, 1, 5, 5)])
    assert [c[1:] for c in made.calls.named("ShowWindow")] == [(made.drawing_window, 0), (made.controls_window, 0)]
    assert made.calls.named("SetWindowPos", "UpdateLayeredWindowIndirect") == []


def test_the_game_s_handle_reaches_only_questions_and_every_change_only_our_own_windows(made):
    made.system.user.chain(COVER)
    for _ in range(3):
        made.show(GAME_WINDOW, [Box(1, 1, 5, 5), Button(10, 10, 50, 20, "b", lambda: None)])
        made.wait(0.01)
    made.close()
    own = {made.drawing_window, made.controls_window}
    assert {c[0] for c in made.calls if GAME in c[1:]} <= QUESTIONS
    for call in made.calls.named(*CHANGING):
        assert call[1] in own, call


def test_act_refuses_a_window_not_ours_the_game_anywhere_and_an_insert_after_outside_its_list(made):
    with pytest.raises(ValueError):
        made._act("show", OTHER, 4)
    with pytest.raises(ValueError):
        made._act("place", made.controls_window, OTHER, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        made._act("move", made.controls_window)
    made._game = GAME
    with pytest.raises(ValueError):
        made._act("place", made.controls_window, GAME, 0, 0, 0, 0, 0)
    made._reference = GAME  # even if the game were somehow the reference
    with pytest.raises(ValueError):
        made._act("place", made.controls_window, GAME, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError):
        made._act("show", made.controls_window, GAME)
    made._game = made._reference = None
    assert made.calls.named(*CHANGING) == []
    made._reference = COVER
    made._act("place", made.controls_window, COVER, 0, 0, 0, 0, 0)  # the window above the game, in the same drawing
    made._act("place", made.drawing_window, made.controls_window, 0, 0, 0, 0, 0)


def test_the_game_s_handle_stays_refused_after_the_drawing_that_gave_it(made):
    made.show(GAME_WINDOW, [])
    with pytest.raises(ValueError, match="game"):
        made._act("place", made.controls_window, GAME, 0, 0, 0, 0, 0)
    with pytest.raises(ValueError, match="game"):
        made._act("update", made.controls_window, GAME)


def test_windows_are_made_only_through_act_with_no_parent(made):
    assert [c[0] for c in made.calls][:3] == ["RegisterClassExW", "CreateWindowExW", "CreateWindowExW"]
    with pytest.raises(ValueError, match="no parent"):
        made._act("create", None, 0, overlay.CLASS, "", 0, 0, 0, 1, 1, OTHER, None, 0, None)
    with pytest.raises(ValueError, match="no parent"):
        made._act("create", OTHER, 0, overlay.CLASS, "", 0, 0, 0, 1, 1, None, None, 0, None)
    assert len(made.calls.named("CreateWindowExW")) == 2


def test_unchanged_shapes_are_not_handed_to_windows_again_even_with_new_actions(made):
    made.show(GAME_WINDOW, [Box(1, 1, 5, 5), Button(10, 10, 50, 20, "b", lambda: None)])
    assert len(made.calls.named("UpdateLayeredWindowIndirect")) == 2
    made.show(GAME_WINDOW, [Box(1, 1, 5, 5), Button(10, 10, 50, 20, "b", lambda: None)])
    assert len(made.calls.named("UpdateLayeredWindowIndirect")) == 2
    made.show(GAME_WINDOW, [Box(1, 1, 6, 5), Button(10, 10, 50, 20, "b", lambda: None)])
    assert [c[1] for c in made.calls.named("UpdateLayeredWindowIndirect")][2:] == [made.drawing_window]


def _lparam(x, y):
    return (x & 0xFFFF) | ((y & 0xFFFF) << 16)


def test_the_window_procedure_never_activates_and_drops_the_wheel(made):
    assert made._procedure(made.controls_window, overlay.WM_MOUSEACTIVATE, 0, 0) == overlay.MA_NOACTIVATE
    assert made._procedure(made.controls_window, mouse.WM_MOUSEWHEEL, 0, 0) == 0
    assert made._procedure(made.controls_window, mouse.WM_RBUTTONDOWN, 0, 0) == 0
    assert made.calls.named("DefWindowProcW") == []
    made._procedure(made.controls_window, 0x0084, 0, 0)  # anything else: Windows' own handling
    assert made.calls.named("DefWindowProcW") == [("DefWindowProcW", made.controls_window, 0x0084)]


def test_a_press_two_moves_and_a_release_drag_a_button_with_the_drag_floor_on_until_the_release(made):
    seen = []
    handle = Button(10, 10, 50, 20, "drag me", lambda: seen.append("press"), drag=lambda dx, dy, done: seen.append((dx, dy, done)))
    made.show(GAME_WINDOW, [handle])
    pixels = made._controls.surface.pixels
    assert pixels[0, 0, 3] == 0
    made.system.own.pointer = (130, 70)
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, mouse.MK_LBUTTON, _lparam(30, 20))
    assert seen == ["press"] and made.calls.named("SetCapture") == [("SetCapture", made.controls_window)]
    assert (made._controls.surface.pixels[..., 3] >= overlay.DRAG_FLOOR).all()
    made.system.own.pointer = (140, 60)
    made._procedure(made.controls_window, mouse.WM_MOUSEMOVE, mouse.MK_LBUTTON, 0)
    made.system.own.pointer = (150, 90)
    made._procedure(made.controls_window, mouse.WM_MOUSEMOVE, mouse.MK_LBUTTON, 0)
    made._procedure(made.controls_window, mouse.WM_LBUTTONUP, 0, 0)
    assert seen == ["press", (10.0, -10.0, False), (20.0, 20.0, False), (20.0, 20.0, True)]
    assert made.calls.named("ReleaseCapture") and made._controls.surface.pixels[0, 0, 3] == 0


def test_a_move_without_the_left_button_ends_the_drag(made):
    seen = []
    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "d", lambda: None, drag=lambda dx, dy, done: seen.append(done))])
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, mouse.MK_LBUTTON, _lparam(30, 20))
    made._procedure(made.controls_window, mouse.WM_MOUSEMOVE, 0, 0)
    assert seen == [True] and not made._drag.active and made._controls.surface.pixels[0, 0, 3] == 0


def test_a_click_on_the_dialog_s_background_does_nothing_and_outside_any_button_nothing(made):
    pressed = []
    made.show(GAME_WINDOW, [Dialog(0, 0, 200, 100, (Button(10, 10, 50, 20, "in", lambda: pressed.append(1)),))])
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(150, 80))
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(300, 200))
    assert pressed == [] and made.calls.named("SetCapture") == []
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(20, 15))
    assert pressed == [1]


def test_hiding_or_closing_during_a_drag_ends_it(made):
    seen = []
    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "d", lambda: None, drag=lambda dx, dy, done: seen.append(done))])
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20))
    made.hide()
    assert seen == [True]
    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "d", lambda: None, drag=lambda dx, dy, done: seen.append(done))])
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20))
    made.close()
    assert seen == [True, True]


def test_a_failing_step_in_the_procedure_is_logged_and_answered(made, monkeypatch, caplog):
    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "b", lambda: None)])

    def broken(*given):
        raise RuntimeError("broken")

    monkeypatch.setattr(mouse, "hit", broken)
    with caplog.at_level(logging.ERROR, "leafpeek"):
        assert made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20)) == 0
    assert "window procedure failed" in caplog.text


def test_a_button_whose_action_raises_does_not_end_the_canvas(made):
    def fails():
        raise RuntimeError("the plugin's mistake")

    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "b", fails)])
    assert made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20)) == 0


def test_ctrl_c_inside_the_procedure_is_raised_by_wait_after_dispatch_returns(made):
    def interrupted():
        raise KeyboardInterrupt

    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "b", interrupted)])
    made.system.own.queue.append((made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20)))
    with pytest.raises(KeyboardInterrupt):
        made.wait(10.0)
    assert made.calls.named("DispatchMessageW") == [("DispatchMessageW", mouse.WM_LBUTTONDOWN)]
    made.wait(0.01)  # raised once only


def test_wait_waits_in_windows_at_most_50_ms_at_a_time(made):
    made.wait(0.2)
    assert made.system.own.waits and max(made.system.own.waits) <= 50


def test_messages_arriving_without_end_do_not_hold_wait_past_its_time(made, monkeypatch):
    import time

    def endless(message_ref, *given):
        message_ref._obj.hWnd, message_ref._obj.message = made.controls_window, 0x0084
        return 1

    monkeypatch.setattr(made.system.own, "PeekMessageW", endless)
    start = time.monotonic()
    made.wait(0.1)
    assert time.monotonic() - start < 5  # held by the messages, it would never return


def test_no_error_crosses_back_through_windows_from_the_window_procedure(made, monkeypatch):
    class Broken(dict):
        def get(self, *given):
            raise RuntimeError("broken")

    route = overlay._route(made.system)
    monkeypatch.setattr(made.system, "canvases", Broken())
    assert route(made.controls_window, 0x0084, 0, 0) == 0

    def failing_log(*given, **named):
        raise RuntimeError("the log itself failed")

    monkeypatch.setattr(overlay.log, "exception", failing_log)
    assert route(made.controls_window, 0x0084, 0, 0) == 0
    monkeypatch.setattr(made.system, "canvases", {made.controls_window: made})
    monkeypatch.setattr(mouse, "hit", lambda *given: (_ for _ in ()).throw(RuntimeError("broken")))
    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "b", lambda: None)])
    assert made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20)) == 0


def test_wait_puts_back_a_quit_it_did_not_ask_for(made):
    made.system.own.queue.append((0, overlay.WM_QUIT, 3, 0))
    made.wait(10.0)
    assert made.system.own.quit_put_back == 3 and made.calls.named("DispatchMessageW") == []


def test_wait_returns_early_once_a_drag_move_was_handled_and_smooth_has_passed(made):
    import time

    made.show(GAME_WINDOW, [Button(10, 10, 50, 20, "d", lambda: None, drag=lambda *given: None)])
    made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(30, 20))
    made._procedure(made.controls_window, mouse.WM_MOUSEMOVE, 1, 0)
    start = time.monotonic()
    made.wait(10.0)
    assert time.monotonic() - start < 5 and not made._drag.moved


def test_close_twice_destroys_both_windows_once_and_frees_everything(made):
    made.show(GAME_WINDOW, [Text(5, 5, "words"), Button(10, 10, 50, 20, "b", lambda: None)])
    made.close()
    made.close()
    assert sorted(c[1] for c in made.calls.named("DestroyWindow")) == sorted([made.drawing_window, made.controls_window])
    assert made.calls.named("UnregisterClassW") == [("UnregisterClassW", "LeafPeekOverlay")]
    assert made.system.gdi.live == set() and made.system.canvases == {}
    made.show(GAME_WINDOW, [])  # nothing once closed
    made.hide()
    assert len(made.calls.named("DestroyWindow")) == 2


def test_a_bitmap_that_cannot_be_selected_is_freed(made, monkeypatch):
    gdi = made.system.gdi
    before = set(gdi.live)
    monkeypatch.setattr(gdi, "SelectObject", lambda dc, thing: 0)
    with pytest.raises(OSError):
        overlay.Surface(gdi, made.system.structures, 10, 10)
    assert gdi.live == before


def test_a_class_windows_refused_to_unregister_keeps_its_procedure_and_is_used_again(made):
    system = made.system
    system.own.unregister = 0
    made.close()
    assert system.registered and system.route is not None
    again = WinCanvas(system)
    try:
        assert len(made.calls.named("RegisterClassExW")) == 1
    finally:
        system.own.unregister = 1
        again.close()
    assert not system.registered and system.route is None


# Fonts by face and weight, marks from Segoe UI Symbol, the measure, and buttons drawn from shapes (overlay canvases item, step 3)


def test_fonts_are_made_with_the_table_s_face_and_weight_and_two_weights_are_two_fonts_and_two_pictures(made):
    """Criterion 6, the Windows half."""
    made.show(GAME_WINDOW, [Text(5, 5, "ab"), Text(5, 30, "ab", face="system", weight=600), Text(5, 60, "ab", face="system", weight=400),
                            Text(5, 90, "ab", face="mono", weight=600), Button(10, 120, 50, 20, "b", lambda: None, weight=700)])
    made_fonts = {(face, weight) for face, weight, _ in made.system.gdi.fonts.values()}
    # semibold at 12 pixels is made in bold (`drawing.at_size`): Windows draws Segoe UI Semibold lighter than regular there
    assert made_fonts == {("Consolas", 500), ("Segoe UI", 400), ("Consolas", 700), ("Segoe UI", 700)}
    assert {height for _, _, height in made.system.gdi.fonts.values()} == {-12}
    text = made.text
    regular, bold = text.coverage("same", ("Segoe UI", 400), 12), text.coverage("same", ("Segoe UI", 700), 12)
    assert regular is not bold and {key for key in text._kept if key[0] == "same"} == {("same", "Segoe UI", 400, 12),
                                                                                      ("same", "Segoe UI", 700, 12)}


def test_semibold_is_made_as_semibold_from_14_pixels_and_as_bold_below(made):
    made.show(GAME_WINDOW, [Text(5, 5, "ab", size=13, face="system", weight=600), Text(5, 30, "ab", size=14, face="system", weight=650)])
    made_fonts = {(face, weight, height) for face, weight, height in made.system.gdi.fonts.values()}
    assert {("Segoe UI", 700, -13), ("Segoe UI Semibold", 600, -14)} <= made_fonts
    assert not {font for font in made_fonts if font[0] == "Segoe UI Semibold" and font[2] > -14}


def test_a_mark_the_main_font_lacks_is_measured_and_drawn_from_segoe_ui_symbol_on_one_baseline(made):
    """Criterion 11, the fake half."""
    text, gdi = made.text, made.system.gdi
    assert text.measure("ok ✓▲", ("Segoe UI", 600), 12) == (3 * 8 + 2 * 10, 12 + 4)  # ascent the larger, descent the larger
    gdi.texts.clear()
    found = text.coverage("ok ✓▲", ("Segoe UI", 600), 12)
    assert found.shape == (16, 4 + 44 + 4)  # room at each end for ink past the measured width
    assert gdi.texts == [("Segoe UI", 4, 1, "ok "), ("Segoe UI Symbol", 4 + 24, 0, "✓▲")]  # the main font's top 1 lower: one baseline
    symbol = [(weight, height) for face, weight, height in gdi.fonts.values() if face == "Segoe UI Symbol"]
    assert symbol == [(400, -12)]  # regular, whatever the main text's weight, and one for the size
    text.measure("✓", ("Consolas", 700), 12)
    assert [(weight, height) for face, weight, height in gdi.fonts.values() if face == "Segoe UI Symbol"] == [(400, -12)]
    assert ("Segoe UI Symbol", 400, 12) in text._fonts


def test_a_letter_neither_font_has_stays_with_the_main_font_where_font_linking_draws_it(made):
    """Criterion 11: Korean and Chinese letters, which the fake main font and the fake Segoe UI Symbol both lack, stay one main run."""
    text, gdi = made.text, made.system.gdi
    for words in ("메이플", "枫叶", "Lv 메이플 枫叶"):
        gdi.texts.clear()
        assert text.measure(words, ("Segoe UI", 400), 12) == (8 * len(words), 14)
        text.coverage(words, ("Segoe UI", 400), 12)
        assert gdi.texts == [("Segoe UI", 4, 0, words)]


def test_close_deletes_every_font_of_every_weight_segoe_ui_symbol_s_included(made):
    made.show(GAME_WINDOW, [Text(5, 5, "a ✓", face="system", weight=w) for w in (400, 600, 700)])
    assert any(face == "Segoe UI Symbol" for face, _, _ in made.system.gdi.fonts.values())
    made.close()
    assert made.system.gdi.live == set()


def test_the_measure_is_in_pixels_of_the_game_s_picture_and_kept_in_screen_pixels(made):
    """Final check: a kept width is in screen pixels, divided by the scale after the lookup."""
    gdi = made.system.gdi
    assert made.measure("abc", 12, "system", 400, 1.0) == 24.0
    before = gdi.extents
    assert made.measure("abc", 11, "system", 400, 1.1) == pytest.approx(24 / 1.1)  # 11 x 1.1 rounds to the same 12 pixels
    assert gdi.extents == before  # kept: GDI was not asked again
    assert made.measure("abc", 12, "system", 400, 2.0) == 24 / 2  # a 24-pixel font: measured again
    assert gdi.extents > before
    made._measures.update({(str(i), 1, "mono", 400): 1 for i in range(overlay.WinCanvas.KEPT - len(made._measures))})
    made.measure("new", 12, "mono", 400, 1.0)
    assert len(made._measures) == 1  # cleared when full


def test_a_change_to_a_button_s_drawn_shape_or_a_dialog_s_frame_is_drawn_again(made):
    """Criterion 9: what a button looks like includes its face, weight and drawing."""
    def show(*shapes):
        before = len(made.calls.named("UpdateLayeredWindowIndirect"))
        made.show(GAME_WINDOW, list(shapes))
        return [c[1] for c in made.calls.named("UpdateLayeredWindowIndirect")[before:]]

    def switch(fill):
        return Button(10, 10, 40, 20, "", lambda: None, drawn=(RoundedBox(10, 10, 40, 20, fill, 1, 10, 10), Dot(40, 20, 14, "#ffffff")))

    show(switch("#2a3a30"))
    assert show(switch("#2a3a30")) == []
    assert show(switch("#9be37a")) == [made.controls_window]
    assert show(Button(10, 10, 40, 20, "b", lambda: None)) == [made.controls_window]
    assert show(Button(10, 10, 40, 20, "b", lambda: None, weight=700)) == [made.controls_window]
    assert show(Dialog(0, 0, 100, 100)) == [made.controls_window]
    assert show(Dialog(0, 0, 100, 100, framed=False)) == [made.controls_window]


def test_surfaces_and_dots_go_to_the_drawing_window_and_a_drawn_button_takes_its_whole_rectangle(made):
    made.show(GAME_WINDOW, [RoundedBox(10, 10, 50, 30, "#203040", 1, 8, 2), Dot(100, 100, 7, "#40ff80"),
                            Button(200, 200, 40, 20, "", lambda: None, drawn=(RoundedBox(200, 200, 40, 20, "#ffffff", 1, 10, 10),))])
    picture, controls = made._drawing.surface.pixels, made._controls.surface.pixels
    assert picture[20, 30, 3] == 255 and picture[100, 100, 3] > 0 and controls[20, 30, 3] == 0
    assert (controls[200:220, 200:240, 3] >= 1).all() and tuple(controls[200, 200]) == (0, 0, 0, 1)  # a clear corner still takes clicks


def test_a_picture_goes_to_the_drawing_window_or_its_button_and_is_drawn_again_only_when_it_changed(made):
    """The item-icons item: an icon in a table's row, and in a row that can be clicked, which is a button."""
    first, second = np.full((4, 4, 4), 255, np.uint8), np.full((4, 4, 4), 200, np.uint8)

    def show(free, held):
        before = len(made.calls.named("UpdateLayeredWindowIndirect"))
        made.show(GAME_WINDOW, [Picture(10, 10, 8, 8, free), Button(200, 200, 40, 20, "", lambda: None, drawn=(Picture(204, 204, 8, 8, held),))])
        return [c[1] for c in made.calls.named("UpdateLayeredWindowIndirect")[before:]]

    show(first, first)
    picture, controls = made._drawing.surface.pixels, made._controls.surface.pixels
    assert tuple(picture[12, 12]) == (255, 255, 255, 255) and tuple(controls[206, 206]) == (255, 255, 255, 255)
    assert controls[12, 12, 3] == 0 and picture[206, 206, 3] == 0
    assert show(first.copy(), first) == []  # the same picture again
    assert show(second, first) == [made.drawing_window]
    assert show(second, second) == [made.controls_window]


class _Glyphs:
    """GDI as far as `GdiText.runs` asks it: fonts made and selected, and glyph indices, where the main font lacks ✓ and the
    fallback font's check fails with GDI_ERROR."""

    def __init__(self) -> None:
        self.selected = None

    def CreateCompatibleDC(self, dc):  # noqa: N802  (GDI's own names)
        return 1

    def CreateFontW(self, *given):  # noqa: N802
        return given[-1]  # the face's name stands for the font

    def SelectObject(self, dc, font):  # noqa: N802
        previous, self.selected = self.selected, font
        return previous

    def GetGlyphIndicesW(self, dc, text, count, indices, flags):  # noqa: N802
        if self.selected == overlay.SYMBOL[0]:
            return overlay.GDI_ERROR
        for number, letter in enumerate(text):
            indices[number] = overlay.MISSING if letter == "✓" else 1
        return count


def test_a_gdi_error_on_the_fallback_s_check_leaves_the_letters_with_the_main_font():
    """Canvases review note B: where GDI cannot say whether Segoe UI Symbol has a letter, it is taken to lack it, so the letter is
    not moved to a font not known to have it; where GDI cannot say for the main font, the text stays with it, as before."""
    text = overlay.GdiText(_Glyphs(), None)
    assert text.runs("ok ✓", ("Segoe UI", 500), 12) == [("ok ✓", ("Segoe UI", 500))]
    assert text._has("ok", unknown=True) == [True, True]
    text._use(overlay.SYMBOL, 12)
    assert text._has("✓", unknown=False) == [False] and text._has("✓", unknown=True) == [True]


def test_the_pointer_is_read_with_getcursorpos_in_physical_pixels(made):
    """The new overlay layout's criterion 16, on Windows with fakes: one question to Windows, in the canvas's own pixels; None
    when Windows does not answer."""
    asked = []

    def where(point_ref):
        asked.append(True)
        point = point_ref._obj
        point.x, point.y = 640, 360
        return 1

    made.system.user.GetCursorPos = where
    assert made.pointer() == (640.0, 360.0) and asked == [True]
    made.system.user.GetCursorPos = lambda point_ref: 0
    assert made.pointer() is None


def test_a_scroll_area_changes_only_the_controls_window_and_only_inside_it(made):
    """The Development panel item, plan steps 5 and 8: the drawing window draws nothing for a scroll area, and the controls
    window takes the mouse inside it and nowhere else; a button in it is painted as without it."""
    from leafpeek.overlay import ScrollArea
    shapes = [RoundedBox(10, 10, 150, 120, "#203040", 1, 8, 2), Button(20, 100, 40, 20, "b", lambda: None)]
    made.show(GAME_WINDOW, shapes)
    before = made._drawing.surface.pixels.copy(), made._controls.surface.pixels.copy()
    made.show(GAME_WINDOW, [shapes[0], ScrollArea(10, 30, 150, 100, print), shapes[1]])
    after = made._controls.surface.pixels
    assert (made._drawing.surface.pixels == before[0]).all()
    assert (after[30:130, 10:160, 3] >= 1).all() and (after[100:120, 20:60] == before[1][100:120, 20:60]).all()
    outside = after.copy()
    outside[30:130, 10:160] = before[1][30:130, 10:160]
    assert (outside == before[1]).all()


def test_a_wheel_message_inside_a_scroll_area_scrolls_it_and_outside_it_is_dropped(made):
    """The Development panel item, plan step 8: a wheel message carries the pointer in screen pixels; the controls window lies on
    the game's drawing area (AREA), so the window point is the screen point less its corner. Either way the message is taken."""
    from leafpeek.overlay import ScrollArea
    turns = []
    made.show(GAME_WINDOW, [ScrollArea(10, 40, 100, 100, turns.append), Button(20, 60, 40, 20, "b", lambda: None)])
    screen = lambda x, y: _lparam(AREA.x + x, AREA.y + y)  # noqa: E731
    assert made._procedure(made.controls_window, mouse.WM_MOUSEWHEEL, (-120 & 0xFFFF) << 16, screen(50, 100)) == 0
    assert made._procedure(made.controls_window, mouse.WM_MOUSEWHEEL, 240 << 16, screen(30, 70)) == 0  # over its button too
    assert made._procedure(made.controls_window, mouse.WM_MOUSEWHEEL, (-120 & 0xFFFF) << 16, screen(150, 100)) == 0
    assert made._procedure(made.controls_window, mouse.WM_MOUSEHWHEEL, 120 << 16, screen(50, 100)) == 0
    assert turns == [1, -2] and made.calls.named("DefWindowProcW") == []
    pressed = made._procedure(made.controls_window, mouse.WM_LBUTTONDOWN, 1, _lparam(50, 120))
    assert pressed == 0 and turns == [1, -2] and made.calls.named("SetCapture") == []  # a press on its body: taken, nothing done
