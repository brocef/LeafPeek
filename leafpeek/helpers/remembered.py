"""The rows of the open player's shop that were read before and are covered now (`RememberedShop`).

A reader gives a covered row as None, and the game state keeps whole values only (design 7.3), so a row under the mouse is gone from both. This helper
follows the states and says which of the rows read before still stand in the shop's window. **It is for showing only:** what a program stores, counts or
compares must come from the reader's own value, since a row that is covered can have changed.

The rule. A player's shop shows six places, and its scroll bar turns whole pages (the owner, 2026-12-22). For each new picture:

1. **Another seller or title** than remembered is another shop: all is forgotten. While the seller, once known, does not read, old rows are shown only
   with the title and a row that both read as remembered, and nothing is learned: another shop can have been opened meanwhile. For the same reason a page counts as
   left (2) from the first picture without the seller on, and in a shop whose seller never read, after each picture.
2. **The bar reads:** its place names the page. While the page was not left, its rows stay, also with every row covered. It counts as left once another page or no
   shop was in sight, a picture left the page in doubt, or more than `GONE` seconds passed without a state. Then its old rows wait until one reads as it did before,
   and none otherwise. That brings back the whole page while its newest reading is at most `TRUSTED` seconds old. After that a row speaks only for itself and for
   the rows above it: a row taken out moves only those below, and one taken out while another page was open is not seen at once. A row speaks only for those that
   were certain together with it when the page was left. The others wait on until the bar and one of their own read, or one reads otherwise.
3. **The bar does not read:** the page is the one where a row that has no other like it on that page reads as before, and no row reads otherwise. Where a
   second page fits as well, or only alike rows agree, nothing old is shown.
4. **No row reads either:** the page is still the last one where the item under the mouse is, by name, the row remembered just there, where it stands once on that
   page, and where no other page has it there.
5. **Rows that fit no page** are a new page without a name. It gets one from a picture in which the bar reads together with one of these rows.
6. **A row that reads otherwise on the page that the bar names,** one past the list's end, or a list that ends before a row it had: a row was taken out or put
   in, and every page is forgotten. `ShopSlots` says it too where the bar shows that the list has another length.
7. **The item under the mouse is not the row remembered there,** which is covered: the same, so that row, those below it and every other page are forgotten
   (`moved_from`). Only what is certain counts: the page, which one row the mouse is on, a name that the tables have and that is no longer or shorter form of the
   row's, a description that is not left over from the page before, and no unread row well above it, where another window of the game may lie. A row in plain view
   that does not read is no such row.

For 4 and 7: at the picture's edge the hand can be on a row already whose description did not open yet (`descriptions._mouse`). There an item counts as under the
mouse only once it was so, by name and row, in two different pictures running.

In doubt nothing old is shown, and nothing is forgotten: the next sign brings it back. A row is the same by item, price and bundle; its count may fall, and it
may sell. A row of a page that was left says so (`left`) until it is read again: it can have changed. The shop is closed, and all is forgotten, once it was out of
sight for `GONE` seconds and in two pictures.

Work item: 2026-12-23-plugins-keep-showing-what-was-read-before-while-something-covers-it-such-as-the-rows-of-an-open-shop."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

from leafpeek.builtin.descriptions import hovered_points
from leafpeek.builtin.player_shop import PITCH, ROW_PLACE, ROWS
from leafpeek.helpers.shop_slots import BOTTOM, TOP, ShopSlots
from leafpeek.tables import items

GONE = 2.0  # seconds without the shop, and two pictures, after which it is closed: as the Market Analyzer ends a visit
TRUSTED = 60.0  # seconds since a page was last read for which one row that agrees brings back all of it (decided 2026-12-24)


@dataclass(frozen=True)
class RememberedRow:
    """One place of the shop's list, as it can be shown now."""
    entry: Mapping[str, Any] | None  # the row as the reader gave it; None where nothing is known of it
    read_at: float | None = None  # when it was last read
    covered_since: float | None = None  # when the first picture came that did not show it, after the last one that did; None: it is read now
    left: bool = False  # whether its page was left, or can have been, since it was read: show it as remembered at once
    by_bar: bool = False  # whether the scroll bar named its page when it was read as it is here: else only the rows beside it said which page it was

    @property
    def remembered(self) -> bool:
        return self.entry is not None and self.covered_since is not None


