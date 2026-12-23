"""Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need
one and how long one holds; `hovers` says which row a hover belongs to. Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from leafpeek.tables import equipment

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.visits import Row

Kind = tuple[str, int, int]  # an item, its price and its bundle: rows alike in these are not told apart
Spot = tuple[Any, ...]  # a place of the list: `hovers.Places.spot`


def needs_hover(name: str) -> bool:
    """Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of
    slots in the table counts as scrollable (the owner, 2026-12-20)."""
    return any(piece.slots != 0 for piece in equipment.of(name))


def kind(row: Row) -> Kind:
    return row.name, row.price, row.per_bundle


@dataclass(frozen=True)
class Check:
    """What was read of a piece, and when. `ended` is when it stopped to hold; `sold` says that the piece was sold, then or since."""
    name: str
    id: int | None
    price: int
    per_bundle: int
    stats: tuple[tuple[str, int, int], ...]
    slots: int
    improved: int | None
    gender: str | None
    type: str | None
    read: float
    sold: bool = False
    ended: float | None = None

    @property
    def key(self) -> tuple[Kind, bool]:
        return (self.name, self.price, self.per_bundle), self.sold

    def shows(self) -> tuple:
        return self.stats, self.slots, self.improved, self.gender


@dataclass
class _Held:
    check: Check
    spot: Spot | None  # where in the list it was hovered; None when it is not known


class Checks:
    """The checks of one visit. Rows alike in item, price and bundle are counted, not told apart, as in the visit's listings; apart from that
    only the place where each check was hovered is kept."""

    def __init__(self) -> None:
        self._held: list[_Held] = []
        self._tried: set[tuple[Kind, bool]] = set()  # hovered, and the numbers did not read or fit
        self._alike: Counter = Counter()  # the most rows of a key that one picture showed
        self._together: Counter = Counter()  # the same, for sale and sold taken together

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended too."""
        return (held.check for held in self._held)

    def _live(self, key: tuple[Kind, bool]) -> list[_Held]:
        return [held for held in self._held if held.check.ended is None and held.check.key == key]

    def see(self, rows: Sequence[Row | None], whole: bool, spots: Sequence[Spot | None], now: float) -> None:
        """The rows of a new picture, with each one's spot. `whole`: the list is in sight whole."""
        shown = Counter((kind(row), row.sold) for row in rows if row is not None)
        for one, times in Counter(kind(row) for row in rows if row is not None).items():
            self._together[one] = max(self._together[one], times)
        sold_at = {spot: kind(row) for row, spot in zip(rows, spots) if row is not None and row.sold and spot is not None}
        for (one, sold), times in list(shown.items()):
            if sold:
                live = self._live((one, False))
                if times > self._alike[one, True] or any(sold_at.get(held.spot) == one for held in live):
                    self._sold(one, live, sold_at, now)
                    self._alike[one, False] = 0  # counted again from here
                    self._tried.discard((one, False))
        for key, times in shown.items():
            self._alike[key] = max(self._alike[key], times)
        if whole and None not in rows:
            for key in self._alike:
                self._alike[key] = shown[key]  # no other row can be out of sight
            for held in self._held:
                if held.check.ended is None and not held.check.sold and not shown[held.check.key]:
                    held.check = replace(held.check, ended=now)

    def _sold(self, one: Kind, live: list[_Held], sold_at: Mapping[Spot, Kind], now: float) -> None:
        """A row of this kind sold. Its check goes with it only when it was the only row of the kind and reads sold where it was hovered:
        counts cannot tell a row sold now from an alike one sold long ago."""
        goes_with = len(live) == 1 and self._together[one] < 2 and sold_at.get(live[0].spot) == one
        for held in live:
            held.check = replace(held.check, sold=True) if goes_with else replace(held.check, ended=now)

    def tried(self, row: Row) -> None:
        """Hovered, but the numbers did not read, or are not the item's."""
        key = kind(row), row.sold
        if not self._live(key):
            self._tried.add(key)

    def add(self, check: Check, spot: Spot | None) -> None:
        """Takes in a check. Of alike rows two are checked when their numbers differ, or when they were hovered at two rows of the list at the
        same place; otherwise it is the row hovered before, and a check that reads something else on it replaces that one."""
        self._tried.discard(check.key)
        live, most = self._live(check.key), max(self._alike[check.key], 1)
        here = next((held for held in live if spot is not None and held.spot == spot), None)
        if here is None:
            for held in live:
                apart = most > 1 and spot is not None and held.spot is not None and held.spot[:-1] == spot[:-1]  # another row of the same picture
                if held.check.shows() == check.shows() and not apart:
                    held.spot = held.spot or spot
                    return
        elif here.check.shows() == check.shows():
            return
        out = here if here is not None else live[0] if len(live) >= most else None  # the oldest, when there is no row left for one more
        if out is not None:
            out.check = replace(out.check, ended=check.read)
        self._held.append(_Held(check, spot))

    def state(self, row: Row) -> tuple[int, int] | None:
        """How many of the rows alike to this one are checked, and how many there are; None when none is, but one was hovered in vain."""
        key = kind(row), row.sold
        live = len(self._live(key))
        return None if not live and key in self._tried else (live, max(self._alike[key], 1))

    def copy(self) -> Checks:
        """For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in."""
        new = Checks()
        new._held = [_Held(held.check, held.spot) for held in self._held if held.check.ended is None]
        new._tried, new._alike, new._together = set(self._tried), Counter(self._alike), Counter(self._together)
        return new
