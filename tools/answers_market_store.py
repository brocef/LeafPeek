"""Writes what the Market Analyzer's store, prices and web page answer when the tests ask them directly, and cases of their plain functions. The Rust code then has to answer the same.

    python tools/answers_market_store.py write             rust/books/market-store.jsonl.gz: the tests' questions, only as few runs as take every branch, and the made cases
    python tools/answers_market_store.py made              only the made cases and the runs by chance (tools/answers_market_asked.py) are written into the book anew
    python tools/answers_market_store.py check             these again: whether Python still answers as that book says; it writes nothing
    python tools/answers_market_store.py all <file> [--most 20] [<pytest's words>]
                                                           the questions of these tests (without words, of all the plugin's tests), so many runs of each

The book of whole evenings (tools/answers_market.py) shows the plugin from outside. This one has a database and what is asked of it. It is gzip, UTF-8, an object in each line.
The first line is the head. Then come:

- `{"run": name, "database": {"schema": [...], "rows": {table: rows}}, "read_only": true or false}`, followed by its steps, each with `at`, what the clock says:
  - `"rows": {table: {"gone": [...], "new": [...]}}` where the database is another than before, with `wrote`: the store's count of its writes, and what else it remembers of them;
  - `"ask": name, "given": {...}, "answer": ...`: a question to the store or to the prices;
  - `"page": number` with `"new"`, `"act"` or `"parts"` / `"card"`: what is done with a page, and the messages of the parts that it draws.
- `{"function": name, "arguments": {...}, "answer": ...}` for a function that takes plain values.
- `{"opening": name, "file": the bytes in base64, ...}`: a file, and what `Store.opened` says of it and makes of it.

An answer that Python raises for is `{"raises": "refused"}` when the database refused and `{"raises": "broken"}` for all else. Numbers are compared as numbers. Every seller, title and
player is invented by the tests; those that read the owner's recordings are left out."""

from __future__ import annotations

import argparse
import base64
import contextlib
import gzip
import inspect
import json
import os
import pickle
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests"), str(Path(__file__).resolve().parent)]

import answers_market as evenings  # noqa: E402
from answers_market_visits import check, row  # noqa: E402

from leafpeek.plugins.market_analyzer import groups, names, page, prices, scrolling, store, verdict  # noqa: E402
from leafpeek.tables import equipment, items  # noqa: E402

BOOK = ROOT / "rust/books/market-store.jsonl.gz"
FORMAT = 1
LARGEST = 1_500_000  # letters of a run: a few tests make thousands of visits
RECORDING, MOST, WAYS = "LEAFPEEK_STORE", "LEAFPEEK_STORE_MOST", "LEAFPEEK_STORE_WAYS"
FOLDER = str(evenings.MAIN.parent)
Line = dict[str, Any]
MADE_UP = re.compile(r"Gems, cheap|Last|(New s|S)hop|S{10}\d\d")  # what these tests' shops are called, besides `evenings.MADE_UP`


# --- Plain forms ---

def group(one: Any) -> Any:
    return None if one is None else [one.name, one.kind, [list(total) for total in one.totals], one.left]


def value(one: Any) -> Any:
    return None if one is None else [one.price, one.how, one.what, one.seen]


def few(one: Any) -> Any:
    return None if one is None else [list(one.prices), one.what, one.seen]


def listing(one: Mapping[str, Any]) -> Line:
    """A listing, a piece that was sold, or a line of the page's tables."""
    found = {name: its for name, its in one.items() if name not in ("check", "checks") and not ("check" in one and name == "alike")}
    if "check" in one:
        found["check"] = check(one["check"])
    if "checks" in one and "check" not in one:
        found["checks"] = [[check(its), slot] for its, slot in one["checks"]]
    return found


def lines(them: Any) -> list:
    return [listing(one) for one in them]


def pieces(one: Any) -> Line:
    return {"sold": lines(one.sold), "listed": lines(one.listed)}


def checked(one: Any) -> Line:
    return {"groups": [[group(key), pieces(its)] for key, its in one.groups.items()], "history": [[group(key), lines(its)] for key, its in one.history.items()]}


def in_full(one: Any) -> Line:
    summary = {name: value(its) if name in ("sold", "listed") else its for name, its in one["summary"].items()}
    return {**one, "summary": summary, "listings": lines(one["listings"]), "history": {name: [list(point) for point in its] for name, its in one["history"].items()}}


def own_last(one: Any) -> Any:
    return None if one is None else [one.low, one.high, one.bundle and list(one.bundle), one.time]


def record(one: Any) -> Any:
    if one is None:
        return None
    places = [[at, its and [*its.kind, its.count, its.sold, its.whole]] for at, its in sorted(one.sight.places.items())]
    return {"rows": [[row(its), times] for its, times in one.rows.items()], "places": places, "pages": one.sight.pages, "by_places": one.by_places}


def shop(one: Mapping[str, Any] | None) -> Any:
    if one is None:
        return None
    def shown(its: Mapping[str, Any]) -> Line:
        return {"row": row(its["row"]), "covered": its.get("covered"), "sold": value(its["sold"]), "listed": value(its["listed"]), "few": [few(some) for some in its["few"]], "why": its["why"],
                "slot": its["slot"], "page": its["page"], "place": its["place"], **({"check": check(its["check"])} if "check" in its else {})}
    return {**{name: one.get(name) for name in ("open", "why", "seller", "title", "own", "days")}, "list": one.get("list", 0), "rows": [its and shown(its) for its in one.get("rows", ())]}


