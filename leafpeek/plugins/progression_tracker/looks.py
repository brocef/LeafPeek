"""Gives what the game's pictures show of the inventory to the counting rule (`bag.py`), each picture once."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

from leafpeek.plugin import State
from leafpeek.plugins.progression_tracker.bag import EMPTY, END, SLOTS, TOP, UNNAMED, WHOLE, Bag, Place, Thing

SHOPS = ("shop", "player_shop")  # the areas of an NPC's shop and a player's, as in `state.areas`
# Seconds after a shop was last seen in which it still counts as open. While the mouse covers the coin by which a shop is found, it
# looks closed, and what is sold or bought then would count as used or gained.
STILL_OPEN = 5.0
ALONE = 2.0  # seconds after which a single thing that nobody can tell is covered or not is taken to be in plain view

NOTHING, PART, NOT_ITS_END, ALL = "nothing", "part", "not its end", "all"  # what was seen of a tab


class Looks:
    def __init__(self, bags: Mapping[str, Bag]) -> None:
        self._bags = bags  # by the tab's name in the inventory's value
        self._taken: float | None = None  # when the last picture that was given on was looked at
        self._shop_seen = -math.inf
        self._unsure: tuple[object, float] | None = None  # the tab, part and place of a single thing that may be covered, and since when

    def shop_open(self, now: float) -> bool:
        return now - self._shop_seen <= STILL_OPEN

    def see(self, state: State, counts: bool = True) -> None:
        """Called before each drawing. `counts`: whether the session runs; while it does not, only a shop is noticed."""
        if any(shop in state.areas for shop in SHOPS):
            self._shop_seen = state.time
        if not counts:
            return
        inventory = state.values.get("inventory")
        if self.shop_open(state.time):
            for bag in self._bags.values():
                bag.forget()
            return
        if inventory is None or not inventory.visible:
            self._close()
            return
        looked = state.looked_at("inventory")
        if "inventory_part" not in state.values or self._taken is not None and looked <= self._taken:
            return
        self._taken = looked
        tab = inventory.value["tab"]
        if tab is None:  # the game is changing it, or it is covered
            return
        self._close(but=tab)
        if tab in self._bags:
            part = state.values["inventory_part"]
            here = part.value if part.visible and part.read_at >= inventory.read_at else None
            self._bags[tab].look(looked, here, self._places(tab, here, inventory.value["slots"], looked))

    def ends(self, tab: str, since: float = -math.inf) -> set[float | str]:
        """Which of the tab's ends were seen since comparing began: WHOLE, TOP and END, those that were."""
        return {part for part, at in self._bags[tab].looked().items() if at > since and part in (WHOLE, TOP, END)}

    def from_the_start(self, tab: str) -> bool:
        """Whether the whole tab was seen soon after Start and before any message, and comparing did not begin anew since."""
        return self._bags[tab].from_the_start()

    def seen(self, tab: str, since: float = -math.inf) -> str:
        """What was seen of a tab since comparing began: NOTHING, PART, NOT_ITS_END or ALL. `since`: only what was seen after this time."""
        parts = {part for part, at in self._bags[tab].looked().items() if at > since}
        if WHOLE in parts or {TOP, END} <= parts:
            return ALL
        return NOT_ITS_END if TOP in parts else PART if parts else NOTHING

    def _close(self, but: str | None = None) -> None:
        for tab, bag in self._bags.items():
            if tab != but:
                bag.closed()

    def _places(self, tab: str, part: object, slots: Sequence[Mapping[str, Any]], now: float) -> list[Place | None]:
        places = [_place(tab, slot) for slot in slots]
        unsure = [i for i, slot in enumerate(slots) if places[i] is None and not slot["name"] and slot["covered"] is None]
        # Some items reach over their slot's frame, and look like one that something covers. It would keep the tab from ever being whole.
        if len(unsure) != 1 or places.count(None) != 1:
            self._unsure = None
        elif self._unsure is None or self._unsure[0] != (tab, part, unsure[0]):
            self._unsure = (tab, part, unsure[0]), now
        elif now - self._unsure[1] >= ALONE:
            places[unsure[0]] = UNNAMED
        return places if len(places) == SLOTS else [None] * SLOTS


def _place(tab: str, slot: Mapping[str, Any]) -> Place | None:
    if slot["empty"]:
        return EMPTY
    if slot["name"]:
        count = 1 if tab == "equip" else slot["count"]  # a piece has no number; elsewhere one that is not read is covered
        return None if count is None else Thing(slot["name"], count)
    return UNNAMED if slot["covered"] is False else None
