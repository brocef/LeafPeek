"""Evenings of the Market Analyzer by chance, richer than those of tools/answers_market.py: shops among whose records there are checks of equipment, a mouse
that goes over their rows, and pictures in which something is covered, misread or not read. They were made to notice small faults planted in the Rust code
(`leafpeek-dev faults`), and only those that notice one that nothing else does are in the book.

    python tools/answers_market_chance.py some <file.gz> 1 200     a book of its own with these evenings, by their numbers
    python tools/answers_market_chance.py questions <file> 1 200   runs for tools/answers_market_store.py: such records, and what the store, the prices and the page say of them
    python tools/answers_market_chance.py together <file.gz> 1 40  a book like that of tools/answers_market_together.py: evenings of the own shop that two LeafPeeks see
    python tools/answers_market_chance.py write                    puts the ones of `NEEDED` into rust/books/market.jsonl.gz, and takes the others by chance out. It is run again
                                                                   after `tools/answers_market.py write`, which writes the tests' evenings alone

A number always gives the same evening. Its size says of which kind it is (`FINE`, `CLOSE`, `KNOWN`, `TWOS`, `WIDE`, `WRONG` and `OWN`; for the runs of questions `MIXED` and `RICH`), so what
is added later needs numbers of its own: with another evening under a number of `NEEDED`, the fault that it is kept for can go unnoticed. What is still open stands in rust/books/faults-market.md.

Python's answers are what counts. The evenings need no sense: a shop's records can say what no shop ever showed, since each such file has one answer too.
Every seller, title and player is made up (`MADE_UP` in tools/answers_market.py)."""

from __future__ import annotations

import argparse
import json
import random
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]

import answers_market as evenings  # noqa: E402

from leafpeek.plugins.market_analyzer import checks, page, prices, verdict, visits  # noqa: E402
from leafpeek.plugins.market_analyzer import store as store_module  # noqa: E402
from leafpeek.tables import equipment  # noqa: E402

NAME = "hovered by chance"
NEEDED: dict[int, int] = {
    10002: 1, 10004: 3, 10007: 2, 10010: 6, 10051: 9, 10058: 8, 10060: 13, 10062: 10, 10076: 14, 20005: 44, 20006: 3, 20015: 7, 20020: 52, 20030: 18, 20035: 5, 20040: 74,
    20044: 56, 20085: 3, 20098: 23, 20120: 10, 21022: 1, 21029: 8, 21038: 11, 21041: 3, 21052: 104, 21064: 6, 21067: 30, 22011: 4, 22028: 19, 22048: 37, 23002: 53,
    23004: 27, 23052: 12, 23065: 10, 23070: 7, 25032: 24, 25043: 40, 30021: 77,
}  # the number of each evening, and how many steps of it
Line = dict[str, Any]

NOW = 1_700_000_000.0
DAY = 86_400.0
ME = "Hero A"
SELLERS = ("Seller A", "Seller B", "Seller C", "Seller D", ME)
TITLES = ("Made-up wares", "Made-up wares", "Other wares")
PIECES = ("Blue Avenger", "Work Gloves", "Green Headband", "Hero's Gladius")
WARES = {"Opal": ("Etc", None, 500), "Garnet": ("Etc", None, 90), "Topaz": ("Etc", None, 1_050_000), "Leaf": ("", None, 40), "Kumbi Throwing Stars": ("Use", 2070005, 640_000),
         **{name: ("Equip", None, 1_000_000) for name in PIECES}}
LONG = tuple("Ware".ljust(many, "e") for many in (39, 40, 41, 59, 60, 61, 90, 260))  # names of as many letters as a cell has room for, and of others; no item has so long a one
WARES |= {name: ("Etc", None, 700 + 900 * k) for k, name in enumerate(LONG)}
CLOSE = 20_000  # from this number on, prices lie at the thresholds of a deal, every scroll has a price, and the window, the texts' size and the places change from picture to picture
KNOWN = 21_000  # from this number on, the thresholds stay the ones that the prices were made for
TWOS = 22_000  # from this number on, many a row is a bundle of two, the smallest there is
WIDE = 23_000  # from this number on, each ware has a listed value too, and there is room for both values on one line of large letters
WRONG = 25_000  # from this number on, the player's thresholds are missing or in the wrong order, by which -10 and 10 count
OWN = 30_000  # from this number on, it is an evening of the player's own shop: stocked, opened, sold from, closed and stocked again, over several pages
MOVES = (-90, -40, -11, -10, -9, -3, 0, 0, 0, 3, 9, 10, 11, 40, 200, 1200)  # a price against the usual one, in percent
ROWS = 6
FINE = 10_000  # from this number on, sizes, places and times are any and not only a few usual ones, and settings can be missing or in the wrong order
UNREAD = [("descriptions", "stat", "unread", {"box": 1, "stat": "STR"}), ("descriptions", "stat", "sum_differs", {"box": 1, "stat": "DEX"}), ("descriptions", "stat", "sum_differs", {"box": 1, "line": 2}),
          ("descriptions", "stats", "no_type", {"box": 1}), ("descriptions", "stats", "no_last_line", {"box": 1}), ("descriptions", "requirement", "unread", {"box": 1, "need": "str"}),
          ("descriptions", "requirement", "unread", {"box": 2, "need": "luk"}), ("descriptions", "jobs", "unread", {"box": 1}), ("descriptions", "stat", "word_unread", {"box": 1}),
          ("descriptions", "name", "covered", {"box": 1}), ("descriptions", "name", "covered", {"box": 2}), ("descriptions", "box", "no_name", {}), ("descriptions", "box", "no_name", {"box": 2}),
          ("descriptions", "box", "too_small", {}), ("player_shop", "stat", "unread", {"box": 1}), ("player_shop", "box", "no_name", {}), ("player_shop", "seller", "unread", {})]


def piece_of(chance: random.Random, name: str) -> Line:
    """What a description says of a piece of this name: clean, scrolled, or with numbers that no such piece has."""
    its = chance.choice(list(equipment.of(name)) or list(equipment.of("Blue Avenger")))
    scrolls = equipment.scrolls_for(its.kind)
    used = chance.choice((0, 0, 1, its.slots or 0, chance.randint(0, its.slots or 0)))
    added: dict[str, int] = {}
    for _ in range(used):
        for stat, n in (chance.choice(scrolls[:chance.choice((1, 3))]).adds.items() if scrolls and chance.random() < 0.8 else ()):
            added[stat] = added.get(stat, 0) + n
    if chance.random() < 0.15:
        added["DEX"] = added.get("DEX", 0) + chance.choice((1, -1))
    stats = [{"name": stat, "total": its.stats.get(stat, 0) + added.get(stat, 0), "added": added.get(stat, 0)} for stat in dict.fromkeys([*its.stats, *added]) if stat in its.stats or added[stat]]
    return {"name": name, "improved": used if chance.random() < 0.9 else chance.choice((0, 1)), "gender": its.gender if chance.random() < 0.8 else None, "type": None,
            "stats": stats, "enhancements": (its.slots or 0) - used}


