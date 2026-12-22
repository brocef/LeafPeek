"""The Market Analyzer when its database cannot take a write: no shop's rows are mixed with another's or lost. The database is a real file,
locked by a second connection or full by SQLite's own limit. Every shop is made up. Work item:
2026-12-21-market-analyzer-after-a-failed-write-two-shops-can-be-stored-under-one-visit-number."""

from __future__ import annotations

import sqlite3
from collections import Counter

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer.main import RED
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, WRITE_EVERY, Row, Visit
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


def try_to_show(game, value, seconds=0.5, error=sqlite3.OperationalError):
    """A picture whose drawing fails. The clock goes on all the same, or the next picture would be taken for this one."""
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


def test_sales_already_recorded_are_not_counted_again_after_a_visit_s_end_was_refused(store):
    game = Game(store)
    game.visit([row("Opal", 800, 10)], wait=JOIN + 1)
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
