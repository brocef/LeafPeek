"""Which pieces of an item one shop has sold, each once, however many of its visits saw it (`sales`). `Store.sold` asks it, for the web page and for
market prices alike. Nothing here knows the database, and nothing draws.

Two things say that a piece was sold. A check (`checks.Check`) is one piece in every visit that has it. And a visit that shows more sold rows of one
price and bundle than were known saw a sale, whether or not anybody hovered it. A sale that both tell of counts once. Work item
2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from leafpeek.plugins.market_analyzer.checks import PAGE

Priced = tuple[int, int]  # a price and its bundle: an item's sold rows alike in both are only counted
Piece = tuple[Priced, str, float]  # what makes a check one piece in all visits of a shop: also its stats, as stored, and when it was read


@dataclass(frozen=True)
class Seen:
    """What one visit saw of the item, and how much of the shop's list."""
    sold: Mapping[Priced, int] = field(default_factory=dict)  # how many sold rows
    checks: Mapping[Piece, tuple[bool, bool]] = field(default_factory=dict)  # each of its checks: whether the piece was sold, and whether the check ended
    last: int = 0  # the last slot in sight; 0 in a visit from before slots were stored
    read: int = 0  # how many slots were read
    certain: bool = True  # whether every slot's number is


def _rises(visits: Sequence[Seen]) -> dict[Priced, list[int]]:
    """The visits that showed more sold rows than were known, each as often as there were more. A visit that shows fewer says that rows were cleared
    only when it read its whole list, to a last page that is not full, or as far down as any visit before it: rows only ever move up."""
    known: Counter = Counter()
    found: defaultdict[Priced, list[int]] = defaultdict(list)
    deepest: float = 0  # the pages of the longest list that the rows known were seen in
    for number, seen in enumerate(visits):
        pages = -(-seen.last // PAGE)
        whole = 0 < seen.last == seen.read and (pages >= deepest or (seen.certain and seen.last % PAGE > 0))
        for priced in {*known, *seen.sold}:
            now = seen.sold.get(priced, 0)
            found[priced] += [number] * (now - known[priced])
            known[priced] = now if whole else max(now, known[priced])
        deepest = pages if whole else max(deepest, pages if seen.last or not seen.sold else math.inf)
    return found


def sales(visits: Sequence[Seen]) -> list[tuple[int, Priced, Piece | None, int]]:
    """Each piece sold in one shop, from all its visits, the oldest first: the visit that first saw it sold, its price and bundle, its check, and how many
    rows. Those without a check that one visit saw sold together are one entry.

    - A check that ended is no sale: the piece went, or another hover in its slot read something else.
    - A row that was sold already when it was hovered is a piece seen before where an earlier visit has a sold one with the same stats.
    - Every other piece takes the place of one of `_rises`: the newest that is not later than the first visit that has its check as sold, nor as early
      as the last that has it for sale. Without one, that first visit counts."""
    seen: defaultdict[Piece, list[tuple[int, bool]]] = defaultdict(list)
    ended = set()
    for number, visit in enumerate(visits):
        for piece, (sold, end) in visit.checks.items():
            seen[piece].append((number, sold))
            ended |= {piece} if end else set()
    first = {piece: next(number for number, sold in rows if sold) for piece, rows in seen.items() if piece not in ended and any(sold for _, sold in rows)}
    earliest: dict[tuple[Priced, str], int] = {}
    for (priced, stats, _), number in first.items():
        earliest[priced, stats] = min(number, earliest.get((priced, stats), number))
    left, found = _rises(visits), []
    # Those seen for sale come first, since fewer of the rises can be theirs
    for piece, number in sorted(first.items(), key=lambda one: (seen[one[0]][0][1], one[1], one[0][2])):
        priced, stats, _ = piece
        if seen[piece][0][1] and earliest[priced, stats] < number:
            continue
        for_sale = max((at for at, sold in seen[piece] if at < number and not sold), default=-1)
        when = max((at for at in left.get(priced, ()) if for_sale < at <= number), default=None)
        if when is not None:
            left[priced].remove(when)
        found.append((number if when is None else when, priced, piece, 1))
    found += [(number, priced, None, rows) for priced, numbers in left.items() for number, rows in Counter(numbers).items()]
    return sorted(found, key=lambda one: (one[0], one[1], one[2] is None, one[2][2] if one[2] else 0))
