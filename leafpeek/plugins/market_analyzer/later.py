"""The checks of a shop's earlier visits: which row now is a piece whose stats were read then, so that it asks for no hover again (`taken_over`).
Nothing here knows the database, and nothing draws.

Kept is what was seen, never what was concluded. Each earlier visit says what its own slots showed and what was hovered in it, and is compared
directly with the shop now: the fewest changes that explain the difference count (`ways`). A check on a wrong piece is worse than a hover too many,
so where a row can be one of two pieces it gets no check. A visit in between can only speak against a check, and so does what the open visit itself
showed before something in it changed (`Checks.sights`). The reasons and the measurements are in
docs/design.md, "Checks of equipment", and in work item 2026-12-22-market-analyzer-the-overlay-marks-shop-rows-whose-stats-need-a-hover."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping, Sequence, Set
from dataclasses import dataclass, field, replace

from leafpeek.helpers.shop_slots import TOP, Spot
from leafpeek.plugins.market_analyzer.checks import PAGE, Check, Checks, Kind, kind, needs_hover

NEW, UNSEEN = 0, -1  # where a row can come from when it is no slot of then: put up since, or a slot that was not in sight
NOT_STORED = 0  # `Earlier.pages`: no shop has so few, so its numbers agree with no other visit's
TOO_MANY = 10**6  # more changes than any list has rows
Name = tuple[str, int, int, float, tuple, int]  # an item, its price and bundle, when it was read, its stats and slots left: one piece, in every visit that has it


def name_of(check: Check) -> Name:
    return check.name, check.price, check.per_bundle, check.read, check.stats, check.slots


@dataclass(frozen=True, slots=True)
class Shown:
    """What a visit saw in one slot."""
    what: tuple[Kind, bool] | None  # the row and whether it was sold; None: in sight, and not read
    certain: bool = True  # whether the slot's number is; else it is counted as if the shop had two pages (`7?`)
    check: Check | None = None  # the one made by a hover there, never one that was only taken over


@dataclass(frozen=True)
class Earlier:
    """What one earlier visit saw."""
    slots: Mapping[int, Shown]  # none in a visit from before slots were stored
    loose: tuple[Check, ...] = ()  # the checks whose slot is not known
    listings: Mapping[Kind, int] = field(default_factory=dict)  # how many rows of each kind; asked only where no slot was read
    ended: frozenset[Name] = frozenset()  # the checks that ended in it
    sold: frozenset[Name] = frozenset()  # those it had as sold, also where it only took them over
    pages: int | None = None  # how many pages its numbers were counted with, None while not known; `NOT_STORED` in a visit of an older LeafPeek that needed it
    gives: bool = True  # False when its title was not read: it may be of another shop, so it can only speak against a check


def changed(then: Shown | None, now: Shown | None) -> int:
    """1 when a row cannot be the piece it was then: another item or price, for sale after it was sold, or two hovers that read other numbers. A slot not
    seen or not read says nothing."""
    if then is None or now is None or then.what is None or now.what is None:
        return 0
    if then.what != now.what and (then.what[0] != now.what[0] or then.what[1]):
        return 1
    return int(then.check is not None and now.check is not None and then.check.shows() != now.check.shows())


def ways(before: Mapping[int, Shown], now: Mapping[int, Shown], total: int | None, most: int) -> tuple[int, dict[int, set[int]]] | None:
    """The fewest changes between two lists, and for each slot now the slots it can come from in a way with so few (`NEW`: put up since). None when
    they are more than `most`. A row taken out, which moves those below it up, is a change, and so is each of `changed`; a sale and a row put up after
    the last one are none. `total`: the last slot now, or None while the list's end was not seen."""
    length = max(before)
    end = total or max(max(now), length)
    if length <= end and not any(changed(before.get(slot), shown) for slot, shown in now.items()):
        return 0, {slot: {slot if slot <= length else NEW} for slot in now}
    if length - end > most:
        return None
    known: dict[tuple[int, int], int] = {}

    def cost(then: int, slot: int) -> int:
        if (then, slot) not in known:
            known[then, slot] = changed(before.get(then), now.get(slot))
        return known[then, slot]

    # A row moves up by one for each row taken out above it: with `out` of them, row i of then stands in slot i - out. So the table is only as wide
    # as the rows taken out, and it is made wider until it holds as many as the changes found.
    width = min(most, max(2, length - end))
    while True:
        first = [[TOO_MANY] * (width + 1) for _ in range(length + 1)]  # the fewest changes in the rows up to i, `out` of them taken out
        first[0][0] = 0
        for i in range(1, length + 1):
            for out in range(min(i, width) + 1):
                stays = first[i - 1][out] + cost(i, i - out) if 1 <= i - out <= end else TOO_MANY
                first[i][out] = min(stays, first[i - 1][out - 1] + 1 if out else TOO_MANY)
        whole = [first[length][out] if length - out <= end else TOO_MANY for out in range(width + 1)]
        fewest = min(whole)
        if fewest <= width or width >= most:
            break
        width = min(most, 2 * width)
    if fewest > most:
        return None
    rest = [[TOO_MANY] * (width + 1) for _ in range(length + 1)]  # the fewest changes in the rows after i, with `out` taken out up to it
    rest[length] = [0 if length - out <= end else TOO_MANY for out in range(width + 1)]
    for i in range(length - 1, -1, -1):
        for out in range(min(i, width) + 1):
            stays = rest[i + 1][out] + cost(i + 1, i + 1 - out) if i + 1 - out <= end else TOO_MANY
            rest[i][out] = min(stays, rest[i + 1][out + 1] + 1 if out < width else TOO_MANY)
    found: dict[int, set[int]] = {slot: set() for slot in now}
    for i in range(1, length + 1):
        for out in range(min(i - 1, width) + 1):
            if (slot := i - out) in found and first[i - 1][out] + cost(i, slot) + rest[i][out] == fewest:
                found[slot].add(i)
    for out, changes in enumerate(whole):
        if changes == fewest:
            for slot in found:
                if slot > length - out:
                    found[slot].add(NEW)
    return fewest, found