def price_of(chance: random.Random, name: str) -> int:
    return max(1, WARES[name][2] * (100 + chance.choice(MOVES)) // 100)


class Stack:
    """A place of a shop's list, as it truly is."""

    bundles = (1, 1, 1, 3, 10, 700)  # set by the number of what is being made, before anything else

    def __init__(self, chance: random.Random, names: tuple[str, ...], pieces: dict[str, list[Line]]) -> None:
        self.name = chance.choice(names)
        self.category, self.id, _ = WARES[self.name]
        equip = self.name in PIECES
        self.bundle = 1 if equip and chance.random() < 0.95 else chance.choice(self.bundles)
        self.count = 1 if equip else chance.randint(1, 9)
        self.price = max(1, price_of(chance, self.name) * (1 if self.id else self.bundle))
        self.piece = chance.choice(pieces[self.name]) if equip else None

    def row(self, k: int) -> Line:
        return {"name": self.name, "id": self.id, "category": self.category, "count": self.count, "per_bundle": self.bundle, "price": self.price, "sold": not self.count,
                "place": [5, 156 + 40 * k, 199, 36]}


# --- The records ---

def database(chance: random.Random, names: tuple[str, ...], pieces: dict[str, list[Line]], prefer: str | None = None, odd: bool = False) -> Line:
    """The records of some visits in the last 40 days: of a few shops, whose lists change from one to the next. `odd`: with texts as long as a cell has room for,
    times that lie whole days before now, and prices of which some are damaged."""
    tables: dict[str, list[list[Any]]] = {name: [] for name in ("visits", "listings", "sales", "checks", "slots", "places", "counted", "stocked")}
    moment = NOW - chance.choice((40, 9, 8, 3)) * DAY
    lists: dict[tuple[str, str | None], list[Stack]] = {}
    checks: dict[Stack, tuple[float, bool]] = {}
    worlds = chance.choice(((None,), ("Windia",), ("Windia", "Zenith"), ("Windia", "Windia", None)))
    many = chance.randint(3, 22)
    for number in range(1, many + 1):
        moment += chance.choice((60.0, 3600.0, DAY / 2, DAY, DAY, 2 * DAY, 7 * DAY))
        if moment > NOW - 10:
            moment = NOW - chance.choice((10, 60, 100, 301, 3600))
        seller = prefer if prefer and chance.random() < 0.4 else chance.choice(SELLERS)
        world = chance.choice(worlds)
        title = chance.choice(TITLES) if chance.random() < 0.3 else "Made-up wares"
        shop = lists.setdefault((seller, world), [])
        if not shop or chance.random() < 0.15:
            shop[:] = [Stack(chance, names, pieces) for _ in range(chance.choice((1, 2, 4, 6, 7, 11, 13)))]
        for one in shop:
            if one.count and chance.random() < 0.25:
                one.count -= chance.randint(1, one.count)
            elif chance.random() < 0.05:
                one.price = max(1, one.price + chance.choice((-1, 1, 1000, one.price)))
        if chance.random() < 0.3:
            shop.append(Stack(chance, names, pieces))
        if len(shop) > 1 and chance.random() < 0.2:
            shop.pop(chance.randrange(len(shop)))
        started, seen = moment, moment + chance.choice((0.0, 5.0, 60.0, 400.0))
        place, server = chance.choice(("Free Market <1>", "Free Market <1>", "Free Market <2>", None)), world
        if odd:
            seller, title = chance.choice((*SELLERS, *("S" * many for many in (19, 20, 21)))), chance.choice(("Made-up wares", None, "", *("t" * many for many in (49, 50, 51, 160))))
            place, server = chance.choice((place, "", *("Map".ljust(many, "p") for many in (39, 40, 41, 130)))), world and chance.choice((world, "", *("W" * many for many in (19, 20, 21))))
            seen = NOW - chance.choice((0, 60, DAY - 1, DAY, 2 * DAY, 7 * DAY - 1, 7 * DAY, 7 * DAY + 1, 12 * DAY, 30 * DAY, 30 * DAY + 1, -5, -DAY))
            started = seen - chance.choice((0, 30, 60, DAY))
        if chance.random() < 0.05:
            started, seen = seen, started  # the clock was set back meanwhile
        own = int(seller == ME) if chance.random() < 0.95 else None
        pages = chance.choice((None, 0, (len(shop) - 1) // ROWS + 1, (len(shop) - 1) // ROWS + 1, 3))
        tables["visits"].append([number, number, seller, server, chance.choice((None, 0, 12345, 123456) if odd else (None, 3, 18)), place, title, started, seen,
                                 int(chance.random() < 0.95), own, pages])
        rows: dict[tuple, int] = {}
        shown = []
        for slot, one in enumerate(shop, 1):
            read = chance.random() < 0.93
            certain = int(slot <= ROWS or pages not in (None, 2) or chance.random() < 0.3)
            if read:
                key = (one.name, one.id, one.category, one.price, one.bundle, one.count, int(not one.count))
                rows[key] = rows.get(key, 0) + 1
                shown.append([slot, one.name, one.price, one.bundle, one.count, int(not one.count), int(chance.random() < 0.9)])
            elif chance.random() < 0.5:
                shown.append([slot])
            when = None
            if one.piece and read and chance.random() < 0.6:
                when = checks.get(one, (0.0, False))[0]
                if not when or chance.random() < 0.2:
                    when = started + slot / 1000
                checks[one] = when, True
                stats = json.dumps([[stat["name"], stat["total"], stat["added"]] for stat in one.piece["stats"]])
                tables["checks"].append([len(tables["checks"]) + 1, number, one.name, one.id, one.price, one.bundle, stats, one.piece["enhancements"], one.piece["improved"], one.piece["gender"], None, when,
                                         seen if chance.random() < 0.05 else None, int(not one.count), slot if chance.random() < 0.85 else None])
            if chance.random() < 0.9:
                its = [one.name, one.id, one.price, one.bundle, one.count, int(not one.count)] if read else [None] * 6
                tables["slots"].append([len(tables["slots"]) + 1, number, slot, certain, *its, seen, when])
        for key, times in rows.items():
            was = chance.choice((None, None, None, float(key[3]), key[3] * 1.5))
            if odd:
                was = chance.choice((None, key[3] / key[4], 0.0, -3.0, 1e300, key[3] / key[4] + 1, 5.0, 100.0, 99.994))
                if chance.random() < 0.08:
                    key = (*key[:3], chance.choice((0, -5, 2**53, 9 * 10**15, 9 * 10**15 + 1, 9_999_999_999_999_999)), *key[4:])
            tables["listings"].append([len(tables["listings"]) + 1, number, *key, times, was])
        for one in shop:
            if chance.random() < 0.12:
                each = one.price if one.id and chance.random() < 0.6 else one.price / one.bundle
                tables["sales"].append([len(tables["sales"]) + 1, number, one.name, one.id, one.category, each, chance.choice((1, 2, one.bundle)), started])
        if chance.random() < 0.8:
            tables["places"].append([number, number, pages, json.dumps(shown)])
    for number in range(1, many + 1):
        if chance.random() < 0.05:
            tables["counted"].append([number, number, tables["visits"][number - 1][7], "[]"])
    if chance.random() < 0.15:
        tables["stocked"].append([1, chance.choice(SELLERS), chance.choice(worlds)])
    schema = [one.strip().replace(" if not exists", "") for one in store_module.SCHEMA.split(";") if one.strip()]
    return {"schema": sorted(schema, key=lambda one: not one.startswith("create table")), "rows": {name: rows for name, rows in tables.items() if rows}}


def known_prices(chance: random.Random, given: Line | None, pieces: dict[str, list[Line]]) -> Line:
    """The same records with a sold value of each ware, and with prices of the scrolls that the pieces were scrolled with, so that the plugin has a verdict on them."""
    if given is None:
        given = database(chance, ("Opal",), pieces)
    rows, number = given["rows"], max(one[0] for one in given["rows"]["visits"])
    rows.setdefault("listings", [])
    rows["sales"] = []
    if chance.random() < 0.6:  # the records of the shops can have pieces of their own price groups, else each piece has the clean price
        rows["listings"] = [one for one in rows["listings"] if one[2] not in PIECES]
        for name in ("checks", "slots", "places"):
            rows.pop(name, None)
    for k, seller in enumerate(("Seller E", "Seller F", "Seller G"), 1):
        rows["visits"].append([number + k, number + k, seller, None, None, None, "Made-up wares", NOW - 0.5 * DAY - k * 600, NOW - 0.5 * DAY - k * 600 + 60, 1, 0, None])
    for name in (*WARES,):
        for _ in range(chance.choice((3, 3, 5, 0))):
            rows["sales"].append([len(rows["sales"]) + 1, number + 1, name, WARES[name][1], WARES[name][0], float(WARES[name][2]), 1, NOW - chance.choice((0.1, 0.5, 1.5)) * DAY])
    scrolls = {scroll.name: scroll for name in PIECES for its in equipment.of(name) for scroll in equipment.scrolls_for(its.kind)}
    for name in sorted(scrolls):
        price = chance.choice((900, 25_000, 140_000, 1_300_000))
        for k in (1, 2, 3) if chance.random() < 0.93 else ():
            rows["listings"].append([2000 + len(rows["listings"]), number + k, name, None, "Use", price, 1, 1, 0, 1, None])
    for name in PIECES:
        for k in (1, 2, 3):
            rows["listings"].append([2000 + len(rows["listings"]), number + k, name, None, "Equip", WARES[name][2] + k, 1, 1, 0, 1, None])
    return given


# --- An evening ---

class Evening:
    def __init__(self, number: int) -> None:
        chance = self.chance = random.Random(number)
        Stack.bundles = (1, 1, 1, 2, 2, 700) if TWOS <= number < WRONG else (1, 1, 1, 3, 10, 700)
        self.number, self.now, self.steps = number, NOW, []
        self.names = tuple(chance.sample(list(WARES), chance.choice((2, 3, 4, 5)))) if number % 4 else PIECES
        if number % 3 == 0 and not set(self.names) & set(PIECES):
            self.names += "Blue Avenger",
        self.pieces = {name: [piece_of(chance, name) for _ in range(chance.choice((1, 2, 3)))] for name in PIECES}
        if number >= CLOSE:  # mostly scrolled a little, since what no scroll can make has no cost
            for name in PIECES:
                self.pieces[name] += [one for one in (piece_of(chance, name) for _ in range(12)) if one["stats"] and any(stat["added"] > 0 for stat in one["stats"])][:3]
        if number >= CLOSE and not set(self.names) & set(PIECES):
            self.names += chance.choice(PIECES),
        self.seller = chance.choice((*SELLERS[:4], *SELLERS[:4], ME))
        self.database = database(chance, self.names, self.pieces, self.seller) if chance.random() < 0.9 else None
        self.title = "Made-up wares"
        self.world = chance.choice((None, "Windia", "Zenith"))
        self.stacks = [Stack(chance, self.names, self.pieces) for _ in range(chance.choice((1, 2, 3, 5, 6, 7, 8, 12, 13, 17)))]
        self.page, self.pages_read = 0, True
        self.mouse: tuple[float, float] | None = None
        self.hand = chance.random() < 0.6  # whether the pictures say where the mouse is, as they do on a computer of one's own
        self.old = chance.random() < 0.15  # an older LeafPeek, which did not say what is in view
        self.window = chance.choice((300, 420, 512, 512, 512, 640, 900))
        self.scale, self.shop_scale = chance.choice(((1, 1), (1, 1), (1, 1), (1, 1), (2, 2)))
        self.text_size = chance.choice((1.0, 1.0, 1.0, 0.6, 1.32, 1.33, 1.6))
        self.fine, self.close = number >= FINE, number >= CLOSE
        self.stocks = number >= OWN
        self.button: bool | None = None
        if self.stocks:
            self.close, self.seller, self.old, self.window, self.text_size, self.shift = False, ME, False, 512, 1.0, 0
            self.stacks = self.stacks[:chance.choice((0, 1, 5, 6, 12))] or [Stack(chance, self.names, self.pieces)]
        if self.close:
            self.good, self.bad = -10, 10
            self.database = known_prices(chance, self.database, self.pieces)
            for one in self.stacks:
                self.near(one)
        if self.fine:
            self.window, self.text_size = chance.choice((512, chance.randint(330, 900))), chance.choice((1.0, round(chance.uniform(0.6, 1.7), 2)))
            self.shift = chance.choice((0, 0, chance.randint(-4, 14)))  # the rows' places, a little further down or up
        if WIDE <= number < WRONG:
            self.window, self.text_size = chance.choice((300, 420, 512, 700, 900, 1200, 1600)), chance.choice((1.0, 1.32, 1.33, 1.4, 1.6))
            rows, first = self.database["rows"], max(one[0] for one in self.database["rows"]["visits"]) - 2
            for name in WARES:
                for k in range(chance.choice((3, 3, 3, 0))):
                    rows["listings"].append([5000 + len(rows["listings"]), first + k, name, WARES[name][1], WARES[name][0], WARES[name][2] * chance.choice((1, 2)), 1, 1, 0, 1, None])
        self.channel = chance.choice((None, None, 3))
        self.covered: set[int] = set()
        self.half: set[int] = set()
        self.bag: Line | None = None  # a piece of the player's own bag under the mouse
        self.maker = chance.random() < 0.2
        self.sent: Line | None = None

    def cost(self, one: Stack) -> float | None:
        """What it costs to make its piece, by the prices of `known_prices`."""
        its, listed = one.piece, {name: price for _, _, name, _, _, price, *_ in self.database["rows"]["listings"]}
        found = verdict.judge(its["name"], its["gender"], its["type"], its["improved"], [(stat["name"], stat["total"], stat["added"]) for stat in its["stats"]], its["enhancements"], None,
                              lambda name: prices.MarketValue(float(listed[name]), "", "listed") if name in listed else None, lambda name: prices.MarketValue(float(WARES[name][2] + 1), "", "listed"), -10, 10)
        return found.figure.expected if isinstance(found, verdict.Priced) else None

    def near(self, one: Stack) -> None:
        """Its price lies at a threshold, or a percent beside it."""
        move = self.chance.choice((self.good, self.bad, self.good - 1, self.good + 1, self.bad - 1, self.bad + 1, 0, 1, -1, -50, 60, self.good // 2, self.bad // 2))
        if self.number >= KNOWN and self.chance.random() < 0.8:
            move = self.chance.choice((self.good, self.bad, self.good - 1, self.good + 1, self.bad - 1, self.bad + 1))
        if one.piece and (cost := self.cost(one)) and self.chance.random() < 0.8:
            one.price = max(1, round(cost * (100 + move) / 100))
            return
        one.price = max(1, round(WARES[one.name][2] * (1 if one.id else one.bundle) * (100 + move) / 100))

    @property
    def pages(self) -> int:
        return max(1, (len(self.stacks) - 1) // ROWS + 1)

    @property
    def in_sight(self) -> list[Stack]:
        return self.stacks[self.page * ROWS:][:ROWS]

    def step(self, message: Line) -> None:
        self.steps.append({"at": self.now, "message": message})

    def under(self) -> int | None:
        """The row under the mouse."""
        if self.mouse is None:
            return None
        x, y = self.mouse
        k = int((y - 156) // 40)
        return k if 5 <= x < 204 and 0 <= k < len(self.in_sight) and (y - 156) % 40 < 36 else None

    def description(self) -> Line | None:
        """What the box beside the mouse says."""
        k = self.under()
        if self.mouse is None or (k is None and self.bag is None):
            return None
        x, y = self.mouse
        stack = None if k is None else self.in_sight[k]
        piece = self.bag or stack.piece or {"name": stack.name, "improved": 0, "gender": None, "type": None, "stats": None, "enhancements": None}
        edge = y > 330
        place = [round(x) + 100 - 40 * (edge and x > 100), round(y) + 36 + 24 * self.maker - 60 * edge, 224, 200]
        return {**piece, "place": place, "at_edge": edge} | ({"mouse": [x, y]} if self.hand else {})

    def show(self, seconds: float = 0.25, odd: bool = True, gone: bool = False) -> None:
        """One picture. `odd`: something in it can be misread."""
        chance, now = self.chance, self.now
        if self.close and chance.random() < (0.5 if self.mouse is None else 0.04):  # a verdict needs a description that stays where it is
            self.window, self.shift = chance.choice((512, 512, chance.randint(290, 760))), chance.choice((0, 0, chance.randint(-4, 14)))
            self.text_size, self.scale = chance.choice((1.0, round(chance.uniform(0.5, 1.8), 2))), chance.choice((1, 1, 2))

        def said(value: Any, visible: bool = True) -> Line:
            return {"value": value, "read_at": now, "visible": visible}

        values: Line = {"map": said({"street": "Hidden Street", "name": "Free Market <1>", "id": None}), "character_name_folded": said(ME)}
        if self.world:
            values["server"] = said(self.world)
        if self.channel:
            values["channel"] = said(self.channel)
        areas: Line = {}
        unread = []
        if not gone:
            rows: list[Line | None] = [one.row(k) for k, one in enumerate(self.in_sight)]
            count, misread = len(rows), odd and chance.random() < 0.12
            covered, half = set(self.covered), set(self.half)
            description = self.description()
            if description:
                x, y, width, height = description["place"]
                hidden = {k for k in range(ROWS) if y - 13 < 156 + 40 * k + 33 and 156 + 40 * k < y + height and x < 200}
                covered |= hidden
                if chance.random() < 0.3 and (k := self.under()) is not None and k not in self.covered:
                    covered.discard(k)
            if misread:
                k = chance.randrange(count)
                what = chance.random()
                if what < 0.3:
                    rows[k] = {**rows[k], "sold": not rows[k]["sold"], "count": int(rows[k]["sold"])}
                elif what < 0.5:
                    rows[k] = Stack(chance, self.names, self.pieces).row(k)
                elif what < 0.6:
                    rows[k] = {**rows[k], **chance.choice(({"per_bundle": 0}, {"price": 0}, {"count": -1}))}
                elif what < 0.8:
                    covered.add(k)
                else:
                    half.add(k)
            places = max(count, ROWS if covered and max(covered) >= count and chance.random() < 0.5 else 0)  # an empty place that is covered looks like a row
            rows += [None] * (places - count)
            shown = [None if k in covered and not (k in half and chance.random() < 0.5) else one for k, one in enumerate(rows)]
            first, last = self.page == 0, self.page == self.pages - 1
            bar = (first, last, None if first and last and chance.random() < 0.5 else 0 if first else 186 if last else round(186 * self.page / (self.pages - 1)))
            if odd and chance.random() < 0.06 or not self.pages_read:
                bar = (None, None, None)
            if self.fine and self.shift:
                rows = [one and {**one, "place": [one["place"][0], one["place"][1] + self.shift, *one["place"][2:]]} if one and "place" in one else one for one in rows]
                shown = [one and {**one, "place": [one["place"][0], one["place"][1] + self.shift, *one["place"][2:]]} if one and "place" in one else one for one in shown]
            seller = None if odd and chance.random() < 0.05 else self.seller
            title = "" if odd and chance.random() < 0.05 else self.title
            value = {"title": title, "seller": seller, "rows": shown, "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2],
                     "own_open": self.button if self.stocks else chance.choice((True, True, True, None)) if self.seller == ME else None}
            if not self.old:
                value |= {"covered": [None if one is None and chance.random() < 0.1 else k in covered for k, one in enumerate(shown)], "price_end_covered": [k in half and one is not None for k, one in enumerate(shown)],
                          "text_in_view": [k not in covered and k not in half for k in range(len(shown))]}
            values["player_shop"] = said(value)
            areas["player_shop"] = {"x": 100, "y": 50, "width": self.window * self.shop_scale, "height": 400 * self.shop_scale, "reason": "", "scale": self.shop_scale}
            looked_for = chance.random() < 0.95 or not odd
            if looked_for:
                areas["descriptions"] = {"x": 100, "y": 50, "width": (self.window + 400) * self.scale, "height": 700 * self.scale, "reason": "", "scale": self.scale}
            whole = []
            if description:
                numbers = dict(description)
                what = chance.random() if odd else 1.0
                if what < 0.08 or numbers["stats"] is None:
                    numbers |= {"stats": None, "enhancements": None if chance.random() < 0.7 else numbers["enhancements"]}
                    unread += [chance.choice(UNREAD) for _ in range(chance.choice((0, 1, 1, 2, 3)))]
                elif what < 0.13:
                    numbers |= {"name": None, "improved": None}
                    unread.append(("descriptions", "name", "covered", {"box": 1}))
                elif what < 0.16:
                    numbers["improved"] = None
                elif what < 0.19:
                    numbers["enhancements"] = 1 + (numbers["enhancements"] or 0)
                elif what < 0.24:
                    numbers, unread = None, [*unread, chance.choice(UNREAD)]
                if numbers is not None and numbers["name"] and (numbers["stats"] is not None or chance.random() < 0.5):
                    kit = None if description["stats"] is None or numbers["stats"] is None else {"type": numbers["type"], "attack_speed": None, "requirements": [], "jobs": [], "stats": numbers["stats"],
                                                                                               "enhancements": numbers["enhancements"]}
                    whole = [{"name": numbers["name"], "improved": numbers["improved"], "gender": numbers["gender"], "id": None, "equipment": kit, "place": numbers["place"], "at_edge": numbers["at_edge"]}]
                    if chance.random() < 0.15:
                        whole.append({**whole[0], "place": [numbers["place"][0] + 230, *numbers["place"][1:]]})
                values["equipment_numbers"] = said([] if numbers is None else [numbers])
            else:
                values["equipment_numbers"] = said([], not odd or chance.random() < 0.97)
                unread += [chance.choice(UNREAD)] if odd and chance.random() < 0.04 else []
            values["descriptions"] = said(whole)
        self.sent = {"type": "state", "time": now, "values": values, "areas": areas, "scale": 1, "text_size": self.text_size, "picture_time": now, "new_picture_time": now,
                     "unread": [{"reader": reader, "part": part, "code": code, "facts": facts} for reader, part, code, facts in unread]}
        self.step(self.sent)
        if odd and chance.random() < 0.03:  # drawn again without a new picture
            self.now += 0.1
            self.step({**self.sent, "time": self.now, **chance.choice(({}, {"picture_time": None, "new_picture_time": None}, {"picture_time": self.now}))})
            self.now -= 0.1
        self.now += seconds

    def looks(self, most: int = 3) -> None:
        for _ in range(self.chance.randint(1, most)):
            self.show(self.chance.choice((0.25, 0.25, 0.25, 0.25, 0.5, 1.0, 2.0) if not self.fine else (0.25, 0.25, 0.25, 0.25, 0.29, 0.3, 0.31, 0.5, 0.98, 1.0, 1.95, 2.0, 2.05, 3.0, 9.75, 10.0, 60.0)))

    def stock(self) -> None:
        """An evening of the player's own shop."""
        chance = self.chance
        few = lambda: self.show(chance.choice((0.25, 0.25, 0.25, 0.25, 0.5, 1.0)), odd=chance.random() < 0.3)  # noqa: E731
        for _ in range(chance.choice((1, 2, 2, 3))):
            self.button = False
            for _ in range(chance.randint(2, 12)):
                what = chance.random()
                if what < 0.5 and len(self.stacks) < 20:
                    self.stacks += [Stack(chance, self.names, self.pieces) for _ in range(chance.choice((1, 1, 1, 2, 5)))]
                    self.page = self.pages - 1
                elif what < 0.7 and len(self.stacks) > 1:
                    self.stacks.pop(chance.randrange(len(self.stacks)))
                elif what < 0.75:
                    one = chance.choice(self.stacks)
                    one.count += chance.choice((1, 2))
                self.turn()
                for _ in range(chance.choice((1, 2, 2, 3))):
                    few()
                if chance.random() < 0.12:
                    self.gap()
            if chance.random() < 0.85:
                self.button = chance.choice((True, True, True, None))
            for _ in range(chance.randint(2, 14)):
                what = chance.random()
                if what < 0.55:
                    for _ in range(chance.choice((1, 1, 2))):
                        one = chance.choice(self.stacks)
                        one.count -= chance.randint(1, one.count) if one.count else 0
                elif what < 0.62:
                    self.button = {True: None, None: True, False: True}[self.button]
                elif what < 0.7 and self.world:
                    self.world = chance.choice(("Windia", "Zenith", self.world, self.world))
                self.turn()
                for _ in range(chance.choice((1, 2, 2, 3))):
                    few()
                if chance.random() < 0.2:
                    self.gap()
                if chance.random() < 0.05:
                    self.cover()
        self.show(3.0, gone=True)
        self.show(gone=True)

    def turn(self) -> None:
        self.page = min(self.chance.choice((self.page, self.page, self.page + 1, max(0, self.page - 1), 0)), self.pages - 1)

    def gap(self) -> None:
        """The own shop is out of sight, and perhaps another player's is looked at meanwhile, one of the same world or not."""
        chance = self.chance
        self.show(chance.choice((0.25, 1.75, 1.95, 2.0, 2.05, 30.0, 57.5, 59.75, 60.0, 61.0, 290.0, 299.0, 300.0, 400.0)), gone=True)
        if chance.random() < 0.6:
            self.show(gone=True)
        if chance.random() < 0.3:
            kept = self.seller, self.stacks, self.page, self.button, self.world
            self.seller, self.stacks, self.page, self.button = chance.choice(SELLERS[:3]), [Stack(chance, self.names, self.pieces) for _ in range(chance.choice((1, 3, 7)))], 0, None
            self.world = chance.choice((None, "Windia", "Zenith"))
            self.looks()
            self.seller, self.stacks, self.page, self.button, self.world = kept
        if chance.random() < 0.3:
            self.world = chance.choice((None, "Windia", "Zenith"))
        if chance.random() < 0.3 and self.stacks[0].count:
            self.stacks[0].count -= 1
        self.looks(2)

    def play(self) -> None:
        chance = self.chance
        if self.stocks:
            return self.stock()
        if chance.random() < 0.4:
            self.step({"type": "settings", "settings": {"good_deal_percent": chance.choice((-10, -3, 0, -40)), "bad_deal_percent": chance.choice((10, 3, 0, 40)), "lookback_days": chance.choice((1, 3, 7, 30, 31, 60))}})
        if self.fine and chance.random() < 0.6:
            if WRONG <= self.number < OWN:
                self.step({"type": "settings", "settings": chance.choice(({}, {"lookback_days": 7}, {"good_deal_percent": 20, "bad_deal_percent": -20}, {"good_deal_percent": 5, "bad_deal_percent": 5}))})
            elif self.close and chance.random() < 0.3:
                self.good, self.bad = chance.choice(((-3, 3), (-1, 1), (0, 5), (-5, 0), (-40, 30)))
                self.step({"type": "settings", "settings": {"good_deal_percent": self.good, "bad_deal_percent": self.bad}})
                for one in self.stacks:
                    self.near(one)
            given = {"good_deal_percent": chance.choice((-10, -9, -11, -3, 0, 20)), "bad_deal_percent": chance.choice((10, 9, 11, 3, 0, -20)), "lookback_days": chance.choice((1, 6, 7, 8, 30))}
            if not KNOWN <= self.number < OWN:
                self.step({"type": "settings", "settings": {name: value for name, value in given.items() if chance.random() < 0.6}})
        self.looks()
        for _ in range(chance.randint(4, 14)):
            what = chance.random()
            if what < 0.42:
                self.hover()
            elif what < 0.52 and self.pages > 1:
                self.page = chance.choice([page for page in range(self.pages) if page != self.page])
                self.looks()
            elif what < 0.62:
                one = chance.choice(self.stacks)
                one.count -= chance.randint(1, one.count) if one.count else 0
                self.looks(2)
            elif what < 0.68:
                self.changed()
                self.looks(2)
            elif what < 0.78:
                self.cover()
            elif what < 0.90:
                self.away()
            elif what < 0.94:
                self.pages_read = not self.pages_read
                self.looks(2)
            elif what < 0.97:
                self.step(chance.choice(({"type": "input", "id": "search", "text": chance.choice(self.names)}, {"type": "click", "id": "all items"}, {"type": "page", "id": "newest", "offset": 10})))
            else:
                self.channel = chance.choice((3, 5))
                self.step({"type": "event", "event": {"kind": "whereabouts_changed", "time": self.now, "stint": 1, "sequence": len(self.steps), "data": {"server": self.world, "channel": self.channel,
                                                                                                                                                      "since": chance.choice((None, self.now - 3, NOW))}}})
        self.mouse = None
        self.show(3.0, gone=True)
        self.show(gone=True)

    def hover(self) -> None:
        """The mouse goes over a few rows, or over the bag."""
        chance = self.chance
        self.bag = piece_of(chance, chance.choice(PIECES)) if chance.random() < 0.1 else None
        for _ in range(chance.choice((1, 1, 2, 3))):
            k = chance.randrange(len(self.in_sight))
            self.mouse = chance.choice((20, 45, 120, 193, 200)), 156 + 40 * k + chance.choice((0, 4, 9, 10, 11, 18, 30, 35))
            if self.fine:
                self.mouse = chance.randint(5, 203), 156 + 40 * k + chance.randint(-2, 38)
            if self.close:
                if with_piece := [at for at, one in enumerate(self.in_sight) if one.piece and one.count]:
                    k = chance.choice(with_piece)
                self.mouse = chance.randint(5, 150), 156 + 40 * k + chance.choice((chance.randint(5, 30), chance.randint(-2, 38)))
                self.window, self.scale, self.text_size = chance.choice((512, 512, chance.randint(290, 760))), chance.choice((1, 1, 2)), chance.choice((1.0, round(chance.uniform(0.5, 1.8), 2)))
                for _ in range(4):
                    self.show(odd=False)
            self.looks(4)
            if chance.random() < 0.25:
                one = self.in_sight[min(k, len(self.in_sight) - 1)]
                if chance.random() < 0.5:
                    one.count = 0
                else:
                    self.changed()
                self.looks(2)
        if chance.random() < 0.8:
            self.mouse = self.bag = None
            self.show(chance.choice((0.25, 1.0, 2.0, 3.0)), odd=chance.random() < 0.5)

    def changed(self) -> None:
        """The seller comes by: a row goes, or another one stands there."""
        chance = self.chance
        k = chance.randrange(len(self.stacks))
        if chance.random() < 0.5 and len(self.stacks) > 1:
            self.stacks.pop(k)
        elif chance.random() < 0.5:
            self.stacks[k] = Stack(chance, self.names, self.pieces)
        else:
            self.stacks.append(Stack(chance, self.names, self.pieces))
        self.page = min(self.page, self.pages - 1)

    def cover(self) -> None:
        """Another window lies over some rows for a while."""
        chance = self.chance
        first = chance.randrange(ROWS)
        self.covered = set(range(first, min(ROWS, first + chance.choice((1, 2, 4, 6)))))
        self.half = {first - 1} if first and chance.random() < 0.6 else set()
        self.looks()
        if chance.random() < 0.5:
            self.hover()
        if chance.random() < 0.8:
            self.covered, self.half = set(), set()
            self.looks(2)

    def away(self) -> None:
        """The shop is out of sight, for less than its visit lasts or longer, and is opened again, or another one is."""
        chance = self.chance
        self.mouse = self.bag = None
        self.show(chance.choice((0.25, 1.75, 2.0, 2.25, 30.0, 58.0, 60.0, 61.0, 299.0, 300.0, 400.0, 7200.0, DAY)), gone=True)
        if chance.random() < 0.6:
            self.show(gone=True)
        if chance.random() < 0.3:
            self.seller = chance.choice(SELLERS)
            self.title = chance.choice(TITLES)
            if chance.random() < 0.6:
                self.stacks = [Stack(chance, self.names, self.pieces) for _ in range(chance.choice((1, 3, 6, 7, 13)))]
        if chance.random() < 0.15:
            self.world = chance.choice((None, "Windia", "Zenith"))
        for one in self.stacks:
            if one.count and chance.random() < 0.15:
                one.count -= chance.randint(1, one.count)
        self.page = min(self.page, self.pages - 1) if chance.random() < 0.5 else 0
        self.looks()


def by_chance(number: int) -> tuple[Line, list[Line]]:
    evening = Evening(number)
    evening.play()
    return {"evening": f"{NAME} {number}", "database": evening.database, "notice": ""}, evening.steps


def together(number: int) -> tuple[Line, list[Line]]:
    """An evening of the player's own shop that two LeafPeeks see, for tools/answers_market_together.py. Each looks away at times, above all around the moment when the shop
    opens, so that the two know of the opening at other times, on either side of the 5 seconds within which it is one opening."""
    chance, evening = random.Random(number), Evening(OWN + number)
    evening.play()
    steps: list[Line] = []
    for game in (0, 1):
        steps += [{"at": NOW - 1, "store": game, "file": 0, "opened": True, "wait": 0, "waits": [5000, 0]}, {"at": NOW - 1, "game": game, "store": game, "notice": ""}]
    away = [0.0, 0.0]  # until when each looks away
    before = None
    for step in evening.steps:
        now, shop = step["at"], (step["message"].get("values") or {}).get("player_shop")
        button = shop["value"].get("own_open") if shop and shop["value"] else before
        if before is False and button is not False:
            away[chance.randrange(2)] = now + chance.choice((0.25, 1.0, 4.75, 5.0, 5.25, 5.5, 12.0, 16.0))
        elif chance.random() < 0.04:
            away[chance.randrange(2)] = now + chance.choice((0.5, 1.0, 3.0, 10.0, 70.0))
        before = button
        games = [game for game in (0, 1) if now >= away[game] or step["message"]["type"] == "settings"]
        steps += [{"at": now, "game": game, "message": step["message"]} for game in (games if chance.random() < 0.5 else reversed(games))]
    steps += [{"at": evening.now, "game": game, "stop": True} for game in chance.sample((0, 1), 2)]
    return {"together": f"{NAME} {number}"}, steps


NEEDED_TOGETHER: dict[int, int] = {12: 148, 20: 139, 55: 49, 90: 84, 123: 66}  # the number of each such evening, and how many steps of it


def needed_together() -> list[tuple[Line, list[Line]]]:
    return [(head, its[:steps]) for number, steps in NEEDED_TOGETHER.items() for head, its in (together(number),)]


def needed() -> Iterator[tuple[Line, list[Line]]]:
    """The ones that the book keeps, each as far as the step that matters."""
    for number, steps in NEEDED.items():
        head, its = by_chance(number)
        yield head, its[:steps]


def some(first: int, last: int) -> Iterator[tuple[Line, list[Line]]]:
    return (by_chance(number) for number in range(first, last + 1))


# --- Questions to the store, the prices and the page, on such records ---

def _ids(part: Any) -> Iterator[str]:
    """The ids of the rows of a part's message that hold their item in full."""
    if isinstance(part, dict):
        if "cells" in part and isinstance(part.get("id"), str):
            yield part["id"]
        for one in part.values():
            yield from _ids(one)
    elif isinstance(part, list):
        for one in part:
            yield from _ids(one)


MIXED = 4_000  # from this number on, until RICH, the open shop is shown too, by several thresholds, and rows can stand twice in a visit
RICH = 5_000  # from this number on, a run's records are of one of five kinds, each made for one part of the store or the page
MANY = tuple(sorted({piece.name for piece in equipment.every() if piece.slots}))[:60]
SMALL = ((1, 100), (1, 103), (1, 97), (1, 101), (5999, 60), (10_399, 100), (100, 1), (9_999, 100), (103, 1), (97, 1), (1, 3), (1, 1), (960, 1), (1040, 1), (99_999, 1), (100_000, 1), (103_000, 1))


def rich(chance: random.Random, kind: int) -> tuple[tuple[str, ...], Line]:
    """The names, and the records of a few visits. Kind 0: of many items. 1: much equipment, each piece another. 2: hundreds of sales. 3: prices at the edges of how
    they are written, and pieces at one price. 4: many visits of one shop, that two LeafPeeks can have seen at once."""
    names = tuple(chance.sample(MANY, chance.choice((14, 15, 16, 30, 31, 46)))) if kind == 0 else PIECES if kind == 1 else ("Opal", "Garnet") if kind == 2 else ("Opal", "Garnet", "Blue Avenger")
    rows: dict[str, list[list[Any]]] = {name: [] for name in ("visits", "listings", "sales", "checks", "slots", "places")}
    few: dict[str, list[Line]] = {}  # of each name only two pieces, so that several shops have the same
    visits_, moment = chance.choice((3, 6, 12)), NOW - chance.choice((0.1, 3, 20)) * DAY
    long = kind == 1 and chance.random() < 0.7  # each text as long as can be, by which a page has no room for all lines
    if long:
        visits_, moment = 24, NOW - 3 * DAY
    history = kind == 2 and chance.random() < 0.5
    if history:
        names, visits_, moment = ("Opal",), chance.choice((75, 100, 200)), NOW - 6.9 * DAY
    for number in range(1, visits_ + 1):
        moment = min(NOW - 5, moment + chance.choice((0, 30, 60, 3600, DAY, 2 * DAY, 6 * DAY) if not long and not history else (2000, 4000, 600)))
        started, seen = moment, moment + chance.choice((0, 30, 60, 600))
        seller = "Seller A" if kind == 4 else chance.choice(SELLERS)
        title = chance.choice(("Made-up wares",) * 6 + ("Other wares", None, ""))
        rows["visits"].append([number, number, seller, None if chance.random() < 0.2 else "Windia", 3, chance.choice(("Free Market <1>", None)), title, started, seen, int(chance.random() < 0.95),
                               int(seller == ME), chance.choice((None, None, 0, 1, 2, 3, 2.0) if kind == 4 else (None, 2))])
        if long:
            rows["visits"][-1][2:7] = "S" * (20 + number), chance.choice(("W" * 21, "W" * 30)), 12345, "Map".ljust(100, "p"), "t" * 160
        shown = []
        for slot in range(1, 1 + chance.choice((0, 1, 5, 7, 12) if kind == 4 else (6, 13, 19) if kind == 0 else (13, 40, 90) if kind == 1 else (2,) if history else (3, 6, 8))):
            name = names[(slot + 19 * number) % len(names)] if kind == 0 else chance.choice(names)
            price, bundle = chance.choice(SMALL) if kind == 3 and name != "Blue Avenger" else (chance.choice((95, 100)), 1) if kind == 3 else (chance.choice((500, 700)) if kind == 4 else chance.randint(900, 1_100_000), 1)
            count, category = chance.choice((1, 1, 2) if history else (0, 1, 1, 3)), WARES.get(name, ("Equip",))[0]
            row = [name, None, price, bundle, count, int(not count)]
            rows["listings"].append([len(rows["listings"]) + 1, number, name, None, category, price, bundle, count, int(not count), chance.choice((1, 1, 1, 0, 2)), chance.choice((None, 500.0, 5.0))])
            read = None
            if category == "Equip" and chance.random() < 0.8:
                its = chance.choice(few.setdefault(name, [piece_of(chance, name) for _ in range(2)])) if kind in (3, 4) else piece_of(chance, name)
                read = chance.choice((started + slot / 1000, started, started - 50, started + slot / 1000))
                stats = json.dumps([[one["name"], one["total"], one["added"]] for one in its["stats"]])
                rows["checks"].append([len(rows["checks"]) + 1, number, name, None, price, bundle, stats, its["enhancements"], its["improved"], its["gender"], None, read, seen if chance.random() < 0.1 else None,
                                       int(not count), slot if chance.random() < 0.8 else None])
            if kind != 4 or number % 3:
                blank = chance.random() < 0.1
                rows["slots"].append([len(rows["slots"]) + 1, number, slot, int(chance.random() < 0.8 or slot < 7), *([None] * 6 if blank else row), seen, read if chance.random() < 0.8 else None])
            shown.append([slot, name, price, bundle, count, int(not count), 1])
        if kind == 4 and chance.random() < 0.5:
            rows["places"].append([number, number, chance.choice((None, 1, 2)), json.dumps(shown if chance.random() < 0.7 else [])])
    if kind == 2:
        first, many = chance.choice((2, 20, 29.9)) * DAY, chance.choice((149, 150, 151, 152, 320, 460))
        for name in names:
            for k in range(many):
                when = NOW - first * (1 - k / many) if chance.random() < 0.9 else NOW - first * chance.random()
                rows["sales"].append([len(rows["sales"]) + 1, chance.randint(1, visits_), name, None, "Etc", chance.choice((90.0, 100.0, 103.5, 1000.0, 900.0, 960.0, 1040.0, 9.5)), chance.choice((1, 1, 2)), when])
    schema = [one.strip().replace(" if not exists", "") for one in store_module.SCHEMA.split(";") if one.strip()]
    return names, {"schema": sorted(schema, key=lambda one: not one.startswith("create table")), "rows": {name: them for name, them in rows.items() if them}}


def open_shop(chance: random.Random, names: tuple[str, ...]) -> Line | None:
    """The open shop as the page is given it. What it says of its rows need not fit together."""
    if chance.random() < 0.15:
        return None if chance.random() < 0.5 else {"open": False, "why": "none in sight", "seller": None, "title": "", "own": False, "days": 7, "rows": [], "list": 1}
    seller, own = chance.choice((None, "Seller A", ME, "S" * 20, "S" * 21)), chance.random() < 0.3
    each = chance.choice((100, 1000))

    def value(what: str) -> Any:
        return chance.choice((None, prices.MarketValue(each * chance.choice((1.0, 0.1, 1.11, 0.9)), "3 sold" if what == "sold" else "listed by 3 shops", what, chance.choice((None, NOW, NOW - DAY, NOW - 3 * DAY)))))

    def few(what: str) -> Any:
        return chance.choice((None, None, prices.Few((90.0, 100.0)[:chance.choice((1, 2))], what, chance.choice((None, NOW - 0.5 * DAY, NOW - DAY)))))
    rows: list[Any] = []
    for place in range(1, 1 + chance.choice((0, 1, 3, 6, 6))):
        if chance.random() < 0.1:
            rows.append(None)
            continue
        name = chance.choice((*names, *LONG[:7]))
        price, bundle = chance.choice(((each, 1), (each * 9 // 10, 1), (each * 11 // 10, 1), (each * 10, 10), (each, 100), (89, 1), (111, 1), (each * 19 // 20, 1)))
        left = chance.choice((0, 1, 5))
        one = {"row": visits.Row(name, None, "Etc", price, bundle, left, not left), "covered": chance.choice((None, None, 0, 10, 40, 50, 60, 120)), "sold": value("sold"), "listed": value("listed"),
               "few": prices.FewPrices(few("sold"), few("listed")), "why": chance.choice(("several", "check", "kept", "unfit", "alone", "alone", "few", "unread")),
               "slot": chance.choice((None, place)), "page": chance.choice((None, "top", "bottom")), "place": place}
        if chance.random() < 0.4:
            one["check"] = chance.choice((None, checks.Check(name, None, price, bundle, (("STR", 9, 3), ("Weapon Def.", 6, 0)), 7, 1, None, None, NOW - 60)))
        rows.append(one)
    return {"open": True, "why": "seller not read" if seller is None else None, "seller": seller, "title": chance.choice(("", "Made-up wares", *("t" * many for many in (49, 50, 51, 160)))), "own": own,
            "days": chance.choice((1, 7, 29, 30, 60)), "rows": rows, "list": chance.choice((1, 2))}


def questions(number: int) -> list[Line]:
    """One run for tools/answers_market_store.py: a file with the records of some visits, and what is asked of it."""
    import answers_market_store as asked

    if not asked.AS_IT_IS:
        asked.listen()
    chance, now = random.Random(number), NOW
    Stack.bundles = (1, 1, 1, 2, 2, 700) if 3_000 <= number < RICH else (1, 1, 1, 3, 10, 700)
    odd = number % 4 == 1
    names = tuple(chance.sample((*LONG, "Opal", "Leaf", "Kumbi Throwing Stars", "Blue Avenger"), 5)) if odd else PIECES if number % 3 == 0 else tuple(chance.sample(list(WARES), chance.choice((1, 2, 4))))
    given = database(chance, names, {name: [piece_of(chance, name) for _ in range(chance.choice((1, 2, 3)))] for name in PIECES}, odd=odd)
    if odd and chance.random() < 0.3:  # many of one item
        given["rows"]["listings"] += [[1000 + k, chance.randint(1, 3), names[0], None, "Etc", 500 + 7 * chance.randint(0, 60), 1, 1, 0, 1, None] for k in range(chance.choice((29, 30, 31, 41, 160)))]
    mixed = MIXED <= number < RICH
    limits = [(-10, 10), (-5, 0), (0, 5), (-3, 3), (-20, 20)] if mixed else [(-10, 10)]
    if mixed:
        for name in ("slots", "places") if chance.random() < 0.5 else ():
            given["rows"].pop(name, None)
        for one in given["rows"].get("listings", ()):
            one[9] = chance.choice((1, 2, 2, 3))
    kind = number % 5 if number >= RICH else None
    if kind is not None:
        names, given = rich(chance, kind)
        odd = False
    with tempfile.TemporaryDirectory() as folder:
        evenings._made(Path(folder) / "scans.sqlite3", given)
        store = store_module.Store(Path(folder) / "scans.sqlite3")
        store.clock = lambda: now
        asked.LISTENER.runs.clear()
        its, keys = page.Page(store, lambda: now), ["Opal"]
        shops: list[Any] = []

        def the_shop() -> Line | None:
            """Mostly the one from before, so that its rows can be opened."""
            if not shops or chance.random() < 0.3:
                shops.append(open_shop(chance, names))
            return shops[-1]
        for _ in range(chance.randint(8, 16)):
            name, world, days, what = chance.choice(names), chance.choice((None, "Windia", "Zenith")), chance.choice((1, 3, 7, 30)), chance.random()
            its.world, its.assumed = world, chance.random() < 0.3
            if kind is not None:
                its.world = world = chance.choice((None, "Windia"))
                what = {0: 0.5 + what / 2, 1: 0.5 + what / 2, 2: 0.3 + what * 0.7, 3: 0.3 + what * 0.7, 4: what * 0.5}[kind]
                if kind == 2 and chance.random() < 0.5:
                    prices.item(store, name, now, world)
                    prices.checked(store, name, now, world)
                if kind == 1 and chance.random() < 0.3:
                    its.search(name)
                if kind == 1 and chance.random() < 0.5:  # several lines are open at once, so that the page has no room for all
                    for _ in range(chance.choice((2, 6, 12))):
                        its.unfold(chance.choice(keys))
                        keys = sorted({*keys, *_ids([part.message() for part in its.parts([], -10, 10, the_shop(), None, [])])})
            if what < 0.35:
                since, leave = now - days * DAY, chance.choice((None, *SELLERS))
                chance.choice((lambda: prices.values(store, name, now, leave, days, world), lambda: prices.low(store, name, now, leave, days, world), lambda: prices.own_last(store, name, world),
                               lambda: prices.item(store, name, now, world), lambda: prices.checked(store, name, now, world), lambda: store.sold(name, since, world), lambda: store.sold(name, 0.0, world),
                               lambda: store.sales(name, since, world), lambda: store.checked_listings(name, since, world), lambda: store.items(since), store.counts))()
            elif what < 0.5:
                started = now - chance.choice((0, 60, 400, DAY, 20 * DAY))
                if kind == 4:
                    started = chance.choice(given["rows"]["visits"])[7] + chance.choice((-5, 0, 0, 10, 60, 700))
                visit = visits.Visit("Seller A" if kind == 4 else chance.choice(SELLERS), chance.choice(("Made-up wares", "Other wares", "")), world, None, chance.choice((None, "Free Market <1>", "Free Market <2>")),
                                     started, started + chance.choice((0, 30, 400)), number=chance.choice((None, None, 2, 5)))
                chance.choice((store.previous, store.earlier))(visit)
            elif what < 0.75:
                group = None
                if chance.random() < 0.7 and (some_ := [one for one in prices.checked(store, name, now, world).groups if one is not None]):
                    group = chance.choice(some_)
                chance.choice((lambda: its.search(name), lambda: its.search((name * 9)[:chance.choice((99, 100, 101, 40, 41))]), lambda: its.choose(chance.choice(("all", "kind Etc", "kind Equip", "kind Use"))), lambda: its.search(name[:3].lower()), its.everything, lambda: its.unfold(chance.choice(keys)), lambda: its.unfold(chance.choice(keys)),
                               lambda: its.set_to(name, group), lambda: its.newest_page(chance.choice((0, 10, 20))), lambda: its.items_page(chance.choice((0, 10) if kind is None else (0, 14, 15, 16, 30, 45, 60)))))()
                keys = [*_ids([part.message() for part in (its.parts() if kind is None else its.parts([], -10, 10, the_shop(), None, []))])] or keys
            else:
                now += chance.choice((0, 0, 1, 4.875, 5, 57.75, 60, 61, 3600, DAY))
                said = ["Problem".ljust(chance.choice((9, 299, 300, 301, 700)), "m") for _ in range(chance.choice((0, 0, 1, 2)))]
                if chance.random() < 0.3:
                    its.card(None if kind is None and not mixed else the_shop(), said, *(chance.choice(limits) if mixed else (chance.choice((-10, -3)), chance.choice((10, 3)))))
                elif mixed:
                    if shop := the_shop():  # another object, since what the runs were told is kept as it was
                        shop = {**shop, "rows": [one and {**one, "covered": one["covered"] and chance.choice((9, 10, 40, 49, 50, 59, 60, 119, 120))} for one in shop["rows"]]}
                    its.parts(said, *chance.choice(limits), shop, None, [])
                else:
                    its.parts(said, chance.choice((-10, -3, 0)), chance.choice((10, 3, 0)), *((None, None) if kind is None else (the_shop(), chance.choice((None, "", *("Word".ljust(many, "d") for many in (9, 499, 500, 501, 900)))))), [] if kind is None else ["Line".ljust(chance.choice((9, 499, 500, 501, 900)), "e") for _ in range(chance.choice((0, 1, 5)))])
        run, = [one for one in asked.LISTENER.runs if one.its is store]
        store.close()
    return [{"run": f"{NAME} {number}", **run.head}, *run.steps]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("do", choices=("some", "write", "questions", "together"))
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("numbers", nargs="*", type=int)
    given = parser.parse_args()
    if given.do == "some":
        evenings.write(some(*given.numbers), given.file)
        print(f"{given.file.stat().st_size / 1000:.0f} kB")
        return 0
    if given.do == "together":
        import answers_market_together
        answers_market_together.write([together(number) for number in range(given.numbers[0], given.numbers[1] + 1)], given.file)
        return 0
    if given.do == "questions":
        import answers_market_store as asked
        with given.file.open("w", encoding="utf-8") as file:
            file.write(asked.text({"book": "market-store", "format": asked.FORMAT}))
            for number in range(given.numbers[0], given.numbers[1] + 1):
                file.writelines(map(asked.text, questions(number)))
        return 0
    kept = [one for one in evenings.read() if not one[0]["evening"].startswith(NAME)]
    evenings.write(sorted([*kept, *needed()], key=lambda one: one[0]["evening"]))
    print(f"{len(kept)} evenings and {len(NEEDED)} by chance, {evenings.BOOK.stat().st_size / 1000:.0f} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
