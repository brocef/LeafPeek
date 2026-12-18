"""Every map of the game (docs/game-data.md), from `maps.json`, which `leafpeek tables update` makes."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from leafpeek.tables import check_generation, straight

MEOWDB_MAPS = "https://meowdb.com/msclassic/maps/{:09d}"  # meowdb numbers its map pages by the game's map ID


@dataclass(frozen=True)
class Map:
    id: int
    name: str
    street: str  # the minimap shows the street above the name
    region: str  # OSMS's grouping: "Victoria Island", "Maple Island", "Other", "Event" or "Dev"
    town: bool


@cache
def table() -> tuple[Map, ...]:
    check_generation()
    return tuple(Map(**record) for record in json.loads(Path(__file__).with_name("maps.json").read_text(encoding="utf-8"))["maps"])


@cache
def _by_id() -> dict[int, Map]:
    return {m.id: m for m in table()}


@cache
def _by_title() -> dict[tuple[str, str], tuple[Map, ...]]:
    found: dict[tuple[str, str], tuple[Map, ...]] = {}
    for m in table():
        title = straight(m.street), straight(m.name)
        found[title] = (*found.get(title, ()), m)
    return found


def by_id(map_id: int) -> Map | None:
    return _by_id().get(map_id)


def titled(street: str, name: str) -> tuple[Map, ...]:
    """Every map with this street and name, as the minimap shows them. Some titles are shared, such as Hidden Street's.
    A curly apostrophe and a straight one count as the same (`leafpeek.tables.straight`)."""
    return _by_title().get((straight(street), straight(name)), ())


def meowdb_url(map_id: int) -> str:
    """The map's page on meowdb.com. Not every map has one."""
    return MEOWDB_MAPS.format(map_id)
