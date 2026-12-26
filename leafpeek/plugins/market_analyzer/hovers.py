"""Which row of a player's shop the hovered description belongs to, so that what it says can be tied to that row's price (`Places`).
Work item: 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover; "rule" is one of its spec's section 3.

A description covers the row it belongs to, so the row is often read only once the mouse is gone, and the list may have changed
meanwhile. A row read only before the hover therefore never makes a tie: it must be read in the hover's own two pictures or soon after."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import cache
from typing import Any, NamedTuple

from leafpeek.builtin import player_shop
from leafpeek.plugins.market_analyzer import groups, verdict
from leafpeek.helpers.shop_slots import ShopSlots, Spot
from leafpeek.plugins.market_analyzer.checks import Check, kind, needs_hover
from leafpeek.plugins.market_analyzer.visits import Row
from leafpeek.tables import equipment, items

WAIT = 3.0  # seconds a hover waits for its row to be read
ROOM = 24  # interface pixels: a row that ends this far above the hovered one and the description is not covered by either
BOX_BELOW = 23  # how far below the mouse a description's box begins, with and without the line naming the maker, where no edge has moved it (measured on the pictures of 2026-12-25)
TEXT = player_shop.TEXT_X - player_shop.ROW_PLACE[0], player_shop.TEXT_X - player_shop.ROW_PLACE[0] + player_shop.TEXT_WIDTH  # a row's text, in columns from the row's left
BOX_OFF = 3  # where only the box says where the mouse is, it does so to a pixel or two (`Sight.on_text`)
NEAR_END = 8  # this many columns before a row's end, the mouse is at its right end already: to send it there would do nothing
TEXT_END = player_shop.NAME_TOP + player_shop.PRICE_BELOW + player_shop.LINE - player_shop.ROW_PLACE[1]  # where its text ends, in rows from the row's top
HAIR = 1e-6  # for the rounding of the times
NOT_CERTAIN, WAITING = "not certain", "waiting"  # `Hover.row`: it belongs to no row, or not yet
# Why the description in the last picture has made no check (`Places.why`), and that its row has one, which `main` knows. `under_mouse` has their words. Work item:
# 2026-12-23-leafpeek-says-what-it-is-reading-now-and-exactly-which-part-of-it-cannot-be-read-and-why-on-the-web-page-and
KEPT, ROW_COVERED, PAGE_UNKNOWN, ROW_UNSURE = "kept", "row_covered", "page_unknown", "row_unsure"
EDGE, MOUSE_MOVED, STATS_UNREAD, STATS_UNFIT = "edge", "mouse_moved", "stats_unread", "stats_unfit"
# Why there can be none however long the mouse stays there. Work item: 2026-12-26-market-analyzer-a-row-that-does-not-read-stops-every-hover-on-the-rows-below-it-and-nothing-says-why
HOLD_THE_END, ROW_ABOVE, WINDOW_OVER = "hold_the_end", "row_above", "window_over"
ROW_UNREADABLE, PAGE_UNREADABLE, LIST_CHANGED = "row_unreadable", "page_unreadable", "list_changed"
STAYS = 3  # in how many pictures a description must stay after the list changed under it before that is told: while the player turns pages it goes sooner
# And for a report alone, where nothing is told: one picture says nothing yet; no row in question can be the item's; and none reads, also without a description, while something
# may lie over it, as the player's own inventory does whose piece it then mostly is
ONE_PICTURE, NO_ROW, NEVER_SEEN = "one_picture", "no_row_can_be_it", "row_never_seen"
# And that nothing is missing, since the row was checked before this hover, or its piece in an earlier visit. `main` finds these two. Work item:
# 2026-12-25-market-analyzer-hovering-a-shop-s-piece-that-was-checked-before-says-so-on-the-overlay-and-the-page-and-asks
CHECKED, CHECKED_EARLIER = "checked", "checked_earlier"
TURNED, PERHAPS = "turned", "perhaps"  # `Places._turn`
NOT_SEEN = "not seen"  # the picture does not say whether a description is open


@cache
def _of_another(name: str) -> bool:
    """Whether an item without stats has a piece's name too: Hero's Gladius is a sword and an Etc item, and some of the Cash Shop's hats are called as others are."""
    return bool({i for item in items.all_named(name) for i in item.ids} - {piece.id for piece in equipment.of(name)})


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
            groups.misfit(piece, self.stats, self.slots) is None for piece in equipment.of(name, self.gender, equipment.kind_of_type(self.type)))

    @property
    def read(self) -> bool:
        """Whether every number read."""
        return self.stats is not None and self.slots is not None

    @property
    def needs_check(self) -> bool:
        """Whether they are of a piece that needs a check, as far as is known: one without a name shows it by its numbers, and one whose name another item has
        too by them or by the number behind the name."""
        if not self.name:
            return self.read
        return needs_hover(self.name) and (self.read or bool(self.improved) or not _of_another(self.name))

    def may_be(self, row: Row) -> bool:
        """Whether the row can be the piece's, as far as the name says, or, where it did not read, the numbers."""
        return self.may_be_called(row.name)

    def may_be_called(self, name: str) -> bool:
        """The same of a row's name."""
        return needs_hover(name) and (verdict.shows(name, self.name) if self.name else self.fit(name))

    def agree(self, check: Check) -> bool:
        """Whether nothing that read speaks against this check: the name, the stats, the enhancements left, the number behind the name and the gender. These
        last two are read with the name, and the number is None only where that did not read, now or for the check: then neither says anything."""
        return (not self.name or verdict.shows(check.name, self.name)) and self.stats in (None, check.stats) and self.slots in (None, check.slots) and (
            None in (self.improved, check.improved) or (self.improved, self.gender) == (check.improved, check.gender))


