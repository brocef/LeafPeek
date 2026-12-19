"""Visits to player shops: one shop window from when it opens to when it closes, gathered from every picture of it, and
the sales since the same shop's previous visit (the work item's spec has the rules and where they come from).

The player's own shop stays open for long stretches, so its visit is cut into parts while it is open: each part is a
visit record of its own, compared with the part before it. The visit keeps a top view, the rows of the list's first
places as two pictures in a row showing the first row read them alike, place by place. A cut happens only when that
view changes: a picture at the top shows a change, and the next such picture shows the same change, with every changed
place read in both. No reading from a single picture enters the view or the rows a part is compared by (work item
2026-12-08-market-analyzer-compare-the-player-s-own-shop-while-it-stays-open-so-its-sales-are-recorded).

A list too short to scroll is in sight whole, so its places after the last row are known to be empty (`PAST_END`). A row put in
there joins the visit and ends nothing. A row taken out moves the rows below it up, which can look like a sale when some of them
are covered; what a row taken out explains as well is never counted as a sale (`rows_moved_up`)."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from leafpeek.builtin.player_shop import ROWS
from leafpeek.plugin import same_name

GONE = 2.0  # seconds without the shop window that end a visit
WRITE_EVERY = 10.0  # seconds between rewrites of an open visit
JOIN = 60.0  # seconds within which the same shop seen again continues its visit
LONGEST = 300.0  # but not a visit that began this long ago, so looking in again and again does not make one endless visit
SAME, IN_PLACE, OTHERWISE = "same", "changed in place", "changed otherwise"  # a picture at the top of a list, against the last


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
    """Whether a shop is the player's own: its seller is the character's name (`player`, as `character_name_folded` gives
    it), compared by `leafpeek.plugin.same_name`. None when either name is not known."""
    return same_name(seller, player)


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
        if (old.name, old.price, old.per_bundle) != (new.name, new.price, new.per_bundle):
            return OTHERWISE
        if (old.count, old.sold) != (new.count, new.sold):
            found = IN_PLACE
    return found


def _shows(row: Row) -> tuple:
    return row.name, row.price, row.per_bundle, row.count, row.sold


def rows_moved_up(before: Picture, now: Picture) -> bool:
    """Whether rows taken out of the list, with the rows below them moved up, explain every place that shows something else than
    before. A place not read, then or now, rules nothing out, but a change is explained only by a row known to have been below."""
    for first in range(len(before)):
        for gone in range(1, len(before) - first):
            pairs = [(old, new, before[at + gone] if at >= first and at + gone < len(before) else None if at >= first else old)
                     for at, (old, new) in enumerate(zip(before, now)) if new is not None]
            if all((below is not None or old is None or _shows(old) == _shows(new)) and (below is None or _shows(below) == _shows(new))
                   for old, new, below in pairs):
                return True
    return False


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


def own_shop(visit: Visit) -> bool:
    """The visits cut into parts while open: the player's own shop, once the character's name says so."""
    return visit.own is True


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
    held: tuple[float, Picture] | None = None  # a picture at the top with news for the view, with its time, until confirmed
    last: Counter = field(default_factory=Counter)  # the rows read in the visit's newest picture
    steady: Counter = field(default_factory=Counter)  # as `rows`, but only rows read alike in two pictures in a row
    parted: bool = False  # whether it is cut into parts while open, from the first picture that said so
    compared: bool = True  # False for a part begun by a change otherwise, which records no sales against the part before

    @property
    def own(self) -> bool | None:
        """Whether it is the player's own shop, worked out each time the visit is written, since the character's name may be
        read only after the visit began."""
        return own(self.seller, self.player)

    def add(self, rows: Iterable[Row], into: Counter | None = None) -> None:
        into = self.rows if into is None else into
        for row, times in Counter(rows).items():
            into[row] = max(into[row], times)


class Visits:
    """Turns what is seen, picture by picture, into visits to write: each open visit now and then, and once when it ends.

    A shop seen again within `JOIN` seconds of the end of its visit continues that visit, so a visit split in two (its
    window hidden for a moment, or another shop looked at in between) is not compared with its own first half; but only
    while the visit began less than `LONGEST` seconds ago, or a shop looked into every minute would never be compared.

    `parted` says which visits are cut into parts while open (by default the player's own shop)."""

    def __init__(self, parted: Callable[[Visit], bool] = own_shop) -> None:
        self.parted = parted
        self.open: Visit | None = None
        self.ended: dict[tuple[str, str | None], Visit] = {}  # each shop's last ended visit, by seller and server

    def _end(self, out: list[tuple[Visit, bool]]) -> None:
        out.append((self.open, True))
        self.ended[(self.open.seller, self.open.server)] = self.open
        self.open = None

    def still(self, now: float) -> None:
        """The last picture was sent again: the open visit's shop is still in view, and nothing new was read."""
        if self.open is not None:
            self.open.seen = now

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
            visit.seen, visit.title = now, value.get("title") or visit.title
            visit.channel, visit.map = context.get("channel") or visit.channel, context.get("map") or visit.map
            visit.player = context.get("character") or visit.player
            picture: Picture = [row_of(raw) for raw in value.get("rows") or ()]
            read = Counter(row for row in picture if row is not None)
            twice = read & visit.last  # the rows this picture and the one before both show
            if not self.parted(visit):
                rows = read
                visit.add(twice.elements(), visit.steady)
            else:
                if not visit.parted:  # from now on a row joins only once read alike in two pictures in a row, so the
                    visit.parted, visit.rows = True, Counter(visit.steady)  # rows gathered before are kept only if they were
                if value.get("first_row_visible") is True:
                    visit, rows = self._at_top(visit, places_of(value), now, out)
                else:  # not at the top (scrolled, or the scroll bar not read)
                    rows = twice
            visit.last = read
            visit.add(rows.elements())
            if now - visit.written >= WRITE_EVERY:
                visit.written = now
                out.append((visit, False))
        elif self.open is not None and now - self.open.seen >= GONE:
            self._end(out)
        return out

    def _at_top(self, visit: Visit, picture: Picture, now: float, out: list[tuple[Visit, bool]]) -> tuple[Visit, Counter]:
        """A picture of a visit cut into parts that shows the list's first row: the visit it belongs to and the rows to
        gather, which are the top view's rows, never the picture's own. A picture with news for the view (`news`) is held
        back until the next picture at the top agrees with it (`confirmed`). Then the view takes what both read; if that
        changes a place the view held, the part is written as finished and the next part begins with the new view. A
        picture with no news drops a held one (a misreading in one picture makes nothing); one with news that does not
        confirm the held one is held in its place."""
        view = None if visit.held is None else confirmed(visit.top, visit.held[1], picture)
        if view is None:
            visit.held = (now, picture) if news(visit.top, picture) else None
            return visit, self._rows(visit.top if visit.held is None else None)
        began, held = visit.held
        visit.held = None
        found = SAME if visit.top is None else change(visit.top, view)
        if found == IN_PLACE and rows_moved_up(visit.top, [old if new is None else new for old, new in zip(held, picture)]):
            found = OTHERWISE  # perhaps no sale at all: a row may have been taken out
        if found == SAME:  # only places never read before are taken
            visit.top = view
            return visit, self._rows(view)
        if found == OTHERWISE:  # the list itself changed: what the old view held at an unread place is not kept
            view = [new if old is not None and new is not None else None for old, new in zip(held, picture)]
        visit.seen = began  # the part lasted until the change was first seen
        out.append((visit, True))
        part = Visit(visit.seller, visit.title, visit.server, visit.channel, visit.map, began, now, player=visit.player,
                     top=view, compared=found == IN_PLACE, parted=True)
        self.open = part
        return part, self._rows(view)

    @staticmethod
    def _rows(view: Picture | None) -> Counter:
        return Counter(row for row in view or () if row is not None and row is not PAST_END)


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