def where(one: Any) -> Any:
    return one if one is None or isinstance(one, str) else list(one)


def visit(one: Any) -> Line:
    """What the store asks of a visit to find the ones before it."""
    return {name: getattr(one, name) for name in ("seller", "title", "server", "map", "started", "seen", "number")}


def same(one: Any) -> Any:
    return one


# --- What the tests ask ---

ASKED: dict[str, tuple[Any, Callable[[Any], Any]]] = {  # where it is, and the form of the answer
    "counts": (store.Store, list), "listing_count": (store.Store, same), "last_seen": (store.Store, same), "worlds": (store.Store, sorted), "worlds_of": (store.Store, sorted),
    "newest_world": (store.Store, same), "items": (store.Store, same), "listings": (store.Store, lines), "checked_listings": (store.Store, lines), "sold": (store.Store, lines),
    "sales": (store.Store, same), "identity": (store.Store, list), "own_listings": (store.Store, lambda found: found and [found[0], [list(one) for one in found[1]]]),
    "_had": (store.Store, bool), "previous": (store.Store, record), "earlier": (store.Store, lambda found: [__import__("answers_market_visits").earlier(one) for one in found]),
    "values": (prices, lambda found: [value(one) for one in found]), "low": (prices, value), "own_last": (prices, own_last), "item": (prices, in_full), "checked": (prices, checked),
}


ALWAYS = ("counts", "listing_count", "last_seen", "worlds", "worlds_of", "newest_world")  # what the clock does not change


class Run:
    """What one store of a test was asked."""

    def __init__(self, its: store.Store) -> None:
        self.its, self.steps, self.pages, self.ended = its, [], [], False
        self.read_only = bool(getattr(its, "read_only_file", False))
        self.known, self.head, self.wrote, self.seen = {}, None, None, None
        self.ways: set[tuple[str, int, int, int]] = set()  # at the branches of the plugin's files, taken by what was asked
        self.told: set[str] = set()  # the questions that every drawing asks, since the last change: once is enough

    def database(self) -> None:
        """The first time: what the store has. Later: what is another since."""
        db = self.its._db
        seen = db.total_changes, db.execute("pragma data_version").fetchone()
        if self.head is None:
            self.known = evenings.contents(db)
            schema = [sql for sql, in db.execute("select sql from sqlite_master where sql is not null and name not like 'sqlite_%' order by type = 'table' desc, name")]
            self.head = {"database": {"schema": schema, "rows": {table: its for table, its in self.known.items() if its}}, "read_only": self.read_only}
        elif seen != self.seen:
            after = evenings.contents(db)
            if changed := evenings.changes(self.known, after):
                self.steps.append({"at": self.its.clock(), "rows": changed})
                self.told.clear()
            self.known = after
        self.seen = seen
        wrote = {"changes": self.its.changes, "sellers": dict(self.its._written), "last": [[seller, last, sorted(self.its._names[seller])] for seller, last in self.its._last.items()], "mine": sorted(self.its._mine), "until": self.its.until}
        if wrote != (self.wrote or {"changes": 0, "sellers": {}, "last": [], "mine": [], "until": ""}):
            self.steps.append({"at": self.its.clock(), "wrote": json.loads(json.dumps(wrote))})
        self.wrote = wrote

    def ready(self) -> bool:
        """Whether the database can be asked, and the test left everything of the store and of LeafPeek as it is."""
        if patched() or self.its.unread is not None or self.its._awaited is not None or replaced(self.its):
            self.ended = True
        if not self.ended:
            try:
                self.database()
            except (sqlite3.Error, AttributeError, KeyError, UnicodeError):
                self.ended = True
        return not self.ended

    def page(self, its: page.Page) -> int | None:
        """The page's number, None for one that a test set to something itself."""
        found = next((number for number, (known, _) in enumerate(self.pages) if known is its), None)
        if replaced(its) or state(its) != (NEW_PAGE if found is None else self.pages[found][1]):
            return None
        if found is None:
            found = len(self.pages)
            self.pages.append([its, NEW_PAGE])
            self.steps.append({"at": its.clock(), "page": found, "new": True})
        return found


def state(its: page.Page) -> str:
    """What clicks and searches leave in a page."""
    return repr([getattr(its, name) for name in ("asked", "kind", "first", "newest", "opened", "last", "clicked", "chosen")])


NEW_PAGE = state(page.Page(store.Store(":memory:"), lambda: 0.0))
PARTS = store, store.Store, prices, page, page.Page, verdict, scrolling, groups, names, equipment, items
AS_IT_IS: list[dict[str, Any]] = []


def own(part: Any) -> dict[str, Any]:
    """The names in a module or class, without those that Python keeps there for itself."""
    return {name: one for name, one in vars(part).items() if not name.startswith("__")}


def patched() -> bool:
    """Whether a test put something of its own in the place of a function or a number."""
    return any(len(now := own(part)) != len(known) or any(known.get(name) is not one for name, one in now.items()) for part, known in zip(PARTS, AS_IT_IS))


