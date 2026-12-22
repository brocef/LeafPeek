"""The pages of another player's shop: the parts of its list that a visitor saw, told apart by where the scroll bar's thumb was.

`Visit.rows` counts each row as often as the most it was seen in one picture, so equal rows on different pages count once. When a
visit proves that its pages share no row, `Pages.more` says how many more there are. **Only what says how many rows a shop lists uses
it; sales never do**: a visit that skips pages would make some up. The rule rests on two beliefs taken from two recorded lists:
equal steps of the thumb are equal numbers of rows, and the last page is not filled up with rows already shown. docs/design.md has
the decision, and the work item's spec what was tried:
2026-12-13-market-analyzer-count-every-page-of-a-shop-whose-pages-show-the-same-items-telling-the-pages-apart-by-the."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import pairwise
from typing import TYPE_CHECKING

from leafpeek.builtin.player_shop import ROWS, SCROLL_END

if TYPE_CHECKING:  # visits.py imports this file
    from leafpeek.plugins.market_analyzer.visits import Row

NEAR = 1  # pixels that a place of the thumb may be from an even step
MOST_STEPS = 18  # with more, a row of the list is under two pixels of the bar, and uneven steps would look even

def kind_of(row: Row) -> tuple:
    return row.name, row.price, row.per_bundle


@dataclass
class Page:
    rows: tuple[Row, ...]
    since: float  # when these very rows were first seen at the place, and last
    until: float


def even(places: Iterable[int]) -> bool:
    """Whether the thumb's places are those of one list seen page by page: the bar's two ends and even steps between them."""
    places = sorted(places)
    steps = len(places) - 1
    return 1 <= steps <= MOST_STEPS and places[-1] == SCROLL_END and all(abs(place - SCROLL_END * k / steps) <= NEAR for k, place in enumerate(places))


def against(upper: Page, lower: Page, rows: int, prices: bool, sold: bool) -> bool:
    """Whether two neighbouring pages show that the lower one is not the upper one scrolled by so many `rows`, for a row that both would
    then show: they show another item or bundle there; the lower page has no row there; where `prices` are evidence, they show another
    price; or, where `sold` rows are, one showed it sold and the other in stock at a later time. A sale explains the opposite order."""
    for k, above in enumerate(upper.rows[rows:]):
        if k >= len(lower.rows):
            return True
        below = lower.rows[k]
        if (above.name, above.per_bundle) != (below.name, below.per_bundle) or prices and above.price != below.price:
            return True
        if sold and above.sold != below.sold:
            gone, there = (upper, lower) if above.sold else (lower, upper)
            if gone.since < there.until:
                return True
    return False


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
        elif page is None and even(self.held):
            self.held = {}  # a place more than one list has: its length may have changed
        if page is not None and any(old.sold and not new.sold for old, new in zip(page.rows, rows)):
            self.restocked = True
        if page is not None and page.rows == rows:
            page.until = now
        else:
            self.held[place] = Page(rows, before[0], now)

    def reopened(self) -> None:
        """The visit had ended and goes on: the window was out of sight for `visits.GONE` seconds or more, so the seller may have changed
        the list. A shorter closing is not told of, since it looks like a covered window."""
        self.held, self.last = {}, None

    def apart(self) -> bool:
        """Whether the visit proves that its pages share no row. Every place read must be held, and the places must fit one list, so
        that all steps are the same number of rows. Then a step of 1 to 5 rows must be ruled out: by every pair of neighbours through
        their items alone, or by two pairs, prices and sold rows too. One pair is not enough there, since a price changed or a row
        restocked between two pages can mislead it."""
        if self.read != set(self.held) or not even(self.held):
            return False
        pairs = list(pairwise(page for _, page in sorted(self.held.items())))
        scrolls = range(1, ROWS)
        return (all(against(*pair, rows, False, False) for pair in pairs for rows in scrolls)
                or all(sum(against(*pair, rows, True, not self.restocked) for pair in pairs) >= 2 for rows in scrolls))

    def more(self, gathered: Counter) -> dict[Row, int]:
        """How many more of each row the list has than `gathered` holds, where the pages prove it: for each item, price and bundle of
        which they show more rows in all. Below zero for a row's older reading, which the pages no longer show."""
        if not self.apart():
            return {}
        shown = Counter(row for page in self.held.values() for row in page.rows)
        before, now = Counter(), Counter()
        for rows, kinds in ((gathered, before), (shown, now)):
            for row, times in rows.items():
                kinds[kind_of(row)] += times
        return {row: more for row in gathered | shown if now[kind_of(row)] > before[kind_of(row)] and (more := shown[row] - gathered[row])}
