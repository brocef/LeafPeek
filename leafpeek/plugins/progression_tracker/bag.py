"""Counts what came into one tab of the inventory and what went: the game's messages, corrected by what the player shows of the tab.

It knows no clock, no panel and no file, so the made-up grinds (tests/made_up_grinds.py) can run it as the tracker does. Times are the
pictures' own, on the clock of `event.time`."""

from __future__ import annotations

import math
from bisect import bisect_right
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field
from typing import NamedTuple

SLOTS = 30  # the places in sight at once
# A gain's message is first read at most this many seconds after the item lay in the bag. A first look settles in the same time.
LATE = 2.0
ASK = 60.0  # seconds from Start in which the bag must be shown for `checked`
# Seconds after one was seen to go in which a message of one tells of the same one, picked up again; and after a stack left its place, a message
# of as many. In the use tab only a stack counts as thrown down that left at once: arrows, throwing stars and potions are used several at a
# time, and arrows are also dropped by the bundle.
BACK = 30.0
A_SECOND = 10  # more of one stack than this nobody uses in a second: two or three shots with three arrows each
MOST_COVERED = 10  # places that may be covered after End in a tab that still counts as seen: a hand and the description under it

JOIN = 10.0  # the most seconds between the readings of a larger tab's top and end that make a whole tab together
FRESH = 10.0  # seconds: what was last read longer before the newest look than this, as under a hand that rests, is not `checked`

# A place holds a `Thing`, or is EMPTY, or has something in plain view that has no name here (UNNAMED). None: it was not read.
EMPTY, UNNAMED = "", "?"
# How the end of a larger tab is laid under its top. An end more than five rows further down has nothing in common with it.
IN_A_ROW, MOST_ROWS = 5, 5
IN_COMMON = 3  # different names that both must have
# Which part of a tab is in sight (the reader's `inventory_part`): one that needs no scrolling is seen whole; any other part is the row of the
# scroll bar at which its handle begins, between the top and the end.
WHOLE, TOP, END = "whole", 15, 166


class Thing(NamedTuple):
    name: str
    count: int


Place = Thing | str
Placed = tuple[Place, float]  # what lies in a place, and when that was last read


class Look(NamedTuple):
    """One item in one look at a part."""

    at: float  # when the oldest of its places was read; the time of the look for one that is not in the tab
    count: int
    unnamed: int  # how many things had no name in that look


@dataclass
class Sight:
    """What one part of the tab showed since comparing began in it."""

    began: float
    visit: int  # which time that a part came into sight, for the first look
    start: float = 0.0  # when the oldest empty place of the first look was read: from then on a thing that was not there is new
    first_at: float = 0.0  # the first look, once it has settled
    at: float = 0.0  # the newest look
    beside_the_hand: bool = False  # it took what lies under a resting hand as it was
    unsure: set[str] = field(default_factory=set)  # items of which more may lie under that hand
    # For a tab that is whole only since its top and end were laid together: how many more than told its parts had found by then, and used
    before: dict[str, tuple[int, int]] = field(default_factory=dict)
    settled: bool = False  # the first look is no longer replaced by newer ones
    changed: bool = False  # something came or went while it settled
    places: Sequence[Placed] = ()
    first: dict[str, Look] = field(default_factory=dict)
    newest: dict[str, Look] = field(default_factory=dict)
    fell: set[str] = field(default_factory=set)  # items of which some were seen to go, or whose rise is not wholly a gain