def replaced(its: Any) -> bool:
    """Whether a test gave this one object a function of its own."""
    return any(inspect.isfunction(vars(type(its)).get(name)) for name in vars(its))


class Listener:
    def __init__(self) -> None:
        self.runs: list[Run] = []
        self.functions: dict[str, Line] = {}
        self.deep = 0
        self.watched: Run | None = None

    def run(self, its: store.Store) -> Run:
        found = next((one for one in self.runs if one.its is its), None)
        if found is None:
            self.runs.append(found := Run(its))
        return found


LISTENER = Listener()


@contextlib.contextmanager
def inside() -> Iterator[None]:
    LISTENER.deep += 1
    try:
        yield
    finally:
        LISTENER.deep -= 1


WATCH = sys.monitoring.COVERAGE_ID


def _way(code: Any, at: int, to: int) -> Any:
    if LISTENER.watched is not None and code.co_filename.startswith(FOLDER):
        LISTENER.watched.ways.add((Path(code.co_filename).name, code.co_firstlineno, at, to))
    return sys.monitoring.DISABLE  # each way is told once, until another run is watched


@contextlib.contextmanager
def watched(run: Run | None) -> Iterator[None]:
    """Notes which ways are taken for this run, where the book is written."""
    if run is None or WAYS not in os.environ:
        yield
        return
    watch, events = sys.monitoring, sys.monitoring.events
    if LISTENER.watched is not run:
        LISTENER.watched = run
        watch.restart_events()
    watch.set_events(WATCH, events.BRANCH_LEFT | events.BRANCH_RIGHT)
    try:
        yield
    finally:
        watch.set_events(WATCH, 0)


def raised(error: Exception) -> Line:
    return {"raises": "refused" if isinstance(error, sqlite3.OperationalError) else "broken"}


def _wrap(place: Any, name: str, hear: Any) -> None:
    old = getattr(place, name)

    def new(*given: Any, **named: Any) -> Any:
        if LISTENER.deep:
            return old(*given, **named)
        with inside():
            return hear(old, *given, **named)

    setattr(place, name, new)
    for module in [one for one in sys.modules.values() if getattr(one, "__name__", "").startswith(("leafpeek.plugins.market_analyzer", "leafpeek.price", "test_"))]:
        for its, one in list(vars(module).items()):
            if one is old:
                setattr(module, its, new)


def _asked(name: str) -> Any:
    place, form = ASKED[name]
    signature = inspect.signature(getattr(place, name))

    def hear(old: Any, *given: Any, **named: Any) -> Any:
        its = signature.bind(*given, **named)
        its.apply_defaults()
        arguments = dict(its.arguments)
        asked = arguments.pop("self", None) or arguments.pop("store", None)
        run = LISTENER.run(asked) if isinstance(asked, store.Store) else None
        good = run is not None and run.ready()
        at = asked.clock() if good else None
        try:
            with watched(run if good else None):
                found = old(*given, **named)
        except Exception as error:
            if good:
                run.steps.append({"at": at, "ask": name, "given": plain(arguments), "answer": raised(error)})
            raise
        if good:
            step = {"ask": name, "given": plain(arguments), "answer": json.loads(json.dumps(form(found)))}
            if name not in ALWAYS or json.dumps(step) not in run.told:
                run.steps.append({"at": at, **step})
                run.told.add(json.dumps(step))
        return found
    return hear


def plain(arguments: Mapping[str, Any]) -> Line:
    return {name: visit(its) if name == "visit" else its for name, its in arguments.items()}


def _on_page(name: str) -> Any:
    def hear(old: Any, its: page.Page, *given: Any, **named: Any) -> Any:
        arguments = inspect.signature(old).bind(its, *given, **named)
        arguments.apply_defaults()
        arguments = {name: one for name, one in arguments.arguments.items() if name != "self"}
        run = LISTENER.run(its.store)
        good = run.ready()
        number = run.page(its) if good else None
        if number is None:
            run.ended = True
        if good := number is not None:
            at = its.clock()
            step = {"at": at, "page": number, "world": its.world, "assumed": its.assumed, "do": name}
            if name in ("parts", "card"):
                step["given"] = {**arguments, "problems": list(arguments["problems"]), "shop": shop(arguments["shop"])}
                if name == "parts":
                    step["given"]["under"] = list(arguments["under"])
            elif name == "set_to":
                step["given"] = {"where": where(arguments["where"]), "group": group(arguments["group"]), "key": arguments["key"]}
            else:
                step["given"] = arguments
        try:
            with watched(run if good else None):
                found = old(its, *given, **named)
        except Exception as error:
            if good:
                run.steps.append({**step, "answer": raised(error)})
            raise
        if good:
            run.pages[number][1] = state(its)
            run.steps.append({**step, **({"answer": json.loads(json.dumps([one.message() for one in found]))} if name in ("parts", "card") else {})})
        return found
    return hear


PAGE = ("search", "everything", "choose", "items_page", "newest_page", "unfold", "set_to", "parts", "card")


# --- Functions of plain values ---

def made(one: Any) -> Any:
    """What `scrolling.cost` says."""
    return {"expected": one.expected, "first": one.first} if isinstance(one, scrolling.Cost) else type(one).__name__


