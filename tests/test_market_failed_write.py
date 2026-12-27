"""The Market Analyzer when its database cannot take a write: no shop's rows are mixed with another's or lost. The database is a real file,
locked by a second connection or full by SQLite's own limit. Every shop is made up. Work item:
2026-12-21-market-analyzer-after-a-failed-write-two-shops-can-be-stored-under-one-visit-number."""

from __future__ import annotations

import re
import sqlite3
from collections import Counter
from dataclasses import replace

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import store as storing
from leafpeek.plugins.market_analyzer.main import RED
from leafpeek.plugins.market_analyzer.names import Names
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, WRITE_EVERY, Row, Visit
from on_overlay import on_display
from test_market_analyzer import Game, row, shop


@pytest.fixture
def store(tmp_path):
    """On a file, and refused at once when another connection holds it, rather than after SQLite's 5 seconds."""
    store = Store(tmp_path / "scans.sqlite3")
    store._db.execute("pragma busy_timeout = 0")
    store.write(visit("Seller Z"), True, [], {})
    yield store
    store.close()


class Locked:
    """The store's file held by a second connection. One that reads lets a write begin and refuses its commit; one that writes
    refuses its beginning."""

    def __init__(self, store, begin="begin"):
        self.db = sqlite3.connect(store._db.execute("pragma database_list").fetchone()[2], isolation_level=None)
        self.db.execute(begin)
        self.db.execute("select * from visits").fetchall()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()


class Full:
    """The store's database may not grow, so a write fails once its rows need another page."""

    def __init__(self, store):
        self.db = store._db

    def __enter__(self):
        self.db.execute(f"pragma max_page_count = {self.db.execute('pragma page_count').fetchone()[0]}")

    def __exit__(self, *_):
        self.db.execute("pragma max_page_count = 1000000")


def visit(seller, items=1, when=1000.0):
    return Visit(seller, "Made-up wares", None, None, None, when, when,
                 rows=Counter({Row(f"{seller} item {i:03}", None, "Etc", 100, 1, 1, False): 1 for i in range(items)}))


def refused(store, *given):
    with pytest.raises(sqlite3.OperationalError):
        store.write(*given)


def kept(store):
    """What the file holds: each seller with the sellers whose rows stand under its visit, and how many rows without a visit."""
    found = {}
    for seller, name in store._db.execute("select v.seller, l.name from visits v left join listings l on l.visit = v.id"):
        found.setdefault(seller, set()).add(name.split(" item ")[0])
    return found, store._db.execute("select count(*) from listings where visit not in (select id from visits)").fetchone()[0]


EACH_ITS_OWN = ({"Seller Z": {"Seller Z"}, "Seller A": {"Seller A"}, "Seller B": {"Seller B"}}, 0)


@pytest.mark.parametrize("trouble", [Locked, Full])
@pytest.mark.parametrize("order", ["the other shop first", "the same shop first"])
def test_a_new_visit_whose_write_failed_shares_no_number_with_the_next_shop(store, trouble, order):
    first, other = visit("Seller A", 200), visit("Seller B")
    with trouble(store):
        refused(store, first, True, [], {})
    assert first.number is None and store.changes == 1
    for one in (other, first) if order == "the other shop first" else (first, other):
        store.write(one, True, [], {})
    assert kept(store) == EACH_ITS_OWN and first.number != other.number


@pytest.mark.parametrize("trouble", [Locked, Full])
def test_a_visit_that_had_a_number_keeps_it_and_its_rows_through_a_failed_write(store, trouble):
    first, other = visit("Seller A"), visit("Seller B")
    store.write(first, False, [], {})
    number, first.rows = first.number, visit("Seller A", 200).rows
    with trouble(store):
        refused(store, first, True, [], {})
    assert first.number == number
    assert store._db.execute("select count(*) from listings where visit = ?", (number,)).fetchone() == (1,)
    store.write(other, True, [], {})
    store.write(first, True, [], {})
    assert first.number == number and kept(store) == EACH_ITS_OWN


def ended(store):
    return store._db.execute("select seller, finished from visits where seller != 'Seller Z' order by id").fetchall()


def try_to_show(game, value, seconds=0.5, error=None):
    """A picture at which a visit is not stored: the database refuses it, which costs no drawing and stands on the panel, or `error`, the visit's own,
    stops this drawing. The clock goes on all the same, or the next picture would be taken for this one."""
    if error is None:
        assert "not saved yet (database is locked)" in red(game.show(value, seconds))[-1]
        return
    with pytest.raises(error):
        game.show(value)
    game.now += seconds


