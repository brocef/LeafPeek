"""Writes what the inside of the Market Analyzer answers, step by step: visits, their checks and what sold. The Rust code then has to answer the same.

    python tools/answers_market_visits.py write            rust/books/market-visits.jsonl.gz: the runs of the tests, only as few as take every branch
    python tools/answers_market_visits.py write <file>     the same from a file that `all` wrote with --branches
    python tools/answers_market_visits.py questions        only the lines of `questions`, which no test asks, are written into the book anew
    python tools/answers_market_visits.py also <file>      the runs named in `ALSO` are put into the book, from a file that `all` wrote
    python tools/answers_market_visits.py check            plays the tests of that book again, and says whether Python still answers so; it writes nothing
    python tools/answers_market_visits.py all <file> [--most 20] [<pytest's words>]
                                                           the runs of these tests (without words, of all the plugin's tests), so many of each test

The book of whole evenings (tools/answers_market.py) shows what the player sees and what is stored. This one shows what lies between: every field of a visit after
every picture, so that a difference is found where it begins. It is gzip, UTF-8, an object in each line. The first line is the head. Then come runs and functions:

- `{"run": name, "of": "visits" | "checks" | "listed" | "hovers" | "under"}`, followed by a line for each step: `{"do": what is called, ..., "then": what it gives and what changed}`.
  Visits are numbered from 0 as they turn up. `then.visits` has the fields that are others than after the step before, by the visit's number.
- `{"function": name, "arguments": {...}, "answer": ..., "test": name}` for a function that takes plain values.

`write` plays all the tests, which takes some 30 minutes, and keeps runs until each branch of the plugin's code that any of them took is taken by `TIMES` of them, or by all there are.

A row is a list: name, id, category, price, how many it is for, count, whether sold. A slot is a list: page and row. Numbers are compared as numbers, since Python
has whole numbers for some times. Nothing here is a player's: `write` stops at a seller that the tests did not make up (`MADE_UP` in answers_market.py), and leaves out the tests that read the
owner's recordings."""

from __future__ import annotations

import argparse
import contextlib
import gzip
import heapq
import itertools
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

from answers_market import MADE_UP  # noqa: E402

from leafpeek.plugins.market_analyzer import checks as checks_module  # noqa: E402
from leafpeek.plugins.market_analyzer import page as page_module  # noqa: E402
from leafpeek.plugins.market_analyzer import groups, hovers, later, slot_sales, sold, stocking, under_mouse, verdict, visits  # noqa: E402
from leafpeek.plugins.market_analyzer import store as store_module  # noqa: E402
from leafpeek.tables import equipment  # noqa: E402

BOOK = ROOT / "rust/books/market-visits.jsonl.gz"
FORMAT = 1
RECORDING, MOST = "LEAFPEEK_VISITS", "LEAFPEEK_VISITS_MOST"  # the folder where the tests' processes leave what they recorded, and how many runs of a test
BRANCHES = "LEAFPEEK_VISITS_BRANCHES"  # set while the branches that each run takes are written down with it
TIMES = 3
PAGE_ROWS = checks_module.PAGE
PLUGIN = str(ROOT / "leafpeek/plugins/market_analyzer")
NAMED = ("seller", "title", "player", "character")  # the fields that hold what a person chose
IN_THE_GAME = {piece.name for piece in equipment.every()}
LISTS = (dict(groups.PRIMARY), dict(groups.ITEMS))
TOO_LARGE = str(2**70)  # a price that SQLite refuses in Python; no reader gives it, and no whole number of Rust holds it
Line = dict[str, Any]


# --- Plain forms ---

def row(one: Any) -> Any:
    return None if one is None else [one.name, one.id, one.category, one.price, one.per_bundle, one.count, one.sold]


def rows(them: Iterable[Any] | None) -> Any:
    return None if them is None else [row(one) for one in them]


def counted(them: Mapping[Any, int], form: Any = row) -> list:
    return [[form(one), times] for one, times in them.items()]


def number(one: float | None) -> float | None:
    return None if one is None or math.isinf(one) else one


def spot(one: Any) -> Any:
    return None if one is None else list(one)


def check(one: Any) -> Any:
    return None if one is None else [one.name, one.id, one.price, one.per_bundle, [list(stat) for stat in one.stats], one.slots, one.improved, one.gender, one.type, one.read, one.sold,
                                     one.ended, spot(one.spot), one.sold_here]


def shown(one: Any) -> list:
    return [one.what and [*one.what[0], one.what[1]], one.certain, check(one.check)]


def names(them: Iterable[Any]) -> list:
    return sorted(([*name[:4], [list(stat) for stat in name[4]], name[5]] for name in them), key=json.dumps)


def earlier(one: Any) -> dict[str, Any]:
    return {"slots": [[slot, *shown(its)] for slot, its in sorted(one.slots.items())], "loose": [check(its) for its in one.loose],
            "listings": sorted([*kind, times] for kind, times in one.listings.items()), "ended": names(one.ended), "sold": names(one.sold), "pages": one.pages, "gives": one.gives}


def slots(them: Mapping[int, Any]) -> list:
    return [[slot, *shown(its)] for slot, its in sorted(them.items())]


def from_(found: Mapping[int, Any] | None) -> Any:
    return None if found is None else [[slot, sorted(then)] for slot, then in sorted(found.items())]


def place(one: Any) -> Any:
    return None if one is None else [*one.kind, one.count, one.sold, one.whole]


def sight(one: Any) -> dict[str, Any]:
    return {"places": [[at, place(its)] for at, its in sorted(one.places.items())], "pages": one.pages}


def waiting(one: Any) -> Any:
    return None if one is None else {"rows": rows(one.rows), "since": list(one.since)}


def sales(them: Iterable[Any]) -> list:
    return [[one.name, one.id, one.category, one.each, one.items, one.time] for one in them]


def by_spot(them: Mapping[Any, Any], form: Any) -> list:
    return [[spot(at), form(its)] for at, its in them.items()]


def known(held: Any, tried: Any, seen: Any, its_rows: Any, gone: Any, last: Any, firm: Any) -> dict[str, Any]:
    return {"held": [check(one) for one in held], "tried": sorted(([spot(at), *what, sold] for at, (what, sold) in tried), key=json.dumps),
            "seen": by_spot(seen, lambda key: [*key[0], key[1]]), "rows": by_spot(its_rows, lambda one: [row(one[0]), one[1]]),
            "gone": sorted((check(one) for one in gone), key=json.dumps), "last": by_spot(last, row), "firm": by_spot(firm, lambda one: [row(one.row), one.counted])}


def page(one: str) -> tuple:
    return checks_module._order(one), one


