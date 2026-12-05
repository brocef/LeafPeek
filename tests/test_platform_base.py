"""The platform layer's shared types (design section 5)."""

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
