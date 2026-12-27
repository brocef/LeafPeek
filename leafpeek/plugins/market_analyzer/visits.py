"""Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and
the sales since the same shop's previous visit (the work item's spec has the rules and where they come from).

The player's own shop stays open for long stretches, so its visit is cut into parts while it is open: each part is a
visit record of its own, compared with the part before it. The visit keeps a top view, the rows of the list's first
places as two pictures in a row showing the first row read them alike, place by place. A cut happens only when that
view changes: a picture at the top shows a change, and the next such picture shows the same change, with every changed
place read in both. No reading from a single picture enters the view or the rows a part is compared by (work item
2026-12-08-market-analyzer-compare-the-player-s-own-shop-while-it-stays-open-so-its-sales-are-recorded).
A picture in which the changed row is not read, since a description lies over it, says nothing about it: what was seen of the row
waits for the next picture that reads it.

A list too short to scroll is in sight whole, so its places after the last row are known to be empty (`PAST_END`). A row put in
there joins the visit and ends nothing. A row taken out moves the rows below it up, which can look like a sale when some of them
are covered; what a row taken out explains as well is never counted as a sale (`rows_moved_up`).

A row of the own shop is known through its counts (`Stack`): its stock is believed only to fall, so a count no higher than the row's
newest one is the same row, sold from, and a part lists the row once, at the count it had first. Where the belief is wrong, because
the player added to a stack of an open shop, the row is listed once too often (`Rows.unsure`).

Sales are found by the places of the rows (`sold_since`, `slot_sales`), from what each place surely showed last in the one visit to what it showed last in the next. The listed rows
decide only against a record of an older LeafPeek that has no places (`compare`), and give an item's old price (work item
2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not).

The own shop's button "Open Store" (`own_open` of the reader's value) says whether the shop is open or still being stocked, when nobody can buy. A visit being
stocked (`Visit.stocking`) is kept in memory and has no record; only that the shop is being stocked is stored, so that the next visit of it is taken for its opening,
however long after (`Visits.stocked`). Its record begins with the opening (`Visit.opens`), which forgets every row read before it: a count
from then can be old, and would look like a sale. What the whole list had is known all the same where every page was followed (`stocking.Listed`), and then the record
lists it. What is seen to be sold in the first part counts there, place by place (`Visit.watches`). While the button does not read, no rows are taken for a minute (`UNREAD`): the shop can be another one, being
stocked. Then it is recorded all the same, or a covered button would leave a whole evening out (work item
2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open)."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Callable, Collection, Container, Mapping
from dataclasses import dataclass, field, replace
from typing import Any, NamedTuple

from leafpeek.builtin.player_shop import ROWS, SCROLL_END
from leafpeek.helpers.shop_slots import BOTTOM, TOP
from leafpeek.plugin import same_name
from leafpeek.plugins.market_analyzer.checks import Checks, Spot, same_page
from leafpeek.plugins.market_analyzer.slot_sales import Place, Sight, sold_between
from leafpeek.plugins.market_analyzer.stacks import priced_as, whole_stack
from leafpeek.plugins.market_analyzer.stocking import Listed, Page, page_of
from leafpeek.plugins.market_analyzer.worlds import counts_for

# Seconds without the shop window that end a visit. But one picture without it ends none, however late the next one comes: that one may show it again.
GONE = 2.0
WRITE_EVERY = 10.0  # seconds between rewrites of an open visit
JOIN = 60.0  # seconds within which the same shop seen again continues its visit
UNREAD = 60.0  # seconds for which the own shop's rows wait for the button "Open Store" to read; then the shop is taken to be open
UNPLACED = 500  # visits without a channel that are remembered, in case it is read later
LONGEST = 300.0  # but not a visit that began this long ago, so looking in again and again does not make one endless visit
SAME, IN_PLACE, OTHERWISE = "same", "changed in place", "changed otherwise"  # a picture at the top of a list, against the last


@dataclass(frozen=True)
class Row:
    """What a row of a player's shop shows. Rows that show the same are counted, not told apart."""
    name: str
    id: int | None
    category: str
    price: int  # for a bundle
    per_bundle: int  # as the row says; of a stack of throwing stars, how many it holds
    count: int  # bundles in stock
    sold: bool

    @property
    def bundle(self) -> int:
        """How many the price is for, where one is what can be bought (`stacks`)."""
        return priced_as(self.id, self.per_bundle)

    @property
    def each(self) -> float:
        return self.price / self.bundle

    @property
    def kind(self) -> tuple[str, int, int]:
        """What stays the same in a row while it is in the shop. A stack of throwing stars that was sold can still say how many it held,
        or say 1 or another number."""
        return self.name, self.price, self.bundle

    @property
    def shows(self) -> tuple:
        return self.name, self.price, self.per_bundle, self.count, self.sold

    @property
    def left(self) -> tuple[bool, int]:
        """What is left of it, to be compared: a sold one has the least."""
        return not self.sold, self.count

    @property
    def items(self) -> int:
        """How many a row for sale has in stock. A whole stack is one, whatever number stands on its picture."""
        return 1 if whole_stack(self.id) else self.count * self.per_bundle


@dataclass(frozen=True)
class Sale:
    name: str
    id: int | None
    category: str
    each: float
    items: int
    time: float | None = None  # when it was seen; None: since the visit before, so the sale has the time at which its own visit began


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
    """Whether a shop is the player's own: its seller is the character's name (`player`, as `character_name_folded` gives
    it), compared by `leafpeek.plugin.same_name`. None when either name is not known."""
    return same_name(seller, player)


def is_shop(shop: tuple[str, str | None], visit: Visit) -> bool:
    """Whether a shop, by its seller and server, can be this visit's: a server that is not known can be any."""
    return shop[0] == visit.seller and (shop[1] == visit.server or None in (shop[1], visit.server))


