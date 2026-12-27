"""Every window size the game offers on a 2560 × 1440 screen, with UI Size Ideal (a private test: it needs the recording).

At each size the player picked up mesos and opened the same shop. The last three are full screen; the first of them has black bars left and right.
"""

from __future__ import annotations

import cv2
import pytest

from leafpeek.engine.analysis import ReadArea, analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data

FRAMES = data.recording_path("sizes-lg-2026-12-03") / "frames"
pytestmark = [pytest.mark.owner_data, pytest.mark.skipif(not FRAMES.exists(), reason="needs the project owner's recording")]  # reads the owner's recordings
SIZES = {"1366 × 768": (1, 117), "1024 × 768": (118, 197), "1280 × 720": (198, 282), "1920 × 1080": (283, 367), "1920 × 1200": (368, 476),
         "2560 × 1440": (477, 575), "1024 × 768 full screen": (576, 655), "1280 × 720 full screen": (656, 725), "1366 × 768 full screen": (726, 819)}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.parametrize("size", SIZES)
def test_everything_is_read_at_every_size(size):
    first, last = SIZES[size]
    amounts, shops, levels, frames = set(), set(), 0, 0
    for number in range(first, last + 1, 2):
        pixels = cv2.imread(str(FRAMES / f"{number:06d}.png"))
        areas: dict[str, ReadArea] = {}
        readings = analyse(pixels, BUILT_IN_EXTENSIONS, areas)
        frames += 1
        levels += readings["level"].value == 42
        amounts |= {(line.kind, line.amount) for line in readings["gain_lines"].value or () if line}
        if shop := readings["shop"].value:
            shops.add((shop.stock[0] and shop.stock[0].name, shop.own[0] and shop.own[0].name))
        for name, area in areas.items():
            if (name, area.reason) == ("inventory_part", "off_screen"):  # the bag's scroll bar can lie beyond a small window's edge
                assert readings["inventory"].value is not None and readings["inventory_part"].reason == "off_screen"
                continue
            assert 0 <= area.x and area.x + area.width <= pixels.shape[1] and area.y + area.height <= pixels.shape[0]
    assert levels >= 0.8 * frames
    assert amounts == {("mesos", 10)}
    assert ("Red Potion", "Blood Avarice") in shops or size == "1280 × 720"  # the shop was not opened there
