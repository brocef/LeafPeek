"""Which pieces of an item one shop has sold, each once, however many of its visits saw it (`sales`). `Store.sold` asks it, for the web page and for
market prices alike. Nothing here knows the database, and nothing draws.

The rule: the fewest sales that explain all that was seen. Two things tell of one. A visit that shows more sold rows of one price and bundle than are
known saw a sale, whether or not anybody hovered it. And a check (`checks.Check`) is one piece in every visit that has it: it sold after it was last seen
for sale, and by the first visit that saw it sold. Work item
2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

from leafpeek.plugins.market_analyzer.checks import PAGE

Priced = tuple[int, int]  # a price and its bundle: an item's sold rows alike in both are only counted
Piece = tuple[Priced, str, int, float]  # what makes a check one piece in all visits of a shop: also its stats, as stored, its slots left, and when it was read
Between = tuple[int, int]  # a piece was sold after the first of these visits, and by the second


@dataclass(frozen=True)
class Seen:
    """What one visit saw of the item, and how much of the shop's list."""
    sold: Mapping[Priced, int] = field(default_factory=dict)  # how many sold rows
    checks: Mapping[Piece, tuple[bool, bool]] = field(default_factory=dict)  # each of its checks: whether the piece was sold, and whether the check ended
    last: int = 0  # the last slot in sight; 0 in a visit from before slots were stored
    read: int = 0  # how many slots were read
    certain: bool = True  # whether every slot's number is
    slots: Mapping[int, tuple[Priced, bool]] = field(default_factory=dict)  # the item's rows whose slot is certain, and whether each was sold
    places: Mapping[Piece, int] = field(default_factory=dict)  # the slot of each check, where it is certain


def _long(visits: Sequence[Seen]) -> list[bool]:
    """Whether the visits before or after each one say that the shop had three pages or more then: the nearest that tells showed a certain slot past the
    first page. In a shop of two pages none is, since its last page is never certain (`7?`)."""
    found = [False] * len(visits)
    for order in (range(len(visits)), range(len(visits) - 1, -1, -1)):
        three = False
        for number in order:
            seen = visits[number]
            found[number] |= three
            if seen.certain and (seen.last > PAGE or 0 < seen.last == seen.read < PAGE):
                three = seen.last > PAGE
    return found