def choices(them: Any) -> list:
    return [[one.name, one.price, one.success, one.destroy, list(one.adds)] for one in them]


def told(one: Any) -> Line:
    """A verdict, with all that is said of it."""
    found: Line = {"kind": type(one).__name__}
    if isinstance(one, verdict.Priced):
        found |= {"figure": made(one.figure), "lucky": made(one.lucky), "unlucky": made(one.unlucky), "clean": value(one.clean), "asking": one.asking, "percent": one.percent, "judgement": one.judgement,
                  "chaos_left_out": one.chaos_left_out, "wanted": [list(stat) for stat in one.wanted], "ends": [list(end) for end in one.ends], "range": verdict.range_text(one)}
    if isinstance(one, (verdict.Priced, verdict.Missing)):
        found["used"] = [[name, value(its), counted] for name, its, counted in one.used]
    if isinstance(one, verdict.Missing):
        found["names"] = list(one.names)
    if isinstance(one, verdict.CannotMake):
        found |= {"why": one.why, "lucky": one.lucky and made(one.lucky)}
    if isinstance(one, verdict.Unmatched):
        found["why"] = one.why
    return {**found, "lines": [verdict.lines(one, width) for width in (12, 38, 200)], "sentence": [verdict.sentence("Hat", improved, one) for improved in (0, 3)]}


def judged(arguments: Line, old: Any = None) -> Line:
    """`verdict.judge` with the prices by their names."""
    def price(which: str) -> Any:
        def of(name: str) -> Any:
            its = arguments[which].get(name)
            return its and prices.MarketValue(*its)
        return of
    given = {name: arguments[name] for name in ("name", "gender", "type", "improved", "enhancements", "asking", "good", "bad")}
    found = next((piece for piece in equipment.of(arguments["name"]) if piece.id == arguments["record"]), None)
    return told((old or verdict.judge)(**given, stats=[tuple(stat) for stat in arguments["stats"]], scroll_price=price("scrolls"), clean_price=price("clean"), record=found))


def _judge(old: Any, *given: Any, **named: Any) -> Any:
    its = inspect.signature(old).bind(*given, **named)
    its.apply_defaults()
    arguments = {**its.arguments, "stats": [list(stat) for stat in its.arguments["stats"]]}
    said: dict[str, dict[str, Any]] = {"scrolls": {}, "clean": {}}

    def heard(which: str, price: Any) -> Any:
        def of(name: str) -> Any:
            said[which][name] = value(found := price(name))
            return found
        return of
    scroll_price, clean_price = arguments.pop("scroll_price"), arguments.pop("clean_price")
    found = old(**arguments, scroll_price=heard("scrolls", scroll_price), clean_price=heard("clean", clean_price))
    keep("judge", {**arguments, "record": arguments["record"] and arguments["record"].id, **said}, told(found))
    return found


def keep(name: str, arguments: Line, answer: Any) -> None:
    line = json.loads(json.dumps({"function": name, "arguments": arguments, "answer": answer}))
    LISTENER.functions.setdefault(json.dumps(line), line)


def _values(given: list) -> prices.Values:
    return prices.Values(*(one and prices.MarketValue(*one) for one in given))


def _few(given: list) -> prices.FewPrices:
    return prices.FewPrices(*(one and prices.Few(tuple(one[0]), *one[1:]) for one in given))


FUNCTIONS: dict[str, Callable[[Line], Any]] = {  # each from the arguments as the book has them
    "judge": judged,
    "cost": lambda its: made(scrolling.cost(its["clean"], [scrolling.Choice(*one[:4], tuple(one[4])) for one in its["choices"]], tuple(its["target"]), its["slots"])),
    "reachable": lambda its: scrolling.reachable([scrolling.Choice(*one[:4], tuple(one[4])) for one in its["choices"]], tuple(its["target"]), its["slots"]),
    "money": lambda its: prices.money(its["n"]), "brief": lambda its: prices.brief(its["n"]), "mesos": lambda its: verdict.money(its["n"]),
    "percent": lambda its: prices.percent(its["each"], its["market"]), "middle": lambda its: prices.middle(its["prices"]), "mean": lambda its: prices.mean(its["prices"]),
    "bundle_words": lambda its: prices.bundle_words(its["price"], its["size"], its["item"]),
    "value_words": lambda its: [list(one) for one in prices.value_words(its["each"], _values(its["values"]), its["bundled"], its["own"], its["sold"], _few(its["few"]), its["now"], its["read"])],
    "own_words": lambda its: list(prices.own_words(prices.OwnLast(*its["last"][:2], None, its["last"][2]), its["now"], its["each"])),
    "average_words": lambda its: list(prices.average_words(prices.MarketValue(*its["value"]), its["now"])),
}


def _cost(name: str) -> Any:
    def hear(old: Any, *given: Any, **named: Any) -> Any:
        found, its = old(*given, **named), dict(zip(("clean", "choices", "target", "slots") if name == "cost" else ("choices", "target", "slots"), given)) | named
        keep(name, {**its, "choices": choices(its["choices"]), "target": list(its["target"])}, made(found) if name == "cost" else found)
        return found
    return hear