def _pages(slots: Mapping[int, Shown]) -> int:
    return (max(slots) + PAGE - 1) // PAGE


def _read(slots: Mapping[int, Shown]) -> dict[int, Shown]:
    return {slot: shown for slot, shown in slots.items() if shown.what is not None}


def _whole(slots: Mapping[int, Shown], last: int | None) -> bool:
    """Whether every slot of the list was read, up to its last one, and stands at a certain number."""
    read = _read(slots)
    return len(read) == last and all(shown.certain for shown in read.values())


def _alike(now: Mapping[int, Shown]) -> Counter:
    """How many rows of each kind the shop shows."""
    return Counter(shown.what[0] for shown in now.values() if shown.what is not None)


def _first_page(earlier: Earlier, now: Mapping[int, Shown], total: int | None) -> dict[int, set[int]]:
    """`origins` where the two visits counted other numbers of pages: every row past the first page can be any. One of the first page can come from where the first
    pages alone say, and from where all slots say, by the numbers they have: a later page can show that rows moved up. Where all slots together say nothing, it must
    be the only one of its kind in both visits too."""
    first, first_now = ({slot: shown for slot, shown in slots.items() if slot <= PAGE} for slots in (earlier.slots, now))
    came = origins(replace(earlier, slots=first), first_now, None) if first and first_now else None
    every = origins(earlier, now, total)
    then, alike = _alike(earlier.slots), _alike(now)

    def known(slot: int) -> bool:
        what = now[slot].what
        return came is not None and slot <= PAGE and (every is not None or what is None or then[what[0]] <= 1 == alike[what[0]])

    return {slot: came[slot] | (every or came)[slot] if known(slot) else {UNSEEN, *earlier.slots} for slot in now}


