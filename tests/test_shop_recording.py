"""The shop reader on real recordings (private tests: they need the recordings, and are skipped without them)."""

from __future__ import annotations

import time

import cv2
import numpy as np
import pytest

from leafpeek.builtin.shop import EXTENSION
from leafpeek.engine.analysis import analyse
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data

SHOP = data.recording_path("sweatbottom-shop")
pytestmark = [pytest.mark.owner_data, pytest.mark.skipif(not SHOP.exists(), reason="needs the project owner's recordings")]  # reads the owner's recordings

# Written down by eye. The price differs by side: what the player sells for, and what the shop asks.
STOCK = {"Red Potion": 50, "Orange Potion": 150, "White Potion": 350, "Blue Potion": 220, "Apple": 20, "Egg": 30, "Meat": 80, "Orange": 50,
         "Lemon": 150, "Pure Water": 1120, "Unagi": 1000, "Return Scroll - Nearest Town": 400, "Return Scroll to Sleepywood": 600,
         "Arrows for Bows": 1, "Arrows for Crossbows": 1, "Subi Throwing Stars": 500}
BOUGHT_BACK = {"Snail Shell": 3, "Slime Bubble": 50, "Squishy Liquid": 18, "Tree Branch": 15, "Leaf": 22, "Wild Boar Tooth": 75}
OWN = {"Blood Avarice": 12000, "Blue Bamboo Hat": 1500, "Mithril Maul": 6500, "Red Sauna Robe": 5400, "Sky Sneak Pants": 2000, "Niam": 9000,
       "Bronze Ore": 20, "Iron Ore": 20, "Mithril Ore": 40, "Silver Ore": 80, "Orihalcon Ore": 100, "Gold Ore": 60, "Black Crystal Ore": 500,
       "Firewood": 17, "Fire Boar's Tooth": 32, "Wild Boar Tooth": 25, "Leaf": 11, "Tree Branch": 5, "Squishy Liquid": 6, "Slime Bubble": 50,
       "Snail Shell": 1, "Horny Mushroom Cap": 22, "Charm of the Undead": 24, "Stiff Feather": 10, "Fragment of Magic": 10, "Animal Fur Bundle": 10}
MESOS = [46668, 46671, 46721, 46739, 46754, 46776, 46851, 46979, 47132]


def frames(path, step=1):
    return [cv2.imread(str(f)) for f in sorted((path / "frames").glob("*.png"))[::step]]


@pytest.mark.owner_data  # reads the owner's recordings
def test_the_shop_is_read_and_covered_rows_never_wrongly():
    mesos, read, closed = [], 0, 0
    for pixels in frames(SHOP):
        reading = analyse(pixels, [EXTENSION])["shop"]
        shop = reading.value
        if shop is None:
            assert reading.reason == "not_open"
            closed += 1
            continue
        for rows, known in ((shop.stock, BOUGHT_BACK if shop.buy_back else STOCK), (shop.own, OWN)):
            for item in rows:
                assert item is None or known.get(item.name) == item.price, item
                read += item is not None
        if shop.mesos is not None and mesos[-1:] != [shop.mesos]:
            mesos.append(shop.mesos)
    assert closed == 12 and mesos == MESOS and read == 771  # every row that nothing covers


@pytest.mark.owner_data  # reads the owner's recordings
def test_no_other_recording_shows_an_npc_shop():
    for path in SHOP.parent.iterdir():
        for pixels in frames(path, 40) if path.name not in (SHOP.name, "sizes-lg-2026-12-03", "auto-session-20261204-105026") else ():
            assert pixels is None or analyse(pixels, [EXTENSION])["shop"].value is None, path.name


@pytest.mark.owner_data  # reads the owner's recordings
def test_stars_that_can_be_recharged():
    found = set()
    for n in range(235, 280, 2):
        shop = analyse(cv2.imread(str(SHOP.parent / f"auto-session-20261204-105026/frames/{n:06}.png")), [EXTENSION])["shop"].value
        found |= {(i.name, i.price, i.count) for i in shop.own if i and "Throwing" in i.name}
    assert found == {("Kumbi Throwing Stars", 1527, 44), ("Kumbi Throwing Stars", 1920, 700), ("Mokbi Throwing Stars", 1000, 0), ("Mokbi Throwing Stars", 1350, 700)}


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.timing
def test_one_frame_takes_less_than_50_ms():
    pixels, times = frames(SHOP, 30)[1], []
    for _ in range(20):
        start = time.perf_counter()
        analyse(pixels, BUILT_IN_EXTENSIONS)
        times.append(time.perf_counter() - start)
    assert np.median(times) < 0.05