def red(drawn):
    return [r.parts[0] for r in drawn if isinstance(r, PanelRow) and r.colour == RED]


@pytest.mark.parametrize("begin", ["begin", "begin immediate"])
def test_a_shop_that_closed_while_the_database_was_locked_is_kept_once_it_is_free(store, begin):
    game = Game(store)
    with Locked(store, begin):
        try_to_show(game, shop([row("Opal", 800, 5)], "Seller A"))
        game.now += GONE + 1
        game.show(None)
        assert ended(store) == []
    game.now += WRITE_EVERY
    game.show(None)
    assert ended(store) == [("Seller A", 1)] and [r["name"] for r in store.listings("Opal")] == ["Opal"]


def test_another_shop_opened_at_once_is_kept_too_and_after_the_first(store):
    game = Game(store)
    game.show(shop([row("Opal", 800, 5)], "Seller A"))
    with Locked(store):
        try_to_show(game, shop([row("Garnet", 700, 5)], "Seller B"))
    game.show(None, WRITE_EVERY)
    game.show(None)
    assert ended(store) == [("Seller A", 1), ("Seller B", 1)]


@pytest.mark.parametrize("begin", ["begin", "begin immediate", "begin exclusive"])
def test_a_shop_s_visits_get_their_numbers_in_order_though_their_writes_were_refused(store, begin):
    """What is compared with an earlier visit goes by the numbers (`Store.previous`, `Store.earlier`, `Store.sold`), since a date can be wrong."""
    game = Game(store)
    with Locked(store, begin):
        for count in (10, 8, 7):
            game.show(shop([row("Opal", 800, count)], "Seller A"))
            game.show(shop([row("Opal", 800, count)], "Seller A"), GONE + 1)
            game.show(shop([row("Garnet", 700, 5)], "Seller B"), GONE + 1)
            game.show(None, JOIN + 1)
    game.now += WRITE_EVERY
    game.show(None)
    game.show(None)
    kept = store._db.execute("select started from visits where seller = 'Seller A' order by id").fetchall()
    assert len(kept) == 3 and kept == sorted(kept) and [one["items"] for one in store.sales("Opal")] == [2, 1]


def test_sales_already_recorded_are_not_counted_again_after_a_visit_s_end_was_refused(store):
    game = Game(store)
    game.visit([row("Opal", 800, 10)], wait=JOIN + 1)
    game.show(shop([row("Opal", 800, 6)]), WRITE_EVERY)
    game.show(shop([row("Opal", 800, 6)]))
    game.show(shop([row("Opal", 800, 6)]), GONE + 1)  # 4 sold, written while the shop is open
    with Locked(store):
        try_to_show(game, None, JOIN + 1)
    game.visit([row("Opal", 800, 5)])
    assert [s["items"] for s in store.sales("Opal")] == [4, 1]


def test_after_a_refusal_nothing_is_tried_for_ten_seconds_and_the_panel_says_what_waits(store, monkeypatch):
    game, tried, write = Game(store), [], store.write
    monkeypatch.setattr(store, "write", lambda *given: (tried.append(game.now), write(*given)))
    began = game.now
    with Locked(store):
        try_to_show(game, shop([row("Opal", 800, 5)], "Seller A"), 1)
        said = red(game.show(shop([row("Garnet", 700, 5)], "Seller B"), WRITE_EVERY - 1.5))
        assert len(said) == 1 and "2 shop visits" in said[0] and "database is locked" in said[0]
        assert red(game.show(shop([row("Garnet", 700, 5)], "Seller B"), 0.5)) and tried == [began]
    assert red(game.show(shop([row("Garnet", 700, 5)], "Seller B"))) == [] and tried[1:] == [began + WRITE_EVERY] * 2


def test_what_waits_is_written_when_the_plugin_ends(store, tmp_path):
    game = Game(store)
    with Locked(store):
        try_to_show(game, shop([row("Opal", 800, 5)], "Seller A"))
        game.show(shop([row("Garnet", 700, 5)], "Seller B"))
    game.analyzer.close()
    again = Store(tmp_path / "scans.sqlite3")
    assert ended(again) == [("Seller A", 1), ("Seller B", 1)]
    again.close()