def origins(earlier: Earlier, now: Mapping[int, Shown], total: int | None, pages: int | None = None) -> dict[int, set[int]] | None:
    """For each slot now, the slots of an earlier visit it can come from, by the numbers that visit gave them (`NEW`, `UNSEEN`). None when more than a
    third of the rows known have changed: the shop was set up anew, and slots say nothing.

    `pages`: how many the shop has now, as far as known. The number is the fewest that fit the bar's places seen, so it can be too low, and then every number past
    the first page is. Where that visit counted with another one, a row past the first page can be any other (`_first_page`).

    A last page whose number is not certain (`7?`) is tried as each page it can be. The fewest changes decide, rows put up counted too, and of places
    that are equally good every origin is given."""
    if earlier.pages not in (None, 1, pages) and (pages is not None or earlier.pages == NOT_STORED):
        return _first_page(replace(earlier, pages=None), now, total)
    guessed, guessed_now = (any(not shown.certain for shown in slots.values()) for slots in (earlier.slots, now))
    if guessed and guessed_now:
        places = [(0, 0), (0, PAGE), (PAGE, 0)]  # how much further down that page stands, then and now
    else:
        places = [(PAGE * k * guessed, PAGE * k * guessed_now) for k in range(max(_pages(now if guessed else earlier.slots), 2) if guessed or guessed_now else 1)]
    most = min(len(_read(earlier.slots)), len(_read(now))) // 3

    def apart(place: tuple[int, int]) -> int:
        """So many rows were taken out or put up at least."""
        return abs(max(earlier.slots) + place[0] - total - place[1]) if total else 0

    found: list[tuple[int, dict[int, int], int, dict[int, set[int]]]] = []
    for place in sorted(places, key=apart):
        if found and apart(place) > min(one[0] for one in found):
            break  # no place from here on can be better
        numbers = {slot if shown.certain else slot + place[0]: slot for slot, shown in earlier.slots.items()}
        rows = {slot if shown.certain else slot + place[1]: shown for slot, shown in now.items()}
        end = total and total + place[1]
        if (answer := ways({at: earlier.slots[slot] for at, slot in numbers.items()}, rows, end, most)) is not None:
            found.append((answer[0] + max(0, (end or max(rows)) - max(numbers)), numbers, place[1], answer[1]))
    if not found:
        return None
    best = min(one[0] for one in found)
    came: dict[int, set[int]] = {slot: set() for slot in now}
    for changes, numbers, further, where in found:
        if changes == best:
            for slot, shown in now.items():
                came[slot] |= {at and numbers.get(at, UNSEEN) for at in where[slot if shown.certain else slot + further]}  # `NEW`, 0, stays
    return came


def _then(places: Set[int], read: Mapping[int, Shown], end: bool) -> tuple[Shown | None, bool]:
    """The row of an earlier visit that stands in a slot now, which can come from these slots of then (`origins`); and whether that visit speaks against any
    check there: nobody can say which piece it is, or it was not there yet. `read`: the rows it read. `end`: whether it saw the list's end."""
    here = [read[at] for at in places if at in read]
    if here and len(places) == 1:
        return here[0], False
    return None, bool(here) or (places == {NEW} and end)


