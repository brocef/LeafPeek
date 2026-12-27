"""Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need
one and how long one holds; `hovers` says which row a hover belongs to, and `later` which checks of earlier visits still count.
Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, replace
from itertools import combinations
from typing import TYPE_CHECKING, NamedTuple

from leafpeek.helpers.shop_slots import BOTTOM, TOP, Spot, slot_of
from leafpeek.tables import equipment

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.later import Earlier, Shown
    from leafpeek.plugins.market_analyzer.slot_sales import Place
    from leafpeek.plugins.market_analyzer.slot_sales import Sight as Before
    from leafpeek.plugins.market_analyzer.visits import Row

Sight = tuple[dict[Spot, "Shown"], "Earlier"]  # what a visit's slots showed, by place and as an earlier visit has it
Kind = tuple[str, int, int]  # an item, its price and its bundle: rows alike in these are not told apart


def needs_hover(name: str) -> bool:
    """Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of
    slots in the table counts as scrollable (the owner, 2026-12-20)."""
    return any(piece.slots != 0 for piece in equipment.of(name))


PAGE = 6  # the rows of a full page


def _order(page: str) -> float:
    return {"top": -1.0, "bottom": float("inf")}.get(page) or float(page)


def _can_be(now: Row | None, then: Row | None) -> bool:
    """Whether a row can be the one that was seen before, perhaps sold from. One that did not read can be any."""
    return None in (now, then) or now.kind == then.kind and (now.sold or not then.sold) and now.left <= then.left


def same_page(now: Sequence[Row | None], then: Sequence[Row | None]) -> bool:
    """Whether a full page can be the one that was seen before, as it was or with one row taken out on it or before it and the rows below moved up."""
    return any(all(_can_be(now[k], then[k]) for k in range(gone)) and all(_can_be(now[k], then[k + 1]) for k in range(gone, PAGE - 1)) for gone in range(PAGE))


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
    sold_here: bool = False  # whether it was still for sale earlier in this visit, or in this part of the own shop's; not stored

    @property
    def key(self) -> tuple[Kind, bool]:
        return (self.name, self.price, self.per_bundle), self.sold

    def shows(self) -> tuple:
        return self.stats, self.slots, self.improved, self.gender


class Firm(NamedTuple):
    """What a slot showed in two pictures in a row."""
    row: Row
    counted: bool = True  # False: the count can be old


class Checks:
    """The checks of one visit, each for the slot of the shop it was hovered in. Two rows alike in item and price are two pieces, since they are
    in different slots (the owner, 2026-12-22). A player's shop turns whole pages, so a slot stays where it is. A check holds while its slot
    shows the same item, price and bundle, and goes with the piece when that sells. One whose page was not known when it was read is *loose*: it
    counts for a slot only once every page was seen and that is the one slot with such a row.

    Beside these, the visit's own, stand those taken over from earlier visits (`later.follow`). They are worked out anew whenever what the slots show
    changes, so one that no longer fits is gone without an end.

    A row counts as sold from the first picture that shows it so, since the shop can close or its row be cleared right after. But one picture can be misread:
    when the next one that reads the slot has the row for sale again, nothing sold (`_take_back`). The second picture makes it certain.

    A description can hide the scroll bar, and the page is then taken to be the one before. When the bar next shows another page, what was taken in
    since the bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain."""

    def __init__(self) -> None:
        self._held: list[Check] = []
        self._tried: set[tuple[Spot | None, tuple[Kind, bool]]] = set()  # hovered, and the numbers did not read or fit
        self._seen: dict[Spot, tuple[Kind, bool]] = {}  # what each slot showed last
        self._rows: dict[Spot, tuple[Row | None, float]] = {}  # the whole row as last read, and when; None: in sight, and never read
        self._last: dict[Spot, Row] = {}  # each slot's row as the last picture that read it had it
        self._firm: dict[Spot, Firm] = {}  # and as two pictures in a row last had it, by which sales are found (`slot_sales`)
        self._first: dict[str, float] = {}  # when each page first surely showed a row
        self._gone: set[Check] = set()  # sold ones whose slot shows something else now: they stay as they are, for no slot
        self._sold_at: dict[Spot, float] = {}  # when each slot was first seen to show its row as sold, hovered or not
        self.once: set[Spot] = set()  # the slots in sight whose row only one picture so far had as sold
        self._page: str | None = None  # the page when the bar was last read
        self._lengths: dict[str, int] = {}  # how many rows each page had
        # The pages that can show other rows now than when they were seen, and how many rows may have been taken out before each. Empty: a later page's
        # rows moved up, so that a row can have gone from this one
        self._maybe: dict[str, set[int]] = {}
        self.pages: int | None = None  # how many the shop has, when known
        self.top_gone = False  # whether a row may have gone from the first page since it was last seen: what the visit knows of it is then not how it was at the end
        self.many = False  # whether it was seen with more than one since the visit, or this part of the own shop's, began
        self._count: int | None = None  # and when that was last known
        self._number: int | None = None  # `ShopSlots.number`
        self._apart = False  # whether the shop was out of sight since some page past the first was seen
        self._bar = False  # whether it was read in the last picture
        self._together: tuple[dict[Spot, Row], dict[Spot, Firm], int | None] = {}, {}, None  # `together`
        self._sure = self._now()
        self.earlier: Sequence[Earlier] = ()  # what the shop's earlier visits saw, the newest first
        self.earlier_of: tuple[str, str | None, str | None] | None = None  # the title, map and world they were asked for with
        self.over: dict[Spot, Check] = {}  # the checks taken over from them, by the slot in which their piece stands now
        self.asked: object = None  # what that was worked out from
        self.guess: tuple[object, Check | None] = None, None  # what `later.seen_then` was last asked, and its answer
        self.sights: list[Sight] = []  # what this visit's own slots showed before something in them changed: it speaks as an earlier visit does
        self._others = 0  # so many of them, the first, can be of another list than the one in sight
        self.last: Sight | None = None  # and what they showed when the bar was last read

    def _now(self) -> tuple[list[Check], set, dict, dict, set[Check], dict, dict]:
        return list(self._held), set(self._tried), dict(self._seen), dict(self._rows), set(self._gone), dict(self._last), dict(self._firm)

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended and those taken over too."""
        return iter([*self._held, *self.over.values()])

    @property
    def own(self) -> list[Check]:
        """The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too."""
        return list(self._held)

    @property
    def certain(self) -> bool:
        """Whether the bar was read in the last picture; else its rows can be another page's."""
        return self._bar

    @property
    def empty(self) -> bool:
        """Whether the shop was last seen without a single row."""
        return self._lengths.get(TOP) == 0

    def end(self, check: Check, now: float) -> None:
        """Ends one taken over from an earlier visit, for good: it is stored so, and no later visit takes it over."""
        self._held.append(replace(check, ended=now))

    def _change(self, check: Check, **changes: object) -> None:
        self._held[next(i for i, held in enumerate(self._held) if held is check)] = replace(check, **changes)

    def _at(self, spot: Spot | None, key: tuple[Kind, bool] | None = None) -> list[Check]:
        """The checks that hold in this slot, or, for None, the loose ones; of this key when it is given."""
        return [held for held in self._live() if held.spot == spot and key in (None, held.key)]

    def _live(self) -> list[Check]:
        return [held for held in self._held if held.ended is None and held not in self._gone]

    @property
    def _every_slot(self) -> bool:
        """Whether every slot of the shop was seen."""
        return self.pages == len(self._lengths) and len(self._seen) == sum(self._lengths.values())

    def _only(self, key: tuple[Kind, bool]) -> bool:
        """Whether every slot of the shop was seen, and just one has such a row."""
        return self._every_slot and sum(shown == key for shown in self._seen.values()) == 1

    def one_named(self, can_be: Callable[[str], bool]) -> bool:
        """Whether every slot of the shop was seen, and just one has a row with such a name."""
        return self._every_slot and sum(can_be(name) for (name, _, _), _ in self._seen.values()) == 1

    def see(self, rows: Sequence[Row | None], whole: bool, spots: Sequence[Spot | None], now: float, page: str | None = None,
            pages: int | None = None, number: int | None = None, followed: bool = True, taken: bool = True) -> None:
        """The rows of a new picture, with each one's slot. `whole`: the list is in sight whole. `page`: the page, when the bar was read.
        `pages`: how many the shop has, when known. `number`: another one says that the list may be another (`ShopSlots.number`).
        `followed`: whether the shop was in sight ever since the picture before. `taken`: whether the visit takes the rows (`Visit.taken`): else no sale is found by them."""
        if page is not None and self._page not in (None, page):
            before = {held.read for held in self._sure[0]}
            since = [replace(held, spot=None) for held in self._held if held.read not in before]
            self._held, self._tried, self._seen, self._rows, self._gone, self._last, self._firm = self._sure
            self._held = self._held + since
        self._take_back(rows, spots)
        shown = self._seen  # before `_move`, which can forget the page
        self.pages = pages if number != self._number else pages or self.pages
        self._number = number
        self.many = self.many or (page is not None and pages != 1)
        self._apart = self._apart or (not followed and bool(self._lengths.keys() - {TOP}))
        if pages is not None:
            # More pages than thought, and each place seen between the ends is a page of so many too: it is the same list, so each row stays at its place. But
            # not once the shop was out of sight since one of them was seen: rows can have been put up then
            between = self._lengths.keys() - {TOP, BOTTOM}
            more = not self._apart and self._count is not None and pages > self._count and bool(between) and all(slot_of((at, 0), pages) for at in between)
            if (self._count not in (None, pages) and not more) or pages == 1:  # past the first page, a place of the bar is another page now
                if self._count is not None and pages < self._count and not self._maybe:
                    self._maybe[TOP] = set()  # a row was taken out, perhaps there
                self._loosen(set(self._lengths) - {TOP}, now)
                self._apart, self._others = False, len(self.sights) + 1  # what `last` has can still become one
            elif more:
                self.sights[self._others:] = [self._numbered(sight, pages) for sight in self.sights[self._others:]]
            self._count = pages
        if page is not None:
            self._move(page, rows, now)
        firm = dict(self._firm)
        for row, spot in zip(rows, spots):
            if spot is None:
                continue
            if row is None:
                if self._rows.get(spot, (None,))[0] is None:
                    self._rows[spot] = None, now
                continue
            if row.sold and self._seen.get(spot) != (kind(row), True):
                self._sold_at[spot] = now
                if shown.get(spot) != (kind(row), True):
                    self.once.add(spot)
            key = self._seen[spot] = kind(row), row.sold
            self._rows[spot] = row, now
            if taken and page is not None:  # else it can be another page's row
                self._firmly(spot, row)
            self._tried = {(at, tried) for at, tried in self._tried if at != spot or tried == key}
            for held in self._at(spot):
                if held.key == (kind(row), False) and row.sold:
                    self._change(held, sold=True, sold_here=True)
                elif held.key != key and held.sold:
                    self._gone.add(held)
                elif held.key != key:  # another piece is there now
                    self._change(held, ended=now)
        if taken and page is not None:
            if any(at == page for at, _ in self._firm):
                self._first.setdefault(page, now)
            self._doubt_after(page, rows, firm)
            self._doubt_moved(page, rows, firm)
        if whole:  # nothing stands after the list's end
            self._last, self._firm = ({spot: one for spot, one in of.items() if spot[0] == TOP and spot[1] < len(rows)} for of in (self._last, self._firm))
        if whole and None not in rows:
            for held in self._at(None):
                if not held.sold and all((kind(row), row.sold) != held.key for row in rows):
                    self._change(held, ended=now)
        self._bar = page is not None
        if page is not None:
            self._page = page
            self._keep()

    def _numbered(self, sight: Sight, pages: int) -> Sight:
        """What the visit showed before, with the numbers that its places have in a list of so many pages."""
        at, earlier = sight
        numbers = {spot: slot_of(spot, pages) for spot in at}
        if earlier.pages != self._count or None in numbers.values():
            return sight
        return at, replace(earlier, slots={numbers[spot][0]: shown for spot, shown in at.items()}, pages=pages)

    def _take_back(self, rows: Sequence[Row | None], spots: Sequence[Spot | None]) -> None:
        """Undoes the sales that one picture alone showed, where this one, the next that reads the slot, has the same row for sale. Not once another page was
        looked at or the page has another number of rows: the piece can have gone then, and one alike can stand there."""
        self.once &= set(spots)
        for row, spot in zip(rows, spots):
            if row is None or spot not in self.once:
                continue
            self.once.discard(spot)
            if not row.sold and self._seen.get(spot) == (kind(row), True) and len(rows) == self._lengths.get(spot[0], len(rows)):
                self._seen[spot] = kind(row), False
                for held in self._at(spot, (kind(row), True)):
                    self._change(held, sold=False, sold_here=False)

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
            if not maybe:
                self._doubt_before(page)
            return
        if all(k == at for way in ways for k, at in way.items()) and len(rows) >= length:  # nothing moved
            return
        left = {next((k for k in range(length) if way.get(k, -1) >= 0), length) for way in ways}  # so many rows went from the top of the page
        if left - maybe - {0}:
            self._doubt_before(page)
        gone = maybe | {length - len(rows)} if length > len(rows) else maybe | set(range(1, length))
        for other in {at for at, _ in self._seen if _order(at) > _order(page)}:
            self._maybe.setdefault(other, set()).update(gone - {0})
        if self.pages != 1:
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

    def _doubt_before(self, page: str) -> None:
        """Rows went from the top of this page, and nobody saw why: they can stand on the pages before it, which are not known until they are seen again."""
        for other in {at for at, _ in self._rows if _order(at) < _order(page)}:
            self._maybe.setdefault(other, set())
        self._unknown_before(page)

    def _unknown_before(self, page: str) -> None:
        """For the sales, the pages before this one are not known until they are looked at again."""
        self._last, self._firm = ({spot: one for spot, one in of.items() if _order(spot[0]) >= _order(page)} for of in (self._last, self._firm))
        self.top_gone = self.top_gone or page != TOP

    def _added(self, before: Mapping[int, tuple[Kind, bool]], rows: Sequence[Row | None]) -> bool:
        """Whether rows were only added to the last page: every row seen there is read again in its place, and no other slot shows one like it. A page
        that is full now is never taken for it: a list that became shorter shows the page before there, which is always full after one piece."""
        now = Counter(kind(row) for row in rows if row is not None)
        shown = Counter(key for (page, _), (key, _) in self._seen.items() if page != BOTTOM)
        return all((row := rows[k]) is not None and kind(row) == key and not (sold and not row.sold) and now[key] == 1 and not shown[key]
                   for k, (key, sold) in before.items())

    def _forget(self, page: str) -> None:
        self._seen = {spot: key for spot, key in self._seen.items() if spot[0] != page}
        self._rows, self._last, self._firm = ({spot: row for spot, row in of.items() if spot[0] != page} for of in (self._rows, self._last, self._firm))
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

    def _here(self, key: tuple[Kind, bool], spot: Spot | None) -> Callable[[Spot | None], bool]:
        """Whether what was read in some slot is of the row in this one. Where either is not known, only when no other row of the shop is alike."""
        only = self._only(key)
        return lambda at: at == spot if None not in (at, spot) else only

    def held(self, row: Row, spot: Spot | None) -> Check | None:
        """The check of the piece in this slot, made in this visit or taken over; None where it counts as not checked. One of this very slot comes before a loose
        one, and then the one read last."""
        key = kind(row), row.sold
        here = self._here(key, spot)
        return max((held for held in [*self._live(), *self.over.values()] if held.key == key and here(held.spot)),
                   key=lambda held: (held.spot == spot, held.read), default=None)

    def state(self, row: Row, spot: Spot | None) -> bool | None:
        """Whether the piece in this slot is checked; None when it is not, and was hovered in vain."""
        if self.held(row, spot) is not None:
            return True
        key = kind(row), row.sold
        here = self._here(key, spot)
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
        A page whose rows can have moved up since it was seen is left out (`_maybe`): nobody saw them where they stand now."""
        newest = {}
        for spot, (row, when) in sorted(self._rows.items(), key=lambda one: one[1][1]):
            if spot[0] not in self._maybe and (found := slot_of(spot, self.pages)) is not None:
                newest[found[0]] = spot, found, row, when
        for _, (spot, found, row, when) in sorted(newest.items()):
            yield spot, *found, row, when, next(iter(self._at(spot) if row is None else self._at(spot, (kind(row), row.sold))), None)

    def last_read(self) -> dict[Spot, tuple[Row, float]]:
        """What each slot showed when it was last read, and when: on a page that can have changed since, too."""
        return {spot: (row, when) for spot, (row, when) in self._rows.items() if row is not None}

    def _firmly(self, spot: Spot, row: Row) -> None:
        """A row counts for the sales once two pictures in a row that read its slot had it alike: item, price, count and whether it is sold."""
        last, self._last[spot] = self._last.get(spot), row
        if last is not None and last.shows == row.shows:
            self._firm[spot] = Firm(row)

    def _doubt_after(self, page: str, rows: Sequence[Row | None], before: Mapping[Spot, Firm]) -> None:
        """A row of this page that shows less than before can have been sold from. But where it and all after it show what the one below each could show now, the last one what the next page began with, a
        row may have been taken out and these have moved up. Then the later pages are not known, for the sales, until they are looked at again: else a stack that moved would stand there too."""
        changed = [k for (at, k), firm in self._firm.items() if at == page and (at, k) in before and before[at, k].row.shows != firm.row.shows]
        later = {at for at, _ in self._firm if _order(at) > _order(page)}
        if not changed or not later or len(rows) < PAGE:
            return
        first = min(later, key=_order), 0
        here, there = slot_of((page, 0), self.pages), slot_of(first, self.pages)
        follows = here is not None and there is not None and here[1] and there[1] and there[0] == here[0] + PAGE  # else a page that nobody saw can lie between them, and any row can have come from it
        after = [before.get((page, k)) for k in range(1, PAGE)] + [before.get(first) if follows else None]
        now = [firm and firm.row for firm in (self._firm.get((page, k)) for k in range(PAGE))]  # not the picture's own rows: one of them can be misread
        if all(_can_be(now[k], after[k] and after[k].row) for k in range(max(changed), PAGE)):  # what changed above it can have been sold from where it stands
            self._last, self._firm = ({spot: one for spot, one in of.items() if spot[0] not in later} for of in (self._last, self._firm))

    def _doubt_moved(self, page: str, rows: Sequence[Row | None], before: Mapping[Spot, Firm]) -> None:
        """The other way round: a full page that can be the one it was with every row moved up tells that a row went from a page before it. That page still counts as it was seen, with the row that is
        gone, so that it is not known until it is looked at again. A page between that became the last one is compared with itself. Pages with fewer rows than before are `_move`'s."""
        if page == TOP or len(rows) < PAGE:
            return
        between = [at for at in {at for at, _ in before} if at not in (TOP, BOTTOM)] if page == BOTTOM else [page]
        now = [firm and firm.row for firm in (self._firm.get((page, k)) for k in range(PAGE))]
        for was in between:
            then = [firm and firm.row for firm in (before.get((was, k)) for k in range(PAGE))]
            if any(None not in both and both[0].shows != both[1].shows for both in zip(now, then)) and all(_can_be(now[k], then[k + 1]) for k in range(PAGE - 1)):
                self._unknown_before(was)
                return

    def doubtful(self, then: Before) -> set[str]:
        """As `_doubt_after`, for a page that this visit first surely read after a later one: what it showed before is known only from the visit that this one is compared with (`then`). The later pages
        that are not known for that comparison. Where nobody knows what came right after the page, a row can only have moved up there if one of its kind is known somewhere else."""
        found: set[str] = set()
        for page, first in self._first.items():
            at = slot_of((page, 0), self.pages)
            now = [firm and firm.row for firm in (self._firm.get((page, k)) for k in range(PAGE))]
            later = {spot[0] for spot in self._firm if _order(spot[0]) > _order(page)}
            older = {other for other in later if max((when for spot, (_, when) in self._rows.items() if spot[0] == other), default=first) < first}
            if at is None or not at[1] or not older or self._lengths.get(page, 0) < PAGE:
                continue
            was = [then.places.get(at[0] + k) if then.pages or (page == TOP and k < PAGE) else None for k in range(PAGE + 1)]  # after the first page the numbers are certain only with the pages

            def can_be(row: Row | None, place: Place | None) -> bool:
                return None in (row, place) or kind(row) == place.kind and (row.sold or not place.sold and (place.count is None or row.count <= place.count))

            changed = [k for k, row in enumerate(now) if row is not None and was[k] is not None and (kind(row), row.sold, row.count) != (was[k].kind, was[k].sold, was[k].count)]
            if not changed or not all(can_be(now[k], was[k + 1]) for k in range(max(changed), PAGE)):
                continue
            last = now[-1]
            others = {place.kind for number, place in then.places.items() if place is not None and number != at[0] + PAGE - 1} | {kind(firm.row) for spot, firm in self._firm.items() if spot[0] in later}
            if last is None or was[PAGE] is not None or was[PAGE - 1] is None or kind(last) != was[PAGE - 1].kind or kind(last) in others:
                found |= older
        return found

    def firm(self) -> dict[int, tuple[Spot, Firm | None]]:
        """What each slot surely showed last, by its number, and where it is; None for one that was in sight without a row that two pictures had alike. The numbers of a
        last page that are not certain are those of a shop with two pages."""
        when = {spot: self._rows[spot][1] if spot in self._rows else float("-inf") for spot in (*self._firm, *self._rows) if spot[0] not in self._maybe}
        found = {at[0]: (spot, self._firm.get(spot)) for spot in sorted(when, key=when.get) if (at := slot_of(spot, self.pages)) is not None}  # of two for one number the last
        return dict(sorted(found.items()))

    def opened(self) -> None:
        """The own shop was stocked until now: a count read before can be old, so that only the item is known until it is read again."""
        self._last = {}
        self._firm = {spot: firm._replace(counted=False) for spot, firm in self._firm.items()}
        self._sure = *self._sure[:5], dict(self._last), dict(self._firm)

    def hold(self, rows: Mapping[Spot, Row]) -> None:
        """These slots surely show these rows, as the parts of the own shop's visit have them."""
        self._firm |= {spot: Firm(row) for spot, row in rows.items()}
        self._sure = *self._sure[:6], dict(self._firm)

    def together(self) -> None:
        """The first page is in sight whole, and as this part of the own shop's visit has it: what is known of the other pages now goes together with it."""
        self._together = dict(self._last), dict(self._firm), self.pages

    def part_from(self, visit: Checks, began: float, counts: bool) -> None:
        """Rows moved on the first page of the own shop, as was first read when this part `began`, and nobody saw what moved on the other pages. So the part before it (`visit`) stands as it was
        when its first page was last in sight, and this one knows of the other pages only what was read since: pages of before and after never stand as one list. Where the part before counts what it sees to be sold itself (`counts`), it did so on
        the pages as they are now, and stands as they are: what it counted would else be counted again."""
        if not counts:
            visit._last, visit._firm, visit.pages = visit._together
        now = {spot for spot, (_, when) in self._rows.items() if when >= began}
        self._last, self._firm = ({spot: one for spot, one in of.items() if spot[0] == TOP or spot in now} for of in (self._last, self._firm))
        if counts:
            visit._last, visit._firm = ({spot: one for spot, one in of.items() if spot[0] != TOP} for of in (self._last, self._firm))

    def top_now(self, rows: Sequence[Row | None], in_place: bool) -> None:
        """For the next part of the own shop's visit: its first page surely shows these rows, as two pictures had them. `in_place`: each row stands where it stood. Else what was seen before at
        a place that did not read now can have moved, and is not known there."""
        before = dict(self._firm)
        if not in_place:
            self._last, self._firm = ({spot: one for spot, one in of.items() if spot[0] != TOP} for of in (self._last, self._firm))
        self.hold({(TOP, k): row for k, row in enumerate(rows) if row is not None})
        self._doubt_after(TOP, rows, before)
        self._sure = *self._sure[:5], dict(self._last), dict(self._firm)

    def before(self, listed: Iterable[Row], began: float) -> None:
        """For a part of the own shop's visit that is finished: it lists (`listed`) what sold in it as for sale, so the piece's check and its slot say so
        too, and the next part says sold. A check that no slot shows any more stays as it is, since no later part would say that the piece sold.
        A row without a check is for sale here only when it was first seen sold once the next part `began`: of an earlier sale, on another page, the next
        part may see nothing, when the piece was cleared before that page is seen again."""
        kinds = {sold: {kind(row) for row in listed if row.sold is sold} for sold in (False, True)}
        rows = dict(self._rows)
        for held in [held for held in self if held.sold and held not in self._gone]:
            row, when = rows.get(held.spot, (None, 0.0))
            what = held.key[0]
            if row is None or (kind(row), row.sold) != held.key or what not in kinds[False] or not (held.sold_here or what not in kinds[True]):
                continue
            self._rows[held.spot] = replace(row, sold=False), when
            if self.over.get(held.spot) is held:
                self.over[held.spot] = replace(held, sold=False, sold_here=False)
            else:
                self._change(held, sold=False, sold_here=False)
        for spot, first in self._sold_at.items():
            row, when = self._rows.get(spot, (None, 0.0))
            if first >= began and row is not None:
                self._rows[spot] = replace(row, sold=False), when

    def copy(self) -> Checks:
        """For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in. What the earlier
        visits saw is asked for again, since that part is one of them now."""
        new = Checks()

        def on(checks: Iterable[Check]) -> list[Check]:
            return [replace(held, sold_here=False) for held in checks if held.ended is None]

        new._held, new._gone = on(self._held), set(on(self._gone))
        new._tried, new._seen, new._rows, new._last, new._firm = set(self._tried), dict(self._seen), dict(self._rows), dict(self._last), dict(self._firm)
        new._page, new.pages, new._count, new._number = self._page, self.pages, self._count, self._number
        new.many = self.pages != 1
        new._first = dict(self._first)
        new.once = set(self.once)
        new._lengths, new._maybe = dict(self._lengths), {page: set(gone) for page, gone in self._maybe.items()}
        new._sure = on(self._sure[0]), *self._sure[1:4], set(on(self._sure[4])), *self._sure[5:]
        return new