@dataclass
class _Kept:
    kind: tuple
    entry: Mapping[str, Any]
    read_at: float
    since: float | None = None
    left: bool = False
    batch: object = None  # the same for the rows that began to wait together
    older: bool = False  # whether its page was left again since: the bar must name the page then
    sure: bool = True  # whether the seller was read with it: else it can be another shop's with the same title
    by_bar: bool = False  # as `RememberedRow` has it


@dataclass
class _Page:
    name: str | None  # as `ShopSlots` names it; None until the bar reads together with one of its rows
    rows: dict[int, _Kept] = field(default_factory=dict)  # certain to stand there while the page is not left
    waiting: dict[int, _Kept] = field(default_factory=dict)  # from before it was left: hidden until a row agrees
    length: int = ROWS  # its rows are no more than this

    @property
    def all(self) -> dict[int, _Kept]:
        return {**self.waiting, **self.rows}

    def agree(self, read: Mapping[int, tuple], older: bool = False) -> set[int]:
        """The places that read as before. Rows from before the page was last left (`older`) count only where the bar names it: they are no sign of which page it is."""
        every = self.all
        return {k for k, kind in read.items() if k in every and every[k].kind == kind and (older or not every[k].older)}

    def clear(self, read: Mapping[int, tuple]) -> bool:
        """Whether a row that no other of the page is like agrees."""
        kinds = Counter(kept.kind for kept in self.all.values())
        return any(kinds[read[k]] == 1 for k in self.agree(read))

    def differs(self, read: Mapping[int, tuple], places: int) -> bool:
        """Whether this list cannot be the page as it was: another row in a place, one past its end, or its end before a row it had."""
        every = self.all
        return any(k >= self.length or (k in every and every[k].kind != kind) for k, kind in read.items()) or any(k >= places for k in every)

    def leave(self) -> None:
        """Makes its rows wait, as a batch of their own. Those that waited already wait on, but for those that can be another shop's."""
        if not self.rows:
            return
        batch = object()
        for kept in self.waiting.values():
            kept.older = True
        for kept in self.rows.values():
            kept.left, kept.batch = True, batch
        self.waiting, self.rows = {**{k: kept for k, kept in self.waiting.items() if kept.sure}, **self.rows}, {}

    def spoken_for(self, read: Mapping[int, tuple], looked: float, bar: bool = False) -> dict[int, _Kept]:
        """The rows that wait and that what is read there now brings back. The caller has seen to it that no row differs."""
        back, agreed = {}, self.waiting.keys() & self.agree(read, older=bar)
        for batch in {self.waiting[k].batch for k in agreed}:
            its = {k: kept for k, kept in self.waiting.items() if kept.batch is batch}
            new = looked - max(kept.read_at for kept in its.values()) <= TRUSTED
            back.update({k: kept for k, kept in its.items() if new or k <= max(its.keys() & agreed)})
        return back

    def take(self, read: Mapping[int, tuple], rows: list, places: int, looked: float, bar: bool, sure: bool) -> None:
        """Takes in what is read there now, and brings back the rows that it speaks for. `bar`: whether the bar was read too, and `sure`: the seller."""
        back = self.spoken_for(read, looked, bar)
        for k, kept in back.items():
            if k not in self.rows:  # else it was read since, and what waits is older
                self.rows[k], kept.older = kept, False
        self.waiting = {k: kept for k, kept in self.waiting.items() if k not in back}
        for k, kind in read.items():
            before = self.rows.get(k)
            self.rows[k] = _Kept(kind, rows[k], looked, sure=sure, by_bar=bar or (before is not None and before.by_bar and before.entry == rows[k]))
        self.length = min(self.length, places)


def _kind(row: Any) -> tuple | None:
    """What stays the same in a row while it is in the shop: as `ShopSlots` compares it."""
    return (row.get("name"), row.get("price"), row.get("per_bundle")) if isinstance(row, Mapping) else None


def _named(row: Mapping[str, Any], name: str) -> bool:
    """Whether a row's name, whole or shortened by the game, is this one."""
    shown = row.get("name") or ""
    return shown == name or (shown.endswith("...") and name.startswith(shown[:-3]))


