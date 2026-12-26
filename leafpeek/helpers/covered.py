"""Remembering the parts of a list that the mouse covers, such as a shop's rows or the inventory's slots.

A reader gives a covered row as None: it never guesses (design 6.5). The game state keeps whole values only, so a picture
with one covered row is a new, complete value in which that row is gone (design 7.3). A program that wants to keep showing
the row keeps its own memory of the earlier pictures it was given, and this module says when a covered place may take
what was remembered there: only while everything read shows that the list has not moved. The memory is the program's own,
not the game state's. Any plugin may use it; like every interface before 1.0 it may still change (design 1.3).

The rule, for a list read now (the picture) against the memory of the last one:

(a) every field of the key (what says where the list is, such as the scroll bar's position) that is known both now and in
    the memory is the same; a field that is None on either side is unknown, not different, unless the caller asks
    (`unknown_differs`) that a field unknown on either side be taken as a change;
(b) the list has the same number of places;
(c) at least one place is read both now and in the memory;
(d) every place read both now and in the memory holds the same entry, by the caller's `same`;
(e) at no other shift do the places read match the memory, counting only shifts that compare at least one pair of places
    read both times: a shift that compares nothing proves nothing either way.

The weak case. Within one shop, the title and the seller never change when its list scrolls, so only the scroll bar's three
fields can show a scroll. When they are unread in either picture (common on Windows: the description box and the pointer's hand
cover the bar in 7 of 14 covered shop pictures), the rows alone decide, and a list that scrolled so that the rows read happen to
match the memory in place, at no other shift comparing read rows, is not caught: for example rows S, S, S, S, S, T scrolled down
one to S, S, S, S, T, T with rows 1 to 5 covered keeps row 5 as S. Whatever is kept by this relaxed rule must therefore be shown
as remembered, with its age, never as read now, as the Debugger does. A program that cannot mark it passes `unknown_differs=True`,
so that a scroll bar unread in either picture, or in both, refuses: the Market Analyzer does, and draws what it keeps unmarked (a price label
has no age). That is acceptable only with the strict key: a row it keeps wrongly then needs the bar read and unchanged in both
pictures, a case it already accepted before this rule was shared. The real fix is the scroll bar thumb's rule (item
2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved).

Work items: 2026-12-13-debugger-overlay-keep-drawing-what-was-read-before-when-the-mouse-covers-it-from-the-game-state,
which moved the rule here from the Market Analyzer and changed it after the owner's Windows pictures, and
2026-12-10-market-analyzer-keep-a-covered-row-s-deal-label-while-the-scroll-bar-s-thumb-has-not-moved.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

Place = tuple[Any, Any, float]  # an entry (None where nothing is known), where it is, and when it was last read whole
Kept = tuple[Any, Any, float, bool]  # the same, and whether it is shown from the memory (in whole or in part)
Same = Callable[[Any, Any], bool]
Complete = Callable[[Any, Any], tuple[Any, bool]]  # an entry read now, the one remembered: the entry with its unknown fields filled, and whether any was


@dataclass
class Memory:
    key: tuple
    places: list[Place]


def unchanged(now: Any, then: Any) -> tuple[Any, bool]:
    """The `complete` of entries that are always read whole: nothing is filled."""
    return now, False


def pairs(memory: Sequence[Place], picture: Sequence[tuple[Any, Any]], shift: int) -> list[tuple[Any, Any]]:
    """The entries read now and in the memory `shift` places further on, where both are read."""
    return [(entry, memory[at + shift][0]) for at, (entry, _) in enumerate(picture)
            if entry is not None and 0 <= at + shift < len(memory) and memory[at + shift][0] is not None]


def _same_key(then: tuple, now: tuple, unknown_differs: bool) -> bool:
    if unknown_differs:
        return None not in now and tuple(then) == tuple(now)  # unread twice does not say that the list stands where it stood
    return len(then) == len(now) and all(a is None or b is None or a == b for a, b in zip(then, now))


def unmoved(memory: Memory | None, key: tuple, picture: Sequence[tuple[Any, Any]], same: Same, shifts: Iterable[int] | None = None,
            unknown_differs: bool = False) -> bool:
    """Whether the list has surely not moved since the memory was taken: conditions (a) to (e) above. `picture` is the list read
    now, each place an entry (None where it is not read) and where it is. `shifts` are the other shifts to rule out (default:
    every one, for a list that scrolls by single places). `unknown_differs`: a key field unknown on either side is a change."""
    if memory is None or not _same_key(memory.key, key, unknown_differs) or len(memory.places) != len(picture):
        return False
    here = pairs(memory.places, picture, 0)
    if not here or not all(same(now, then) for now, then in here):
        return False
    n = len(picture)
    for shift in range(-(n - 1), n) if shifts is None else shifts:
        if shift and (compared := pairs(memory.places, picture, shift)) and all(same(now, then) for now, then in compared):
            return False
    return True


def remember(memory: Memory | None, key: tuple, picture: Sequence[tuple[Any, Any]], read_at: float, same: Same,
             complete: Complete = unchanged, shifts: Iterable[int] | None = None, unknown_differs: bool = False) -> tuple[Memory, list[Kept]]:
    """The places to show now, and the memory to keep for the next picture (the same list). When the list has surely not moved,
    a place not read now takes the remembered entry, place and time; a place read in part is completed from the memory
    (`complete`) and keeps the remembered time; a place read whole takes `read_at`. Otherwise every place is as read now, and a
    place not read is remembered as None: an entry is never brought back across a picture that showed the list may have moved."""
    kept: list[Kept] = []
    if unmoved(memory, key, picture, same, shifts, unknown_differs):
        for (entry, place), (then, where, when) in zip(picture, memory.places):
            if entry is None:
                kept.append((then, where, when, then is not None) if then is not None else (None, place, read_at, False))
            elif then is not None and (filled := complete(entry, then))[1]:
                kept.append((filled[0], place, when, True))
            else:
                kept.append((entry, place, read_at, False))
    else:
        kept = [(entry, place, read_at, False) for entry, place in picture]
    return Memory(tuple(key), [(entry, place, when) for entry, place, when, _ in kept]), kept
