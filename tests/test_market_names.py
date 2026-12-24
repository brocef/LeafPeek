"""The Market Analyzer's records are not all read again for one new visit: what the store keeps in memory, and the queries that read only the last days."""

from __future__ import annotations

import random
import sqlite3
from collections import Counter

import pytest

from leafpeek.plugins.market_analyzer import names
from leafpeek.plugins.market_analyzer.main import Analyzer
from leafpeek.plugins.market_analyzer.names import Name
from leafpeek.plugins.market_analyzer.store import WRITE_EVERY, Store
from leafpeek.plugins.market_analyzer.visits import Row, Visit

DAY = 86_400.0
NOW = 1_790_000_000.0
NAMES = ["Opal", "Garnet", "Topaz", "Leaf", "Blue Moon", "opal", "Écu", "Ω ring", "Zircon"]
JOINED = """select l.name, l.item_id, l.category, l.price, l.per_bundle, l.count, l.sold, l.rows, l.was, v.id, v.seller, v.title, v.server, v.channel, v.map,
    v.seen, v.own from listings l join visits v on v.id = l.visit"""


def before(db, since):
    """What the store gives, by the queries it had while it read all visits each time."""
    ask = lambda query, *given: db.execute(query, given).fetchall()  # noqa: E731
    return {"items": ask("""select l.name, case when min(l.item_id) = max(l.item_id) then min(l.item_id) end, max(coalesce(l.category, '')), max(v.seen),
                                sum(case when v.seen >= ? then l.rows else 0 end) from listings l join visits v on v.id = l.visit
                                group by l.name order by 5 desc, 4 desc, 1""", since),
            "counts": (ask("select count(*) from visits")[0][0], ask("select coalesce(sum(rows), 0) from listings")[0][0]),
            "records": ask("select count(*) from listings")[0][0],
            "last": ask("select max(seen) from visits")[0][0],
            "all": ask(JOINED + " where v.seen >= ? order by v.seen desc, l.rowid", since),
            "newest": ask(JOINED + " where v.seen >= 0 order by v.seen desc, l.rowid limit 4 offset 3"),
            "one": [ask(JOINED + " where v.seen >= ? and l.name = ? order by v.seen desc, l.rowid", since, name) for name in NAMES],
            "identity": [(ask("select item_id, category from listings where name = ? order by rowid limit 1", name) or [(None, "")])[0] for name in NAMES],
            "had": [[bool(ask("select 1 from listings l join visits v on v.id = l.visit where l.name = ? and v.seller = ? limit 1", name, seller)) for name in NAMES]
                    for seller in ("Seller 0", "Seller 3")]}


def given(store, since):
    def rows(found):
        return [(r["name"], r["id"], r["category"], r["price"], r["per_bundle"], r["count"], int(r["sold"]), r["rows"], r["was"], r["visit"], r["seller"], r["title"],
                 r["server"], r["channel"], r["map"], r["time"], None if r["own"] is None else int(r["own"])) for r in found]

    return {"items": [tuple(one.values()) for one in store.items(since)], "counts": store.counts(), "records": store.listing_count(), "last": store.last_seen(),
            "all": rows(store.listings(since=since)), "newest": rows(store.listings(newest=4, offset=3)), "one": [rows(store.listings(name, since)) for name in NAMES],
            "identity": [store.identity(name) for name in NAMES], "had": [[store._had(seller, name) for name in NAMES] for seller in ("Seller 0", "Seller 3")]}


def a_row(chance):
    name = chance.choice(NAMES)
    return Row(name, chance.choice([None, 7, len(name), len(name)]), chance.choice(["", "Etc", "Equip"]), chance.randint(1, 5) * 100, chance.choice([1, 1, 10]), chance.randint(0, 3),
               chance.random() < 0.3)


def a_visit(chance, seen):
    seller = f"Seller {chance.randint(0, 5)}"
    visit = Visit(seller, "Shop", None, 1, "Free Market <1>", seen - 5, seen, player=chance.choice([None, seller, "Another"]))
    visit.rows = Counter(a_row(chance) for _ in range(chance.randint(0, 6)))
    return visit


