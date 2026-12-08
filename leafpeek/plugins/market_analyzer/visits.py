"""Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and
the sales since the same shop's previous visit (the work item's spec has the rules and where they come from)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

GONE = 2.0  # seconds without the shop window that end a visit
WRITE_EVERY = 10.0  # seconds between rewrites of an open visit
JOIN = 60.0  # seconds within which the same shop seen again continues its visit
LONGEST = 300.0  # but not a visit that began this long ago, so looking in again and again does not make one endless visit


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


def own(seller: str | None, player: str | None) -> bool | None:
    """Whether a shop is the player's own: its seller is the character's name. `player` is the name as the status bar offers
    it (`character_name_folded`), with every capital I written as a lowercase l, since the two letters have the same pixels;
    the seller is written the same way to compare them. None when either name is not known."""
    return None if not seller or not player else seller.replace("I", "l") == player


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
    player: str | None = None  # the character's name, as last known during the visit, with I and l as one letter

    @property
    def own(self) -> bool | None:
        """Whether it is the player's own shop, worked out each time the visit is written, since the character's name may be
        read only after the visit began."""
        return own(self.seller, self.player)

    def add(self, rows: Iterable[Row]) -> None:
        for row, times in Counter(rows).items():
            self.rows[row] = max(self.rows[row], times)


class Visits:
    """Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends.

    A shop seen again within `JOIN` seconds of the end of its visit continues that visit, so a visit split in two (its
    window hidden for a moment, or another shop looked at in between) is not compared with its own first half; but only
    while the visit began less than `LONGEST` seconds ago, or a shop looked into every minute would never be compared."""

    def __init__(self) -> None:
        self.open: Visit | None = None
        self.ended: dict[tuple[str, str | None], Visit] = {}  # each shop's last ended visit, by seller and server

    def _end(self, out: list[tuple[Visit, bool]]) -> None:
        out.append((self.open, True))
        self.ended[(self.open.seller, self.open.server)] = self.open
        self.open = None

    def see(self, value: Mapping[str, Any] | None, context: Mapping[str, Any], now: float) -> list[tuple[Visit, bool]]:
        """The visits to write now, each with whether it has ended. `value` is `player_shop` when its window is seen; `context`
        has the `server`, `channel`, `map` and `character` (the character's name) where they are known."""
        out: list[tuple[Visit, bool]] = []
        seller = value and value.get("seller")
        if seller:
            server = context.get("server")
            if self.open is not None and (self.open.seller != seller or self.open.server != server):  # another shop at once
                self._end(out)
            if self.open is None:
                self.ended = {shop: v for shop, v in self.ended.items() if now - v.seen < JOIN and now - v.started < LONGEST}
                self.open = self.ended.pop((seller, server), None)
                if self.open is not None:
                    self.open.written = float("-inf")  # written again at once, as open
                else:
                    self.open = Visit(seller, value.get("title") or "", server, context.get("channel"), context.get("map"), now, now)
            visit = self.open
            visit.add(rows_of(value))
            visit.seen, visit.title = now, value.get("title") or visit.title
            visit.channel, visit.map = context.get("channel") or visit.channel, context.get("map") or visit.map
            visit.player = context.get("character") or visit.player
            if now - visit.written >= WRITE_EVERY:
                visit.written = now
                out.append((visit, False))
        elif self.open is not None and now - self.open.seen >= GONE:
            self._end(out)
        return out


def _stock(rows: Counter, name: str, each: float) -> int:
    return sum(r.count * r.per_bundle * n for r, n in rows.items() if not r.sold and r.name == name and r.each == each)


def _stacks(rows: Counter, name: str, each: float, sold: bool | None = None) -> int:
    """The rows seen of an item at a price, sold ones too: a stack that sold out is still seen. With `sold`, only the
    rows shown sold (True) or only those for sale (False)."""
    return sum(n for r, n in rows.items() if r.name == name and r.each == each and sold in (None, r.sold))


def _newly_sold(previous: Counter, now: Counter, name: str, each: float) -> int:
    """The items of the rows of an item at a price that were seen for sale before and are seen sold now.

    A row shown sold now matches one seen for sale before only while there are rows seen for sale before that are not
    seen for sale now; a sold row the previous visit never saw for sale (it did not scroll to it, or saw it sold
    already) is no sale. Of the rows newly shown sold, the ones with the fewest items are counted, so as not to count
    more than was sold."""
    rows = min(_stacks(now, name, each, True) - _stacks(previous, name, each, True),
               _stacks(previous, name, each, False) - _stacks(now, name, each, False))
    if rows <= 0:
        return 0
    items = sorted(max(r.count, 1) * r.per_bundle for r, n in now.items()
                   if r.sold and r.name == name and r.each == each for _ in range(max(0, n - previous[r])))
    return sum(items[:rows])


def compare(previous: Counter | None, now: Counter) -> tuple[list[Sale], dict[tuple[str, float], float]]:
    """The sales since the shop's previous finished visit, and the old price each of an item whose price changed.

    A sale is a row seen for sale before and shown sold now, or a drop in an item's stock at a price that is still
    there (meso.watch's rule); the larger of the two, since a stack seen selling out is both. Both are counted only
    when at least as many of the item's rows at that price were seen as before (sold ones included): rows are known by
    what they show, not where they are in the list, so this is the belief that the two visits saw the same rows. A
    visit that did not scroll to a stack would otherwise count it as sold. The belief is wrong when each visit missed a
    different row of the item at that price and they saw as many: then a sale can still be counted that did not happen.
    An item at a new price is not compared, so a drop hidden by a price change is missed."""
    previous = previous or Counter()
    sales, was = [], {}
    for name, each in sorted({(r.name, r.each) for r in now}):
        kinds = [r for r in now if r.name == name and r.each == each]
        before = {r.each for r in previous if r.name == name}
        items = 0
        if each in before and _stacks(now, name, each) >= _stacks(previous, name, each):
            items = max(_newly_sold(previous, now, name, each), _stock(previous, name, each) - _stock(now, name, each))
        elif before and not any(r.name == name and r.each in before for r in now):
            was[(name, each)] = min(before)
        if items > 0:
            sales.append(Sale(name, kinds[0].id, kinds[0].category, each, items))
    return sales, was
