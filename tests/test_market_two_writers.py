"""Two LeafPeeks that record the same opening of the player's own shop in one database: whatever the order in which they write, close, start again and
look again, they count together what the better one of them would alone, and nothing twice. Work item
2026-12-26-market-analyzer-two-leafpeeks-on-one-database-never-lose-a-sale-of-the-own-shop-s-opening ("criterion" is its spec's). Every seller here is invented."""

from __future__ import annotations

import random
import sqlite3
import subprocess
import sys
import textwrap
from contextlib import suppress
from functools import cache
from itertools import product
from pathlib import Path

import pytest

from leafpeek.plugins.market_analyzer import store as storing
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import Sale, Visit
from test_market_analyzer import Game, row
from test_market_checks import ME
from test_market_own_opening import EIGHT, END, GARNET, OPEN, STOCKING, TOP, WHOLE, close, look

START = 1_000_000.0


@cache
def ready() -> bytes:
    """A database file that LeafPeek has just made. Making its tables took more than half of the time of a test that begins with many files."""
    store = Store(":memory:")
    try:
        return store._db.serialize()
    finally:
        store.close()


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
            if not self.path.exists():
                self.path.write_bytes(ready())
            self.running[name] = Game(Store(self.path), now=self.now)
            # Nothing here is about a power cut, and waiting for the disk took most of the time on Windows. The test with two programs waits for it
            self.running[name].store._db.execute("pragma synchronous = off")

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


def begun(path, who="ab"):
    """The LeafPeeks of `who` have seen the shop being stocked with 60, and nobody has seen it open."""
    both = Both.__new__(Both)
    both.path, both.bar, both.only, both.now, both.running, both.first, both.last = path, END, "ab", START, {}, 60, 60
    for name in who:
        both.start(name)
    both.see(who, (60,), 3, button=STOCKING)
    return both


@pytest.mark.parametrize("starts", ["both saw it stocked", "a starts while it is stocked", "a stops looking"])
@pytest.mark.parametrize("pictures", [4, 10, 11, 60, 240])
def test_an_opening_that_the_other_sees_later_is_the_same_one(tmp_path, starts, pictures):
    """Criterion 2: `pictures` half seconds after the first one saw it."""
    both = begun(tmp_path / "shops.sqlite3", "b" if starts == "a starts while it is stocked" else "ab")
    both.start("a")
    if starts == "a stops looking":  # and its visit ends after the opening: that it was being stocked is old news then
        both.see("b", (60,), 2)
        both.shut("a")
    both.see("b", (60,), pictures)
    both.see("ab", (50,))
    both.see("ab", (40,))
    both.end()
    assert both.sold() == 20


@pytest.mark.parametrize("late", [3, 60])
def test_what_sold_before_the_other_saw_the_opening_counts_once(tmp_path, late):
    """And what only the later one sees after it counts too."""
    both = begun(tmp_path / "shops.sqlite3")
    both.see("b", (60,), 4)
    both.see("b", (50,), 30)
    both.shut("b")
    both.see("a", (50,), late)
    both.see("a", (35,))
    both.shut("a")
    assert both.sold() == 25
    both.now += 700
    both.see("ab", (35,))
    both.end()
    assert both.sold() == 25


@pytest.mark.parametrize("sees", ["a", "b", "ab"])
@pytest.mark.parametrize("wait", [4, 30, 700])
def test_a_second_opening_is_one_of_its_own(tmp_path, sees, wait):
    """The shop closes, and one of the two sees it being stocked again: what it holds then is no sale, and what sells in it counts."""
    both = begun(tmp_path / "shops.sqlite3")
    both.see("b", (60,), 4)
    both.see("b", (50,))
    both.shut("b")
    both.now += wait
    both.see(sees, (40,), 3, button=STOCKING)
    both.shut(sees)
    both.see("a", (40,), 14)
    both.see("a" if sees == "a" else "ab", (25,))  # b alone would take a new shop that it did not see being stocked for the old one
    both.end()
    assert both.sold() == 10 + 15


@pytest.mark.parametrize("opened", [False, True], ids=["not seen opening", "after the opening"])
def test_a_record_just_begun_is_not_taken_for_an_empty_shop(tmp_path, opened):
    """The other's record has no rows yet when a start marks it as finished: the sale is told from the record before it."""
    both = begun(tmp_path / "shops.sqlite3", "ab" if opened else "")
    if opened:
        both.see("ab", (60,), 5)
        both.quit("a")
        both.quit("b")
    both.start("b")
    both.start("a")
    both.see("ab", (47,), 2)
    both.quit("a")
    both.start("a")
    both.see("a", (37,), 3)
    both.end()
    assert both.sold() == (60 - 37 if opened else 10)


