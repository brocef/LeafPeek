"""The open inventory: the chosen tab, the visible slots, the mesos, and which part of the tab is in sight (measured on `auto-session-20261204-105026`)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from functools import cache
from typing import TYPE_CHECKING

import numpy as np

from leafpeek.frames import pictures
from leafpeek.builtin import pointer, slots
from leafpeek.builtin.shop import digits
from leafpeek.engine.colours import LIGHT, snapped
from leafpeek.engine.find import Finder
from leafpeek.engine.glyphs import TEMPLATES
from leafpeek.engine.kept import kept
from leafpeek.extend import AreaSpec, Extension, PanelDefinition, PanelPlace, Reader, Reading, ValueDefinition, _frame, from_browser
from leafpeek.tables import icons, items

if TYPE_CHECKING:
    from leafpeek.tables.seen import LearnedPictures  # it imports the slots' reading

# Everything is relative to the window's title.
COLUMNS, ROWS, FIRST, PITCH = 5, 6, (0, 44), (36, 34)
TAB_ROW, TABS = 33, {"equip": 5, "use": 38, "setup": 71, "etc": 104, "cash": 137, "deco": 170}
CHOSEN = (129, 101, 234)
# The chosen tab's colours while it flashes after a new item arrives in it, in place of `CHOSEN` (blue, green, red, as `CHOSEN`; measured
# on `report-item-20261216-151046`, `-151057` and `auto-session-20261204-105026`). A tab that is not chosen flashes in greys, which are
# none of these.
FLASHING = ((154, 132, 238), (179, 163, 242), (221, 214, 249))
TOTAL = (60, 265, 98, 10)  # x, y, width, height of the mesos
SLOT_FRAME = 1  # the pixels round a slot that say whether it is in plain view (`slots.in_plain_view`)
NEAR_TITLE = 400  # the title's mean squared difference per value in a browser's pictures: 0 where it is (black and white come through
# exactly in Chrome's), 8,959 at least anywhere else
ARROW = 13  # the height of each arrow of the scroll bar; the lower one's first row in the bar's area is `ARROWS[1]`
ARROWS = (0, 189)
HANDLE_EDGE = 2  # the handle's outline and its light rim, above the first row of its own blue, which `inventory_part` gives
# In a browser's pictures, how far each pixel of the bar's pieces may be from the game's, in each channel and in brightness. In Chrome's pictures of
# 2026-12-19 they were at most 27 and 2.4 off, an arrow of the other colour 119 and 65; the player shop's arrows, at a start a column off, 45 and 6.3.
NEAR_BAR, NEAR_BAR_LIGHT = 60, 10
NEAR = 12  # in a browser's pictures, colours within this of the game's are taken as the game's (`leafpeek.engine.colours`)


@dataclass(frozen=True)
class Slot:
    """`name` is None for an empty slot, an item that LeafPeek could not name (`covered`, `could_be`), and one that the mouse or a description covers.
    In a browser's pictures, one that the mouse covers only a little may be named (docs/items.md)."""

    name: str | None = None
    count: int | None = None
    id: int | None = None  # the game's ID; None when several items have the name (docs/game-data.md)
    empty: bool = False
    place: tuple[int, int, int, int] | None = field(default=None, compare=False)  # x, y, width and height in the window, in pixels of the interface
    # Only for a slot that is neither empty nor named: True when the pointer's hand is over it, or a closed hand is so near that an item it
    # drags would be (`pointer.DRAGGED`), whether or not it drags one; False when it is in plain view but its
    # item could not be named (it is not known or, in a browser's pictures, looks too much like another item, which a cooldown's band makes
    # more likely), None when neither is certain (`unnamed`). Compared, since the game state keeps the older of two equal values.
    covered: bool | None = None
    # Only for a slot without a name whose picture several items of the tab have: their names, sorted (docs/items.md, "Pictures that several items
    # share"). Its count is then read as a named slot's is.
    could_be: tuple[str, ...] = ()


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
    areas = {"window": AreaSpec(0, 0, 174, 276), "scroll_bar": AreaSpec(180, 44, 14, 206)}

    def locate(self, pixels: np.ndarray) -> PanelPlace | Reading:
        found = _title().places_or_near(pixels, NEAR_TITLE) if from_browser() else _title().places(pixels)
        return PanelPlace(*found[0]) if len(found) == 1 else Reading.none("not_open")