def _value_words(old: Any, *given: Any, **named: Any) -> Any:
    its = inspect.signature(old).bind(*given, **named)
    its.apply_defaults()
    its = its.arguments
    found = old(*given, **named)
    keep("value_words", {**its, "values": [value(one) for one in its["values"]], "few": [few(one) for one in its["few"]]}, [list(one) for one in found])
    return found


def listen() -> None:
    """Writes down what is asked from now on, but not what the asked ask each other."""
    for name, (place, _) in ASKED.items():
        _wrap(place, name, _asked(name))
    for name in PAGE:
        _wrap(page.Page, name, _on_page(name))
    _wrap(verdict, "judge", _judge)
    _wrap(prices, "value_words", _value_words)
    for name in ("cost", "reachable"):
        _wrap(scrolling, name, _cost(name))
    only_read = store.Store.read_only.__func__

    def read_only(cls: Any, *given: Any, **named: Any) -> Any:
        found = only_read(cls, *given, **named)
        found.read_only_file = True
        return found
    store.Store.read_only = classmethod(read_only)
    AS_IT_IS[:] = [own(part) for part in PARTS]


# --- Made cases ---

def cases() -> Iterator[Line]:
    """Numbers at the edges and by chance, the same at each run."""
    chance = random.Random(27)
    near = [0.0, 0.001, 0.004999, 0.005, 0.0099999, 0.01, 0.015, 0.125, 0.5, 1.0, 1.005, 2.675, 9.995, 99.5, 99.994, 99.995, 99.999, 100.0, 100.5, 999.4, 999.5, 9_999.4, 9_999.5, 10_499.5, 10_500.0,
            99_999.4, 99_999.5, 100_000.0, 999_499.4, 999_499.5, 999_500.0, 1_000_000.0, 9_994_999.0, 9_995_000.0, 10_000_000.0, 99_949_999.0, 99_950_000.0, 999_499_999.0, 999_500_000.0, 1_234_567_890.0, 2_147_483_647.0]
    every = near + [round(10 ** chance.uniform(-2.5, 9.5), chance.choice((0, 1, 2, 9))) for _ in range(250)]
    for n in every:
        for name in ("money", "brief", "mesos"):
            yield {"function": name, "arguments": {"n": n}}
    for _ in range(300):
        market = float(chance.choice((1000, 200, 3, chance.randint(1, 10 ** chance.randint(1, 9)))))
        yield {"function": "percent", "arguments": {"each": market * chance.choice((1, 1.025, 0.975, 1.005, chance.uniform(0, 3))), "market": market}}
    for _ in range(400):
        them = [chance.randint(1, 10 ** chance.randint(1, 9)) / chance.choice((1, 1, 3, 7, 100, 299)) for _ in range(chance.choice((1, 2, 3, 4, 5, 9, 40)))]
        yield {"function": "middle", "arguments": {"prices": them}}
        yield {"function": "mean", "arguments": {"prices": them}}
    for _ in range(300):  # sums that no fraction holds, and means that lie exactly between two
        them = [float(chance.choice((-1, 1, 1, 1)) * chance.randint(1, 2 ** chance.choice((3, 30, 53))) * 2 ** chance.choice((0, 0, 1, 5))) for _ in range(chance.choice((2, 2, 3, 4, 8)))]
        yield {"function": "mean", "arguments": {"prices": them}}
    for n in (8.64e18, 8.9e18, 9e18, 9.1e18, 9.36e18, 1e19, 1.2345e21, 123456789e20):
        yield {"function": "money", "arguments": {"n": n}}
    for price, size, item in ((700, 1, None), (299_999, 700, None), (5, 2, 2_000_000), (644_444, 700, 2_070_000), (644_444, 1, 2_070_005), (1, 0, None), (1_000_000, 1_000, 2_079_999), (9, 9, 2_080_000)):
        yield {"function": "bundle_words", "arguments": {"price": price, "size": size, "item": item}}
    now, day = 1_000_000.0, 86_400.0
    for _ in range(300):
        def one(what: str) -> Any:
            return None if chance.random() < 0.4 else [chance.choice(every), "how", what, chance.choice((None, now, now - day, now - day + 0.001, now - 12.5 * day, now + 5))]

        def some(what: str) -> Any:
            return None if chance.random() < 0.5 else [sorted(chance.choice(every) for _ in range(chance.choice((1, 2)))), what, None]
        yield {"function": "value_words", "arguments": {"each": chance.choice(every), "values": [one("sold"), one("listed")], "bundled": chance.random() < 0.5, "own": chance.random() < 0.5,
                                                        "sold": chance.random() < 0.3, "few": [some("sold"), some("listed")], "now": chance.choice((None, now)), "read": chance.random() < 0.8}}
        low = chance.choice(every)
        yield {"function": "own_words", "arguments": {"last": [low, chance.choice((low, low * 2)), now - chance.uniform(0, 3) * day], "now": now, "each": chance.random() < 0.5}}
        yield {"function": "average_words", "arguments": {"value": [low, "how", chance.choice(("sold", "listed")), now - chance.uniform(0, 3) * day], "now": now}}
    for _ in range(250):
        stats = chance.choice((1, 1, 2, 3))
        its = [[f"Scroll {k}", float(chance.choice((0, 500, chance.randint(1, 5_000_000)))), chance.choice((0.1, 0.3, 0.6, 0.7, 1.0, 0.0)), chance.choice((0.0, 0.0, 0.5, 1.0)),
                [chance.choice((0, 1, 2, 5)) for _ in range(stats)]] for k in range(chance.choice((1, 2, 4)))]
        given = {"choices": its, "target": [chance.choice((0, 1, 3, 7, 15, -2)) for _ in range(stats)], "slots": chance.choice((0, 1, 3, 5, 7, 10))}
        yield {"function": "reachable", "arguments": given}
        yield {"function": "cost", "arguments": {"clean": float(chance.choice((1, 10_000, 3_500_000))), **given}}
    yield {"function": "cost", "arguments": {"clean": 1.0, "choices": [["Scroll", 5.0, 0.6, 0.0, [1, 1, 1]]], "target": [150, 150, 150], "slots": 7}}  # too many
    for slots, needs in ((7, 124), (7, 125), (9, 99), (9, 100)):  # as many steps as are worked out at most, and more
        scroll = [["Scroll", 5.0, 0.6, 0.0, [1, 1, 1]]]
        for target in ([needs, needs, 15], [needs, 15, needs - 1]):
            yield {"function": "cost", "arguments": {"clean": 1.0, "choices": scroll, "target": target, "slots": slots}}
    pieces_ = [piece for piece in equipment.every() if piece.slots is not None and equipment.scrolls_for(piece.kind)]
    for _ in range(700):
        yield {"function": "judge", "arguments": _described(chance, chance.choice(pieces_))}


