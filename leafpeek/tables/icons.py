"""Which item's icon stands for an item that a plugin names (docs/game-data.md, "The items' icons"). Only IDs are here: the icons
themselves are fetched when first shown (leafpeek/host/item_icons.py).

A name that several IDs have is safe only when they all have the same picture. `shared-icons.json`, which `leafpeek tables icons`
writes, lists those names. The pictures that recognise items in the inventory are others (`leafpeek.tables.items`, docs/items.md)."""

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