@dataclass(frozen=True)
class Sight:
    """The hovered description in one picture, with the shop's row places (x, y, width, height), all in interface pixels."""
    points: tuple[tuple[float, float], ...]  # where the mouse can be
    top: float  # the description's top
    places: tuple[tuple[float, float, float, float], ...]
    numbers: Numbers
    at_edge: bool
    exact: bool = False  # `points` is the one point where the mouse is, by its hand; the box's place at an edge then does not matter
    place: tuple[float, float] | None = field(default=None, compare=False)  # where the box is: it says whether the mouse moved (`Places.why`), and ties nothing

    @property
    def edge(self) -> bool:
        """Whether the box may have been moved away from the mouse, and nothing else says where the mouse is."""
        return self.at_edge and not self.exact

    @property
    def on_text(self) -> bool:
        """Whether the mouse is certainly in the columns of the rows' text. A window with the item under the mouse, which reaches up to a row above, then lies over that
        row's text. The row goes on for one column after its text, and a window for more than that beside its item, so that column counts too."""
        if self.edge or not self.places:
            return False
        left, _, width, _ = self.places[0]
        first, end = (TEXT[0], width) if self.exact else (TEXT[0] + BOX_OFF, TEXT[1] - BOX_OFF)
        return all(first <= x - left < end for x, _ in self.points)

    @property
    def at_the_end(self) -> bool:
        """Whether the mouse is at the right end of the rows already, by its hand."""
        return self.exact and bool(self.places) and self.points[0][0] >= self.places[0][0] + self.places[0][2] - NEAR_END

    def looked(self) -> set[int]:
        """The row places that decide which row the mouse is on: `verdict.pair` looks at no other."""
        places = [verdict.Place(*place) for place in self.places]
        if self.exact:
            return {i for i, place in enumerate(places) if verdict.holds(place, self.points[0])}
        return {places.index(place) for point in self.points for place in verdict.looked_at(point, places)}

    def lies_over(self, row: int) -> bool:
        """Whether the description's own box certainly begins above the end of this row's text, as it does with the mouse in the top 10 pixels of the row. The row mostly reads all the same."""
        return self.exact and not self.at_edge and self.points[0][1] + BOX_BELOW < self.places[row][1] + TEXT_END