def _whole(visits: Sequence[Seen]) -> list[bool]:
    """Whether each visit shows that sold rows it does not have were cleared: it read its whole list, to a last page that is certain and not full, or as
    far down as any visit before it, since rows only ever move up. A last page that is not certain counts as the second, unless the shop had more."""
    found = []
    deepest: float = 0  # the pages of the longest list that the rows known were seen in
    for seen, three in zip(visits, _long(visits)):
        pages = -(-seen.last // PAGE)
        whole = 0 < seen.last == seen.read and (seen.certain or not three) and (pages >= deepest or (seen.certain and seen.last % PAGE > 0))
        deepest = pages if whole else max(deepest, pages if seen.last or not seen.sold else math.inf)
        found.append(whole)
    return found


def _in_place(then: Seen, now: Seen) -> bool:
    """Whether the item's rows stand in the slots they had then, as far as both visits tell: a piece can have sold since, and rows can have been put up
    after the last one."""
    def shows(seen: Seen, slot: int) -> tuple[Priced, bool] | None | str:
        """The item's row there, "" for something else, None where nobody knows."""
        read = seen.last == seen.read and (seen.certain or slot <= PAGE)
        return seen.slots.get(slot, "" if read and (slot <= seen.last or (seen is now and seen.certain and seen.last % PAGE > 0)) else None)

    for slot in {*then.slots, *now.slots}:
        old, new = shows(then, slot), shows(now, slot)
        if None not in (old, new) and old != new and not (old and new and old[0] == new[0] and new[1]):
            return False
    return True


def _between(visits: Sequence[Seen]) -> dict[Piece, Between]:
    """When each checked piece was sold. Where the check's slot is certain, the visits before it say more: that slot shows the piece as long as the rows
    stand where they stood.

    A check that ended is no sale: the piece went, or another hover in its slot read something else. A row that was sold already when it was hovered
    is a piece seen before where an earlier visit has a sold one with the same stats and slots left."""
    seen: defaultdict[Piece, list[tuple[int, bool]]] = defaultdict(list)
    ended = set()
    for number, visit in enumerate(visits):
        for piece, (sold, end) in visit.checks.items():
            seen[piece].append((number, sold))
            ended |= {piece} if end else set()
    first = {piece: next(number for number, sold in rows if sold) for piece, rows in seen.items() if piece not in ended and any(sold for _, sold in rows)}
    earliest: dict[tuple, int] = {}
    for piece, number in first.items():
        earliest[piece[:3]] = min(number, earliest.get(piece[:3], number))
    found = {}
    for piece, by in first.items():
        if seen[piece][0][1] and earliest[piece[:3]] < by:
            continue
        after, slot, here = max((at for at, sold in seen[piece] if at < by and not sold), default=-1), visits[by].places.get(piece), visits[by]
        for number in range(by - 1, after, -1) if slot is not None else ():
            other = any(at == slot and one[1:3] != piece[1:3] and not visits[number].checks[one][1] for one, at in visits[number].places.items())
            if other or not _in_place(visits[number], here):  # a hover there read something else: another piece
                break
            if slot in visits[number].slots:
                if not visits[number].slots[slot][1]:
                    after = number
                    break
                by = number
        found[piece] = after, by
    return found


def _taken(pieces: Mapping[Piece, Between], dates: Sequence[int]) -> dict[Piece, int]:
    """Which sale is which piece's: the newest that it can be. The pieces last seen for sale choose first, since the fewest are left to them; so as many
    pieces as can be get one."""
    left, found = sorted(dates), {}
    for piece, (after, by) in sorted(pieces.items(), key=lambda one: (-one[1][0], one[1][1], one[0][3])):
        if (when := max((at for at in left if after < at <= by), default=None)) is not None:
            left.remove(when)
            found[piece] = when
    return found


def sales(visits: Sequence[Seen]) -> list[tuple[int, Priced, Piece | None, int]]:
    """Each piece sold in one shop, from all its visits, the oldest first: the visit that first saw it sold, its price and bundle, its check, and how many
    rows. Those without a check that one visit saw sold together are one entry."""
    due: defaultdict[int, list[tuple[Piece, Between]]] = defaultdict(list)
    for piece, between in _between(visits).items():
        due[between[1]].append((piece, between))
    known: Counter = Counter()  # the sold rows that can still stand in the shop
    dates: defaultdict[Priced, list[int]] = defaultdict(list)  # the visit that saw each sale
    pieces: defaultdict[Priced, dict[Piece, Between]] = defaultdict(dict)
    for number, (seen, whole) in enumerate(zip(visits, _whole(visits))):
        for piece, between in due[number]:
            pieces[piece[0]][piece] = between
        new = {piece[0] for piece, _ in due[number]}
        for priced in {*seen.sold, *new, *(known if whole else ())}:
            now = seen.sold.get(priced, 0)
            dates[priced] += [number] * (now - known[priced])
            # A piece that is none of the sales known is one more, though so many rows were not in sight at once: no later visit counts it again
            more = len(pieces[priced]) - len(_taken(pieces[priced], dates[priced])) if priced in new else 0
            dates[priced] += [number] * more
            known[priced] = now if whole else max(now, known[priced]) + more
    found: list[tuple[int, Priced, Piece | None, int]] = []
    for priced, seen_sold in dates.items():
        taken = _taken(pieces[priced], seen_sold)
        found += [(number, priced, piece, 1) for piece, number in taken.items()]
        found += [(number, priced, None, rows) for number, rows in (Counter(seen_sold) - Counter(taken.values())).items()]
    return sorted(found, key=lambda one: (one[0], one[1], one[2] is None, one[2][3] if one[2] else 0))
