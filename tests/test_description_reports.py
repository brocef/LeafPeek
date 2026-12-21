"""Descriptions from the owner's Windows reports of 2026-12-21 that LeafPeek did not read, as crops cut 1:1 from the report's frame
(tests/fixtures/windows/bold14/descriptions/reports-2026-12-21, whose README says where each was cut and what it shows). Each is read as
the whole frame it came from, with the windows letters."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from leafpeek.builtin import descriptions as d
from leafpeek.engine.analysis import analyse
from leafpeek.frames import pictures

REPORTS = Path(__file__).parent / "fixtures" / "windows" / "bold14" / "descriptions" / "reports-2026-12-21"
# Each crop: its file, its frame's width and height, and where it was cut from that frame
CROMI = ("cromi-plus-5-report-155446.png", 2560, 1440, 1110, 615)
SHOES = ("black-red-lined-shoes-maker-line-report-153829.png", 2560, 1440, 1125, 648)  # the maker's line and the lower left blurred


def frame(crop: tuple[str, int, int, int, int]) -> np.ndarray:
    """The crop pasted where it was, into a black frame of its frame's size. A frame 1440 rows high gets a plain grey status bar at its
    bottom, which looks doubled, so it is read at double size as the report's frame was."""
    file, width, height, x, y = crop
    pixels = np.zeros((height, width, 3), np.uint8)
    if height >= 1440:
        pixels[-48:] = 100
    part = pictures.read(str(REPORTS / file))
    pixels[y:y + part.shape[0], x:x + part.shape[1]] = part
    return pixels


def read(crop: tuple[str, int, int, int, int]) -> tuple[d.Description, d.EquipmentNumbers]:
    """The one description the crop shows, and its numbers."""
    seen = analyse(frame(crop), [d.EXTENSION], font_set="windows")
    assert seen["descriptions"].value is not None, seen["descriptions"].reason
    (found,), (numbers,) = seen["descriptions"].value, seen["equipment_numbers"].value
    return found, numbers


def test_cromi_plus_5_reads_with_its_n():
    """The box was found all along; the name did not read for want of the windows letter 5. Its stats do not read in full yet (the bold12
    words "Wand" and "Average", and "+106"), so it is read without its equipment."""
    found, numbers = read(CROMI)
    assert (found.name, found.improved, found.gender, found.id, found.at_edge) == ("Cromi", 5, None, 1372007, False)
    assert (numbers.name, numbers.improved, numbers.at_edge) == ("Cromi", 5, False)


def test_a_name_below_the_maker_s_line_reads():
    """The line naming the player who made the item stands above the name, outside the reader's area, which begins at the name's top.
    The name did not read for want of the windows letter "-". The crop's lower left is blurred, so its stats do not read here."""
    found, numbers = read(SHOES)
    assert (found.name, found.improved, found.gender, found.id, found.at_edge) == ("Black Red-Lined Shoes", 0, None, 1072108, False)
    assert (numbers.name, numbers.improved, numbers.at_edge) == ("Black Red-Lined Shoes", 0, False)
