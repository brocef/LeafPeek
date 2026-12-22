"""The pages of another player's shop: the parts of its list that a visitor saw, told apart by where the scroll bar's thumb was.

`Visit.rows` counts each row as often as the most it was seen in one picture, so equal rows on different pages count once. When a
visit proves that its pages share no row, `Pages.more` says how many more there are. **Only what says how many rows a shop lists uses
it; sales never do**: a visit that skips pages would make some up. The rule rests on two beliefs taken from two recorded lists:
equal steps of the thumb are equal numbers of rows, and the last page is not filled up with rows already shown. docs/design.md has
the decision, and the work item's spec what was tried:
2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:  # visits.py imports this file
    from leafpeek.plugins.market_analyzer.visits import Row


def kind_of(row: Row) -> tuple:
    return row.name, row.price, row.per_bundle


@dataclass
class Page:
    rows: tuple[Row, ...]
    since: float  # when these very rows were first seen at the place, and last
    until: float


@dataclass
class Pages:
    held: dict[int, Page] = field(default_factory=dict)  # by the thumb's place
    read: set[int] = field(default_factory=set)  # every place the thumb was read at, never forgotten
    restocked: bool = False  # whether a sold row was seen in stock again at its place
    last: tuple[float, int, tuple[Row, ...]] | None = None  # the newest picture, when its place and every row were read

    def take(self, now: float, place: int | None, picture: Sequence[Row | None]) -> None:
        """Takes in a new picture: a page is what two pictures in a row show alike, the thumb's place and every row read."""
        before, self.last = self.last, None
        if place is None:
            return
        self.read.add(place)
        if not picture or None in picture:
            return
        rows = tuple(picture)
        self.last = now, place, rows
        if before is None or before[1:] != (place, rows):
            return
        page = self.held.get(place)
        if page is not None and [kind_of(r) for r in page.rows] != [kind_of(r) for r in rows]:
            self.held, page = {}, None  # the list itself changed
        if page is not None and any(old.sold and not new.sold for old, new in zip(page.rows, rows)):
            self.restocked = True
        if page is not None and page.rows == rows:
            page.until = now
        else:
            self.held[place] = Page(rows, before[0], now)

    def reopened(self) -> None:
        """The window was closed meanwhile, so the seller may have changed the list."""
        self.held, self.last = {}, None
