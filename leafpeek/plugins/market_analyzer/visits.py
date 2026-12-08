"""Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and
the sales since the same shop's previous visit (the work item's spec has the rules and where they come from)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

GONE = 2.0  # seconds without the shop window that end a visit
WRITE_EVERY = 10.0  # seconds between rewrites of an open visit


@dataclass(frozen=True)
class Row:
    """What a row of a player's shop shows. Rows that show the same are counted, not told apart."""
    name: str
    id: int | None
    category: str
    price: int  # for a bundle
    per_bundle: int
    count: int  # bundles in stock
    sold: bool

    @property
    def each(self) -> float:
        return self.price / self.per_bundle


@dataclass(frozen=True)
class Sale:
    name: str
    id: int | None
    category: str
    each: float
    items: int


def row_of(row: Mapping[str, Any] | None) -> Row | None:
    """A row of a `player_shop` value, or None when it is unreadable (None) or lacks a field."""
    try:
        if row and row["per_bundle"] > 0 and row["price"] > 0 and row["count"] >= 0:
            return Row(str(row["name"]), row.get("id"), str(row.get("category") or ""), int(row["price"]), int(row["per_bundle"]), int(row["count"]),
                       bool(row.get("sold")))
    except (KeyError, TypeError, ValueError):
        pass
    return None


def rows_of(value: Mapping[str, Any]) -> list[Row]:
    """The readable rows of a `player_shop` value."""
    return [row for raw in value.get("rows") or () if (row := row_of(raw)) is not None]


@dataclass
class Visit:
    seller: str
    title: str
    server: str | None
    channel: int | None
    map: str | None
    started: float  # wall-clock seconds
    seen: float
    rows: Counter = field(default_factory=Counter)  # each kind of row, as many times as most seen in one picture
    number: int | None = None  # its record in the store, once written
    written: float = float("-inf")

    def add(self, rows: Iterable[Row]) -> None:
        for row, times in Counter(rows).items():
            self.rows[row] = max(self.rows[row], times)


class Visits:
    """Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends."""

    def __init__(self) -> None:
        self.open: Visit | None = None

    def see(self, value: Mapping[str, Any] | None, context: Mapping[str, Any], now: float) -> list[tuple[Visit, bool]]:
        """The visits to write now, each with whether it has ended. `value` is `player_shop` when its window is seen."""
        out: list[tuple[Visit, bool]] = []
        seller = value and value.get("seller")
        if seller:
            server = context.get("server")
            if self.open is not None and (self.open.seller != seller or self.open.server != server):  # another shop at once
                out.append((self.open, True))
                self.open = None
            if self.open is None:
                self.open = Visit(seller, value.get("title") or "", server, context.get("channel"), context.get("map"), now, now)
            visit = self.open
            visit.add(rows_of(value))
            visit.seen, visit.title = now, value.get("title") or visit.title
            visit.channel, visit.map = context.get("channel") or visit.channel, context.get("map") or visit.map
            if now - visit.written >= WRITE_EVERY:
                visit.written = now
                out.append((visit, False))
        elif self.open is not None and now - self.open.seen >= GONE:
            out.append((self.open, True))
            self.open = None
        return out


def _stock(rows: Counter, name: str, each: float) -> int:
    return sum(r.count * r.per_bundle * n for r, n in rows.items() if not r.sold and r.name == name and r.each == each)


def _stacks(rows: Counter, name: str, each: float) -> int:
    """The rows seen of an item at a price, sold ones too: a stack that sold out is still seen."""
    return sum(n for r, n in rows.items() if r.name == name and r.each == each)


def compare(previous: Counter | None, now: Counter) -> tuple[list[Sale], dict[tuple[str, float], float]]:
    """The sales since the shop's previous finished visit, and the old price each of an item whose price changed.

    A sale is a row shown sold that was not shown sold before, or a drop in an item's stock at a price that is still
    there (meso.watch's rule); the larger of the two, since a stack seen selling out is both. A drop is only counted
    when at least as many of the item's rows at that price were seen as before (sold ones included), since a visit that did not scroll to
    a stack would otherwise count it as sold. An item at a new price is not compared, so a drop hidden by a price change
    is missed."""
    previous = previous or Counter()
    sales, was = [], {}
    for name, each in sorted({(r.name, r.each) for r in now}):
        kinds = [r for r in now if r.name == name and r.each == each]
        newly_sold = sum(max(0, now[r] - previous[r]) * max(r.count, 1) * r.per_bundle for r in kinds if r.sold)
        before = {r.each for r in previous if r.name == name}
        items = newly_sold
        if each in before and _stacks(now, name, each) >= _stacks(previous, name, each):
            items = max(items, _stock(previous, name, each) - _stock(now, name, each))
        elif before and not any(r.name == name and r.each in before for r in now):
            was[(name, each)] = min(before)
        if items > 0:
            sales.append(Sale(name, kinds[0].id, kinds[0].category, each, items))
    return sales, was
