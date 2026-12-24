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


def moves(before: Mapping[int, tuple[Kind, bool]], length: int, rows: Sequence[Row | None], maybe: Set[int] = frozenset(), one: bool = False) -> list[dict[int, int]]:
    """Every way a page of `length` rows can have come from what it showed before (`before`): where each row that is still there stands now, below 0 on
    the page before. No way when none fits: the page is another one. `maybe`: how many rows may have been taken out on an earlier page. `one`: a later page
    says that a row may have been taken out here."""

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
        taken: list[Sequence[int]] = [range(gone) for gone in maybe if gone < length] + [(k,) for k in range(length) if one and length == PAGE]
    else:  # after a full page more rows can follow, and move up into it
        taken = [gone for many in range(1, length + 1) for gone in combinations(range(length), many)
                 if len(rows) == length - many or (length == PAGE and len(rows) > length - many > 0)]
    for gone in taken:
        places = without(gone)
        if all(fits(k, now) for k, now in places.items()):
            ways.append(places)
    fewer = max(length - len(rows), 0)
    if others and length < PAGE:  # the list ends here: rows can have been taken out and others put up after the last one, the fewest that explain it
        for many in range(fewer + 1, 2 if ways else length):
            if found := [places for places in map(without, combinations(range(length), many)) if all(fits(k, now) for k, now in places.items())]:
                return ways + found
    return ways


def kind(row: Row) -> Kind:
    return row.name, row.price, row.per_bundle


def fewest(before: Mapping[int, tuple[Kind, bool]], length: int, rows: Sequence[Row | None]) -> int:
    """How many rows were taken out or sold at least, if a page of `length` rows went from what it showed (`before`) to these."""
    def changes(way: Mapping[int, int]) -> int:
        stay = {k: now for k, now in way.items() if now >= 0}
        return length - len(stay) + sum(k in before and not before[k][1] and rows[now] is not None and rows[now].sold for k, now in stay.items())

    return min(map(changes, moves(before, length, rows)), default=length + 1)


