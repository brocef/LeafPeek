"""Questions by chance to single functions of the Market Analyzer. Each has a name and a number, from which the same question comes at any time. They were made
to notice small faults planted in the Rust code (`leafpeek-dev faults`): the ones in `NEEDED` each notice one that nothing else did, and stand in the books of
tools/answers_market_visits.py and tools/answers_market_store.py.

    python tools/answers_market_asked.py visits <file.gz> 1 200     a book of its own with these questions of each function that the visits' book asks
    python tools/answers_market_asked.py visits <file.gz> 1 200 listed (or checks, evenings)     runs of these by chance: what is asked of an object, picture after picture
    python tools/answers_market_asked.py store <file> 1 200         the same for the store's book, not packed

Python's answers are what counts. Every name is made up, or an item of the game."""

from __future__ import annotations

import contextlib
import gzip
import json
import random
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

import answers_market_store as of_store  # noqa: E402
import answers_market_visits as of_visits  # noqa: E402

from leafpeek.helpers.shop_slots import ShopSlots  # noqa: E402
from leafpeek.plugins.market_analyzer import checks, groups, later, slot_sales, sold, stocking, verdict, visits  # noqa: E402
from leafpeek.plugins.market_analyzer import store as store_module  # noqa: E402
from leafpeek.tables import equipment  # noqa: E402

Line = dict[str, Any]
Chance = random.Random
NEEDED: dict[str, tuple[int, ...]] = {
    "compare": (1595, 3597, 4051, 4532, 4988),
    "cost": (160, 2243, 2883, 3132),
    "dates": (1175, 1966, 3824, 5818),
    "judge": (403, 1337),
    "judge_knockback": (457,),
    "knockback": (26, 64),
    "mean": (1129, 3079),
    "most_sold": (151, 3573, 5763, 14153, 15145),
    "origins": (1457, 2529, 4435, 4694, 5262, 10148, 10359, 12306, 13884),
    "pair": (1670, 3801, 3933, 10424),
    "pieces_sold": (1918, 4255, 4941, 6640, 6895, 9681, 9806, 10448, 10859, 13539, 14069, 14635, 15049, 15370, 16636, 37220, 62044),
    "reachable": (21,),
    "same_page": (337, 2676, 2806),
    "taken_over": (6476, 8808, 9689, 16681),
}  # the numbers of each function's questions
NEEDED_RUNS: dict[str, dict[int, int]] = {
    "checks": {
        71: 35, 105: 11, 134: 20, 170: 45, 231: 22, 305: 6, 424: 9, 437: 6, 465: 53, 580: 50, 643: 26,
    },
    "listed": {
        1008: 3, 1199: 12, 1468: 4, 1628: 7, 1676: 4, 2149: 9, 2469: 3, 2529: 3,
    },
    "questions": {
        2040: 2, 2070: 17, 2457: 12, 2519: 9, 2528: 11, 4013: 5, 4033: 2, 4061: 8, 4069: 11, 4140: 5, 4142: 12, 4173: 3, 4212: 7, 4249: 14, 5013: 11, 5017: 1, 5085: 4,
        5115: 12, 5129: 3, 5143: 19, 5188: 23, 5193: 2, 5266: 34, 5269: 5, 5286: 8, 5308: 8, 5319: 3, 5339: 8, 5374: 2,
    },
}  # of "listed" and "checks", and of "questions" (`answers_market_chance.questions`): the number of each run, and how many steps of it
NEEDED_INSIDE: dict[tuple[int, int], int] = {
    (14, 1): 6, (20, 1): 15, (45, 1): 6, (90, 1): 7, (105, 1): 153, (228, 1): 41, (233, 1): 19, (288, 1): 50, (309, 1): 13, (819, 1): 18,
    (10042, 1): 2, (20044, 1): 64, (20052, 1): 139, (20055, 1): 9, (30002, 1): 24, (30010, 1): 50,
    (30039, 1): 346, (30045, 1): 49, (30059, 1): 266, (30062, 1): 68, (30105, 1): 71, (30147, 1): 168, (30198, 1): 224, (30201, 1): 154,
}  # an evening by chance and which of the runs in it, and how many steps of that
PAGE = 6
DAY = 86_400.0
KINDS = (("Opal", 5, 1), ("Garnet", 5, 1), ("Opal", 7, 1), ("Opal", 5, 10), ("Topaz", 9, 1), ("Leaf", 40, 1))


# --- Lists of a shop, then and now ---

