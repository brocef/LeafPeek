"""Learns items while playing: records each new one once, and which picture belongs to which name (docs/items.md).

Readers remember nothing, so they cannot learn. This sees each picture after them, and adds what it learned to the inventory they read.
Nothing is learned from a browser's pictures; `name_learned` names items in them by what was learned from the game's own.
"""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import replace

import numpy as np

from leafpeek import extend
from leafpeek.builtin import inventory, pointer, shop, slots
from leafpeek.builtin.descriptions import Description, hovered_points
from leafpeek.engine.analysis import ReadArea, interface
from leafpeek.engine.analysis import corner as corner_of  # `corner` names the corners below
from leafpeek.engine.state import Event
from leafpeek.extend import Reading
from leafpeek.tables import icons, items
from leafpeek.tables.seen import LearnedPictures, SeenItems

OFTEN = 3  # pictures of the game in which an item must look the same
FRAME = slots.FRAME
LARGE = [(right, down) for down in (20, 39, 59) for right in (4, 5)]  # where a description shows the item at double size, below one to three lines
LOOKS = 3  # at each description, of which the last ones are kept, since the mouse may cover the picture in one
SOLID = 40  # the fewest pixels that say which item it is
TWICE = 2  # pictures of the game in which a description must have the same name
SHARED = "Scroll: "  # scrolls for equipment share their pictures
# The smallest share of each side of a slot's frame that must still be the frame's colour, black or a shadow when an item's own
# colours reach over it (`_spilled`). Measured on every inventory and shop recording up to 2026-12-16: the Maplemas Ham's worst
# side is 0.78; of the 37 other pictures covered by something that is not the hand (a window, a menu, a description), none
# reaches more than 0.34.
HALF = 0.5