def _says(earlier: Earlier, now: Mapping[int, Shown], total: int | None, pages: int | None, alike: Mapping[Kind, int], slots: Sequence[int]) -> tuple[set[int], list[tuple[int, Check]]]:
    """What one earlier visit says of these slots now: those it speaks against, for which no older visit is asked, and the checks it has for others.
    `alike`: how many rows of each kind the shop shows now."""
    if not earlier.slots and not earlier.listings:  # it saw the shop empty. One of which nothing read looks the same, which costs a hover only
        return set(slots), []
    read = _read(earlier.slots)
    then = Counter(shown.what[0] for shown in read.values()) if read else Counter(earlier.listings)
    names = {name for name, *_ in then}
    came = origins(earlier, now, total, pages) if read else None
    last = max(earlier.slots, default=0)
    end = last % PAGE > 0  # a last page that is not full was in sight, so nothing stood after it
    whole = end and _whole(earlier.slots, last)
    # A check without a slot can be of a piece on a page not seen. A visit from before slots were stored cannot say which it saw
    sure = _whole(now, total) and (whole or not earlier.slots)
    closed: set[int] = set()
    checks: list[tuple[int, Check]] = []
    for slot in slots:
        shown = now[slot]
        kind, _ = shown.what
        only = then[kind] == 1 == alike[kind]
        piece = None  # the row then that this one is
        if came is not None:
            piece, against = _then(came[slot], read, end)
            if against:
                closed.add(slot)
        elif not then[kind] and (whole or kind[0] in names):  # not there, or at another price
            closed.add(slot)
        elif only and read:
            piece = next(one for one in read.values() if one.what[0] == kind)
        if piece is not None and changed(piece, shown):
            closed.add(slot)
        if slot in closed:
            continue
        if piece is not None and piece.check is not None:
            checks.append((slot, piece.check))
        loose = [check for check in earlier.loose if check.key[0] == kind] if only and sure else []
        if len(loose) == 1 and (shown.what[1] or not loose[0].sold):  # of two, nobody can say which is this one
            checks.append((slot, loose[0]))
    if not earlier.gives:  # a row hovered there asks: an older check can be of the piece that stood there before
        return closed | {slot for slot, _ in checks}, []
    return closed, checks


def taken_over(earlier: Sequence[Earlier], now: Mapping[int, Shown], total: int | None, own: Set[Name], pages: int | None = None) -> dict[int, Check]:
    """The checks of the earlier visits, the newest first, by the slot now in which their piece stands, each `sold` as it is now. `total`: the last slot
    now, or None while the list's end was not seen. `pages`: how many the shop has now, None while not known. `own`: this
    visit's own checks, those that ended too, which are never taken over. One that a visit has as sold is given to no row for sale, however old it is and wherever
    the visits say that it stood."""
    visits = list(earlier)
    while visits and not (visits[-1].loose or any(shown.check for shown in visits[-1].slots.values())):
        visits.pop()  # older than the oldest check: nothing to look for, and nothing to speak against
    alike = _alike(now)
    waiting = [slot for slot, shown in sorted(now.items()) if shown.what is not None and shown.check is None and needs_hover(shown.what[0][0])]
    given: dict[int, Check] = {}
    left_out, sold, known = set(own), set(), set()
    for visit in visits:
        if not waiting:
            break
        left_out |= visit.ended
        sold |= visit.sold
        if not visit.loose and _read(visit.slots) and not any(shown.check for shown in visit.slots.values()):
            sight = visit.pages, tuple(visit.slots.items())
            if sight in known:
                continue  # it shows what a newer one showed, and that one has said all it can
            known.add(sight)
        closed, checks = _says(visit, now, total, pages, alike, waiting)
        for slot, check in checks:
            if slot in given:
                continue
            if (name := name_of(check)) in left_out or (name in sold and not now[slot].what[1]):
                closed.add(slot)  # another piece stands there now, and an older check is of one before it
                continue
            left_out.add(name)
            given[slot] = replace(check, sold=now[slot].what[1])
        waiting = [slot for slot in waiting if slot not in given and slot not in closed]
    return given


def _last_shown(earlier: Sequence[Earlier], now: Mapping[int, Shown], total: int | None, pages: int | None, slot: int) -> Kind | None:
    """The row that the newest earlier visit which says anything of this slot showed there, sold or not. None where it leaves open which one that is."""
    for visit in earlier:
        read = _read(visit.slots)
        if not read:
            if visit.slots or visit.listings:
                continue
            return None  # it saw the shop empty
        if (came := origins(visit, now, total, pages)) is None:
            return None
        piece, against = _then(came[slot], read, max(visit.slots) % PAGE > 0)
        if piece is not None:
            return piece.what[0]
        if against:
            return None
    return None


