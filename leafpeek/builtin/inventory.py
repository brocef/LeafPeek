"""The open inventory: the chosen tab, the visible slots and the mesos (measured on `auto-session-20261204-105026`)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from functools import cache

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import pointer, slots
from leafpeek.builtin.shop import digits
from leafpeek.engine.colours import snapped
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, from_browser
from leafpeek.tables import items

# Everything is relative to the window's title.
COLUMNS, ROWS, FIRST, PITCH = 5, 6, (0, 44), (36, 34)
TAB_ROW, TABS = 33, {"equip": 5, "use": 38, "setup": 71, "etc": 104, "cash": 137, "deco": 170}
CHOSEN = (129, 101, 234)
# The chosen tab's colours while it flashes after a new item arrives in it, in place of `CHOSEN` (blue, green, red, as `CHOSEN`; measured
# on `report-item-20261216-151046`, `-151057` and `auto-session-20261204-105026`). A tab that is not chosen flashes in greys, which are
# none of these.
FLASHING = ((154, 132, 238), (179, 163, 242), (221, 214, 249))
TOTAL = (60, 265, 98, 10)  # x, y, width, height of the mesos
NEAR_TITLE = 400  # the title's mean squared difference per value in a browser's pictures: 0 where it is (black and white come through
# exactly in Chrome's), 8,959 at least anywhere else
# When a slot without a name is in plain view (`unnamed`). In a browser's pictures colours are near: in the owner's of 2026-12-18 the
# frame of a slot in plain view is at most 2 from its colour, while white, which other windows have, is 8 to 10 from it.
NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW = 5, 40, 8
FRAME_SHOWN = 0.5  # the smallest share of each visible side of the frame in its own colour: a dark or grey box passes for an outline or a shadow
BACKGROUND_SHOWN = 40  # the fewest pixels of an empty slot's colour around the item: a box of the frame's own colour has none. Of the
# 221 pictures known on 2026-12-18, 5 have fewer, whose items fill their slot; such an item is only not said to be in plain view.
NEAR = 12  # in a browser's pictures, colours within this of the game's are taken as the game's (`leafpeek.engine.colours`)


@dataclass(frozen=True)
class Slot:
    """`name` is None for an empty slot, an item that LeafPeek could not name (`covered`), and one that the mouse or a description covers.
    In a browser's pictures, one that the mouse covers only a little may be named (docs/items.md)."""

    name: str | None = None
    count: int | None = None
    id: int | None = None  # the game's ID; None when several items have the name (docs/game-data.md)
    empty: bool = False
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window, in pixels of the interface
    # Only for a slot that is neither empty nor named: True when the pointer's hand is over it, False when it is in plain view but its
    # item could not be named (it is not known or, in a browser's pictures, is under a cooldown's band or looks too much like another
    # item), None when neither is certain (`unnamed`). Compared, since the game state keeps the older of two equal values.
    covered: bool | None = None


@dataclass(frozen=True)
class Inventory:
    tab: str | None  # "equip", "use", "setup", "etc", "cash" or "deco"; None while the game changes it
    slots: tuple[Slot, ...]  # the visible ones, row by row
    mesos: int | None


@cache
def _title() -> Finder:
    return Finder(pictures.read(str(TEMPLATES / "inventory.png")))


