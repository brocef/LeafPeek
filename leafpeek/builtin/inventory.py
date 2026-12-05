"""The open inventory: the chosen tab, the visible slots and the mesos (measured on `auto-session-20261204-105026`)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from functools import cache

import cv2
import numpy as np

from leafpeek.builtin import slots
from leafpeek.builtin.shop import digits
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition
from leafpeek.tables import items

# Everything is relative to the window's title.
COLUMNS, ROWS, FIRST, PITCH = 5, 6, (0, 44), (36, 34)
TAB_ROW, TABS = 33, {"equip": 5, "use": 38, "setup": 71, "etc": 104, "cash": 137, "deco": 170}
CHOSEN = (129, 101, 234)
TOTAL = (60, 265, 98, 10)  # x, y, width, height of the mesos


@dataclass(frozen=True)
class Slot:
    """`name` is None for an empty slot, an item that LeafPeek does not know yet, and one that the mouse or a description covers."""

    name: str | None = None
    count: int | None = None
    id: int | None = None  # meowdb's number, if the item is in the table
    empty: bool = False
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window, in pixels of the interface


@dataclass(frozen=True)
class Inventory:
    tab: str | None  # "equip", "use", "setup", "etc", "cash" or "deco"; None while the game changes it
    slots: tuple[Slot, ...]  # the visible ones, row by row
    mesos: int | None


@cache
def _title() -> Finder:
    return Finder(cv2.imread(str(TEMPLATES / "inventory.png")))


class InventoryWindow(PanelDefinition):
    name = "inventory"
    areas = {"window": AreaSpec(0, 0, 174, 276)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _title().places(pixels)
        return PanelPlace(*found[0]) if len(found) == 1 else Reading.none("not_open")


def _slot(picture: np.ndarray) -> Slot:
    if slots.is_empty(picture):
        return Slot(empty=True)
    known = items.pictured(slots.fingerprint(picture))
    if known is None:
        return Slot()
    item = items.named(known)
    return Slot(known, slots.count(picture), item.id if item else None)


def _tab(window: np.ndarray) -> str | None:
    chosen = [tab for tab, x in TABS.items() if tuple(window[TAB_ROW, x].tolist()) == CHOSEN]
    return chosen[0] if len(chosen) == 1 else None


def _mesos(window: np.ndarray) -> int | None:
    x, y, width, height = TOTAL
    area = window[y:y + height, x:x + width]
    ink = (area == 0).all(axis=-1)
    if not (ink | (area == 255).all(axis=-1)).all():
        return None
    text = digits().read(ink)
    return int(text.replace(",", "")) if re.fullmatch(r"\d{1,3}(,\d{3})*", text or "") else None


class InventoryReader(Reader):
    name, panel, area, produces = "inventory", "inventory", "window", ("inventory",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        places = [(FIRST[0] + c * PITCH[0], FIRST[1] + r * PITCH[1]) for r in range(ROWS) for c in range(COLUMNS)]
        found = tuple(replace(_slot(area[y:y + slots.SIZE, x:x + slots.SIZE]), place=(x, y, slots.SIZE, slots.SIZE)) for x, y in places)
        return {"inventory": Reading.of(Inventory(_tab(area), found, _mesos(area)))}


EXTENSION = Extension("inventory", panels=[InventoryWindow()], readers=[InventoryReader()], values=[ValueDefinition("inventory", announced=False)])
