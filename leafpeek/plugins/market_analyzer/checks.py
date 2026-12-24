"""Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need
one and how long one holds; `hovers` says which row a hover belongs to, and `later` which checks of earlier visits still count.
Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence, Set
from dataclasses import dataclass, replace
from itertools import combinations
from typing import TYPE_CHECKING

from leafpeek.helpers.shop_slots import BOTTOM, TOP, Spot, slot_of
from leafpeek.tables import equipment

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.later import Earlier, Shown
    from leafpeek.plugins.market_analyzer.visits import Row

Kind = tuple[str, int, int]  # an item, its price and its bundle: rows alike in these are not told apart


def needs_hover(name: str) -> bool:
    """Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of
    slots in the table counts as scrollable (the owner, 2026-12-20)."""
    return any(piece.slots != 0 for piece in equipment.of(name))


PAGE = 6  # the rows of a full page


def _order(page: str) -> float:
    return {"top": -1.0, "bottom": float("inf")}.get(page) or float(page)


def moves(before: Mapping[int, tuple[Kind, bool]], length: int, rows: Sequence[Row | None], maybe: Set[int] = frozenset(), *, put_up: bool = False,
          one: bool = False) -> list[dict[int, int]]:
    """Every way a page of `length` rows can have come from what it showed before (`before`): where each row that is still there stands now, below 0 on
    the page before. No way when none fits: the page is another one. `maybe`: how many rows may have been taken out on an earlier page.

    Two more ways only put a check in doubt, and never say what a slot shows. `put_up`: between two pictures one row was taken out and another put up after the
    last one. `one`: one row went from a full page, and an alike one moved up into it."""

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
        taken: list[Sequence[int]] = [range(gone) for gone in maybe if gone < length] + [(k,) for k in range(length) if one]
    else:  # after a full page more rows can follow, and move up into it
        taken = [gone for many in range(1, length + 1) for gone in combinations(range(length), many)
                 if len(rows) == length - many or (length == PAGE and len(rows) > length - many > 0)] + [(k,) for k in range(length) if put_up]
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
    since the bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain.

    Where rows are alike, what a picture shows can have come about in more ways than one, and a check may then be of another piece. Such a check is *left out*
    (`_leave_out`): it counts for no row and is stored as ended. This only says which checks count. What the slots show, and so which rows, listings and sales are
    stored, must never depend on it: `_held` goes on as if nothing were left out, and `_out` says what is told of it (work item
    2026-12-23-market-analyzer-in-a-shop-of-alike-pieces-that-changes-while-it-is-open-a-hover-s-stats-can-end-up-on)."""

    def __init__(self) -> None:
        self._held: list[Check] = []
        self._tried: set[tuple[Spot | None, tuple[Kind, bool]]] = set()  # hovered, and the numbers did not read or fit
        self._seen: dict[Spot, tuple[Kind, bool]] = {}  # what each slot showed last
        self._rows: dict[Spot, tuple[Row | None, float]] = {}  # the whole row as last read, and when; None: in sight, and never read
        self._gone: set[Check] = set()  # sold ones whose slot shows something else now: they stay as they are, for no slot
        self._sold_at: dict[Spot, float] = {}  # when each slot was first seen to show its row as sold, hovered or not
        self.once: set[Spot] = set()  # the slots in sight whose row only one picture so far had as sold
        self._page: str | None = None  # the page when the bar was last read
        self._lengths: dict[str, int] = {}  # how many rows each page had
        # The pages that can show other rows now than when they were seen, and how many rows may have been taken out before each. Empty: a later page's
        # rows moved up, so that a row can have gone from this one
        self._maybe: dict[str, set[int]] = {}
        self.pages: int | None = None  # how many the shop has, when known
        self._count: int | None = None  # and when that was last known
        self._number: int | None = None  # `ShopSlots.number`
        self._bar = False  # whether it was read in the last picture
        # The checks left out, by the times they were read, and what is told of each in its place: that it ended; nothing (None), once it ended in an earlier part
        # of the visit; or the sold one itself
        self._out: dict[float, Check | None] = {}
        self._doubted: set[float] = set()  # the checks that had no slot while a second row was seen that can be their piece: without a slot they count for no row
        # For a check made while the bar was hidden: how many alike rows were seen then that were sold, if its piece was for sale, or for sale, if it was sold.
        # None of them is its piece
        self._beside: dict[float, int] = {}
        # For a page in `_maybe`: the row that stands at its end now, if one went from it. It is the first one of the page after it, as last seen
        self._came: dict[str, Kind] = {}
        self._sight: Counter = Counter()  # how many rows of each kind the last picture showed, sold and for sale apart
        self._sure = self._now()
        self.earlier: Sequence[Earlier] = ()  # what the shop's earlier visits saw, the newest first
        self.earlier_of: tuple[str, str | None] | None = None  # the title and map they were asked for with
        self.over: dict[Spot, Check] = {}  # the checks taken over from them, by the slot in which their piece stands now
        self.asked: object = None  # what that was worked out from
        self.sights: list[Earlier] = []  # what this visit's own slots showed before something in them changed: it speaks as an earlier visit does
        self.last: tuple[dict[Spot, Shown], Earlier] | None = None  # and what they showed when the bar was last read, by place too

    def _now(self) -> tuple[list[Check], set, dict, dict, set[Check], dict[float, Check | None]]:
        return list(self._held), set(self._tried), dict(self._seen), dict(self._rows), set(self._gone), self._out

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended and those taken over too."""
        return iter([*self.own, *self.over.values()])

    @property
    def own(self) -> list[Check]:
        """The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too."""
        told = ((held, self._out.get(held.read, held)) for held in self._held)
        return [held if one.sold else one for held, one in told if one is not None]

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
            self._held, self._tried, self._seen, self._rows, self._gone, self._out = self._sure
            self._held = self._held + since
        self._take_back(rows, spots)
        self._sight = Counter((kind(row), row.sold) for row in rows if row is not None)
        shown = self._seen  # before `_move`, which can forget the page
        self.pages = pages if number != self._number else pages or self.pages
        self._number = number
        if pages is not None:
            if self._count not in (None, pages) or pages == 1:  # past the first page, a place of the bar is another page now
                if self._count is not None and pages < self._count and not self._maybe:
                    self._maybe[TOP] = set()  # a row was taken out, perhaps there
                self._loosen(set(self._lengths) - {TOP}, now)
            self._count = pages
        if page is not None:
            stood = {held.read: held.spot[1] for held in self._live() if held.spot is not None and held.spot[0] == page}
            places = self._places(page, rows)
            self._move(page, rows, now)
            for held in self._live():
                if held.spot is not None and stood.get(held.read) in places and places[stood[held.read]] != held.spot[1]:
                    self._leave_out(held, now)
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
            self._tried = {(at, tried) for at, tried in self._tried if at != spot or tried == key}
            for held in self._at(spot):
                if held.key == (kind(row), False) and row.sold:
                    self._change(held, sold=True, sold_here=True)
                elif held.key != key and held.sold:
                    self._gone.add(held)
                elif held.key != key:  # another piece is there now
                    self._change(held, ended=now)
        if whole and None not in rows:
            for held in self._at(None):
                if not held.sold and all((kind(row), row.sold) != held.key for row in rows):
                    self._change(held, ended=now)
        self._doubt_alike()
        if page is not None:
            for held in self._at(None):
                if held.read in self._doubted and self._only(held.key):  # just one is left, or for sale, and nobody can say whether it is this piece
                    self._leave_out(held, now)
        self._bar = page is not None
        if page is not None:
            self._page = page
            self._keep()

    def _leave_out(self, held: Check, now: float) -> None:
        """This check counts for no row any more. One for sale is told as ended. That of a sold piece is told as it is: the piece did sell."""
        if held.read not in self._out:
            self._out = {**self._out, held.read: held if held.sold else replace(held, ended=now)}

    def _places(self, page: str, rows: Sequence[Row | None]) -> dict[int, int | None]:
        """Where each row known of this page stands now, or None where the ways that lead to these rows do not agree. Empty where no way does, and the page is
        another one. To be asked before `_move`, which goes by fewer ways, since it says what the slots show."""
        length = self._lengths.get(page, len(rows))
        before = {k: key for (at, k), key in self._seen.items() if at == page and k < length}
        maybe, came, last = self._maybe.get(page, set()), self._came.pop(page, None), kind(rows[-1]) if rows and rows[-1] is not None else None
        ways = moves(before, length, rows, maybe, put_up=True, one=page in self._maybe and not maybe and (None in (came, last) or came == last))
        kinds = Counter(key for key, _ in before.values())
        places: dict[int, int | None] = {}
        for k in range(length) if ways else ():
            found = {way.get(k) for way in ways}
            if k in before and kinds[before[k][0]] == 1 and len(found) > 1:  # the only one of its kind is itself, where it still can be there
                found.discard(None)
            places[k] = found.pop() if len(found) == 1 else None
        return places

    def _doubt_alike(self) -> None:
        """A check without a slot can be of either one where two rows alike are seen, also when just one of them is left later. A sold row and one for sale are
        told apart where both were seen when it was made: then it is in doubt once one more has sold, or, if its piece was sold, once the other is not for sale
        any more."""
        shown = Counter(self._seen.values())
        whole = len(self._seen) == sum(self._lengths.values()) and self.pages == len(self._lengths)
        for held in self._at(None):
            what, sold = held.key
            alike, others = (max(shown[key], self._sight[key]) for key in (held.key, (what, not sold)))
            beside = self._beside.get(held.read)
            if alike > 1 or (others > 0 if beside is None else others > beside if not sold else whole and shown[what, False] < beside):
                self._doubted.add(held.read)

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
            self._doubt_before(page, before.get(0, (None,))[0])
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

    def _doubt_before(self, page: str, first: Kind | None = None) -> None:
        """Rows went from the top of this page, `first` the first of them, and nobody saw why: they can stand on the pages before it, which are not known until
        they are seen again."""
        for other in sorted({at for at, _ in self._rows if _order(at) < _order(page)}, key=_order, reverse=True):
            self._maybe.setdefault(other, set())
            if first is not None:
                self._came.setdefault(other, first)
            first = self._seen.get((other, 0), (None,))[0]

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
        if any(spot is None or (held.spot == spot and held.read not in self._out) for held in same):
            return
        if (again := next((held for held in same if held.spot == spot), None)) is not None:  # it was left out, and is known again
            self._renew(again, check)
            return
        loose = next((held for held in same if held.spot is None), None)
        for held in [] if spot is None else self._at(spot, key) + (self._at(None, key) if self._only(key) and loose is None else []):
            self._change(held, ended=check.read)
        if loose is None:
            self._held.append(check)
            if not self._bar:
                what, sold = key
                shown = Counter(self._seen.values())  # a sold piece can be one of those seen for sale, where no sold one was seen before
                self._beside[check.read] = max(self._sight[what, not sold], shown[what, not sold] - (sold and not shown[what, True]))
            self._doubt_alike()
        elif loose.read in self._out:
            self._renew(loose, check)
        else:
            self._change(loose, spot=spot)

    def _renew(self, held: Check, check: Check) -> None:
        """What a check left out had read was read once more, so that it counts again. One told as ended stays so, and is a new one from now on."""
        before = self._out[held.read]
        self._out = {read: one for read, one in self._out.items() if read != held.read}
        self._change(held, read=held.read if before is not None and before.sold else check.read, spot=check.spot)
        if before is not None and not before.sold:
            self._held.append(before)

    def _here(self, key: tuple[Kind, bool], spot: Spot | None) -> Callable[[Spot | None], bool]:
        """Whether what was read in some slot is of the row in this one. Where either is not known, only when no other row of the shop is alike. A picture of which
        the page is not known can show more of them than are known; a sold one beside one for sale counts there too, since either can be the one that is known."""
        what, sold = key
        only = self._only(key) and (spot is not None or self._sight[what, sold] + self._sight[what, not sold] < 2)
        return lambda at: at == spot if None not in (at, spot) else only

    def held(self, row: Row, spot: Spot | None) -> Check | None:
        """The check of the piece in this slot, made in this visit or taken over; None where it counts as not checked. One of this very slot comes before a loose
        one, and then the one read last."""
        key = kind(row), row.sold
        here = self._here(key, spot)
        known = [held for held in self._live() if held.read not in self._out and (held.spot is not None or held.read not in self._doubted)]
        return max((held for held in [*known, *self.over.values()] if held.key == key and here(held.spot)),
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
        """As `spots`, without where the slot is and without the checks left out."""
        for _, slot, certain, row, when, held in self.spots():
            yield slot, certain, row, when, None if held is None or held.read in self._out else held

    def spots(self) -> Iterator[tuple[Spot, int, bool, Row | None, float, Check | None]]:
        """Each slot that was in sight and whose page is known: where it is, its number, whether that is certain, what it showed last (None: it was never
        read) and when, and the visit's own check that holds there, also one left out, so that its row is given no older one. Each number once: of two places of
        the bar that give the same, what was seen last.
        A page whose rows can have moved up since it was seen is left out (`_maybe`): nobody saw them where they stand now."""
        newest = {}
        for spot, (row, when) in sorted(self._rows.items(), key=lambda one: one[1][1]):
            if spot[0] not in self._maybe and (found := slot_of(spot, self.pages)) is not None:
                newest[found[0]] = spot, found, row, when
        for _, (spot, found, row, when) in sorted(newest.items()):
            yield spot, *found, row, when, next(iter(self._at(spot) if row is None else self._at(spot, (kind(row), row.sold))), None)

    def before(self, listed: Iterable[Row], began: float) -> None:
        """For a part of the own shop's visit that is finished: it lists (`listed`) what sold in it as for sale, so the piece's check and its slot say so
        too, and the next part says sold. A check that no slot shows any more stays as it is, since no later part would say that the piece sold.
        A row without a check is for sale here only when it was first seen sold once the next part `began`: of an earlier sale, on another page, the next
        part may see nothing, when the piece was cleared before that page is seen again."""
        kinds = {sold: {kind(row) for row in listed if row.sold is sold} for sold in (False, True)}
        rows = dict(self._rows)
        for held in [held for held in [*self._held, *self.over.values()] if held.sold and held not in self._gone]:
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

        def out(left: Mapping[float, Check | None]) -> dict[float, Check | None]:
            return {read: None if held is None or held.ended is not None else replace(held, sold_here=False) for read, held in left.items()}

        new._held, new._gone, new._out = on(self._held), set(on(self._gone)), out(self._out)
        new._tried, new._seen, new._rows = set(self._tried), dict(self._seen), dict(self._rows)
        new._page, new.pages, new._count, new._number = self._page, self.pages, self._count, self._number
        new.once = set(self.once)
        new._sight, new._doubted, new._beside, new._came = Counter(self._sight), set(self._doubted), dict(self._beside), dict(self._came)
        new._lengths, new._maybe = dict(self._lengths), {page: set(gone) for page, gone in self._maybe.items()}
        new._sure = on(self._sure[0]), *self._sure[1:4], set(on(self._sure[4])), out(self._sure[5])
        return new
