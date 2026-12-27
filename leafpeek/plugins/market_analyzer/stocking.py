"""The whole list of the player's own shop, followed while it is stocked.

A player's shop turns whole pages, so at most six rows are in sight. `Listed` puts the pages together: a new row always goes to the list's end, and a row
taken back moves all rows after it up by one. So a row that still stands at its place on a later page says that nothing before it was
taken out, and the pages before are as they were seen last. Where what a picture shows has no such explanation, the list is not known until each of
its pages was seen again.
A count is believed only once two pictures that read the row show it.
Work item: 2026-12-26-the-own-shop-the-open-store-button-says-when-the-shop-is-open."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, NamedTuple

from leafpeek.builtin.player_shop import ROWS, SCROLL_END

if TYPE_CHECKING:
    from leafpeek.plugins.market_analyzer.visits import Row

AT_ONCE = 4  # nobody puts up or takes back so many rows between two pictures


class Page(NamedTuple):
    """The page that a picture shows, by the scroll bar."""
    first: bool  # whether it has the list's first row
    last: bool  # and its last one
    position: int  # where the bar's thumb stands


def page_of(first: bool | None, last: bool | None, position: int | None) -> Page | None:
    """None when the bar does not read."""
    if first is None or last is None or not (first or last or position is not None):
        return None
    return Page(first, last, 0 if first else SCROLL_END if last else position)


class Place(NamedTuple):
    """A row of the list, and whether two pictures that read it showed it alike."""
    row: Row
    twice: bool


def _stands(position: int, page: int, pages: int) -> bool:
    """Whether the bar's thumb stands there on this page, from 0, of a list of so many."""
    return abs(page * SCROLL_END / (pages - 1) - position) <= 1


def _rows(picture: Sequence[Row | None], known: int) -> list[Row | None]:
    """The rows of a page that had so many. What does not read after them is perhaps an empty place that something covers, and is left out."""
    view = list(picture)
    while len(view) > known and view[-1] is None:
        view.pop()
    return view


def _next_page(old: Sequence[object], view: Sequence[object], before: Page | None, page: Page) -> bool:
    """Whether the list has a new last page: the one in sight until now was full, and too few rows are left for some of it to have been taken back."""
    return len(old) == ROWS and 0 < len(view) <= ROWS - AT_ONCE and before is not None and before.last and page.last and not page.first


