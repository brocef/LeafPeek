"""Live checks of capture on whichever platform this runs on (design section 5.4): the same checks on a Mac and on Windows.
Needs the game open and LEAFPEEK_LIVE=1. The Windows rules that need no game are checked on a window the tests make
themselves, in test_win_own_window.py."""

from __future__ import annotations

import os
import threading
import time

import pytest

from leafpeek.platform.base import CaptureReason

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("LEAFPEEK_LIVE") != "1", reason="needs the game on this computer and LEAFPEEK_LIVE=1"),
]


def _platform():
    from leafpeek import platform

    try:
        return platform.current()
    except platform.UnsupportedPlatform as error:
        pytest.skip(str(error))


@pytest.fixture
def live():
    found = _platform()
    assert found.permissions.missing() is None, found.permissions.missing()
    window = found.windows.find_game_window()
    assert window is not None, "open the game first"
    yield found, window
    found.frames.close()


def test_a_frame_has_the_drawing_size_and_three_channels(live):
    found, window = live
    result = found.frames.grab(window, timeout=5)
    assert result.frame is not None, result
    assert result.frame.pixels.shape == (window.drawing.height, window.drawing.width, 3)


# The left end of the HP bar's red fill at 1366 × 768 (the same in Default and Ideal at that size): x 503 onwards,
# rows 751-764, measured in m0-ten-minutes-2026-12-02 (a pixel there is blue 30, green 47, red 217). The fill's
# left end stays red unless HP is 0. With the channels swapped it would come out blue.
HP_PATCH = (slice(754, 762), slice(504, 512))


def test_colours_are_blue_green_red(live):
    found, window = live
    if (window.drawing.width, window.drawing.height) != (1366, 768):
        pytest.skip("the known colour patch is measured at 1366 × 768")
    result = found.frames.grab(window, timeout=5)
    assert result.frame is not None, result
    blue, green, red = result.frame.pixels[HP_PATCH].reshape(-1, 3).mean(axis=0)
    assert red > blue + 100 and red > green + 100, f"HP bar patch is blue {blue:.0f}, green {green:.0f}, red {red:.0f}"


def test_close_returns_within_a_second_in_the_middle_of_grabs(live):
    # The game keeps sending pictures, so this closes while grabs follow one another rather than while one waits for a
    # picture; closing while a grab waits is tested on a still window of the tests' own (test_win_own_window.py).
    found, window = live
    assert found.frames.grab(window, timeout=5).frame is not None  # the capture is running before close is tested
    grabbing, ended = threading.Event(), []

    def keep_grabbing():  # grabs until the source is closed, so that close always meets a grab under way
        while True:
            grabbing.set()
            result = found.frames.grab(window, timeout=10)
            if result.frame is None:
                ended.append(result)
                return

    thread = threading.Thread(target=keep_grabbing, daemon=True)
    thread.start()
    assert grabbing.wait(5)
    time.sleep(0.05)
    started = time.monotonic()
    found.frames.close()
    thread.join(1.0)
    assert time.monotonic() - started < 1.0 and not thread.is_alive()
    assert ended and ended[0].reason is CaptureReason.FAILED


def test_three_frame_sources_one_after_another_each_give_a_frame():
    for _ in range(3):
        found = _platform()
        window = found.windows.find_game_window()
        assert window is not None, "open the game first"
        try:
            result = found.frames.grab(window, timeout=5)
            assert result.frame is not None, result
        finally:
            found.frames.close()
