"""Which item's icon stands for an item that a plugin names (docs/game-data.md, "The items' icons"). Only IDs are here: the icons
themselves are fetched when first shown (leafpeek/host/item_icons.py).

A name that several IDs have is safe only when they all have the same picture. `shared-icons.json`, which `leafpeek tables icons`
writes, lists those names. The pictures that recognise items in the inventory are others (`leafpeek.tables.items`, docs/items.md), but two
items with the same icon look the same there too: `name_in_tab` says when a name from a picture counts."""

from __future__ import annotations

import json
import logging
from functools import cache
from pathlib import Path

from leafpeek.tables import items, straight

log = logging.getLogger("leafpeek")

FILE = Path(__file__).with_name("shared-icons.json")


@cache
def _shared() -> dict[str, frozenset[int]]:
    """The IDs of each name whose IDs all have one picture. Without the file, or with one that cannot be read, such names show
    without an icon."""
    try:
        return {straight(name): frozenset(ids) for name, ids in json.loads(FILE.read_text(encoding="utf-8"))["names"].items()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        log.warning("%s cannot be used, so names that several items share show without an icon: %s", FILE.name, error)
        return {}


def find(item: int | str) -> int | None:
    """The ID whose icon shows an item, given by its ID or its exact name, or None unless the picture is certain. For a name that
    several IDs have it is the lowest, and only when the list has every one of them: an ID added to the game since the list was made
    may have another picture."""
    if isinstance(item, int):
        return item if items.by_id(item) is not None else None
    ids = {i for found in items.all_named(item) for i in found.ids}
    if len(ids) > 1 and not ids <= _shared().get(straight(item), frozenset()):
        return None
    return min(ids, default=None)


@cache
def _groups() -> dict[int, frozenset[int]]:
    """For each item whose icon items of different names have, the IDs of all that have it. Without the file, or with one that cannot be read,
    no picture is known to be shared."""
    try:
        groups = [frozenset(ids) for ids in json.loads(FILE.read_text(encoding="utf-8"))["pictures"]]
        if not all(isinstance(i, int) for group in groups for i in group):
            raise ValueError("an ID is not a number")
        return {i: group for group in groups for i in group}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        log.warning("%s cannot be used, so an item can be called by the name of another one with the same picture: %s", FILE.name, error)
        return {}


def _others(name: str) -> dict[int, frozenset[int]]:
    """For each ID of this name whose picture items of other names have, the IDs of those."""
    ids = {i for found in items.all_named(name) for i in found.ids}
    return {i: _groups()[i] - ids for i in ids if i in _groups()}


def same_picture(name: str, other: str) -> bool:
    """Whether items of these two different names are known to have the same picture."""
    ids = {i for found in items.all_named(other) for i in found.ids}
    return any(ids & others for others in _others(name).values())


def name_in_tab(name: str, tab: str | None) -> str | None:
    """The name of an item that was recognised by its picture, or None when another item that goes in this tab of the inventory has the same
    picture. `tab`: as in `items.in_tab`; any item can be in the cash tab, and where the tab is not known."""
    return None if any(_goes_in(item, tab) for others in _others(name).values() for item in filter(None, map(items.by_id, others))) else name


def _goes_in(item: items.Item, tab: str | None) -> bool:
    """Whether this tab of the inventory can hold this item. Any can be in the cash tab, and where the tab is not known."""
    if tab in ("equip", "deco") and item.cash != (tab == "deco"):  # the Cash Shop's equipment is in the decoration tab, all other in the equip tab
        return False
    among = items.in_tab(tab)
    return among is None or item.category in among


@cache
def could_be(name: str, tab: str | None) -> tuple[str, ...]:
    """The names, sorted, that an item recognised by its picture as this one can have in this tab, when the picture does not say which
    (`name_in_tab` gives None); empty when it does."""
    if name_in_tab(name, tab) is not None:
        return ()
    ids = {i for found in items.all_named(name) for i in found.ids}
    alike = ids.union(*_others(name).values())
    return tuple(sorted({item.name for item in filter(None, map(items.by_id, alike)) if _goes_in(item, tab)}))