class Told:
    """The messages of one name in the order of their times, with running sums, so that a long session takes no longer to ask than a short one."""

    def __init__(self) -> None:
        self.times: list[float] = []
        self.counts: list[tuple[int, bool]] = []  # how many, and whether they were picked up again after they had been seen to go
        self.sums: list[tuple[int, int]] = [(0, 0)]  # of the messages before each one and of all: how many, and how many of them picked up again

    def add(self, time: float, count: int, again: bool = False) -> None:
        i = bisect_right(self.times, time)
        self.times.insert(i, time)
        self.counts.insert(i, (count, again))
        self._sum_from(i)

    def _sum_from(self, i: int) -> None:
        del self.sums[i + 1:]
        for count, again in self.counts[i:]:
            told, back = self.sums[-1]
            self.sums.append((told + count, back + count * again))

    def between(self, after: float, until: float) -> tuple[int, int]:
        """How many were told after the one time and by the other, and how many of them had only been picked up again."""
        i, j = bisect_right(self.times, after), bisect_right(self.times, until)
        return (self.sums[j][0] - self.sums[i][0], self.sums[j][1] - self.sums[i][1]) if i < j else (0, 0)

    def bring_forward(self, to: float, until: float, most: int) -> int:
        """Gives up to `most` of the gains told after `to` and by `until` the time `to`. Returns how many."""
        i, moved = bisect_right(self.times, to), 0
        while moved < most and i < len(self.times) and self.times[i] <= until:
            count, again = self.counts[i]
            take = min(count, most - moved)
            if take == count:
                del self.times[i], self.counts[i]
            else:
                self.counts[i] = count - take, again
            self.add(to, take, again)
            i, moved = i + (take < count) + 1, moved + take
        return moved

    def picked_up(self, after: float, until: float, fits: Callable[[int], bool]) -> bool:
        """Takes the first message in that time that fits for one of things picked up again. Returns whether there was one."""
        for i in range(bisect_right(self.times, after), bisect_right(self.times, until)):
            count, again = self.counts[i]
            if not again and fits(count):
                self.counts[i] = count, True
                self._sum_from(i)
                return True
        return False


class Gone(NamedTuple):
    """Some were seen to go, and the message of picking them up again may still come."""

    at: float
    count: int
    as_many: bool  # whether only a message of as many can tell of them, give or take a tenth: some can be used or gained in the same moment

    def fits(self, count: int) -> bool:
        return abs(count - self.count) <= self.count // 10 if self.as_many else (count > 1) == (self.count > 1)


class Stretch:
    """The looks and the messages between two times at which comparing began anew."""

    def __init__(self) -> None:
        self.sights: dict[float | str, Sight] = {}
        self.messages: dict[str, Told] = {}
        self.gone: dict[str, list[Gone]] = {}  # those whose message may still come
        self.noted: dict[tuple[str, bool], float] = {}  # when one, or several, of a thing were last seen to go

    def add(self, name: str, time: float, count: int, again: bool = False) -> None:
        self.messages.setdefault(name, Told()).add(time, count, again)

    def told(self, name: str, after: float, until: float) -> int:
        return self._between(name, after, until)[0]

    def told_new(self, name: str, after: float, until: float) -> int:
        """Without those that had only been picked up again."""
        told, back = self._between(name, after, until)
        return told - back

    def back(self, name: str) -> int:
        """How many of those told had been seen to go just before, and so are no gain."""
        return self._between(name, -math.inf, math.inf)[1]

    def _between(self, name: str, after: float, until: float) -> tuple[int, int]:
        messages = self.messages.get(name)
        return messages.between(after, until) if messages else (0, 0)

    def bring_forward(self, name: str, to: float, until: float, most: int) -> int:
        messages = self.messages.get(name)
        return messages.bring_forward(to, until, most) if messages else 0

    def went(self, name: str, gone: Gone, now: float) -> None:
        """Some were seen to go. Their message can have come before that was certain."""
        self.noted[name, gone.count > 1] = now
        messages = self.messages.get(name)
        if not messages or not messages.picked_up(gone.at, min(now, gone.at + BACK), gone.fits):
            self.gone[name] = [*(one for one in self.gone.get(name, ()) if now <= one.at + BACK), gone]

    def is_back(self, name: str, time: float, count: int) -> bool:
        """Whether this message tells of some that were seen to go just before."""
        waiting = [gone for gone in self.gone.pop(name, ()) if time <= gone.at + BACK]
        found = next((gone for gone in waiting if gone.at < time and gone.fits(count)), None)
        if found:
            waiting.remove(found)
        if waiting:
            self.gone[name] = waiting
        return found is not None


