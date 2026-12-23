"""Which row of a player's shop the hovered description belongs to, so that what it says can be tied to that row's price (`Places`).
Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover; "rule" is one of its spec's section 3.

A description covers the row it belongs to, so the row is often read only once the mouse is gone, and the list may have changed
meanwhile. A row read only before the hover therefore never makes a tie: it must be read in the hover's own two pictures or soon after."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from leafpeek.plugins.market_analyzer import verdict
from leafpeek.plugins.market_analyzer.checks import Spot, kind, needs_hover
from leafpeek.plugins.market_analyzer.visits import Row
from leafpeek.tables import equipment

WAIT = 3.0  # seconds a hover waits for its row to be read
ROOM = 24  # interface pixels: a row that ends this far above the hovered one and the description is not covered by either
HAIR = 1e-6  # for the rounding of the times
EDGE, NOT_CERTAIN, WAITING = "edge", "not certain", "waiting"  # why a hover over the list belongs to no row, or not yet


@dataclass(frozen=True)
class Numbers:
    """What a description says of the piece under the mouse, from the reader's `equipment_numbers`."""
    name: str | None
    improved: int | None
    gender: str | None
    type: str | None
    stats: tuple[tuple[str, int, int], ...] | None  # name, total and what was added; None when any number did not read
    slots: int | None

    @classmethod
    def of(cls, given: Mapping[str, Any]) -> Numbers:
        stats = given.get("stats")
        return cls(given.get("name"), given.get("improved"), given.get("gender"), given.get("type"),
                   None if stats is None else tuple((s["name"], s["total"], s["added"]) for s in stats), given.get("enhancements"))

    def fit(self, name: str) -> bool:
        """Whether they can be those of a piece of this name (rule 4)."""
        return self.stats is not None and self.slots is not None and any(
            verdict.misfit(piece, self.stats, self.slots) is None for piece in equipment.of(name, self.gender, equipment.kind_of_type(self.type)))

    def may_be(self, row: Row) -> bool:
        """Whether the row can be the piece's, as far as the name says, or, where it did not read, the numbers."""
        return needs_hover(row.name) and (verdict.shows(row.name, self.name) if self.name else self.fit(row.name))


@dataclass(frozen=True)
class Sight:
    """The hovered description in one picture, with the shop's row places (x, y, width, height), all in interface pixels."""
    points: tuple[tuple[float, float], ...]  # where the mouse can be
    top: float  # the description's top
    places: tuple[tuple[float, float, float, float], ...]
    numbers: Numbers
    at_edge: bool


@dataclass(frozen=True)
class Tie:
    """A hover that belongs to one row: `fits` is False when its numbers did not read, or are not the item's."""
    spot: Spot | None  # None when the place of the list is not known
    row: Row
    numbers: Numbers
    fits: bool


@dataclass
class Hover:
    """One description at one place over the list, in the pictures that show it, and the rows read then or since."""
    sight: Sight
    where: Any  # the place of the list, `Places._where`
    last: float  # when it was last shown
    before: frozenset[int]  # the row places known here before its first picture
    rows: dict[int, Row]
    unread: frozenset[int]  # in its last picture
    latest: dict[int, Row]  # the rows read in its last picture
    pairs: list[frozenset[int]] = field(default_factory=list)  # for each two pictures in a row, what either did not read
    told: tuple[int, bool] | None = None  # the row it was tied to, and whether that was sold

    def looked(self) -> set[int]:
        """The row places that decide which row the mouse is on: `verdict.pair` looks at no other."""
        places = [verdict.Place(*place) for place in self.sight.places]
        return {places.index(place) for point in self.sight.points for place in verdict.looked_at(point, places)}

    def clear_above(self, row: int) -> bool:
        """Rule 6: no row well above both the description and this row was unread. Another window may lie over the list then."""
        limit = min(self.sight.top, self.sight.places[row][1]) - ROOM
        return any(not any(y + height < limit for _, y, _, height in (self.sight.places[i] for i in pair)) for pair in self.pairs or [self.unread])

    def row(self) -> int | str | None:
        """The place of the row it belongs to (rules 3, 4 and 6); or why that is not known, None when it is of no row here."""
        looked = self.looked()
        if not looked:
            return None
        if not looked <= self.rows.keys():
            return WAITING
        numbers = self.sight.numbers
        # Every row is given as for sale, and by its place instead of its price: a sold row is a row like any other, and two alike rows are two
        places = [verdict.Place(*place) if (row := self.rows.get(i)) is None else verdict.Place(*place, row.name, float(i), False, needs_hover(row.name))
                  for i, place in enumerate(self.sight.places)]
        names = {numbers.name} if numbers.name else {self.rows[i].name for i in looked if numbers.may_be(self.rows[i])}
        found = [paired for name in sorted(names) if (paired := verdict.pair(self.sight.points, places, name)) is not None]
        if len(found) == 1:
            row = int(found[0].price)
            return row if self.clear_above(row) else None
        return NOT_CERTAIN if any(numbers.may_be(self.rows[i]) for i in looked) else None


