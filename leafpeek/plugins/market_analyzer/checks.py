"""Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need
one and how long one holds; `hovers` says which row a hover belongs to, and `later` which checks of earlier visits still count.
Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, replace
from itertools import combinations
from typing import TYPE_CHECKING

from leafpeek.helpers.shop_slots import BOTTOM, TOP, Spot, slot_of
from leafpeek.tables import equipment

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.later import Earlier
    from leafpeek.plugins.market_analyzer.visits import Row

Kind = tuple[str, int, int]  # an item, its price and its bundle: rows alike in these are not told apart


def needs_hover(name: str) -> bool:
    """Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of
    slots in the table counts as scrollable (the owner, 2026-12-20)."""
    return any(piece.slots != 0 for piece in equipment.of(name))


PAGE = 6  # the rows of a full page


def _order(page: str) -> float:
    return {"top": -1.0, "bottom": float("inf")}.get(page) or float(page)


def moves(before: Mapping[int, tuple[Kind, bool]], length: int, rows: Sequence[Row | None], maybe: Set[int] = frozenset()) -> list[dict[int, int]]:
    """Every way a page of `length` rows can have come from what it showed before (`before`): where each row that is still there stands now, below 0 on
    the page before. No way when none fits: the page is another one. `maybe`: how many rows may have been taken out on an earlier page."""

    def fits(old: int, new: int) -> bool:
        was, row = before.get(old), rows[new] if 0 <= new < len(rows) else None
        return was is None or row is None or (was[0] == kind(row) and not (was[1] and not row.sold))

    def without(gone: Sequence[int]) -> dict[int, int]:
        left = [k for k in range(length) if k not in gone]
        places = {k: now for now, k in enumerate(left)}
        return {k: k - len(gone) for k in range(length)} if list(gone) == list(range(len(gone))) else places

    others = [k for k in before if k >= len(rows) or not fits(k, k)]
    ways = []
    if len(rows) >= length and len(others) < 2:  # nothing moved; one row can be another piece, or have a new price
        ways.append({k: k for k in range(length) if k not in others})
    if ways and not others:
        taken: list[Sequence[int]] = [range(gone) for gone in maybe if gone < length]
    else:  # after a full page more rows can follow, and move up into it
        taken = [gone for many in range(1, length + 1) for gone in combinations(range(length), many)
                 if len(rows) == length - many or (length == PAGE and len(rows) > length - many > 0)]
    for gone in taken:
        places = without(gone)
        if all(fits(k, now) for k, now in places.items()):
            ways.append(places)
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
    sold_since: float | None = None  # when a piece hovered while for sale was first seen sold; not stored

    @property
    def key(self) -> tuple[Kind, bool]:
        return (self.name, self.price, self.per_bundle), self.sold

    def shows(self) -> tuple:
        return self.stats, self.slots, self.improved, self.gender


class Checks:
    """The checks of one visit, each for the slot of the shop it was hovered in. Two rows alike in item and price are two pieces, since they are
    in different slots (the owner, 2026-12-22). A player's shop turns whole pages, so a slot stays where it is. A check holds while its slot
    shows the same item, price and bundle, and goes with the piece when that sells. One whose page was not known when it was read is *loose*: it
    counts for a slot only once every page was seen and that is the one slot with such a row.

    Beside these, the visit's own, stand those taken over from earlier visits (`later.follow`). They are worked out anew whenever what the slots show
    changes, so one that no longer fits is gone without an end.

    A description can hide the scroll bar, and the page is then taken to be the one before. When the bar next shows another page, what was taken in
    since the bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain."""

    def __init__(self) -> None:
        self._held: list[Check] = []
        self._tried: set[tuple[Spot | None, tuple[Kind, bool]]] = set()  # hovered, and the numbers did not read or fit
        self._seen: dict[Spot, tuple[Kind, bool]] = {}  # what each slot showed last
        self._rows: dict[Spot, tuple[Row | None, float]] = {}  # the whole row as last read, and when; None: in sight, and never read
        self._gone: set[Check] = set()  # sold ones whose slot shows something else now: they stay as they are, for no slot
        self._page: str | None = None  # the page when the bar was last read
        self._lengths: dict[str, int] = {}  # how many rows each page had
        self._maybe: dict[str, set[int]] = {}  # how many rows may have been taken out before a page that was not seen since
        self.pages: int | None = None  # how many the shop has, when known
        self._count: int | None = None  # and when that was last known
        self._number: int | None = None  # `ShopSlots.number`
        self._bar = False  # whether it was read in the last picture
        self._sure = self._now()
        self.earlier: Sequence[Earlier] = ()  # what the shop's earlier visits saw, the newest first
        self.earlier_of: tuple[str, str | None] | None = None  # the title and map they were asked for with
        self.over: dict[Spot, Check] = {}  # the checks taken over from them, by the slot in which their piece stands now
        self.asked: object = None  # what that was worked out from

    def _now(self) -> tuple[list[Check], set, dict, dict, set[Check]]:
        return list(self._held), set(self._tried), dict(self._seen), dict(self._rows), set(self._gone)

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended and those taken over too."""
        return iter([*self._held, *self.over.values()])

    @property
    def own(self) -> list[Check]:
        """The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too."""
        return list(self._held)

    def _change(self, check: Check, **changes: object) -> None:
        self._held[next(i for i, held in enumerate(self._held) if held is check)] = replace(check, **changes)

    def _at(self, spot: Spot | None, key: tuple[Kind, bool] | None = None) -> list[Check]:
        """The checks that hold in this slot, or, for None, the loose ones; of this key when it is given."""
        return [held for held in self._live() if held.spot == spot and key in (None, held.key)]

    def _live(self) -> list[Check]:
        return [held for held in self._held if held.ended is None and held not in self._gone]

    def _only(self, key: tuple[Kind, bool]) -> bool:
        """Whether every slot of the shop was seen, and just one has such a row."""
        lengths = self._lengths
        return self.pages == len(lengths) and len(self._seen) == sum(lengths.values()) and sum(shown == key for shown in self._seen.values()) == 1

    def see(self, rows: Sequence[Row | None], whole: bool, spots: Sequence[Spot | None], now: float, page: str | None = None,
            pages: int | None = None, number: int | None = None) -> None:
        """The rows of a new picture, with each one's slot. `whole`: the list is in sight whole. `page`: the page, when the bar was read.
        `pages`: how many the shop has, when known. `number`: another one says that the list may be another (`ShopSlots.number`)."""
        if page is not None and self._page not in (None, page):
            before = {held.read for held in self._sure[0]}
            since = [replace(held, spot=None) for held in self._held if held.read not in before]
            self._held, self._tried, self._seen, self._rows, self._gone = self._sure
            self._held = self._held + since
        self.pages = pages if number != self._number else pages or self.pages
        self._number = number
        if pages is not None:
            if self._count not in (None, pages) or pages == 1:  # past the first page, a place of the bar is another page now
                self._loosen(set(self._lengths) - {TOP}, now)
            self._count = pages
        if page is not None:
            self._move(page, rows, now)
        for row, spot in zip(rows, spots):
            if spot is None:
                continue
            if row is None:
                if self._rows.get(spot, (None,))[0] is None:
                    self._rows[spot] = None, now
                continue
            key = self._seen[spot] = kind(row), row.sold
            self._rows[spot] = row, now
            self._tried = {(at, tried) for at, tried in self._tried if at != spot or tried == key}
            for held in self._at(spot):
                if held.key == (kind(row), False) and row.sold:
                    self._change(held, sold=True, sold_since=now)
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
        maybe = self._maybe.pop(page, set())
        ways = moves(before, length, rows, maybe)
        grown = page == BOTTOM and len(rows) > length
        if grown and len(rows) < PAGE and self._added(before, rows):
            return
        if before and (not ways or grown):  # another page; the last one grows also by a list that became shorter
            # On the first page it is no other page, but pieces that went and came: `see` ends those whose slot shows another
            changed = {k for k, key in before.items() if k >= len(rows) or (rows[k] is not None and (kind(rows[k]), rows[k].sold) != key)}
            self._loosen({page}, now, changed if page == TOP else frozenset())
            self._lengths[page] = len(rows)
            return
        if all(k == at for way in ways for k, at in way.items()) and len(rows) >= length:  # nothing moved
            return
        gone = maybe | {length - len(rows)} if length > len(rows) else maybe | set(range(1, length))
        for other in {at for at, _ in self._seen if _order(at) > _order(page)}:
            self._maybe.setdefault(other, set()).update(gone - {0})
        self.pages = None  # it can have one page fewer now
        kinds = Counter(key for key, _ in before.values())
        to = {}
        for k in range(length):
            found = {way.get(k) for way in ways}
            if k in before and kinds[before[k][0]] == 1 and len(found) > 1:  # the only one of its kind is itself, where it still can be there
                found.discard(None)
            to[k] = found.pop() if len(found) == 1 else None
        for held in self._live():
            if held.spot is not None and held.spot[0] == page:
                place = to.get(held.spot[1])
                if place is not None and (place >= 0 or page != TOP):
                    self._change(held, spot=(page, place) if place >= 0 else None)  # on the page before: which row, nobody saw
                elif held.sold:
                    self._gone.add(held)
                else:
                    self._change(held, ended=now)
        self._forget(page)

    def _added(self, before: Mapping[int, tuple[Kind, bool]], rows: Sequence[Row | None]) -> bool:
        """Whether rows were only added to the last page: every row seen there is read again in its place, and no other slot shows one like it. A page
        that is full now is never taken for it: a list that became shorter shows the page before there, which is always full after one piece."""
        now = Counter(kind(row) for row in rows if row is not None)
        shown = Counter(key for (page, _), (key, _) in self._seen.items() if page != BOTTOM)
        return all((row := rows[k]) is not None and kind(row) == key and not (sold and not row.sold) and now[key] == 1 and not shown[key]
                   for k, (key, sold) in before.items())

    def _forget(self, page: str) -> None:
        self._seen = {spot: key for spot, key in self._seen.items() if spot[0] != page}
        self._rows = {spot: row for spot, row in self._rows.items() if spot[0] != page}
        self._tried = {(spot, key) for spot, key in self._tried if spot is None or spot[0] != page}

    def _loosen(self, pages: Set[str], now: float, but: Set[int] = frozenset()) -> None:
        """These places of the bar show other slots now: their checks are kept, without a slot, `but` for these rows. One ends where another slot
        showed such a row: nobody could tell the two apart."""
        shown = Counter(key for key, _ in self._seen.values())
        for held in self._live():
            if held.spot is None or held.spot[0] not in pages or held.spot[1] in but:
                continue
            if shown[held.key[0]] < 2:
                self._change(held, spot=None)
            elif held.sold:
                self._gone.add(held)
            else:
                self._change(held, ended=now)
        for page in pages:
            self._forget(page)
            self._lengths.pop(page, None)
            self._maybe.pop(page, None)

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
        same = [held for held in [*self._live(), *self.over.values()] if held.key == key and held.shows() == check.shows()]
        if any(held.spot == spot or spot is None for held in same):
            return
        loose = next((held for held in same if held.spot is None), None)
        for held in [] if spot is None else self._at(spot, key) + (self._at(None, key) if self._only(key) and loose is None else []):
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

        if any(held.key == key and here(held.spot) for held in [*self._live(), *self.over.values()]):
            return True
        return None if any(tried == key and here(at) for at, tried in self._tried) else False

    def slot(self, check: Check) -> int | None:
        """The number of the check's slot in the shop, from 1; None while it is not certain."""
        found = None if check.spot is None or check.spot[0] in self._maybe else slot_of(check.spot, self.pages)
        return found[0] if found is not None and found[1] else None

    def last_slot(self) -> int | None:
        """The number of the list's last slot; None while its last page was not seen as it is now. At `7?` it is as likely as the others there."""
        page = TOP if self.pages == 1 else BOTTOM
        found = slot_of((page, self._lengths[page] - 1), self.pages) if self._lengths.get(page) and page not in self._maybe else None
        return found and found[0]

    def slots(self) -> Iterator[tuple[int, bool, Row | None, float, Check | None]]:
        """As `spots`, without where the slot is."""
        for _, *found in self.spots():
            yield tuple(found)

    def spots(self) -> Iterator[tuple[Spot, int, bool, Row | None, float, Check | None]]:
        """Each slot that was in sight and whose page is known: where it is, its number, whether that is certain, what it showed last (None: it was never
        read) and when, and the visit's own check that holds there. Each number once: of two places of the bar that give the same, what was seen last.
        A page not looked at since a piece was taken out before it is left out: its rows have moved up since, and nobody saw them there."""
        newest = {}
        for spot, (row, when) in sorted(self._rows.items(), key=lambda one: one[1][1]):
            if spot[0] not in self._maybe and (found := slot_of(spot, self.pages)) is not None:
                newest[found[0]] = spot, found, row, when
        for _, (spot, found, row, when) in sorted(newest.items()):
            yield spot, *found, row, when, next(iter(self._at(spot) if row is None else self._at(spot, (kind(row), row.sold))), None)

    def before(self, began: float) -> None:
        """For a part of the own shop's visit that ended when the next one began: what was seen sold from then on is for sale in this part, as in its
        listings, since the sale is what began the next one."""
        for held in [held for held in self if held.sold_since is not None and held.sold_since >= began]:
            if self.over.get(held.spot) is held:
                self.over[held.spot] = replace(held, sold=False, sold_since=None)
            else:
                self._change(held, sold=False, sold_since=None)
            row, when = self._rows.get(held.spot, (None, began))
            if row is not None and row.sold:
                self._rows[held.spot] = replace(row, sold=False), when

    def copy(self) -> Checks:
        """For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in. What the earlier
        visits saw is asked for again, since that part is one of them now."""
        new = Checks()
        new._held = [held for held in self._held if held.ended is None]
        new._tried, new._seen, new._rows, new._gone = set(self._tried), dict(self._seen), dict(self._rows), set(self._gone)
        new._page, new.pages, new._count, new._number = self._page, self.pages, self._count, self._number
        new._lengths, new._maybe = dict(self._lengths), {page: set(gone) for page, gone in self._maybe.items()}
        new._sure = [held for held in self._sure[0] if held.ended is None], *self._sure[1:]
        return new
