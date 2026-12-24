"""What the store keeps in memory of all visits, so that a new one makes nobody read the others again: for each item's name its ID, its category, when it was
last seen and how often, and how many visits there are. The store reads it once, and changes it with every visit it writes. Work item:
2026-12-23-market-analyzer-the-overlay-waits-while-the-web-page-is-built-longer-with-every-record.

A visit is written again and again while its shop is open, and once more when the shop is seen again soon after. A lowest, a highest and a last sight cannot
take a visit back, so only the older visits are summed up. The newest ones stand by themselves, each to be replaced."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

APART = 100  # visits that stand by themselves: more than anybody opens in the few minutes in which a visit can go on


def _order(value: Any) -> tuple[bool, Any]:
    """How SQLite orders what a column can hold: numbers before texts, which Python does not compare."""
    return isinstance(value, str), value


@dataclass(frozen=True, slots=True)
class Name:
    low: int | None  # the lowest and the highest ID its records give: two different ones say that several items have the name
    high: int | None
    category: str  # "" when not known
    seen: float  # when it was last seen
    records: int  # its listings: alike rows of a visit are one
    rows: int

    @property
    def id(self) -> int | None:
        return self.low if self.low == self.high else None

    def __add__(self, other: Name) -> Name:
        if self.low is None or other.low is None:
            low, high = (other.low, other.high) if self.low is None else (self.low, self.high)
        else:
            low, high = min(self.low, other.low, key=_order), max(self.high, other.high, key=_order)
        return Name(low, high, max(self.category, other.category, key=_order), max(self.seen, other.seen), self.records + other.records, self.rows + other.rows)


def summed(names: Iterable[tuple[str, Name]], into: Mapping[str, Name] | None = None) -> dict[str, Name]:
    found = dict(into or {})
    for name, one in names:
        found[name] = found[name] + one if name in found else one
    return found


@dataclass
class Names:
    older: dict[str, Name]  # of all visits before `newest`
    newest: dict[int, dict[str, Name]]  # by the visit's number, the first one first
    visits: int
    records: int = field(init=False)
    rows: int = field(init=False)

    def __post_init__(self) -> None:
        self._count()

    def write(self, visit: int, names: Mapping[str, Name]) -> bool:
        """Takes in a visit as it was just stored. False when that cannot be done, since it is summed up with others: then all have to be read again."""
        if visit not in self.newest:
            if self.newest and visit < max(self.newest):
                return False
            self.visits += 1
        self.newest[visit] = dict(names)
        while len(self.newest) > APART:
            first = min(self.newest)
            self.older = summed(self.newest.pop(first).items(), self.older)
        self._count()
        return True

    def every(self) -> dict[str, Name]:
        return summed((pair for names in self.newest.values() for pair in names.items()), self.older)

    def _count(self) -> None:
        every = [one for names in (self.older, *self.newest.values()) for one in names.values()]
        self.records, self.rows = sum(one.records for one in every), sum(one.rows for one in every)