def _page(value: Mapping[str, Any]) -> Page | None:
    return page_of(value.get("first_row_visible"), value.get("last_row_visible"), value.get("scroll_position"))


def rows_of(value: Mapping[str, Any]) -> list[Row]:
    """The readable rows of a `player_shop` value."""
    return [row for raw in value.get("rows") or () if (row := row_of(raw)) is not None]


Picture = list  # the rows of one picture place by place, each a Row or None where it is not read
PAST_END = Row("", None, "", 0, 1, 0, False)  # in a picture's place: known to be empty, past the last row of a list in sight whole


def places_of(value: Mapping[str, Any]) -> Picture:
    """The places of a picture that shows the list's first row. When it shows the last one too, the list is in sight whole, and the
    places after its rows were read as empty. Otherwise nothing is said of them."""
    picture: Picture = [row_of(raw) for raw in value.get("rows") or ()]
    return picture + [PAST_END] * (ROWS - len(picture)) if value.get("last_row_visible") is True else picture


def change(before: Picture | None, now: Picture) -> str:
    """How a picture showing the list's first row differs from an earlier one, over the places read in both: SAME, IN_PLACE
    (every place the same item at the same price and bundle, and as many places, but a count or sold mark differs) or
    OTHERWISE (another item, price or bundle at a place, or another number of places). Nothing before is the same, and a row
    put in at an empty place past the end changes nothing that was there."""
    if before is None:
        return SAME
    if len(before) != len(now):
        return OTHERWISE
    found = SAME
    for old, new in zip(before, now):
        if old is None or new is None or old is PAST_END:
            continue
        if _kind(old) != _kind(new):
            return OTHERWISE
        if _shows(old) != _shows(new):
            found = IN_PLACE
    return found


def _shows(row: Row) -> tuple:
    return row.shows


def _kind(row: Row) -> tuple:
    return row.kind


def rows_moved_up(before: Picture, now: Picture, several: Container[tuple] = ()) -> bool:
    """Whether rows taken out of the list, with the rows below them moved up, explain every place that shows something else than
    before. A place not read, then or now, rules nothing out. A change is explained only by a row known to have been below, or, in
    the last places in view, by a row from below the view: one of an item, price and bundle of which the visit saw `several` rows."""
    def explained(at: int, first: int, gone: int) -> bool:
        old, new = before[at], now[at]
        if new is None:
            return True
        if at >= first and at + gone >= len(before):  # what came here was below the view
            return old is None or _shows(old) == _shows(new) or _kind(old) in several
        was = old if at < first else before[at + gone]
        return was is None and (old is None or _shows(old) == _shows(new)) or was is not None and _shows(was) == _shows(new)

    return any(all(explained(at, first, gone) for at in range(len(before)))
               for first in range(len(before)) for gone in range(1, max(len(before) - first, 2)))  # at the last place, one row gone


def news(top: Picture | None, now: Picture) -> bool:
    """Whether a picture at the top reads anything the top view does not hold: a place showing other than the view, a
    place the view has never taken, or another number of places. A place it does not read is no news."""
    if top is None or len(top) != len(now):
        return True
    return any(new is not None and (old is None or _shows(old) != _shows(new)) for old, new in zip(top, now))


def confirmed(top: Picture | None, held: Picture, now: Picture) -> Picture | None:
    """The top view as two pictures in a row at the top, `held` and then `now`, leave it, or None when they do not agree.

    A place read in both takes that reading, and the two must show the same there. A place read in only one keeps what
    the view holds; but if the view holds a row there and that one picture shows otherwise, the change is not confirmed
    (None), since a change must be read in both. So a change seen in one picture with another place covered, and another
    change seen in the next with the first place covered, is not one change seen twice; and a place never read before
    takes its first reading only when two pictures in a row show it. With no view, or another number of places than it,
    no place is known: only places read in both are taken."""
    if len(held) != len(now):
        return None
    known = top is not None and len(top) == len(now)
    view: Picture = []
    for i, (old, new) in enumerate(zip(held, now)):
        before = top[i] if known else None
        if old is not None and new is not None:
            if _shows(old) != _shows(new):
                return None
            view.append(new)
        elif before is not None and any(r is not None and _shows(r) != _shows(before) for r in (old, new)):
            return None
        else:
            view.append(before)
    return view


def filled(picture: Picture, other: Picture) -> Picture:
    """The picture, with what `other` reads at the places that it does not. Both have as many places."""
    return [old if new is None else new for new, old in zip(picture, other)]


class Waiting(NamedTuple):
    """Rows read and not confirmed yet, place by place, each with the time since when it was read so. Two that are put together have as many places."""
    rows: Picture
    since: list[float]

    def over(self, older: Waiting | None) -> Waiting:
        """With what `older` reads at the places that this one does not. A row that both read alike is as old as in `older`."""
        if older is None:
            return self
        keep = [new is None or old is not None and _shows(old) == _shows(new) for new, old in zip(self.rows, older.rows)]
        return Waiting(filled(self.rows, older.rows), [old if kept else new for kept, new, old in zip(keep, self.since, older.since)])

    def at(self, picture: Picture) -> Waiting:
        """Only what lies at the places that the picture reads."""
        return Waiting([None if new is None else row for row, new in zip(self.rows, picture)], self.since)

    def without(self, picture: Picture, top: Picture | None) -> Waiting | None:
        """Only what lies at the places that the picture does not read, or None when that is no news for the view."""
        rest = [row if new is None else None for row, new in zip(self.rows, picture)]
        return Waiting(rest, self.since) if any(row is not None for row in rest) and news(top, rest) else None

    def began(self, top: Picture, view: Picture) -> float:
        """When the first of the changes between two views was read: of the rows that the old one knew, or of all when their number is another."""
        if len(top) != len(view):
            return min(self.since)
        return min(since for old, new, since in zip(top, view, self.since)
                   if old is not None and new is not None and old is not PAST_END and _shows(old) != _shows(new))


