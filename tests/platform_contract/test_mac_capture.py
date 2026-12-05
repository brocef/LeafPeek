"""Live checks of Mac capture (design section 5.4; plan step 8). Needs the game open and LEAFPEEK_LIVE=1."""

import os
import sys
import threading
import time

import pytest

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(sys.platform != "darwin" or os.environ.get("LEAFPEEK_LIVE") != "1",
                       reason="needs the game on this Mac and LEAFPEEK_LIVE=1"),
]


@pytest.fixture
def mac():
    from leafpeek import platform

    found = platform.current()
    assert found.permissions.missing() is None, found.permissions.missing()
    window = found.windows.find_game_window()
    assert window is not None, "open the game first"
    yield found, window
    found.frames.close()


def test_a_frame_has_the_drawing_size_and_three_channels(mac):
    found, window = mac
    result = found.frames.grab(window, timeout=5)
    assert result.frame is not None, result
    assert result.frame.pixels.shape == (window.drawing.height, window.drawing.width, 3)


# The left end of the HP bar's red fill at 1366 × 768 (the same in Default and Ideal at that size): x 503 onwards,
# rows 751-764, measured in m0-ten-minutes-2026-12-02 (a pixel there is blue 30, green 47, red 217). The fill's
# left end stays red unless HP is 0. With the channels swapped it would come out blue.
HP_PATCH = (slice(754, 762), slice(504, 512))


def test_colours_are_blue_green_red(mac):
    found, window = mac
    if (window.drawing.width, window.drawing.height) != (1366, 768):
        pytest.skip("the known colour patch is measured at 1366 × 768")
    result = found.frames.grab(window, timeout=5)
    assert result.frame is not None, result
    blue, green, red = result.frame.pixels[HP_PATCH].reshape(-1, 3).mean(axis=0)
    assert red > blue + 100 and red > green + 100, f"HP bar patch is blue {blue:.0f}, green {green:.0f}, red {red:.0f}"


def test_close_returns_within_a_second_while_a_grab_waits(mac):
    found, window = mac
    threading.Thread(target=lambda: found.frames.grab(window, timeout=10), daemon=True).start()
    time.sleep(0.01)
    started = time.monotonic()
    found.frames.close()
    assert time.monotonic() - started < 1.0
