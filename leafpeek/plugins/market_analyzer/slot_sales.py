"""What surely sold between two sights of a player's shop, by the places of its rows (`sold_between`). Nothing here knows the database, and nothing draws.

A list changes in three ways: a row is sold from, a row is taken out and those below it move up, and a row is put up at the end. Every way in which the
first list can have become the second is tried, and of an item only the least counts that any of them sells. So a sale is never counted that something seen can
explain otherwise. A row that did not read, a page that was not in sight and an end that was not seen can be anything.

What a sight cannot tell: a shop set up anew with the same rows in the same order and fewer in stock looks sold from.
Work item: 2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Mapping
from typing import NamedTuple

from leafpeek.plugins.market_analyzer.checks import PAGE, Kind

MOST_PAGES = 3  # a themed shop has 18 places, a plain one 12 (the owner, 2026-12-22)
MORE_OUT = 1  # ways with so many rows more taken out than the fewest needed count too: taking out one is ordinary. With 2, fewer true sales were found


class Place(NamedTuple):
    """What a place of the list showed."""
    kind: Kind
    count: int | None  # None: not known
    sold: bool = False
    whole: bool = False  # a stack of throwing stars, which sells whole: another count is another stack, and one of it is one item


class Sight(NamedTuple):
    """What a visit knows of the list: its places by number, from 1, None where one was in sight and did not read. Those of a last page whose number is not certain
    are numbered as if the shop had two pages, as `checks.Checks.slots` has them, and `pages` is None then."""
    places: Mapping[int, Place | None]
    pages: int | None


List = tuple[Place | None, ...]


def _page(places: Mapping[int, Place | None], first: int, rows: int) -> List:
    return tuple(places.get(first + k) for k in range(1, rows + 1))


def _lists(sight: Sight, most: int) -> Iterator[List]:
    """Every list that this can be a sight of, None for a row that nobody knows. `most`: the pages it can have, where the sight does not say."""
    for pages in (sight.pages,) if sight.pages else range(2, most + 1):
        seen_as = PAGE * ((sight.pages or 2) - 1)  # where the last page's numbers begin in the sight
        last = {number - seen_as: place for number, place in sight.places.items() if number > seen_as}
        read = max((k for k, place in last.items() if place is not None), default=0)
        # What does not read after the last row that did can be a row or an empty place that something covers
        for rows in range(max(read, 1), max(last) + 1) if last else range(1, PAGE + 1):
            yield _page(sight.places, 0, PAGE * (pages - 1)) + _page(last, 0, rows) if sight.pages else (
                _page(sight.places, 0, PAGE) + (None,) * (PAGE * (pages - 2)) + _page(last, 0, rows))


def _least(old: Place | None, new: Place | None) -> int | None:
    """The least that was sold when the one became the other, in bundles, or None when it is another row."""
    if old is None or new is None:
        return 0
    if old.kind != new.kind or old.sold and not new.sold:
        return None
    if new.sold:
        return 0 if old.sold else 1 if old.whole or not old.count else old.count
    if None in (old.count, new.count):
        return 0
    if old.whole:
        return 0 if old.count == new.count else None
    return old.count - new.count if new.count <= old.count else None


def _sold(then: List, now: List, kind: Kind | None) -> int | None:
    """The least that was sold of a kind when `now` is `then` without some of its rows, or None when it is not."""
    out = len(then) - len(now)
    best: list[int | None] = [0] + [None] * out  # after so many rows of `then`, by how many of them were taken out
    for i, old in enumerate(then):
        for gone in range(min(out, i + 1), -1, -1):
            ways = [best[gone - 1]] if gone and best[gone - 1] is not None else []  # this one was taken out
            if best[gone] is not None and i - gone >= 0 and i - gone < len(now) and (sold := _least(old, now[i - gone])) is not None:
                ways.append(best[gone] + (sold if old is not None and old.kind == kind else 0))
            best[gone] = min(ways, default=None)
    return best[out]


def _ways(then: Sight, now: Sight) -> list[tuple[List, List]]:
    """The pairs of lists of which the second can have come from the first."""
    most = max(then.pages or 0, now.pages or 0) or MOST_PAGES
    pairs = [(old, new) for old in _lists(then, max(most, 2)) for new in _lists(now, max(most, 2))]
    found: list[tuple[List, List]] = []
    fewest = None
    for old, new in sorted((pair for pair in pairs if len(pair[0]) >= len(pair[1])), key=lambda pair: len(pair[0]) - len(pair[1])):
        out = len(old) - len(new)
        if fewest is not None and out > fewest + MORE_OUT:
            break
        if _sold(old, new, None) is not None:
            fewest = out if fewest is None else fewest
            found.append((old, new))
    # Else rows were put up. The list then grew at its end; where rows were taken out too, the shop was set up anew, and nothing says what sold
    return found or [(old, new[:len(old)]) for old, new in pairs if len(new) > len(old) and _sold(old, new[:len(old)], None) is not None]


def sold_between(then: Sight, now: Sight) -> Counter[Kind]:
    """What surely sold of each item, price and bundle from the last sight of a shop to this one, in bundles, or in stacks of what sells whole."""
    kinds = {place.kind for place in then.places.values() if place is not None} & {place.kind for place in now.places.values() if place is not None}
    ways = _ways(then, now) if kinds else []
    return +Counter({kind: min(_sold(old, new, kind) for old, new in ways) for kind in sorted(kinds)} if ways else {})