@pytest.mark.parametrize("seed", range(12))
def test_what_the_store_gives_is_what_reading_all_visits_gives(seed, tmp_path, monkeypatch):
    monkeypatch.setattr(names, "APART", 3)  # so few that visits written again are often summed up already
    chance, path = random.Random(seed), tmp_path / "scans.sqlite3"
    store, other, now, being_written = Store(path), sqlite3.connect(path), NOW, []
    store.clock = lambda: now
    for _ in range(60):
        now += chance.choice([0.0, 0.0, 10.0, DAY, 3 * DAY, -2 * DAY])  # two visits of the same moment, and a clock set back, too
        what = chance.random()
        if what < 0.45 or not being_written:
            being_written.append(a_visit(chance, now))
        visit = chance.choice(being_written)
        if what < 0.7:
            visit.rows, visit.seen = Counter(a_row(chance) for _ in range(chance.randint(0, 6))), now
            finished = chance.random() < 0.5
            store.write(visit, finished, [], {})
            if finished and chance.random() < 0.7:  # the others go on, though they had ended: their shop is seen again within a minute
                being_written.remove(visit)
        elif what < 0.8:
            visit.rows[Row("Never stored", 1, "Etc", 5, 1, 1, False)] = object()  # the database takes no such number, so all of the visit is taken back
            with pytest.raises(sqlite3.Error):
                store.write(visit, True, [], {})
            del visit.rows[Row("Never stored", 1, "Etc", 5, 1, 1, False)]
        elif what < 0.9:
            with other:
                other.execute("insert into visits (seller, started, seen, finished) values ('Another program', ?, ?, 1)", (now, now))
                other.execute("insert into listings select max(id), 'Topaz', 3, 'Use', 5, 1, 1, 0, 2, null from visits")
        elif what < 0.93:
            store.close()
            store, being_written = Store(path), []
            store.clock = lambda: now
        for since in (now - 7 * DAY, 0.0):
            assert given(store, since) == before(other, since)
    store.close()
    reading = Store.read_only(path)
    assert given(reading, now - 7 * DAY) == before(other, now - 7 * DAY)
    reading.close()
    other.close()


def years(path, days=400):
    """A visit a day, and one more that is open."""
    store, chance = Store(path), random.Random(1)
    for day in range(days, 0, -1):
        store.write(a_visit(chance, NOW - day * DAY), True, [], {})
    store.clock = lambda: NOW
    return store


def test_after_a_write_no_visit_older_than_a_week_is_read(tmp_path, monkeypatch):
    store = years(tmp_path / "scans.sqlite3")
    asked, ask = [], store._ask
    monkeypatch.setattr(store, "_ask", lambda query, given=(): asked.append((query, given)) or ask(query, given))
    store.items(0.0)
    assert store.counts()[0] == 400 and len(store._every.newest) == names.APART
    (first,) = [given for given in asked if "not indexed" in given[0]]  # once, and as the records lie in the file
    assert "SCAN l" in [step for *_, step in store._db.execute("explain query plan " + first[0], first[1])]
    asked.clear()
    visit = a_visit(random.Random(2), NOW)
    for finished in (False, False, True, False, True):  # an ended visit goes on when its shop is seen again within a minute
        store.write(visit, finished, [], {})
        found = store.items(NOW - 7 * DAY), store.counts(), store.listing_count(), store.last_seen(), store.listings(newest=10), store.listings("Opal", NOW - 7 * DAY), store._had("Seller 1", "Opal")
        assert found[1][0] == 401 and len(store._every.newest) == names.APART
    plans = {query: [step for *_, step in store._db.execute("explain query plan " + query, given)] for query, given in asked if query.startswith("select l.") or "listings" in query or "seen" in query}
    assert plans and not {query: plan for query, plan in plans.items() if any(step.startswith("SCAN") and step != "SCAN CONSTANT ROW" for step in plan)}
    assert not any("listings_by_item (name=?)" in step for plan in plans.values() for step in plan)  # of one item only the visits since then
    store.close()


def test_the_database_finds_a_visit_s_listings_without_the_others(tmp_path):
    path = tmp_path / "scans.sqlite3"
    store = years(path, 3)
    for name in ("listings_by_item", "listings_by_visit", "visits_by_seen"):
        store._db.execute(f"drop index {name}")
    store._db.execute("create index listings_by_name on listings(name)")  # as an older LeafPeek has it
    before_it = given(store, 0.0)
    store.close()
    file = path.read_bytes()
    reading = Store.read_only(path)
    assert given(reading, 0.0) == before_it
    reading.close()
    assert path.read_bytes() == file  # opened for reading only, it gets nothing
    store = Store(path)
    indexes = {name for name, in store._db.execute("select name from sqlite_master where type = 'index' and sql is not null")}
    assert {"listings_by_item", "listings_by_visit", "visits_by_seen"} <= indexes and "listings_by_name" not in indexes
    assert "listings_by_visit" in store._db.execute("explain query plan delete from listings where visit = 1").fetchone()[-1]
    assert given(store, 0.0) == before_it
    store.close()


@pytest.mark.parametrize("room", [0, 1])
def test_a_database_with_no_room_for_the_indexes_is_used_without_them(tmp_path, room):
    """`room`: for how many new ones there is some. The old one goes only once its replacement is there, and then at once, so that the file never holds both for good."""
    path = tmp_path / "scans.sqlite3"
    store = years(path, 300)
    for name in ("listings_by_item", "listings_by_visit", "visits_by_seen"):
        store._db.execute(f"drop index {name}")
    store._db.execute("create index listings_by_name on listings(name)")
    store._db.execute("vacuum")
    found = given(store, 0.0)
    store.close()

    class Full(sqlite3.Connection):
        made = 0

        def execute(self, query, *given):
            self.made += query.startswith("create index")
            if query.startswith("create index") and self.made > room:
                super().execute(f"pragma max_page_count = {super().execute('pragma page_count').fetchone()[0]}")
            return super().execute(query, *given)

    connect = sqlite3.connect
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(sqlite3, "connect", lambda *given, **more: connect(*given, factory=Full, **more))
        store, notice = Store.opened(path)
    assert notice == "" and given(store, 0.0) == found
    of_names = {name for name, in store._db.execute("select name from sqlite_master where name in ('listings_by_name', 'listings_by_item')")}
    assert of_names == {"listings_by_item" if room else "listings_by_name"}
    store.close()