def _described(chance: random.Random, piece: equipment.Equipment) -> Line:
    """What a description could say of a piece, mostly of one that was scrolled with scrolls there are."""
    scrolls = equipment.scrolls_for(piece.kind)
    added: Counter = Counter()
    used = chance.randint(0, piece.slots)
    for _ in range(used):
        if chance.random() < 0.7:
            added.update(chance.choice(scrolls[:chance.choice((1, 3, len(scrolls)))]).adds)
    for stat in piece.stats:
        added[stat] += chance.choice((0, 0, 0, 0, 1, -1))
    if chance.random() < 0.05:
        added[chance.choice(("DEX", "Jump", "Knockback Chance"))] += 1
    stats = [[stat, piece.stats.get(stat, 0) + n + (chance.random() < 0.02), n] for stat, n in added.items() if n or stat in piece.stats]
    names = [scroll.name for scroll in scrolls]

    def price(name: str, known: float) -> Any:
        return [float(chance.randint(1, 10 ** chance.randint(3, 7))), "listed by 3 shops", "listed", None] if chance.random() < known else None
    return {"name": piece.name, "gender": piece.gender, "type": groups.TYPES.get(piece.kind), "improved": chance.choice((None, 0, 1, used)), "stats": stats, "enhancements": piece.slots - used + (chance.random() < 0.02) * 9,
            "asking": chance.choice((None, float(chance.randint(1, 10 ** 8)))), "good": -10, "bad": chance.choice((10, 0)), "record": chance.choice((None, piece.id)),
            "scrolls": {name: price(name, 0.93) for name in names}, "clean": {piece.name: price(piece.name, 0.95)}}


def answered(line: Line) -> Line:
    try:
        answer = FUNCTIONS[line["function"]](line["arguments"])
    except Exception as error:
        answer = raised(error)
    return {**line, "answer": json.loads(json.dumps(answer))}


# --- Files that are opened ---

OLD = """create table visits (id integer primary key, seller text not null, server text, channel integer, map text, title text, started real not null, seen real not null, finished integer not null);
create table listings (visit integer not null references visits(id), name text not null, item_id integer, category text, price integer not null, per_bundle integer not null, count integer not null,
    sold integer not null, rows integer not null, was real);
create table sales (visit integer not null references visits(id), name text not null, item_id integer, category text, each real not null, items integer not null, time real not null);
create index listings_by_name on listings(name);"""
VISITS = """insert into visits values (1, 'Seller A', 'Windia', 3, 'Free Market', 'Cheap', 1000.0, 1060.0, 1), (2, 'Seller B', null, null, null, 'Dear', 2000.0, 2010.5, 0);
insert into listings values (1, 'Meat', 2010000, 'Use', 500, 10, 3, 0, 1, null), (2, 'Meat', 2010000, 'Use', 60, 1, 30, 1, 1, 50.0);
insert into sales values (2, 'Meat', 2010000, 'Use', 60.0, 5, 2000.0);"""
CHECKS = """create table checks (visit integer not null references visits(id), name text not null, item_id integer, price integer not null, per_bundle integer not null, stats text not null, slots integer not null,
    improved integer, gender text, type text, read real not null, ended real, sold integer not null);
insert into checks values (1, 'Green Hat', null, 9000, 1, '[["STR", 3, 1]]', 6, 1, null, 'Hat', 1010.0, null, 0);"""