class Learner:
    def __init__(self, seen: SeenItems) -> None:
        self.seen = seen
        self._times: Counter[tuple[str, str | None]] = Counter()  # how often each picture was seen, with its name if one was beside it
        self._large: dict[str, deque[np.ndarray]] = {}  # what descriptions showed, by name
        self._matched: set[str] = set()  # names whose picture was found
        self._whole: Counter[str] = Counter()  # how often each picture was seen with its slot's whole frame (`_framed`)
        self._plain: dict[tuple[str | None, int, int], np.ndarray] = {}  # what each slot of the open tab showed when nothing covered it, by tab and place
        self._pointed: tuple[tuple[int, int], str] | None = None  # the slot under the mouse in the last picture, and its description's name

    def complete(self, pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea]) -> tuple[dict[str, Reading], list[dict]]:
        """The readings, with the names that were learned, and what is new. Pictures from a browser's screen sharing are left alone: their
        colours are near the game's, never exact, so a picture learned from one would be a slightly wrong copy, and a name learned from
        the Mac's pictures could be given to the wrong one (docs/items.md)."""
        readings, new = dict(readings), []
        before, self._pointed = self._pointed, None  # so a picture without a description ends what the one before said
        if any(area.browser for area in areas.values()):
            return readings, new
        open_ = {name: readings[name].value for name in ("inventory", "shop", "descriptions") if name in areas and name in readings and readings[name].value is not None}
        if "inventory" not in open_ and "shop" not in open_:  # skills have descriptions too
            return readings, new
        pixels = interface(pixels, next(iter(areas.values())))  # every area of one frame has the same scale and block start
        corner = {name: corner_of(areas[name]) for name in open_}
        # With the mouse on an item, a description covers a part of it. In a picture sent in parts the reason is never `not_open`
        # (`analyse`), since one could be open where nothing was sent: so items' pictures are learned from whole pictures only.
        free = "descriptions" not in readings or readings["descriptions"].reason == "not_open"
        if "descriptions" in open_:
            new += self._descriptions(pixels, corner["descriptions"], open_["descriptions"])
        if "shop" in open_:
            new += self._shop(pixels, corner["shop"], open_["shop"], free)
        if "inventory" in open_:
            pointed = self._under_mouse(pixels, corner, open_, before) if "descriptions" in open_ else None
            readings["inventory"] = Reading.of(self._inventory(pixels, corner["inventory"], open_["inventory"], free, pointed))
        return readings, new

    def _under_mouse(self, pixels: np.ndarray, corner: Mapping[str, tuple[int, int]], open_: Mapping[str, object],
                     before: tuple[tuple[int, int], str] | None) -> tuple[tuple[int, int], str] | None:
        """The place of the slot under the mouse and the name that its description gives it, when both are certain: the description shows that
        slot's picture, it could belong to no other slot, and the picture before said the same (`before`), since a description can be
        one picture behind the mouse. A name that this contradicts is taken from the slot's picture."""
        item: Description = open_["descriptions"][0]  # the item under the mouse comes first
        value: inventory.Inventory = open_["inventory"]
        found = []
        if item.place is None or item.at_edge or (large := _large(pixels, corner["descriptions"], item)) is None:
            return None
        points = [tuple(corner["descriptions"][n] + point[n] - corner["inventory"][n] for n in (0, 1)) for point in hovered_points(item)]
        for slot in value.slots:
            x, y = slot.place[:2]
            if slot.empty or not any(x <= right < x + slots.SIZE and y <= down < y + slots.SIZE for right, down in points):
                continue
            left, top = corner["inventory"][0] + x, corner["inventory"][1] + y
            for shown in (pixels[top:top + slots.SIZE, left:left + slots.SIZE], self._plain.get((value.tab, x, y))):  # the hand may cover it now
                if shown is not None and shown.shape[:2] == (slots.SIZE, slots.SIZE) and _shows([large], shown, _solid(shown)):
                    found.append(((x, y), shown))
                    break
        if len(found) != 1:
            return None
        place, shown = found[0]
        self._pointed = place, item.name
        if before != self._pointed:
            return None
        if SHARED not in item.name:
            self.seen.picture(slots.fingerprint(shown), None, item.name)
        return self._pointed

    def gained(self, events: Iterable[Event]) -> list[dict]:
        return [new for e in events if e.kind == "item_gained" and items.identify(e.data["item"], e.data["category"]) is None for new in self._name(e.data["item"], e.data["category"], "message")]

    def _name(self, name: str, category: str | None, where: str) -> Iterator[dict]:
        if self.seen.add(name, category, where):
            yield {"item": name, "category": category, "seen_in": where}

    def _often(self, fingerprint: str, name: str | None) -> bool:
        self._times[fingerprint, name] += 1
        return self._times[fingerprint, name] == OFTEN

    def _descriptions(self, pixels: np.ndarray, corner: tuple[int, int], value: tuple) -> Iterator[dict]:
        for item in value:
            if self._times["", item.name] < TWICE:  # the mouse can make a letter look like another for a moment
                self._times["", item.name] += 1
                if self._times["", item.name] < TWICE:
                    continue
            yield from self._name(item.name, "Equip" if item.equipment else None, "description")
            if item.name in self._matched or SHARED in item.name:
                continue
            if (large := _large(pixels, corner, item)) is None:
                continue
            self._large.setdefault(item.name, deque(maxlen=LOOKS)).append(large)
            same = [fingerprint for fingerprint, art in self.seen.pictures() if _shows([large], art, _solid(art))]
            if len(same) == 1:
                self._matched.add(item.name)
                self.seen.picture(same[0], None, item.name)

    def _shop(self, pixels: np.ndarray, corner: tuple[int, int], value: shop.Shop, free: bool) -> Iterator[dict]:
        for side, rows in ((shop.STOCK, value.stock), (shop.OWN, value.own)):
            category = value.own_tab.capitalize() if side == shop.OWN and value.own_tab else None
            for row, item in enumerate(rows):
                if item is None:
                    continue
                yield from self._name(item.name, category, "shop")
                x, y = corner[0] + item.place[0] + 2, corner[1] + item.place[1] + 2
                if free and not item.name.endswith("...") and SHARED not in item.name and _framed(pixels, x, y, slots.EMPTY, left=False):
                    picture = pixels[y:y + slots.SIZE, x:x + slots.SIZE]
                    if self._often(slots.fingerprint(picture), item.name):
                        self.seen.picture(slots.fingerprint(picture), picture, item.name)

    def _inventory(self, pixels: np.ndarray, corner: tuple[int, int], value: inventory.Inventory, free: bool,
                   pointed: tuple[tuple[int, int], str] | None = None) -> inventory.Inventory:
        """With the names that were learned, and without those that turned out to be another item's too. Unknown pictures are recorded, but
        not told: they are told when their name is seen. The counts of the items named here are read as the reader reads them, with the
        pointer's hand found once in the window, the first time a count needs it. `pointed`: what `_under_mouse` found."""
        done = []
        masks: list[np.ndarray | None] = []  # the hand's mask, worked out the first time a slot needs it

        def hand(slot: inventory.Slot) -> np.ndarray | None:
            if not masks:  # the window from the corner, as the reader is given it; a slot's place is from the same corner
                masks.append(pointer.hand_dragging(pixels, corner[1], corner[0], *_window(pixels, corner).shape[:2]))
            over, (x, y) = masks[0], slot.place[:2]
            return None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE]

        def near(slot: inventory.Slot) -> np.ndarray | None:
            """The hand's mask over the slot and its one-pixel frame, cut off where the frame lies outside the window."""
            hand(slot)
            over, (x, y) = masks[0], slot.place[:2]
            return None if over is None else over[max(y - 1, 0):y + slots.SIZE + 1, max(x - 1, 0):x + slots.SIZE + 1]

        doubted = self.seen.doubted
        if free:
            self._plain = {}
        for slot in value.slots:
            x, y = corner[0] + slot.place[0], corner[1] + slot.place[1]
            picture = pixels[y:y + slots.SIZE, x:x + slots.SIZE]
            if free and not slot.empty:
                self._plain[value.tab, *slot.place[:2]] = picture.copy()
            if pointed is not None and slot.place[:2] == pointed[0]:
                if slot.name != pointed[1]:
                    item = items.named(pointed[1], among=items.in_tab(value.tab))
                    band = slots.count_covered(slots.cooldown_top(picture))
                    slot = replace(slot, name=pointed[1], count=slots.count(picture, cooldown=band, hand=hand(slot)), id=item.id if item else None, covered=None)
                done.append(slot)
                continue
            if slot.name in doubted:
                hand(slot)  # it works out the mask
                slot = inventory.unnamed(_window(pixels, corner), *slot.place[:2], masks[0])
            if slot.name is None and not slot.empty:
                fingerprint = slots.fingerprint(picture)
                if (top := slots.cooldown_top(picture)) is not None:  # a cooldown's band, which moves: its picture is never kept
                    found = {self.seen.named(f) for f, art in self.seen.pictures() if art is not None and slots.cooled_alike(picture, top, art)}
                    if len(found) == 1 and (name := found.pop()) and (name := icons.name_in_tab(name, value.tab)):
                        item = items.named(name, among=items.in_tab(value.tab))
                        slot = replace(slot, name=name, count=slots.count(picture, cooldown=slots.count_covered(top), hand=hand(slot)), id=item.id if item else None, covered=None)
                    done.append(slot)
                    continue
                whole = _framed(pixels, x, y, FRAME)
                if free and value.tab and (whole or _spilled(pixels, x, y, FRAME, near(slot))):
                    # A picture first kept through `_spilled` may have a covered corner: the first picture seen OFTEN times with its
                    # whole frame takes its place (SeenItems.picture), so a corner cover is never kept for good.
                    first = self._often(fingerprint, None)
                    if whole:
                        self._whole[fingerprint] += 1
                    if first or whole and self._whole[fingerprint] == OFTEN:
                        solid = _solid(picture)
                        shown = [name for name, large in self._large.items() if name not in self._matched and _shows(large, picture, solid)]
                        self.seen.picture(fingerprint, picture, shown[0] if len(shown) == 1 else None, spilled=not whole)
                        self._matched.update(shown if len(shown) == 1 else ())
                if (name := self.seen.named(fingerprint)) and (name := icons.name_in_tab(name, value.tab)):
                    item = items.named(name, among=items.in_tab(value.tab))
                    slot = replace(slot, name=name, count=slots.count(picture, hand=hand(slot)), id=item.id if item else None, covered=None)
            done.append(slot)
        return replace(value, slots=tuple(done))