@pytest.mark.parametrize("ends", ["ab", "ba"])
@pytest.mark.parametrize("glimpse", [0, 1])
def test_a_fall_that_the_other_alone_saw_counts_once_where_the_place_is_not_certain_here(tmp_path, ends, glimpse):
    """The spec of 2026-12-22-market-analyzer-compare-two-visits-of-a-shop-slot-by-slot-so-that-a-partly-sold-stack-counts-also-when-not, criterion 14: "a" sees the new count in
    one picture or in none, and "b" surely. Neither this visit nor the next finds the sale again."""
    both = begun(tmp_path / "shops.sqlite3")
    both.see("ab", (60,), 5)
    both.shut("ab")
    both.now += 700
    both.see("ab", (60,), 5)
    both.see("a", (45,), glimpse)
    both.see("b", (45,), 5)
    both.shut(ends)
    both.now += 700
    both.see("ab", (45,), 5)
    both.shut(ends)
    both.now += 700
    both.see("ab", (40,), 5)
    both.end()
    assert both.sold() == 20


@pytest.mark.parametrize("killed", [False, True])
def test_a_part_that_begins_after_the_other_one_closed_finds_no_sale_of_it_again(tmp_path, killed):
    """The part has the other page's counts from the parts before it, which are older than those of the record that closed before it began."""
    page = lambda opal, garnet: ([row("Garnet", 900, garnet), *EIGHT[:5]], [row("Opal", 800, opal)])
    both = Both.__new__(Both)
    both.path, both.bar, both.only, both.now, both.running, both.first, both.last = tmp_path / "shops.sqlite3", END, "ab", START, {}, 0, 0

    def see(who, rows, bar, times=5, button=OPEN):
        for _ in range(times):
            for name in who:
                both.running[name].now = both.now
                look(both.running[name], rows, button, 1, bar=bar)
                both.now += 0.1
            both.now += 0.3

    for name in "ab":
        both.start(name)
    first, last = page(100, 9)
    see("ab", first, TOP, button=STOCKING)
    see("ab", first, TOP)
    see("ab", last, END)
    see("a", first, TOP)
    see("b", page(75, 9)[1], END)
    both.quit("b", killed)
    both.now += 5
    see("a", page(75, 8)[0], TOP)
    see("a", page(75, 7)[0], TOP)
    see("a", page(75, 7)[1], END)
    both.shut("a")
    both.quit("a")
    assert both.sold() == 25


def test_throwing_stars_that_the_other_saw_sold_before_a_late_look_count_once(tmp_path):
    """The late one takes over what the other knows, and hands these stacks on as sold. The first page of a longer shop."""
    both = begun(tmp_path / "shops.sqlite3")
    stars = lambda *sold: [{**row("Steely Throwing-Knives", 700, 0 if k in sold else 1, 800, sold=k in sold), "id": 2070005} for k in range(6)]

    def see(who, *sold, times=5):
        for _ in range(times):
            for name in who:
                both.running[name].now = both.now
                look(both.running[name], stars(*sold), OPEN, 1, bar=TOP)
                both.now += 0.1
            both.now += 0.3

    for name in "ab":
        for _ in range(3):
            both.running[name].now = both.now
            look(both.running[name], stars(), STOCKING, 1, bar=TOP)
    both.now += 1
    see("a")
    see("a", 0, 1, times=25)
    both.now += 10
    see("ab", 0, 1, times=25)
    see("ab", 0, 1, 2, times=25)
    both.end()
    db = sqlite3.connect(both.path)
    counted = db.execute("select sum(items) from sales").fetchone()
    db.close()
    assert counted == (3,)


def test_a_stack_sold_out_before_a_late_look_at_another_page_counts_once(tmp_path):
    """The late one takes over what the other knows, and has the stack only as it stood while the shop was stocked."""
    both = begun(tmp_path / "shops.sqlite3")

    def see(name, rows, bar, times, button=OPEN):
        for _ in range(times):
            both.running[name].now = both.now
            look(both.running[name], rows, button, 1, bar=bar)
            both.now += 0.25

    first, sold = ([row("Opal", 900, count, 10, sold=not count), *EIGHT[:5]] for count in (5, 0))
    for name in "ab":
        see(name, first, TOP, 3, STOCKING)
    see("b", first, TOP, 5)
    see("b", sold, TOP, 25)
    both.now += 6
    see("a", [GARNET], END, 25)
    see("b", sold, TOP, 25)
    both.end()
    assert both.sold() == 50