class Hidden(NamedTuple):
    """What one picture, or either of two, does not show."""
    unread: frozenset[int]  # the rows that do not read
    dim: frozenset[int] | None  # the rows, read or not, whose text is not wholly in plain view (`PlayerShop.text_in_view`); of two pictures also those that only one read. None: not known of any
    over: frozenset[int]  # the rows that read in a picture in which something lay over the end of their text

    def and_in(self, other: Hidden) -> Hidden:
        dim = None if None in (self.dim, other.dim) else self.dim | other.dim | (self.unread ^ other.unread)
        return Hidden(self.unread | other.unread, dim, self.over | other.over)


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
    where: str | None  # the page, `Places.where`
    last: float  # when it was last shown
    before: frozenset[int]  # the row places known here before its first picture
    rows: dict[int, Row]
    unread: frozenset[int]  # in its last picture
    latest: dict[int, Row]  # the rows read in its last picture
    pairs: list[Hidden] = field(default_factory=list)  # for each two pictures in a row, what either did not show
    told: tuple[int, bool] | None = None  # the row it was tied to, and whether that was sold
    length: int = 0  # how many rows the page seemed to have then
    dim: frozenset[int] | None = None  # as `Hidden.dim`, of its last picture
    plain: frozenset[int] = frozenset()  # the unread rows of its last two pictures that nothing lay over in either; of the one, where it has no more

    def looked(self) -> set[int]:
        return self.sight.looked()

    def in_question(self) -> set[int]:
        """The row places that the mouse can be on, for what is told of the hover. An edge only moves a box up and to the left, so the mouse is not above
        or left of where the box puts it."""
        if not self.sight.edge:
            return self.looked()
        left, top = (min(at) for at in zip(*self.sight.points))
        return {i for i, (x, y, width, height) in enumerate(self.sight.places) if x + width > left and y + height > top}

    @property
    def seen(self) -> Hidden:
        """What the last picture did not show."""
        return Hidden(self.unread, self.dim, frozenset() if self.dim is None else self.dim - self.unread)

    @property
    def lately(self) -> Hidden:
        """What the last two pictures did not show, or the last alone where the mouse moved between them. What is told rests on both: a cover seen in every other picture is one."""
        return self.pairs[-1] if self.pairs else self.seen

    def clear_above(self, row: int, at_its_end: bool = False) -> bool:
        """Rule 6: in some two pictures nothing says that another window may lie over the list: no text of a row has something over its end (`_window_shows`), and no row well above
        both the description and this row was unread. Such a row does not count where a window under the mouse would show: neither picture reads it (else a row may have gone, and
        those below it moved up), the mouse is on the rows' text, every row it can be on reads, and from the unread row down to it the text of each row is in plain view, but for the
        pointer's hand, and but for the hovered row where the description itself lies over it: a window begins well above its items, so it would show over the row above. `at_its_end`:
        as if the mouse were on the right end of this row, where it reads."""
        limit = min(self.sight.top, self.sight.places[row][1]) - ROOM

        def clear(hidden: Hidden) -> bool:
            above = {i for i in hidden.unread if self.sight.places[i][1] + self.sight.places[i][3] < limit}
            if not above:
                return True
            if hidden.dim is None or not (at_its_end or (self.sight.on_text and not self.looked() & hidden.unread)):
                return False
            asked = set(range(min(above), row if at_its_end else max(self.looked() | {row}) + 1))
            return not hidden.dim & (asked - {row} if self.sight.lies_over(row) else asked)

        return any(clear(hidden) and not self.window_shows(row, hidden) for hidden in self.pairs or [self.seen])

    def window_shows(self, row: int, hidden: Hidden) -> bool:
        """Whether something lies over the end of a row that reads, at or above this one, where neither the description nor the pointer's hand is: another window, which can be
        the one with the item under the mouse. Where the hand is not known, as in a browser's pictures, only rows well above are asked. Where an edge moved the box, it can begin
        24 pixels above `top`, by the line naming the maker, which is not read: `ROOM` is as much."""
        sight = self.sight
        limit = sight.top - (ROOM if sight.at_edge else 0) if sight.exact else min(sight.top, sight.places[row][1]) - ROOM
        asked = {i for i in range(row) if sight.places[i][1] + TEXT_END <= limit}
        if sight.exact and not sight.at_edge and not sight.lies_over(row):
            asked.add(row)
        return bool(asked & hidden.over)

    def stays_plain(self) -> set[int]:
        """The unread rows that nothing but the description lies over in the last two pictures. Where it lies over the row under the mouse, the row above says that no window does."""
        dim = self.lately.dim
        return self.plain | {i for i in self.unread if i and dim is not None and i - 1 not in dim and self.sight.lies_over(i)}

    def row(self) -> int | str | None:
        """The place of the row it belongs to (rules 3, 4 and 6); or why that is not known, None when it is of no row here."""
        looked = self.looked()
        if not looked:
            return None
        if not looked <= self.rows.keys():
            return WAITING
        numbers = self.sight.numbers
        if self.sight.exact:  # rows lie apart, so a pixel or two makes no other row of it
            row, = looked
            return None if not numbers.may_be(self.rows[row]) or not self.clear_above(row) else row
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
    """What was read on each page of the list, and the hovers that wait for their row. `slots` says which page is shown, and when the list may be
    another one; then all is forgotten (rule 5)."""

    def __init__(self, slots: ShopSlots) -> None:
        self.slots = slots
        # `forget` leaves these six
        self._shown: tuple[Sight, str | None, dict[int, Row], tuple[int, str | None]] | None = None  # the last description seen, with the page, the rows read and `_told_page` then
        self._without = 0  # for how many pictures none was open since
        self._old: Numbers | None = None  # what a description says that was there before the rows changed under it
        self._olds = 0  # in how many pictures it was seen since then
        self._changed = False  # and whether a row did change then, or a page was turned; else only the bar began or ceased to read
        self._turn: str | None = None  # for what is told alone, while `_old` is set: whether the page was `TURNED`, or only `PERHAPS`; None where it was not
        self.forget()

    def forget(self) -> None:
        self._list = self.slots.number
        self._page: str | None = None  # the page when the bar was last read, and when that was
        self._read = 0.0
        self._known: dict[str, dict[int, Row]] = {}
        self._hover: Hover | None = None  # the description in the last picture
        self._waiting: list[Hover] = []
        self._listed = 0.0  # when a description of the list itself was last seen
        # For what is told alone: what the last two pictures without a description did not read, by page, and whether they read the bar; how many rows the page
        # had when it last did, and whether a picture since showed that it was turned
        self._bare: dict[str, list[frozenset[int]]] = {}
        self._bars: list[bool] = []
        self._in_plain: frozenset[int] = frozenset()  # the unread rows of the last picture that nothing lies over
        self._plain: dict[str, list[frozenset[int]]] = {}  # and those of the pictures in `_bare`
        self._length = 0
        self._turned = False
        self._say_nothing()
        self.where: str | None = None  # the page in the last picture, None when not known

    def _say_nothing(self) -> None:
        self.why: str | None = None  # why the description in the last picture has made no check, as far as that is known
        self.found: tuple[Row, Spot | None] | None = None  # the row it belongs to, and its slot
        self.sure = False  # whether these two speak of two pictures: one alone says nothing
        self.untold: str | None = None  # where `why` is None and no check was made: `ONE_PICTURE` or `NO_ROW`, for a report

    def _see(self, now: float) -> None:
        """Takes in where the list is, and forgets what is no longer true."""
        if self._list != self.slots.number:
            self.forget()
        self.where = self.slots.page
        if self.slots.read:
            if self._page not in (None, self.where):  # turned: a hover since the bar was last read can be of either page
                self._waiting = [hover for hover in self._waiting if hover.last <= self._read]
            self._page, self._read = self.where, now

    def look(self, now: float, rows: Sequence[Row | None], sight: Sight | str | None, in_view: Collection[int] | None = None, plain: Collection[int] = ()) -> list[Tie]:
        """Takes in one new picture of the shop (`sight`: None when no description is open, or `NOT_SEEN`), and gives the hovers that are now known to belong to a row.
        `in_view`: the rows, read or not, whose text is wholly in plain view, but for the pointer's hand; None where that is not known. `plain`: those that nothing lies over
        although they do not read."""
        self._waiting = [hover for hover in self._waiting if not self._over(hover, now)]  # before anything: a later description brings none back
        self._see(now)
        self._in_plain = frozenset(plain)
        read = {i: row for i, row in enumerate(rows) if row is not None}
        unread = frozenset(range(len(rows))) - read.keys()
        dim = None if in_view is None else frozenset(range(len(rows))) - frozenset(in_view)
        # The page is shorter than it seemed during a hover: covered empty places, or a row that nobody read went and those below it moved up
        self._waiting = [hover for hover in self._waiting if hover.where != self.where or hover.length <= len(rows)]
        if self._hover is not None and self._hover.where == self.where and self._hover.length > len(rows):
            self._hover = None
        # While the place of the list is not known, nothing read is kept, and a hover has only its own two pictures
        known = self._known.setdefault(self.where, {}) if self.where is not None else {}
        before = frozenset(known)
        known.update(read)
        for hover in self._waiting:
            if hover.where == self.where:
                hover.rows.update(read)
        self._hover, last = None, self._hover
        self._note(sight, len(rows), read, unread)
        self._follow(sight, read)
        sight = None if sight == NOT_SEEN else sight
        if self._old is not None:
            last = None
        if sight is not None:
            if last is not None and (last.sight, last.where) == (sight, self.where) and not any(
                    kind(last.latest[i]) != kind(row) for i, row in read.items() if i in last.latest):  # else the list scrolled between the two
                self._hover = last
                was = last.seen
                if self.where is None:  # the list may have scrolled unseen, so a row counts only when it reads alike in both
                    last.rows = {i: row for i, row in read.items() if i in last.latest}
                else:
                    last.rows.update(read)
                last.last, last.unread, last.dim, last.latest, last.plain = now, unread, dim, read, last.plain & self._in_plain
                last.pairs.append(was.and_in(last.seen))
                if last not in self._waiting:
                    self._waiting.append(last)
            else:
                self._hover = Hover(sight, self.where, now, before, dict(read), unread, read, length=len(rows), dim=dim, plain=self._in_plain)
            if self._of_the_list(self._hover, known):
                self._listed = now
        ties, still = [], []
        for hover in self._waiting:
            found = None if hover.sight.edge else hover.row()  # rule 2: moved by the edge, the box does not say where the mouse is
            if found == WAITING:
                if hover.where is not None:
                    still.append(hover)
            elif isinstance(found, int):
                row, numbers = hover.rows[found], hover.sight.numbers
                if hover.told != (found, row.sold):
                    hover.told = found, row.sold
                    ties.append(Tie(None if hover.where is None else (hover.where, found), row, numbers, numbers.fit(row.name)))
        self._waiting = still
        self._say(last)
        return ties

    def _follow(self, sight: Sight | str | None, read: dict[int, Row]) -> None:
        """A page turned under the mouse leaves the old description for a moment: it belongs to no row until it is gone or says something else. One
        that was only not seen is not gone. A scroll bar that comes into view again with the page that it showed last has turned none, if the box moved
        with the mouse and the row under it reads: so it is where the mouse goes to the right end of a row, and the box leaves the bar. Else it says nothing, as when a window of the
        game closes. Where an edge has moved the box, the pointer can hide its dot, and it looks like none is open: such a one
        is gone after two pictures."""
        if sight == NOT_SEEN:
            return
        if sight is None:
            self._without += 1
            if self._shown is None or not self._shown[0].at_edge or self._without > 1:
                self._shown = self._old = self._turn = None
            return
        if self._old is not None and sight.numbers != self._old:
            self._old = self._turn = None
        elif self._shown is not None and self._shown[0].numbers == sight.numbers:
            before, where, rows, page = self._shown
            changed = any(kind(rows[i]) != kind(row) for i, row in read.items() if i in rows)
            came_out = before.place != sight.place and bool(looked := sight.looked()) and looked <= read.keys()
            if not changed and came_out and where is None and self.where is not None and page == self._told_page:
                if self._turn is None and not self._changed:
                    self._old = None
            elif where != self.where or changed:
                self._changed = changed or None not in (where, self.where) or (self._old is not None and self._changed)
                self._old, self._olds = sight.numbers, 0
                # A bar that only began or ceased to read has turned no page. While it did not read, one can have been turned unseen
                if None not in (where, self.where):
                    self._turn = TURNED
                elif page != self._told_page:
                    self._turn = self._turn or PERHAPS
        self._olds += self._old is not None
        self._shown, self._without = (sight, self.where, read, self._told_page), 0

    def _note(self, sight: Sight | str | None, length: int, read: Mapping[int, Row], unread: frozenset[int]) -> None:
        """Keeps what `_say` asks for: what stays unread also with the mouse away, and whether the page is still the one of the bar's last reading."""
        if sight is None:
            self._bars = [*self._bars, self.slots.read][-2:]
            if self.where is not None:
                self._bare[self.where] = [*self._bare.get(self.where, ()), unread][-2:]
                self._plain[self.where] = [*self._plain.get(self.where, ()), self._in_plain][-2:]
        if self.slots.read:
            self._length, self._turned = length, False
        elif self.where is None and self._page is not None:
            before = self._known[self._page]
            self._turned = self._turned or length != self._length or any(i in before and kind(before[i]) != kind(row) for i, row in read.items())

    @property
    def _last_page(self) -> str | None:
        """The page whose rows can be under the mouse: the one shown, or, while that is not known, the one before, as far as no picture speaks against it."""
        return self.where if self.where is not None or self._turned else self._page

    @property
    def _told_page(self) -> tuple[int, str | None]:
        """That page and the list it is of, to be compared with those of another picture."""
        return self.slots.number, self._last_page

    @property
    def perhaps_turned(self) -> bool:
        """Whether the description in the last picture can be an old one, of another page, as far as `one_row` knows."""
        return self._turn == PERHAPS

    def _over(self, hover: Hover, now: float) -> bool:
        """Rule 5: whether the time of a row still missing is over. One known here before the hover has it from the last picture with a
        description of the list, so that rows can be hovered one after another."""
        missing = hover.looked() - hover.rows.keys()
        return any(now - (max(hover.last, self._listed) if i in hover.before else hover.last) > WAIT + HAIR for i in missing)

    @staticmethod
    def _of_the_list(hover: Hover, known: Mapping[int, Row]) -> bool:
        """Whether the description has the name of a row known at its place, with no unread row well above. A window over the list seldom
        shows one that has."""
        name, now = hover.sight.numbers.name, replace(hover, pairs=[hover.seen])
        under = [i for i, (x, y, width, height) in enumerate(hover.sight.places)
                 if any(x <= at < x + width and y <= down < y + height for at, down in hover.sight.points)]
        named = [i for i in under if name and i in known and verdict.shows(known[i].name, name)]
        return bool(named) and all(now.clear_above(i) for i in named)

    def _say(self, last: Hover | None) -> None:
        """Works out what can be said of the description in the last picture; `last` is the one in the picture before, unless that belongs to no row. It decides nothing."""
        self._say_nothing()
        hover = self._hover
        if hover is None:
            return
        again = last is not None and last is not hover and last.sight.numbers == hover.sight.numbers  # the same item, though the mouse moved or the bar came into view
        moved = again and last.sight.place != hover.sight.place
        self.sure = bool(hover.pairs) or again or self._old is not None
        if not hover.sight.numbers.needs_check:
            return
        if self._old is not None:  # it belongs to no row until it is gone; for one picture the game shows it so itself
            self.why = (LIST_CHANGED if self._changed else self._page_why) if self._olds >= STAYS and self._may_be_here(hover) else None
        if not hover.pairs and not moved:
            self.untold = None if self.why is not None else ONE_PICTURE if self._old is None or self._olds < STAYS else NO_ROW
            return
        found = None if hover.sight.edge else hover.row()
        if isinstance(found, int):
            self.found = hover.rows[found], None if hover.where is None else (hover.where, found)
        self.why = self._why(hover, found, hover.stays_plain() & last.stays_plain() if moved else hover.stays_plain())
        if moved and not (self.why in (STATS_UNREAD, STATS_UNFIT, HOLD_THE_END, ROW_ABOVE, WINDOW_OVER, ROW_UNREADABLE, PAGE_UNREADABLE) or (self.why == EDGE and last.sight.edge)
                          or (self.why == ROW_COVERED and self.waits(hover.sight.numbers, self.rows_of(hover)))):  # these hold wherever the mouse is on that row
            self.why = MOUSE_MOVED if self.why not in (None, EDGE) or (self.found is not None and hover.where is not None) else None
        self.untold = None if self.why is not None or self.found is not None else NEVER_SEEN if self._may_be_here(hover) else NO_ROW

    def _row_of(self, hover: Hover, i: int) -> Row | None:
        """The row at this place, as the hover read it or as it was known before."""
        return hover.rows.get(i, self._known.get(self._last_page, {}).get(i))

    def _may_be_here(self, hover: Hover) -> bool:
        """Whether a row in question can be the item's, as far as is known."""
        return any((row := self._row_of(hover, i)) is None or hover.sight.numbers.may_be(row) for i in hover.in_question())

    @property
    def _page_why(self) -> str:
        """Why the page is not known: whether the bar did not read in the last two pictures without a description either."""
        return PAGE_UNKNOWN if len(self._bars) < 2 or any(self._bars) else PAGE_UNREADABLE

    def _why(self, hover: Hover, found: int | str | None, plain: Collection[int]) -> str | None:
        """Why this hover makes no check, whatever is checked already (`main` knows that); None where no row in question can be the item's, as with a piece of
        the player's own inventory. What is wrong with the numbers comes first: nothing done about the row would help then.
        Where the row, or the scroll bar, did not read in the last two pictures without a description either, it says so: to move the mouse away would do nothing. But of a row
        that something may have covered then, or lies over now, it says nothing: mostly the player's own inventory lies over it, and the item is in there. `plain`: the unread rows that
        nothing lies over now."""
        numbers, edge = hover.sight.numbers, hover.sight.edge
        bare = self._bare.get(self._last_page, ())
        never = (bare[0] & bare[1]) - hover.rows.keys() if len(bare) == 2 else set()
        in_plain = self._plain.get(self._last_page, ())
        unreadable = never & in_plain[0] & in_plain[1] & plain if len(in_plain) == 2 else set()
        possible = {i for i in hover.in_question() - (never - unreadable) if (row := self._row_of(hover, i)) is None or numbers.may_be(row)}
        if not possible:
            return None
        asked = {i for i in hover.in_question() if edge or hover.clear_above(i)}
        if not numbers.read:
            return STATS_UNREAD
        if numbers.name and not numbers.fit(numbers.name):
            return STATS_UNFIT
        if possible <= never:
            return ROW_UNREADABLE
        if not (possible - never) & asked:
            if all(hover.window_shows(i, hover.lately) for i in possible - never):
                return WINDOW_OVER
            # Only where the hand is found: elsewhere, as in a browser's pictures, it is a cover like any other, and no place on the row would count
            elsewhere = hover.sight.exact and not hover.sight.at_the_end and (not hover.sight.on_text or hover.looked() & hover.unread)
            return HOLD_THE_END if elsewhere and any(hover.clear_above(i, True) for i in possible - never) else ROW_ABOVE
        if edge:
            return EDGE
        if isinstance(found, int):
            return self._page_why if hover.where is None else None  # its check, if it has one, is of no slot
        if found == WAITING and not any(i in hover.rows and numbers.may_be(hover.rows[i]) for i in asked):
            return (ROW_UNSURE if hover.looked() & unreadable else None) if hover.looked() & never else self._page_why if hover.where is None else ROW_COVERED
        return None if found is None else ROW_UNSURE

    @staticmethod
    def rows_of(hover: Hover) -> tuple[frozenset[int], str | None]:
        """The rows the mouse can be on, and their page. At an edge nothing says which."""
        return frozenset() if hover.sight.edge else frozenset(hover.looked()), hover.where

    @property
    def shown(self) -> tuple[Numbers, tuple[frozenset[int], str | None]] | None:
        """The description in the last picture, and the rows it can be of."""
        return None if self._hover is None else (self._hover.sight.numbers, self.rows_of(self._hover))

    @property
    def seen(self) -> dict[str, Any] | None:
        """What the last picture showed of the hover, for a report: rows by their number in sight, from 1. None without a description."""
        hover = self._hover
        if hover is None:
            return None
        sight, (unread, dim, _) = hover.sight, hover.seen
        return {"stats_read": sight.numbers.read, "mouse": "hand" if sight.exact else "edge" if sight.edge else "box", "page": self.where,
                "rows_in_question": [i + 1 for i in sorted(hover.in_question())], "rows_not_read": [i + 1 for i in sorted(unread)],
                "rows_with_text_in_view": [i + 1 for i in range(len(sight.places)) if dim is not None and i not in dim]}

    @property
    def one_row(self) -> tuple[Row, Spot] | None:
        """The one row that the description in the last picture can belong to, by all that was read on its page now or before, with its slot: for what is told
        alone. None where a row in question was never read, where two can be the item's, where another window may lie there, or where the description is an old
        one (see `perhaps_turned` too). Where neither the name nor the numbers read, only a mouse on a single row says which it is."""
        hover, page = self._hover, self._last_page
        if hover is None or page is None or self._turn == TURNED:
            return None
        numbers, asked, rows = hover.sight.numbers, hover.in_question(), {**self._known.get(page, {}), **hover.latest}
        if not asked <= rows.keys() or (numbers.name and not numbers.needs_check):
            return None
        if numbers.name or numbers.read:
            asked = {i for i in asked if numbers.may_be(rows[i])}
        elif hover.where is None:
            return None
        if len(asked) != 1:
            return None
        found, = asked
        return (rows[found], (page, found)) if hover.clear_above(found) else None

    @property
    def unfit_row(self) -> tuple[Row, Spot] | None:
        """The one row in question, with its slot, where the name did not read and the numbers are of no such piece: they speak against its check. None as for `one_row`."""
        hover = self._hover
        if hover is None or hover.where is None or self._turn is not None or hover.sight.numbers.name or not hover.sight.numbers.read or len(asked := hover.in_question()) != 1:
            return None
        found, = asked
        row = self._known[hover.where].get(found)
        return (row, (hover.where, found)) if row is not None and not hover.sight.numbers.may_be(row) and hover.clear_above(found) else None

    @property
    def unread_slot(self) -> Spot | None:
        """The one slot in question, where its row was never read here and the page is known: for what is told alone. None as for `one_row`."""
        hover = self._hover
        if hover is None or hover.where is None or self._turn is not None or len(asked := hover.in_question()) != 1:
            return None
        found, = asked
        return (hover.where, found) if found not in self._known[hover.where] and hover.clear_above(found) else None

    def row_at(self, spot: Spot) -> Row | None:
        """The row read last in this slot, or None."""
        return self._known.get(spot[0], {}).get(spot[1])

    def waits(self, numbers: Numbers, rows: tuple[frozenset[int], str | None]) -> bool:
        """Whether a hover with these numbers over these rows waits for one of them to be read."""
        return any(hover.sight.numbers == numbers and self.rows_of(hover) == rows for hover in self._waiting)

    def concerned(self) -> list[tuple[Row, Spot | None]]:
        """The rows known here, with their slots, that the description in the last picture can belong to; while the page is not known, those of the one before."""
        page = self._last_page
        known = self._known.get(page, {})
        if self._hover is None:
            return []
        return [(known[i], (page, i)) for i in sorted(self._hover.in_question() & known.keys()) if self._hover.sight.numbers.may_be(known[i])]
