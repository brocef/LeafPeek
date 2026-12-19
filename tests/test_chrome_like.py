"""The simulated browser pictures are as hard to read as Chrome's own (spec criterion 8 of the inventory and shops item), and their four
starts are four different pictures."""

from __future__ import annotations

import cv2
import numpy as np
import pytest
from chrome_like import SENDERS, STARTS, chrome_like, halved, starts, through_browser, windows_like
from conftest import owner_data_folder
from kept_pictures import kept

from leafpeek.builtin import player_shop, slots
from leafpeek.engine.analysis import analyse, corner, interface
from leafpeek.engine.colours import as_sent
from leafpeek.engine.loop import BUILT_IN_EXTENSIONS
from leafpeek.frames import data
from leafpeek.tables import items

FINGERPRINT = (slice(2, 18), slice(12, 30))  # the part of a slot that `slots.fingerprint` covers
# In Chrome's pictures of 2026-12-05 21:11 (double size, lined up with the colour blocks, halved by the core): how many pixels of each
# item differed from its own picture by more than 32 in some channel, at most.
CHROME = {"Mokbi Throwing Stars": 0, "Kumbi Throwing Stars": 0, "Red Potion": 3, "Orange Potion": 4, "White Potion": 0, "Blue Potion": 10,
          "Warrior Potion": 8, "Magic Potion": 13, "Dexterity Potion": 13, "Pumpkin Pie": 8, "Pet Food": 3,
          "Return Scroll - Nearest Town": 0, "Return Scroll to Lith Harbor": 0}
SHARE = owner_data_folder(data.leafpeek_folder()) / "browser-check/20261206-101629"  # 001 is a row off, 005 lined up, of one inventory


def off(seen, name):
    """How many of the pixels compared are further from the item's own picture than a browser's may be."""
    return int((np.abs(seen.astype(int) - kept(name))[FINGERPRINT].max(-1) > items.OFF).sum())


def worst(name):
    return max(off(through_browser(kept(name), seed=seed), name) for seed in range(4))


@pytest.mark.parametrize("name", CHROME)
def test_a_simulated_item_differs_from_its_picture_about_as_much_as_in_chrome(name):
    assert abs(worst(name) - CHROME[name]) <= 2


def test_the_hardest_simulated_item_is_as_hard_as_chrome_s_hardest():
    assert max(CHROME.values()) - 1 <= max(worst(name) for name in CHROME) <= 20


def test_the_four_starts_are_four_different_pictures():
    """Until 2026-12-19 the tests moved the colour blocks together with the game's pixels, so that all four were the lined-up one."""
    sent = [through_browser(kept("Pumpkin Pie"), *start, noise=0) for start in STARTS]
    for n, one in enumerate(sent):
        for other in sent[:n]:
            assert (np.abs(one.astype(int) - other).max(-1) > 10).sum() >= 50  # of 1,024 pixels


def test_windows_sends_other_colours_than_a_mac_and_as_much_light():
    """A block of two colours side by side: a Mac sends the left one's colour, Windows the average of both."""
    block = np.zeros((8, 8, 3), np.uint8)
    block[:, ::2], block[:, 1::2] = (200, 60, 60), (60, 60, 200)  # blue and red, as blue, green, red
    mac, windows = chrome_like(block)[4, 4].astype(int), windows_like(block)[4, 4].astype(int)
    assert mac[0] - mac[2] > 100 and abs(windows[0] - windows[2]) < 12
    for grey in (0, 51, 187, 245, 255):
        flat = np.full((8, 8, 3), grey, np.uint8)
        assert np.abs(windows_like(flat).astype(int) - grey).max() <= 1 and np.abs(chrome_like(flat).astype(int) - grey).max() <= 1
    assert (through_browser(kept("Pumpkin Pie")) == through_browser(kept("Pumpkin Pie"), system="mac")).all()


SHOP_SHARE = owner_data_folder(data.leafpeek_folder()) / "browser-check/player-shops-20261219-123426"  # Chrome 159 on Windows
FLAT = {"behind a row's text": (np.s_[162:196, 190:202], (227, 217, 205)), "the gap": (np.s_[153:155, 60:200], (247, 246, 245)),
        "the title's white": (np.s_[11:20, 480:500], (255, 255, 255))}


@pytest.mark.owner_data
@pytest.mark.skipif(not (SHOP_SHARE / "001.png").exists(), reason="needs the owner's pictures from Chrome on Windows of 2026-12-19")
def test_windows_like_sends_what_chrome_on_windows_sent():
    """The coin and the flat colours of a player's shop, in pictures lined up with the blocks of colour."""
    coin, off = player_shop._coin()._bgr, {system: [] for system in SENDERS}
    edged = np.pad(coin, ((2, 2), (2, 2), (0, 0)), mode="edge")
    for number in (1, 120, 240, 360):
        seen = halved(cv2.imread(str(SHOP_SHARE / f"{number:03}.png")))
        (x, y), = player_shop._coin().near(seen, 220)
        window = seen[y - player_shop.COIN[1]:, x - player_shop.COIN[0]:]
        height, width = coin.shape[:2]
        inner = np.s_[2:height - 2, 2:width - 2]  # its edge takes colour from what is beside it
        for system in SENDERS:
            made = [(seen[y:y + height, x:x + width][inner], through_browser(edged, noise=0, system=system)[2:-2, 2:-2][inner])]
            for place, colour in FLAT.values():
                part = window[place]
                if np.abs(part.astype(int) - colour).max() <= 6:  # in plain view
                    made.append((part, through_browser(np.full(part.shape, colour, np.uint8), noise=0, system=system)))
            off[system] += [np.abs(a.astype(int) - b).max(-1).ravel() for a, b in made]
    within = {system: (np.concatenate(o) <= 1).mean() for system, o in off.items()}
    assert within["windows"] >= 0.99 > within["mac"] + 0.1, within


@starts
def test_leafpeek_s_own_pictures_as_sent_are_those_of_the_tests_helper(start):
    """The two are written apart, so that a mistake in either shows here."""
    pictures = items._kept()[1]
    assert (as_sent(pictures, *start) == np.array([through_browser(picture, *start, noise=0) for picture in pictures])).all()


@pytest.mark.owner_data
@pytest.mark.skipif(not (SHARE / "001.png").exists(), reason="needs the owner's Chrome share of 2026-12-06 10:16")
def test_a_row_off_the_simulated_items_differ_as_much_as_in_chrome_s_own_picture():
    """The one share of an inventory that was a row off. All its names are read there, four of which were lost until 2026-12-19."""
    seen = {}
    for number in ("001", "005"):
        pixels, areas = cv2.imread(str(SHARE / f"{number}.png")), {}
        found = analyse(pixels, BUILT_IN_EXTENSIONS, areas, browser=True)["inventory"].value
        halved, (x, y) = interface(pixels, areas["inventory"]), corner(areas["inventory"])
        seen[number] = [(slot.name, halved[y + 44 + 34 * (n // 5):, x + 36 * (n % 5):][:slots.SIZE, :slots.SIZE]) for n, slot in enumerate(found.slots)]
        assert areas["inventory"].down == (number == "001")
    named = [(name, picture) for (name, _), (_, picture) in zip(seen["005"], seen["001"]) if name]
    assert len(named) == 15 and [name for name, _ in seen["001"]] == [name for name, _ in seen["005"]]
    for name, picture in named:
        page = np.full((48, 48, 3), slots.FRAME, np.uint8)
        page[8:40, 8:40] = kept(name)
        assert abs(off(picture, name) - off(through_browser(page, 1, 0, noise=0)[8:40, 8:40], name)) <= 2, name
