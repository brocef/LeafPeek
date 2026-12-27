"""Which places of the inventory's Etc tab hold a party quest's items, how many lie there, and when that is no longer sure
(docs/bundled-plugins.md, "Party Quester").

Other items look exactly like these, so a place counts only once the mouse was on it and the game's description named it. From then on its picture
says that it can still be that item, and its number is read on. **What cannot be told apart from a change of places ends this,** and the player is
asked to point again: a wrong number is worse than none.

Every look at the tab that says which part of it is in sight goes through `Etc._look`. A place that did not read in some looks, since the hand
lay on it, can have changed at any time in between. So a change is kept as the two looks between which it happened, and two changes can have
happened at once when those times overlap."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, NamedTuple

from leafpeek.plugin import State
from leafpeek.tables import icons, items

TAB, WHOLE, SLOTS = "etc", "whole", 30
EMPTY: frozenset[str] = frozenset()
UNKNOWN = frozenset({""})  # an item in plain view that LeafPeek does not know, and so none of the quest's whose picture it knows
NEVER = (-math.inf, -math.inf)


class Number(NamedTuple):
    """How many of an item the player holds."""

    count: int
    read_at: float  # when it was read or typed; of several places, the one read longest ago
    typed: bool = False
    at_least: bool = False  # another place looks the same and was not pointed at, so it can be more


@dataclass
class Place:
    kinds: frozenset[str]  # the names its item can have
    number: int | None
    read_at: float  # when its number was read
    seen: float  # the last look in which its item read
    counted: float  # the last look in which its number read
    name: str | None = None  # the item's own name, once the mouse was on it
    moved: tuple[float, float] = NEVER  # the looks between which it last showed another item than before
    changed: tuple[float, float] = NEVER  # the same, or another number
    replaced: tuple[float, float] = NEVER  # the looks between which it last showed another number than one that was read
    unseen: tuple[float, float] = NEVER  # from the tab's coming into sight to the look in which it first read, when that was a later one
    # The number before the last change and when it was read, while a place that looks the same has not read since: the two can have changed places
    before: tuple[int, float] | None = None
    its_own: bool = False  # its number was read since the mouse named its item: one read before can be another item's
    from_before: bool = False  # it was named before the tab came into sight again, and not every place has read since
    settled: bool = False  # it read in the last look before the window was closed: what changes while it is closed is no moving about


class Pointed(NamedTuple):
    """A look with the mouse on an item while the scroll bar did not read, so that nobody knows which part of the tab it is in."""

    names: dict[int, str]
    slots: dict[int, tuple[frozenset[str], int | None]]


@dataclass
class Item:
    name: str
    part: object = None  # the part of the tab in which its places count
    lost: bool = False  # its place was known, and is no longer
    none_at: float | None = None  # when the whole tab was last seen without it
    typed: Number | None = None


def alike(name: str) -> frozenset[str]:
    """The names of the items of the tab that look like this one, its own among them."""
    return frozenset(icons.could_be(name, TAB) or (name,))


def kinds(slot: Mapping[str, Any]) -> frozenset[str] | None:
    """The names that the item in this slot can have; None where something covers it."""
    if slot["empty"]:
        return EMPTY
    if slot["name"]:
        return alike(slot["name"])
    if could_be := slot.get("could_be"):  # an older host sends none
        return frozenset(could_be)
    return UNKNOWN if slot["covered"] is False else None


def _together(one: tuple[float, float], other: tuple[float, float]) -> bool:
    return one[0] < other[1] and other[0] < one[1]


def _swapped(one: Place, other: Place, now: float) -> bool:
    """Whether both can have changed at the same time, as when two items change places, and one of the changes came into sight in this look. A place that
    had not read before can have changed too; but then the first number that reads at the other one is no change."""
    return any(now in (its[1], others[1]) and _together(its, others) for its, others in ((one.changed, other.changed), (one.replaced, other.unseen)))


class Etc:
    def __init__(self, names: Iterable[str]) -> None:
        self._names = tuple(names)
        self.now = 0.0
        self.forget()

    def forget(self) -> None:
        """Everything ends: what was pointed at, read and typed."""
        self._items = {name: Item(name) for name in self._names}
        self._parts: dict[object, dict[int, Place]] = {}
        self._part: object = None  # the one in sight in the last look that said it
        self._away = False  # whether the tab was out of sight since
        self._taken = self._read_at = -math.inf  # when the last look was taken, and its newest reading
        self._pointed: Pointed | None = None
        self._since = -math.inf  # the first look since the part in sight came into sight
        self._unread: set[int] = set()  # its slots that have not read since

    # What the game shows

    def see(self, state: State) -> None:
        """Called with every state."""
        self.now = state.time
        inventory = state.values.get("inventory")
        if inventory is None or not inventory.visible:
            self._leave()
            return
        if inventory.value["tab"] is None:  # the game is changing it, or it is covered
            return
        if inventory.value["tab"] != TAB:
            self._leave()
            return
        looked = state.looked_at("inventory")
        if looked <= self._taken:  # the same picture once more: what it showed still stands there
            for place in self._parts.get(self._part, {}).values():
                if place.read_at == self._read_at:
                    place.read_at = inventory.read_at
            for item in self._items.values():
                if item.none_at == self._read_at:
                    item.none_at = inventory.read_at
            self._read_at = inventory.read_at
            return
        part, slots = state.values.get("inventory_part"), inventory.value["slots"]
        self._taken, self._read_at = looked, inventory.read_at
        if part is None or not part.visible or part.read_at < inventory.read_at:
            self._without_bar(slots)
        else:
            self._look(part.value, slots)

    def _leave(self) -> None:
        if not self._away:
            for place in self._parts.get(self._part, {}).values():
                place.settled = place.seen == self._taken
        self._away, self._pointed = True, None

    def _without_bar(self, slots: Sequence[Mapping[str, Any]]) -> None:
        """Only what the mouse is on is kept, until a look says which part of the tab it is in."""
        self._opened_elsewhere(None)
        for item in self._items.values():
            self._end_of_none(item, slots)
        if names := self._under_mouse(slots):
            self._pointed = Pointed(names, _shown(slots))
        elif self._pointed is not None and not self._fits(self._pointed, _shown(slots)):
            self._pointed = None

    def _look(self, part: object, slots: Sequence[Mapping[str, Any]]) -> None:
        came_back, now = self._away or part != self._part, self._taken
        self._part, self._away = part, False
        self._opened_elsewhere(part)
        places = self._parts.setdefault(part, {})
        if came_back:
            self._since, self._unread = now, set(range(len(slots)))
            for place in places.values():
                place.from_before = place.name is not None
        could_be_before = {name: {n for n, place in places.items() if name in place.kinds and place.name != name} for name in self._names}
        held = {name: [place for place in places.values() if place.name == name] for name in self._names}
        for n, slot in enumerate(slots):
            self._note(places, n, slot, now)
        moved = [place for place in places.values() if place.moved[1] == now]
        if any(_together(one.moved, other.moved) for one in moved for other in places.values() if other is not one):  # sorted
            for place in places.values():
                place.name = None
        for name in self._names:
            others = [place for n, place in places.items() if n in could_be_before[name] or name in place.kinds and place.name != name]
            if any(one.from_before or _swapped(one, other, now) for one in held[name] for other in others):
                for place in places.values():
                    if name in place.kinds:
                        place.name = None
            for one in held[name]:  # its number is believed once those that look the same have read too, and showed no swap
                if one.counted == now and all(other.counted >= one.replaced[1] for other in others):
                    one.before = None
                    one.its_own = one.its_own or all(other.counted == now for other in others)
        self._unread -= _shown(slots).keys()
        if not self._unread:
            for place in places.values():
                place.from_before = False
        self._name(part, places, slots)
        for item in self._items.values():
            if item.part == part and not any(place.name == item.name for place in places.values()):
                item.part, item.lost = None, True
            self._end_of_none(item, slots)
            if part == WHOLE and self._without(item.name, slots):
                item.none_at, item.lost = self._read_at, False

    def _opened_elsewhere(self, part: object) -> None:
        """The window is open and this part is in sight, or an unknown one: the items of the others can be moved about from now on, unseen."""
        for other, places in self._parts.items():
            for place in places.values() if other != part else ():
                place.settled = False

    def _note(self, places: dict[int, Place], n: int, slot: Mapping[str, Any], now: float) -> None:
        its, number, place = kinds(slot), slot["count"], places.get(n)
        if its is None:
            if place is not None:  # the window is open again, so it can be moved about unseen
                place.settled = False
            return
        if place is None:
            places[n] = Place(its, number, self._read_at, now, now, unseen=(self._since, now))
            return
        if its != place.kinds:
            if not place.settled:
                place.moved = place.changed = (place.seen, now)
            place.kinds, place.name, place.number, place.read_at, place.counted, place.before = its, None, number, self._read_at, now, None
        elif number is not None:
            if number != place.number and not place.settled:
                place.changed = (place.counted, now)
                if place.number is not None:
                    place.replaced = place.changed
                    place.before = place.before or (place.number, place.read_at)
            place.number, place.read_at, place.counted = number, self._read_at, now
        place.seen, place.settled = now, False

    def _name(self, part: object, places: dict[int, Place], slots: Sequence[Mapping[str, Any]]) -> None:
        """What the mouse is on now, or was on when the scroll bar did not read, if nothing has changed since."""
        named = self._under_mouse(slots)
        if self._pointed is not None:
            shown = _shown(slots)
            if not self._fits(self._pointed, shown):
                self._pointed = None
            elif all(n in shown for n in self._pointed.names):
                named = self._pointed.names | named
                self._pointed = None
        for n, name in named.items():
            place = places[n]
            if place.name != name:
                for other in places.values():  # one whose number changed since this one's last read: the two can have changed places
                    if other.name == name and _together(other.replaced, (place.counted, self._taken)):
                        other.name = None
                place.name, place.its_own, place.before = name, place.counted == self._taken and place.number is not None, None
            place.from_before = False
            item = self._items.get(name)
            if item is None:
                continue
            if item.part != part:
                for place in self._parts.get(item.part, {}).values():
                    if place.name == name:
                        place.name = None
            item.part, item.lost, item.none_at = part, False, None

    def _under_mouse(self, slots: Sequence[Mapping[str, Any]]) -> dict[int, str]:
        """The slots that have the name of a quest's item, or of one that looks like it. Only the mouse on it gives such an item its name."""
        return {n: slot["name"] for n, slot in enumerate(slots) if slot["name"] and any(name in alike(slot["name"]) for name in self._names)}

    @staticmethod
    def _fits(pointed: Pointed, shown: Mapping[int, tuple[frozenset[str], int | None]]) -> bool:
        """Whether each slot that reads in both looks shows the same item, and the same number where it can be one that was pointed at."""
        its = frozenset().union(*map(alike, pointed.names.values()))
        for n in pointed.slots.keys() & shown.keys():
            (before, number), (after, later) = pointed.slots[n], shown[n]
            if before != after or its & after and None not in (number, later) and number != later:
                return False
        return True

    @staticmethod
    def _end_of_none(item: Item, slots: Sequence[Mapping[str, Any]]) -> None:
        if any(slot["name"] in (None, item.name) and item.name in (kinds(slot) or EMPTY) for slot in slots):
            item.none_at = None

    @staticmethod
    def _without(name: str, slots: Sequence[Mapping[str, Any]]) -> bool:
        """Whether each slot of the tab reads, and none can be this item. An item whose picture LeafPeek does not know cannot be ruled out."""
        if len(slots) < SLOTS or not items.picture_known(name):
            return False
        return all((its := kinds(slot)) is not None and its != UNKNOWN and (name not in its or slot["name"] not in (None, name)) for slot in slots)

    # What the player says

    def type(self, name: str, count: int) -> None:
        item = self._items[name]
        item.typed, item.lost = Number(count, self.now, typed=True), False

    # What is known

    def number(self, name: str) -> Number | None:
        """The newest of what was read and what was typed."""
        item, places = self._items[name], self._places(name)
        read = None
        if places and all(place.number is not None and place.its_own for place in places):
            counts = [place.before or (place.number, place.read_at) for place in places]
            read = Number(sum(count for count, _ in counts), min(read_at for _, read_at in counts), at_least=self.looks_the_same(name))
        elif item.none_at is not None:
            read = Number(0, item.none_at)
        if item.typed is not None and (read is None or read.read_at <= item.typed.read_at):
            return item.typed
        item.typed = None
        return read

    def pointed_at(self, name: str) -> bool:
        """Whether a place is known to hold it, also while its number does not read."""
        return bool(self._places(name))

    def lost(self, name: str) -> bool:
        return self._items[name].lost

    def looks_the_same(self, name: str) -> bool:
        """Whether another place can be this item too, beside those that are known to be, and was not pointed at."""
        places = self._parts.get(self._items[name].part, {}).values() if self.pointed_at(name) else ()
        return any(name in place.kinds and place.name is None for place in places)

    def _places(self, name: str) -> list[Place]:
        item = self._items[name]
        return [] if item.part is None else [place for place in self._parts[item.part].values() if place.name == name]


def _shown(slots: Sequence[Mapping[str, Any]]) -> dict[int, tuple[frozenset[str], int | None]]:
    return {n: (its, slot["count"]) for n, slot in enumerate(slots) if (its := kinds(slot)) is not None}
