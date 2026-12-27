"""Learns items while playing: records each new one once, and which picture belongs to which name (docs/items.md).

Readers remember nothing, so they cannot learn. This sees each picture after them, and adds what it learned to the inventory they read.
Nothing is learned from a browser's pictures; `name_learned` names items in them by what was learned from the game's own, and `Pointing` the one
under the mouse by its description.
"""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import replace
from functools import cache

import numpy as np

from leafpeek import extend
from leafpeek.builtin import inventory, pointer, shop, slots
from leafpeek.builtin.descriptions import Description, hovered_points
from leafpeek.engine.analysis import ReadArea, interface
from leafpeek.engine.analysis import corner as corner_of  # `corner` names the corners below
from leafpeek.engine.state import Event
from leafpeek.extend import Reading
from leafpeek.tables import icons, items, straight
from leafpeek.tables.seen import LearnedPictures, SeenItems

OFTEN = 3  # pictures of the game in which an item must look the same
FRAME = slots.FRAME
LARGE = [(right, down) for down in (20, 39, 59) for right in (4, 5)]  # where a description shows the item at double size, below one to three lines
LOOKS = 3  # at each description, of which the last ones are kept, since the mouse may cover the picture in one
SOLID = 40  # the fewest pixels that say which item it is
FREE = 12  # the fewest of an item's own pixels that the hand must leave in sight, to say that nothing else lies over its slot (`_only_the_hand_over`)
TWICE = 2  # pictures of the game in which a description must have the same name
SHARED = "Scroll: "  # scrolls for equipment share their pictures
# The smallest share of each side of a slot's frame that must still be the frame's colour, black or a shadow when an item's own
# colours reach over it (`_spilled`). Measured on every inventory and shop recording up to 2026-12-16: the Maplemas Ham's worst
# side is 0.78; of the 37 other pictures covered by something that is not the hand (a window, a menu, a description), none
# reaches more than 0.34.
HALF = 0.5


Box = tuple[str, tuple[int, int]]  # a description's name, and the place of that name in the picture


def _list() -> np.ndarray:
    """Where the list of the inventory shows what lies in it, from its first slot's corner: the slots and the scroll bar. Not the outermost pixels
    of a slot, on which a marker can run round it: it moved in most of the recorded pictures in which nothing else did."""
    bar = inventory.InventoryWindow.areas["scroll_bar"]
    inside = np.zeros((bar.height, bar.x + bar.width), bool)
    for row in range(inventory.ROWS):
        for column in range(inventory.COLUMNS):
            x, y = column * inventory.PITCH[0], row * inventory.PITCH[1]
            inside[y + 1:y + slots.SIZE - 1, x + 1:x + slots.SIZE - 1] = True
    inside[:, bar.x:] = True
    return inside


LIST = _list()


