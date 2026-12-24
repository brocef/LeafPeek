"""What puts a check in doubt in a shop of alike pieces never changes what is stored of the shop: its listings, its sales and what its slots showed (work item
2026-12-23-market-analyzer-in-a-shop-of-alike-pieces-that-changes-while-it-is-open-a-hover-s-stats-can-end-up-on). A sale was lost so once.

`record` plays one made-up shop through the whole plugin, by its number: some visits one after another, while pieces sell, are cleared, taken out and put up, pages
are turned, the scroll bar is hidden and rows are covered. It asks nothing of `Checks` that an older LeafPeek lacks, so two versions can be compared with it."""

from __future__ import annotations

import itertools
import random

import pytest

from leafpeek.plugins.market_analyzer import checks, later
from leafpeek.plugins.market_analyzer.checks import Check, Checks, needs_hover
from leafpeek.plugins.market_analyzer.visits import GONE, row_of
from test_market_analyzer import Game, row, shop

PAGE = 6
ME, WHOLE, TOP, END, HIDDEN = "Hero A", (True, True, 0), (True, False, 0), (False, True, 186), (None, None, None)  # what the scroll bar says
NAMES = ("Blue Avenger", "Work Gloves", "Opal")


class Played(Game):
    """Takes a shop in as the plugin does, without drawing it."""

    def __init__(self, seller):
        super().__init__()
        self.seller, self.watched = seller, []

    def picture(self, rows, bar, hover=None, seconds=0.5):
        """`hover`: the row whose stats are read now, and what they say."""
        value = {**shop(rows, self.seller), "first_row_visible": bar[0], "last_row_visible": bar[1], "scroll_position": bar[2]}
        state, analyzer = self.state(value, player=ME), self.analyzer
        analyzer.step(state)
        analyzer.slots.follow(state)
        analyzer._check(state, self.area, value)
        held = analyzer.visits.open.checks
        if hover is not None:
            k, number = hover
            read = row_of(rows[k])
            held.add(Check(read.name, None, read.price, 1, (("DEX", number, 0),), 0, None, None, None, self.now + 0.001, read.sold, spot=analyzer.slots.spot(k)))
            later.follow(held, self.now)
        self.watched.append(([one[:4] for one in held.slots()], held.last_slot(), held.pages))
        self.now += seconds

    def leave(self, seconds=GONE + 1):
        for wait in (seconds, 0.5):
            self.analyzer.step(self.state(None, player=ME))
            self.analyzer.slots.follow(self.state(None))
            self.now += wait

    def stored(self):
        """Every record of the shop but the checks themselves, and how many pieces each visit saw sold first."""
        ask, sold = self.store._db.execute, {}
        for name in NAMES:
            for one in self.store.sold(name):
                key = name, one["visit"], one["price"], one["per_bundle"]
                sold[key] = sold.get(key, 0) + one["rows"]
        return {"listings": ask("select * from listings order by rowid").fetchall(), "sales": ask("select * from sales order by rowid").fetchall(),
                "slots": ask("select visit, slot, certain, name, price, per_bundle, count, sold, seen from slots order by rowid").fetchall(), "sold": sold}


def bar_of(page, pages):
    return WHOLE if pages == 1 else TOP if page == 0 else END if page == pages - 1 else (False, False, round(186 * page / (pages - 1)))