def files() -> Iterator[tuple[str, bytes]]:
    """Files as an older LeafPeek, another program or a power cut left them."""
    def of(*statements: str) -> bytes:
        db = sqlite3.connect(":memory:")
        db.text_factory = bytes
        for one in statements:
            db.executescript(one)
        found = db.serialize()
        db.close()
        return found
    now = store.SCHEMA
    yield "of 0.1", of(OLD, VISITS)
    yield "of 0.2, with checks", of(OLD, VISITS, CHECKS)
    yield "of 0.3", of(now, ";\n".join(store.INDEXES), VISITS.replace(", 1), (2", ", 1, 1, 2), (2").replace("2010.5, 0)", "2010.5, 0, null, null)"),
                       "insert into stocked values ('Seller A', 'Windia'), ('Seller C', null), (cast(x'ff41' as text), null), ('Seller D', cast(x'ff' as text))")
    yield "empty", b""
    yield "no database", b"This is a text of some length, and no database at all. " * 40
    yield "a broken page", (lambda whole: whole[:4096 + 50] + b"\xff" * 900 + whole[4096 + 950:])(of(OLD, VISITS))
    yield "cut short", of(OLD, VISITS)[:9000]
    yield "a header alone", of(OLD, VISITS)[:100]
    yield "a table without its columns", of("create table visits (id integer primary key, seller text)")
    yield "listings without two columns", of(OLD.replace(" was real", " more real").replace("rows integer", "many integer"))
    yield "tables of another program", of("create table notes (text text); insert into notes values ('kept')")
    yield "worlds that are no text", of(OLD, VISITS, "update visits set server = cast(x'57ff' as text) where id = 1; insert into visits values (3, 'Seller E', 'Bera', 1, null, null, 1.0, 2.0, 1)")
    yield "texts for numbers", of(OLD, VISITS, "update listings set price = 'dear', count = 'many' where visit = 1")


