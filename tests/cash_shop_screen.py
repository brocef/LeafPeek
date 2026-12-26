"""The Cash Shop at 2560 x 1440, for tests: the cuts of the owner's pictures at their places, on noise. No whole picture of it is in the repository."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import numpy as np

from leafpeek.builtin import cash_shop
from leafpeek.frames import pictures

CUTS = Path(__file__).parent / "fixtures" / "windows" / "cash-shop"
MARKS = ("title-preview", "title-cash-inventory", "title-item-inventory", "cart-tab")
OTHERS = {"book-corner": (205, 88), "tabs": (868, 135), "exit": (1925, 1318), "mushroom": (2070, 1270)}  # what is no mark


@cache
def cash_shop_screen(picture=105, without=()):
    """As one of the recorded pictures 105, 118 and 131 shows it, but for the marks named by their number, which are painted over."""
    made = np.random.default_rng(1).integers(0, 200, (1440, 2560, 3), np.uint8)
    places = dict(zip(MARKS, ((x, y) for x, y, _, _ in cash_shop.PLACES))) | OTHERS
    for name, (x, y) in places.items():
        cut = pictures.read(CUTS / f"{name}-{picture}.png")
        made[y:y + cut.shape[0], x:x + cut.shape[1]] = cut
    for number in without:
        x, y, width, height = cash_shop.PLACES[number]
        made[y:y + height, x:x + width] = 90
    return made