def test_a_database_still_locked_when_the_plugin_ends_is_closed_and_the_log_says_what_is_lost(store, capsys):
    game = Game(store)
    with Locked(store):
        try_to_show(game, shop([row("Opal", 800, 5)], "Seller A"))
        with pytest.raises(sqlite3.OperationalError):
            game.analyzer.close()
    assert "1 shop visit could not be kept" in capsys.readouterr().out
    with pytest.raises(sqlite3.ProgrammingError):  # its file is closed
        store.counts()


def test_a_visit_that_can_never_be_stored_holds_up_no_other(store):
    game = Game(store)
    try_to_show(game, shop([row("Opal", 2 ** 70)], "Seller A"), error=OverflowError)
    try_to_show(game, shop([row("Garnet", 700, 5)], "Seller B"), error=OverflowError)  # the first one's end, handed over with this shop
    game.show(None, GONE + 1)
    game.show(None)
    assert ended(store) == [("Seller B", 1)]


def test_a_visit_that_can_never_be_stored_loses_no_other_when_the_plugin_ends(store, tmp_path, capsys):
    game = Game(store)
    with Locked(store, "begin immediate"):  # refused before its rows are looked at
        try_to_show(game, shop([row("Opal", 2 ** 70)], "Seller A"))
        game.show(shop([row("Garnet", 700, 5)], "Seller B"))
        game.show(shop([row("Topaz", 600, 5)], "Seller C"))
    with pytest.raises(OverflowError):
        game.analyzer.close()
    assert "1 shop visit could not be kept" in capsys.readouterr().out
    again = Store(tmp_path / "scans.sqlite3")
    assert ended(again) == [("Seller B", 1), ("Seller C", 1)]
    again.close()


def test_the_log_counts_what_could_never_be_stored_with_what_the_database_still_refuses(store, capsys):
    game = Game(store)
    with Locked(store, "begin immediate"):
        try_to_show(game, shop([row("Opal", 2 ** 70)], "Seller A"))
        game.show(shop([row("Garnet", 700, 5)], "Seller B"))
    with Locked(store), pytest.raises(sqlite3.OperationalError):  # one that reads: the first visit's rows are looked at, the second's commit is refused
        game.analyzer.close()
    assert "2 shop visits could not be kept" in capsys.readouterr().out


def test_an_error_of_a_visit_s_own_is_shown_though_the_database_refuses_the_next_one(store):
    game = Game(store)
    with Locked(store, "begin immediate"):
        try_to_show(game, shop([row("Opal", 2 ** 70)], "Seller A"))
        game.show(shop([row("Garnet", 700, 5)], "Seller B"), WRITE_EVERY)
    with Locked(store), pytest.raises(sqlite3.OperationalError) as told:
        game.show(shop([row("Garnet", 700, 5)], "Seller B"))
    assert isinstance(told.value.__cause__, OverflowError)


@pytest.mark.parametrize("sent_again", [False, True], ids=["no new picture", "a browser sends the last picture again"])
def test_what_waits_is_tried_again_while_the_picture_stands_still(store, sent_again):
    game = Game(store)
    first = replace(game.state(shop([row("Opal", 800, 5)], "Seller A")), new_picture_time=game.now)

    def draw(seconds):
        game.now += seconds
        read = {name: replace(value, read_at=game.now) for name, value in first.values.items()} if sent_again else first.values
        return red(on_display(game.analyzer.rows(replace(first, time=game.now, values=read), {})))

    with Locked(store):
        for seconds in (0, WRITE_EVERY):
            assert "1 shop visit " in draw(seconds)[0]
        assert "1 shop visit " in draw(1)[0]
    assert "1 shop visit " in draw(WRITE_EVERY - 1.5)[0] and ended(store) == []
    assert draw(0.5) == [] and ended(store) == [("Seller A", 0)]


def test_a_lock_is_waited_for_shortly_after_a_refusal_and_as_usual_once_a_write_is_taken(store, monkeypatch):
    game, waits, write = Game(store), [], store.write

    def wait():
        return store._db.execute("pragma busy_timeout").fetchone()[0]

    monkeypatch.setattr(storing, "SHORT_WAIT", 10)
    monkeypatch.setattr(store, "write", lambda *given: (waits.append(wait()), write(*given)))
    store._db.execute("pragma busy_timeout = 60")
    with Locked(store):
        try_to_show(game, shop([row("Opal", 800, 5)], "Seller A"), WRITE_EVERY)
        try_to_show(game, None, WRITE_EVERY)
        try_to_show(game, None, WRITE_EVERY)
    game.show(None)
    assert waits == [60, 10, 10, 10] and wait() == 60
    with Locked(store):  # and the same the next time
        try_to_show(game, shop([row("Garnet", 700, 5)], "Seller B"), WRITE_EVERY)
        try_to_show(game, None)
    assert waits[4:] == [60, 10]