@dataclass
class Rise:
    """The bag rose by `count` more than was told: the messages of these gains may still come."""

    stretch: Stretch
    name: str
    seen: float
    at: float  # the time of the item's look, which can be older than `seen`
    count: int


def _begins(name: str, short: str) -> bool:
    """Whether this can be the thing that a message names only in part ("Overall Armor DE..."), as the game does where the line is too long.
    The game's letters have the straight apostrophe alone."""
    return short.endswith("...") and name.replace("\N{RIGHT SINGLE QUOTATION MARK}", "'").startswith(short[:-3])


def _sum(found: Sequence[tuple[int, int]]) -> tuple[int, int]:
    gained, used = zip(*found, strict=True) if found else ((), ())
    return sum(gained), sum(used)


def _same(old: Place, new: Place) -> bool:
    return isinstance(old, Thing) and isinstance(new, Thing) and old.name == new.name


def _fewer(old: Place, new: Place) -> int:
    """How many of a thing left its place."""
    return 0 if isinstance(old, str) else old.count - new.count if _same(old, new) else old.count


class Bag:
    def __init__(self, tab: str, start: float = 0.0) -> None:
        self.tab, self.start = tab, start  # `start`: when the session began
        self.collected = tab != "use"  # else its things are also used up
        self.messages: Counter[str] = Counter()  # all that was told
        self._short: set[str] = set()  # the names among them that the game shortened and that could be several things
        self._kept: dict[str, tuple[int, int]] = {}  # of a kept session: what its bag had more than the messages, and what was used
        self._stretches = [Stretch()]
        self._over: dict[str, tuple[int, int]] = {}  # what `_long_over` found
        self._rises: list[Rise] = []
        self._first_message = math.inf
        self.changes = 0  # goes up whenever a count or a mark may be another one
        self.ending = False  # after End, when the player only shows the tab once more
        self._part: float | str | None = None
        self._opened = 0.0  # when it came into sight
        self._before: Sequence[Place | None] | None = None  # the last picture
        self._places: list[Placed | None] = [None] * SLOTS
        self._last: list[Place | None] = [None] * SLOTS  # what each place had, also if it was read only once or is forgotten since
        self._now: list[Placed | None] = [None] * SLOTS  # what each place had when it was last read in any picture, and when that was
        # Of which thing several left a stack from one picture to the next, by the part and the place, until a look shows whether the tab lacks
        # them: thrown down, handed in, moved or read wrong. In the use tab only when they are more than anybody uses in that time.
        self._left: dict[tuple[float | str | None, int], tuple[str, Gone]] = {}
        self._seen: set[str] = set()  # the names of all looks
        self._fitting: dict[str, list[str]] = {}  # what `_fits` found, until there is another name
        self._visit = 0
        self._unnamed = 0
        self._rows: int | None = None  # how many rows further down the end of a larger tab lies than its top, once that is known

    # What comes in

    def keep(self, name: str, gained: int, used: int, messages: int) -> None:
        """Counts from before, of a session that was kept. No look of that time is known, so there is no mark from here on."""
        self.changes += 1
        more, gone = self._kept.get(name, (0, 0))
        self._kept[name] = more + gained - messages, gone + used
        self._tell(name, messages)
        self._first_message = -math.inf

    def _tell(self, name: str, count: int) -> None:
        self.messages[name] += count
        if name.endswith("..."):
            self._short.add(name)

    def told(self, time: float, name: str, count: int) -> None:
        """A message. One of a gain that the bag showed already, a moment before, belongs to that look."""
        self.changes += 1
        self._tell(name, count)
        self._first_message = min(self._first_message, time)
        self._rises = [rise for rise in self._rises if rise.count and time <= rise.seen + LATE]
        again = self._stretches[-1].is_back(name, time, count)
        for rise in self._rises:
            if (rise.name == name or _begins(rise.name, name)) and count:
                matched = min(count, rise.count)
                rise.count -= matched
                count -= matched
                rise.stretch.add(name, min(time, rise.at), matched, again)
                if rise.stretch not in self._stretches[-2:]:
                    self._over.clear()
        if count:
            self._stretches[-1].add(name, time, count, again)

    def look(self, time: float, part: float | str | None, places: Sequence[Place | None]) -> None:
        """One new picture with the tab in it. `part` is None when it cannot be told; such a picture says nothing."""
        if part is None:
            self._before = None
            return
        if part != self._part:
            self.closed()
            self._part, self._visit, self._opened = part, self._visit + 1, time
        changes = self._take(time, places)
        self._before = places
        if changes:
            self._forget_covered(time, changes)
        if all(placed is not None for placed in self._places):
            self._compare(time, part, [placed for placed in self._places if placed is not None])
            self._join(time, part)
        elif self.ending and time - self._opened >= LATE:
            self._look_beside_the_hand(time, part)

    def closed(self) -> None:
        """The tab, or this part of it, is out of sight."""
        self._part = self._before = None
        self._places, self._last, self._now = [None] * SLOTS, [None] * SLOTS, [None] * SLOTS

    def forget(self, another: bool = False) -> None:
        """Comparing begins anew: what happens to the bag now is no gain and no loss. What was found stays. `another`: it may be another
        character's, whose tab can be of another size."""
        self.closed()
        self.changes += 1
        if another:
            self._rows = None
        if self._stretches[-1].sights:
            for name in self._over if len(self._stretches) > 1 else ():
                self._over[name] = _sum([self._over[name], self._correction(self._stretches[-2], name)])
            self._stretches.append(Stretch())
        self._first_message = -math.inf  # no mark from here on

    # What it says

    def names(self) -> set[str]:
        return self._seen.union(self.messages)

    def was_seen(self) -> bool:
        """Whether any look was made, also before comparing began anew."""
        return any(stretch.sights for stretch in self._stretches)

    def count(self, name: str) -> tuple[int, int]:
        """How many were gained, and how many were used or are gone (0 for a tab whose things are only collected). What was told by a
        shortened name counts with the one thing in the bag that it fits; where it fits several, it has a count of its own."""
        fits = self._fits(name) if name in self._short else []
        if len(fits) == 1:
            return 0, 0
        gained, used = self._own(name, fits)
        for short in self._short:
            if _begins(name, short) and self._fits(short) == [name]:
                more, before = self._own(short, [name])
                gained, used = gained + more, used + before
                for stretch in self._stretches:
                    left = self._untold(stretch, short, [name])[1]
                    if (whole := stretch.sights.get(WHOLE)) is None:
                        continue
                    if not self.collected:
                        used += left
                    elif name not in whole.fell:  # the bag rose by less than was told
                        gained -= left
        return gained, used

    def told_of(self, name: str) -> int:
        """How many of this thing's count were told."""
        return self.messages[name] + sum(self.messages[short] for short in self._short if _begins(name, short) and self._fits(short) == [name])

    def _own(self, name: str, fits: Sequence[str]) -> tuple[int, int]:
        """What was told by this very name, set right by the bag. `fits`: for a shortened name, the things that it could be."""
        more, used = self._kept.get(name, (0, 0))
        gained = self.messages[name] + more
        if fits:
            return gained - sum(self._untold(stretch, name, fits)[0] for stretch in self._stretches), used
        return _sum([(gained, used), self._long_over(name), *(self._correction(stretch, name) for stretch in self._stretches[-2:])])

    def _fits(self, short: str) -> list[str]:
        if short not in self._fitting:
            self._fitting[short] = sorted(name for name in self._seen if _begins(name, short))
        return self._fitting[short]

    def _untold(self, stretch: Stretch, short: str, fits: Sequence[str]) -> tuple[int, int]:
        """Of the messages with a shortened name between the looks: how many the bag shows as a rise of the things that they could be, and
        so are counted there; and how many are left."""
        between = [(sight.first[name].at, sight.newest[name].at) for sight in stretch.sights.values() for name in fits if name in sight.newest]
        if not between:
            return 0, 0
        told = stretch.told(short, min(first for first, _ in between), max(newest for _, newest in between))
        shown = min(told, sum(max(0, self._correction(stretch, name)[0]) for name in fits))
        return shown, told - shown

    def looked(self) -> dict[float | str, float]:
        """For each part of the tab that was seen since comparing began: when it was last seen."""
        return {part: sight.at for part, sight in self._stretches[-1].sights.items()}

    def unnamed(self) -> int:
        """How many things of the newest look have no name here."""
        return self._unnamed

    def checked(self, name: str) -> bool:
        """Whether the count is the difference between two looks at the whole tab, the first soon after Start and before any message."""
        whole = self._stretches[-1].sights.get(WHOLE)
        if self.tab != "etc" or whole is None or not whole.settled or whole.changed or name not in whole.newest or name in whole.fell | whole.unsure:
            return False
        if whole.newest[name].at < whole.at - FRESH or whole.before.get(name, (0, 0))[0]:
            return False
        if whole.began > self.start + ASK or self._first_message <= whole.first_at or whole.first[name].at > whole.first_at:
            return False
        stretch = self._stretches[-1]
        later = [self._least(stretch, sight, name) for sight in stretch.sights.values() if sight.at > whole.at]
        names = self._told_as(name)
        if any(least and least[1] for least in later) or any(stretch.told(told, whole.newest[name].at, math.inf) for told in names):
            return False
        # Fewer in the bag than were told: some went between two looks.
        return whole.newest[name].count - whole.first[name].count >= sum(stretch.told(told, whole.first[name].at, whole.newest[name].at) for told in names)

    def _told_as(self, name: str) -> list[str]:
        """The names by which messages may tell of this thing."""
        return [name, *sorted(short for short in self._short if _begins(name, short))]

    # How a look is made

    def _take(self, time: float, places: Sequence[Place | None]) -> list[tuple[Place, Place]]:
        """Takes in each place on which this picture and the last agree. Returns what changed."""
        changes: list[tuple[Place, Place]] = []
        for i, place in enumerate(places):
            if place is None:
                continue
            if (now := self._now[i]) is not None and place != UNNAMED and (went := _fewer(now[0], place)) > (1 if self.collected else A_SECOND * (time - now[1])):
                self._left[self._part, i] = now[0].name, Gone(now[1], went, True)
            self._now[i] = place, time
            if self._before is None or self._before[i] != place:
                if self._last[i] is None:
                    self._last[i] = place
                continue
            held, last = self._places[i], self._last[i]
            if held is not None and place == UNNAMED and isinstance(held[0], Thing) and time - held[1] <= LATE:
                continue  # it lost its name for a moment: the thing stays, with its old time
            if last is not None and last != place:
                changes.append((last, place))
            self._places[i], self._last[i] = (place, time), place
        return changes

    def _forget_covered(self, time: float, changes: Iterable[tuple[Place, Place]]) -> None:
        """What is remembered of a covered place ends when a stack may have been moved, and for an item whose count changed."""
        moved = any(not (isinstance(old, Thing) and isinstance(new, Thing) and old.name == new.name and new.count >= old.count) for old, new in changes)
        touched = {place.name for change in changes for place in change if isinstance(place, Thing)}
        for i, placed in enumerate(self._places):
            if placed is None or placed[1] == time:
                continue
            if moved or isinstance(placed[0], Thing) and placed[0].name in touched:
                self._places[i] = None

    def _look_beside_the_hand(self, time: float, part: float | str) -> None:
        """After End a hand that rests over the tab must not keep it from being seen. What it covers is taken as it lay in the look before,
        unless something may have been moved since. The things under it are left alone, as nobody sees all of them. An empty place under it can
        hold more of anything by now, so beside one a look only raises counts."""
        stretch = self._stretches[-1]
        sight = stretch.sights.get(part)
        if sight is None or sum(placed is None for placed in self._places) > MOST_COVERED:
            return
        under = {place if isinstance(place, str) else place.name for place, _ in (sight.places[i] for i, placed in enumerate(self._places) if placed is None)}
        for (old, _), placed in zip(sight.places, self._places, strict=True):
            if placed is None or placed[0] == old or isinstance(old, Thing) and isinstance(placed[0], Thing) and placed[0].name == old.name:
                continue
            new = placed[0]
            if old != EMPTY or UNNAMED in under or (new.name if isinstance(new, Thing) else new) in under or new == UNNAMED and under != {EMPTY}:
                return
        places = [placed or was for placed, was in zip(self._places, sight.places, strict=True)]
        alone, more = {name for name in under if name not in (EMPTY, UNNAMED)}, set()
        if EMPTY in under:
            now: Counter[str] = Counter()
            for place, _ in places:
                if isinstance(place, Thing):
                    now[place.name] += place.count
            for name in set(now) | set(sight.newest):
                before = sight.newest.get(name, Look(sight.start, 0, 0))
                risen = now[name] - before.count
                (more if risen > sum(stretch.told(told, before.at, time) for told in self._told_as(name)) else alone).add(name)
        self._compare(time, part, places, alone)
        sight.beside_the_hand = True
        sight.unsure |= more - alone

    # How the halves of a larger tab are joined

    def _join(self, time: float, part: float | str) -> None:
        """The top and the end of a tab, seen soon after each other, make one look at the whole tab when they fit in just one way."""
        sights = self._stretches[-1].sights
        top, end = sights.get(TOP), sights.get(END)
        if part not in (TOP, END) or top is None or end is None or min(top.at, end.at) < time - JOIN or top.beside_the_hand or end.beside_the_hand:
            return
        fits = [rows for rows in ([self._rows] if self._rows else range(1, MOST_ROWS + 1)) if self._overlap(top.places, end.places, rows)]
        if len(fits) != 1:
            return
        self._rows = fits[0]
        cut = self._rows * IN_A_ROW
        both = [self._better(a, b) for a, b in zip(top.places[cut:], end.places, strict=False)]
        self._compare(time, WHOLE, [*top.places[:cut], *both, *end.places[SLOTS - cut:]])

    @staticmethod
    def _better(a: Placed, b: Placed) -> Placed:
        """The newer reading of a place in both halves, but never one without the name that the other has."""
        if (a[0] == UNNAMED) != (b[0] == UNNAMED):
            return b if a[0] == UNNAMED else a
        return max(a, b, key=lambda placed: placed[1])

    @staticmethod
    def _overlap(top: Sequence[Placed], end: Sequence[Placed], rows: int) -> bool:
        """Whether no place differs in its item, with enough different names in common. A thing without a name may be any thing."""
        names = set()
        for (a, _), (b, _) in zip(top[rows * IN_A_ROW:], end, strict=False):
            if isinstance(a, Thing) and isinstance(b, Thing):
                if a.name != b.name:
                    return False
                names.add(a.name)
            elif a != b and (UNNAMED not in (a, b) or EMPTY in (a, b)):
                return False
        return len(names) >= IN_COMMON

    # How looks are compared

    def _compare(self, time: float, part: float | str, places: Sequence[Placed], alone: Collection[str] = ()) -> None:
        """`alone`: the items of which this look says nothing."""
        self.changes += 1
        now: Counter[str] = Counter()
        read: dict[str, float] = {}
        for place, at in places:
            if isinstance(place, Thing):
                now[place.name] += place.count
                read[place.name] = min(read.get(place.name, at), at)
        empty = min((at for place, at in places if place == EMPTY), default=time)
        unnamed = self._unnamed = sum(place == UNNAMED for place, _ in places)
        stretch = self._stretches[-1]
        sight = stretch.sights.setdefault(part, Sight(time, self._visit))
        if sight.visit != self._visit or time > sight.began + LATE:
            sight.settled = True
        if not sight.settled:
            sight.fell.clear()
            if part == WHOLE:
                parts = [other for other in stretch.sights.values() if other is not sight]
                sight.before = {name: self._of_parts(stretch, name, parts) for name in set().union(*(other.newest for other in parts))}
        read_anew = [(there, i) for (there, i), (_, gone) in self._left.items() if there == part and places[i][1] > gone.at]
        left = [self._left.pop(place) for place in read_anew]
        arrived, had_unnamed = self._arrived(sight, part, places), any(place == UNNAMED for place, _ in sight.places)
        swapped = self.tab == "equip" and self._some_left(sight, now, unnamed)
        for name in (set(now) | set(sight.newest)).difference(alone):
            look, old = Look(read.get(name, time), now[name], unnamed), sight.newest.get(name)
            before = old if old is not None else Look(sight.start, 0, 0) if sight.places else None
            if before is None:
                sight.first[name] = sight.newest[name] = look
                self._told_while_reading(sight, name, look, time)
                continue
            risen = look.count - before.count
            if risen < 0 and unnamed > before.unnamed and sight.settled:
                continue  # it may only have lost its name
            known = arrived[name] if old is not None else look.count if had_unnamed else arrived[name]
            known = max(0, min(known, risen))  # of the rise, what is no gain: a thing that was there before, or was carried here
            names = self._told_as(name)
            untold = risen - known - sum(stretch.told(told, before.at, look.at) for told in names)
            self._thrown_down(stretch, [gone for of, gone in left if of == name], name, -untold, time)
            if swapped and untold > 0:
                known, untold = known + untold, 0  # a piece that was put on or taken off
                sight.fell.add(name)
            if untold > 0:
                for told in names:
                    untold -= stretch.bring_forward(told, look.at, time, untold)
                self._note_rise(stretch, name, time, look.at, untold)
            if not sight.settled:
                sight.changed = sight.changed or risen != 0
                sight.first[name] = look
                self._told_while_reading(sight, name, look, time)
            else:
                self._go_on(stretch, sight, name, old, look, known, time)
            sight.newest[name] = look
        if not self._seen.issuperset(sight.newest):
            self._seen.update(sight.newest)
            self._fitting = {}
        if not sight.settled:
            sight.start, sight.first_at = empty, time
        sight.places, sight.at, sight.beside_the_hand = places, time, False
        sight.unsure.intersection_update(alone)

    @staticmethod
    def _thrown_down(stretch: Stretch, left: Iterable[Gone], name: str, missing: int, now: float) -> None:
        """`missing` is by how many the tab has fewer than it had and was told. What left a stack was thrown down if that is as
        many, give or take a tenth. When the stack was only moved or read wrong, only what was used meanwhile is missing."""
        for gone in left:
            if missing >= gone.count - gone.count // 10:
                stretch.went(name, gone, now)
                missing -= gone.count

    def _go_on(self, stretch: Stretch, sight: Sight, name: str, old: Look | None, look: Look, known: int, time: float) -> None:
        """Sets what the item is compared with from now on, and notes what went."""
        if old is None:
            sight.first[name] = look if known == look.count else Look(sight.start, known, 0)
            return
        if known:
            sight.first[name] = sight.first[name]._replace(count=sight.first[name].count + known)
            sight.fell.add(name)
        if look.count < old.count:
            for other in (sight, stretch.sights.get(WHOLE, sight)):  # what is seen to go from a part goes from the whole tab
                other.fell.add(name)
            went = old.count - look.count
            # In the use tab such a fall is what was used. Else it may be known already, from the place that it left or from another part.
            if self.collected and stretch.noted.get((name, went > 1), -math.inf) <= sight.at:
                stretch.went(name, Gone(look.at, went, False), time)

    @staticmethod
    def _arrived(sight: Sight, part: float | str, places: Sequence[Placed]) -> Counter[str]:
        """What lies where it did not lie before and need not be a gain: it had no name yet or, in a part of a larger tab, may have been carried."""
        arrived: Counter[str] = Counter()
        for (old, _), (new, _) in zip(sight.places, places, strict=False):
            if isinstance(new, Thing) and (old == UNNAMED or part != WHOLE and not (isinstance(old, Thing) and old.name == new.name)):
                arrived[new.name] += new.count
        return arrived

    @staticmethod
    def _some_left(sight: Sight, now: Counter[str], unnamed: int) -> bool:
        """Whether a piece went since the last look, and did not only lose its name."""
        had_unnamed = sum(place == UNNAMED for place, _ in sight.places)
        return unnamed < had_unnamed or unnamed == had_unnamed and any(now[name] < look.count for name, look in sight.newest.items())

    def _told_while_reading(self, sight: Sight, name: str, look: Look, time: float) -> None:
        """A gain told between the readings of an item's places: nobody knows whether the first look has it."""
        if any(self._stretches[-1].told(told, look.at, time) for told in self._told_as(name)):
            sight.fell.add(name)
            sight.changed = True

    def _note_rise(self, stretch: Stretch, name: str, seen: float, at: float, count: int) -> None:
        for rise in self._rises:
            if rise.name == name and rise.seen == seen:  # the same gain, seen in the part and in the tab that was joined from it
                rise.count = max(rise.count, count)
                return
        self._rises = [rise for rise in self._rises if rise.count and seen <= rise.seen + LATE]
        if count:
            self._rises.append(Rise(stretch, name, seen, at, count))

    # What the looks add to the messages

    @staticmethod
    def _difference(sight: Sight, name: str) -> int | None:
        """How the bag changed between the first look and the newest one. None for an item that it never had."""
        if name not in sight.newest or not (sight.first[name].count or sight.newest[name].count):
            return None
        return sight.newest[name].count - sight.first[name].count

    def _least(self, stretch: Stretch, sight: Sight, name: str) -> tuple[int, int] | None:
        """For an item whose rise in the bag is not all that was gained: how the bag changed, and how many more were gained than was told. None
        for an item that this part never had."""
        difference = self._difference(sight, name)
        if difference is None:
            return None
        return difference, max(0, difference - stretch.told_new(name, sight.first[name].at, sight.newest[name].at))

    def _correction(self, stretch: Stretch, name: str) -> tuple[int, int]:
        """What to add to the messages of this stretch, and how many were used or are gone."""
        more, used = self._found(stretch, name)
        return more - stretch.back(name), used

    def _long_over(self, name: str) -> tuple[int, int]:
        """The same for all stretches but the last two, together. There can be many shops in a session, so each is added once, when it is over; a
        message can still come for the one before the last."""
        if name not in self._over:
            self._over[name] = _sum([self._correction(stretch, name) for stretch in self._stretches[:-2]])
        return self._over[name]

    def _found(self, stretch: Stretch, name: str) -> tuple[int, int]:
        """How many more were gained than was told, without what was only picked up again; and how many were used or are gone."""
        whole = stretch.sights.get(WHOLE)
        if whole is None:
            return self._of_parts(stretch, name, stretch.sights.values())
        gained, used = whole.before.get(name, (0, 0))
        if (least := self._least(stretch, whole, name)) is not None:
            difference, more = least
            told = stretch.told_new(name, whole.first[name].at, whole.newest[name].at)
            risen = difference - told if self.collected and name not in whole.fell else more
            gained += risen
            used += 0 if self.collected else told + risen - difference
        # What a part has more is added where it was first seen after the whole tab; else the whole tab may have some of it already.
        since = whole.newest[name].at if name in whole.newest else whole.at
        parts = self._leasts(stretch, name, [sight for part, sight in stretch.sights.items() if part != WHOLE and sight.at > whole.at])
        gained = max([gained, *((gained if sight.first[name].at >= since else 0) + more for sight, _, more in parts if more)])
        if not self.collected:
            used = max([used, *(-difference for _, difference, _ in parts)])
        return gained, used

    def _leasts(self, stretch: Stretch, name: str, sights: Iterable[Sight]) -> list[tuple[Sight, int, int]]:
        return [(sight, *least) for sight in sights if (least := self._least(stretch, sight, name)) is not None]

    def _of_parts(self, stretch: Stretch, name: str, sights: Iterable[Sight]) -> tuple[int, int]:
        """The same from parts of a larger tab, of which the one that says the most counts."""
        parts = self._leasts(stretch, name, sights)
        if not parts:
            return 0, 0
        return max(more for *_, more in parts), 0 if self.collected else max(0, *(-difference for _, difference, _ in parts))