def _lists(chance: Chance, kinds: int) -> tuple[list[tuple], list[tuple]]:
    """A shop's list as (kind, count, whether sold), and what became of it: rows sold, sold from, taken out and put up."""
    among = KINDS[:kinds]
    then = [(chance.choice(among), n := chance.choice((None, 0, 1, 2, 3, 5)), n == 0 or chance.random() < 0.15) for _ in range(chance.choice((1, 2, 3, 5, 6, 7, 8, 11, 12, 13, 18, 19)))]
    now = []
    for kind, count, gone in then:
        turn = chance.random()
        if turn < 0.12:
            continue
        if turn < 0.35 and not gone:
            count = chance.choice((0, None, max(0, (count or 1) - 1), (count or 0) + chance.choice((0, 1))))
            gone = count == 0
        now.append((kind if chance.random() < 0.95 else chance.choice(among), count, gone))
    if chance.random() < 0.3:
        now += [(chance.choice(among), chance.choice((1, 2, 3)), False) for _ in range(chance.choice((1, 1, 2, 7)))]
    return then, now[:48] or then


def _in_sight(chance: Chance, its: list) -> tuple[dict[int, Any], int | None, bool]:
    """The places of a list that a visit saw, by number, None where one did not read; how many pages it knows of; and whether the last page's numbers are sure."""
    pages = max(1, -(-len(its) // PAGE))
    seen = [page for page in range(pages) if chance.random() < 0.8] or [0]
    known = pages <= 1 or chance.random() < 0.6
    if not known:
        seen = [page for page in seen if page in (0, pages - 1)] or [0]
    places = {}
    for page in seen:
        first = PAGE * page if known or page == 0 else PAGE
        for k, one in enumerate(its[PAGE * page:PAGE * page + PAGE]):
            if chance.random() < 0.95:
                places[first + k + 1] = one if chance.random() < 0.9 else None
    return places or {1: its[0]}, pages if known else None, known


def _sights(chance: Chance) -> list[slot_sales.Sight]:
    found = []
    whole = chance.random() < 0.2
    for its in _lists(chance, chance.choice((1, 2, 4))):
        places, pages, _ = _in_sight(chance, its)
        if chance.random() < 0.06:
            pages = chance.choice((0, 1, 2, 3))
        found.append(slot_sales.Sight({at: one and slot_sales.Place(one[0], one[1], one[2], whole and one[0][0] == "Opal") for at, one in places.items()}, pages))
    return found


def _sold_between(chance: Chance) -> Line:
    return dict(zip(("then", "now"), _sights(chance)))


def _most_sold(chance: Chance) -> Line:
    then, beside = _sights(chance)
    if chance.random() < 0.3:
        then, beside = beside, then
    return {"then": then, "beside": beside}


PIECES = {"Opal": "War Bow", "Garnet": "Blue Moon", "Topaz": "Green Headband"}  # only equipment is hovered


def _held(chance: Chance, kind: tuple, gone: bool = False, spot: Any = None) -> checks.Check:
    strength = chance.randrange(3)
    return checks.Check(kind[0], None, *kind[1:], (("STR", strength, 0),), 7, 0, None, None, float(chance.randrange(3)), gone, spot=spot)


def _hovered_lists(chance: Chance, kinds: int) -> list[list[tuple]]:
    return [[((PIECES.get(kind[0], kind[0]), *kind[1:]), count, gone) for kind, count, gone in its] for its in _lists(chance, kinds)]


def _shown(chance: Chance, places: dict[int, Any], sure: bool, hovered: float) -> dict[int, later.Shown]:
    return {at: later.Shown(one and (one[0], one[2]), sure or at <= PAGE, _held(chance, one[0], one[2]) if one and chance.random() < hovered else None) for at, one in places.items()}


def _slots(chance: Chance, hovered: tuple[float, float]) -> tuple[list[dict[int, later.Shown]], list[int | None], int | None]:
    pair, pages = [], []
    then, now = _hovered_lists(chance, chance.choice((2, 4, 6)))
    for its, often in zip((then, now), hovered):
        places, many, sure = _in_sight(chance, its)
        pair.append(_shown(chance, places, sure, often))
        pages.append(many)
    return pair, pages, len(now) if pages[1] and chance.random() < 0.6 else None


def _changed(chance: Chance) -> Line:
    (then, now), _, _ = _slots(chance, (0.7, 0.7))
    return {"then": then.get(1), "now": now.get(1)}


def _ways(chance: Chance) -> Line:
    (before, now), _, total = _slots(chance, (0.4, 0.2))
    return {"before": before, "now": now, "total": total, "most": chance.choice((0, 1, 2, 3, 4, 6, 9))}


def _earlier(chance: Chance, slots: dict[int, later.Shown], pages: int | None) -> later.Earlier:
    if chance.random() < 0.1:
        slots = {at: later.Shown(None) for at in slots}
    kinds = [(PIECES[name], *rest) for name, *rest in KINDS[:4]]
    loose = tuple(_held(chance, chance.choice(kinds), chance.random() < 0.2) for _ in range(chance.choice((0, 0, 0, 1, 2))))
    listings = dict(Counter(one.what[0] for one in slots.values() if one.what))
    if chance.random() < 0.12:
        slots, listings = {}, {kind: chance.choice((1, 1, 2)) for kind in kinds if chance.random() < 0.7}
        loose = (*loose, *(_held(chance, kind) for kind in listings if chance.random() < 0.7))
    every = [one.check for one in slots.values() if one.check] + list(loose)
    ended, gone = (frozenset(later.name_of(one) for one in every if chance.random() < often) for often in (0.08, 0.15))
    return later.Earlier(slots, loose, listings, ended, gone, chance.choice((pages, pages, pages, None, 1, 2, later.NOT_STORED)), chance.random() < 0.9)


def _origins(chance: Chance) -> Line:
    (then, now), pages, total = _slots(chance, (0.3, 0.1))
    before = _earlier(chance, then, pages[0])
    if not before.slots:  # such a visit is never asked
        before = later.Earlier(then, pages=pages[0])
    return {"earlier": before, "now": now, "total": total, "pages": chance.choice((pages[1], pages[1], None))}


def _taken_over(chance: Chance) -> Line:
    """What a shop's list became over a few visits, the newest first."""
    kinds = chance.choice((2, 4, 6))
    then, now = _hovered_lists(chance, kinds)
    lists = [now, then]
    while len(lists) < chance.choice((2, 3, 4)):
        before = [one for one in lists[-1] if chance.random() < 0.93]
        lists.append(before or lists[-1])
    pieces = {}
    found = []
    for number, its in enumerate(lists):
        places, pages, sure = _in_sight(chance, its)
        slots = _shown(chance, places, sure, 0.0 if number == 0 else 0.35)
        if number:  # a piece hovered again mostly reads alike
            slots = {at: later.Shown(one.what, one.certain, pieces.setdefault(one.check.key[0], one.check) if one.check and chance.random() < 0.5 else one.check) for at, one in slots.items()}
            found.append(_earlier(chance, slots, pages))
        else:
            current, now_pages, total = slots, pages, len(its) if pages and chance.random() < 0.7 else None
    return {"earlier": found, "now": current, "total": total, "own": frozenset(), "pages": now_pages}


# --- Pictures of one page ---

def _row(chance: Chance, kinds: int = 4) -> visits.Row:
    name, price, bundle = chance.choice(KINDS[:kinds])
    count = chance.choice((0, 1, 1, 2, 3))
    return visits.Row(name, None, "Etc", price, bundle, count, count == 0 if chance.random() < 0.9 else count != 0)


def _pictures(chance: Chance, most: int = PAGE) -> tuple[list[Any], list[Any]]:
    kinds = chance.choice((1, 2, 4))
    then = [_row(chance, kinds) for _ in range(chance.randint(1, most))]
    now = [one for one in then if chance.random() < 0.85]
    if chance.random() < 0.4:
        now += [_row(chance, kinds) for _ in range(max(0, len(then) - len(now)) + chance.choice((0, 0, 1)))]
    now = [_row(chance, kinds) if chance.random() < 0.08 else one for one in now][:most] or then[:1]
    return tuple([one if chance.random() < 0.88 else None for one in its] for its in (then, now))


def _same_length(chance: Chance, many: int) -> list[list[Any]]:
    first = [_row(chance, 2) for _ in range(chance.randint(1, PAGE))]
    return [[None if chance.random() < 0.2 else _row(chance, 2) if chance.random() < 0.15 else one for one in first][:len(first) - (chance.random() < 0.05)] for _ in range(many)]


def _moves(chance: Chance) -> Line:
    then, now = _pictures(chance)
    before = {k: (checks.kind(one), one.sold) for k, one in enumerate(then) if one}
    return {"before": before, "length": len(then), "rows": tuple(now), "maybe": frozenset(k for k in range(1, 7) if chance.random() < 0.25)}


def _change(chance: Chance) -> Line:
    before, now = _same_length(chance, 2)
    return {"before": None if chance.random() < 0.05 else before, "now": now}


def _news(chance: Chance) -> Line:
    top, now = _same_length(chance, 2)
    return {"top": None if chance.random() < 0.05 else top, "now": now}


def _confirmed(chance: Chance) -> Line:
    top, held, now = _same_length(chance, 3)
    return {"top": None if chance.random() < 0.1 else top, "held": held, "now": now}


def _moved_up(chance: Chance) -> Line:
    first = [_row(chance, 3) for _ in range(PAGE + 2)]
    many = chance.randint(1, PAGE)
    gone = chance.randrange(many)
    now = [*first[:gone], *first[gone + chance.choice((0, 1, 1, 2)):]][:many]
    now += [_row(chance, 3) for _ in range(many - len(now))]
    before, now = ([None if chance.random() < 0.15 else _row(chance, 3) if chance.random() < 0.06 else one for one in its] for its in (first[:many], now))
    return {"before": before, "now": now, "several": frozenset(kind for kind in KINDS[:3] if chance.random() < 0.4)}


def _same_page(chance: Chance) -> Line:
    then = [_row(chance, 2) for _ in range(PAGE + 1)]
    gone = chance.randrange(PAGE + 1)
    now = [*then[:gone], *then[gone + 1:]]
    return {name: tuple(None if chance.random() < 0.1 else _row(chance, 2) if chance.random() < 0.05 else one for one in its)[:PAGE] for name, its in (("now", now), ("then", then))}


def _compare(chance: Chance) -> Line:
    def some() -> Counter:
        return Counter({_row(chance, chance.choice((2, 4))): chance.choice((0, 1, 1, 2)) for _ in range(chance.randint(1, 4))})
    now = visits.Rows({one: times for one, times in some().items() if times})
    now.unsure = frozenset((one.name, one.each) for one in now if chance.random() < 0.1)
    return {"previous": None if chance.random() < 0.05 else some(), "now": now}


# --- Pieces and descriptions ---

def _pair(chance: Chance) -> Line:
    """Rows in one or two columns, and points at and beside their edges."""
    names = ("Blue Avenger", "Blue Aven...", "Green Headband", "Opal", None)
    places, height, gap = [], 20.0, chance.choice((0.0, 0.0, 3.0, 8.0))
    for column in range(chance.choice((1, 2))):
        for k in range(chance.randint(1, 4)):
            places.append(verdict.Place(100.0 * column, 10 + k * (height + gap), 90.0, height, chance.choice(names), chance.choice((None, 5.0, 5.0, 7.0)), chance.random() < 0.15, chance.random() < 0.85))
    chance.shuffle(places)

    def point() -> tuple[float, float]:
        one = chance.choice(places)
        return chance.choice((0.0, -1.0, 45.0, 89.0, 90.0)) + one.x, one.y + chance.choice((-4.0, -1.0, 0.0, 1.0, 3.9, 3.0, 4.0, 5.0, 10.0, 15.9, 16.0, 17.0, 19.0, 20.0, 21.0))
    return {"points": tuple(point() for _ in range(chance.choice((1, 2)))), "places": places, "name": "Blue Avenger"}


def _piece(chance: Chance) -> tuple[equipment.Equipment, tuple[tuple[str, int, int], ...], int]:
    piece = chance.choice(EVERY)
    added = Counter({stat: chance.choice((0, 0, 0, 1, 3, -1)) for stat in piece.stats})
    if chance.random() < 0.2:
        added[chance.choice(("STR", "LUK", "Jump", "Speed", "Accuracy"))] += chance.choice((0, 2))
    stats = [(stat, piece.stats.get(stat, 0) + n + (chance.random() < 0.03), n) for stat, n in added.items() if chance.random() < 0.95]
    return piece, tuple(stats), max(0, (piece.slots or 0) + chance.choice((0, 0, -1, -2, 1)))


def _misfit(chance: Chance) -> Line:
    piece, stats, left = _piece(chance)
    return {"record": piece, "stats": stats, "left": left}


def _knockback(chance: Chance) -> Line:
    """The same with the one line of a description that no table of equipment has."""
    given = _misfit(chance)
    return {**given, "stats": (*given["stats"], ("Knockback Chance", total := chance.randint(1, 60), chance.choice((0, 0, 1, total))))}


def _group_of(chance: Chance) -> Line:
    piece, stats, left = _piece(chance)
    gender, kind = chance.choice((piece.gender, None)), chance.choice((groups.TYPES.get(piece.kind), None))
    return {"name": piece.name, "check": checks.Check(piece.name, chance.choice((piece.id, None)), 5, 1, stats, left, None, gender, kind, 1.0)}


# --- Records ---

def _seen(chance: Chance, prices: tuple, pieces: list) -> sold.Seen:
    last = chance.choice((0, 2, 5, 6, 6, 7, 8, 12, 12, 14, 18))
    slots = {slot: (chance.choice(prices), chance.random() < 0.5) for slot in range(1, last + 1) if chance.random() < 0.6}
    rows = Counter(priced for priced, gone in slots.values() if gone)
    its = {chance.choice(pieces): (chance.random() < 0.5, chance.random() < 0.15) for _ in range(chance.randrange(4))}
    places = {}
    for one in its:
        if last and chance.random() < 0.7:
            places[one] = slot = chance.randint(1, last)
            slots[slot] = one[0], its[one][0]
    if chance.random() < 0.3:
        rows[chance.choice(prices)] += 1
    return sold.Seen(dict(rows), its, last, last - (chance.random() < 0.2 and last > 0), chance.random() < 0.75, slots, places)


def _pieces_sold(chance: Chance) -> Line:
    prices = ((500, 1), (700, 1))[:chance.choice((1, 2))]
    pieces = [(priced, text, left, float(read)) for priced in prices for text, left in (("[]", 7), ('[["STR",1,0]]', 7), ("[]", 6)) for read in (1, 2)]
    given = [_seen(chance, prices, pieces)]
    while len(given) < chance.choice((2, 3, 4, 5)):
        given.append(given[-1] if chance.random() < 0.3 else _seen(chance, prices, pieces))
    return {"visits": given}


def _dates(chance: Chance) -> Line:
    """Visits by a clock that was set now and then, with times between them that lie at the limit."""
    now, off, them = 100 * DAY, 0.0, []
    for number in range(1, chance.randint(2, 8)):
        now += chance.choice((0.0, 0.1, 1, 6.9, 7, 7.1, 8, 22)) * DAY
        off = chance.choice((off, off, off, 0.0, 30 * DAY, -30 * DAY, 3 * DAY, 7 * DAY, 7.1 * DAY, -7 * DAY, 14 * DAY))
        began = now + off
        now += chance.choice((0, 600))
        if chance.random() < 0.1:
            off = chance.choice((0.0, 30 * DAY, -8 * DAY))
        them.insert(0, (number, chance.choice(("Made-up wares", "Made-up wares", "Made-up wares", None, "", "Other wares")), chance.choice(("Hidden Street", "Hidden Street", None)), began, now + off))
    return {"visits": them, "now": now + chance.choice((0.0, 0.1, 6.9, 7, 7.1, 8)) * DAY}


EVERY = [piece for piece in equipment.every() if piece.stats]
VISITS: dict[str, Callable[[Chance], Line]] = {
    "sold_between": _sold_between, "most_sold": _most_sold, "changed": _changed, "ways": _ways, "origins": _origins, "taken_over": _taken_over, "moves": _moves, "change": _change, "news": _news,
    "confirmed": _confirmed, "rows_moved_up": _moved_up, "same_page": _same_page, "compare": _compare, "pair": _pair, "misfit": _misfit, "group_of": _group_of, "pieces_sold": _pieces_sold,
    "dates": _dates, "knockback": _knockback}
SAME = {"knockback": "misfit", "judge_knockback": "judge"}  # what is asked under another name here, since its arguments are made otherwise


def of_visits_book(name: str, number: int) -> Line:
    given = VISITS[name](Chance(f"{name} {number}"))
    if name == "pieces_sold":
        found = [[at, *priced, of_visits.piece_sold(piece), rows] for at, priced, piece, rows in sold.sales(given["visits"])]
        return {"function": name, "arguments": {"visits": [of_visits.seen_there(one) for one in given["visits"]]}, "answer": found}
    if name == "dates":
        them, now = given["visits"], given["now"]
        dates = store_module.Dates(them, now)
        return {"function": name, "arguments": given, "answer": [[dates.right(one[0], one[3]) for one in them], len(list(store_module.same_shop(them, "Made-up wares", None, now, dates)))]}
    name = SAME.get(name, name)
    where, forms, form = of_visits.FUNCTIONS[name]
    line = {"function": name, "arguments": {one: forms[one](its) for one, its in given.items()}, "answer": form(getattr(where, name)(*given.values()))}
    if name == "compare":
        line["arguments"]["unsure"] = sorted(map(list, given["now"].unsure))
    return line


# --- Questions of the store's book ---

NEAR = (0.0, 0.004, 0.0049, 0.00501, 0.0098, 0.01, 0.0102, 0.5, 0.96, 1.0, 1.04, 5.0, 99.0, 99.9, 99.994, 99.996, 100.0, 100.5, 103.0, 960.0, 999.4, 999.6, 1000.0, 1040.0, 9_999.4, 9_999.6, 10_499.0, 100_000.0, 999_499.0, 999_501.0,
        960_000.0, 1_000_000.0, 1_040_000.0, 9_994_999.0, 9_995_001.0)
NOW = 1_000_000_000.0
AGES = (0, 1, 0.96 * DAY, DAY - 1, DAY, DAY + 1, 1.04 * DAY, 2 * DAY - 1, 2 * DAY, 3 * DAY, -5, -DAY - 5, 30 * DAY)


def _value_words(chance: Chance) -> Line:
    def one(what: str) -> Any:
        price = chance.choice(NEAR) if chance.random() < 0.5 else each * chance.choice((1, 1, 1.004, 0.996, 1.006, 2, 0.1, 10, 9.6, 10.4))
        return None if chance.random() < 0.4 else [price, "how", what, chance.choice((None, NOW - chance.choice(AGES)))]

    def some(what: str) -> Any:
        shops = chance.choice((1, 2))
        return None if chance.random() < 0.5 else [sorted(chance.choice(NEAR[8:]) for _ in range(shops)), what, chance.choice((None, NOW - chance.choice(AGES)))]
    each = chance.choice(NEAR)
    return {"each": each, "values": [one("sold"), one("listed")], "bundled": chance.random() < 0.5, "own": chance.random() < 0.3, "sold": chance.random() < 0.3, "few": [some("sold"), some("listed")],
            "now": chance.choice((None, NOW, NOW, NOW)), "read": chance.random() < 0.8}


def _own_words(chance: Chance) -> Line:
    low = chance.choice(NEAR)
    return {"last": [low, chance.choice((low, low * 2, low + 1)), NOW - chance.choice(AGES)], "now": NOW, "each": chance.random() < 0.5}


def _average_words(chance: Chance) -> Line:
    return {"value": [chance.choice(NEAR), "how", chance.choice(("sold", "listed")), NOW - chance.choice(AGES)], "now": NOW}


def _middle(chance: Chance) -> Line:
    usual = float(chance.choice((100, 7, 1_000_000)))
    return {"prices": [usual * chance.choice((1, 1, 1.1, 0.9, 10, 9.6, 10.4, 0.1, 0.096, 0.104, 50, 0.01)) for _ in range(chance.randint(1, 7))]}


def _scrolls(chance: Chance) -> Line:
    stats = chance.choice((1, 1, 2, 3))
    its = [[f"Scroll {k}", float(chance.choice((0, 1, 500, chance.randint(1, 5_000_000)))), chance.choice((0.0, 0.04, 0.1, 0.3, 0.6, 1.0)), chance.choice((0.0, 0.0, 0.5, 1.0)), [chance.choice((0, 1, 2, 5)) for _ in range(stats)]]
           for k in range(chance.choice((1, 2, 3)))]
    return {"choices": its, "target": [chance.choice((0, 1, 2, 3, 5, 10, -2)) for _ in range(stats)], "slots": chance.choice((0, 1, 2, 3, 5, 7))}


def _cost(chance: Chance) -> Line:
    return {"clean": float(chance.choice((0, 1, 1000, 3_500_000))), **_scrolls(chance)}


def _judge(chance: Chance) -> Line:
    pieces = [piece for piece in equipment.every() if piece.slots is not None and equipment.scrolls_for(piece.kind)]
    given = of_store._described(chance, chance.choice(pieces)) | {"good": chance.choice((-10, -1, 0)), "bad": chance.choice((10, 1, 0))}
    if chance.random() < 0.6:  # an asking price at a limit, or beside it
        made = of_store.answered({"function": "judge", "arguments": {**given, "asking": 1000.0}})["answer"]
        costs = [float(one) for one in _numbers(made) if one > 1]
        if costs:
            given["asking"] = chance.choice(costs) * (100 + chance.choice((given["good"], given["bad"], given["good"] - 1, given["bad"] + 1, 0, 0.4, -0.4))) / 100
    return given


def _judge_knockback(chance: Chance) -> Line:
    given = _judge(chance)
    return {**given, "stats": [*given["stats"], ["Knockback Chance", total := chance.randint(1, 60), chance.choice((0, 0, 1, total))]]}


def _numbers(one: Any) -> Iterator[float]:
    """Every number in an answer."""
    if isinstance(one, (int, float)) and not isinstance(one, bool):
        yield one
    elif isinstance(one, (list, dict)):
        for part in one.values() if isinstance(one, dict) else one:
            yield from _numbers(part)


STORE: dict[str, Callable[[Chance], Line]] = {"value_words": _value_words, "own_words": _own_words, "average_words": _average_words, "middle": _middle, "mean": _middle, "cost": _cost, "reachable": _scrolls, "judge": _judge, "judge_knockback": _judge_knockback}


def of_store_book(name: str, number: int) -> Line:
    return of_store.answered({"function": SAME.get(name, name), "arguments": STORE[name](Chance(f"{name} {number}"))})


# --- Runs: an object that is shown one picture after another ---

def listed_run(number: int) -> list[Line]:
    """A shop's whole list, followed page by page while rows are put up, taken back and sold."""
    chance = Chance(f"listed {number}")
    its, kinds = stocking.Listed(), chance.choice((2, 4, 6, 6))
    run = of_visits.Heard(its, "listed")
    rows = [_row(chance, kinds) for _ in range(chance.choice((0, 1, 3, 5, 6, 7, 8, 11, 12, 13, 18, 20)))]
    stocked, at = True, 0
    for _ in range(chance.randint(4, 16)):
        pages = max(1, -(-len(rows) // PAGE))
        if chance.random() < 0.55:
            at = chance.choice((max(0, at - 1), min(pages - 1, at + 1), pages - 1))
        for _ in range(chance.choice((0, 0, 0, 0, 1, 1, 2, 4))):
            what = chance.random()
            k = chance.randrange(len(rows)) if rows else 0
            if not rows or (stocked and what < 0.4):
                rows.append(_row(chance, kinds))
            elif what < (0.75 if stocked else 0.1):
                rows.pop(k)
            elif not rows[k].sold:
                rows[k] = replace(rows[k], count=(left := max(0, rows[k].count - chance.choice((0, 1)))), sold=not left)
        pages = max(1, -(-len(rows) // PAGE))
        at = min(at, pages - 1)
        shown: list[Any] = [None if chance.random() < 0.07 else one for one in rows[PAGE * at:PAGE * at + PAGE]]
        if chance.random() < 0.08:
            shown += [None] * (PAGE - len(shown))
        bar: Any = None if chance.random() < 0.05 else stocking.Page(at == 0, at == pages - 1, 0 if at == 0 else 186 if at == pages - 1 else round(186 * at / (pages - 1)) + chance.choice((0, 0, 1, -1)))
        for _ in range(chance.choice((1, 1, 2))):
            its.take(shown, bar, stocked)
            run.after({"do": "take", "rows": of_visits.rows(shown), "page": bar and list(bar), "stocking": stocked}, [0], {})
        if chance.random() < 0.04:
            its.forget()
            run.after({"do": "forget"}, [0], {})
        if chance.random() < 0.1:
            stocked = not stocked
    return [{"run": f"listed by chance {number}", "of": "listed"}, *run.steps]


def checks_run(number: int) -> list[Line]:
    """The checks of one visit, as the plugin asks them: the shop's pages are turned, rows are hovered, sold, taken out and put up, and earlier visits are known."""
    chance = Chance(f"checks {number}")
    its, slots, kinds = checks.Checks(), ShopSlots(), chance.choice((2, 4, 6))
    run, now = of_visits.Heard(its, "checks"), 1000.0

    def new() -> list[Any]:
        name, price, bundle = chance.choice(KINDS[:kinds])
        left = chance.choice((0, 1, 1, 1, 3))
        return [visits.Row(PIECES.get(name, name), None, "Equip", price, bundle, left, not left), chance.randrange(3)]

    def asked(step: Line, ask: Callable[[], Any]) -> None:
        run.before(0)
        found = ask()
        run.after({**step, "visit": 0}, [0], {"found": of_visits.check(found)} if step["do"] == "seen_then" else {})

    def follow() -> None:
        asked({"do": "follow", "now": now}, lambda: later.follow(its, now))

    list_ = [new() for _ in range(chance.choice((1, 2, 3, 5, 6, 7, 8, 12, 13, 19)))]
    if chance.random() < 0.7:  # what earlier visits saw
        found, before = [], [((one.name, one.price, one.per_bundle), one.left, one.sold) for one, _ in list_]
        for _ in range(chance.choice((1, 2, 3))):
            before = [one for one in before if chance.random() < 0.93] or before
            if chance.random() < 0.3:
                before = [*before, before[0]]
            places, pages, sure = _in_sight(chance, before)
            found.append(_earlier(chance, _shown(chance, places, sure, 0.5), pages))
        its.earlier = found
    at, followed = 0, True
    for _ in range(chance.randint(5, 16)):
        now += chance.choice((0.25, 1.0, 30.0))
        for _ in range(chance.choice((0, 0, 0, 1, 1, 2))):
            k = chance.randrange(len(list_))
            what, (one, strength) = chance.random(), list_[k]
            if what < 0.45:
                left = max(0, one.count - 1)
                list_[k] = [replace(one, count=left, sold=not left), strength]
            elif what < 0.7 and len(list_) > 1:
                list_.pop(k)
            elif what < 0.85:
                list_.append(new())
            else:
                list_[k] = new()
        pages = max(1, -(-len(list_) // PAGE))
        at = min(chance.choice((at, at, at, 0, at + 1, pages - 1)), pages - 1)
        here = list_[PAGE * at:PAGE * at + PAGE]
        if chance.random() < 0.05:
            slots.forget()
            followed = False
        for _ in range(chance.choice((1, 2, 2))):
            shown = [None if chance.random() < 0.08 else replace(one, sold=not one.sold, count=int(one.sold)) if chance.random() < 0.03 else one for one, _ in here]
            shown += [None] * (PAGE - len(shown) if chance.random() < 0.05 else 0)
            bar = (None, None, None) if chance.random() < 0.12 else (at == 0, at == pages - 1, 0 if at == 0 else 186 if at == pages - 1 else round(186 * at / (pages - 1)))
            slots.take({"seller": "Seller A", "title": "Made-up wares", "rows": [one and {"name": one.name, "price": one.price, "per_bundle": one.per_bundle} for one in shown],
                        "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]})
            shown = shown[:slots.length]
            given = (shown, slots.pages == 1, [slots.spot(k) for k in range(len(shown))], now, slots.page if slots.read else None, slots.pages, slots.number, followed, chance.random() < 0.95)
            asked(of_visits._checks_see(*given), lambda given=given: its.see(*given))
            follow()
            followed, now = True, now + 0.25
        for k in range(len(shown)):
            if shown[k] is None or k >= len(here) or chance.random() > 0.25:
                if shown[k] is None and k < len(here) and slots.spot(k) is not None and chance.random() < 0.5:
                    fits = chance.random() < 0.8
                    asked({"do": "seen_then", "spot": of_visits.spot(slots.spot(k)), "fits": fits}, lambda k=k, fits=fits: later.seen_then(its, slots.spot(k), lambda _: fits))
                continue
            one, spot = shown[k], slots.spot(k) if chance.random() < 0.9 else None
            if chance.random() < 0.2:
                asked({"do": "tried", "row": of_visits.row(one), "spot": of_visits.spot(spot)}, lambda one=one, spot=spot: its.tried(one, spot))
            else:
                check = checks.Check(one.name, one.id, one.price, one.per_bundle, (("STR", here[k][1], 0),), 7, 0, None, None, now, one.sold, spot=spot)
                asked({"do": "add", "check": of_visits.check(check)}, lambda check=check: its.add(check))
            follow()
    return [{"run": f"checks by chance {number}", "of": "checks"}, *run.steps]


RUNS: dict[str, Callable[[int], list[Line]]] = {"listed": listed_run, "checks": checks_run}


def inside_of(first: int, last: int) -> Iterator[Line]:
    """What the inside of the plugin does in whole evenings by chance (tools/answers_market_chance.py)."""
    import answers_market
    import answers_market_chance

    of_visits.listen()
    for number in range(first, last + 1):
        of_visits.pytest_runtest_setup()
        for _ in answers_market.answered(*answers_market_chance.by_chance(number)):
            pass
        counts: Counter = Counter()
        for run in of_visits.LISTENER.heard:
            if run.steps and not run.broken:
                counts[run.of] += 1
                yield {"run": f"an evening by chance {number} ({counts[run.of]})", "of": run.of}
                yield from run.steps


def _all(names: Any, asked: Callable[[str, int], Line]) -> Iterator[Line]:
    return ({**asked(name, number), "test": "made"} for name in names for number in NEEDED.get(name, ()))


def for_store() -> Iterator[Line]:
    """The needed questions to functions of the store's book, with Python's answers."""
    return _all(STORE, of_store_book)


def patched_runs(book: str) -> str:
    """The needed runs of "visits" or "store" that are heard only by a plugin whose functions are wrapped: from a process of their own, so that this one's stay as they are."""
    done = subprocess.run([sys.executable, __file__, "runs", book], capture_output=True, encoding="utf-8")
    if done.returncode:
        raise RuntimeError(done.stderr[-2000:])
    return done.stdout.lstrip("\n")


def for_visits() -> dict[str, list[str]]:
    """The needed questions and runs of the visits' book, as `answers_market_visits.questions` gives its own."""
    lines = [_packed(line) for line in _all(VISITS, of_visits_book)]
    lines += [_packed({**line, "test": "made"} if "run" in line else line) for name in ("listed", "checks") for number, steps in NEEDED_RUNS.get(name, {}).items() for line in RUNS[name](number)[:steps + 1]]
    lines += patched_runs("visits").split("\n")[:-1]
    return {name: its for name, _, its in of_visits.parts(lines)}


def _packed(line: Line) -> str:
    return json.dumps(line, ensure_ascii=False, separators=(",", ":"))


def _runs(book: str) -> Iterator[str]:
    if book == "store":
        import answers_market_chance
        for number, steps in NEEDED_RUNS.get("questions", {}).items():
            yield from map(_packed, answers_market_chance.questions(number)[:steps + 1])
        return
    for number in sorted({number for number, _ in NEEDED_INSIDE}):
        left = 0
        for line in inside_of(number, number):
            if "run" in line:
                left = NEEDED_INSIDE.get((number, int(line["run"].rsplit("(", 1)[1][:-1])), -1) + 1
                line = {**line, "test": "made"}
            if left:
                left -= 1
                yield _packed(line)


def main() -> int:
    if sys.argv[1] == "runs":
        with contextlib.redirect_stdout(sys.stderr):  # what the plugin logs
            lines = list(_runs(sys.argv[2]))
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
        print(*lines, sep="\n")
        return 0
    book, file, first, last, *only = sys.argv[1:]
    makers, asked = (VISITS, of_visits_book) if book == "visits" else (STORE, of_store_book)
    head = {"book": "market-visits", "format": of_visits.FORMAT} if book == "visits" else {"book": "market-store", "format": of_store.FORMAT}
    text = json.dumps(head) + "\n"
    if only and only[0] in (*RUNS, "evenings"):
        runs = inside_of(int(first), int(last)) if only[0] == "evenings" else (line for number in range(int(first), int(last) + 1) for line in RUNS[only[0]](number))
        text += "".join(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n" for line in runs)
        only, makers = [], {}
    for name in only or makers:
        seen = set()
        for number in range(int(first), int(last) + 1):
            line = json.dumps(asked(name, number), ensure_ascii=False, separators=(",", ":"))
            if line not in seen:
                seen.add(line)
                text += json.dumps({**json.loads(line), "test": f"{name} by chance {number}"}, ensure_ascii=False, separators=(",", ":")) + "\n"
    Path(file).write_bytes(gzip.compress(text.encode(), 3) if file.endswith(".gz") else text.encode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