def opened(name: str, data: bytes) -> Line:
    """What becomes of a file, by `Store.opened`, and how it answers."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "scans.sqlite3"
        path.write_bytes(data)
        only_read = _read_only(path)
        its, notice = store.Store.opened(path)
        its._db.text_factory = lambda text: text.decode(errors="replace")  # a text that is none is told too
        answer = {"notice": notice, "until": its.until, "stocked": sorted(map(list, its.stocked), key=json.dumps), "tables": evenings.contents(its._db),
                  "schema": [list(one) for one in its._db.execute("select type, name, sql from sqlite_master where name not like 'sqlite_%' order by name")],
                  "files": len(list(Path(folder).iterdir()))}
        its.close()
    return {"opening": name, "file": base64.b64encode(data).decode(), "read_only": only_read, "answer": json.loads(json.dumps(answer))}


def _read_only(path: Path) -> Any:
    try:
        its = store.Store.read_only(path)
    except Exception as error:
        return ["Missing" if isinstance(error, FileNotFoundError) else type(error).__name__, str(error).replace(str(path), "PATH")]
    try:
        return list(its.counts())
    except Exception as error:
        return raised(error)
    finally:
        its.close()


# --- The book ---

def pytest_collection_finish() -> None:
    if RECORDING in os.environ:
        listen()
    if WAYS in os.environ:
        sys.monitoring.use_tool_id(WATCH, "answers_market_store")
        for kind in (sys.monitoring.events.BRANCH_LEFT, sys.monitoring.events.BRANCH_RIGHT):
            sys.monitoring.register_callback(WATCH, kind, _way)


def pytest_runtest_setup() -> None:
    LISTENER.runs.clear()
    LISTENER.functions.clear()


def pytest_runtest_teardown(item: Any) -> None:
    if RECORDING not in os.environ:
        return
    most, name = int(os.environ[MOST]), f"{item.path.name}::{item.name}"
    if WAYS in os.environ:
        with open(Path(os.environ[RECORDING]) / f"{os.getpid()}.pickle", "ab") as file:
            for number, run in enumerate(LISTENER.runs, 1):
                if run.head is not None and run.ways:
                    pickle.dump((run.ways, [{"run": f"{name} ({number})", **run.head}, *run.steps]), file)
        LISTENER.runs.clear()
        LISTENER.functions.clear()
        return
    with open(Path(os.environ[RECORDING]) / f"{os.getpid()}.jsonl", "a", encoding="utf-8") as file:
        runs = [run for run in LISTENER.runs if run.head is not None and any("ask" in step or "answer" in step for step in run.steps)]
        for number, run in enumerate(runs[:most], 1):
            for line in ({"run": f"{name} ({number})", **run.head}, *run.steps):
                try:
                    file.write(text(line).encode().decode())
                except UnicodeEncodeError:  # half a sign, which no program can send: Rust has no such text
                    break
        for line in list(LISTENER.functions.values())[:most * 5]:
            file.write(text(line))
    LISTENER.runs.clear()
    LISTENER.functions.clear()


def text(line: Any) -> str:
    return json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n"


@contextlib.contextmanager
def recorded(words: list[str], **more: str) -> Iterator[Path]:
    """The folder with what each process of these tests heard."""
    given = words or ["tests/test_price_command.py", "tests/test_scroll_verdict.py", "tests/test_scrolling.py", *map(str, sorted((ROOT / "tests").glob("test_market_*.py")))]
    with tempfile.TemporaryDirectory(dir=os.environ.get("LEAFPEEK_TEST_TEMP")) as folder:
        path = os.pathsep.join([str(ROOT / "tools"), str(ROOT)])
        subprocess.run([sys.executable, "-m", "pytest", "-q", "-m", "not owner_data", "-p", "answers_market_store", *given], cwd=ROOT,
                       env=os.environ | {RECORDING: folder, "PYTHONPATH": path} | more, check=False)
        yield Path(folder)


def made_here() -> Iterator[Line]:
    """The cases that need no test."""
    yield from map(answered, cases())
    for name, data in files():
        yield opened(name, data)
    import answers_market_asked  # the ones that notice small faults planted in the Rust code

    yield from answers_market_asked.for_store()


def record_tests(words: list[str], most: int, file: Path) -> None:
    """The questions of these tests, in one file."""
    with recorded(words, **{MOST: str(most)}) as folder, file.open("w", encoding="utf-8") as out:
        out.write(text({"book": "market-store", "format": FORMAT}))
        for one in sorted(folder.glob("*.jsonl")):
            with one.open(encoding="utf-8") as lines_:
                out.writelines(lines_)
        out.writelines(map(text, made_here()))


def strange_names(lines_: Iterable[Line]) -> int:
    """How many names of sellers and shops are not among the made-up ones. The names themselves are not told, since a message may be copied elsewhere."""
    found, schema = set(), []
    for line in lines_:
        if "run" in line:
            schema, rows = line["database"]["schema"], line["database"]["rows"]
        else:
            rows = {table: its["new"] for table, its in line.get("rows", {}).items() if its["new"]}
        if rows:
            found |= set(evenings.names({"database": {"schema": schema, "rows": rows}}, []))
    return sum(not (evenings.MADE_UP.fullmatch(name) or MADE_UP.fullmatch(name)) for name in found)


def write(words: list[str]) -> str:
    """The book, with only as few runs as take every way that all of them take."""
    runs = []
    with recorded(words, **{MOST: "0", WAYS: "1"}) as folder:
        for one in folder.glob("*.pickle"):
            with one.open("rb") as file, contextlib.suppress(EOFError):
                while True:
                    ways, steps = pickle.load(file)
                    ways |= {(one, 0, 0, 0) for step in steps for kind in ("ask", "do") if (one := step.get(kind))}  # so that each question is in the book
                    with contextlib.suppress(UnicodeEncodeError):
                        whole = "".join(map(text, steps))
                        whole.encode()
                        runs.append((len(whole), steps[0]["run"], ways, whole))
    runs = sorted(run for run in runs if run[0] < LARGEST)  # the shorter one of two that take as many
    chosen = [runs[number] for number in evenings.fewest([ways for _, _, ways, _ in runs])]
    if strange := sum(strange_names(map(json.loads, whole.splitlines())) for *_, whole in chosen):
        raise ValueError(f"{strange} names of sellers or titles are not among the made-up ones. Nothing was written")
    every = text({"book": "market-store", "format": FORMAT}) + "".join(run[-1] for run in sorted(chosen, key=lambda run: run[1])) + "".join(map(text, made_here())) + _by_chance()
    BOOK.write_bytes(gzip.compress(every.encode(), 9, mtime=0))
    return f"{len(chosen)} of {len(runs)} runs, {every.count(chr(10))} lines, {BOOK.stat().st_size / 1000:.0f} kB"


def _by_chance() -> str:
    """The needed runs of tools/answers_market_chance.py."""
    import answers_market_asked

    return answers_market_asked.patched_runs("store")


def add_made() -> str:
    """The book with the cases that need no test as they are now, and its runs of the tests as they are."""
    lines_ = read()
    first = next(number for number, line in enumerate(lines_) if "function" in line or "opening" in line)
    every = text({"book": "market-store", "format": FORMAT}) + "".join(map(text, [*lines_[:first], *made_here()])) + _by_chance()
    BOOK.write_bytes(gzip.compress(every.encode(), 9, mtime=0))
    return f"{every.count(chr(10))} lines, {BOOK.stat().st_size / 1000:.0f} kB"


def by_chance(lines_: list[Line]) -> list[Line]:
    """The runs by chance of a book, which stand after everything else."""
    last = max(number for number, line in enumerate(lines_) if "function" in line or "opening" in line)
    return lines_[last + 1:]


def read(path: Path = BOOK) -> list[Line]:
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8") as file:
        next(file)
        return [json.loads(line) for line in file]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("write", "made", "check", "all"))
    parser.add_argument("--most", type=int, default=20)
    given, words = parser.parse_known_args()
    if given.do == "all":
        record_tests(words[1:], given.most, Path(words[0]))
        return 0
    if given.do == "write":
        print(write(words))
        return 0
    if given.do == "made":
        print(add_made())
        return 0
    known = [line for line in read() if "function" in line or "opening" in line]
    other = [line.get("function", line.get("opening")) for line, now in zip(known, made_here(), strict=True) if line != now]
    print(f"{len(known)} cases, {len(other)} have another answer: {', '.join(sorted(set(other)))}")
    if same := by_chance(read()) == [json.loads(line) for line in _by_chance().split("\n")[:-1]]:
        print("The runs by chance are the same")
    else:
        print("A run by chance has another answer")
    return bool(other) or not same


if __name__ == "__main__":
    sys.exit(main())