def checks(its: Any) -> dict[str, Any]:
    """Without `_together`: in a finished part it is one and the same dictionary as `_firm`, which `hold` still changes, but nobody asks for it any more. In a part that goes on, its
    effect shows when the next one begins."""
    slots = [[slot, certain, row(one), when, check(held)] for slot, certain, one, when, held in its.slots()]
    return {**known(*its._now()), "sure": known(*its._sure), "first": [[at, when] for at, when in sorted(its._first.items(), key=lambda one: page(one[0]))],
            "sold_at": sorted(([*at, when] for at, when in its._sold_at.items()), key=json.dumps), "once": sorted(map(spot, its.once), key=json.dumps), "page": its._page,
            "lengths": [[at, length] for at, length in sorted(its._lengths.items(), key=lambda one: page(one[0]))],
            "maybe": [[at, sorted(gone)] for at, gone in sorted(its._maybe.items(), key=lambda one: page(one[0]))], "pages": its.pages, "top_gone": its.top_gone, "many": its.many,
            "count": its._count, "number": its._number, "apart": its._apart, "bar": its._bar,
            "over": by_spot(its.over, check), "sights": [[by_spot(at, shown), earlier(one)] for at, one in its.sights], "others": its._others,
            "last_sight": its.last and [by_spot(its.last[0], shown), earlier(its.last[1])], "slots": slots, "last_slot": its.last_slot(),
            "surely": [[slot, spot(at), its_firm and [row(its_firm.row), its_firm.counted]] for slot, (at, its_firm) in its.firm().items()],
            "states": [[one[2], its.state(at_row, at), check(its.held(at_row, at)), check(its.held(at_row, None))]
                       for one in slots if one[2] is not None for at_row in [visits.Row(*one[2])] for at in [next(at for at, slot, *_ in its.spots() if slot == one[0])]]}


def visit(its: Any) -> dict[str, Any]:
    listed, watched = its.listed, its.watched
    return {"seller": its.seller, "title": its.title, "server": its.server, "channel": its.channel, "map": its.map, "started": its.started, "seen": its.seen, "rows": counted(its.rows),
            "unsure": sorted(map(list, getattr(its.rows, "unsure", ()))), "written": number(its.written), "player": its.player, "top": rows(its.top), "held": waiting(its.held),
            "earlier": waiting(its.earlier), "last": counted(its.last), "stacks": [[row(one.first), row(one.newest)] for one in its.stacks], "order": rows(its.order),
            "together": counted(its.together, list), "parted": its.parted, "compared": its.compared, "began": its.began, "first": its.first, "length": its.length, "taken": its.taken,
            "recorded": its.recorded, "stocking": its.stocking, "opened": its.opened, "orange": its.orange, "missed": its.missed, "shut": its.shut, "unread": its.unread,
            "stocked": by_spot(its.stocked, row), "listed": whole_list(listed), "certain": rows(its.certain), "sold": sales(its.seen_sold()),
            "watched": [[at, rows(one), rows(other)] for at, (one, other) in sorted(watched._pages.items())],
            "places": [[slot, spot(at), row(one), firm] for slot, (at, one, firm) in sorted(its._places().items())], "sight": sight(its.sight()), "checks": checks(its.checks)}


def whole_list(its: Any) -> dict[str, Any]:
    def places(them: Any) -> Any:
        return None if them is None else [None if one is None else [row(one.row), one.twice] for one in them]
    return {"rows": places(its.rows), "pages": [[at, places(one)] for at, one in sorted(its._pages.items())], "page": its._page and list(its._page), "ends": its._ends, "between": its._between,
            "known": rows(its.known()), "certain": its.certain()}


def numbers(one: Any) -> Any:
    return None if one is None else [one.name, one.improved, one.gender, one.type, None if one.stats is None else [list(stat) for stat in one.stats], one.slots]


def at(one: Any) -> Any:
    return None if one is None else [row(one[0]), spot(one[1])]


def on_rows(one: Any) -> Any:
    return [sorted(one[0]), one[1]]


def of_item(one: Any) -> Any:
    return None if one is None else [numbers(one[0]), on_rows(one[1])]


def made(one: Any) -> Any:
    return None if one is None else [numbers(one[0]), at(one[1])]


def opened(one: Any) -> Any:
    """What a picture says of a description: null when none is open."""
    if one is None or isinstance(one, str):
        return one
    return {"points": [list(point) for point in one.points], "top": one.top, "places": [list(place) for place in one.places], "numbers": numbers(one.numbers), "at_edge": one.at_edge,
            "exact": one.exact, "place": one.place and list(one.place)}


def hovering(its: Any) -> dict[str, Any]:
    shown = its.shown
    return {"why": its.why, "found": at(its.found), "sure": its.sure, "untold": its.untold, "page": its.where, "shown": of_item(shown), "seen": its.seen, "one_row": at(its.one_row),
            "unfit_row": at(its.unfit_row), "unread_slot": spot(its.unread_slot), "concerned": [at(one) for one in its.concerned()], "perhaps_turned": its.perhaps_turned,
            "waits": shown is not None and its.waits(*shown)}


def under(its: Any, now: float) -> dict[str, Any]:
    against = its._against
    return {"lines": list(its.lines(now)), "line": its.line(now), "tells": [list(code) for code in its.tells()], "why": its.why, "at": at(its.at), "last": of_item(its.last), "closed": its._closed,
            "made": made(its._made), "partly": its._partly, "against": against and [against[0], spot(against[1]), names([against[2]])], "box": its._box and list(its._box),
            "before": of_item(its._before)}


def unread(them: Iterable[Any]) -> list:
    return [[one.reader, one.part, one.code, dict(one.facts)] for one in them]


def group(one: Any) -> Any:
    return None if one is None else [one.name, one.kind, [list(total) for total in one.totals], one.left]


def stats(them: Iterable[Any]) -> list:
    return [list(stat) for stat in them]


def places(them: Iterable[Any]) -> list:
    return [[one.x, one.y, one.width, one.height, one.name, one.price, one.sold, one.equip] for one in them]


def as_it_is(one: Any) -> Any:
    return one


def seen_there(one: Any) -> dict[str, Any]:
    """A `sold.Seen`. A piece is told by its place among the visit's checks."""
    order = list(one.checks)
    return {"sold": [[*priced, rows_] for priced, rows_ in one.sold.items()], "checks": [[piece_sold(piece), *stands] for piece, stands in one.checks.items()],
            "last": one.last, "read": one.read, "certain": one.certain, "slots": [[slot, *priced, gone] for slot, (priced, gone) in sorted(one.slots.items())],
            "places": [[order.index(piece), slot] for piece, slot in one.places.items()]}


def piece_sold(one: Any) -> Any:
    return one and [*one[0], *one[1:]]


