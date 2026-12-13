"""The kept item pictures (`leafpeek/tables/item-pictures`) are slots cut from recordings, and many still show the count that
was on screen: at the inventory's height, or two rows higher in pictures cut from a shop, its first digit sometimes cut off at
the left edge. A test that draws its own count over one must clear that count first, or what the new count does not cover is
left beside it, and is a digit's remains rather than the item's art."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from leafpeek.builtin import slots
from leafpeek.tables import items

FOLDER = Path(items.__file__).with_name("item-pictures")
HEIGHTS = (slots.DIGITS_TOP - 3, slots.DIGITS_TOP - 1)  # the row of a count's top outline: in a shop's crop, and in the inventory's
FILL_ROWS = np.pad(slots.FILL, ((1, 1), (0, 0)))  # each row of a digit's place: its fill colour, black for the outline rows
FEWEST = 6  # fill pixels a digit cut off at the left must still show to be taken for one


def recorded_digits(picture: np.ndarray) -> np.ndarray:
    """Where the recorded count's digits are, inside and outline: each whole digit, or one whose left side the picture's edge
    cuts off, exactly in the digits' colours. The leftmost outline column may be covered (the frame of the chosen item)."""
    found = np.zeros(picture.shape[:2], bool)
    for top in HEIGHTS:
        for pen in range(-slots.PLACE + 1, slots.SIZE):
            for inside, outline in slots._digits().values():
                height, width = inside.shape
                first, last = max(0, -pen), min(width, slots.SIZE - pen)
                if last - first < 3:
                    continue
                area = picture[top:top + height, pen + first:pen + last]
                fill, edge = inside[:, first:last], outline[:, first:last].copy()
                edge[:, 0] = False
                colours = np.broadcast_to(FILL_ROWS[:, None], (height, last - first, 3))
                if fill.sum() >= FEWEST and (area[fill] == colours[fill]).all() and (area[edge] == 0).all():
                    found[top:top + height, pen + first:pen + last] |= fill | outline[:, first:last]
    return found


def cleared(picture: np.ndarray) -> np.ndarray:
    """The picture with its recorded count set to the empty slot's colour (the item's own art there is not known)."""
    picture = picture.copy()
    picture[recorded_digits(picture)] = slots.EMPTY
    return picture


def tinted_left(picture: np.ndarray) -> list[tuple[int, int]]:
    """Pixels in the columns a count can use that have the tinted fill colour of their row (FILL rows 5 to 8) for a count at
    either height: what `slots._tinted` would take for a digit."""
    found = []
    for top in HEIGHTS:
        for row in range(1 + slots.TINTED, 1 + len(slots.FILL)):
            found += [(top + row, int(c)) for c in np.nonzero((picture[top + row, :24] == FILL_ROWS[row]).all(-1))[0]]
    return found


def kept(name: str) -> np.ndarray:
    """The kept picture of the item with this name, its recorded count cleared."""
    table = json.loads(FOLDER.with_name("pictures.json").read_text(encoding="utf-8"))["pictures"]
    path = next(FOLDER / f"{f}.png" for f, n in table.items() if n == name and (FOLDER / f"{f}.png").exists())
    return cleared(cv2.imread(str(path)))