def test_the_wait_for_a_lock_is_python_s_own_until_a_refusal_and_then_one_second(tmp_path):
    store = Store(tmp_path / "scans.sqlite3")
    waits = []
    for change in (lambda: None, store.hurry, store.hurry, store.unhurry, store.unhurry):
        change()
        waits += store._db.execute("pragma busy_timeout").fetchone()
    store.close()
    assert waits == [5000, 1000, 1000, 5000, 5000]


def records(store):
    """Everything but the visits' numbers, which depend on the order of the writes."""
    return [store._db.execute(f"select {what} from {table} x join visits v on v.id = x.visit order by v.started, x.name").fetchall()
            for table, what in (("listings", "v.seller, v.started, v.seen, v.finished, v.own, x.name, x.price, x.count, x.sold, x.rows, x.was"),
                                ("sales", "v.seller, v.started, x.name, x.each, x.items, x.time"))]


def with_and_without_a_lock(tmp_path, pictures, player=None):
    """The records of the same pictures, the database free or locked meanwhile, and the red rows shown while it was locked."""
    found, said = [], []
    for locked in (False, True):
        store = Store(tmp_path / f"{locked}.sqlite3")
        store._db.execute("pragma busy_timeout = 0")
        game = Game(store)
        lock = Locked(store) if locked else None
        for value in pictures:
            drawn = red(game.show(value, 1, player=player))
            said += drawn if locked else []
        if locked:
            lock.db.close()
        game.show(None, GONE + WRITE_EVERY, player=player)
        game.show(None, player=player)
        assert red(game.show(None, player=player)) == []
        found.append(records(store))
        store.close()
    return *found, said


def test_a_visit_rejoined_while_it_waits_is_one_visit(tmp_path):
    first, again = shop([row("Opal", 800, 5)], "Seller A"), shop([row("Garnet", 700, 5)], "Seller A")
    other = shop([row("Topaz", 600, 5)], "Seller B")
    free, locked, said = with_and_without_a_lock(tmp_path, [first, None, None, None, other, again])
    assert locked == free and [r[5] for r in locked[0]] == ["Garnet", "Opal", "Topaz"]
    assert "1 shop visit " in said[0] and "2 shop visits " in said[-1]  # the visit seen again is not counted twice


def test_the_parts_of_the_own_shop_are_kept_in_order_with_their_sales(tmp_path):
    pictures = [shop([row("Opal", 800, count)], "Hero A", top=True, bottom=True) for count in (10, 10, 6, 6, 3, 3)]
    free, locked, said = with_and_without_a_lock(tmp_path, pictures, player="Hero A")
    assert locked == free and [sale[4] for sale in locked[1]] == [4, 3]
    assert "3 shop visits " in said[-1]


def test_a_visit_that_is_stored_is_not_called_lost_when_the_sums_in_memory_fail(store, monkeypatch, capsys):
    """They are only a copy of what the file holds, so they are read from it again."""
    game = Game(store)
    assert store.counts() == (1, 1)

    def failing(*_):
        raise ValueError("Seller A")

    monkeypatch.setattr(Names, "write", failing)
    game.show(shop([row("Opal", 800, 5)], "Seller A"))
    game.show(shop([row("Opal", 800, 5)], "Seller A"))
    said, line = capsys.readouterr().out, failing.__code__.co_firstlineno + 1
    # Where it was, and nothing of what the error says, which can be another player's words
    assert re.search(rf"are read again: ValueError at store\.py:\d+, test_market_failed_write\.py:{line}\n", said) and "Seller A" not in said
    monkeypatch.undo()
    assert store.counts() == (2, 2)
    game.analyzer.close()
    assert "could not be kept" not in capsys.readouterr().out


def test_a_write_that_the_database_refuses_leaves_the_sums_in_memory(store, monkeypatch):
    assert store.counts() == (1, 1)
    every = store._every
    with Locked(store):
        refused(store, visit("Seller A"), True, [], {})
    assert store._every is every and store.counts() == (1, 1)
    store.write(visit("Seller A"), True, [], {})
    assert store._every is every and store.counts() == (2, 2)
