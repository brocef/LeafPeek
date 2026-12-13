"""The simulated browser pictures are as hard to read as Chrome's own (spec criterion 8 of the inventory and shops item)."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from browser_like import browser_like
from leafpeek.tables import items

FINGERPRINT = (slice(2, 18), slice(12, 30))  # the part of a slot that `slots.fingerprint` covers
STARTS = ((0, 0), (1, 0), (0, 1), (1, 1))
# In Chrome's pictures of 2026-12-05 21:11 (double size, halved by the core): how many pixels of each item differed from
# its own picture by more than 32 in some channel, at most.
CHROME = {"Mokbi Throwing Stars": 0, "Kumbi Throwing Stars": 0, "Red Potion": 3, "Orange Potion": 4, "White Potion": 0, "Blue Potion": 10,
          "Warrior Potion": 8, "Magic Potion": 13, "Dexterity Potion": 13, "Pumpkin Pie": 8, "Pet Food": 3,
          "Return Scroll - Nearest Town": 0, "Return Scroll to Lith Harbor": 0}


def kept(name):
    folder = Path(items.__file__).with_name("item-pictures")
    table = json.loads(Path(items.__file__).with_name("pictures.json").read_text(encoding="utf-8"))["pictures"]
    return next(cv2.imread(str(folder / f"{f}.png")) for f, n in table.items() if n == name and (folder / f"{f}.png").exists())


def through_browser(picture, down, across, seed):
    """Doubled, through a browser, and halved again where the blocks start, as the core does."""
    doubled = np.pad(np.repeat(np.repeat(picture, 2, 0), 2, 1), ((down, 2 - down), (across, 2 - across), (0, 0)), mode="edge")
    sent = browser_like(doubled, down, across, noise=2.0, seed=seed, smooth=True)
    return cv2.resize(sent[down:down + 2 * picture.shape[0], across:across + 2 * picture.shape[1]], picture.shape[1::-1], interpolation=cv2.INTER_AREA)


@pytest.mark.parametrize("name", CHROME)
def test_a_simulated_item_differs_from_its_picture_about_as_much_as_in_chrome(name):
    picture = kept(name)
    worst = max(int((np.abs(through_browser(picture, d, a, seed).astype(int) - picture)[FINGERPRINT].max(-1) > 32).sum())
                for seed, (d, a) in enumerate(STARTS))
    assert abs(worst - CHROME[name]) <= 2


def test_the_hardest_simulated_item_is_as_hard_as_chrome_s_hardest():
    worst = max(int((np.abs(through_browser(kept(n), d, a, s).astype(int) - kept(n))[FINGERPRINT].max(-1) > 32).sum())
                for n in CHROME for s, (d, a) in enumerate(STARTS))
    assert 5 <= worst <= 20 and worst >= max(CHROME.values()) - 1