def seen_then(checks: Checks, spot: Spot, fits: Callable[[Check], bool]) -> Check | None:
    """The check of an earlier visit that the piece in this slot gets once its row reads, if that is still the row last seen there: for a slot in sight whose
    row this visit has not read, and for what is told alone. `fits`: whether a check has what the description says, which is what tests that guess. All else is
    decided as `follow` decides it, and nothing is kept but the answer, since it is asked with every picture."""
    shown, spots = _shown(checks)
    slot = next((slot for slot, at in spots.items() if at == spot), None)
    if slot is None or shown[slot].what is not None:
        return None
    asked = shown, checks.last_slot(), frozenset(map(name_of, checks.own))
    question = asked, checks.pages, slot, len(checks.sights), checks.earlier
    if question != checks.guess[0]:
        checks.guess = question, None
        if (what := _last_shown(checks.earlier, shown, asked[1], checks.pages, slot)) is not None:
            now = {**shown, slot: replace(shown[slot], what=(what, False))}
            found = taken_over(checks.earlier, now, *asked[1:], checks.pages).get(slot)
            if found is not None and not any(slot in _says(sight, now, asked[1], checks.pages, _alike(now), [slot])[0] for _, sight in checks.sights):
                checks.guess = question, found
    found = checks.guess[1]
    return found if found is not None and fits(found) else None


def _keep_sight(checks: Checks, shown: Mapping[int, Shown], spots: Mapping[int, Spot]) -> None:
    """Keeps what this visit's slots showed before, once what they show now does not say it any more: a slot shows another piece or is not known now, or
    a row stands after what was the last one. Places of the bar are compared and not numbers, which change when the number of pages becomes known."""
    if not shown and not checks.empty:  # nothing is known now, which is no empty shop
        return
    at = {spots[slot]: one for slot, one in shown.items()}
    before, checks.last = checks.last, (at, Earlier(shown, pages=checks.pages, gives=False))
    if before is None:
        return
    was, _ = before
    page, row = [(TOP, -1), *was][-1]  # they come in the shop's order
    says_more = any(spot not in at or changed(one, at[spot]) for spot, one in was.items()) or (row + 1 < PAGE and (page, row + 1) in at)
    if says_more and all(before[1] != sight for _, sight in checks.sights):  # a place read a pixel off is the same slot
        checks.sights.append(before)


def _shown(checks: Checks) -> tuple[dict[int, Shown], dict[int, Spot]]:
    """What this visit's slots show, with the checks made in it, and where each stands."""
    shown, spots = {}, {}
    for spot, slot, certain, row, _, held in checks.spots():
        shown[slot], spots[slot] = Shown(None if row is None else (kind(row), row.sold), certain, held), spot
    return shown, spots


def follow(checks: Checks, now: float) -> None:
    """Gives a visit's checks those of the earlier visits, worked out anew when what its slots show or its own checks have changed. What the visit itself
    showed before speaks against them as a visit in between does; a check that only this speaks against ends, since no later visit could tell."""
    shown, spots = _shown(checks)
    if checks.certain:  # a row that only one picture had as sold can be misread: until the second one it counts as for sale, which a sale does not speak against
        _keep_sight(checks, {slot: replace(one, what=(one.what[0], False)) if one.what and spots[slot] in checks.once else one for slot, one in shown.items()}, spots)
    asked = shown, checks.last_slot(), frozenset(map(name_of, checks.own))
    if (asked, spots) == checks.asked:
        return
    before = {name_of(check): check for check in checks.over.values()}
    checks.over = {}
    given = taken_over(checks.earlier, *asked, checks.pages)
    alike, against = _alike(shown), set()
    for _, sight in checks.sights if given else ():
        against |= _says(sight, shown, asked[1], checks.pages, alike, list(given))[0]
    for slot, check in given.items():
        if slot in against:
            checks.end(check, now)
            continue
        same = before.get(name_of(check))
        here = same is not None and check.sold and (same.sold_here or not same.sold)
        checks.over[spots[slot]] = replace(check, spot=spots[slot], sold_here=here)
    checks.asked = (*asked[:2], frozenset(map(name_of, checks.own))), spots  # with those that ended just now: asked again, the answer is the same
