"""Two LeafPeeks that record the same opening of the player's own shop in one database: whatever the order in which they write, close, start again and
look again, they count together what the better one of them would alone, and nothing twice. Work item
2026-12-26-market-analyzer-two-leafpeeks-on-one-database-never-lose-a-sale-of-the-own-shop-s-opening ("criterion" is its spec's). Every seller here is invented."""

from __future__ import annotations

import random
import sqlite3
from itertools import product

import pytest

from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Sale, Visit
from test_market_analyzer import Game, row
from test_market_checks import ME
from test_market_own_opening import EIGHT, END, GARNET, OPEN, STOCKING, TOP, WHOLE, close, look

START = 1_000_000.0


class Both:
    """The LeafPeeks "a" and "b" on one database and one clock, before the same screen. `only`: just one of them."""

    def __init__(self, path, bar=END, known=False, counts=(100,), only="ab"):
        self.path, self.bar, self.only, self.now, self.running, self.fell = path, bar, only, START, {}, []
        self.last = self.first = sum(counts)  # in stock, as one of them saw it last
        for name in only:
            self.start(name)
        if known:  # each page is seen while the shop is stocked, so that the whole list is known
            self.see("ab", None, 3, TOP, STOCKING)
        self.see("ab", counts, 3, button=STOCKING)
        self.see("ab", counts, 5)

    def start(self, name):
        if name in self.only and name not in self.running:
            self.running[name] = Game(Store(self.path), now=self.now)

    def see(self, who, counts, times=25, bar=None, button=OPEN):
        """In so many pictures, half a second apart, each seen by one after the other. 25 are enough for another write."""
        rows = [*EIGHT[:5], row("Opal", 800, 60)] if counts is None else [GARNET, *(row("Opal", 900, count) for count in counts)]
        for _ in range(times):
            for name in who:
                if name in self.running:
                    self.running[name].now = self.now
                    look(self.running[name], rows, button, 1, bar=bar or self.bar)
                    self.last = self.last if counts is None else sum(counts)
                self.now += 0.1
            self.now += 0.5 - 0.1 * len(who)

    def shut(self, who):
        """The shop's window goes, and each of them notices in this order."""
        for name in who:
            if name in self.running:
                self.running[name].now = self.now
                close(self.running[name])
            self.now += 4

    def quit(self, name, killed=False):
        if name in self.running:
            game = self.running.pop(name)
            game.now = self.now
            (game.store if killed else game.analyzer).close()

    def end(self):
        self.shut("ab")
        for name in "ab":
            self.quit(name)

    def sold(self):
        db = sqlite3.connect(self.path)
        try:
            return db.execute("select coalesce(sum(items), 0) from sales where name = 'Opal'").fetchone()[0]
        finally:
            db.close()


def play(path, steps, **given):
    """What was recorded as sold after these steps, and what truly sold until the last look."""
    both = Both(path, **given)
    for what, *how in steps:
        if what == "wait":
            both.now += how[0]
        else:
            getattr(both, what)(*how)
    both.end()
    return both.sold(), both.first - both.last


def check(tmp_path, steps, **given):
    """Criteria 1 and 2."""
    found, true = play(tmp_path / "both.sqlite3", steps, **given)
    best = max(play(tmp_path / f"{name}.sqlite3", steps, **given, only=name)[0] for name in "ab")
    assert best <= found <= true, steps


@pytest.mark.parametrize("known", [False, True], ids=["one page", "whole list"])
@pytest.mark.parametrize("ends", ["ab", "ba"])
def test_a_sale_that_only_the_one_that_closes_first_saw_is_kept(tmp_path, known, ends):
    """The request's case: 100, 90 and 45 in stock, of which one LeafPeek alone sees the last."""
    both = Both(tmp_path / "shops.sqlite3", known=known)
    both.see("ba", (90,))
    both.see("a", (45,))
    both.shut(ends)
    assert both.sold() == 55
    both.now += 120
    both.see(ends, (45,))
    assert both.sold() == 55
    both.end()
    assert both.sold() == 55


@pytest.mark.parametrize("again", [(), ("ab",), ("a",), ("b",)], ids=lambda who: "looked again by " + "".join(who or ("none",)))
@pytest.mark.parametrize("between", [(), (("quit", "a"),), (("quit", "a"), ("start", "a")), (("quit", "b", True), ("start", "b"))],
                         ids=["both go on", "one stops", "one starts again", "one is killed and starts again"])