def record(seed, hovers=True):
    """What is stored of the made-up shop with this number, and what its slots showed after each picture."""
    rng = random.Random(seed)
    game, kinds, page = Played(rng.choice([ME, "Seller A"])), rng.choice([1, 1, 2, 2, 3, 5, 40]), 0
    often, hides, covers, twice = rng.choice([0.05, 0.2, 0.5]), rng.choice([0, 0.1, 0.4]), rng.choice([0, 0.05, 0.2]), rng.random() < 0.5
    numbers = itertools.count(1)

    def piece():
        """What its stats say is its number, which no row shows; its place says it, which nothing here looks at."""
        what = rng.randrange(kinds)
        name = NAMES[0] if kinds < 3 else NAMES[what % 3]
        return {"name": name, "price": 5 + what, "count": 1 if needs_hover(name) else rng.randint(1, 3), "sold": False, "number": next(numbers)}

    pieces = [piece() for _ in range(rng.choice([2, 5, 6, 7, 8, 12, 13, 18, 20]))]

    def change():
        what, one = rng.choice(["sell", "sell", "clear", "take out", "put up", "replace"]), rng.randrange(len(pieces))
        if what == "sell" and not pieces[one]["sold"]:
            left = pieces[one]["count"] - 1
            pieces[one] = {**pieces[one], "count": left, "sold": left == 0}
        elif len(pieces) > 1 and (what in ("take out", "replace") or (what == "clear" and pieces[one]["sold"])):
            del pieces[one]
        if what in ("put up", "replace") and len(pieces) < 24:
            pieces.append(piece())

    for _ in range(rng.randint(1, 4)):
        for _ in range(rng.randint(2, 9)):
            if rng.random() < often:
                change()
            pages = -(-len(pieces) // PAGE)
            page = min(page, pages - 1)
            if rng.random() < 0.4:
                page = rng.randrange(pages)
            for _ in range(2 if twice else 1):
                view = pieces[PAGE * page:PAGE * (page + 1)]
                rows = [None if rng.random() < covers else row(one["name"], one["price"], one["count"], sold=one["sold"], category="Equip", place=(one["number"], 0, 200, 36))
                        for one in view]
                k, hover = rng.randrange(len(rows)), None
                if hovers and rng.random() < 0.3 and rows[k] is not None and needs_hover(rows[k]["name"]):
                    hover = k, view[k]["number"]
                game.picture(rows, HIDDEN if rng.random() < hides else bar_of(page, pages), hover, rng.choice([0.5, 0.5, 4.0]))
        game.leave(rng.choice([GONE + 1, 100.0, 5000.0]))
        for _ in range(rng.choice([0, 1, 3])):
            change()
    return game.stored(), game.watched


def test_what_is_stored_of_a_shop_is_the_same_with_and_without_the_doubts(monkeypatch):
    """Without them, `Checks` is as it was before there were any. How many pieces sold is told by the checks too (`sold.sales`), so that alone can differ, and only
    where a check was left out: a sale of which nothing but that check tells is not counted then."""
    seeds, left_out = range(500), set()
    leave_out, moves = Checks._leave_out, checks.moves

    def play(seed):
        return record(seed, hovers=seed % 4 > 0)

    with monkeypatch.context() as patch:
        patch.setattr(Checks, "_leave_out", lambda self, held, now: (left_out.add(seed), leave_out(self, held, now)))
        given = []
        for seed in seeds:
            given.append(play(seed))
    assert len(left_out) > 10  # so these shops do put checks in doubt
    monkeypatch.setattr(Checks, "_leave_out", lambda self, held, now: None)
    monkeypatch.setattr(Checks, "_doubt_alike", lambda self: None)
    monkeypatch.setattr(checks, "moves", lambda *known, **doubts: moves(*known))
    for seed, (stored, watched) in zip(seeds, given):
        before, seen = play(seed)
        sold, sold_before = stored.pop("sold"), before.pop("sold")
        assert (watched, stored) == (seen, before), seed
        assert sold == sold_before or seed in left_out, seed


@pytest.mark.parametrize("twice", [1, 2])
def test_a_sale_on_the_last_page_counts_where_the_first_page_shows_that_a_row_went(twice):
    """The first page has a sold row at its top then, and one of its rows can have gone. That says nothing against the rows read on the last page."""
    game = Played("Seller A")
    for text, bar in (("AAAAAA", TOP), ("AAa", END), ("Aa", END), ("aAAAAA", TOP)):
        for _ in range(twice):
            game.picture([row(NAMES[0], 5, count=int(one.isupper()), sold=one.islower(), category="Equip") for one in text], bar)
    game.leave()
    assert game.stored()["sold"] == {(NAMES[0], 1, 5, 1): 2}