def under_hand(picture: np.ndarray, kept: np.ndarray) -> bool:
    """Whether the mouse covers the item of a browser's slot that is nearest to this kept picture, so that it is not named. Unlike the
    exact fingerprint, this lets one be named that the mouse covers only a little: fewer than 20 more pixels of its hand than the
    item's own picture has (fewer give way to the browser's noise in items of those colours)."""
    part = items.FINGERPRINT  # the part compared; the count below it may differ from the kept picture's
    return slots.hand_pixels(picture[part]) - slots.hand_pixels(kept[part]) >= slots.HIDES


def nearest(picture: np.ndarray, learned: LearnedPictures | None = None, start: items.Start | None = None) -> tuple[tuple[str, np.ndarray] | None, int | None]:
    """For a slot of a browser's picture: the item picture it is clearly nearest to (`items.nearest`, or under a cooldown's band
    `items.nearest_cooled`), or None; and the row the band begins at, or None. Without regard to the mouse (`under_hand`).
    `start`: where the doubled interface begins, None when that is not known."""
    top = slots.cooldown_top(picture)
    found = items.nearest(picture, learned, start)
    if found is None and top is not None:
        found = items.nearest_cooled(picture, top, learned, start)
    return found, top


def _slot(picture: np.ndarray, tab: str | None, hand: np.ndarray | None = None, start: items.Start | None = None) -> Slot:
    """`hand`: where the pointer's hand is over the slot (`slots.count`). `start`: as for `nearest`."""
    if slots.is_empty(picture):
        return Slot(empty=True)
    known, cooldown = items.pictured(slots.fingerprint(picture)), None
    if known is None and from_browser():
        found, cooldown = nearest(picture, start=start)
        if found and not under_hand(picture, found[1]):
            known = items.pictured(found[0])
    elif known is None and (cooldown := slots.cooldown_top(picture)) is not None:
        known = items.cooled(picture, cooldown)
    if known is None:
        return Slot()
    return called(Slot(), known, tab, slots.count(picture, cooldown=slots.count_covered(cooldown), hand=hand))


def called(slot: Slot, name: str, tab: str | None, count: int | None) -> Slot:
    """The slot with what its picture says, which is this item's: the name, or the names it can have where other items of the tab have the
    same picture."""
    if (own := icons.name_in_tab(name, tab)) is None:
        return replace(slot, name=None, count=count, id=None, could_be=icons.could_be(name, tab))
    item = items.named(own, among=items.in_tab(tab))
    return replace(slot, name=own, count=count, id=item.id if item else None, covered=None, could_be=())


def unnamed(window: np.ndarray, x: int, y: int, over: np.ndarray | None) -> Slot:
    """The slot at (x, y) of the window, which has an item and no name: whether it is covered. `over`: where the pointer's hand is over
    the window (`pointer.hand_over`), or None. Whether it is in plain view: `slots.in_plain_view`."""
    end, place = slots.SIZE, (x, y, slots.SIZE, slots.SIZE)
    if over is not None and over[y:y + end, x:x + end].any():
        return Slot(place=place, covered=True)
    return Slot(place=place, covered=False if slots.in_plain_view(window, x, y, slots.FRAME) else None)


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