@pytest.mark.parametrize("known", [False, True], ids=["one page", "whole list"])
def test_every_order_of_looks_and_closes(tmp_path, known, between, again):
    for n, (first, second, ends) in enumerate(product(("a", "b", "ab", "ba"), ("a", "b", "ab"), ("ab", "ba"))):
        folder = tmp_path / str(n)
        folder.mkdir()
        steps = [("see", first, (90,)), *between, ("see", second, (45,)), ("shut", ends)]
        check(folder, steps + [step for who in again for step in (("wait", 120), ("see", who, (35,)))], known=known)


@pytest.mark.parametrize("seed", range(60))
def test_random_orders(tmp_path, seed):
    """With one stack or two, a list in sight whole, which is cut into parts, or its last page only, and looks too short for a write."""
    pick = random.Random(seed)
    counts, steps = [100, 60][:pick.choice([1, 1, 2])], []
    given = {"bar": pick.choice([WHOLE, END, END]), "known": pick.random() < 0.5, "counts": tuple(counts)}
    given["known"] &= given["bar"] == END
    for _ in range(pick.randint(3, 9)):
        name, step = pick.choice("ab"), pick.random()
        if step < 0.55:
            stack = pick.randrange(len(counts))
            counts[stack] -= pick.randint(0, counts[stack] // 3)
            steps.append(("see", pick.choice(["a", "b", "ab", "ba"]), tuple(counts), pick.choice([2, 3, 12, 25])))
        else:
            steps.append(("shut", pick.choice(["a", "b", "ab", "ba"])) if step < 0.67 else ("wait", pick.choice([5, 90, 400])) if step < 0.75
                         else ("quit", name, step > 0.83) if step < 0.88 else ("start", name))
    check(tmp_path, steps, **given)


def opening(started=START, seen=60.0):
    return Visit(ME, "", "Mapleroot", None, None, started, started + seen, player=ME, opened=True)


def test_the_total_of_the_two_records_never_falls(tmp_path):
    """Criterion 3: each writes what it knows then, in any order, also less than before, which is left to the comparison with the next visit."""
    pick = random.Random(1)
    for n in range(40):
        stores, most, before = [Store(tmp_path / f"{n}.sqlite3") for _ in range(2)], [0, 0], 0
        visits = [opening(), opening(START + 0.4)]
        for _ in range(8):
            who, items = pick.randrange(2), pick.choice([0, 10, 25, 40, 55])
            stores[who].write(visits[who], True, [Sale("Opal", None, "", 900.0, items, START)] if items else [], {})
            most[who] = max(items, most[who])
            total = sum(one["items"] for one in stores[0].sales("Opal"))
            if all(visit.number for visit in visits):  # one alone is written as ever
                assert total >= before and total >= items
            before = total
        assert before <= max(most)
        for store in stores:
            store.close()


def test_two_rows_with_one_price_for_one_are_shared_as_one_item(tmp_path):
    """Single ones for 900 and pairs for 1,800: the records name both by the price for one."""
    stores = [Store(tmp_path / "shops.sqlite3") for _ in range(2)]
    visits = [opening(), opening()]
    known = [[Sale("Opal", None, "", 900.0, 10, START), Sale("Opal", None, "", 900.0, 6, START)], [Sale("Opal", None, "", 900.0, 12, START)]]
    for who in (0, 1, 0, 1):
        stores[who].write(visits[who], True, known[who], {})
    assert sum(one["items"] for one in stores[0].sales("Opal")) == 16
    for store in stores:
        store.close()


def before_the_table(path):
    """The database as the version before left it (0.2.0): without the table `counted`."""
    db = sqlite3.connect(path)
    db.execute("drop table counted")
    db.commit()
    db.close()


@pytest.mark.parametrize("known", [False, True], ids=["one page", "whole list"])
def test_a_database_of_the_version_before_goes_on(tmp_path, known):
    """Criterion 5: also one whose shop was open when LeafPeek was replaced. Its records stay, and what sells next is counted."""
    path = tmp_path / "shops.sqlite3"
    both = Both(path, known=known)
    both.see("ab", (90,))
    both.end()
    before_the_table(path)
    kept = both.sold()
    assert kept == 10
    both.start("a")
    both.now += 120
    both.see("a", (90,))
    both.shut("a")
    assert both.sold() == kept
    both.now += 120
    both.see("a", (70,))
    both.end()
    assert both.sold() == kept + 20