def record(one: Any) -> dict[str, Any]:
    return {"rows": counted(one.rows), "sight": sight(one.sight), "by_places": one.by_places}


# --- What the tests do ---

FUNCTIONS: dict[str, tuple[Any, dict[str, Any], Any]] = {  # where it is, the form of each argument, and of the answer
    "sold_between": (slot_sales, {"then": sight, "now": sight}, lambda found: sorted([*kind, times] for kind, times in found.items())),
    "most_sold": (slot_sales, {"then": sight, "beside": sight}, lambda found: None if found is None else sorted([*kind, times] for kind, times in found.items())),
    "change": (visits, {"before": rows, "now": rows}, str),
    "news": (visits, {"top": rows, "now": rows}, bool),
    "confirmed": (visits, {"top": rows, "held": rows, "now": rows}, rows),
    "rows_moved_up": (visits, {"before": rows, "now": rows, "several": lambda them: sorted(map(list, them))}, bool),
    "moves": (checks_module, {"before": lambda them: sorted([k, *what, sold] for k, (what, sold) in them.items()), "length": int, "rows": rows, "maybe": sorted},
              lambda ways: sorted(sorted(map(list, way.items())) for way in ways)),
    "same_page": (checks_module, {"now": rows, "then": rows}, bool),
    "pair": (verdict, {"points": stats, "places": places, "name": as_it_is}, lambda found: None if found is None else places([found])[0]),
    "misfit": (groups, {"record": lambda piece: piece.id, "stats": stats, "left": as_it_is}, as_it_is),
    "group_of": (groups, {"name": as_it_is, "check": check}, group),
    "average": (groups, {"name": as_it_is, "kind": as_it_is}, group),
    "named": (groups, {"group": group}, as_it_is),
    "short": (groups, {"group": group}, as_it_is),
    "full": (groups, {"group": group}, as_it_is),
    "stats_text": (page_module, {"stats": stats, "slots": as_it_is}, as_it_is),
    "not_read": (under_mouse, {"unread": unread}, list),
    "every_code": (under_mouse, {"unread": unread}, stats),
    "unread_box": (under_mouse, {"unread": unread}, as_it_is),
    "name_covered": (under_mouse, {"unread": unread}, as_it_is),
    "compare": (visits, {"previous": lambda them: None if them is None else counted(them), "now": counted},
                lambda found: [sales(found[0]), [[*one, each] for one, each in found[1].items()]]),
}
FUNCTIONS |= {
    "changed": (later, {"then": lambda one: one and shown(one), "now": lambda one: one and shown(one)}, bool),
    "ways": (later, {"before": slots, "now": slots, "total": as_it_is, "most": as_it_is}, lambda found: None if found is None else [found[0], from_(found[1])]),
    "origins": (later, {"earlier": earlier, "now": slots, "total": as_it_is, "pages": as_it_is}, from_),
    "taken_over": (later, {"earlier": lambda them: [earlier(one) for one in them], "now": slots, "total": as_it_is, "own": names, "pages": as_it_is},
                   lambda found: [[slot, check(one)] for slot, one in sorted(found.items())]),
}
MADE = ("pieces_sold", "dates")  # asked only by `questions`: what the tests ask of them stands in the store's book
ARGUMENTS_LEFT_OUT = {"pages": None, "several": (), "maybe": frozenset(), "kind": None}


class Heard:
    """One object of a test, with what it was asked."""

    def __init__(self, its: Any, of: str) -> None:
        self.its, self.of, self.steps, self.last = its, of, [], {}  # `last`: each visit's fields after the last step
        self.visits: list[Any] = []
        self.told: dict[int, Any] = {}  # what the earlier visits were, as last written
        self.broken = False
        self.taken: set[Any] = set()  # the branches of the plugin that its steps took
        self.known = 0  # so many of its steps have been asked for them

    def number(self, one: Any) -> int:
        at = next((k for k, known in enumerate(self.visits) if known is one), None)
        if at is None:
            self.visits.append(one)
        return len(self.visits) - 1 if at is None else at

    def checks_of(self, number: int) -> Any:
        return self.its if self.of == "checks" else self.visits[number].checks

    def fields(self, number: int) -> dict[str, Any]:
        if self.of in ("hovers", "under"):
            return {}
        form = {"visits": lambda: visit(self.visits[number]), "checks": lambda: checks(self.its), "listed": lambda: whole_list(self.its)}[self.of]
        return json.loads(json.dumps(form()))

    def before(self, number: int) -> None:
        """What the test or the store changed since the last step."""
        if self.of != "listed" and (number in self.last or self.of == "checks"):
            its, was = self.checks_of(number), self.told.get(number, [])
            if its.earlier is not was and list(its.earlier) != list(was):
                self.steps.append({"do": "earlier", "visit": number, "earlier": [earlier(one) for one in its.earlier], "asked": its.asked is not None})
            elif its.asked is None and self.told.get((number, "asked")) is not None:
                self.steps.append({"do": "ask again", "visit": number})
            self.told[number] = its.earlier
        if number not in self.last:
            return
        now = self.fields(number)
        changed = {name: value for name, value in now.items() if value != self.last[number][name]}
        self.last[number] = now
        if self.of == "visits":
            if (counts := [[list(one) if isinstance(one, tuple) else one, times] for one, times in self.visits[number].before.items()]) != self.told.get((number, "before"), []):
                self.told[number, "before"] = counts
                self.steps.append({"do": "seen before", "visit": number, "any": bool(counts)})
                changed.pop("places", None), changed.pop("sight", None)
            if set_ := {name: changed.pop(name) for name in ("started", "shut", "seen") if name in changed}:
                self.steps.append({"do": "set", "visit": number, **set_})
        if changed:  # the test reaches in with its own hands
            self.broken = True

    def after(self, step: Line, numbers: Iterable[int], given: Mapping[str, Any]) -> None:
        then = {}
        for number in dict.fromkeys(numbers):
            now, was = self.fields(number), self.last.get(number, {})
            if number not in self.last:
                self.told.setdefault(number, [])
            if changed := {name: value for name, value in now.items() if name not in was or value != was[name]}:
                then[str(number)] = changed
            self.last[number] = now
            if self.of != "listed":
                self.told[number, "asked"] = self.checks_of(number).asked
        self.steps.append({**step, "then": {**given, "visits": then}})