class Listed:
    """The rows of the whole list, from the first to the last. It can hold a row too many, where one of two that show the same was taken out and no page looks other
    than before; the item is then compared with nothing until both would be seen."""

    def __init__(self) -> None:
        self.rows: list[Place | None] | None = None  # None while the list is not known; in it, None for a row that never was read
        self._pages: dict[int, list[Place | None]] = {}  # until then, what each page showed, by where the thumb stood
        self._page: Page | None = None  # the page last seen
        self._ends = True  # whether the last page was seen to end where the list does, with nothing covered after it
        self._between = False  # whether the list can have a page between its first and its last one, though none was seen since the list was last known

    def forget(self) -> None:
        """The shop was out of sight: every page can have changed."""
        self.rows, self._pages, self._page = None, {}, None

    def known(self) -> list[Row] | None:
        """All rows, or None while one is not known."""
        return None if self.rows is None or not self._ends or None in self.rows else [place.row for place in self.rows]

    def certain(self) -> bool:
        """Whether all rows are known, with their counts."""
        return self.known() is not None and all(place.twice for place in self.rows)

    def take(self, picture: Sequence[Row | None], page: Page | None, stocking: bool) -> None:
        """Takes in one picture. While the shop is stocked a row keeps its count, and one that does not read can be changed; once it is open, some can only be sold."""
        if page is None:
            return

        def fits(was: Place | None, row: Row | None) -> bool:
            if was is None or row is None:
                return True
            return was.row.kind == row.kind and (not was.twice or was.row.shows == row.shows or not stocking and row.left <= was.row.left)

        def after(was: Place | None, row: Row | None) -> Place | None:
            if row is None:
                return was and was._replace(twice=was.twice and not stocking)
            return Place(row, was is not None and was.row.shows == row.shows)

        length = None
        if self.rows is not None:
            self._between = len(self.rows) >= 2 * ROWS
            self.rows, length = self._follow(picture, page, fits, after)
            self._pages = {}
        if self.rows is None:
            length = self._gather(picture, page, fits, after)
        if page.last and (stocking or length == len(picture)):  # nothing is put up in an open shop
            self._ends = length == len(picture)
        self._page = page

    def _follow(self, picture: Sequence[Row | None], page: Page, fits: Callable, after: Callable) -> tuple[list[Place | None] | None, int]:
        """The list after this picture of one of its pages, or None when nobody can say, and how many rows the page has."""
        rows, pages = self.rows, max(1, -(-len(self.rows) // ROWS))
        if page.first or page.last:
            at = 0 if page.first else (pages - 1) * ROWS
        else:
            at = next((n * ROWS for n in range(1, pages - 1) if _stands(page.position, n, pages)), None)
        if at is None and pages == 2 and len(picture) == ROWS and _stands(page.position, 1, 3):  # there is a page between the two, not seen until now
            return [*rows[:ROWS], *(after(None, row) for row in picture), *rows[ROWS:]], ROWS
        if at is None or page.first and page.last is not (pages == 1):
            return None, 0
        old = rows[at:at + ROWS]
        view = _rows(picture, len(old))

        def shown(rows: list[Place | None], at: int) -> list[Place | None] | None:
            """These rows with what the picture reads from place `at` on, or None when it shows others."""
            now = rows[at:at + ROWS]
            return [*rows[:at], *map(after, now, view), *rows[at + ROWS:]] if len(now) == len(view) and all(map(fits, now, view)) else None

        def alone(k: int) -> bool:
            """Whether this row still stands where it was, and no other one is like it: then nothing before it was taken out."""
            if old[k] is None or view[k] is None or not fits(old[k], view[k]):
                return False
            kind = view[k].kind
            return sum(place is not None and place.row.kind == kind for place in rows) == 1 == sum(row is not None and row.kind == kind for row in view)

        found = shown(rows, at)
        if found is None and not page.last:  # perhaps one row was taken back
            ways = [now for gone in range(at + ROWS) if (now := shown(rows[:gone] + rows[gone + 1:], at)) is not None]
            found = ways[0] if ways and all(way == ways[0] for way in ways) else None
        elif found is None and _next_page(old, view, self._page, page):
            found = [*rows, *(after(None, row) for row in view)]
        elif found is None and at and len(view) == ROWS and len(old) <= ROWS - AT_ONCE:  # the last page is gone, and this is the one before
            found = shown(rows[:at], at - ROWS)
        elif found is None:
            both = min(len(old), len(view))
            other = next((k for k in range(both) if not fits(old[k], view[k])), both)
            again = self._page == page  # the picture before showed this page too, so a row can only have been put up after the others
            if page.first or len(old) < len(view) + AT_ONCE and any(map(alone, range(both))) or again and other == both < len(view):
                # On a page that is shorter now a row moved up from below the one taken out, so one that does not read is known only above a row that still stands in its place
                stand = other if len(view) >= len(old) else max((k for k in range(other) if alone(k)), default=0)
                found = [*rows[:at], *(after(old[k] if k < other and (row is not None or k < stand) else None, row) for k, row in enumerate(view))]
        return found, len(view)

    def _gather(self, picture: Sequence[Row | None], page: Page, fits: Callable, after: Callable) -> int:
        """Puts the list together from its pages, once each was seen, and says how many rows this one has. A list of which only the first and the last page were seen is
        taken to have no other, unless something said that it has."""
        old = self._pages.get(page.position, [])
        view = _rows(picture, len(old))
        if not (page.first or page.last) or _next_page(old, view, self._page, page):
            self._between = True
        if not all(map(fits, old, view)) or len(view) < len(old):  # rows went from this page, so the others can have changed
            self._pages, old = {}, []
        self._pages[page.position] = [after(old[k] if k < len(old) else None, row) for k, row in enumerate(view)]
        places = [page.position] if page.first and page.last else sorted(self._pages)
        if not page.first or not page.last:
            if len(places) < 2 + self._between or not all(_stands(place, n, len(places)) for n, place in enumerate(places)):
                return len(view)
        if all(len(self._pages[place]) == ROWS for place in places[:-1]):
            self.rows = [row for place in places for row in self._pages[place]]
        return len(view)
