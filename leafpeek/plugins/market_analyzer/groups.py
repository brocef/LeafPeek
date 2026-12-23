"""Price groups of equipment: which pieces of one name are alike enough that the price of one says something of the other's. A group is the item, the total of each
of its primary stats, and the enhancements left; however a piece came to its totals, it is in the same one. Only a piece whose stats were read under the mouse has a
group (`checks.Check`), and nothing of it is stored: a changed list regroups everything already read.

This module knows nothing of shops, prices or the database. Work item
2026-12-19-market-analyzer-record-the-price-of-a-piece-of-equipment-only-after-its-stats-and-upgrade-slots-were-read."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from functools import cache

from leafpeek.plugins.market_analyzer.checks import Check
from leafpeek.tables import equipment

ALL_ARMOR = ("STR", "DEX", "INT", "LUK", "Critical Rate", "Critical Damage")
# The primary stats by the Type a description shows: the owner's list, as they gave it on 2026-12-22. The enhancements left are primary for every kind, and
# every other stat is secondary: it is kept with the check, and changes no price. Each kind has a line, so that a stat can be added to one of them alone
PRIMARY: dict[str, tuple[str, ...]] = {
    "Hat": (*ALL_ARMOR, "Accuracy"),
    "Earrings": ALL_ARMOR,
    "Top": ALL_ARMOR,
    "Outfit": ALL_ARMOR,
    "Bottom": ALL_ARMOR,
    "Shoes": (*ALL_ARMOR, "Speed", "Jump"),
    "Gloves": ALL_ARMOR,
    "Shield": (*ALL_ARMOR, "Weapon Def.", "Accuracy"),
    "Cape": ALL_ARMOR,
    "One-handed Sword": ("Weapon Attack",),
    "One-handed Axe": ("Weapon Attack",),
    "One-handed Blunt Weapon": ("Weapon Attack",),
    "Dagger": ("Weapon Attack",),
    "Wand": ("Magic Attack",),
    "Staff": ("Magic Attack",),
    "Two-handed Sword": ("Weapon Attack",),
    "Two-handed Axe": ("Weapon Attack",),
    "Two-handed Blunt Weapon": ("Weapon Attack",),
    "Spear": ("Weapon Attack",),
    "Polearm": ("Weapon Attack",),
    "Bow": ("Weapon Attack",),
    "Crossbow": ("Weapon Attack",),
    "Claw": ("Weapon Attack",),
}
ITEMS: dict[str, tuple[str, ...]] = {}  # by an item's name, in place of its kind's line. None needs one today
TYPES = {kind: name for name, kind in equipment.TYPE_KINDS.items()}
CLEAN_AVERAGE = "clean, average"
# A stat beside a row on the game, where there is little room. The other names are short already
IN_SHORT = {"Critical Rate": "crit", "Critical Damage": "crit dmg", "Weapon Def.": "def", "Accuracy": "acc", "Speed": "speed", "Jump": "jump"}
ATTACKS = {"Weapon Attack": "attack", "Magic Attack": "magic"}  # said after their number, as players say it: "71 attack"
# Description lines that the equipment table leaves out on purpose (`NOT_STATS` in leafpeek/tools/tables.py), as the game
# names them: a bow's "Knockback Chance: 20%". No scroll changes them, so `misfit` and `verdict.judge` skip them when nothing was added; with
# something added they still don't match. "Attack Speed" never reaches these (the descriptions reader keeps it apart).
LEFT_OUT = frozenset({"Knockback Chance"})


def variation(standard: int) -> int:
    """How far a clean item's stat can differ from its standard, by the assumed drop rule."""
    return min(math.ceil(standard / 10), 5) if standard > 0 else 0


def misfit(record: equipment.Equipment, stats: Iterable[tuple[str, int, int]], left: int) -> str | None:
    """Why a description's numbers, its stats as (name, total, added) and its remaining slots, cannot be this piece of equipment's; None
    when they can (the equipment hover item's spec, section 2, rule 5). Each stat less what was added is the standard one, and a
    standard stat may be missing only when a clean one's can have fallen to 0, as `variation` assumes."""
    shown = {stat: total - added for stat, total, added in stats if not (stat in LEFT_OUT and added == 0)}
    for stat, standard in shown.items():
        if standard != record.stats.get(stat, 0):
            return f"{stat} is not the item's"
    for stat, standard in record.stats.items():
        if stat not in shown and variation(standard) < standard:
            return f"{stat} is missing"
    return "more slots than the item has" if record.slots is not None and left > record.slots else None