@kept(most=240)  # eight windows of slots, 4 KB each
def _whole_slot(part: np.ndarray, x: int, y: int, tab: str | None, over: np.ndarray | None, start: items.Start | None) -> Slot:
    """The slot at (x, y) of this part of the window: the slot and the frame round it, as far as the window goes (`SLOT_FRAME`), which is
    all it is told from. `over`: where the pointer's hand is over the part, or None. `start`: as for `nearest`. Its place is left out."""
    inside = np.s_[y:y + slots.SIZE, x:x + slots.SIZE]
    slot = _slot(part[inside], tab, None if over is None else over[inside], start)
    return slot if slot.name or slot.empty else replace(slot, covered=unnamed(part, x, y, over).covered)


class InventoryReader(Reader):
    name, panel, area, produces = "inventory", "inventory", "window", ("inventory",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        places = [(FIRST[0] + c * PITCH[0], FIRST[1] + r * PITCH[1]) for r in range(ROWS) for c in range(COLUMNS)]
        tab = _tab(area)
        frame = _frame()
        place = None if frame is None else frame.place(area)
        # once for the window; each slot gets its part. Where the picture round the window is not known, only the window is searched
        over = pointer.hand_over(area, dragging=True) if place is None else pointer.hand_dragging(frame.pixels, *place, *area.shape[:2])
        start = None if frame is None else frame.start
        found = []
        for x, y in places:
            left, top = max(0, x - SLOT_FRAME), max(0, y - SLOT_FRAME)
            part = np.s_[top:y + slots.SIZE + SLOT_FRAME, left:x + slots.SIZE + SLOT_FRAME]
            slot = _whole_slot(area[part], x - left, y - top, tab, None if over is None or not over[part].any() else over[part], start)
            found.append(replace(slot, place=(x, y, slots.SIZE, slots.SIZE)))
        return {"inventory": Reading.of(Inventory(tab, tuple(found), _mesos(area)))}


@cache
def _bar() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The upper arrow above the lower one, of a tab that can scroll (blue) and of one that cannot (grey), and the handle: cut from the owner's own
    captures on Windows, 2026-12-19."""
    blue, grey, handle = (pictures.read(str(TEMPLATES / f"inventory-{name}.png")) for name in ("arrows", "arrows-grey", "thumb"))
    return blue, grey, handle


def _like(part: np.ndarray, drawn: np.ndarray) -> bool:
    """Whether this part of the scroll bar is the drawn piece: exactly in the game's own pictures, nearly in a browser's."""
    if part.shape != drawn.shape:
        return False
    if from_browser():
        off = part.astype(np.int16) - drawn
        return bool((np.abs(off) <= NEAR_BAR).all() and (np.abs(off @ LIGHT) <= NEAR_BAR_LIGHT).all())
    return bool((part == drawn).all())


class InventoryPart(Reader):
    """Which part of the tab is in sight: "whole" when all of it is, else the row of the scroll bar at which its handle's blue begins (15 at the top,
    166 at the end). Told by whole pieces alone, so that nothing drawn over the bar is taken for a handle: a description lets the handle through, darker."""

    name, panel, area, produces = "inventory_part", "inventory", "scroll_bar", ("inventory_part",)

    def read(self, area: np.ndarray) -> dict[str, Reading]:
        *arrows, handle = _bar()
        blue, grey = (any(_like(area[top:top + ARROW], drawn[i * ARROW:(i + 1) * ARROW]) for i, top in enumerate(ARROWS)) for drawn in arrows)
        found = [top for top in range(ARROWS[0] + ARROW, ARROWS[1] - len(handle) + 1) if _like(area[top:top + 1], handle[:1]) and _like(area[top:top + len(handle)], handle)]
        if blue and not grey and len(found) == 1:
            return {"inventory_part": Reading.of(found[0] + HANDLE_EDGE)}
        if grey and not blue and not found:
            return {"inventory_part": Reading.of("whole")}
        return {"inventory_part": Reading.none("covered")}


EXTENSION = Extension("inventory", panels=[InventoryWindow()], readers=[InventoryReader(), InventoryPart()],
                      values=[ValueDefinition("inventory", announced=False), ValueDefinition("inventory_part", announced=False)])