def _another(row: Mapping[str, Any], name: str) -> bool:
    """Whether a row is surely not of the item that a description names. A name that the tables do not have can be misread, and one that only begins as the other
    does can be read in part."""
    shown = (row.get("name") or "").removesuffix("...")
    return items.known(name) and not name.startswith(shown) and not shown.startswith(name)


class RememberedShop:
    """Follows the open player's shop, state by state. `rows` are its places as they can be shown now, `page` where the list stands, by `ShopSlots`' names, and
    `pages` how many pages it has; each is None while not known. `under_mouse` is the place of the row whose description is open, where that is certain, and
    `moved_from` the first place whose remembered row that description took away in the last picture: what else remembers the list must forget the covered rows from
    there on too. Both count from 0 and are None otherwise."""

    def __init__(self) -> None:
        self._slots = ShopSlots()  # says when the bar shows another list; it is given only what is certain
        self._looked: float | None = None  # when the shop last taken in was read
        self._last = self._shown = None  # when the shop was last in sight, and that picture's time
        self._gone: tuple[float, float | None] | None = None  # the first state without it: its time, and its picture's
        self.forget()

    def forget(self) -> None:
        self._seller: str | None = None
        self._title: str | None = None
        self.rows: tuple[RememberedRow, ...] = ()
        self.page: str | None = None
        self.under_mouse: int | None = None
        self.moved_from: int | None = None
        # The last picture's certain page and the item named then, the page over which that description opened, and in how many pictures of it since
        self._told: tuple[str | None, str | None, str | None, int] = None, None, None, 0
        self._pointed: tuple[str | None, set[int], float] | None = None  # the last picture's item under the mouse, the places it can be on, and when it was read
        self._begin_anew()

    def _begin_anew(self) -> None:
        self._pages: dict[str, _Page] = {}
        self._loose: _Page | None = None  # the last one whose name is not known
        self._now: _Page | None = None  # the page last certain
        self._stayed = False  # whether nothing says that it was left since
        self._slots.forget()

    def _every(self) -> list[_Page]:
        return [*self._pages.values(), *([self._loose] if self._loose is not None else [])]

    @property
    def pages(self) -> int | None:
        return self._slots.pages

    # Following the states

    def follow(self, state: Any) -> None:
        """Takes in a state (`leafpeek.plugin.State`), each picture of the shop once. Give it every state, also those without a shop."""
        shop, now, picture = state.values.get("player_shop"), state.time, state.picture_time
        if shop is not None and shop.visible and isinstance(shop.value, Mapping):
            looked = state.looked_at("player_shop")
            if self._last is not None and now - self._last > GONE:  # nobody told it what was in sight meanwhile
                self._stayed, self._pointed = False, None
            if looked != self._looked or picture is not None:  # else no picture comes, and the values are the last one's
                if looked != self._looked or self._last is None:
                    if self._gone is not None:
                        if self._gone[1] is None and now - self._last >= GONE:  # after a pause: no picture says that the shop stayed
                            self.forget()
                        self._stayed = False
                    self._looked = looked
                    self._take(shop.value, looked, state)
                self._last, self._shown, self._gone = now, picture, None
                return
        if self._last is None:
            return
        self._pointed = None
        if self._gone is None or (picture is not None and self._gone[1] in (None, self._shown)):
            self._gone = (now if self._gone is None else self._gone[0]), picture
            self._cover({}, now)
        if self._over(now, picture):
            self.forget()
            self._last = self._gone = None

    def _over(self, now: float, picture: float | None) -> bool:
        since, first = self._gone
        if picture is not None and picture == self._shown:  # no picture without the shop yet
            return now - since >= GONE
        return now - self._last >= GONE and (picture is None or picture != first)

    def _cover(self, read: Mapping[int, tuple], now: float, page: _Page | None = None) -> None:
        """Notes since when each row is not read."""
        for one in self._every():
            for k, kept in one.all.items():
                if kept.since is None and not (one is page and k in read):
                    kept.since = now

    # One picture

    def _take(self, value: Mapping[str, Any], looked: float, state: Any) -> None:
        rows = list(value.get("rows") or ())[:ROWS]
        read = {k: kind for k, row in enumerate(rows) if (kind := _kind(row)) is not None}
        seller, title = value.get("seller") or None, value.get("title") or None
        bar = self._bar(value)
        learns = self._same_shop(seller, title, read)
        name, under = self._hovered(state, looked)
        page, known = None, {}
        if learns:
            page = self._by_bar(bar, value, read, rows, looked) if bar is not None else self._by_rows(read, rows, looked)
            if page is None and not read and bar is None and seller and self._under_mouse(name, under):
                page = self._now
            shown = page is not None and (bool(seller) or bool(page.agree(read)))
            known = page.rows if shown else {}
        else:
            if title and title == self._title:
                page = self._pages.get(bar) if bar is not None else self._only(read)
            shown = page is not None and bool(page.agree(read)) and not page.differs(read, len(rows))
            if shown:
                page.leave()
                known = {**page.rows, **page.spoken_for(read, looked)}
        self._hear(name, under, page if shown and learns else None, read, value)
        if self.moved_from is not None:
            self._pages, self._loose = {page.name: page}, None
            for kept in (page.rows, page.waiting):
                for k in [k for k in kept if k >= self.moved_from and k not in read]:
                    del kept[k]
        if not seller:
            self._stayed = False  # the next picture can be of another shop with the same title
        self._cover(read, state.time, page if learns else None)
        self.page = page.name if shown else bar if bar is not None else self._likely(read, len(rows))
        places = min(len(rows), page.length) if shown else len(rows)
        self.rows = tuple(RememberedRow(rows[k], looked, by_bar=bar is not None) if k in read
                          else RememberedRow(known[k].entry, known[k].read_at, known[k].since, known[k].left, known[k].by_bar) if k in known
                          else RememberedRow(None) for k in range(places))

    @staticmethod
    def _bar(value: Mapping[str, Any]) -> str | None:
        """The page that the bar names, as `ShopSlots` has it; None when it does not read."""
        first, last, position = (value.get(name) for name in ("first_row_visible", "last_row_visible", "scroll_position"))
        if None in (first, last) or not (first or last or position is not None):
            return None
        return TOP if first else BOTTOM if last else str(position)

    def _same_shop(self, seller: str | None, title: str | None, read: Mapping[int, tuple]) -> bool:
        """Whether the picture is certainly of the shop remembered, or of the first one. Another one makes it forget."""
        if any(a and b and a != b for a, b in ((self._seller, seller), (self._title, title))):
            self.forget()
        elif self._seller is not None and seller is None:
            return False
        elif self._seller is None and self._title is not None and (title is None or (seller and not any(one.agree(read) for one in self._every()))):
            if seller is None:
                return False
            self.forget()  # its seller never read, and nothing says that this is the same one
        self._seller, self._title = seller or self._seller, title or self._title
        return bool(self._seller or self._title)

    def _by_bar(self, bar: str, value: Mapping[str, Any], read: Mapping[int, tuple], rows: list, looked: float) -> _Page:
        given = {**value, "rows": [*rows, *[None] * (ROWS - len(rows))], "seller": None, "title": None}  # covered empty places look like more rows
        number, page, loose, now = self._slots.number, self._pages.get(bar), self._loose, self._now
        self._slots.take(given)
        if self._slots.number != number or (page is not None and page.differs(read, len(rows))):
            self._begin_anew()
            self._slots.take(given)
            page = None
        self._loose = None
        if loose is not None and loose.agree(read) and not loose.differs(read, len(rows)):
            if page is not None and any(k in page.all and page.all[k].kind != kept.kind for k, kept in loose.all.items()):
                page = None  # one of the two is of another page, or of the list as it was
            elif page is not None:
                if not (loose is now and self._stayed):
                    loose.leave()
                page.leave()
                page.waiting = {**{k: kept for k, kept in page.waiting.items() if k not in loose.all}, **loose.waiting}
                page.rows, page.length = loose.rows, min(page.length, loose.length)
                now, self._stayed = page, True
            else:
                page, loose.name = loose, bar
        if page is None:
            page = _Page(bar)
        elif not (page is now and self._stayed):
            page.leave()
        self._pages[bar] = page
        return self._stay(page, read, rows, looked, True)

    def _stay(self, page: _Page, read: Mapping[int, tuple], rows: list, looked: float, bar: bool) -> _Page:
        page.take(read, rows, len(rows), looked, bar, self._seller is not None)
        self._now, self._stayed = page, True
        return page

    def _fits(self, read: Mapping[int, tuple], places: int) -> list[_Page]:
        return [page for page in self._every() if page.agree(read) and not page.differs(read, places)]

    def _only(self, read: Mapping[int, tuple], places: int = ROWS) -> _Page | None:
        fits = self._fits(read, places)
        return fits[0] if len(fits) == 1 and fits[0].clear(read) else None

    def _by_rows(self, read: Mapping[int, tuple], rows: list, looked: float) -> _Page | None:
        if not read:
            return None
        page = self._only(read, len(rows))
        if page is None:
            if self._fits(read, len(rows)):
                self._stayed = False  # it can be another page
                return None
            page = self._loose = _Page(None)
        elif page is not self._loose:
            self._loose = None
        if not (page is self._now and self._stayed):
            page.leave()
        return self._stay(page, read, rows, looked, False)

    def _likely(self, read: Mapping[int, tuple], places: int) -> str | None:
        """In doubt, for the numbers of the rows that are read now: the last page while each of them was read there before, as `ShopSlots` has it."""
        page = self._now
        return page.name if page is not None and read and page.agree(read) == read.keys() and not page.differs(read, places) else None

    def _hear(self, name: str | None, places: set[int], page: _Page | None, read: Mapping[int, tuple], value: Mapping[str, Any]) -> None:
        """Works out `under_mouse` and `moved_from` from what `_hovered` gave. `page` is the one in sight, None where that is not certain."""
        self.under_mouse = self.moved_from = None
        before, item, over, times = self._told
        where = None if page is None else page.name
        if name != item:  # a page turned under the mouse leaves its description for a moment, so the first picture of another page says nothing yet
            over, times = where, 0 if name is None or where is None else 2 if where == before else 1
        else:
            over = over or where
            times = times + 1 if name is not None and where is not None and where == over else 0
        self._told = where, name, over, times
        if times < 2 or len(places) != 1:
            return
        k, = places
        plain = {n for n, covered in enumerate(value.get("covered") or ()) if covered is False}  # in plain view, though not read
        if k >= len(value.get("rows") or ()) or not read.keys() | plain >= set(range(k - 1)):  # it is of no row, or another window may lie there
            return
        every = page.all
        if k in read or k not in every or not _another(every[k].entry, name):
            self.under_mouse = k if k not in read or _named(every[k].entry, name) else None
            return
        self.under_mouse, self.moved_from = k, k - 1 if k and k - 1 not in read else k  # the one above can be the one that is gone

    def _hovered(self, state: Any, looked: float) -> tuple[str | None, set[int]]:
        """The name of the item under the mouse in this picture, and the places of the list that the mouse can be on. None and none where that is not told. Call it
        once for each picture: at the picture's edge it tells no place before the picture before had the same."""
        before, self._pointed = self._pointed, None
        found, box, shop = state.values.get("equipment_numbers"), state.areas.get("descriptions"), state.areas.get("player_shop")
        if box is None or shop is None or found is None or not found.visible or not found.value or state.looked_at("equipment_numbers") < looked:
            return None, set()
        one = found.value[0]
        name, mouse = one.get("name"), one.get("mouse")
        if not name or (mouse is None and one.get("at_edge", True)):
            return name or None, set()
        x, y, width, height = ROW_PLACE
        under = set()
        for across, down in hovered_points(SimpleNamespace(place=one["place"])) if mouse is None else (mouse,):
            across, down = (box.x + across * box.scale - shop.x) / shop.scale, (box.y + down * box.scale - shop.y) / shop.scale
            k = int((down - y) // PITCH)
            if 0 <= k < ROWS and x <= across < x + width and (down - y) % PITCH < height:
                under.add(k)
        at = state.looked_at("equipment_numbers")
        self._pointed = name, under, at
        if one.get("at_edge", True) and (before is None or before[:2] != (name, under) or before[2] >= at):
            return name, set()
        return name, under

    def _under_mouse(self, name: str | None, under: set[int]) -> bool:
        """Whether the item under the mouse is the row remembered there on the last page, which has it once, and on no other page has it there."""
        if not name or self._now is None or not self._stayed:
            return False
        here = [(page, k) for page in self._every() for k in under if k in page.all and _named(page.all[k].entry, name)]
        once = sum(_named(kept.entry, name) for kept in self._now.all.values()) == 1  # else a page turned unseen can have another of its name there
        return once and len(here) == 1 and here[0][0] is self._now and here[0][1] in self._now.rows
