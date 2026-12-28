"""The inventory and shops in browser pictures, over the owner's data folder (skipped without it): Chrome's own pictures, and recorded
frames as a browser would send them. Nothing from the data folder is written to the repository."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from chrome_like import STARTS, chrome_like, moved
from conftest import owner_data_folder

from leafpeek.engine.analysis import analyse
from leafpeek.engine.learning import name_learned
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data
from leafpeek.tables.seen import LearnedPictures

pytestmark = pytest.mark.owner_data  # these tests read the owner's recordings

CHROME = owner_data_folder(data.leafpeek_folder()) / "browser-check/20261205-211038"  # Chrome 158, 2560 x 1440, interface at double size
CHROME_PICTURES = sorted(CHROME.glob("*.png")) if CHROME.exists() else []
INVENTORY = (["empty"] * 2 + [("Mokbi Throwing Stars", 700)] * 5 + [("Kumbi Throwing Stars", 700)] * 3 + [("Red Potion", 63)]
             + [("Orange Potion", 100)] * 9 + [("White Potion", 72), ("Orange Potion", 67), ("Blue Potion", 27), ("Warrior Potion", 9),
                                              ("Magic Potion", 28), ("Dexterity Potion", 79), ("Pumpkin Pie", 552), ("Pet Food", 55),
                                              ("Return Scroll - Nearest Town", 11), ("Return Scroll to Lith Harbor", 4)])
STOCK = [("Red Potion", 50), ("Orange Potion", 150), ("White Potion", 350), ("Blue Potion", 220), ("Apple", 20), ("Egg", 30)]
OWN = [("Blood Avarice", 12000), ("Blue Bamboo Hat", 1500), ("Mithril Maul", 6500), ("Red Sauna Robe", 5400), ("Sky Sneak Pants", 2000),
       ("Niam", 9000)]


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not CHROME_PICTURES, reason="needs the owner's Chrome pictures of 2026-12-05 21:11")
@pytest.mark.parametrize("path", CHROME_PICTURES, ids=lambda path: path.name)
def test_chrome_s_pictures_of_an_inventory_and_a_shop_are_read(path):
    found = analyse(cv2.imread(str(path)), BUILT_IN_EXTENSIONS, browser=True)
    inventory, shop = found["inventory"].value, found["shop"].value
    assert inventory.tab == "use" and inventory.mesos == 1419869
    assert ["empty" if s.empty else (s.name, s.count) for s in inventory.slots] == INVENTORY
    assert [(row.name, row.price) for row in shop.stock] == STOCK and [(row.name, row.price) for row in shop.own] == OWN
    assert (shop.own_tab, shop.buy_back, shop.mesos) == ("equip", False, 1419869)


@pytest.mark.owner_data  # reads the owner's recordings
@pytest.mark.skipif(not CHROME_PICTURES, reason="needs the owner's Chrome pictures of 2026-12-05 21:11")
@pytest.mark.parametrize("path", CHROME_PICTURES, ids=lambda path: path.name)
def test_the_owner_s_learned_items_change_nothing_that_chrome_s_pictures_already_gave(path):
    learned = LearnedPictures(owner_data_folder(data.leafpeek_folder()) / "items")
    learned.refresh()
    if not learned.fingerprints:
        pytest.skip("needs the items learned on the owner's Mac")
    pixels, areas = cv2.imread(str(path)), {}
    readings = analyse(pixels, BUILT_IN_EXTENSIONS, areas, browser=True)
    assert name_learned(pixels, readings, areas, learned) == readings


def as_browser(pixels, down, across, seed):
    """As a browser would send this frame: doubled first when its interface is at normal size, and beginning as many rows and columns from
    the picture's corner, as in Chrome's own pictures that are off."""
    big = pixels.repeat(2, 0).repeat(2, 1) if pixels.shape[0] < 1440 else pixels
    return np.ascontiguousarray(chrome_like(moved(big, down, across), noise=2.0, seed=seed)[:big.shape[0], :big.shape[1]])


SAMPLE = [("sweatbottom-shop", name) for name in ("000020.png", "000060.png")] + \
         [("auto-session-20261204-105026", name) for name in ("000001.png", "000241.png", "000400.png", "000700.png")]


@pytest.mark.parametrize("recording, frame", SAMPLE)
def test_a_recorded_frame_sent_by_a_browser_reads_as_the_frame_itself(recording, frame):
    path = data.recording_path(recording) / "frames" / frame
    if not path.exists():
        pytest.skip(f"needs the recording {recording}")
    pixels = cv2.imread(str(path))
    exact = analyse(pixels, BUILT_IN_EXTENSIONS)
    assert exact["shop"].value is not None or exact["inventory"].value is not None  # a frame that tests something
    for seed, start in enumerate(STARTS):
        got = analyse(as_browser(pixels, *start, seed), BUILT_IN_EXTENSIONS, browser=True)
        if exact["shop"].value is not None:
            assert got["shop"].value is not None
            assert (got["shop"].value.stock, got["shop"].value.own, got["shop"].value.own_tab, got["shop"].value.mesos) == \
                   (exact["shop"].value.stock, exact["shop"].value.own, exact["shop"].value.own_tab, exact["shop"].value.mesos)
        if exact["inventory"].value is not None:
            mine, theirs = got["inventory"].value, exact["inventory"].value
            assert (mine.tab, mine.mesos) == (theirs.tab, theirs.mesos)
            for one, other in zip(mine.slots, theirs.slots):
                assert one.empty == other.empty and (one.name in (None, other.name) if other.name else True)
                assert one.name is None or other.name is None or one.count == other.count
                # Where the frame itself names nothing, the mouse covers a slot a little (frame 400 slot 0, checked by eye): named there.