class InventoryWindow(PanelDefinition):
    name = "inventory"
    areas = {"window": AreaSpec(0, 0, 174, 276)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _title().places(pixels)
        if not found and from_browser():
            found = _title().near(pixels, NEAR_TITLE)
        return PanelPlace(*found[0]) if len(found) == 1 else Reading.none("not_open")


def under_hand(picture: np.ndarray, kept: np.ndarray) -> bool:
    """Whether the mouse covers the item of a browser's slot that is nearest to this kept picture, so that it is not named. Unlike the
    exact fingerprint, this lets one be named that the mouse covers only a little: fewer than 20 more pixels of its hand than the
    item's own picture has (fewer give way to the browser's noise in items of those colours)."""
    part = items.FINGERPRINT  # the part compared; the count below it may differ from the kept picture's
    return slots.hand_pixels(picture[part]) - slots.hand_pixels(kept[part]) >= slots.HIDES


def _slot(picture: np.ndarray, tab: str | None, hand: np.ndarray | None = None) -> Slot:
    """`hand`: where the pointer's hand is over the slot (`slots.count`)."""
    if slots.is_empty(picture):
        return Slot(empty=True)
    known = items.pictured(slots.fingerprint(picture))
    if known is None and from_browser() and (found := items.nearest(picture)):
        fingerprint, kept = found
        if not under_hand(picture, kept):
            known = items.pictured(fingerprint)
    cooldown = slots.cooldown_top(picture) if known is None else None
    if cooldown is not None:
        known = items.cooled(picture, cooldown)
    if known is None:
        return Slot()
    item = items.named(known, among=items.in_tab(tab))
    under = cooldown is not None and cooldown <= slots.DIGITS_TOP - 1 - slots.EDGE  # the count wholly under the band
    return Slot(known, slots.count(picture, cooldown=under, hand=hand), item.id if item else None)


def unnamed(window: np.ndarray, x: int, y: int, over: np.ndarray | None) -> Slot:
    """The slot at (x, y) of the window, which has an item and no name: whether it is covered. `over`: where the pointer's hand is over
    the window (`pointer.hand_over`), or None. It is in plain view only when the hand is not there by its colours either, every pixel
    of its one-pixel frame inside the window is the frame's colour, black or a shadow (an item's outline and shadow reach over it), at
    least FRAME_SHOWN of each side is the frame's own colour, and the empty slot's colour shows around the item."""
    end, place = slots.SIZE, (x, y, slots.SIZE, slots.SIZE)
    if over is not None and over[y:y + end, x:x + end].any():
        return Slot(place=place, covered=True)
    picture, (height, width) = window[y:y + end, x:x + end], window.shape[:2]
    near, black, shadow = (NEAR_FRAME, NEAR_BLACK, NEAR_SHADOW) if from_browser() else (0, 0, 1.5)
    around = slots.NEAR_EMPTY if from_browser() else 0
    if slots.hand_hides(picture) or int((np.abs(picture.astype(np.int16) - slots.EMPTY).max(axis=-1) <= around).sum()) < BACKGROUND_SHOWN:
        return Slot(place=place)
    for row, column, inside in ((y - 1, np.s_[x:x + end], y > 0), (y + end, np.s_[x:x + end], y + end < height),
                                (np.s_[y:y + end], x - 1, x > 0), (np.s_[y:y + end], x + end, x + end < width)):
        if not inside:
            continue
        side = window[row, column]
        own = (np.abs(side.astype(np.int16) - slots.FRAME) <= near).all(axis=-1)
        if own.mean() < FRAME_SHOWN or not (own | (side <= black).all(axis=-1) | slots.shadow(side, slots.FRAME, shadow)).all():
            return Slot(place=place)
    return Slot(place=place, covered=False)


def _tab(window: np.ndarray) -> str | None:
    """The one tab drawn as chosen, still or flashing; None when no tab or several are."""
    marks = [CHOSEN, *FLASHING]
    row = window[TAB_ROW:TAB_ROW + 1]
    if from_browser():
        row = snapped(row, marks, NEAR)
    chosen = [tab for tab, x in TABS.items() if tuple(row[0, x].tolist()) in marks]
    return chosen[0] if len(chosen) == 1 else None


def _mesos(window: np.ndarray) -> int | None:
    x, y, width, height = TOTAL
    area = window[y:y + height, x:x + width]
    if from_browser():
        area = snapped(area, [(0, 0, 0), (255, 255, 255)], NEAR)
    ink = (area == 0).all(axis=-1)
    if not (ink | (area == 255).all(axis=-1)).all():
        return None
    text = digits().read(ink)
    return int(text.replace(",", "")) if re.fullmatch(r"\d{1,3}(,\d{3})*", text or "") else None


class InventoryReader(Reader):
    name, panel, area, produces = "inventory", "inventory", "window", ("inventory",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        places = [(FIRST[0] + c * PITCH[0], FIRST[1] + r * PITCH[1]) for r in range(ROWS) for c in range(COLUMNS)]
        tab = _tab(area)
        over = pointer.hand_over(area)  # once for the window; each slot gets its part
        found = []
        for x, y in places:
            slot = _slot(area[y:y + slots.SIZE, x:x + slots.SIZE], tab, None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE])
            found.append(replace(slot, place=(x, y, slots.SIZE, slots.SIZE)) if slot.name or slot.empty else unnamed(area, x, y, over))
        return {"inventory": Reading.of(Inventory(tab, tuple(found), _mesos(area)))}


EXTENSION = Extension("inventory", panels=[InventoryWindow()], readers=[InventoryReader()], values=[ValueDefinition("inventory", announced=False)])