class Learner:
    def __init__(self, seen: SeenItems) -> None:
        self.seen = seen
        self._times: Counter[tuple[str, str | None]] = Counter()  # how often each picture was seen, with its name if one was beside it
        self._large: dict[str, deque[np.ndarray]] = {}  # what descriptions showed, by name
        self._matched: set[str] = set()  # names whose picture was found
        self._whole: Counter[str] = Counter()  # how often each picture was seen with its slot's whole frame (`_framed`)
        self._plain: dict[tuple[str | None, int, int], np.ndarray] = {}  # what each slot of the open tab showed when nothing covered it, by tab and place
        self._pointed: tuple[tuple[int, int], str] | None = None  # the slot under the mouse in the last picture, and its description's name
        self._resting = Resting()

    def complete(self, pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea],
                 again: bool = False) -> tuple[dict[str, Reading], list[dict]]:
        """The readings, with the names that were learned, and what is new. Pictures from a browser's screen sharing are left alone: their
        colours are near the game's, never exact, so a picture learned from one would be a slightly wrong copy, and a name learned from
        the Mac's pictures could be given to the wrong one (docs/items.md). `again`: the picture is the last one, sent again."""
        readings, new = dict(readings), []
        before, self._pointed = self._pointed, None  # so a picture without a description ends what the one before said
        resting, self._resting = self._resting, Resting()  # so a picture without the inventory ends what was seen of its list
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
            self._resting, pointed = resting, None
            if "descriptions" in open_:
                boxes, mouse = _boxes(open_["descriptions"], corner), _by_the_hand(readings.get("equipment_numbers"), corner)
                resting.see(pixels, open_["inventory"].tab, corner["inventory"], boxes, mouse, again)
                pointed = self._under_mouse(pixels, corner, open_, before)
            elif free:
                resting.see(pixels, open_["inventory"].tab, corner["inventory"], (), None, again)
            else:  # a description that does not read: the list of the next one that does is compared with the picture before this one
                resting.stir()
            readings["inventory"] = Reading.of(self._inventory(pixels, corner["inventory"], open_["inventory"], free, pointed))
        return readings, new

    def _under_mouse(self, pixels: np.ndarray, corner: Mapping[str, tuple[int, int]], open_: Mapping[str, object],
                     before: tuple[tuple[int, int], str] | None) -> tuple[tuple[int, int], str] | None:
        """The place of the slot under the mouse and the name that its description gives it, when both are certain: the description shows that
        slot's picture, it could belong to no other slot, and the picture before said the same (`before`), since a description can be
        one picture behind the mouse. While the hand hides another slot under one of the two points, whatever that one showed before, the item can
        have come to it under the hand, and the one that fits only look like it. Then, and where both fit, only the hand says which one it is,
        while it rests (`Resting`). A name that this contradicts is taken from the slot's picture."""
        item: Description = open_["descriptions"][0]  # the item under the mouse comes first
        value: inventory.Inventory = open_["inventory"]
        found, doubt = [], False
        if item.place is None or item.at_edge or (large := _large(pixels, corner["descriptions"], item)) is None:
            return None
        points = [tuple(corner["descriptions"][n] + point[n] - corner["inventory"][n] for n in (0, 1)) for point in hovered_points(item)]
        window = _window(pixels, corner["inventory"])

        @cache
        def hand() -> np.ndarray | None:
            return pointer.hand_dragging(pixels, corner["inventory"][1], corner["inventory"][0], *window.shape[:2])

        for slot in _under(points, value):
            x, y = slot.place[:2]
            if slot.empty:
                continue
            left, top = corner["inventory"][0] + x, corner["inventory"][1] + y
            for shown in (pixels[top:top + slots.SIZE, left:left + slots.SIZE], self._plain.get((value.tab, x, y))):  # the hand may cover it now
                if shown is not None and shown.shape[:2] == (slots.SIZE, slots.SIZE) and _shows([large], shown, _solid(shown)):
                    found.append(((x, y), shown))
                    break
            else:
                doubt = doubt or _names_beside_the_hand(slot, window, hand) is None
        if by_the_hand := doubt or len(found) > 1:
            under = [slot.place[:2] for slot in _under([self._resting.mouse], value)] if self._resting.mouse is not None else []
            found = [(place, shown) for place, shown in found if place in under and _only_the_hand_over(window, place, shown, hand())]
        if len(found) != 1:
            return None
        place, shown = found[0]
        pointed = place, item.name
        if by_the_hand:
            sure = self._resting.sure(pointed)
        else:
            sure, self._pointed = before == pointed, pointed
        if not sure:
            return None
        if SHARED not in item.name:
            self.seen.picture(slots.fingerprint(shown), None, item.name)
        return pointed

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
        if free:  # what the hand hides now keeps the picture from before: the hand is often there before the description comes
            hidden = {(value.tab, *slot.place[:2]) for slot in value.slots if _names_beside_the_hand(slot, _window(pixels, corner)) is None}
            self._plain = {at: shown for at, shown in self._plain.items() if at in hidden}
        for slot in value.slots:
            x, y = corner[0] + slot.place[0], corner[1] + slot.place[1]
            picture = pixels[y:y + slots.SIZE, x:x + slots.SIZE]
            if free and not slot.empty:
                self._plain.setdefault((value.tab, *slot.place[:2]), picture.copy())
            if pointed is not None and slot.place[:2] == pointed[0]:
                if slot.name != pointed[1]:
                    band = slots.count_covered(slots.cooldown_top(picture))
                    slot = _pointed_at(slot, pointed[1], value.tab, slots.count(picture, cooldown=band, hand=hand(slot)))
                done.append(slot)
                continue
            if slot.name in doubted or not doubted.isdisjoint(slot.could_be):
                hand(slot)  # it works out the mask
                slot = inventory.unnamed(_window(pixels, corner), *slot.place[:2], masks[0])
            if slot.name is None and not slot.empty:
                fingerprint = slots.fingerprint(picture)
                if (top := slots.cooldown_top(picture)) is not None:  # a cooldown's band, which moves: its picture is never kept
                    found = {self.seen.named(f) for f, art in self.seen.pictures() if art is not None and slots.cooled_alike(picture, top, art)}
                    if len(found) == 1 and (name := found.pop()):
                        slot = inventory.called(slot, name, value.tab, slots.count(picture, cooldown=slots.count_covered(top), hand=hand(slot)))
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
                if name := self.seen.named(fingerprint):
                    slot = inventory.called(slot, name, value.tab, slots.count(picture, hand=hand(slot)))
            done.append(slot)
        return replace(value, slots=tuple(done))