class Listener:
    def __init__(self) -> None:
        self.heard: list[Heard] = []
        self.functions: dict[str, Line] = {}
        self.deep = 0
        self.taken: set[Any] = set()  # the branches since the last call from outside

    def share(self) -> None:
        """Gives the branches of the call that just ended to the runs that have a new step."""
        for run in self.heard:
            if len(run.steps) > run.known:
                run.known = len(run.steps)
                run.taken |= self.taken

    def watch(self) -> None:
        """Branches are told from now on, those of the plugin's own files alone."""
        monitoring, events = sys.monitoring, sys.monitoring.events

        def taken(code: Any, at: int, to: int) -> Any:
            if not code.co_filename.startswith(PLUGIN):
                return monitoring.DISABLE
            if self.deep:
                self.taken.add((code.co_filename.rsplit("/", 1)[-1], code.co_firstlineno, at, to))
            return None

        monitoring.use_tool_id(monitoring.COVERAGE_ID, "answers_market_visits")
        for kind in (events.BRANCH_LEFT, events.BRANCH_RIGHT):
            monitoring.register_callback(monitoring.COVERAGE_ID, kind, taken)
        monitoring.set_events(monitoring.COVERAGE_ID, events.BRANCH_LEFT | events.BRANCH_RIGHT)

    def of(self, its: Any) -> tuple[Heard, int] | None:
        """The run that has these checks or visits, and the number of the visit."""
        for one in reversed(self.heard):
            if one.its is its:
                return one, 0
            if one.of == "visits":
                for number, its_visit in enumerate(one.visits):
                    if its_visit.checks is its:
                        return one, number
        return None

    def run(self, its: Any, of: str) -> Heard:
        found = next((one for one in self.heard if one.its is its), None)
        if found is None:
            self.heard.append(found := Heard(its, of))
            if of == "checks":  # a copy of others has a past that this run does not (`Checks.copy`); as a part of a visit it is in that visit's run
                found.broken = checks(its) != checks(checks_module.Checks())
        return found


LISTENER = Listener()


@contextlib.contextmanager
def inside() -> Iterator[None]:
    LISTENER.deep += 1
    try:
        yield
    finally:
        LISTENER.deep -= 1


def _wrap(where: Any, name: str, hear: Any) -> None:
    old = getattr(where, name)

    def new(*given: Any, **named: Any) -> Any:
        if LISTENER.deep:
            return old(*given, **named)
        LISTENER.taken.clear()
        with inside():
            found = hear(old, *given, **named)
        LISTENER.share()
        return found

    setattr(where, name, new)
    for module in [one for one in sys.modules.values() if getattr(one, "__name__", "").startswith(("leafpeek.plugins.market_analyzer", "test_market", "test_picture_rate"))]:
        for its, value in list(vars(module).items()):
            if value is old:
                setattr(module, its, new)


def _seen(old: Any, its: Any, value: Any, context: Any, now: float, picture: float | None = None) -> Any:
    run = LISTENER.run(its, "visits")
    if its.open is not None:
        run.before(run.number(its.open))
    for number, one in enumerate(run.visits):
        if one is not its.open and any(one is ended for ended in its.ended.values()):
            run.before(number)
    run.broken = run.broken or isinstance(context.get("channel"), str)  # a test's stand-in, which no reader gives
    said: list[bool] = []
    parted, its.parted = its.parted, lambda one: said.append(bool(parted(one))) or said[-1]
    seller = value and value.get("seller")
    worlds = sorted(its.known(seller)) if seller else []
    try:
        out = old(its, value, context, now, picture)
    finally:
        its.parted = parted
    numbers = [run.number(one) for one, _ in out]
    is_open = None if its.open is None else run.number(its.open)
    run.after({"do": "see", "value": value, "context": {name: context.get(name) for name in ("server", "channel", "map", "character")}, "now": now, "picture": picture, "known": worlds,
               "parted": said[0] if said else None}, numbers + ([] if is_open is None else [is_open]), {"out": [[number, ended] for number, (_, ended) in zip(numbers, out)], "open": is_open})
    return out


def _on_visits(step: Any) -> Any:
    def hear(old: Any, its: Any, *given: Any, **named: Any) -> Any:
        run = LISTENER.run(its, "visits")
        if its.open is not None:
            run.before(run.number(its.open))
        made = step(run, *given, **named)
        found = old(its, *given, **named)
        them = [run.number(one) for one in found] if isinstance(found, list) else []
        run.after(made, them + ([] if its.open is None else [run.number(its.open)]), {"found": them, "stocked": sorted(map(list, its.stocked), key=json.dumps)})
        return found
    return hear


def _on_checks(step: Any) -> Any:
    def hear(old: Any, its: Any, *given: Any, **named: Any) -> Any:
        run, number = LISTENER.of(its) or (LISTENER.run(its, "checks"), 0)
        run.before(number)
        made = step(*given, **named)
        found = old(its, *given, **named)
        run.after({**made, "visit": number}, [number], {})
        return found
    return hear


def _seen_then(old: Any, its: Any, at: Any, fits: Any) -> Any:
    """Whether the check fits what the description says is another part's to tell, so the book has the answer beside the question."""
    said: list[bool] = []
    run, number = LISTENER.of(its) or (LISTENER.run(its, "checks"), 0)
    run.before(number)

    def asked(one: Any) -> bool:
        deep, LISTENER.deep = LISTENER.deep, 0  # the plugin's own answer to it, which asks `UnderMouse`
        try:
            said.append(bool(fits(one)))
        finally:
            LISTENER.deep = deep
        return said[-1]

    found = old(its, at, asked)
    run.after({"do": "seen_then", "spot": spot(at), "fits": said[0] if said else None, "visit": number}, [number], {"found": check(found)})
    return found


def _checks_see(rows_: Any, whole: bool, spots: Any, now: float, page: Any = None, pages: Any = None, number: Any = None, followed: bool = True, taken: bool = True) -> Line:
    return {"do": "look", "rows": rows(rows_), "whole": whole, "spots": [spot(one) for one in spots], "now": now, "page": page, "pages": pages, "number": number, "followed": followed, "taken": taken}


def _listed(old: Any, its: Any, picture: Any, page: Any, stocking_: bool) -> None:
    run = LISTENER.run(its, "listed")
    run.before(0)
    old(its, picture, page, stocking_)
    run.after({"do": "take", "rows": rows(picture), "page": page and list(page), "stocking": stocking_}, [0], {})


def _forgotten(old: Any, its: Any) -> None:
    run = LISTENER.run(its, "listed")
    run.before(0)
    old(its)
    run.after({"do": "forget"}, [0], {})


def _hover_step(its: Any, step: Line, ties: list) -> None:
    LISTENER.run(its, "hovers").steps.append({**step, "slots": [its.slots.number, its.slots.page, its.slots.read], "then": {"ties": ties, **json.loads(json.dumps(hovering(its)))}})