@dataclass(frozen=True)
class Group:
    name: str
    kind: int  # the first three digits of the item's ID: Blue Moon is a top and an earring
    totals: tuple[tuple[str, int], ...]  # each primary stat and its total, in the list's order; 0 where the piece does not have it
    left: int  # the enhancements left


def _one(pieces: Iterable[equipment.Equipment]) -> equipment.Equipment | None:
    """The one piece that all of these are, or None when there is none or they differ in what a price depends on."""
    first, *others = [*pieces] or [None]
    return first if first is not None and all(first.same_build(other) for other in others) else None


def record(name: str, check: Check) -> equipment.Equipment | None:
    """The piece of equipment that a check was read of, by its gender, Type and numbers. None when they fit none, or two that differ."""
    return _one(piece for piece in equipment.of(name, check.gender, equipment.kind_of_type(check.type)) if misfit(piece, check.stats, check.slots) is None)


def _group(piece: equipment.Equipment, totals: Callable[[str], int], left: int) -> Group | None:
    """None for a kind without a line, or all its pieces would be alike."""
    primary = ITEMS.get(piece.name) or PRIMARY.get(TYPES.get(piece.kind, ""))
    return None if primary is None else Group(piece.name, piece.kind, tuple((stat, totals(stat)) for stat in primary), left)


def group_of(name: str, check: Check) -> Group | None:
    """The group of a piece that was read. A stat that its description does not show is 0: the reader gives numbers only when every line was read."""
    piece, shown = record(name, check), {stat: total for stat, total, _ in check.stats}
    return None if piece is None else _group(piece, lambda stat: shown.get(stat, 0), check.slots)


@cache
def _standard(name: str, kind: int | None) -> equipment.Equipment | None:
    return _one(equipment.of(name, kind=kind))


def average(name: str, kind: int | None = None) -> Group | None:
    """The group of an item's clean, average piece: every primary stat is the standard one and every enhancement is left. None when nobody knows how many a clean
    one has, and for a name of pieces that differ, unless `kind` says which."""
    piece = _standard(name, kind)
    return None if piece is None or piece.slots is None else _group(piece, lambda stat: piece.stats.get(stat, 0), piece.slots)


def is_average(group: Group) -> bool:
    return group == average(group.name, group.kind)


def _shown(group: Group) -> list[tuple[str, int, bool]]:
    """The primary stats that a piece of this group has, or that a standard one has, with whether the total is another than that one's."""
    piece = _standard(group.name, group.kind)
    standard = piece.stats if piece is not None else {}
    return [(stat, total, total != standard.get(stat, 0)) for stat, total in group.totals if total or standard.get(stat, 0)]


def _words(stats: Iterable[tuple[str, int, bool]], left: int) -> str:
    return ", ".join([*(f"{total} {ATTACKS[stat]}" if stat in ATTACKS else f"{IN_SHORT.get(stat, stat)} {total}" for stat, total, _ in stats), f"{left} left"])


def named(group: Group) -> str:
    """What a group is called beside a row: "clean, average", or its primary totals and what is left, as the owner says it: "71 attack, 0 left". One without any
    primary total, as a standard one of its item has none, is "average, 0 left": "0 left" alone would read as the shop's stock."""
    shown = _shown(group)
    return CLEAN_AVERAGE if is_average(group) else _words(shown, group.left) if shown else f"average, {group.left} left"


def short(group: Group) -> str:
    """The same where there is less room, with only the totals that are not the standard ones, if there are any. So no two groups of an item have the same words."""
    others = [one for one in _shown(group) if one[2]]
    return _words(others, group.left) if others else named(group)


def full(group: Group) -> str:
    """Every primary total in full words, for the web page: "DEX 5, Accuracy 5, 7 enhancements left"."""
    return ", ".join([*(f"{stat} {total}" for stat, total, _ in _shown(group)), f"{group.left} enhancement{'s' * (group.left != 1)} left"])


def order(group: Group) -> tuple:
    """Sorts an item's groups: the clean, average one, then those with the most enhancements left, then by each total. So neighbours stand beside each other."""
    return not is_average(group), -group.left, group.kind, tuple(total for _, total in group.totals)