def _boxes(value: tuple, corner: Mapping[str, tuple[int, int]]) -> tuple[Box, ...]:
    """The name that each description shows, and its place in the picture: the one of the item under the mouse first."""
    return tuple((item.name, (corner["descriptions"][0] + item.place[0], corner["descriptions"][1] + item.place[1])) for item in value if item.place is not None)


class Resting:
    """Whether the mouse has rested while the inventory's list and the description stayed together, so that the hand's place may say which of two
    slots the mouse is on (`Learner._under_mouse`). Only new pictures count: one that is given again, or the same to the last pixel, as a game that
    stalls gives them, says what it said before.

    A list can change under a resting mouse: it is scrolled or sorted, or another tab opens. The description can then still be of the item that lay
    there before, for as long as the game is late. So the one that shows when the list changes counts for nothing until it has gone, says another
    name or hangs elsewhere, as it does when the mouse moves. The same holds for one that stays where it is while the hand moves. Any change of a
    slot's picture counts, also a count or a cooldown's band: what these cost is only a name that the hand would have given."""

    def __init__(self) -> None:
        self.mouse: tuple[int, int] | None = None  # the place in the window that the hand has pointed at since the new picture before, or None
        self._at: tuple[int, int] | None = None  # the same in the last new picture alone
        self._last: np.ndarray | None = None  # that picture, and its open tab
        self._tab: str | None = None
        self._boxes: tuple[Box, ...] = ()
        self._first: tuple[int, int] | None = None  # where the hand pointed when it first agreed with the description that shows
        self._late: Box | None = None  # the description that showed when the list last changed, or stayed where it was while the hand moved
        self._said: tuple[tuple[int, int], str] | None = None  # what the hand said in the last new picture, and in the one before
        self._before: tuple[tuple[int, int], str] | None = None

    def stir(self) -> None:
        """What the hand said until now counts no more."""
        self.mouse = self._at = self._said = self._before = None

    def see(self, pixels: np.ndarray, tab: str | None, corner: tuple[int, int], boxes: tuple[Box, ...], mouse: tuple[int, int] | None, again: bool) -> None:
        """A picture with the inventory open. `boxes`: its descriptions (`_boxes`). `mouse`: where the hand and the first one say it points."""
        last = self._last
        if last is not None and (again or mouse is not None and (mouse, boxes) == (self._at, self._boxes) and _same(pixels, last)):
            return
        described = boxes[0] if boxes else None
        if described is None:
            self._late = self._first = None
        elif last is None or tab != self._tab or _list_changed(last, pixels, corner, () if boxes == self._boxes else self._boxes + boxes):
            self._late = described
        elif described in self._boxes[:1] and mouse is not None and self._first not in (None, mouse):  # up or down as far as a maker's line is high
            self._late = described
        elif self._late is not None and described[1] != self._late[1]:
            self._late = None
        if described not in self._boxes[:1]:
            self._first = None
        self._first = self._first or mouse
        self.mouse = mouse if mouse == self._at and described != self._late else None
        self._last, self._tab, self._boxes, self._at = pixels, tab, boxes, mouse
        self._before, self._said = self._said, None

    def sure(self, pointed: tuple[tuple[int, int], str]) -> bool:
        """Whether the new picture before said the same slot and name by the hand as this one does."""
        self._said = pointed
        return self._before == pointed