def _look(old: Any, its: Any, now: float, rows_: Any, sight_: Any, in_view: Any = None, plain: Any = ()) -> Any:
    ties = old(its, now, rows_, sight_, in_view, plain)
    _hover_step(its, {"do": "look over", "now": now, "rows": rows(rows_), "open": opened(sight_), "in_view": None if in_view is None else sorted(in_view), "plain": sorted(plain)},
                [[spot(tie.spot), row(tie.row), numbers(tie.numbers), tie.fits] for tie in ties])
    return ties


def _forget_hovers(old: Any, its: Any) -> None:
    old(its)
    _hover_step(its, {"do": "forget hovers"}, [])


def _under(name: str, given_as: Any) -> Any:
    def hear(old: Any, its: Any, *given: Any, **named: Any) -> Any:
        step = given_as(*given, **named)
        found = old(its, *given, **named)
        on = step.get("rows") or (step.get("seen") or {}).get("rows")
        if on and isinstance(on[1], str) and on[1] not in ("top", "bottom"):
            LISTENER.run(its, "under").broken = True  # a page that no scroll bar gives
        LISTENER.run(its, "under").steps.append({"do": name, "until": its.until, **step, "then": json.loads(json.dumps(under(its, step.get("now", 0.0))))})
        return found
    return hear


def _seen_under(now: float, seen: Any, holds: bool) -> Line:
    codes = [[list(code) for code in some] for some in (seen.codes, seen.every)]
    return {"now": now, "holds": holds, "seen": {"numbers": numbers(seen.numbers), "rows": on_rows(seen.rows), "why": seen.why, "sure": seen.sure, "at": at(seen.at), "waits": seen.waits,
                                                 "parts": list(seen.parts), "codes": codes[0], "every": codes[1], "made": made(seen.made)}}


def _function(name: str) -> Any:
    _, forms, answer = FUNCTIONS[name]

    def hear(old: Any, *given: Any, **named: Any) -> Any:
        given = tuple(tuple(one) if isinstance(one, Iterator) else one for one in given)
        found = old(*given, **named)
        its = {**ARGUMENTS_LEFT_OUT, **dict(zip(forms, given)), **named}
        line = {"function": name, "arguments": {one: form(its[one]) for one, form in forms.items()}, "answer": answer(found)}
        if name == "compare":
            line["arguments"]["unsure"] = sorted(map(list, getattr(its["now"], "unsure", ())))
        if (name in ("group_of", "average") and found is not None and its["name"] not in IN_THE_GAME) or (groups.PRIMARY, groups.ITEMS) != LISTS:
            return found  # a piece that a test puts into the table, or a list of the plugin that it changes
        LISTENER.functions.setdefault(json.dumps(line), line | ({"taken": sorted(LISTENER.taken)} if BRANCHES in os.environ else {}))
        return found
    return hear


def listen() -> None:
    """Writes down what is asked from now on, but not what the asked ask each other."""
    _wrap(visits.Visits, "see", _seen)
    _wrap(visits.Visits, "still", _on_visits(lambda run, now, picture=None: {"do": "still", "now": now, "picture": picture}))
    _wrap(visits.Visits, "told", _on_visits(lambda run, stocked, now: {"do": "told", "stocked": sorted(map(list, stocked), key=json.dumps), "now": now}))
    _wrap(visits.Visits, "told_late", _on_visits(lambda run, stocked, waiting_, now: {"do": "told_late", "stocked": sorted(map(list, stocked), key=json.dumps),
                                                                                    "waiting": [run.number(one) for one in waiting_], "now": now}))
    _wrap(visits.Visits, "place", _on_visits(lambda run, server, channel, since: {"do": "place", "server": server, "channel": channel, "since": since}))
    _wrap(checks_module.Checks, "see", _on_checks(_checks_see))
    _wrap(checks_module.Checks, "add", _on_checks(lambda one: {"do": "add", "check": check(one)}))
    _wrap(checks_module.Checks, "tried", _on_checks(lambda one, at: {"do": "tried", "row": row(one), "spot": spot(at)}))
    _wrap(later, "follow", _on_checks(lambda now: {"do": "follow", "now": now}))
    _wrap(later, "seen_then", _seen_then)
    _wrap(stocking.Listed, "take", _listed)
    _wrap(stocking.Listed, "forget", _forgotten)
    _wrap(hovers.Places, "look", _look)
    _wrap(hovers.Places, "forget", _forget_hovers)
    under_ = under_mouse.UnderMouse
    _wrap(under_, "see", _under("see under", _seen_under))
    _wrap(under_, "follow", _under("follow under", lambda now, its, rows_, at_: {"now": now, "numbers": numbers(its), "rows": on_rows(rows_), "spot": spot(at_)}))
    _wrap(under_, "speaks_against", _under("speaks against", lambda its, at_, held: {"numbers": numbers(its), "spot": spot(at_), "check": check(held)}))
    _wrap(under_, "see_box", _under("see box", lambda why: {"why": why}))
    _wrap(under_, "miss", _under("miss", lambda now, made, waits, holds, already=False: {"now": now, "made": at(made), "waits": waits, "holds": holds, "already": already}))
    _wrap(under_, "pause", _under("pause", lambda now: {"now": now}))
    _wrap(under_, "forget", _under("forget under", lambda: {}))
    for name, (where, _, _) in FUNCTIONS.items():
        _wrap(where, name, _function(name))


# This file is also a plugin of pytest, which `all` and `write` start

def pytest_collection_finish() -> None:
    if RECORDING in os.environ:
        listen()
        if BRANCHES in os.environ:
            LISTENER.watch()


def pytest_runtest_setup() -> None:
    LISTENER.heard.clear()
    LISTENER.functions.clear()