def test_nothing_that_is_read_needs_room_on_the_disk(tmp_path):
    """SQLite writes a large sort to a temporary file, and reading all visits is one: with no room for it, every read would be refused."""
    path = tmp_path / "scans.sqlite3"
    store = years(path, 3)
    reading = Store.read_only(path)
    assert [one._db.execute("pragma temp_store").fetchone() for one in (store, reading)] == [(2,), (2,)]  # 2: in memory
    reading.close()
    store.close()


def test_a_database_that_refuses_at_the_start_does_not_stop_the_plugin(tmp_path):
    analyzer, store = Analyzer(lambda: NOW), years(tmp_path / "scans.sqlite3", 3)
    store._db.execute("pragma busy_timeout = 0")
    other = sqlite3.connect(tmp_path / "scans.sqlite3", isolation_level=None)
    other.execute("begin exclusive")
    analyzer.open(store)
    assert "locked" in store.unread
    other.close()
    store.close()


def test_an_older_file_opened_for_reading_only_says_nothing_of_whose_shop_it_was(tmp_path):
    path = tmp_path / "scans.sqlite3"
    store = years(path, 30)
    store._db.execute("alter table visits drop column own")
    store.close()
    reading = Store.read_only(path)
    found = [reading.listings(newest=5), reading.listings(since=0.0), reading.listings("Opal")]
    assert all(found) and {row["own"] for rows in found for row in rows} == {None}
    reading.close()


def test_the_visits_are_read_before_the_first_drawing(tmp_path, monkeypatch):
    analyzer, store = Analyzer(lambda: NOW), years(tmp_path / "scans.sqlite3", 3)
    analyzer.open(store)
    monkeypatch.setattr(store, "_names_of", None)  # what reads them
    assert store.counts()[0] == 3
    store.close()


def test_a_name_s_records_can_hold_texts_for_numbers():
    one, other, neither = Name(3, 7, "Etc", 1.0, 1, 2), Name("x", "x", "", 2.0, 1, 1), Name(None, None, "", 0.0, 1, 1)
    assert one + other == other + one == Name(3, "x", "Etc", 2.0, 2, 3)  # as SQLite orders them
    assert (one + neither).id is None and (neither + other).id == "x" and neither.id is None


def test_a_database_that_another_program_holds_is_told_of_and_forgiven(tmp_path):
    path, now = tmp_path / "scans.sqlite3", [NOW]
    store = years(path, 3)
    store.clock = lambda: now[0]
    store._db.execute("pragma busy_timeout = 0")
    counts = store.counts()
    other = sqlite3.connect(path, isolation_level=None)
    other.execute("begin exclusive")
    for read in (store.counts, store.listing_count, lambda: store.items(0.0)):
        store.ask_again()
        with pytest.raises(sqlite3.OperationalError):
            read()
        assert "locked" in store.unread
    other.execute("rollback")
    now[0] += WRITE_EVERY
    assert store.counts() == counts and store.unread is None
    other.close()
    store.close()


def test_a_database_opened_for_reading_only_that_is_held_says_so(tmp_path):
    path = tmp_path / "scans.sqlite3"
    years(path, 3).close()
    reading = Store.read_only(path)
    reading._db.execute("pragma busy_timeout = 0")
    other = sqlite3.connect(path, isolation_level=None)
    other.execute("begin exclusive")
    with pytest.raises(sqlite3.OperationalError, match="locked"):
        reading.last_seen()
    other.close()
    assert "locked" in reading.unread
    reading.close()


@pytest.mark.parametrize("title", [None, "Shop"])
def test_a_visit_during_which_the_clock_was_set_back_is_still_one_of_its_shop(tmp_path, title):
    """It was last seen long before it began, by its dates. The sold row that both visits saw is one sale."""
    store = Store(tmp_path / "scans.sqlite3")
    store.clock = lambda: NOW
    for started, seen, its in ((NOW - 8 * DAY - 90, NOW - 8 * DAY - 60, "Shop"), (NOW - 60, NOW - 8 * DAY, title)):
        store.write(Visit("Seller 1", its, None, 1, "Free Market <1>", started, seen, Counter({Row("Opal", 1, "Etc", 5, 1, 1, True): 1})), True, [], {})
    visits = store._visits_of("Seller 1", None)
    assert sorted(at["visit"] for shop in visits for at, _ in shop) == [1, 2]
    assert len(visits) == 1 and len(store.sold("Opal")) == 1
    store.close()