def own_shop(visit: Visit) -> bool:
    """The visits cut into parts while open: the player's own shop, once the character's name says so."""
    return visit.own is True


@dataclass
class Stack:
    """One row of the own shop's list, through the counts seen of it."""
    first: Row
    newest: Row


def _left(row: Row) -> tuple[bool, int]:
    return row.left


def _sold_from(row: Row, was: Row) -> bool:
    """Whether a row can be an earlier one that some were sold from since, or nothing. From a whole stack only all can be: one with fewer is another."""
    return _left(row) <= _left(was) and (row.sold or row.count == was.count or not whole_stack(row.id))


class Watched:
    """What is seen to be sold from the pages in sight, place by place, whatever is known of the other pages: a row whose count falls while its page stays as it
    is. Each count is taken once two pictures that read the row show it."""

    def __init__(self) -> None:
        self.sales: dict[tuple, Sale] = {}  # by item, price and bundle
        self._pages: dict[int, tuple[Picture, Picture]] = {}  # by where the scroll bar stood: the rows taken so far, and those read last

    def take(self, picture: Picture, page: Page | None, now: float, several: Container[tuple], counts: bool) -> None:
        """`several`: the items, prices and bundles of which the shop has more than one row, so that one can have come in another's place. `counts` is False while the
        whole list says what was sold: then the rows are only followed."""
        if page is None:
            return
        ends = page.last and (not picture or picture[-1] is not None)
        read = picture + [PAST_END if ends else None] * (ROWS - len(picture))
        before, last = self._pages.get(page.position, ([None] * ROWS, [None] * ROWS))
        taken = [new if new is not None and any(old is not None and old.shows == new.shows for old in olds) else None for new, *olds in zip(read, before, last)]
        both = [(old, new) for old, new in zip(before, taken) if old is not None and new is not None]
        if any(old.kind != new.kind or _left(new) > _left(old) for old, new in both):  # the page is another one now
            before = taken
        elif any(old.shows != new.shows for old, new in both):
            if not rows_moved_up(before, taken, several):
                for old, new in both if counts else ():
                    self.add(old, new, now)
            elif not rows_moved_up(before, filled(taken, before), several):  # the places not read decide it
                taken = [None] * ROWS
        self._pages[page.position] = filled(taken, before), filled(read, last)

    def add(self, old: Row, new: Row, now: float) -> None:
        """What was sold when a row shows less than before. A whole stack is left to the comparison with the next part, since a sale of one needs a sold row beside it
        in its record (`Store.sales`)."""
        if (items := old.items - (0 if new.sold else new.items)) > 0 and not old.sold and not whole_stack(old.id):
            before = self.sales.get(old.kind)
            self.sales[old.kind] = Sale(old.name, old.id, old.category, old.each, items + (before.items if before else 0), now)

    def page(self, position: int) -> Picture:
        """The rows of a page as they were taken last."""
        return self._pages.get(position, ([], []))[0]


