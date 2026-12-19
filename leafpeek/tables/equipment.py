"""Every piece of equipment's standard stats and slot count, and every equipment scroll's effect, from `equipment.json`, which
`leafpeek tables update` makes from OSMS Data Explorer's items.json with the item table (docs/game-data.md). Nothing is looked
up while running. Stats are named as the game's item descriptions name them ("Weapon Def.", "Critical Rate").

A scroll's kind is the first three digits of the IDs of the equipment it is for (`kind_of`): 105 for overalls."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from leafpeek.tables import check_generation, items


@dataclass(frozen=True)
class Equipment:
    id: int
    name: str
    gender: str | None  # "F" or "M" when only women or only men can wear it
    slots: int | None  # how many scrolls a clean one takes; None when OSMS does not say
    stats: Mapping[str, int]  # the standard stats, none of them 0

    @property
    def kind(self) -> int:
        return kind_of(self.id)

    def same_build(self, other: Equipment) -> bool:
        """Whether two records give the same answer to a price check: the same standard stats, slots and kind."""
        return (dict(self.stats), self.slots, self.kind) == (dict(other.stats), other.slots, other.kind)


@dataclass(frozen=True)
class Scroll:
    name: str
    kind: int
    tier: str | None
    success: float  # the chance it works, 0 to 1
    destroy: float  # the chance a failure destroys the item, 0 to 1
    adds: Mapping[str, int]  # what it adds when it works


# The type a description shows, as the first three digits of the equipment's IDs (the descriptions reader's `TYPES`)
TYPE_KINDS = {"Hat": 100, "Earrings": 103, "Top": 104, "Outfit": 105, "Bottom": 106, "Shoes": 107, "Gloves": 108, "Shield": 109,
              "Cape": 110, "One-handed Sword": 130, "One-handed Axe": 131, "One-handed Blunt Weapon": 132, "Dagger": 133, "Wand": 137,
              "Staff": 138, "Two-handed Sword": 140, "Two-handed Axe": 141, "Two-handed Blunt Weapon": 142, "Spear": 143,
              "Polearm": 144, "Bow": 145, "Crossbow": 146, "Claw": 147}


def kind_of(item_id: int) -> int:
    return item_id // 10000


def kind_of_type(type: str | None) -> int | None:
    return TYPE_KINDS.get(type or "")


@dataclass(frozen=True)
class _Table:
    by_name: dict[str, tuple[Equipment, ...]]
    by_id: dict[int, Equipment]
    scrolls: dict[int, tuple[Scroll, ...]]
    stat_names: frozenset[str]
    effects: dict[int, tuple]  # each scroll ID's kind, chances and what it adds


@cache
def _table() -> _Table:
    check_generation()
    doc = json.loads(Path(__file__).with_name("equipment.json").read_text(encoding="utf-8"))
    by_name: dict[str, tuple[Equipment, ...]] = {}
    for r in doc["equipment"]:
        found = Equipment(r["id"], r["name"], r["gender"], r["slots"], MappingProxyType(dict(r["stats"])))
        by_name[found.name] = (*by_name.get(found.name, ()), found)
    scrolls: dict[int, dict[str, Scroll]] = {}
    for r in doc["scrolls"]:  # two scrolls of one name have the same effect (the update checks it): one for prices
        scrolls.setdefault(r["kind"], {}).setdefault(r["name"], Scroll(r["name"], r["kind"], r["tier"], r["success"], r["destroy"],
                                                                     MappingProxyType(dict(r["adds"]))))
    names = {name for e in doc["equipment"] for name in e["stats"]} | {name for s in doc["scrolls"] for name in s["adds"]}
    return _Table(by_name, {e.id: e for found in by_name.values() for e in found}, {k: tuple(v.values()) for k, v in scrolls.items()}, frozenset(names),
                  {r["id"]: (r["kind"], r["success"], r["destroy"], frozenset(r["adds"].items())) for r in doc["scrolls"]})


def of(name: str, gender: str | None = None, kind: int | None = None) -> tuple[Equipment, ...]:
    """Every piece of equipment with this name, narrowed by gender and kind when they are given. Several can be left; the
    caller decides what that means."""
    return tuple(e for e in _table().by_name.get(name, ()) if (gender is None or e.gender == gender) and (kind is None or e.kind == kind))


def every() -> tuple[Equipment, ...]:
    return tuple(_table().by_id.values())


def by_id(item_id: int) -> Equipment | None:
    return _table().by_id.get(item_id)


def named(text: str) -> str | None:
    """The table's name for this text in any case, or None."""
    wanted = text.strip().casefold()
    return next((name for name in _table().by_name if name.casefold() == wanted), None)


def scrolls_for(kind: int) -> tuple[Scroll, ...]:
    """The equipment scrolls for this kind, one per name."""
    return _table().scrolls.get(kind, ())


ONE_ITEM, DIFFERENT, NOT_KNOWN = "one item", "different items", "not known"


def shared(name: str) -> str | None:
    """What the tables show of a name that several of the game's IDs have (`items.several`), or None when only one has it:

    - ONE_ITEM: every ID is an equipment scroll, all with the same effect, so a player cannot tell them apart; or OSMS's records of
      the IDs agree in every field (the two Red Potions; `items.Item.one_item`);
    - DIFFERENT: the IDs are in two categories or sub-categories (Leaf is an Etc item and a hat), or are scrolls that differ, or
      only some of them are equipment scrolls;
    - NOT_KNOWN: the IDs' records differ in something that does not show two items (one of the two Lemons is limited in time). Pieces
      of equipment are not compared here."""
    if not items.several(name):
        return None
    found = items.all_named(name)
    effects = {_table().effects.get(i) for item in found for i in item.ids}
    if effects != {None}:
        return ONE_ITEM if len(effects) == 1 else DIFFERENT
    if len(found) > 1 or len(found[0].sub_categories) > 1:
        return DIFFERENT
    return ONE_ITEM if found[0].one_item else NOT_KNOWN


def stat_names() -> frozenset[str]:
    """Every stat name the table uses, in equipment or scrolls."""
    return _table().stat_names