TURNED = 2  # more changes than so many, there and back, and the page was turned while the bar was hidden and turned back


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
    since the bar was last read is undone, and the checks made since are kept as loose ones: their page is not certain."""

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
        self._came: dict[str, Kind] = {}  # and the row that stands at the end of such a page now, if one went from it: the first one of the page after it, as last seen
        self.pages: int | None = None  # how many the shop has, when known
        self._count: int | None = None  # and when that was last known
        self._number: int | None = None  # `ShopSlots.number`
        self._bar = False  # whether it was read in the last picture
        self._sight: Counter = Counter()  # how many rows of each kind the last picture showed, sold and for sale apart
        self._placed = True  # whether its page was known
        self._doubted: set[float] = set()  # the checks, by their times, that had no slot while a second row was seen that can be their piece: they are of either one
        # For a check whose slot was not certain when it was made, by its time: how many alike rows were seen then that were sold, if its piece was for sale, or
        # for sale, if it was sold. None of them is its piece
        self._beside: dict[float, int] = {}
        # The checks, by their times, that a picture without the bar speaks against, and when it did: they count for no slot, and as ended, until the bar shows
        # whether the page was only turned. And the rows of such pictures
        self._aside: dict[float, float] = {}
        self._hidden: tuple[Sequence[Row | None], ...] = ()
        self._sure = self._now()
        self.earlier: Sequence[Earlier] = ()  # what the shop's earlier visits saw, the newest first
        self.earlier_of: tuple[str, str | None] | None = None  # the title and map they were asked for with
        self.over: dict[Spot, Check] = {}  # the checks taken over from them, by the slot in which their piece stands now
        self.asked: object = None  # what that was worked out from
        self.sights: list[Earlier] = []  # what this visit's own slots showed before something in them changed: it speaks as an earlier visit does
        self.last: tuple[dict[Spot, Shown], Earlier] | None = None  # and what they showed when the bar was last read, by place too

    def _now(self) -> tuple[list[Check], set, dict, dict, set[Check], dict[float, float], tuple]:
        return list(self._held), set(self._tried), dict(self._seen), dict(self._rows), set(self._gone), self._aside, self._hidden

    def __iter__(self) -> Iterator[Check]:
        """Every check, those that ended and those taken over too."""
        return iter([*self.own, *self.over.values()])

    @property
    def own(self) -> list[Check]:
        """The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too."""
        return [held if held.sold or held.read not in self._aside else replace(held, ended=self._aside[held.read]) for held in self._held]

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
        return [held for held in self._held if held.ended is None and held not in self._gone and held.read not in self._aside]

    def _only(self, key: tuple[Kind, bool]) -> bool:
        """Whether just one row of the shop is such a one. The last picture can show more than are known, while its page is not known; then a sold row beside one for
        sale counts too, since either can be the one that is known."""
        what, sold = key
        return self._sight[key] < 2 and (self._placed or self._sight[key] + self._sight[what, not sold] < 2) and self._single(key)

    def _single(self, key: tuple[Kind, bool]) -> bool:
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
            self._held, self._tried, self._seen, self._rows, self._gone, self._aside, self._hidden = self._sure
            self._held = self._held + since
        if page is not None and self._aside:
            self._bring_back(page, rows)
        self._take_back(rows, spots)
        self._sight, self._placed = Counter((kind(row), row.sold) for row in rows if row is not None), None not in spots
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
            self._move(page, rows, now)
        elif self._page is not None:
            self._doubt_page(rows, now)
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
                if held.read in self._doubted and self._single(held.key):  # just one is left, or for sale, and nobody can say whether it is this piece
                    self._stop(held, now)
        self._bar = page is not None
        if page is not None:
            self._page = page
            self._keep()

    def _bring_back(self, page: str, rows: Sequence[Row | None]) -> None:
        """The bar shows the page again that pictures without it spoke against. Where it is as it was, and what they showed would have taken more than `TURNED`
        changes there and back, another page was in sight in them: the checks count again. While one of its rows is not read they wait; else they end."""
        length, before = self._lengths.get(page), {k: key for (at, k), key in self._seen.items() if at == page}
        as_it_was = [self._rows.get((page, k), (None,))[0] for k in range(length or 0)]
        if (length != len(rows) or self.pages == 1 or any(row is not None and before.get(k) != (kind(row), row.sold) for k, row in enumerate(rows) if k in before)
                or any(fewest(before, length, seen) + fewest({k: (kind(row), row.sold) for k, row in enumerate(seen) if row is not None}, len(seen), as_it_was) <= TURNED
                       for seen in self._hidden)):
            self._let_go(page)
        elif all(rows[k] is not None for k in before):
            back = [held for held in self._held if held.read in self._aside and held.spot is not None and held.spot[0] == page]
            self._aside = {read: when for read, when in self._aside.items() if read not in {held.read for held in back}}
            again = {(held.key, held.shows()) for held in back}  # hovered once more in between, where the page was not known
            self._held = [held for held in self._held if held.spot is not None or held.ended is not None or (held.key, held.shows()) not in again]
        if not self._aside:
            self._hidden = ()

    def _let_go(self, page: str, row: int | None = None) -> None:
        """Ends the checks of this page that were set aside, of one row where it is given."""
        for held in [held for held in self._held if held.read in self._aside and held.spot is not None and held.spot[0] == page and row in (None, held.spot[1])]:
            when = self._aside[held.read]
            self._aside = {read: at for read, at in self._aside.items() if read != held.read}
            self._stop(held, when)

    def _take_back(self, rows: Sequence[Row | None], spots: Sequence[Spot | None]) -> None:
        """Undoes the sales that one picture alone showed, where this one, the next that reads the slot, has the same row for sale. Not once another page was
        looked at, the page has another number of rows, or the sold row can have been cleared and an alike one have moved up (`_can_have_moved_up`)."""
        self.once &= set(spots)
        for row, spot in zip(rows, spots):
            if row is None or spot not in self.once:
                continue
            self.once.discard(spot)
            if (not row.sold and self._seen.get(spot) == (kind(row), True) and len(rows) == self._lengths.get(spot[0], len(rows))
                    and not self._can_have_moved_up(spot, rows)):
                self._seen[spot] = kind(row), False
                for held in self._at(spot, (kind(row), True)):
                    self._change(held, sold=False, sold_here=False)

    def _can_have_moved_up(self, spot: Spot, rows: Sequence[Row | None]) -> bool:
        """Whether these rows can be those of the page before without this one: each from there on is the one that stood below it, and the last one the first of the
        next page, where nobody knows that to be another one. Only on a page that others follow, which is full; else the page would have a row less."""
        page, k = spot
        if page == BOTTOM or self.pages == 1:
            return False
        place = slot_of((page, 0), self.pages)
        after = next((key for (at, row), key in self._seen.items() if row == 0 and at not in self._maybe and place is not None
                      and slot_of((at, 0), self.pages) == (place[0] + PAGE, True)), None)
        below = [*(self._seen.get((page, at)) for at in range(k + 1, PAGE)), after]
        return all(row is None or was is None or (was[0] == kind(row) and not (was[1] and not row.sold)) for was, row in zip(below, rows[k:]))

    def _move(self, page: str, rows: Sequence[Row | None], now: float) -> None:
        """When a piece is taken out, the rows below it move up, on the later pages too. Each check goes along with its piece, and ends where
        nobody can say where that is."""
        before = {k: key for (at, k), key in self._seen.items() if at == page}
        length, self._lengths[page] = self._lengths.get(page, len(rows)), len(rows)
        doubted, maybe, came = page in self._maybe, self._maybe.pop(page, set()), self._came.pop(page, None)
        last = None if not rows or rows[-1] is None else kind(rows[-1])
        ways = moves(before, length, rows, maybe, doubted and not maybe and (None in (came, last) or came == last))
        grown = page == BOTTOM and len(rows) > length
        if grown and len(rows) < PAGE and self._added(before, rows):
            return
        if before and (not ways or grown):  # another page; the last one grows also by a list that became shorter
            # On the first page it is no other page, but pieces that went and came: `see` ends those whose slot shows another
            changed = {k for k, key in before.items() if k >= len(rows) or (rows[k] is not None and (kind(rows[k]), rows[k].sold) != key)}
            if page == TOP:
                self._part({before[k][0] for k in changed}, now)
            self._loosen({page}, now, changed if page == TOP else frozenset())
            self._lengths[page] = len(rows)
            if not maybe:
                self._doubt_before(page)
            return
        if all(k == at for way in ways for k, at in way.items()) and len(rows) >= length:  # nothing moved
            self._part({key for k, (key, _) in before.items() if any(k not in way for way in ways)}, now)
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
                else:
                    self._stop(held, now)
        self._part({key for k, (key, _) in before.items() if (place := to.get(k)) is None or (place < 0 and page == TOP)}, now)
        self._forget(page)

    def _stop(self, held: Check, now: float) -> None:
        """No row has this check any more. That of a sold piece stays as it is."""
        if held.sold:
            self._gone.add(held)
        else:
            self._change(held, ended=now)

    def _part(self, kinds: Set[Kind], now: float) -> None:
        """Ends the checks without a slot of these kinds: such a row went from its place, or can have gone, and it may be the one that was hovered."""
        for held in self._at(None):
            if held.key[0] in kinds:
                self._stop(held, now)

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

    def _doubt_page(self, rows: Sequence[Row | None], now: float) -> None:
        """The bar is hidden, so these can be the rows of the page before, changed. Then a check there stays only where its piece is in its slot in every way that
        explains them, or is the only one of its kind and can be where such a row stands. The others are set aside, until the bar shows another page or this one as it
        was (`_bring_back`). One without a slot is doubted already."""
        before = {k: key for (at, k), key in self._seen.items() if at == self._page}
        length = self._lengths.get(self._page, len(rows))
        if fewest(before, length, rows) > TURNED:
            return
        ways = moves(before, length, rows)
        kinds = Counter(key for key, _ in before.values())
        for held in self._live():
            if held.spot is None or held.spot[0] != self._page or not ways:
                continue
            can = {way.get(held.spot[1]) for way in ways}
            stands = {k for k, row in enumerate(rows) if row is not None and kind(row) == held.key[0]}
            if can != {held.spot[1]} and (kinds[held.key[0]] > 1 or len(stands) > 1 or not stands <= can):
                self._aside = {**self._aside, held.read: now}
        if self._aside and (len(rows) != self._lengths.get(self._page) or any(row is not None and before.get(k) not in (None, (kind(row), row.sold)) for k, row in enumerate(rows))):
            self._hidden += tuple(rows),

    def _doubt_before(self, page: str, first: Kind | None = None) -> None:
        """Rows went from the top of this page, `first` the first of them, and nobody saw why: they can stand on the pages before it, which are not known until they
        are seen again."""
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
            else:
                self._stop(held, now)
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
        if spot is not None:
            self._let_go(*spot)
        for held in [] if spot is None else self._at(spot, key) + (self._at(None, key) if self._only(key) and loose is None else []):
            self._change(held, ended=check.read)
        if loose is not None:
            self._change(loose, spot=spot)
        else:
            self._held.append(check)
            what, sold = key
            if not self._bar:
                self._beside[check.read] = max(self._sight[what, not sold], sum(shown == (what, not sold) for shown in self._seen.values()))
            self._doubt_alike()

    def _here(self, key: tuple[Kind, bool], spot: Spot | None) -> Callable[[Spot | None], bool]:
        """Whether what was read in some slot is of the row in this one. Where either is not known, only when no other row of the shop is alike."""
        only = self._only(key)
        return lambda at: at == spot if None not in (at, spot) else only

    def held(self, row: Row, spot: Spot | None) -> Check | None:
        """The check of the piece in this slot, made in this visit or taken over; None where it counts as not checked. One of this very slot comes before a loose
        one, and then the one read last."""
        key = kind(row), row.sold
        here = self._here(key, spot)
        known = [held for held in self._live() if held.spot is not None or held.read not in self._doubted]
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
        new._tried, new._seen, new._rows = set(self._tried), dict(self._seen), dict(self._rows)
        new._page, new.pages, new._count, new._number = self._page, self.pages, self._count, self._number
        new.once = set(self.once)
        new._placed, new._sight, new._doubted, new._beside = self._placed, Counter(self._sight), set(self._doubted), dict(self._beside)
        new._aside, new._hidden = self._aside, self._hidden
        new._lengths, new._maybe = dict(self._lengths), {page: set(gone) for page, gone in self._maybe.items()}
        new._came = dict(self._came)
        new._sure = on(self._sure[0]), *self._sure[1:4], set(on(self._sure[4])), *self._sure[5:]
        return new