def _large(pixels: np.ndarray, corner: tuple[int, int], item: Description) -> np.ndarray | None:
    """What a description shows at each place where the item's picture at double size can be, halved; None when all go over the picture's edge."""
    x, y = corner[0] + item.place[0], corner[1] + item.place[1]
    parts = [pixels[y + down:y + down + 64:2, x + right:x + right + 64:2] for right, down in LARGE]
    parts = [part for part in parts if part.shape[:2] == (slots.SIZE, slots.SIZE)]
    return np.stack(parts) if parts else None


def _window(pixels: np.ndarray, corner: tuple[int, int]) -> np.ndarray:
    """The inventory's window from its corner, as its reader is given it; a slot's place is from the same corner."""
    spec = inventory.InventoryWindow.areas["window"]
    return pixels[corner[1]:corner[1] + spec.y + spec.height, corner[0]:corner[0] + spec.x + spec.width]


def name_learned(pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea], learned: LearnedPictures,
                 font_set: str = "crossover") -> dict[str, Reading]:
    """The readings of a browser's picture, with the inventory's items named by the shipped pictures and the learned ones compared
    together (docs/items.md). A learned picture can add its own name, or leave a slot unnamed that the shipped ones alone had named:
    when it has no name itself, or when the slot is not clearly nearest to one picture. It never makes a shipped picture name a slot
    that the reader left unnamed. `font_set`: the one the picture was read with. The readings given are not changed."""
    readings = dict(readings)
    area, reading = areas.get("inventory"), readings.get("inventory")
    if area is None or not area.browser or reading is None or reading.value is None:
        return readings
    value: inventory.Inventory = reading.value
    with extend._reading_as(True, font_set):  # the colours and letters the readers read it with
        # Only the window's part of the picture is brought to the interface's size: the same pixels as `_window` of the whole, sooner
        window = interface(pixels[area.y:area.y + area.height, area.x:area.x + area.width], replace(area, down=0, across=0))
        masks: list[np.ndarray | None] = []

        def hand() -> np.ndarray | None:
            """The hand's mask over the window, searched for the first time a slot needs it."""
            if not masks:
                before = min(pointer.BESIDE[0], (area.x - area.across) // area.scale)  # whole blocks, so that the window's own pixels stay as they are
                left, right = area.x - before * area.scale, area.x + area.width + pointer.BESIDE[1] * area.scale
                wider = interface(pixels[area.y:area.y + area.height, left:right], replace(area, down=0, across=0))
                masks.append(pointer.hand_dragging(wider, 0, before, *window.shape[:2]))
            return masks[0]

        start = (area.down, area.across) if area.scale == 2 else None
        done = []
        for slot in value.slots:
            x, y = slot.place[:2]
            if slot.name in learned.doubted:  # another item was seen to have its picture
                done.append(inventory.unnamed(window, x, y, hand()))
                continue
            picture = window[y:y + slots.SIZE, x:x + slots.SIZE]
            if slot.empty or slot.name is not None and items.pictured(slots.fingerprint(picture)) == slot.name:  # exact, so in no doubt
                done.append(slot)
                continue
            found, top = inventory.nearest(picture, learned, start)
            fingerprint, kept = found or (None, None)
            if fingerprint is not None and items.shipped(fingerprint):
                done.append(slot)  # as the reader has it, which left it unnamed when the mouse covers it
                continue
            name = learned.named(fingerprint) if fingerprint is not None and not inventory.under_hand(picture, kept) else None
            name = name and icons.name_in_tab(name, value.tab)
            if name is not None:
                item, over = items.named(name, among=items.in_tab(value.tab)), hand()
                count = slots.count(picture, cooldown=slots.count_covered(top), hand=None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE])
                slot = replace(slot, name=name, count=count, id=item.id if item else None, covered=None)
            elif slot.name is not None:
                slot = inventory.unnamed(window, x, y, hand())
            done.append(slot)
    readings["inventory"] = Reading.of(replace(value, slots=tuple(done)))
    return readings


