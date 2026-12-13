"""The platform layer's shared types (design section 5)."""

from __future__ import annotations

import re
import sys
import types

import numpy as np
import pytest

from leafpeek import platform
from leafpeek.platform.base import CaptureReason, CaptureResult, Frame, GameWindow, Rect, Size


def make_frame(width=8, height=6):
    window = GameWindow(id=7, owner="wine", title="MapleStory", screen=Rect(10, 20, width, height), drawing=Size(width, height))
    return Frame(pixels=np.zeros((height, width, 3), dtype=np.uint8), time=1.5, window=window)


def test_a_frame_cannot_be_changed_in_place():
    frame = make_frame()
    with pytest.raises(ValueError):
        frame.pixels[0, 0, 0] = 255


def test_a_frame_must_match_its_drawing_size():
    window = GameWindow(id=1, owner="o", title="t", screen=Rect(0, 0, 8, 6), drawing=Size(8, 6))
    with pytest.raises(ValueError, match="drawing size"):
        Frame(pixels=np.zeros((5, 8, 3), dtype=np.uint8), time=0.0, window=window)


def test_a_capture_result_holds_a_frame_or_a_reason_never_both():
    frame = make_frame()
    assert CaptureResult.of(frame).frame is frame
    assert CaptureResult.failed(CaptureReason.MINIMIZED).reason is CaptureReason.MINIMIZED
    with pytest.raises(ValueError):
        CaptureResult(frame=frame, reason=CaptureReason.FAILED)
    with pytest.raises(ValueError):
        CaptureResult(frame=None, reason=None)


def test_local_reasons_match_the_design():
    assert {r.value for r in CaptureReason} == {
        "window_gone", "minimized", "off_screen", "permission_missing", "timed_out", "failed", "stream_lost",
    }


def test_current_refuses_an_unknown_platform():
    with pytest.raises(platform.UnsupportedPlatform, match="not supported"):
        platform.current(system="Plan9")


def test_current_on_windows_without_the_windows_packages_names_the_extra(monkeypatch):
    monkeypatch.setitem(sys.modules, "winrt", None)  # as if PyWinRT were not installed
    with pytest.raises(platform.UnsupportedPlatform, match=re.escape('pip install -e ".[windows]"')):
        platform.current(system="Windows")


def test_current_on_windows_does_not_prepare_the_process(monkeypatch):
    from leafpeek.platform import win
    from leafpeek.platform.win import dpi

    calls = []
    monkeypatch.setitem(sys.modules, "winrt", types.ModuleType("winrt"))
    monkeypatch.setattr(win, "platform", lambda: "the Windows platform")
    monkeypatch.setattr(platform, "prepare_process", lambda *a, **k: calls.append("prepare_process"))
    monkeypatch.setattr(dpi, "set_process_awareness", lambda *a, **k: calls.append("set_process_awareness"))
    assert platform.current(system="Windows") == "the Windows platform"
    assert calls == []


def test_the_windows_platform_does_not_prepare_the_process_and_makes_its_overlay_only_when_asked(monkeypatch):
    from leafpeek.platform import win
    from leafpeek.platform.win import dpi

    calls = []
    monkeypatch.setattr(platform, "prepare_process", lambda *a, **k: calls.append("prepare_process"))
    monkeypatch.setattr(dpi, "set_process_awareness", lambda *a, **k: calls.append("set_process_awareness"))
    made = win.platform()  # makes the finder, frame source and permissions; none touches Windows until used
    assert calls == [] and made.overlay is win._canvas and made.frames.sees_through_other_windows  # part 3: a function, called by Overlay
    made.frames.close()


def test_each_system_has_its_opener_and_any_other_none():
    from leafpeek.platform.mac.desktop import MacOpener
    from leafpeek.platform.win.desktop import WinOpener

    assert platform.opener("Linux") is None
    assert isinstance(platform.opener("Darwin"), MacOpener) and isinstance(platform.opener("Windows"), WinOpener)
