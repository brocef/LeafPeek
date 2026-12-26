"""Every map of the game (docs/game-data.md), from `maps.json`, which `leafpeek tables update` makes."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from leafpeek.tables import OSMS_PAGE, check_generation, straight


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


def osms_url(map_id: int) -> str | None:
    """The map's page on OSMS Data Explorer's site, or None for an ID that the table lacks."""
    return OSMS_PAGE.format("maps", f"{map_id:09d}") if by_id(map_id) else None