def _sides(pixels: np.ndarray, x: int, y: int, colour: tuple[int, int, int], left: bool = True) -> tuple[list[np.ndarray], list[np.ndarray]] | None:
    """The sides of a slot's one-pixel frame (top, bottom, right and, with `left`, left), and for each which of its pixels are the
    frame's colour, black, or the frame's colour darkened evenly (a shadow); None when the slot is at the picture's edge."""
    end = slots.SIZE
    if x < 1 or y < 1 or y + end >= pixels.shape[0] or x + end >= pixels.shape[1]:
        return None
    sides = [pixels[y - 1, x:x + end], pixels[y + end, x:x + end], pixels[y:y + end, x + end]] + [pixels[y:y + end, x - 1]] * left
    return sides, [(side == colour).all(-1) | (side == 0).all(-1) | slots.shadow(side, colour) for side in sides]


def _framed(pixels: np.ndarray, x: int, y: int, colour: tuple[int, int, int], left: bool = True) -> bool:
    """Whether the frame around a slot can be seen, so that nothing covers the item. In shops, the count is on its left side.
    Some items reach over the frame (Cranberry Sauce): their black outline, and their shadow, which darkens the frame's colour
    evenly, are not a cover. The pointer's outline is black too, but its hand's colours are then near. An item whose own colours
    reach over the frame is judged by `_spilled`, in the inventory only."""
    found = _sides(pixels, x, y, colour, left)
    if found is None:
        return False
    sides, item = found
    if all(bool((side == colour).all()) for side in sides):
        return True
    return all(bool(seen.all()) for seen in item) and slots.hand_pixels(pixels[y - 1:y + slots.SIZE + 1, x - 1:x + slots.SIZE + 1]) == 0


