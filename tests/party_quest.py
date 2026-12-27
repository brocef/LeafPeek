"""The inventory on the Etc tab as the owner's captures of Forgotten Hollow's party quest show it, for the tests of Party Quester: the cuts of
`fixtures/windows/party-quest` laid into a whole window, since only its last rows may be in the repository."""

from __future__ import annotations

from pathlib import Path

import cv2
import fakes
import numpy as np
from test_inventory import with_bar

from leafpeek.builtin import inventory, slots
from leafpeek.builtin.descriptions import HOVERED, OWNER, TIPS
from leafpeek.tables import items

FOLDER = Path(__file__).parent / "fixtures" / "windows" / "party-quest"
CUTS = ("174125", "174133", "174140")  # the hand is over the dust in the first, below it in the second, and away in the third
CUT_AT = (5, 171)  # where a cut begins in the window, in the interface's pixels
AT = (100, 50)  # where `bare` puts the inventory
LAST = 29  # the slot with the Glowing Dust
DUST = "Glowing Dust"
DUST_LIKE = ("Fairy Dust", "Glowing Dust", "Glowing Pollen")


def bare(tab="etc"):
    """An open inventory without anything in it, all of its tab in sight."""
    pixels = with_bar("whole", AT)
    left, top = AT[0] + inventory.TABS[tab], AT[1] + inventory.TAB_ROW
    pixels[top - 5:top + 6, left - 10:left + 20] = inventory.CHOSEN
    return np.ascontiguousarray(pixels[:360, :420])


def captured(cut):
    """The window with this capture's last rows in it."""
    rows = cv2.imread(str(FOLDER / f"inventory-last-rows-{cut}.png"))[::2, ::2]
    pixels, (x, y) = bare(), (AT[0] + CUT_AT[0], AT[1] + CUT_AT[1])
    pixels[y:y + rows.shape[0], x:x + rows.shape[1]] = rows
    return pixels


def slot_at(number):
    """The left and top of a slot in the picture."""
    return AT[0] + 36 * (number % 5), AT[1] + 44 + 34 * (number // 5)


def dust():
    """The slot with the Glowing Dust and its 2, with nothing over it but the orange frame outside of it."""
    x, y = slot_at(LAST)
    return captured("174140")[y:y + slots.SIZE, x:x + slots.SIZE].copy()


def shown(name):
    """The picture that comes with LeafPeek for this item."""
    fingerprint = next(f for f, n in items._pictures().items() if n == name)
    return dict(zip(*items._kept()))[fingerprint]


def put(pixels, number, picture):
    x, y = slot_at(number)
    pixels = pixels.copy()
    pixels[y:y + slots.SIZE, x:x + slots.SIZE] = picture
    return pixels


def with_hand(pixels, mouse, form="open"):
    """The picture with the hand pointing at this place of it."""
    colours, where = fakes.hand(form)
    return fakes.pasted(pixels, colours, where, mouse[1] - TIPS[form][1], mouse[0] - TIPS[form][0])


def described_at(mouse):
    """Where the name of a description begins, in the picture, while the mouse points here."""
    from leafpeek.builtin.descriptions import DOT_AT

    return mouse[0] - DOT_AT[0] - HOVERED[0], mouse[1] - DOT_AT[1] - HOVERED[1]


__all__ = ["AT", "CUTS", "DUST", "DUST_LIKE", "LAST", "OWNER", "bare", "captured", "described_at", "dust", "put", "shown", "slot_at", "with_hand"]