def _same(pixels: np.ndarray, last: np.ndarray) -> bool:
    """Whether two pictures are the same to the last pixel. A few rows tell most apart, sooner than the whole."""
    return pixels is last or pixels.shape == last.shape and np.array_equal(pixels[::32], last[::32]) and np.array_equal(pixels, last)


def _list_changed(last: np.ndarray, pixels: np.ndarray, corner: tuple[int, int], boxes: Iterable[Box]) -> bool:
    """Whether a slot or the scroll bar shows something else than in the picture before, where neither picture has the hand over it. `boxes`: the
    descriptions of the two pictures, when they are not the same ones; each lies right of and below the higher of the mouse's two points, so
    nothing there is compared."""
    left, top = corner[0], corner[1] + inventory.FIRST[1]
    height, width = LIST.shape
    was, now = (picture[top:top + height, left:left + width] for picture in (last, pixels))
    if was.shape != now.shape:
        return True
    other = (was != now).any(-1) & LIST[:now.shape[0], :now.shape[1]]
    for _, place in boxes:
        right, down = hovered_points(Description("", place=place))[1]
        other[max(down - top, 0):, max(right - left, 0):] = False
    for picture in (last, pixels):
        if not other.any():
            return False
        if (hand := pointer.hand_dragging(picture, top, left, height, width)) is not None:
            other &= ~hand
    return bool(other.any())


def _by_the_hand(numbers: Reading | None, corner: Mapping[str, tuple[int, int]]) -> tuple[int, int] | None:
    """Where the mouse points, from the inventory's corner, when the hand stands at one of the two places from which the first description can
    hang (`descriptions._mouse`): 24 rows apart, so it is never in doubt which. None from a browser and without the hand."""
    mouse = numbers.value[0].mouse if numbers is not None and numbers.value else None
    return None if mouse is None else tuple(corner["descriptions"][n] + mouse[n] - corner["inventory"][n] for n in (0, 1))


def _only_the_hand_over(window: np.ndarray, place: tuple[int, int], shown: np.ndarray, hand: np.ndarray | None) -> bool:
    """Whether the slot still shows this item wherever the hand leaves it free, and that at FREE pixels at least. Another window can lie over the slot, and
    the description belong to an item in that one; it can have a pixel of the same colour by chance."""
    inside = np.s_[place[1]:place[1] + slots.SIZE, place[0]:place[0] + slots.SIZE]
    free = _solid(shown) if hand is None else _solid(shown) & ~hand[inside]
    return bool(free.sum() >= FREE and (window[inside][free] == shown[free]).all())


def _pointed_at(slot: inventory.Slot, name: str, tab: str | None, count: int | None) -> inventory.Slot:
    """The slot with the name that the description of the item under the mouse gives it, also where other items have its picture."""
    item = items.named(name, among=items.in_tab(tab))
    return replace(slot, name=name, count=count, id=item.id if item else None, covered=None, could_be=())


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
        window, hand = _sent_window(pixels, area)
        start = (area.down, area.across) if area.scale == 2 else None
        done = []
        for slot in value.slots:
            x, y = slot.place[:2]
            if slot.name in learned.doubted or not learned.doubted.isdisjoint(slot.could_be):  # another item was seen to have its picture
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
            if name:
                over = hand()
                slot = inventory.called(inventory.unnamed(window, x, y, over), name, value.tab, slots.count(
                    picture, cooldown=slots.count_covered(top), hand=None if over is None else over[y:y + slots.SIZE, x:x + slots.SIZE]))
            elif slot.name is not None or slot.could_be:
                slot = inventory.unnamed(window, x, y, hand())
            done.append(slot)
    readings["inventory"] = Reading.of(replace(value, slots=tuple(done)))
    return readings


