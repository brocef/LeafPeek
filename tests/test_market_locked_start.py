"""The Market Analyzer when another program holds its database locked at the start: it waits that out as it does a lock that begins later, and keeps what it
saw meanwhile. The lock is a second connection's. Work item
2026-12-23-market-analyzer-records-again-once-a-database-that-was-locked-at-its-start-is-free ("criterion" is its spec's). Every shop is made up."""

from __future__ import annotations

import sqlite3

import pytest

from leafpeek.plugin import Row as PanelRow
from leafpeek.plugins.market_analyzer import store as storing
from leafpeek.plugins.market_analyzer.main import RED
from leafpeek.plugins.market_analyzer.store import Store
from leafpeek.plugins.market_analyzer.visits import GONE, JOIN, WRITE_EVERY
from test_market_analyzer import DAY, Game, damaged, row, shop
from test_market_checks import ME
from test_market_own_opening import OPEN, STOCKING, close, look, opal, sold

LOCKS = ["begin", "begin immediate", "begin exclusive"]  # one that only reads refuses a write's end


@pytest.fixture(autouse=True)
def refused_at_once(monkeypatch):
    monkeypatch.setattr(storing, "SHORT_WAIT", 0)


@pytest.fixture
def path(tmp_path):
    """A database with one visit of Seller A, who had 10 Opal."""
    game = Game(Store(tmp_path / "scans.sqlite3"))
    game.visit([row("Opal", 800, 10)])
    game.analyzer.close()
    return tmp_path / "scans.sqlite3"


def held(path, begin="begin exclusive"):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute(begin)
    db.execute("select * from sqlite_master").fetchall()
    return db


def started(path, now=1_000_000.0 + DAY):
    """A game whose Market Analyzer starts now, with what it has to tell."""
    game = Game(store := Store.opened(path, 0)[0], now=now)
    assert store.until == ""
    return game


def red(drawn):
    return " / ".join(r.parts[0] for r in drawn if isinstance(r, PanelRow) and r.colour == RED)


def said(drawn):
    return next(r.parts[0] for r in drawn if isinstance(r, PanelRow))


@pytest.mark.parametrize("begin", LOCKS)
def test_what_is_seen_during_a_lock_at_the_start_is_written_once_it_is_free(path, begin, capsys):
    """Criteria 1, 2 and 4."""
    lock = held(path, begin)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"))
    drawn = game.show(shop([row("Opal", 800, 7)], "Seller A"), JOIN)
    assert "The records cannot be read at the moment (database is locked)" in red(drawn) and "1 shop visit not saved yet" in red(drawn)
    game.show(shop([row("Garnet", 700, 5)], "Seller B"), GONE + 1)
    game.show(None)
    assert said(drawn) == "Market Analyzer"  # not "Until it stops", which would say that all is lost
    lock.close()
    game.show(None, WRITE_EVERY)
    drawn = game.show(None)
    assert (said(drawn), red(drawn)) == ("3 shop visits, 3 listings kept", "")
    assert "the records can be read again" in capsys.readouterr().out
    game.analyzer.close()
    again = Store(path)
    assert [one["items"] for one in again.sales("Opal")] == [3]  # against the visit from before the start
    assert again._db.execute("select seller, finished from visits order by id").fetchall() == [("Seller A", 1), ("Seller A", 1), ("Seller B", 1)]
    again.close()


def test_the_file_is_tried_every_ten_seconds_and_not_at_each_question(path, monkeypatch):
    """Criterion 3."""
    lock, tries, opened = held(path), [], Store._open_awaited
    monkeypatch.setattr(Store, "_open_awaited", lambda self: (tries.append(self.clock()), opened(self)))
    game = started(path)
    first = game.now
    for _ in range(50):
        game.show(shop([row("Opal", 800, 7)], "Seller A"))
    assert tries == [first, first + WRITE_EVERY, first + 2 * WRITE_EVERY]
    lock.close()
    game.show(None, WRITE_EVERY)
    game.show(None)
    game.show(None, WRITE_EVERY)
    assert len(tries) == 4 and game.store.unread is None


def test_a_lock_that_ends_as_the_plugin_does_loses_nothing(path):
    """Criterion 5."""
    lock = held(path)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"))
    lock.close()
    game.analyzer.close()
    store = Store(path)
    assert store.counts() == (2, 2)
    store.close()


def test_a_lock_that_outlasts_the_plugin_is_told_in_the_log(path, capsys):
    """Criterion 5: and the file is left as it was."""
    before, lock = path.read_bytes(), held(path)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"))
    with pytest.raises(sqlite3.OperationalError):
        game.analyzer.close()
    lock.close()
    assert "1 shop visit could not be kept" in capsys.readouterr().out and path.read_bytes() == before


