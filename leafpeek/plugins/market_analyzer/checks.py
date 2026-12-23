"""Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need
one and how long one holds; `hovers` says which row a hover belongs to. Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from leafpeek.helpers.shop_slots import Spot, slot_of
from leafpeek.tables import equipment

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.visits import Row

Kind = tuple[str, int, int]  # an item, its price and its bundle: rows alike in these are not told apart


def needs_hover(name: str) -> bool:
    """Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of
    slots in the table counts as scrollable (the owner, 2026-12-20)."""
    return any(piece.slots != 0 for piece in equipment.of(name))


PAGE = 6  # the rows of a full page


def _order(page: str) -> float:
    return {"top": -1.0, "bottom": float("inf")}.get(page) or float(page)


def moves(before: Mapping[int, tuple[Kind, bool]], length: int, rows: Sequence[Row | None], maybe: Set[int] = frozenset()) -> list[tuple[int, dict[int, int]]]:
    """Every way a page of `length` rows can have come from what it showed before (`before`): how many rows were taken out, and where each of the
    others stands now, below 0 on the page before. No way when none fits. `maybe`: how many rows may have been taken out on an earlier page."""

    def fits(old: int, new: int) -> bool:
        was, row = before.get(old), rows[new] if 0 <= new < len(rows) else None
        return was is None or row is None or (was[0] == kind(row) and not (was[1] and not row.sold))

    def without(first: int, gone: int) -> dict[int, int]:
        return {k: k if k < first else k - gone for k in range(length) if not first <= k < first + gone}

    others = [k for k in before if k >= len(rows) or not fits(k, k)]
    ways = []
    if len(rows) >= length and len(others) < 2:  # nothing moved; one row can be another piece, or have a new price
        ways.append((0, {k: k for k in range(length) if k not in others}))
    if ways and not others:
        taken = [(0, gone) for gone in maybe if gone < length]
    else:  # after a full page more rows can follow, and move up into it
        taken = [(first, gone) for gone in range(1, length + 1) for first in range(length - gone + 1)
                 if len(rows) == length - gone or (length == PAGE and len(rows) > length - gone > 0)]
    for first, gone in taken:
        places = without(first, gone)
        seen = any(k in before and 0 <= now < len(rows) and rows[now] is not None for k, now in places.items())  # else nothing speaks for it
        if seen and all(fits(k, now) for k, now in places.items()):
            ways.append((gone, {k: k - gone for k in range(length)} | places if first == 0 else places))
    return ways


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
    spot: Spot | None = None  # the slot it was hovered in; None when the page was not known

    @property
    def key(self) -> tuple[Kind, bool]:
        return (self.name, self.price, self.per_bundle), self.sold

    def shows(self) -> tuple:
        return self.stats, self.slots, self.improved, self.gender


class Checks:
    """The checks of one visit, each for the slot of the shop it was hovered in. Two rows alike in item and price are two pieces, since they are
    in different slots (the owner, 2026-12-22). A player's shop turns whole pages, so a slot stays where it is. A check holds while its slot
    shows the same item, price and bundle, and goes with the piece when that sells. One whose page was not known when it was read is *loose*: it
    counts for a slot only where that is the one slot seen with such a row.

    A description can hide the scroll bar, and the page is then taken to be the one before. When the bar next shows another page, what was taken in
    since the bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain."""

    def __init__(self) -> None:
        self._held: list[Check] = []
        self._tried: set[tuple[Spot | None, tuple[Kind, bool]]] = set()  # hovered, and the numbers did not read or fit
        self._seen: dict[Spot, tuple[Kind, bool]] = {}  # what each slot showed last
        self._gone: set[Check] = set()  # sold ones whose slot shows something else now: they stay as they are, for no slot
        self._page: str | None = None  # the page when the bar was last read
        self._lengths: dict[str, int] = {}  # how many rows each page had
        self._maybe: dict[str, set[int]] = {}  # how many rows may have been taken out before a page that was not seen since
        self.pages: int | None = None  # how many the shop has, when known
        self._bar = False  # whether it was read in the last picture
        self._sure = self._now()

    def _now(self) -> tuple[list[Check], set, dict, set[Check]]:
        return list(self._held), set(self._tried), dict(self._seen), set(self._gone)

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended too."""
        return iter(self._held)

    def _change(self, check: Check, **changes: object) -> None:
        self._held[next(i for i, held in enumerate(self._held) if held is check)] = replace(check, **changes)

    def _at(self, spot: Spot | None, key: tuple[Kind, bool] | None = None) -> list[Check]:
        """The checks that hold in this slot, or, for None, the loose ones; of this key when it is given."""
        return [held for held in self._live() if held.spot == spot and key in (None, held.key)]

    def _live(self) -> list[Check]:
        return [held for held in self._held if held.ended is None and held not in self._gone]

    def _only(self, key: tuple[Kind, bool]) -> bool:
        """Whether no two slots are known with such a row."""
        return sum(shown == key for shown in self._seen.values()) < 2

    def see(self, rows: Sequence[Row | None], whole: bool, spots: Sequence[Spot | None], now: float, page: str | None = None,
            pages: int | None = None) -> None:
        """The rows of a new picture, with each one's slot. `whole`: the list is in sight whole. `page`: the page, when the bar was read.
        `pages`: how many the shop has, when known."""
        self.pages = pages or self.pages
        if page is not None and self._page not in (None, page):
            before = {held.read for held in self._sure[0]}
            since = [replace(held, spot=None) for held in self._held if held.read not in before]
            self._held, self._tried, self._seen, self._gone = self._sure
            self._held = self._held + since
        if page is not None:
            self._move(page, rows, now)
        for row, spot in zip(rows, spots):
            if row is None or spot is None:
                continue
            key = self._seen[spot] = kind(row), row.sold
            self._tried = {(at, tried) for at, tried in self._tried if at != spot or tried == key}
            for held in self._at(spot):
                if held.key == (kind(row), False) and row.sold:
                    self._change(held, sold=True)
                elif held.key != key and held.sold:
                    self._gone.add(held)
                elif held.key != key:  # another piece is there now
                    self._change(held, ended=now)
        if whole and None not in rows:
            for held in self._at(None):
                if not held.sold and all((kind(row), row.sold) != held.key for row in rows):
                    self._change(held, ended=now)
        self._bar = page is not None
        if page is not None:
            self._page = page
            self._keep()

    def _move(self, page: str, rows: Sequence[Row | None], now: float) -> None:
        """When a piece is taken out, the rows below it move up, on the later pages too. Each check goes along with its piece, and ends where
        nobody can say where that is."""
        before = {k: key for (at, k), key in self._seen.items() if at == page}
        length, self._lengths[page] = self._lengths.get(page, len(rows)), len(rows)
        ways = moves(before, length, rows, self._maybe.pop(page, set()))
        if all(gone == 0 for gone, _ in ways):  # nothing moved, or the page is another altogether: `see` compares row by row
            return
        for other in {at for at, _ in self._seen if _order(at) > _order(page)}:
            self._maybe.setdefault(other, set()).update(gone for gone, _ in ways if gone)
        self.pages = None  # it can have one page fewer now
        to = {k: found.pop() if len(found := {places.get(k) for _, places in ways}) == 1 else None for k in range(length)}
        for held in self._live():
            if held.spot is not None and held.spot[0] == page:
                place = to.get(held.spot[1])
                if place is not None:
                    self._change(held, spot=(page, place) if place >= 0 else None)  # on the page before: which row, nobody saw
                elif held.sold:
                    self._gone.add(held)
                else:
                    self._change(held, ended=now)
        self._seen = {spot: key for spot, key in self._seen.items() if spot[0] != page}
        self._tried = {(spot, key) for spot, key in self._tried if spot is None or spot[0] != page}

    def _keep(self) -> None:
        """While the bar is read, what is known is certain."""
        if self._bar:
            self._sure = self._now()

    def tried(self, row: Row, spot: Spot | None) -> None:
        """Hovered, but the numbers did not read, or are not the item's."""
        self._tried.add((spot, (kind(row), row.sold)))
        self._keep()

    def add(self, check: Check) -> None:
        self._take(check)
        self._keep()

    def _take(self, check: Check) -> None:
        """Takes in a check. One that reads something else in the same slot replaces the one before. A loose one with the same numbers is taken
        for the same piece, hovered again."""
        key, spot = check.key, check.spot
        self._tried -= {(spot, key), (None, key)}
        same = [held for held in self._live() if held.key == key and held.shows() == check.shows()]
        if any(held.spot == spot or spot is None for held in same):
            return
        loose = next((held for held in same if held.spot is None), None)
        for held in self._at(spot, key) + (self._at(None, key) if self._only(key) and loose is None else []):
            self._change(held, ended=check.read)
        if loose is not None:
            self._change(loose, spot=spot)
        else:
            self._held.append(check)

    def state(self, row: Row, spot: Spot | None) -> bool | None:
        """Whether the piece in this slot is checked; None when it is not, and was hovered in vain."""
        key = kind(row), row.sold
        only = self._only(key)

        def here(at: Spot | None) -> bool:
            return at == spot if None not in (at, spot) else only

        if any(held.key == key and here(held.spot) for held in self._live()):
            return True
        return None if any(tried == key and here(at) for at, tried in self._tried) else False

    def slot(self, check: Check) -> int | None:
        """The number of the check's slot in the shop, from 1; None while it is not certain."""
        found = slot_of(check.spot, self.pages)
        return found[0] if found is not None and found[1] else None

    def copy(self) -> Checks:
        """For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in."""
        new = Checks()
        new._held = [held for held in self._held if held.ended is None]
        new._tried, new._seen, new._gone = set(self._tried), dict(self._seen), set(self._gone)
        new._page, new.pages = self._page, self.pages
        new._lengths, new._maybe = dict(self._lengths), {page: set(gone) for page, gone in self._maybe.items()}
        new._sure = [held for held in self._sure[0] if held.ended is None], *self._sure[1:]
        return new