class Locked(Both):
    """Two LeafPeeks of which each can start and look while a third program holds the database locked. No try waits for the lock."""

    def __init__(self, path):
        Store(path).close()
        self.path, self.bar, self.only, self.now, self.running, self.first, self.last, self.lock = path, END, "ab", START, {}, 60, 60, None

    def start(self, name):
        if name not in self.running:
            self.running[name] = Game(Store.opened(self.path, 0)[0], now=self.now)

    def see(self, who, count, times=25, button=OPEN):
        with suppress(sqlite3.OperationalError) if self.lock else suppress():
            super().see(who, (count,), times, button=button)

    def locked(self, begin):
        self.lock = sqlite3.connect(self.path, isolation_level=None, timeout=0)
        self.lock.execute(begin)
        self.lock.execute("select * from sqlite_master").fetchall()

    def free(self):
        self.lock.close()
        self.lock = None
        self.now += storing.WRITE_EVERY  # until the next try


SEES_BOTH = [("see", "ab", 60, 3, STOCKING)]
LOCKED = {
    "the opening": [("start", "a"), ("start", "b"), *SEES_BOTH, ("locked",), ("see", "ab", 60), ("see", "ab", 50), ("free",), ("see", "ab", 40)],
    "from the start of both": [("locked",), ("start", "a"), ("start", "b"), *SEES_BOTH, ("see", "ab", 60), ("see", "ab", 50), ("free",), ("see", "ab", 40)],
    "the start of one while the shop is stocked": [("start", "b"), ("see", "b", 60, 3, STOCKING), ("locked",), ("start", "a"), ("see", "ab", 60), ("see", "ab", 50), ("free",),
                                                   ("see", "ab", 40)],
    "the start of one after the opening": [("start", "b"), ("see", "b", 60, 3, STOCKING), ("see", "b", 60), ("locked",), ("start", "a"), ("see", "ab", 50), ("free",),
                                           ("see", "ab", 40)],
    "an opening that one sees later": [("start", "a"), ("start", "b"), *SEES_BOTH, ("locked",), ("see", "b", 60, 14), ("see", "ab", 50), ("free",), ("see", "ab", 40)],
}


@pytest.mark.parametrize("begin", ["begin", "begin immediate", "begin exclusive"])
@pytest.mark.parametrize("during", LOCKED)
def test_two_leafpeeks_and_a_lock(tmp_path, monkeypatch, during, begin):
    """What the two saw during the lock is written after it, and counts once."""
    monkeypatch.setattr(storing, "SHORT_WAIT", 0)
    monkeypatch.setattr(storing, "USUAL_WAIT", 0)
    both = Locked(tmp_path / "shops.sqlite3")
    for what, *how in LOCKED[during]:
        getattr(both, what)(*(how or ([begin] if what == "locked" else [])))
    both.end()
    assert both.sold() == 20


PROGRAM = """
    import sys
    sys.path.insert(0, sys.argv[2])
    from test_market_two_writers import END, GARNET, OPEN, START, STOCKING, Game, Store, close, look, row
    game = Game(Store(sys.argv[1]), now=START)
    print("ready", flush=True)
    for line in sys.stdin:
        what, count, pictures = line.split()
        if what == "close":
            close(game)
        else:
            look(game, [GARNET, row("Opal", 900, int(count))], STOCKING if what == "stock" else OPEN, int(pictures), bar=END)
        print("done", flush=True)
    game.analyzer.close()
"""


def test_two_programs_that_write_at_once(tmp_path):
    """Two real processes, each told to look at the same moment, so that they write to the file side by side."""
    path = tmp_path / "shops.sqlite3"
    Store(path).close()
    program = [sys.executable, "-c", textwrap.dedent(PROGRAM), str(path), str(Path(__file__).parent)]
    both = [subprocess.Popen(program, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8") for _ in range(2)]

    def told(answer, line=None):
        for one in both if line else ():
            one.stdin.write(line + "\n")
            one.stdin.flush()
        assert [one.stdout.readline().strip() for one in both] == [answer] * 2

    try:
        told("ready")
        told("done", "stock 60 3")
        for count in range(60, 20, -2):  # 25 pictures are enough for another write
            told("done", f"open {count} 25")
            if count % 10 == 0:
                told("done", "close 0 0")
        for one in both:
            one.stdin.close()
        assert [one.wait(30) for one in both] == [0, 0]
    finally:
        for one in both:
            one.kill()
            one.wait(10)
            one.stdout.close()
    db = sqlite3.connect(path)
    found = db.execute("select (select sum(items) from sales where name = 'Opal'), (select count(*) from visits), (select count(*) from counted)").fetchone()
    db.close()
    assert found[0] == 60 - 22 and found[1] == found[2] >= 2