def _spilled(pixels: np.ndarray, x: int, y: int, colour: tuple[int, int, int], near: np.ndarray | None) -> bool:
    """Whether an item's own colours reach over its slot's frame with nothing covering it, as the Maplemas Ham's plate and garnish
    do. For a frame `_framed` refused: some pixel of the frame is neither its colour, black nor a shadow; on each side at least
    HALF still is; the pointer's hand found over the window (`near`, over the slot and its frame) touches neither; and the slot
    and its frame hold fewer than slots.HIDES pixels of the hand's colours (the ham has 12). A cover that passes all of this anyway
    (a hand of a form never recorded, over less than half of each side) costs an unnamed learned picture, never a wrong name: a
    picture is named only when a description shows exactly its own pixels (`_shows`)."""
    found = _sides(pixels, x, y, colour)
    if found is None:
        return False
    _, item = found
    if all(bool(seen.all()) for seen in item) or any(float(seen.mean()) < HALF for seen in item):
        return False
    if near is not None and near.any():
        return False
    return slots.hand_pixels(pixels[y - 1:y + slots.SIZE + 1, x - 1:x + slots.SIZE + 1]) < slots.HIDES


def _solid(art: np.ndarray) -> np.ndarray:
    """The item's own pixels, in the part that the fingerprint covers. A see-through pixel, such as a soft edge or a shadow, is the
    slot's colour darkened by the same amount in each channel; it is left out, since in a description it darkens the description's
    own colour instead (Cranberry Sauce has one, beside its clock)."""
    shadow = slots.shadow(art[2:18, 12:30], slots.EMPTY)
    solid = np.zeros(art.shape[:2], bool)
    solid[2:18, 12:30] = (art[2:18, 12:30] != slots.EMPTY).any(axis=-1) & ~shadow
    return solid


def _shows(large: Iterable[np.ndarray], art: np.ndarray, solid: np.ndarray) -> bool:
    """Whether a description shows this item. Only the item's own pixels count, since the description is see-through."""
    own = art[solid]
    return len(own) >= SOLID and any(bool((look[:, solid] == own).all(axis=(1, 2)).any()) for look in large)