class Places:
    """What was read on each page of the list, and the hovers that wait for their row. The scroll bar says which page is shown: a player's shop
    turns whole pages of six rows (the owner, 2026-12-22; 12, 18 and 24 slots were seen). All is forgotten when the list may be another one
    (rule 5)."""

    def __init__(self) -> None:
        self.forget()

    def forget(self) -> None:
        self._shop: tuple[str, str | None] | None = None
        self._counts: dict[str, int] = {}  # the number of rows of each page
        self.page: str | None = None  # the page when the bar was last read, and whether that was in the last picture
        self.bar_read = False
        self._read = 0.0
        self._known: dict[Any, dict[int, Row]] = {}
        self._here: dict[int, Row] = {}  # what is known at the last picture's place
        self._hover: Hover | None = None  # the description in the last picture
        self._waiting: list[Hover] = []
        self._listed = float("-inf")  # the last picture with a description of a row of this list
        self.why: str | None = None  # why the description in the last picture has made no check, once two pictures showed it
        self.where: Any = None  # the place of the list in the last picture, None when not known

    def spot(self, row: int) -> Spot | None:
        """The row's slot in the shop; None while the page is not known."""
        return None if self.where is None else (self.where, row)

    def _see(self, now: float, shop: tuple[str, str | None], bar: tuple[bool | None, bool | None, int | None], rows: Sequence[Row | None]) -> None:
        """Takes in the rows read, and first forgets everything when they say that the shop or its list may be another one."""
        first, last, position = bar
        seller, title = shop
        if self._shop is not None and (self._shop[0] != seller or (title and self._shop[1] and self._shop[1] != title)):
            self.forget()
        read = {i: row for i, row in enumerate(rows) if row is not None}

        def alike(page: str | None) -> bool:
            known = self._known.get(page, {})
            return self._counts.get(page, len(rows)) == len(rows) and all(kind(known[i]) == kind(row) for i, row in read.items() if i in known)

        bar_read = None not in (first, last) and (first or last or position is not None)
        if not bar_read:
            # The description hides the bar. The list turns whole pages, so it is still the page before while every row read is that page's
            where = self.where if read and read.keys() <= self._known.get(self.where, {}).keys() and alike(self.where) else None
        else:
            where = "top" if first else "bottom" if last else str(position)
            if self.page not in (None, where):  # turned: a hover since the bar was last read can be of either page
                self._waiting = [hover for hover in self._waiting if hover.last <= self._read]
            if not alike(where):
                self.forget()
            self._read = now
            self._counts[where] = len(rows)
        self._shop, self.where = (seller, title or (self._shop and self._shop[1])), where
        self.bar_read, self.page = bar_read, where if bar_read else self.page

    def look(self, now: float, shop: tuple[str, str | None], bar: tuple[bool | None, bool | None, int | None], rows: Sequence[Row | None],
             sight: Sight | None) -> list[Tie]:
        """Takes in one new picture of the shop, and gives the hovers that are now known to belong to a row."""
        self._waiting = [hover for hover in self._waiting if not self._over(hover, now)]  # before anything: a later description brings none back
        self._see(now, shop, bar, rows)
        read = {i: row for i, row in enumerate(rows) if row is not None}
        unread = frozenset(range(len(rows))) - read.keys()
        # While the place of the list is not known, nothing read is kept, and a hover has only its own two pictures
        known = self._here = self._known.setdefault(self.where, {}) if self.where is not None else {}
        before = frozenset(known)
        known.update(read)
        for hover in self._waiting:
            if hover.where == self.where:
                hover.rows.update(read)
        self._hover, last = None, self._hover
        if sight is not None:
            if last is not None and (last.sight, last.where) == (sight, self.where) and not any(
                    kind(last.latest[i]) != kind(row) for i, row in read.items() if i in last.latest):  # else the list scrolled between the two
                self._hover = last
                last.pairs.append(last.unread | unread)
                if self.where is None:  # the list may have scrolled unseen, so a row counts only when it reads alike in both
                    last.rows = {i: row for i, row in read.items() if i in last.latest}
                else:
                    last.rows.update(read)
                last.last, last.unread, last.latest = now, unread, read
                if last not in self._waiting:
                    self._waiting.append(last)
            else:
                self._hover = Hover(sight, self.where, now, before, dict(read), unread, read)
            if self._of_the_list(self._hover, known):
                self._listed = now
        ties, still = [], []
        self.why = None
        for hover in self._waiting:
            found = None if hover.sight.at_edge else hover.row()  # rule 2: moved by the edge, the box does not say where the mouse is
            if hover is self._hover:
                self.why = self._why(hover, found, known)
            if found == WAITING:
                if hover.where is not None:
                    still.append(hover)
            elif isinstance(found, int):
                row, numbers = hover.rows[found], hover.sight.numbers
                if hover.told != (found, row.sold):
                    hover.told = found, row.sold
                    ties.append(Tie(None if hover.where is None else (hover.where, found), row, numbers, numbers.fit(row.name)))
        self._waiting = still
        return ties

    def _over(self, hover: Hover, now: float) -> bool:
        """Rule 5: whether the time of a row still missing is over. One known here before the hover has it from the last picture with a
        description of the list, so that rows can be hovered one after another."""
        missing = hover.looked() - hover.rows.keys()
        return any(now - (max(hover.last, self._listed) if i in hover.before else hover.last) > WAIT + HAIR for i in missing)

    @staticmethod
    def _of_the_list(hover: Hover, known: Mapping[int, Row]) -> bool:
        """Whether the description has the name of a row known at its place, with no unread row well above. A window over the list seldom
        shows one that has."""
        name, now = hover.sight.numbers.name, replace(hover, pairs=[hover.unread])
        under = [i for i, (x, y, width, height) in enumerate(hover.sight.places)
                 if any(x <= at < x + width and y <= down < y + height for at, down in hover.sight.points)]
        named = [i for i in under if name and i in known and verdict.shows(known[i].name, name)]
        return bool(named) and all(now.clear_above(i) for i in named)

    @staticmethod
    def _why(hover: Hover, found: int | str | None, known: Mapping[int, Row]) -> str | None:
        numbers = hover.sight.numbers
        if hover.sight.at_edge:
            return EDGE if any(numbers.may_be(row) for row in known.values()) else None
        if found != WAITING:
            return found if found == NOT_CERTAIN else None
        may_be = needs_hover(numbers.name) if numbers.name else numbers.stats is not None
        return WAITING if hover.where is not None and may_be and any(hover.clear_above(i) for i in hover.looked()) else None

    def concerned(self) -> list[tuple[Row, Spot | None]]:
        """The rows known here, with their slots, that the description in the last picture can belong to."""
        known = self._here
        if self._hover is None:
            return []
        looked = known.keys() if self._hover.sight.at_edge else self._hover.looked() & known.keys()
        return [(known[i], self.spot(i)) for i in sorted(looked) if self._hover.sight.numbers.may_be(known[i])]