def test_with_nothing_to_write_the_plugin_ends_without_the_file(path):
    lock = held(path)
    started(path).analyzer.close()
    lock.close()


def test_a_database_without_the_newest_table_gets_it_after_the_lock(path):
    db = sqlite3.connect(path)
    db.execute("drop table counted")
    db.commit()
    db.close()
    lock = held(path, "begin immediate")  # it can be read all the while, but not changed
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"))
    lock.close()
    game.show(None, WRITE_EVERY)
    game.show(None)
    assert game.store.counts() == (2, 2) and game.store._db.execute("select count(*) from counted").fetchone() == (0,)
    game.analyzer.close()


def test_a_file_that_is_found_damaged_after_the_lock_is_set_aside(path, capsys):
    """Criterion 6: as at a start, and what was seen is kept in the new one."""
    lock = held(path)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"), WRITE_EVERY)
    lock.close()
    path.unlink()
    damaged(path, "not a database")
    drawn = [game.show(None, GONE) for _ in range(3)][-1]
    assert "scans-damaged.sqlite3" in red(drawn) and "scans-damaged.sqlite3" in capsys.readouterr().out
    assert game.store.counts() == (1, 1) and (path.parent / "scans-damaged.sqlite3").exists()
    game.analyzer.close()


def test_a_file_that_cannot_be_opened_after_the_lock_is_kept_in_memory(path):
    """Criterion 6."""
    lock = held(path)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"), WRITE_EVERY)
    lock.close()
    path.unlink()
    path.mkdir()
    drawn = [game.show(None, GONE) for _ in range(3)][-1]
    assert "could not be opened" in red(drawn) and said(drawn) == "Until it stops: 1 visit, 1 listing"
    assert game.analyzer._under.until == game.store.until != ""
    game.analyzer.close()


def test_a_lock_is_waited_for_as_after_any_refusal_and_as_usual_once_a_write_is_taken(path, monkeypatch):
    monkeypatch.setattr(storing, "SHORT_WAIT", 20)
    lock = held(path)
    game = started(path)
    game.show(shop([row("Opal", 800, 7)], "Seller A"), WRITE_EVERY)
    lock.close()

    def wait():
        return game.store._db.execute("pragma busy_timeout").fetchone()[0]

    assert game.store.ready() is None and wait() == 20
    game.show(None)
    assert wait() == storing.USUAL_WAIT == 5000
    game.analyzer.close()


@pytest.mark.parametrize("first", ["seen open", "button covered", "nothing"])
def test_a_shop_stocked_before_the_start_makes_no_sale(tmp_path, first):
    """Criterion 7: that it was being stocked is in the file, which nobody could read as its shop was seen."""
    path = tmp_path / "scans.sqlite3"
    game = Game(Store(path))
    look(game, [opal(100)], OPEN)
    close(game, DAY)
    look(game, [opal(60)], STOCKING)
    game.store.close()  # killed
    lock = held(path)
    game = started(path, game.now + 60)
    if first != "nothing":
        look(game, [opal(60)], OPEN if first == "seen open" else None, 4)
    lock.close()
    game.show(None, 0.5, player=ME)
    game.now += WRITE_EVERY
    look(game, [opal(60)], OPEN, 6)
    assert sold(game) == []
    assert game.store._db.execute("select * from stocked").fetchall() == []
    look(game, [opal(50)], OPEN, 6)
    close(game, JOIN + 1)
    look(game, [opal(45)], OPEN, 6)
    close(game)
    assert sum(items for _, items in sold(game)) == 15
    game.analyzer.close()


def test_the_own_shop_is_recorded_as_without_a_lock(tmp_path):
    """Criterion 1, with an opening seen during the lock, and the parts after it."""
    found = []
    for locked in (False, True):
        path = tmp_path / f"{locked}.sqlite3"
        Store(path).close()
        lock = held(path) if locked else None
        game = started(path)
        look(game, [opal(60)], STOCKING)
        for count in (60, 50, 45):
            look(game, [opal(count)], OPEN, 5)
        if lock:
            lock.close()
        close(game, WRITE_EVERY)
        game.show(None)
        found.append([game.store._db.execute(f"select * from {table}").fetchall() for table in ("visits", "listings", "sales", "slots", "stocked", "counted")])
        game.analyzer.close()
    assert found[0] == found[1] and sum(one[5] for one in found[0][2]) == 15