class Rows(Counter):
    """The rows of a part of the own shop's visit. `unsure` holds each item, with its price for one, of which the part holds more
    rows than any one picture showed: the player may have added to a stack, which then looks like two."""
    unsure: frozenset[tuple[str, float]] = frozenset()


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
    top: Picture | None = None  # the top view: the rows of the list's first places, each read alike in two pictures in a row
    held: Waiting | None = None  # a picture at the top with news for the view, until confirmed
    earlier: Waiting | None = None  # what was read, and not confirmed, at the places that `held` does not read
    last: Counter = field(default_factory=Counter)  # the rows read in the visit's newest picture
    stacks: list[Stack] = field(default_factory=list)  # the rows read alike in two pictures in a row, each known through its counts
    order: dict[Row, None] = field(default_factory=dict)  # every row so read, as first seen: the order in which they are stored
    together: Counter = field(default_factory=Counter)  # the most rows of an item, price and bundle that one picture showed
    parted: bool = False  # whether it is cut into parts while open, from the first picture that said so
    compared: bool = True  # False for a part begun by a change otherwise, which records no sales against the part before
    checks: Checks = field(default_factory=Checks)  # the pieces of equipment read under the mouse
    began: float | None = None  # when the first picture of it was taken, on the pictures' own clock
    first: float | None = None  # when the first of the own shop's parts that this one follows began, if there are any: it has places as they saw them
    length: int | None = None  # how many rows the whole list had when this part of the own shop began, where that is known: the rows after these were put up since
    taken: bool = True  # whether the rows of the last picture were taken; not while the own shop's button does not read
    recorded: bool = True  # False for the own shop while it is being stocked, or while its button has not read yet: nothing of it is written
    stocking: bool = False  # the own shop, not open yet
    opened: bool = False  # the first part since the opening, which is not compared with the shop before it, and counts what is seen to be sold in it itself
    orange: bool = False  # whether the button said once, and not twice yet, that a recorded shop is being stocked
    missed: bool = False  # the own shop, stocked before this visit as the store said only later: its opening was not seen
    shut: float | None = None  # when the own shop was last known to be stocked still: it opened after that
    before: Counter = field(default_factory=Counter)  # what another LeafPeek had seen sold since the opening, when this one first saw the shop open (`Store._shared`)
    unread: float | None = None  # since when the button does not read
    stocked: dict[Spot, Row] = field(default_factory=dict)  # the rows that the list had at the opening, each until its place reads as another item
    listed: Listed = field(default_factory=Listed)  # the whole list, while it is stocked and in the first part since the opening
    certain: Picture | None = None  # in that part: the rows of the whole list, while all are known with their counts
    watched: Watched = field(default_factory=Watched)  # and what was seen to be sold in it

    @property
    def own(self) -> bool | None:
        """Whether it is the player's own shop, worked out each time the visit is written, since the character's name may be
        read only after the visit began."""
        return own(self.seller, self.player)

    def opens(self, now: float) -> None:
        """The shop was stocked and is open now: its record begins here, and nothing read before is compared with what comes. The hovers' checks stay."""
        self.stocking, self.recorded, self.opened, self.compared = False, True, True, True
        self.started, self.written = now, float("-inf")  # written at once, so that a crash leaves a record to compare the next visit with
        self.stocked = {spot: row for spot, (row, _) in self.checks.last_read().items()}
        self.checks.opened()
        self.top = self.held = self.earlier = None
        self.rows, self.last, self.together, self.stacks, self.order = Counter(), Counter(), Counter(), [], {}
        self.certain = None

    def follows(self, value: Mapping[str, Any]) -> None:
        """Takes in what a picture shows of the whole list, while the shop is stocked and in the first part since the opening."""
        if self.stocking or self.opened:
            self.listed.take([row_of(raw) for raw in value.get("rows") or ()], _page(value), self.stocking)

    def watches(self, value: Mapping[str, Any], now: float) -> None:
        """Counts what a picture of the first part since the opening shows to be sold: from the whole list, or else from the page in sight."""
        if not self.opened:
            return
        several = {kind for kind, times in (Counter(map(_kind, self.stocked.values())) | self.together).items() if times > 1}
        self.watched.take([row_of(raw) for raw in value.get("rows") or ()], _page(value), now, several, self.certain is None)
        rows = self.listed.known()
        if rows is None:
            self.certain = None
        elif self.listed.certain() and rows != self.certain:
            self._sold_from_list(rows, now)

    def _sold_from_list(self, rows: Picture, now: float) -> None:
        """The whole list may show something else than before. The change is on one page, since a picture shows no more."""
        was, self.certain = self.certain, rows
        if was is None or list(map(_kind, was)) != list(map(_kind, rows)):  # a row was taken out
            return
        rows = self.certain = [old if whole_stack(old.id) else new for old, new in zip(was, rows)]  # those are left to the next part (`Watched.add`)
        if rows == was:
            return
        page = next(k for k, (old, new) in enumerate(zip(was, rows)) if old != new) // ROWS
        if rows_moved_up(was, [row if k // ROWS == page else None for k, row in enumerate(rows)]):  # perhaps no sale: then the other pages are not as they were
            self.listed.forget()
            self.certain = None
            return
        for old, new in zip(was, rows):
            self.watched.add(old, new, now)

    def counted(self, view: Picture) -> Picture:
        """The top view that the next part begins with, at the counts down to which this part counted the sales itself: they would be counted once more."""
        if not self.opened:
            return view
        taken = self.watched.page(0) if self.certain is None else self.certain
        less = {k: new for k, (old, new) in enumerate(zip(view, taken)) if old is not None and new is not None and _kind(old) == _kind(new) and _left(new) < _left(old)}
        return [less.get(k, row) for k, row in enumerate(view)]

    def seen_sold(self) -> list[Sale]:
        """The sales of the first part since the opening: all that was seen to be sold in it. The next part is compared with what was left then (`_places`)."""
        return list(self.watched.sales.values())

    def _places(self) -> dict[int, tuple[Spot, Row | None, bool]]:
        """What each slot surely showed last, by its number: where it is, its row, and whether the count is known. In the first part since the opening each has the count down to which
        its sales were counted there, and while the whole list is known, all of it is. A stack of throwing stars that was sold in it is still for sale: the next part counts it, since the record of the sale needs the sold row."""
        if self.opened and self.certain is not None:
            last = (len(self.certain) - 1) // ROWS
            pages = [TOP if page == 0 else BOTTOM if page == last else str(round(page * SCROLL_END / last)) for page in range(last + 1)]
            return {k + 1: ((pages[k // ROWS], k % ROWS), row, True) for k, row in enumerate(self.certain)}
        found = {}
        for number, (spot, firm) in self.checks.firm().items():
            row, counted = (firm.row, firm.counted) if firm is not None else (None, False)
            if self.opened and row is not None:
                at = 0 if spot[0] == TOP else SCROLL_END if spot[0] == BOTTOM else int(spot[0])
                rows = self.watched.page(at)
                known = rows[spot[1]] if spot[1] < len(rows) else None
                if known is not None and known is not PAST_END and known.kind == row.kind and (not counted or known.left < row.left):
                    row, counted = known, True
                if row.sold and whole_stack(row.id) and not self.before:  # else it can be among what another LeafPeek saw sold before this one looked
                    row = replace(row, sold=False)
                if self.before and not counted:  # so can what is gone from this place since it was seen while the shop was stocked
                    row = None
            found[number] = spot, row, counted
        return found

    def sight(self, doubtful: Collection[str] = ()) -> Sight:
        """The shop as the visit surely saw it last, by which it is compared with others (`slot_sales`). No places when none is known. `doubtful`: pages of which nothing is known, for this comparison."""
        pages = self.checks.pages
        if self.opened and self.certain is not None and len(self.certain) not in range(ROWS + 1, 2 * ROWS + 1):  # of two pages nobody knows that no other lies between them
            pages = max(1, -(-len(self.certain) // ROWS))
        found = {number: (spot, None if spot[0] in doubtful else row, counted) for number, (spot, row, counted) in self._places().items()}
        if (first := self._last_twice(found, pages)) is not None:
            found, pages = {number if number <= ROWS else number - first + ROWS: one for number, one in found.items() if number <= ROWS or number > first}, None
        places = {number: row and Place(row.kind, row.count if counted else None, row.sold, whole_stack(row.id)) for number, (_, row, counted) in found.items()}
        last = [number for number in places if number > ROWS * ((pages or 2) - 1)]
        if last and not any(places[number] for number in last):  # nothing is known of the last page since a row may have gone: not how many rows it has, and not that it is still there
            places = {number: place for number, place in places.items() if number not in last}
            if not any(place for number, place in places.items() if number > ROWS):  # a page between that was seen since would say that it is
                pages = None
        return Sight(places if any(places.values()) else {}, pages)

    def _last_twice(self, found: Mapping[int, tuple[Spot, Row | None, bool]], pages: int | None) -> int | None:
        """Where the last page begins, when it can be one that was seen between the others until then: 13 rows are 12 once one is taken out, and the second page is the last. Its rows
        then stand at the last places of a list of which nobody knows the length."""
        if pages is None or pages < 3 or self.opened and self.certain is not None:
            return None
        read, first = self.checks.last_read(), ROWS * (pages - 1)
        last = [found.get(first + k) for k in range(1, ROWS + 1)]
        if None in last or last[0][0][0] != BOTTOM:
            return None
        when = [read[spot][1] for spot, _, _ in last if spot in read]
        for page in range(1, pages - 1):
            then = [found.get(ROWS * page + k) for k in range(1, ROWS + 1)]
            seen = [read[one[0]][1] for one in then if one is not None and one[0] in read]
            if when and seen and max(seen) < max(when) and same_page([one[1] for one in last], [one and one[1] for one in then]):
                return first
        return None

    def list_stocked(self) -> None:
        """In the first part since the opening, lists the whole shop as it is now, where that is known. Else it lists each item of which the part did not surely
        read every row once more, 0 times and with none in stock. All were read when the whole list is known and has no more of them than the part. So the price of a row that the shop opened with is known, though it was not read since,
        and no sale of the item is counted against this part (`compare`): its other row, seen for the first time, would pass for the one that was read, sold from."""
        if not self.opened:
            return
        if self.certain is not None:
            self.rows.clear()
            self.rows.update(self.certain)
            return
        there, shows = self.listed.known(), self.checks.last_read()
        self.stocked = {spot: row for spot, row in self.stocked.items() if spot in shows and _kind(shows[spot][0]) == _kind(row)}
        read, rows = Counter(), {_kind(row): row for row in self.stocked.values()}
        for row, times in list(self.rows.items()):
            read[_kind(row)] += times
            if times:
                rows[_kind(row)] = row
            else:
                del self.rows[row]
        listed = Counter(map(_kind, there or ()))
        for kind, row in rows.items():
            if there is None or listed[kind] > read[kind]:
                self.rows[replace(row, count=0, sold=False)] = 0

    def add(self, rows: Counter) -> None:
        for row, times in rows.items():
            self.rows[row] = max(self.rows[row], times)

    def match(self, rows: Counter) -> None:
        """Gives the rows read in one picture to the stacks, the highest count first, each to another stack. A count no higher than
        a stack's newest is that stack, sold from; of several such stacks, the one with the least left. Any other count is a stack
        of its own. If it is no higher than some stack's first count, it is that stack, seen again: the lower count taken for it
        meanwhile was another's."""
        free = list(self.stacks)
        self.order.update(dict.fromkeys(rows))
        for kind, times in Counter(_kind(row) for row in rows.elements()).items():
            self.together[kind] = max(self.together[kind], times)
        for row in sorted(rows.elements(), key=_left, reverse=True):
            same = [s for s in free if _kind(s.first) == _kind(row)]
            found = min((s for s in same if _sold_from(row, s.newest)), key=lambda s: _left(s.newest), default=None)
            if found is None:
                found = min((s for s in same if _sold_from(row, s.first)), key=lambda s: _left(s.newest), default=None)
                if found is not None:
                    other = Stack(found.newest, found.newest)
                    self.stacks.append(other)
                    free.append(other)  # this picture may show it too
                else:
                    found = Stack(row, row)
                    self.stacks.append(found)
            found.newest = row
            free = [s for s in free if s is not found]

    def gathered(self) -> Rows:
        """Each stack once, at its first count, which the next part's is compared with."""
        held = Counter(stack.first for stack in self.stacks)
        rows = Rows({row: held[row] for row in self.order if row in held})
        rows.unsure = frozenset((name, price / bundle) for (name, price, bundle), times in self.kinds().items() if times > self.together[name, price, bundle])
        return rows

    def kinds(self) -> Counter:
        """How many rows the part holds of each item, price and bundle."""
        return Counter(_kind(stack.first) for stack in self.stacks)


class Visits:
    """Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends.

    A shop seen again within `JOIN` seconds of the end of its visit continues that visit, so a visit split in two (its
    window hidden for a moment, or another shop looked at in between) is not compared with its own first half; but only
    while the visit began less than `LONGEST` seconds ago, or a shop looked into every minute would never be compared. One being stocked goes on however old it is.

    `parted` says which visits are cut into parts while open (by default the player's own shop), and `known` in which worlds a seller was seen before.

    A visit takes the world, its `server`, when it begins or when that becomes known, and keeps it. Neither learning nor losing it ends the visit; only
    another world does. It takes the channel in the same way, but a shop that was out of sight takes what is known when it is seen again, also nothing: the player can have
    changed the channel meanwhile. A channel that is read later goes to the visits before it with `place`."""

    def __init__(self, parted: Callable[[Visit], bool] = own_shop, known: Callable[[str], Collection[str]] = lambda seller: ()) -> None:
        self.parted, self.known = parted, known
        self.open: Visit | None = None
        self.ended: dict[tuple[str, str | None], Visit] = {}  # each shop's last ended visit, by seller and server, as it had it at its end
        self.stocked: set[tuple[str, str | None]] = set()  # the shops, by seller and server, that were seen being stocked and not seen open since, however long ago
        self.shut: dict[tuple[str, str | None], float] = {}  # and when each was last known to be
        self.unplaced: deque[Visit] = deque(maxlen=UNPLACED)  # those that began without a channel, the newest last
        self._shown: float | None = None  # when the picture was taken in which the open visit's shop was last seen
        self._unseen: float | None = None  # since when it is out of sight
        self._missing: float | None = None  # when the first picture without it was taken

    def told(self, stocked: Collection[tuple[str, str | None]], now: float) -> None:
        """The shops that the store has as being stocked when it is opened."""
        self.stocked |= set(stocked)
        for shop in stocked:
            self.shut.setdefault(shop, now)

    def told_late(self, stocked: Collection[tuple[str, str | None]], waiting: Collection[Visit], now: float) -> None:
        """The shops that the store has as being stocked, known only now since the database was locked. The first visit of such a shop since then is no other than its
        opening, so what sold in it is not compared with the shop before. `waiting`: the visits to write, the oldest first."""
        for shop in stocked:
            visit = next((v for v in waiting if is_shop(shop, v)), None)
            if visit is None and self.open is not None and is_shop(shop, self.open):
                visit = self.open
            if visit is None or visit.stocking or (visit is self.open and not visit.recorded):
                self.told([shop], now)  # not seen since, or not seen open
                if visit is not None and visit.own is not False:
                    visit.stocking = True
            elif not visit.opened:
                visit.missed, visit.compared = True, False

    def _end(self, out: list[tuple[Visit, bool]]) -> None:
        out.append((self.open, True))
        self.ended[(self.open.seller, self.open.server)] = self.open
        self.open = None

    def _begin(self, value: Mapping[str, Any], context: Mapping[str, Any], now: float, picture: float | None) -> Visit:
        self.open = Visit(value["seller"], value.get("title") or "", context.get("server"), context.get("channel"), context.get("map"), now, now,
                          player=context.get("character"), began=picture)
        self.unplaced.extend([self.open] if self.open.channel is None else [])
        return self.open

    def _open(self, visit: Visit, now: float) -> None:
        visit.opens(now)
        visit.shut = max((last for shop, last in self.shut.items() if is_shop(shop, visit)), default=None)
        self.stocked = {shop for shop in self.stocked if not is_shop(shop, visit)}
        self.shut = {shop: last for shop, last in self.shut.items() if not is_shop(shop, visit)}

    def _button(self, value: Mapping[str, Any], context: Mapping[str, Any], now: float, picture: float | None, new: bool,
                out: list[tuple[Visit, bool]]) -> Visit | None:
        """What the button "Open Store" says of the open visit, which can be another one afterwards; None while the picture's rows are not to be taken. One grey
        reading opens the shop, since grey and orange are never mixed up. Orange in a recorded shop is another shop, and asked for twice, since it cuts a record."""
        visit = self.open
        if visit.own is False or "own_open" not in value:  # another player's shop, or a LeafPeek that does not read the button
            visit.stocking, visit.recorded = False, True
            return visit
        if new and any(is_shop(shop, visit) for shop in self.stocked):  # it can only be the opening that was missed
            visit.stocking, visit.recorded = True, False
        says = value["own_open"]
        if says is None:
            if visit.own is None and not visit.stocking:  # most likely another player's
                return visit
            visit.unread = now if visit.unread is None else visit.unread
            if now - visit.unread < UNREAD:
                visit.recorded = visit.recorded and not new
                return None
            if visit.stocking:
                self._open(visit, now)
            visit.recorded = True
            return visit
        visit.unread = None
        if says:
            if visit.stocking:
                self._open(visit, now)
            visit.recorded, visit.orange = True, False
        elif new or not visit.recorded:
            visit.stocking, visit.recorded = True, False
        elif not visit.orange:
            visit.orange = True
            return None
        else:  # its record stays as it is, and the new shop does not go on with it
            self._end(out)
            visit = self._begin(value, context, now, picture)
            visit.stocking, visit.recorded = True, False
        if visit.stocking:
            self.stocked.add((visit.seller, visit.server))
            self.shut[visit.seller, visit.server] = visit.shut = now
        return visit

    def _again(self, seller: str, server: str | None) -> tuple[str, str | None]:
        """The key in `ended` of the visit that this shop goes on with, if it is there: of the same seller, where both count for the same world, or both for none."""
        others = [world for name, world in self.ended if name == seller and world != server]
        if not others or (seller, server) in self.ended:
            return seller, server
        known = {*self.known(seller), *others, server} - {None}
        return seller, next((world for world in others if counts_for(world, known) == counts_for(server, known)), server)

    def place(self, server: str | None, channel: int, since: float) -> list[Visit]:
        """Gives the visits that began since the channel can last have changed the one that was read now, and says which they are. The others can no longer be told."""
        found = [v for v in self.unplaced if v.channel is None and v.began is not None and v.began >= since and v.server in (None, server)]
        self.unplaced.clear()
        for visit in found:
            visit.channel = channel
        return found

    def still(self, now: float, picture: float | None = None) -> None:
        """The last picture was sent again: the open visit's shop is still in view, and nothing new was read."""
        if self.open is not None:
            self.open.seen, self._shown, self._unseen, self._missing = now, picture, None, None

    def see(self, value: Mapping[str, Any] | None, context: Mapping[str, Any], now: float, picture: float | None = None) -> list[tuple[Visit, bool]]:
        """The visits to write now, each with whether it has ended. `value` is `player_shop` when its window is seen; `context`
        has the `server`, `channel`, `map` and `character` (the character's name) where they are known. `picture` is when the newest picture was taken,
        also one sent again, by which two are told apart: None when none comes, and then `GONE` alone ends a visit."""
        out: list[tuple[Visit, bool]] = []
        seller = value and value.get("seller")
        if seller:
            server = context.get("server")
            if self.open is not None and (self.open.seller != seller or None not in (self.open.server, server) and self.open.server != server):  # another shop at once
                self._end(out)
            in_sight, new = self.open is not None and self._unseen is None, False
            if self.open is None:
                self.ended = {shop: v for shop, v in self.ended.items() if now - v.seen < JOIN and (v.stocking or now - v.started < LONGEST)}
                self.open = self.ended.pop(self._again(seller, server), None)
                if new := self.open is None:
                    self._begin(value, context, now, picture)
                else:
                    self.open.written = float("-inf")  # written again at once, as open
                    self.open.unread = None  # out of sight it can have been closed, so the button is waited for anew
            self._shown, self._unseen, self._missing = picture, None, None
            if self.open.stocking and now - self.open.seen >= GONE:  # what was read before can have been changed meanwhile
                self.open.listed.forget()
            self.open.seen, self.open.player = now, context.get("character") or self.open.player
            visit = self._button(value, context, now, picture, new, out)
            self.open.follows(value)
            self.open.taken = visit is not None
            if visit is None:
                self.open.last = Counter(rows_of(value))  # by which the shop is known while its seller is covered
                return out
            visit.title = value.get("title") or visit.title
            visit.server = visit.server or server
            visit.channel, visit.map = context.get("channel") or (visit.channel if in_sight else None), context.get("map") or visit.map
            picture: Picture = [row_of(raw) for raw in value.get("rows") or ()]
            read = Counter(row for row in picture if row is not None)
            twice = read & visit.last  # the rows this picture and the one before both show
            visit.watches(value, now)
            if visit.stocking:  # not cut into parts, since nothing of it is compared
                visit.add(twice)
                visit.last = read
                if visit.written == float("-inf"):  # not its rows, only that the shop is being stocked
                    visit.written = now
                    out.append((visit, False))
                return out
            if not self.parted(visit):
                rows = read
                visit.add(rows)
                visit.match(twice)
            else:
                visit.parted = True  # from now on only rows read alike in two pictures in a row are kept, those gathered before too
                if value.get("first_row_visible") is True:
                    visit, rows = self._at_top(visit, places_of(value), now, out)
                else:  # not at the top (scrolled, or the scroll bar not read)
                    rows = twice
                visit.match(rows)
                visit.rows = visit.gathered()
            visit.list_stocked()
            visit.last = read
            if now - visit.written >= WRITE_EVERY:
                visit.written = now
                out.append((visit, False))
        elif self.open is not None:
            if self._unseen is None:
                self._unseen = now
            if picture is not None and picture == self._shown:  # no picture without it yet: one could not be taken, or these values are ahead of the time beside them
                over = now - self._unseen >= GONE
            else:
                if self._missing is None:
                    self._missing = picture
                over = now - self.open.seen >= GONE and (picture is None or picture != self._missing)
            if over:
                self._end(out)
        return out

    def _at_top(self, visit: Visit, picture: Picture, now: float, out: list[tuple[Visit, bool]]) -> tuple[Visit, Counter]:
        """A picture of a visit cut into parts that shows the list's first row: the visit it belongs to and the rows to
        gather, which are the top view's rows at the places this picture read too, never the picture's own: what the view keeps at a
        covered place may be an old count. A picture with news for the view (`news`) is held
        back until the next picture at the top agrees with it (`confirmed`). Then the view takes what both read; if that
        changes a place the view held, the part is written as finished and the next part begins with the new view. A
        picture with no news drops what is held of the places that it reads (a misreading in one picture makes nothing); one with news
        that does not confirm the held one is held in its place. A place that a picture does not read keeps what was last read there,
        and the next picture that reads it is compared with that, also when two pictures confirm other places meanwhile. Each reading has
        its own time, so that a change has the time of the first reading of a row that changed, and not of one that never was confirmed."""
        held, earlier = (kept if kept is not None and len(kept.rows) == len(picture) else None for kept in (visit.held, visit.earlier))
        if earlier is not None:
            again = earlier.at(picture)
            held = again if held is None else held.over(again)
        view = None if held is None else confirmed(visit.top, held.rows, picture)
        if view is None or view == visit.top:  # not alike, or what is new was read in one of the two only
            return visit, self._hold(visit, picture, now)
        found, together = SAME if visit.top is None else change(visit.top, view), Waiting(picture, [now] * len(picture)).over(held)
        if found == IN_PLACE:
            several = {kind for kind, times in visit.kinds().items() if times > 1}
            if rows_moved_up(visit.top, together.rows, several):  # perhaps no sale at all: a row may have been taken out
                if not rows_moved_up(visit.top, filled(together.rows, visit.top), several):  # but not if the places not read are as before: they decide it
                    visit.held, visit.earlier = together, earlier and earlier.without(together.rows, visit.top)
                    return visit, self._rows(None)
                found = OTHERWISE
        both = [new if old is not None and new is not None else None for old, new in zip(held.rows, picture)]
        visit.held = visit.earlier = None
        if found == SAME:  # only places never read before are taken
            visit.top, visit.earlier = view, together.over(earlier).without(both, view)
            visit.checks.together()
            return visit, self._rows([row for row, read in zip(view, both) if read is not None])
        began = held.began(visit.top, both)
        if found == OTHERWISE:  # the list itself changed: what the old view held at an unread place is not kept
            view = both
        visit.seen = began  # the part lasted until the change was first seen
        visit.list_stocked()  # with what this picture showed to be sold
        view = visit.counted(view)
        out.append((visit, True))
        part = Visit(visit.seller, visit.title, visit.server, visit.channel, visit.map, began, now, player=visit.player,
                     top=view, compared=found == IN_PLACE, parted=True, checks=visit.checks.copy(), began=visit.began,
                     unread=visit.unread, first=visit.started if visit.first is None else visit.first,
                     length=view.index(PAST_END) if PAST_END in view else None)
        if found == OTHERWISE:
            part.checks.part_from(visit.checks, began, visit.opened)
        if visit.opened:
            part.checks.hold({spot: row for spot, row, counted in visit._places().values() if row is not None and counted})
        # The change is the next part's: this one ends with the view that it had, and the next begins with the new one. The checks take in this picture only later
        for checks in (visit.checks, part.checks) if not visit.checks.top_gone else ():  # else the pages after it are newer than the view, and the two do not go together
            checks.hold({(TOP, k): row for k, row in enumerate(view if visit.opened and found == OTHERWISE else visit.top) if row is not None and row is not PAST_END})
        part.checks.top_now([row for row in view if row is not PAST_END], found == IN_PLACE)
        part.checks.together()
        if visit.checks.many and visit.checks.pages == 1:
            visit.checks.pages = None  # the one page is the next part's; this one had more rows, and nobody may take its six for the whole list
        self.unplaced.extend([part] if part.channel is None else [])
        if visit.certain is None:  # else what sold in it is listed as sold, and counted there
            visit.checks.before(visit.rows, began)
        self.open = part
        return part, self._rows(view)

    def _hold(self, visit: Visit, picture: Picture, now: float) -> Counter:
        """After a picture at the top that confirms nothing: what is held from now on, and the rows to gather."""
        waiting = None
        for kept in (visit.earlier, visit.held):  # the newer one last, whose readings count
            if kept is not None and visit.top is not None and len(kept.rows) == len(visit.top) == len(picture):
                waiting = kept.over(waiting)
        read = Waiting(picture, [now] * len(picture))
        if news(visit.top, picture):
            visit.held, visit.earlier = read, waiting and waiting.without(picture, visit.top)
            return self._rows(None)
        if None not in picture:
            visit.checks.together()
        together = read.over(waiting)
        visit.held, visit.earlier = together if news(visit.top, together.rows) else None, None
        return self._rows([row for row, new in zip(visit.top, picture) if new is not None])

    @staticmethod
    def _rows(view: Picture | None) -> Counter:
        return Counter(row for row in view or () if row is not None and row is not PAST_END)


def stock_of(rows: Counter, name: str, each: float) -> int:
    return sum(r.items * n for r, n in rows.items() if not r.sold and r.name == name and r.each == each)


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
    items = sorted(max(r.items, r.bundle) for r, n in now.items()
                   if r.sold and r.name == name and r.each == each for _ in range(max(0, n - previous[r])))
    return sum(items[:rows])


class Record(NamedTuple):
    """What the store has of a visit, for the comparison with a later one."""
    rows: Counter  # as listed
    sight: Sight  # without places where the scroll bar never read
    by_places: bool  # whether its sales were found by the places. An older LeafPeek's were not


def sold_since(before: Record | None, visit: Visit) -> list[Sale]:
    """The sales since an earlier visit of the shop: what surely sold at the places that both saw (`slot_sales`). A record of an older LeafPeek that has no places is compared by its rows (`compare`).
    A visit that knows no place, now or then, says nothing: the rows of a visit keep the first count of a stack, and would find once more what the places found already."""
    sight = visit.sight(visit.checks.doubtful(before.sight) if before is not None and before.by_places else ())
    if before is None or visit.missed or not sight.places:
        return []
    if visit.length is not None:
        sight = sight._replace(places={number: place if number <= visit.length else None for number, place in sight.places.items()})
    if not before.by_places and not before.sight.places:
        return compare(before.rows, visit.rows)[0] if visit.compared else []
    rows = {row.kind: row for _, row, _ in visit._places().values() if row is not None}
    found: dict[tuple[str, float], Sale] = {}
    for kind, count in sold_between(before.sight, sight).items():
        row = rows[kind]
        items = count if whole_stack(row.id) else count * row.per_bundle
        had = found.get((row.name, row.each))
        found[row.name, row.each] = Sale(row.name, row.id, row.category, row.each, items + (had.items if had else 0))
    return [found[one] for one in sorted(found)]


def compare(previous: Counter | None, now: Counter) -> tuple[list[Sale], dict[tuple[str, float], float]]:
    """The sales since the shop's previous finished visit, and the old price each of an item whose price changed.

    A sale is a row seen for sale before and shown sold now, or a drop in an item's stock at a price that is still
    there (meso.watch's rule); the larger of the two, since a stack seen selling out is both. Both are counted only
    when at least as many of the item's rows at that price were seen as before (sold ones included): rows are known by
    what they show, not where they are in the list, so this is the belief that the two visits saw the same rows. A
    visit that did not scroll to a stack would otherwise count it as sold. The belief is wrong when each visit missed a
    different row of the item at that price and they saw as many: then a sale can still be counted that did not happen.
    An item is not compared either where the previous visit is the own shop's first part since its opening and did not see all its rows, which it then lists 0 times
    (`Visit.list_stocked`). An item at a new price is not compared, so a drop hidden by a price change is missed. Nor is an item of which a part of the own
    shop's visit is `unsure` how many rows it has (`Rows`)."""
    previous = previous or Counter()
    unsure = {*(now.unsure if isinstance(now, Rows) else ()), *((r.name, r.each) for r, times in previous.items() if not times)}
    sales, was = [], {}
    for name, each in sorted({(r.name, r.each) for r in now}):
        kinds = [r for r in now if r.name == name and r.each == each]
        before = {r.each for r in previous if r.name == name}
        items = 0
        if each in before and (name, each) not in unsure and _stacks(now, name, each) >= _stacks(previous, name, each):
            items = max(_newly_sold(previous, now, name, each), stock_of(previous, name, each) - stock_of(now, name, each))
        elif before and not any(r.name == name and r.each in before for r in now):
            was[(name, each)] = min(before)
        if items > 0:
            sales.append(Sale(name, kinds[0].id, kinds[0].category, each, items))
    return sales, was