def pytest_runtest_teardown(item: Any) -> None:
    if RECORDING not in os.environ:
        return
    most, name = int(os.environ[MOST]), f"{item.path.name}::{item.name}"
    counts: Counter = Counter()
    with open(Path(os.environ[RECORDING]) / f"{os.getpid()}.jsonl", "a", encoding="utf-8") as file:
        for run in LISTENER.heard:
            if not run.steps or run.broken or counts[run.of] >= most or TOO_LARGE in str(run.steps):
                continue
            counts[run.of] += 1
            head = {"run": f"{name} ({counts[run.of]})", "of": run.of} | ({"taken": sorted(run.taken)} if BRANCHES in os.environ else {})
            for line in (head, *run.steps):
                file.write(json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n")
        for line in [one for text, one in LISTENER.functions.items() if TOO_LARGE not in text]:
            counts[line["function"]] += 1
            if counts[line["function"]] <= most * 5:
                file.write(json.dumps({**line, "test": name}, ensure_ascii=False, separators=(",", ":")) + "\n")
    LISTENER.heard.clear()
    LISTENER.functions.clear()


def record_tests(words: list[str], most: int, file: Path, branches: bool = False) -> None:
    """The runs of these tests, in one file."""
    given = words or ["tests/test_picture_rate.py", *map(str, sorted((ROOT / "tests").glob("test_market_*.py")))]
    with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
        path = os.pathsep.join([str(ROOT / "tools"), str(ROOT)])
        asked = {RECORDING: folder, MOST: str(most), "PYTHONPATH": path} | ({BRANCHES: "1"} if branches else {})
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-n", "4", "-m", "not owner_data", "-p", "answers_market_visits", *given], cwd=ROOT, env=os.environ | asked, check=False)
        with file.open("w", encoding="utf-8") as out:
            out.write(json.dumps({"book": "market-visits", "format": FORMAT}) + "\n")
            for one in sorted(Path(folder).glob("*.jsonl")):
                with one.open(encoding="utf-8") as lines:
                    out.writelines(lines)


# --- The book ---

Part = tuple[str, set[tuple], list[str]]  # what it is known by, the branches it took, and its lines


def parts(lines: Iterable[str]) -> Iterator[Part]:
    """The runs and the functions, one by one."""
    last: Part | None = None
    for text in lines:
        if text.startswith('{"do"'):
            assert last
            last[2].append(text.rstrip("\n"))
            continue
        if last:
            yield last
            last = None
        line = json.loads(text)
        taken = {tuple(one) for one in line.pop("taken", ())}
        plain = json.dumps(line, ensure_ascii=False, separators=(",", ":"))
        if "run" in line:
            last = f"{line['run']} {line['of']}", taken, [plain]
        elif "function" in line:
            yield plain, taken, [plain]
    if last:
        yield last


def strange(lines: Iterable[str]) -> int:
    """How many names stand in these lines that no test made up."""
    found = 0

    def look(one: Any) -> None:
        nonlocal found
        if isinstance(one, dict):
            for name, value in one.items():
                if name in NAMED and isinstance(value, str) and value and not MADE_UP.fullmatch(value):
                    found += 1
                elif name == "stocked" and isinstance(value, list):
                    found += sum(isinstance(its[0], str) and not MADE_UP.fullmatch(its[0]) for its in value if its)
                else:
                    look(value)
        elif isinstance(one, list):
            for value in one:
                look(value)

    for line in lines:
        look(json.loads(line))
    return found


def chosen(them: Iterable[tuple[str, set[tuple], int]], times: int = TIMES) -> set[str]:
    """Runs until each branch is taken `times` times, or by all there are: always the one that has the most missing ones for its length."""
    left = {name: (taken, length) for name, taken, length in them if taken}
    missing: Counter = Counter()
    for taken, _ in left.values():
        missing.update(taken)
    missing = Counter({one: min(times, many) for one, many in missing.items()})

    def worth(name: str) -> float:
        taken, length = left[name]
        return sum(missing[one] > 0 for one in taken) / (length + 200)

    # What a run is worth only falls while others are chosen, so the first one of the heap that is still worth as much as it was is the best
    heap, found = [(-worth(name), name) for name in left], set()
    heapq.heapify(heap)
    while heap:
        was, name = heapq.heappop(heap)
        if not (now := -worth(name)):
            continue
        if now > was:
            heapq.heappush(heap, (now, name))
            continue
        found.add(name)
        missing.subtract(left[name][0])
    return found


def questions() -> dict[str, list[str]]:
    """Questions that no test asks one by one: each a line with many answers."""
    from leafpeek.plugins.market_analyzer.main import deal_colour, wide
    from leafpeek.tables import items

    every = sorted({item.name for item in items.table()} | IN_THE_GAME)
    from answers_market import Chance

    limits = [(-10, 10), (0, 1), (-1, 0), (-3, 7), (-90, 400)]
    texts = ["", "0%", "-", "?", "+125%", "clean, average: sold 1.23M", "– ·"]
    asked = {"needing_a_hover": ({"names": every}, [name for name in every if checks_module.needs_hover(name)]),
             "deal_colours": ({"limits": limits, "percents": [*range(-120, 121), 399, 400, 401]}, [[deal_colour(p, good, bad) for p in [*range(-120, 121), 399, 400, 401]] for good, bad in limits]),
             "widths": ({"texts": texts}, [[wide(text), wide(text, percent=True)] for text in texts])}
    lines = [{"function": name, "arguments": given, "answer": answer} for name, (given, answer) in asked.items()]
    chance = Chance(1)  # three that only the visits ask: small lists of few rows, so that many are alike

    def some(most: int) -> tuple[Any, ...]:
        kinds = (None, None, ("Opal", 5), ("Opal", 5), ("Garnet", 5), ("Opal", 7))
        found = [chance.one(kinds) for _ in range(1 + chance.below(most))]
        return tuple(one and visits.Row(one[0], None, "Etc", one[1], 1, *chance.one(((1, False), (2, False), (0, True)))) for one in found)

    for _ in range(80):
        now, before = some(6), some(6)
        seen = {k: ((one.name, one.price, one.per_bundle), one.sold) for k, one in enumerate(before) if one is not None}
        if seen:
            maybe = frozenset(k for k in range(len(now)) if not chance.below(4))
            given = {"before": seen, "length": len(before), "rows": now, "maybe": maybe}
            lines.append(_line("moves", given, checks_module.moves(*given.values())))
        lines.append(_line("news", {"top": chance.one((None, before)), "now": now}, None))
        several = sorted({("Opal", 5, 1), ("Garnet", 5, 1)} if chance.below(3) else ())
        same = min(len(before), len(now))  # it is asked only of two lists of one length
        given = {"before": before[:same], "now": now[:same], "several": several}
        lines.append(_line("rows_moved_up", given, visits.rows_moved_up(*given.values())))
    lines += [*_pages(), *_pieces_sold(), *_dates(), *_loose_checks()]
    import answers_market_asked  # the ones that notice small faults planted in the Rust code

    told = [json.dumps({**line, "test": "made"}, ensure_ascii=False, separators=(",", ":")) for line in lines]
    return {line: [line] for line in told} | answers_market_asked.for_visits()


def _pages() -> Iterator[Line]:
    """Two full pages, of which the later one is mostly the first as it can be some time later, with a row changed now and then."""
    from answers_market import Chance

    chance = Chance(2)

    def some() -> visits.Row:
        left = chance.below(4)
        return visits.Row(chance.one(("Opal", "Garnet")), None, "Etc", chance.one((5, 7)), chance.one((1, 1, 10)), left, not left)

    for _ in range(150):
        then = [some() for _ in range(PAGE_ROWS + 1)]
        gone = chance.below(PAGE_ROWS + 1)
        now = [*then[:gone], *then[gone + 1:]][:PAGE_ROWS]
        for _ in range(chance.below(3)):
            at_ = chance.below(PAGE_ROWS)
            one = now[at_] or some()
            left = max(0, one.count + chance.one((-3, -2, -1, 1)))
            now[at_] = chance.one((None, some(), replace(one, count=left, sold=not left), replace(one, count=left, sold=not left)))
        given = {"now": tuple(now), "then": tuple(then[:PAGE_ROWS])}
        yield _line("same_page", given, checks_module.same_page(*given.values()))


def _pieces_sold() -> Iterator[Line]:
    """An item's sold pieces in a few visits of one shop. The visits are made without a thought of what can follow what: any such list has one answer."""
    from answers_market import Chance

    chance, prices = Chance(3), ((500, 1), (700, 1))
    pieces = [(priced, text, left, float(read)) for priced in prices for text, left in (("[]", 7), ("[]", 7), ('[["STR",1,0]]', 7), ("[]", 6)) for read in (1, 2)]
    pieces = list(dict.fromkeys(pieces))

    def seen() -> sold.Seen:
        last = chance.one((0, 2, 4, 6, 6, 8, 12, 12, 14))
        slots_ = {slot: (chance.one(prices), not chance.below(2)) for slot in range(1, last + 1) if not chance.below(3)}
        rows_ = Counter(priced for priced, gone in slots_.values() if gone)
        checks_ = {chance.one(pieces): (bool(chance.below(2)), not chance.below(6)) for _ in range(chance.below(4))}
        places_ = {}
        for one in checks_:
            if last and chance.below(4):
                places_[one] = slot = 1 + chance.below(min(last, 3))
                slots_[slot] = one[0], checks_[one][0]
        if not chance.below(4):
            rows_[chance.one(prices)] += 1
        return sold.Seen(dict(rows_), checks_, last, last - (not chance.below(5) and last > 0), bool(chance.below(4)), slots_, places_)

    def lives() -> list[sold.Seen]:
        """Alike pieces, each for sale in some visits and sold in later ones, on a page that no visit saw whole."""
        its, visits_ = [(piece, chance.below(3), 1 + chance.below(3)) for piece in pieces[:2 + chance.below(3)]], []
        for number in range(5):
            checks_ = {piece: (number >= since + long, False) for piece, since, long in its if since <= number and chance.below(3)}
            gone = sum(number >= since + long for _, since, long in its)
            visits_.append(sold.Seen({prices[0]: gone} if gone and chance.below(3) else {}, checks_, 6, 5))
        return visits_

    for turn in range(500):
        given = lives() if turn >= 400 else [seen() for _ in range(2 + chance.below(4))]
        if chance.below(2):  # the same rows once more, as when nothing was moved
            given.insert(chance.below(len(given)), chance.one(given))
        found = [[number, *priced, piece_sold(piece), rows_] for number, priced, piece, rows_ in sold.sales(given)]
        yield {"function": "pieces_sold", "arguments": {"visits": [seen_there(one) for one in given]}, "answer": found}


def _dates() -> Iterator[Line]:
    """Visits of a seller by a clock that was set now and then: when each began (`Dates.right`), and how many are of one shop."""
    from answers_market import Chance

    chance, day = Chance(4), 86400.0
    for _ in range(150):
        now, off, them = 100 * day, 0.0, []
        for number in range(1, 3 + chance.below(6)):
            now += chance.one((0.1, 0.5, 1, 7, 8)) * day
            off = chance.one((off, off, 0.0, 30 * day, -30 * day, 3 * day))
            began = now + off
            now += 600
            them.insert(0, (number, chance.one(("Made-up wares", "Made-up wares", "Made-up wares", None, "Other wares")), "Hidden Street", began, now + off))
        now += chance.one((0.1, 1, 8)) * day
        dates = store_module.Dates(them, now)
        answer = [[dates.right(one[0], one[3]) for one in them], len(list(store_module.same_shop(them, "Made-up wares", None, now, dates)))]
        yield {"function": "dates", "arguments": {"visits": them, "now": now}, "answer": answer}


def _loose_checks() -> Iterator[Line]:
    """Rows now, and earlier visits whose checks mostly have no slot."""
    from answers_market import Chance

    chance = Chance(5)
    kinds = [(name, price, 1) for name in ("War Bow", "Blue Moon") for price in (5, 7)]

    def held(kind: Any) -> Any:
        strength = chance.below(3)
        return checks_module.Check(*kind[:1], None, *kind[1:], (("STR", strength, 0),), 7, 0, None, None, float(chance.below(3)), not chance.below(3))

    def sight_(most: int, hovered: bool) -> dict[int, Any]:
        return {slot: later.Shown(what := (chance.one(kinds), not chance.below(3)), True, held(what[0]) if hovered and not chance.below(4) else None)
                for slot in range(1, 1 + chance.below(most))}

    for _ in range(150):
        earlier_ = []
        for _ in range(1 + chance.below(3)):
            its = sight_(5, True)
            loose = tuple(held(chance.one(kinds)) for _ in range(chance.below(4)))
            if not chance.below(3):  # as before slots were stored: each row stood there once, and one was hovered twice
                rows_ = chance.one(kinds)
                earlier_.append(later.Earlier({}, (held(rows_), *loose[:1], held(rows_)), dict.fromkeys(kinds[:3], 1) | {rows_: 1}))
                continue
            earlier_.append(later.Earlier(its, loose, dict(Counter(one.what[0] for one in its.values())), pages=1, gives=bool(chance.below(6))))
        now = sight_(4, False)
        given = {"earlier": earlier_, "now": now, "total": chance.one((None, max(now, default=0))), "own": frozenset(), "pages": 1}
        yield _line("taken_over", given, later.taken_over(*given.values()))


def _line(name: str, given: Mapping[str, Any], answer: Any) -> Line:
    _, forms, form = FUNCTIONS[name]
    return {"function": name, "arguments": {one: forms[one](its) for one, its in given.items()}, "answer": form(visits.news(*given.values()) if name == "news" else answer)}


ALSO: tuple[str, ...] = (
    "test_market_below_unread.py::test_a_browser_s_picture_never_gets_the_advice (1) hovers",
    "test_market_below_unread.py::test_a_hover_below_a_row_that_never_reads_counts[False-4] (3) hovers",
    "test_market_below_unread.py::test_the_inventory_that_opens_over_a_row_that_never_reads_is_not_that_row[3] (1) hovers",
    "test_market_below_unread.py::test_who_holds_the_right_end_already_is_not_sent_there (1) hovers",
    "test_market_channel.py::test_a_shop_that_was_out_of_sight_has_the_channel_known_then[0.5-None] (1) visits",
    "test_market_checks.py::test_a_window_s_own_pieces_do_not_make_the_wait_longer[other0] (1) hovers",
    "test_market_checks.py::test_but_not_where_anything_says_or_hides_that_the_list_moved[given2] (1) hovers",
    "test_market_own_opening.py::test_before_the_character_s_name_is_known_a_row_read_since_is_listed_once (1) visits",
    "test_market_page.py::test_a_second_hover_that_replaced_the_first_on_a_sold_row_is_no_second_piece (1) under",
    "test_market_seen_before.py::test_what_the_visit_itself_showed_before_speaks_against_a_check_as_a_visit_in_between_does[AC-expected1-True] (1) visits",
    "test_market_under_mouse.py::test_nor_does_it_go_on_to_another_piece_after_a_box_of_which_nothing_read[False] (1) under",
    "test_market_worlds.py::test_a_world_learned_or_lost_during_a_visit_or_just_after_it_goes_on_with_it[False-Windia-None-Windia] (1) visits",
)  # runs of tests that notice a small fault planted in the Rust code, and that take no branch of their own

# So for single questions: the function, and the test that asks it
ALSO_ASKED: tuple[tuple[str, str], ...] = (
    ("compare", "test_market_star_stacks.py::test_another_player_s_shop_visited_twice_shows_one_sale[1]"),
    ("full", "test_market_page_groups.py::test_the_two_last_steps_say_how_to_see_the_item"),
    ("taken_over", "test_market_number_of_pages.py::test_two_visits_that_showed_the_same_under_other_numbers_of_pages_are_not_the_same"),
    ("unread_box", "test_market_under_mouse.py::test_a_box_of_which_nothing_reads[0.5-no_dot]"),
)


def _also(name: str, lines: list[str]) -> bool:
    """Whether the book keeps this run or question whichever branches it takes."""
    if name in ALSO:
        return True
    line = json.loads(lines[0])
    return (line.get("function"), line.get("test")) in ALSO_ASKED


def write(book: Path, recorded: Path | None = None) -> None:
    """The book, from a recording made by `all` with `--branches`, or from one that is made now."""
    if recorded is None:
        with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
            record_tests([], 20, Path(folder) / "every.jsonl", branches=True)
            write(book, Path(folder) / "every.jsonl")
        return

    def told() -> Iterator[Part]:
        with recorded.open(encoding="utf-8") as lines:
            next(lines)
            yield from parts(lines)

    wanted = chosen((name, taken, sum(map(len, lines))) for name, taken, lines in told())
    wanted |= {name for name, _, lines in told() if _also(name, lines)}
    asked: Counter = Counter()  # of each function a few lines too, also where a run takes its branches
    for name, _, lines in told():
        function = json.loads(lines[0]).get("function")
        if function and asked[function] < TIMES:
            asked[function] += 1
            wanted.add(name)
    keep = sorted(({name: lines for name, _, lines in told() if name in wanted} | questions()).items())
    if left_out := sum(strange(lines) > 0 for _, lines in keep):
        raise SystemExit(f"{left_out} runs hold names that are not among the made-up ones (MADE_UP in answers_market.py). Nothing was written")
    head = json.dumps({"book": "market-visits", "format": FORMAT})
    text = "".join(f"{line}\n" for line in [head, *(line for _, lines in keep for line in lines)])
    book.write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    print(f"{len(keep)} runs and functions, {book.stat().st_size / 1000:.0f} kB")


def add_also(recorded: Path) -> None:
    """The book with the runs of `ALSO` too, from a recording made by `all`."""
    with recorded.open(encoding="utf-8") as lines:
        next(lines)
        found = {name: its for name, _, its in parts(lines) if _also(name, its)}
    if missing := {*ALSO, *ALSO_ASKED} - {*found, *((line.get("function"), line.get("test")) for line in (json.loads(its[0]) for its in found.values()))}:
        raise SystemExit(f"Not in the recording: {sorted(map(str, missing))}")
    if sum(strange(its) > 0 for its in found.values()):
        raise SystemExit("A run holds a name that is not among the made-up ones (MADE_UP in answers_market.py). Nothing was written")
    _put(read() | found)


def add_questions() -> None:
    """The book with the questions of `questions` as they are now, and its runs as they are."""
    _put({name: lines for name, lines in read().items() if json.loads(lines[0]).get("test") != "made"} | questions())


def _put(them: Mapping[str, list[str]]) -> None:
    keep = sorted(them.items())
    head = json.dumps({"book": "market-visits", "format": FORMAT})
    text = "".join(f"{line}\n" for line in [head, *(line for _, lines in keep for line in lines)])
    BOOK.write_bytes(gzip.compress(text.encode(), 9, mtime=0))
    print(f"{len(keep)} runs and functions, {BOOK.stat().st_size / 1000:.0f} kB")


def read(book: Path = BOOK) -> dict[str, list[str]]:
    with gzip.open(book, "rt", encoding="utf-8") as lines:
        assert json.loads(next(lines)) == {"book": "market-visits", "format": FORMAT}
        return {name: lines_ for name, _, lines_ in parts(lines)}


def tests_of(book: Mapping[str, list[str]]) -> list[str]:
    """The tests that a book's runs come from, as pytest is given them."""
    named = {json.loads(lines[0]).get("test") or json.loads(lines[0])["run"].rsplit(" (", 1)[0] for lines in book.values()}
    return [f"tests/{name}" for name in sorted(named - {"made"})]


def differences(book: Mapping[str, list[str]], tests: list[str]) -> Iterator[str]:
    """What the runs of these tests say otherwise than the book, by their names."""
    with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
        record_tests(tests, 20, Path(folder) / "again.jsonl")
        with (Path(folder) / "again.jsonl").open(encoding="utf-8") as lines:
            next(lines)
            now = {name: lines_ for name, _, lines_ in parts(lines)} | questions()
    for name, was in book.items():
        if (found := now.get(name)) != was:
            at = next((k for k, (one, other) in enumerate(zip(was, found)) if one != other), "the end") if found else "nothing"
            yield f"{name[:120]}: from line {at} of it" if found else f"{name[:120]}: not there any more"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("write", "check", "all", "questions", "also"))
    parser.add_argument("--most", type=int, default=20)
    parser.add_argument("--branches", action="store_true", help="with `all`: write down which branches each run takes, for `write`")
    given, words = parser.parse_known_args()
    if given.do == "all":
        record_tests(words[1:], given.most, Path(words[0]), given.branches)
        return 0
    if given.do == "write":
        write(BOOK, Path(words[0]) if words else None)
        return 0
    if given.do == "questions":
        add_questions()
        return 0
    if given.do == "also":
        add_also(Path(words[0]))
        return 0
    book = read()
    found = list(differences(book, tests_of(book)))
    print(*found, f"{len(book)} runs and functions, {len(found)} differ", sep="\n")
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