def _sent_window(pixels: np.ndarray, area: ReadArea) -> tuple[np.ndarray, Callable[[], np.ndarray | None]]:
    """The inventory's window in a browser's picture, at the interface's size, and a function that gives the hand's mask over it, searched for the
    first time it is asked. Only the window's part of the picture is made smaller: the same pixels as `_window` of the whole, sooner."""
    window = interface(pixels[area.y:area.y + area.height, area.x:area.x + area.width], replace(area, down=0, across=0))
    masks: list[np.ndarray | None] = []

    def hand() -> np.ndarray | None:
        if not masks:
            before = min(pointer.BESIDE[0], (area.x - area.across) // area.scale)  # whole blocks, so that the window's own pixels stay as they are
            left, right = area.x - before * area.scale, area.x + area.width + pointer.BESIDE[1] * area.scale
            wider = interface(pixels[area.y:area.y + area.height, left:right], replace(area, down=0, across=0))
            masks.append(pointer.hand_dragging(wider, 0, before, *window.shape[:2]))
        return masks[0]

    return window, hand


def _under(points: Iterable[tuple[int, int]], value: inventory.Inventory) -> list[inventory.Slot]:
    """The slots under these points, given from the window's corner."""
    return [slot for slot in value.slots if any(slot.place[0] <= right < slot.place[0] + slots.SIZE and slot.place[1] <= down < slot.place[1] + slots.SIZE
                                                for right, down in points)]


def _names(slot: inventory.Slot) -> frozenset[str] | None:
    """The names that the slot's item can have, with straight apostrophes: none for an empty slot and for an item in plain view that is not
    known, and None where the slot does not read."""
    if slot.name or slot.could_be:
        return frozenset(map(straight, (slot.name,) if slot.name else slot.could_be))
    return frozenset() if slot.empty or slot.covered is False else None


def _inside(slot: inventory.Slot) -> tuple[slice, slice]:
    x, y = slot.place[:2]
    return np.s_[y:y + slots.SIZE, x:x + slots.SIZE]


# The part of a slot by which items are told apart (`items.FINGERPRINT`), and 2 pixels round it, into which a browser blurs the hand's outline
TOLD_APART = np.s_[0:20, 10:32]


def _names_beside_the_hand(slot: inventory.Slot, window: np.ndarray, hand: Callable[[], np.ndarray | None] | None = None) -> frozenset[str] | None:
    """As `_names`, where nothing but the pointer's hand can cover the slot: so one that is not known, and shows no hand, is another item than those
    LeafPeek knows. Many of the game's items reach to their slot's frame, which a browser blurs, and `Slot.covered` says of none of them that
    it is in plain view. `hand`: gives the hand's mask over the window. With it, a slot of which the hand leaves `TOLD_APART` free counts as
    in plain view too: the hand reaches some rows above the place it points at, over the foot of the slot above."""
    names = _names(slot)
    if names is not None:
        return names
    if slot.covered is None:
        return None if slots.hand_hides(window[_inside(slot)]) else frozenset()
    over = hand() if hand is not None else None
    return None if over is None or over[_inside(slot)][TOLD_APART].any() else frozenset()


class Pointing:
    """Names the slot under the mouse in a browser's pictures, by its description, where its picture alone does not say which of several items
    it is (docs/items.md, "Pictures that several items share"). `Learner` does this for the game's own pictures.

    The hand lies over the item that it points at, often so much that the slot does not read. So what each slot showed when it last read is kept,
    while the window stays open at the same tab."""

    def __init__(self) -> None:
        self._forget()

    def _forget(self) -> None:
        self._tab: str | None = None
        self._read: dict[tuple[int, int], frozenset[str]] = {}  # by the slot's place in the window: `_names` when it last read
        self._described: tuple[Description, tuple[int, int]] | None = None  # the item under the mouse, and its reader's area's corner
        self._last: tuple[tuple[int, int], str] | None = None  # what the last new picture said: the slot's place and the name
        self._sure = False  # whether the new picture before it said the same

    def name(self, pixels: np.ndarray, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea], again: bool = False,
             font_set: str = "crossover") -> dict[str, Reading]:
        """The readings, with the name of the slot under the mouse from the second new picture on that gives it. `again`: the picture is the last
        one, sent again, and so no second look. `font_set`: the one the picture was read with. The readings given are not changed."""
        readings = dict(readings)
        area, reading = areas.get("inventory"), readings.get("inventory")
        if reading is not None and reading.reason == "not_looked_for":  # a part of a picture without it: it is as it was
            return readings
        if area is None or not area.browser or reading is None or reading.value is None:
            self._forget()
            return readings
        value: inventory.Inventory = reading.value
        if value.tab != self._tab:
            self._forget()
            self._tab = value.tab
        self._see(readings, areas)
        with extend._reading_as(True, font_set):  # the colours and letters the readers read it with
            window, hand = _sent_window(pixels, area)
            self._keep(value, window)
            found = self._slot(value, window, corner_of(area), hand)
            if not again:
                self._sure, self._last = found is not None and found == self._last, found
            if not self._sure or found != self._last:
                return readings
            done = [self._named(slot, found[1], value.tab, window, hand) if slot.place[:2] == found[0] else slot for slot in value.slots]
        readings["inventory"] = Reading.of(replace(value, slots=tuple(done)))
        return readings

    def _keep(self, value: inventory.Inventory, window: np.ndarray) -> None:
        names_of = _names if self._described is not None else lambda slot: _names_beside_the_hand(slot, window)  # a description covers slots too
        now = {slot.place[:2]: names for slot in value.slots if (names := names_of(slot)) is not None}
        if sum(self._read.get(place, names) != names for place, names in now.items()) > 1:  # scrolled or sorted: a slot that is covered can be another too
            self._read = {}
        self._read.update(now)

    def _see(self, readings: Mapping[str, Reading], areas: Mapping[str, ReadArea]) -> None:
        reading = readings.get("descriptions")
        if reading is not None and reading.reason == "not_looked_for":
            return
        shown = reading is not None and reading.value and "descriptions" in areas
        self._described = (reading.value[0], corner_of(areas["descriptions"])) if shown else None  # the item under the mouse comes first

    def _slot(self, value: inventory.Inventory, window: np.ndarray, corner: tuple[int, int],
              hand: Callable[[], np.ndarray | None]) -> tuple[tuple[int, int], str] | None:
        """The place of the one slot that the description can be of, and the name it says. None while the hand hides a slot under one of the mouse's
        two points that did not show the item before: it can have come there under the hand, and the one that fits only look like it. What a slot
        showed before says only that it can be the item, never that it is not. The description's own box lies below both points."""
        if self._described is None or self._described[0].place is None or self._described[0].at_edge:
            return None
        item, its = self._described
        under = _under([(its[0] + x - corner[0], its[1] + y - corner[1]) for x, y in hovered_points(item)], value)
        fits = []
        for slot in under:
            if straight(item.name) in self._read.get(slot.place[:2], ()):
                fits.append(slot)
            elif _names_beside_the_hand(slot, window, hand) is None:
                return None
        return (fits[0].place[:2], item.name) if len(fits) == 1 else None

    @staticmethod
    def _named(slot: inventory.Slot, name: str, tab: str | None, window: np.ndarray, hand: Callable[[], np.ndarray | None]) -> inventory.Slot:
        if slot.name or slot.could_be:
            return _pointed_at(slot, name, tab, slot.count)
        inside, over = _inside(slot), hand()
        band = slots.count_covered(slots.cooldown_top(window[inside]))
        return _pointed_at(slot, name, tab, slots.count(window[inside], cooldown=band, hand=None if over is None else over[inside]))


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
